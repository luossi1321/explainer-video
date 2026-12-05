"""用无头 Chromium 逐帧截图，FFmpeg 编码成视频。

  python capture.py FILM stills OUT_DIR S01:4.0 S03:8.5 ...   关键帧 + SHEET.png
  python capture.py FILM sheet  OUT_DIR [S01 S02 ...]          每个镜头 25%/55%/90% 三张 + SHEET.png
  python capture.py FILM video  OUT.mp4 [S01 ...] [--audio A.wav]
  python capture.py FILM srt    OUT.srt                        只导出字幕文件

FILM 是项目目录，包含 config.json（可选）、timeline.json、overrides.json（可选）和 web/。
每一帧调用 window.render(T) 后截图；画面只由时间决定，所以任何一帧都能单独重渲。
配置项见 config.json 与 references/method.md 第 2.1 节。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

DEFAULTS = {
    'width': 1920, 'height': 1080,
    'fps': 30,                      # 整数，或 "30000/1001"、29.97 这类小数帧率
    'lang': 'zh-CN',                # 写入 <html lang>，影响字体选择与断行
    'captions': 'burn',             # burn 烧录进画面；srt 只导出字幕文件；none 不要字幕
    'caption_y': None,              # 字幕区上沿；None 时按画布高度自动计算
    'safe': None,                   # 标注安全区 [x0, y0, x1, y1]；None 时按画布自动计算
    'grain': True,                  # 胶片颗粒
    'scrim': True,                  # 字幕下方渐暗带
    'background': 'opaque',         # opaque 或 transparent（需配合支持透明的编码）
    'output': {                     # 传给 FFmpeg 的视频编码参数
        'codec': 'libx264', 'pix_fmt': 'yuv420p', 'crf': 15, 'preset': 'medium', 'extra': [],
    },
}
TRANSPARENT_OUTPUT = {'codec': 'prores_ks', 'pix_fmt': 'yuva444p10le', 'crf': None, 'preset': None,
                      'extra': ['-profile:v', '4444']}


def ffmpeg_bin(name='ffmpeg'):
    """优先用环境变量 FFMPEG/FFPROBE，其次 PATH，最后 Python 同目录。"""
    env = os.environ.get(name.upper())
    if env:
        return env
    found = shutil.which(name)
    if found:
        return found
    local = Path(sys.executable).parent / name
    if local.exists():
        return str(local)
    raise SystemExit(f'找不到 {name}：请安装 FFmpeg，或设置环境变量 {name.upper()}')


def fps_fraction(fps):
    """把 30、29.97、"30000/1001" 统一成 Fraction；29.97 这类近似值按 NTSC 处理。"""
    if isinstance(fps, str):
        return Fraction(fps)
    f = Fraction(fps).limit_denominator(1001)
    for n in (24, 30, 60, 120):
        if abs(float(fps) - n * 1000 / 1001) < 1e-3:
            return Fraction(n * 1000, 1001)
    return f


def resolve_config(raw):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in raw.items():
        if k == 'output' and isinstance(v, dict):
            cfg['output'].update(v)
        else:
            cfg[k] = v
    w, h = cfg['width'], cfg['height']
    fr = fps_fraction(cfg['fps'])
    cfg['fps_str'] = f'{fr.numerator}/{fr.denominator}'
    cfg['fps_float'] = float(fr)
    if cfg['caption_y'] is None:
        cfg['caption_y'] = round(h * (1 - .165)) if cfg['captions'] == 'burn' else h
    if cfg['safe'] is None:
        # 烧录字幕时，标注不得进入字幕区（会被字幕和渐暗带盖住）
        bottom = min(round(h * .972), cfg['caption_y'] - 6) if cfg['captions'] == 'burn' else round(h * .972)
        cfg['safe'] = [round(w * .02), round(h * .028), round(w * .98), bottom]
    if cfg['background'] == 'transparent' and 'output' not in raw:
        cfg['output'] = dict(TRANSPARENT_OUTPUT)
    return cfg


def load(film):
    film = Path(film).resolve()
    raw = {}
    if (film / 'config.json').exists():
        raw = json.loads((film / 'config.json').read_text(encoding='utf-8'))
    cfg = resolve_config(raw)
    scenes = json.loads((film / 'timeline.json').read_text(encoding='utf-8'))
    over = {}
    if (film / 'overrides.json').exists():
        over = json.loads((film / 'overrides.json').read_text(encoding='utf-8'))
    for s in scenes:
        for c in s.get('clips', []):
            if c['id'] in over:
                c['subtitle'] = over[c['id']]
    web = film / 'web'
    (web / 'timeline.js').write_text(
        'window.CONFIG = ' + json.dumps(cfg, ensure_ascii=False) + ';\n'
        'window.TIMELINE = ' + json.dumps(scenes, ensure_ascii=False) + ';\n', encoding='utf-8')
    # 按 scenes/ 目录自动生成镜头脚本标签（按文件名排序）
    html = (web / 'index.html').read_text(encoding='utf-8')
    tags = '\n'.join(f'<script src="scenes/{p.name}"></script>' for p in sorted((web / 'scenes').glob('*.js')))
    html = re.sub(r'(<!-- SCENES:BEGIN[^>]*-->)(.*?)(<!-- SCENES:END -->)',
                  lambda m: m.group(1) + '\n' + tags + '\n' + m.group(3), html, flags=re.S)
    (web / 'index.html').write_text(html, encoding='utf-8')
    return film, cfg, scenes


def frame_count(s, cfg):
    return s.get('frames') or round(s['duration'] * cfg['fps_float'])


class Film:
    """打开页面的上下文；frame(T) 返回该时刻的 PNG 字节。"""

    def __init__(self, film, cfg):
        self.film, self.cfg = film, cfg

    def __enter__(self):
        self.pw = sync_playwright().start()
        args = ['--force-color-profile=srgb', '--hide-scrollbars']
        if os.environ.get('FILM_NO_SANDBOX'):
            args.append('--no-sandbox')          # 只在受限沙箱中使用，且只加载本地文件
        try:
            self.browser = self.pw.chromium.launch(channel='chrome', headless=True, args=args)
        except Exception:
            self.browser = self.pw.chromium.launch(headless=True, args=args)
        w, h = self.cfg['width'], self.cfg['height']
        self.page = self.browser.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        self.errors = []
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.goto((self.film / 'web' / 'index.html').as_uri())
        css = f':root{{--W:{w}px;--H:{h}px}}html,body,svg.full{{width:{w}px;height:{h}px}}'
        if self.cfg['background'] == 'transparent':
            css += 'html,body,#ground{background:transparent!important}'
        self.page.add_style_tag(content=css)
        self.page.evaluate(f'document.documentElement.lang = {json.dumps(self.cfg["lang"])}')
        self.page.evaluate('document.fonts.ready')
        self.check()
        return self

    def check(self, where='加载'):
        if self.errors:
            raise RuntimeError(f'页面报错（{where}）：{self.errors[0]}')

    def frame(self, T):
        # 渲染后等待本帧用到的图片解码完成，外部素材才不会缺帧
        self.page.evaluate("""async (T) => {
            render(T);
            const pending = [...document.images].filter(i => !i.complete);
            await Promise.all(pending.map(i => i.decode().catch(() => {})));
        }""", T)
        self.check(f'{T:.3f}s')
        return self.page.screenshot(type='png', omit_background=self.cfg['background'] == 'transparent')

    def __exit__(self, *exc):
        self.browser.close()
        self.pw.stop()


def sheet(paths, out, cols, cfg, width=960):
    cell = (width, round(width * cfg['height'] / cfg['width']))
    rows = -(-len(paths) // cols)
    img = Image.new('RGB', (cols * cell[0], rows * cell[1]), '#111')
    for i, p in enumerate(paths):
        im = Image.open(p).convert('RGBA').resize(cell, Image.Resampling.LANCZOS)
        img.paste(im, (i % cols * cell[0], i // cols * cell[1]), im)
    img.save(out)
    return out


def shoot(film, cfg, scenes, out, specs):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    by = {s['id']: s for s in scenes}
    paths = []
    with Film(film, cfg) as f:
        for spec in specs:
            sid, t = spec.split(':')
            p = out / f'{sid}_{float(t):06.2f}.png'
            p.write_bytes(f.frame(by[sid]['start'] + float(t)))
            paths.append(p)
    return paths


def stills(film, out, specs):
    film, cfg, scenes = load(film)
    paths = shoot(film, cfg, scenes, out, specs)
    print(sheet(paths, Path(out) / 'SHEET.png', 2 if len(paths) > 1 else 1, cfg))
    print('\n'.join(map(str, paths)))


def scene_sheet(film, out, ids):
    film, cfg, scenes = load(film)
    specs = [f"{s['id']}:{s['duration'] * k:.2f}" for s in scenes if not ids or s['id'] in ids
             for k in (.25, .55, .9)]
    paths = shoot(film, cfg, scenes, out, specs)
    print(sheet(paths, Path(out) / 'SHEET.png', 3, cfg, width=640))


def stamp(t):
    ms = round(t * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(scenes, out, ids=None):
    """按全片时间导出 SRT（只含选中的镜头时，时间按拼接后的位置重排）。"""
    lines, n, offset = [], 0, 0.0
    for s in scenes:
        if ids and s['id'] not in ids:
            continue
        for c in s.get('clips', []):
            n += 1
            lines.append(f"{n}\n{stamp(offset + max(0, c['local_start']))} --> "
                         f"{stamp(offset + min(s['duration'], c['local_end']))}\n{c['subtitle']}\n")
        offset += s['duration']
    Path(out).write_text('\n'.join(lines), encoding='utf-8')
    return out


def encode_args(cfg, out):
    o = cfg['output']
    args = ['-c:v', o['codec']]
    if o.get('pix_fmt'):
        args += ['-pix_fmt', o['pix_fmt']]
    if o.get('crf') is not None:
        args += ['-crf', str(o['crf'])]
    if o.get('preset'):
        args += ['-preset', o['preset']]
    args += list(o.get('extra', []))
    if Path(out).suffix.lower() in ('.mp4', '.mov', '.m4v'):
        args += ['-movflags', '+faststart']
    return args


def video(film, out, ids, audio=None):
    film, cfg, scenes = load(film)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fps = cfg['fps_float']
    with Film(film, cfg) as f:
        designed = set(f.page.evaluate('SCENE_IDS()'))
        missing = [s['id'] for s in scenes if s['id'] not in designed]
        if missing and not ids:
            print('提示：以下镜头尚未实现，画面将只有背景和字幕：', ' '.join(missing), flush=True)
        chosen = [s for s in scenes if not ids or s['id'] in ids]
        cmd = [ffmpeg_bin(), '-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-c:v', 'png',
               '-framerate', cfg['fps_str'], '-i', 'pipe:0']
        if audio:
            trims = ''.join(f"[1:a]atrim={s['start']}:{s['end']},asetpts=PTS-STARTPTS[a{i}];"
                            for i, s in enumerate(chosen))
            concat = ''.join(f'[a{i}]' for i in range(len(chosen))) + f'concat=n={len(chosen)}:v=0:a=1[aout]'
            cmd += ['-i', str(audio), '-filter_complex', trims + concat, '-map', '0:v', '-map', '[aout]',
                    '-c:a', 'aac', '-b:a', '192k']
        else:
            cmd += ['-an']
        partial = out.with_name(out.stem + '.partial' + out.suffix)
        cmd += encode_args(cfg, out) + [str(partial)]
        began = time.perf_counter()
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for s in chosen:
                for i in range(frame_count(s, cfg)):
                    proc.stdin.write(f.frame(s['start'] + i / fps))
                print(s['id'], '完成', round(time.perf_counter() - began, 1), 's', flush=True)
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError('FFmpeg 编码失败')
    partial.replace(out)
    if cfg['captions'] != 'none':
        print('字幕', write_srt(scenes, out.with_suffix('.srt'), ids))
    print('DONE', out)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    film, mode, target, *rest = sys.argv[1:]
    audio = None
    if '--audio' in rest:
        i = rest.index('--audio')
        audio = Path(rest[i + 1]).resolve()
        del rest[i:i + 2]
    if mode == 'stills':
        stills(film, target, rest)
    elif mode == 'sheet':
        scene_sheet(film, target, rest)
    elif mode == 'video':
        video(film, target, rest, audio)
    elif mode == 'srt':
        _, _, sc = load(film)
        print(write_srt(sc, target))
    else:
        raise SystemExit(__doc__)
