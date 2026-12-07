"""Final verification: python check.py FILM VIDEO.mp4 [--quick]

Generic checks (project-independent):
  format       resolution, frame rate (fractional supported), frame count and duration match the timeline
  subtitles    when captions is burn/srt, a matching .srt file sits next to the video
  decode       full decode without errors
  black        no black segments
  audio        when there is an audio track, audio and video lengths match
  pageerror    no page errors during rendering and checking
  determinism  rendering the same moment twice gives identical PNG bytes
  labels       every text in project_checks.REQUIRED_LABELS is found at its given time
  overlap      labels do not overlap each other or key shapes (data-obj); sampled every 0.2 s
  safe_zone    labels stay inside the config.safe area
  project.*    project assertions returned by project_checks.run(page)
Also writes CONTACT_SHEET.png (one frame from the middle of each scene).
Results go to verification.json next to the video; any failure gives exit code 1.
--quick skips the video checks and runs only the page checks (run it any time while writing scenes).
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
    if cfg['background'] != 'transparent':          # a transparent-background clip is "black" by design, so skip the black check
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
        # determinism: render one moment per scene twice and compare
        bad = []
        for s in scenes[:: max(1, len(scenes) // 3)][:3]:
            T = s['start'] + s['duration'] * .55
            if f.frame(T) != f.frame(T):
                bad.append(round(T, 3))
        checks['determinism'] = not bad
        if bad:
            details['determinism'] = bad
        # required labels
        missing = []
        for sid, t, text in getattr(pc, 'REQUIRED_LABELS', []):
            page.evaluate(f"render({by[sid]['start'] + t:.6f})")
            texts = [x['text'] for x in page.evaluate('LABELS()')]
            if not any(text in x for x in texts):
                missing.append([sid, t, text])
        checks['labels'] = not missing
        if missing:
            details['labels'] = missing
        # overlap and safe zone: sampled every 0.2 s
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
        # project assertions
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
