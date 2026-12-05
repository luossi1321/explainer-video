"""成片验收：python check.py FILM VIDEO.mp4 [--quick]

通用检查（与项目无关）：
  format       分辨率、帧率（支持小数帧率）、帧数、时长与时间轴一致
  subtitles    captions 为 burn/srt 时，视频旁有对应的 .srt 字幕文件
  decode       完整解码无错误
  black        无黑场
  audio        有音轨时，音画长度一致
  pageerror    渲染与检查过程中页面无报错
  determinism  同一时刻渲染两次，PNG 字节相同
  labels       project_checks.REQUIRED_LABELS 中的文字在指定时刻都能找到
  overlap      标注与标注、标注与主要图形（data-obj）互不遮挡（每 0.2 秒抽查）
  safe_zone    标注不超出 config.safe 安全区
  project.*    project_checks.run(page) 返回的项目断言
另外输出 CONTACT_SHEET.png（每个镜头中点一帧）。
结果写入视频旁边的 verification.json；任一项失败，退出码为 1。
--quick 跳过视频相关检查，只做页面检查（写镜头时随时可跑）。
"""
import importlib.util
import io
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fractions import Fraction  # noqa: E402

from capture import Film, ffmpeg_bin, frame_count, load  # noqa: E402


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def video_checks(video, cfg, scenes, checks, details):
    fp = ffmpeg_bin('ffprobe')
    probe = json.loads(run(fp, '-v', 'error', '-count_frames', '-show_streams', '-show_format',
                           '-of', 'json', str(video)).stdout)
    v = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    a = next((s for s in probe['streams'] if s['codec_type'] == 'audio'), None)
    frames = sum(frame_count(s, cfg) for s in scenes)
    expect = frames / cfg['fps_float']
    got = dict(size=[v['width'], v['height']], fps=v['r_frame_rate'], frames=int(v.get('nb_read_frames', 0)),
               duration=float(probe['format']['duration']), expect_frames=frames, expect_duration=expect,
               codec=v.get('codec_name'), pix_fmt=v.get('pix_fmt'))
    details['format'] = got
    fps_ok = abs(float(Fraction(v['r_frame_rate'])) - cfg['fps_float']) < 1e-3
    checks['format'] = (got['size'] == [cfg['width'], cfg['height']] and fps_ok
                        and got['frames'] == frames and abs(got['duration'] - expect) < .1)
    if cfg['captions'] != 'none':
        checks['subtitles'] = video.with_suffix('.srt').exists()
    dec = run(ffmpeg_bin(), '-v', 'error', '-i', str(video), '-f', 'null', '-')
    checks['decode'] = not dec.stderr.strip()
    if dec.stderr.strip():
        details['decode'] = dec.stderr.strip()[:500]
    if cfg['background'] != 'transparent':          # 透明背景的素材视频本来就是“黑”的，不做黑场检查
        black = run(ffmpeg_bin(), '-i', str(video), '-vf', 'blackdetect=d=0.25:pix_th=0.02', '-an',
                    '-f', 'null', '-').stderr
        spans = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', black)
        checks['black'] = not spans
        if spans:
            details['black'] = spans
    if a is not None:
        checks['audio'] = abs(float(v['duration']) - float(a['duration'])) < .1
        details['audio'] = dict(video=float(v['duration']), audio=float(a['duration']))


def page_checks(film, cfg, scenes, checks, details):
    pc = None
    if (film / 'project_checks.py').exists():
        spec = importlib.util.spec_from_file_location('project_checks', film / 'project_checks.py')
        pc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pc)
    by = {s['id']: s for s in scenes}
    with Film(film, cfg) as f:
        page = f.page
        # 确定性：每个镜头取一个时刻，渲染两次比对
        bad = []
        for s in scenes[:: max(1, len(scenes) // 3)][:3]:
            T = s['start'] + s['duration'] * .55
            if f.frame(T) != f.frame(T):
                bad.append(round(T, 3))
        checks['determinism'] = not bad
        if bad:
            details['determinism'] = bad
        # 必需标注
        missing = []
        for sid, t, text in getattr(pc, 'REQUIRED_LABELS', []):
            page.evaluate(f"render({by[sid]['start'] + t:.6f})")
            texts = [x['text'] for x in page.evaluate('LABELS()')]
            if not any(text in x for x in texts):
                missing.append([sid, t, text])
        checks['labels'] = not missing
        if missing:
            details['labels'] = missing
        # 遮挡与安全区：每 0.2 秒抽查
        overlaps, outside = [], []
        for s in scenes:
            n = max(1, int(s['duration'] / .2))
            for i in range(n):
                t = i * .2
                page.evaluate(f"render({s['start'] + t:.6f})")
                for o in page.evaluate(f"OVERLAPS(.3, {cfg['caption_y']})"):
                    overlaps.append(dict(scene=s['id'], t=round(t, 2), **o))
                for o in page.evaluate(f"OUT_OF_SAFE({json.dumps(cfg['safe'])})"):
                    outside.append(dict(scene=s['id'], t=round(t, 2), text=o['text']))
        checks['overlap'] = not overlaps
        checks['safe_zone'] = not outside
        if overlaps:
            details['overlap'] = overlaps[:40]
        if outside:
            details['safe_zone'] = outside[:40]
        # 项目断言
        if pc and hasattr(pc, 'run'):
            for k, ok in pc.run(page, by).items():
                checks['project.' + k] = bool(ok)
        checks['pageerror'] = not f.errors
        if f.errors:
            details['pageerror'] = f.errors[:5]


def contact_sheet(video, scenes, out, cfg):
    cw = 384
    ch = round(cw * cfg['height'] / cfg['width'])
    cells = []
    for s in scenes:
        t = s['start'] + s['duration'] / 2
        png = subprocess.run([ffmpeg_bin(), '-v', 'error', '-ss', f'{t:.3f}', '-i', str(video), '-frames:v', '1',
                              '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
        cells.append(Image.open(io.BytesIO(png)).convert('RGB').resize((cw, ch)))
    cols = 5
    img = Image.new('RGB', (cols * cw, -(-len(cells) // cols) * ch), '#111')
    for i, c in enumerate(cells):
        img.paste(c, (i % cols * cw, i // cols * ch))
    img.save(out)


def main(argv):
    quick = '--quick' in argv
    argv = [x for x in argv if x != '--quick']
    film, cfg, scenes = load(argv[0])
    checks, details = {}, {}
    video = Path(argv[1]).resolve() if len(argv) > 1 else None
    if video and not quick:
        video_checks(video, cfg, scenes, checks, details)
    page_checks(film, cfg, scenes, checks, details)
    report = dict(checks=checks, details=details, passed=all(checks.values()))
    if video and not quick:
        contact_sheet(video, scenes, video.parent / 'CONTACT_SHEET.png', cfg)
        (video.parent / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                                        encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1:]))
