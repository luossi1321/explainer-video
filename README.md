# explainer-video

An agent skill for making **code-generated animated videos**: explainers, process walkthroughs, data stories and motion-graphics intros. Every frame is drawn by a web page (HTML/SVG/CSS/Canvas) as a pure function of time. A headless browser screenshots each frame, FFmpeg encodes them, and a checker verifies the layout and the numbers before anything is called done.

It works with any coding agent that can read a `SKILL.md` and run shell commands, such as Claude Code, Codex and Grok, and it ships with a ready-to-copy render engine.

> This `en` branch is the all-English edition: the instructions, reference docs and engine comments are in English, and the engine defaults to `lang: "en"`. The `main` branch keeps the Simplified Chinese edition. Films can be in any language.

## Why this approach

- **Deterministic**: `render(T)` uses no timers, no CSS animation and no `Math.random`, so any frame can be re-rendered on its own and two renders are byte-identical.
- **Numbers drive the picture**: each scene exports `state(t)`, and the visuals are derived from it. Facts behind the animation, such as conservation, cause and effect and value mappings, are asserted in code instead of eyeballed.
- **Layout is checked automatically**: labels may not overlap other labels or key shapes, leave the safe area, or enter the subtitle zone.
- **Built-in workflow gate**: render keyframes for every scene, look at them and pass the checks before writing the next scene. This catches the typical failures of agent-made videos, such as titles hidden behind graphics, labels cut off at the frame edge and orphaned transitions.

## What's inside

```text
explainer-video/
├── SKILL.md                         entry point: core rules and the 8-stage workflow
├── references/
│   ├── method.md                    engine contract, config, rendering tech, layout rules, checks, pitfalls
│   ├── project-prompt-template.md   spec template for a new film
│   ├── example-light-to-raw.md      a real spec (127 s camera-imaging explainer)
│   └── audio.md                     narration fitting, synthesized music, ducking, loudness
└── assets/engine/                   copy this to start a project
    ├── capture.py                   render stills / keyframe sheets / video / SRT
    ├── check.py                     verification -> verification.json (exit 1 on failure)
    ├── project_checks.py            per-project required labels and assertions (template)
    ├── config.json, timeline.json
    └── web/                         index.html, style.css, lib.js, main.js, shared.js, scenes/
```

## Requirements

- Python 3.11+ with `playwright` and `pillow`; run `python -m playwright install chromium` (system Chrome is used if present)
- FFmpeg with libx264 (ProRes or VP9 for other outputs)

## Install

Clone the repository into your agent's skills directory:

```sh
git clone -b en https://github.com/luossi1321/explainer-video ~/.claude/skills/explainer-video   # Claude Code
git clone -b en https://github.com/luossi1321/explainer-video ~/.agents/skills/explainer-video   # Codex and other agents that read ~/.agents/skills
```

Then ask your agent something like *"make an explainer video about how TCP handshakes work"*.

## Use the engine directly

```sh
cp -R explainer-video/assets/engine film
python film/capture.py film sheet out/sheet               # keyframes of the example scene
python film/capture.py film video out/demo.mp4            # full render (+ .srt)
python film/check.py film out/demo.mp4                    # writes out/verification.json
```

`config.json` controls canvas size (landscape, portrait or square), frame rate (fractional rates such as `"30000/1001"` are supported), language, subtitle mode (`burn` / `srt` / `none`), grain and scrim, transparent background and the FFmpeg encoder settings. Inside sandboxes, set `FILM_NO_SANDBOX=1`. If FFmpeg is not on `PATH`, set `FFMPEG` / `FFPROBE`.

## Tested configurations

- 1920×1080 @ 30 fps, burned-in Chinese subtitles: a 127 s production film and an 84 s ISP pipeline (RAW → YUV) film
- 1080×1920 portrait @ 29.97 fps, English, SRT-only subtitles, external image asset
- 1280×720 @ 25 fps, transparent background → ProRes 4444

WebGL/three.js is documented but not yet tested.

## License

[MIT](LICENSE)
