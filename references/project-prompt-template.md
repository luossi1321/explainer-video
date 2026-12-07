# Project spec template

The spec lives in `film/SPEC.md` and is the single source of truth during production. Write the spec and have the user review it before writing code.
See `example-light-to-raw.md` for an example (a 127-second camera-imaging explainer).
`{{…}}` marks content to fill in. Write "none" for items that do not apply; do not delete whole sections.

---

## 0. Task and deliverables
- **Topic**: {{one sentence on what this video explains}}
- **Audience**: {{who it is for}}
- **Format**: {{width}}×{{height}}, {{fps}} fps, about {{duration}} s; language {{lang}}; subtitles {{burn/srt/none}}; {{with/without}} narration, {{with/without}} music
- **Output**: {{H.264 mp4 / webm / transparent-background ProRes, etc.}}
- **Style direction**: {{one or two sentences on mood and references, such as "light, hand-drawn feel, linear motion" or "dark, glowing, spring entrances"}}
- **Narrative structure**: {{for example: follow one protagonist object through the whole process / problem → breakdown → conclusion / reveal the data layer by layer}}
- **Deliverables**: `out/{{name}}.mp4`, `out/stills/SHEET.png`, `out/CONTACT_SHEET.png`, `out/verification.json` (`passed: true`)
- **Limits**: {{for example: values are teaching examples and do not represent a real device}}

## 1. Read scope (for reproduction or outsourcing)
Only {{allowed files}} may be read; do not search or consult {{forbidden locations}}. Where the spec is incomplete, decide yourself and list those decisions in the report.

## 3. Design system
### 3.1 Color
| Variable | Value | Concept it represents (fixed for the whole film) |
|---|---|---|
| `--bg` | {{}} | background |
| {{}} | {{}} | {{}} |

### 3.2 Fonts and sizes
Fonts: {{chosen for the language}}; type scale: {{default or specified}}; grain / vignette / scrim: {{on/off}}

### 3.3 Asset list
| File | Source | License | Used in scenes |
|---|---|---|---|
| {{web/assets/…}} | {{}} | {{}} | {{}} |

## 5. Timeline
| Scene | Topic | start | duration | frames |
|---|---|---|---|---|
| S01 | {{}} | 0.000 | {{}} | {{}} |

| Subtitle id | Start | End | Subtitle |
|---|---|---|---|
| S01_01 | {{}} | {{}} | {{}} |

## 6. Shared data and scenes
### 6.1 Shared data (`shared.js`)
{{objects shared across scenes, how they are generated, seeds, and fixed key values, such as the protagonist code value 128}}

### 6.2 Scene specs (one section per scene)

#### S01 {{title}} ({{duration}} s)
- **Layout zones**: {{zone name: x0–x1, y0–y1; …}}
- **Picture and action**: {{what happens at which second, with which easing}}
- **Key constants**: {{coordinates, sizes, times}}
- **Required text**: {{list verbatim; for text checked at a specific time, give the time}}
- **Key shapes (`data-obj`)**: {{objects that take part in the overlap check}}
- **`state(t)` fields**: {{}}
- **Transitions**: the previous scene ends on {{}}, this scene opens on {{}}; this scene ends on {{}}, handing {{}} to the next scene

## 8. Project assertions (`project_checks.py`)
| Name | Assertion |
|---|---|
| {{s06_charge_conserved}} | {{count == 18 at every moment}} |

## 9. Implementation order and report
- **Implementation order**: {{start with the hardest, most constrained scene}}
- **Report**: the full `verification.json`, the keyframe sheet path, decisions that deviate from the spec, and anything not yet implemented.
