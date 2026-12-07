---
name: explainer-video
description: Generate animated videos frame by frame with code. A web page (HTML/SVG/CSS/Canvas) draws each frame as a function of time, a headless browser screenshots it, FFmpeg encodes the result, and scripts automatically verify layout, determinism and numeric consistency. Narration, music and subtitles are optional. Use for science explainers, principle or process walkthroughs, data-visualization shorts, product-mechanism demos, intros and outros and other motion graphics, in landscape, portrait, square or transparent-background formats and in any language. Triggers: "make an explainer / science / animated video", "animate this process", "code-generated video", "motion graphics", "explainer", "make a video the way Claude does". Works with Claude, Codex and Grok, and ships with a ready-to-copy render engine.
---

# Code-generated animated video (explainer-video)

This skill lets any agent that can write code and run commands make animated videos the way Claude does: no editing software, every frame is written in code. The validated reference production is a 127-second 1080p30 camera-imaging explainer with narration, subtitles and music. The engine has also been tested in portrait, in English, at 29.97 fps, with external image assets and with transparent-background ProRes output.

## Scope
- **Good fit**: animation that can be expressed with vector graphics, charts, text and images, such as principle explainers, process walkthroughs, data shorts, product mechanisms, intros and outros.
- **Poor fit**: live-action editing, edits built mainly from existing video footage, photorealistic 3D rendering, and plain slide decks (use html-slides / frontend-slides).
- **Do not copy** the characters, art or shots of a specific existing work. Borrowing a genre or technique is fine.

## Core rules (the method depends on them)

1. **Every frame is a pure function of time**: `render(T)` uses no timers, CSS animations or transitions, `Math.random` or `Date.now`. When you need randomness, use `K.rng(fixed seed)`. Any frame can then be re-rendered on its own, and two renders are byte-identical.
2. **Timeline first**: fix scene durations and subtitle (or narration) start and end times first, and align both picture and sound to them.
3. **Numbers drive the picture**: every scene exports `state(t)` and the visuals are derived from it. The facts behind the picture, such as counts, cause and effect and value mappings, are checked with assertions.
4. **No layout conflicts**: labels must not sit on top of key shapes, leave the safe area or enter the subtitle zone. `check.py` checks this automatically.
5. **One concept, one color**: the palette is your choice, but each concept keeps a single color for the whole film.
6. **Look as you go**: after each scene, render keyframes, look at them yourself and run the checks before writing the next scene. Nothing is done until the checks pass.

**Everything else about style is your call**: palette, fonts, type scale, motion style, whether to use grain, vignette or a subtitle scrim, narrative structure and music style. Sections 4 and 5 of `references/method.md` give validated defaults and suggestions. Use them as they are or design something else for the topic.

## Workflow (stage by stage, each with a gate)

### Stage 0: Environment
- Requires Python 3.11+, `pip install playwright pillow`, `python -m playwright install chromium` (system Chrome is used first if present), and FFmpeg.
- In restricted sandboxes, set `FILM_NO_SANDBOX=1`. If FFmpeg cannot be found, set the `FFMPEG` / `FFPROBE` environment variables.
- **Gate**: `ffmpeg -version` and `python -c "import playwright"` both run.

### Stage 1: Spec (`film/SPEC.md`)
- Fill in `references/project-prompt-template.md`: topic and audience, canvas and frame rate, language and subtitle mode, style direction, scene list, asset list and output format.
- For each scene, state the layout zones, actions and their timing, required text, `state` fields, and how it connects to the previous and next scene.
- See `references/example-light-to-raw.md` for an example.
- **Gate**: have the user confirm the spec before writing code. Skip confirmation if the user already supplied a complete spec.

### Stage 2: Scaffold
```sh
cp -R <this skill's directory>/assets/engine film
python film/capture.py film sheet out/sheet      # confirm the engine runs with the example scene
```
- Edit `film/config.json` (canvas, frame rate, language, subtitle mode, grain, background, encoder; see method.md section 2.1) and `film/timeline.json`.
- Delete the example scene, add a placeholder scene per shot that only shows its number, then run `capture.py film video out/draft.mp4` to render the whole film end to end.
- **Gate**: frame count, duration and subtitle timing are all correct.

### Stage 3: Style and shared data
- Define the film's palette, fonts and type scale in `web/style.css`. The engine's built-in grays are placeholders and must be replaced.
- Put data and assets shared across scenes in `web/shared.js`.
- Put external assets in `web/assets/` and record their source and license in the spec.
- **Gate**: render one image with `stills` and confirm by eye that the style matches the spec.

### Stage 4: Implement scenes one at a time (the most important stage)
Start with the hardest, most constrained scene. Run this loop for every scene:

1. Write `web/scenes/sNN_*.js` with `build`, `render` and `state`. Use `K.label` for labels (it adds `data-label` automatically) and add `data-obj` to key shapes.
2. Add this scene's `REQUIRED_LABELS` and assertions to `project_checks.py`.
3. Run `python film/capture.py film sheet out/sheet SNN` to render keyframes at 25%, 55% and 90%, and **open the images and look at them**:
   - Is anything occluded or cut off? Are labels close to their objects?
   - Do the handoff frames connect to the neighboring scenes?
   - Does the style match the spec? Are there empty areas or orphaned elements?
4. Run `python film/check.py film --quick` and confirm that `overlap`, `safe_zone`, `labels` and the assertions pass.
5. Fix until it passes, then write the next scene. **Never write all scenes before the first render.**

### Stage 5 (optional): Narration and music
Follow `references/audio.md`. With narration, the narration drives the timeline. Whenever the narration changes, go back to stage 2 and re-check the durations.

### Stage 6: Final render and verification
```sh
python film/capture.py film video out/final.mp4 [--audio out/mix.wav]   # also writes .srt when captions is burn or srt
python film/check.py film out/final.mp4          # writes out/verification.json; exit code 1 on failure
```
- Look over `out/CONTACT_SHEET.png` again and play the film once from start to finish.
- **Gate**: `passed: true`, and you have looked at it yourself with no problems found.

### Stage 7: Report
- Give the `verification.json` result and the paths to the film and the contact sheet.
- List decisions that deviate from the spec, anything not implemented and known issues.
- Give only evidence that can be checked. Never just say "done".

## File index

| Path | Purpose |
|---|---|
| `assets/engine/` | Ready-to-copy engine: `capture.py`, `check.py`, the `project_checks.py` template, `config.json`, `timeline.json`, `web/` (lib/main/style/index and an example scene) |
| `references/method.md` | Detailed contract: config fields, scene interface, check interface, rendering tech and assets, default style, layout rules, checks, known pitfalls |
| `references/project-prompt-template.md` | Project spec template |
| `references/example-light-to-raw.md` | A real project spec |
| `references/audio.md` | Narration fitting, synthesized music and mixing |

## Common failures (avoid them)

- The data is all correct, but a title is covered by graphics or cut off at the frame edge. Fix: place content by layout zone and run the `overlap` / `safe_zone` checks.
- An enlarged element covers its neighbors. Fix: move the neighbors out of the way, or lift the enlarged element out of its row.
- A scene transition leaves only a lone line on screen. Fix: keep a reference object visible throughout the transition.
- All scenes are written before the first render, and every problem surfaces at the end. Fix: follow the stage 4 loop strictly.
- CSS transitions, `Math.random` or a self-playing `<video>` make two renders differ.
- Picture content placed in the subtitle zone. Fix: keep content above `config.caption_y`.
