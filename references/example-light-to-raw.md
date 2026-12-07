# Example: "From Light to RAW" project spec

> This is a project spec that was used in production. With it and the reproduction document of the time, another agent reproduced the entire 127-second film from scratch in about 30 minutes, with all 19 checks passing.
> The film was originally produced in Chinese; in this English edition the subtitles and on-screen text are given in English.
> It was written before this skill's engine was finalized. Note these differences when comparing:
> - At the time there was no `data-obj` overlap check, no layout zones and no transition states, so the reproduction ended up with occlusion and composition problems (see method.md section 5). New projects should fill in these items following `project-prompt-template.md`.
> - The "reproduction document" mentioned here is this skill's method.md; `run(page)` is written `run(page, scenes)` in the new engine.
> - The "read scope" restriction mentioned here was specific to the independent reproduction test and is not needed for everyday production.


> How it was used: first give this skill (the reproduction document) to the executor, then send the full text of this file as the task prompt. The section numbers in this file match the reproduction document: the reproduction document defines how to do it, and this file supplies what to make.

---

## Task

Implement from scratch the **picture** of an animated science explainer on "how a camera sensor turns light into Bayer RAW data".

- **Format**: 1920×1080, 30 fps, **3816 frames (127.2 s)** in total, subtitles burned into the picture, no sound.
- **Method**: follow the methods, directory layout, interfaces and acceptance rules of this skill's method document strictly.
- **Data**: this file gives all the concrete data for the project. Any detail this file does not specify is yours to design under the quality constraints in section 7 of the reproduction document.
- **Restrictions**: use no assets other than external image, video or font files; do not download assets from the internet.

**Deliverables:**
- all source code in `film/`;
- `out/fused_v9_1080p.mp4`;
- `out/stills/SHEET.png` (3 keyframes per scene);
- `out/CONTACT_SHEET.png`;
- `out/verification.json`, where `passed` must be `true`.

**Narrative thread**: the whole film follows **the same photo → the same green sample site → the same code value 128 → the same RAW array**. Code values use an 8-bit teaching example (0–255), which does not represent a real sensor's bit depth.

---

## Reproduction document section 3: Design system

### 3.1 Color

| Variable | Value | Meaning |
|---|---|---|
| `--bg` | `#07090e` | background |
| `--ink` / `--ink-2` / `--ink-3` | `#f2f5f9` / `#a9b3c1` / `#5f6a7a` | primary text / secondary text / notes |
| `--hair` | `rgba(170,190,215,.16)` | hairlines, grids |
| `--light` | `#ffe7ad` | light, photons |
| `--r` / `--g` / `--b` | `#ff5a6e` / `#3fe39a` / `#5291ff` | red, green and blue filters and channels |
| `--e` | `#66e6ff` | electrons, charge |
| `--v` | `#ffb547` | voltage, gating, "change in level" |
| `--si` | `#141c28` | silicon |

Ambient light: `radial-gradient(120% 90% at 50% 0%, rgba(60,90,140,.16), transparent 60%)`.
Vignette: `radial-gradient(140% 120% at 50% 50%, transparent 55%, rgba(0,0,0,.55) 100%)`.
Grain: seed 11, opacity .055.

### 3.2 Type sizes

| Class | Spec |
|---|---|
| Title `.t-title` | 64px / 600 |
| Label `.t-label` | 34px / 500 |
| Note `.t-note` | 26px / 400, color `--ink-3` |
| Number `.t-hero` | font `--num`, 600, tabular-nums |
| Subtitle `#caption` | 44px / 500, 160px margin left and right, 74px from the bottom |

The subtitle zone covers y > 900 and is excluded from the text-overlap check.

---

## Reproduction document section 5: Timeline

Convert the two tables below into `film/timeline.json`, with `end = start + duration`.

| Scene | Topic | start | duration | frames |
|---|---|---|---|---|
| S01 | One number: where does it come from? | 0.000 | 9.3667 | 281 |
| S02 | Light reaches the sensor | 9.3667 | 10.7667 | 323 |
| S03 | Filter color first, then sense light | 20.1333 | 16.8000 | 504 |
| S04 | Photoelectric conversion | 36.9333 | 12.8000 | 384 |
| S05 | Exposure: letting the signal build up | 49.7333 | 11.7000 | 351 |
| S06 | Charge transfer to FD | 61.4333 | 15.8667 | 476 |
| S07 | ADC: from voltage to number | 77.3000 | 14.8333 | 445 |
| S08 | The number returns to its place | 92.1333 | 11.7667 | 353 |
| S09 | Why it is not a color photo yet | 103.9000 | 10.9667 | 329 |
| S10 | The full loop | 114.8667 | 12.3333 | 370 |

Subtitles (seconds within the scene):

| id | Start | End | Subtitle |
|---|---|---|---|
| S01_01 | 0.50 | 3.32 | A photo has light and dark, and it has color. |
| S01_02 | 3.88 | 7.72 | But inside the camera, it is first recorded as numbers. |
| S01_03 | 7.72 | 9.38 | Where do these numbers come from? |
| S02_01 | 0.01 | 4.99 | Light from the scene passes through the lens and reaches the image sensor. |
| S02_02 | 4.99 | 10.75 | The sensor's dense grid of photosites each record a different part of the image. |
| S03_01 | 0.00 | 6.23 | On a common Bayer sensor, each photosite sits under a color filter. |
| S03_02 | 6.65 | 9.79 | Red, green and blue filters are arranged in a fixed pattern, |
| S03_03 | 10.21 | 13.19 | making each site more sensitive to a different band of light. |
| S03_04 | 13.73 | 16.27 | Let's follow one green site down. |
| S04_01 | 0.54 | 3.66 | Light that passes the filter is absorbed by the silicon below, |
| S04_02 | 4.04 | 6.16 | handing its energy to electrons in the material. |
| S04_03 | 6.62 | 10.84 | These photoelectrons are collected and form the signal charge. |
| S04_04 | 10.96 | 12.26 | This is photoelectric conversion. |
| S05_01 | 0.56 | 3.62 | Exposure lets the signal build up over time. |
| S05_02 | 3.62 | 6.34 | With all else equal and no saturation, |
| S05_03 | 6.34 | 11.52 | a longer exposure or brighter light collects more photoelectrons on average. |
| S06_01 | 0.45 | 2.69 | The collected electrons pass through the transfer gate |
| S06_02 | 2.81 | 6.65 | into the floating diffusion node, or FD. |
| S06_03 | 6.77 | 10.53 | As electrons arrive, the FD voltage drops. |
| S06_04 | 10.65 | 15.18 | The readout circuit measures this change and sends it to the analog-to-digital converter. |
| S07_01 | 0.00 | 4.08 | Voltage can vary continuously, but a number needs discrete values. |
| S07_02 | 4.08 | 6.34 | The analog-to-digital converter, or ADC, |
| S07_03 | 6.34 | 10.08 | maps the sampled voltage to a number on its quantization scale. |
| S07_04 | 10.23 | 14.29 | This number is not a count of electrons; it is the code value of this measurement. |
| S08_01 | 0.52 | 4.10 | This number still belongs to the same green filter site. |
| S08_02 | 4.10 | 6.86 | Every other site gets its own value too. |
| S08_03 | 6.86 | 11.78 | Arranged in their original rows and columns, they form the Bayer RAW pixel data. |
| S09_01 | 0.01 | 6.07 | Here each site records a sample of one filter channel, not all three red, green and blue values. |
| S09_02 | 6.07 | 10.37 | Turning it into the color photo we see takes further image processing. |
| S10_01 | 0.60 | 3.36 | From light to charge, from voltage to number. |
| S10_02 | 3.72 | 7.32 | Each site's number, in its original place, together forms the RAW data. |
| S10_03 | 7.78 | 10.00 | A photo begins as a measurement of light. |

---

## Reproduction document section 6: Shared data and scenes

### 6.1 `shared.js`: one photo, one RAW

**Photo**: drawn procedurally on a Canvas, logical size 1280×704.
- **Sky**: vertical gradient `#0a1233` → `#2b2856` (.45) → `#a8566a` (.78) → `#f2a05f`.
- **Sun**: at (0.66W, 0.5H). Three outer radial glows with radii .42W, .2W and .07W, center opacities .22, .35 and .7, color `rgba(255,214,150,·)`, fading to transparent outward; in the middle a solid circle of radius .018W in `#fff3d6`.
- **Ridges**: generated by `ridge(base, amp, f, ph)` with height `H·(base + amp·(sin(u+ph)·.55 + sin(2.3u+2ph)·.3 + sin(5.1u)·.15))`, where `u = x/W·f`.
  - Far ridge: `(.55, .05, 7, .4)`, filled with a vertical haze gradient `rgba(120,80,110,.95)` → `rgba(40,36,60,.95)`;
  - Near ridge: `(.63, .045, 5, 2.0)`, filled with `#121726`.
- **Grass**: top edge at height `H·(.8 + .025·sin(x/W·6+1))`, filled with gradient `#1d4a2a` → `#2f7a3a`.

**Sampling**:
- Cut into **20 columns × 11 rows**, 64px per cell, in an **RGGB** pattern: even rows `R G R G…`, odd rows `G B G B…`.
- Sample each cell every 4px, average the cell's channel to get m, then compute `v = round(255·(m/255)^0.85 + (rng() − .5)·8)` (rng seeded with 7, called in row-major order), clamped to 0–255.
- The protagonist cell `SEL = [row 4, column 9]` is a G cell and is **forced to v = 128**. Any other cell that happens to compute 128 is changed to 129, so the whole array has exactly one 128.

**Cell style** `tile(parent, cell, size)`:
- Channel letter in the top-left corner, font size .19·size, in the channel color;
- Code value in the center, font size .37·size;
- Fill is the channel color times `(.10 + .34·v/255)`, corner radius .14·size, inner stroke in the channel color at 28% opacity;
- The protagonist cell's code value is white, weight 600.

**Exports**: `RAW = { COLS, ROWS, CELL, SEL, W, H, TINT, ch, paint, cells, tile }`, where the result of `cells()` is cached.

### 6.2 The ten scenes

All coordinates in this section are on the 1920×1080 canvas, and all times are seconds within the scene. **Suggested implementation order**: S06 → S07 → S05 → S04 → S03 → S08 → S01 → S02 → S09 → S10 (S06 is the hardest and has the most physical constraints, so do it first).

#### S01 One number: where does it come from? (9.37 s)
- **Picture and action**:
  - The photo card sits at x = (1920 − 1280)/2, y = 150; its outer container has CSS `perspective: 1800px`;
  - From about 1.0 to 4.0 s, a glowing vertical scan line sweeps from left to right, turning the swept area into RAW cells;
  - After about 5 s, the camera pushes in on the protagonist cell (128) while the other cells gradually blur (CSS `blur`).
- **Required text**:
  - `Where does it come from?` (after 7.8 s);
  - `8-bit teaching example · values 0–255` (note size).
- **`state(t)`**: `{ scanProgress: 0..1, focus: 0..1 }`.
- **Transition**: the photo on screen becomes the "scene" on the left of S02.

#### S02 Light reaches the sensor (10.77 s)
- **Picture and action (side view of the light path)**:
  - Photo card on the left `CARD = [100, 290, 420, 233]` (x, y, w, h); the sun on the card `P = [CARD.x + .66·w, CARD.y + .5·h]` is the light source;
  - Lens center `LX = 860`, height 380; sensor plane `SX = 1430`; optical axis y = 540;
  - 5 rays leave P with height offsets [−150, −75, 0, 75, 150] at the lens, and after the lens converge on the inverted image point `I = [SX, 540 + (540 − P.y)·(SX − LX)/(LX − P.x)]`. The rays are drawn one after another with `stroke-dashoffset`.
  - After about 5 s, the sensor turns to face the viewer (`rotateY` from 90° to 0°), showing the photo's image with a pixel grid overlaid.
- **Required text**: `A point in the scene`, `Lens`, `Image sensor`, `The lens forms an inverted image`.
- **`state(t)`**: `{ P, I, raysDrawn: 0..5 }`.

#### S03 Filter color first, then sense light (16.8 s)
- **Picture and action**:
  - 0–6 s: a filter plane in 3D perspective, 16 columns × 12 rows, 96px cells with 10px gaps, RGGB pattern, assembling row by row, each cell with rounded corners and sheen;
  - About 6.6 s: the RGGB quad `QUAD = [row 6, column 6]` lifts off the plane, with the letters R, G, G, B on its cells;
  - About 10.2 s: switch to side view. Long-wave (red), mid-wave (green) and short-wave (blue) beams hit the G filter, with transmitted amplitude ratios of **G 1.0, R 0.3, B 0.3** (red and blue weakened but not zero), and the background array blurred;
  - About 13.7 s: the top-right G cell `SEL = [row 6, column 7]` stays lifted, a column of light rises above it, and the camera dives in.
- **Required text**:
  - `This film uses the RGGB pattern as an example` (7–10 s), `G filter site`;
  - `Long wave`, `Mid wave`, `Short wave`, `G filter`, `Incident light`, `Transmitted light`, `Most green passes; less red and blue` (11–13 s).
- **No overlap**: the array-phase text must fully fade out before the side-view text appears.
- **`state(t)`**: `{ phase: 'array'|'quad'|'side'|'dive', transmitted: {R, G, B} }`.

#### S04 Photoelectric conversion (12.8 s)
- **Picture and action**:
  - Cross-section: glowing G filter strip `SLAB = [560, 230, 800, 46]`; silicon block `SI = [560, 300, 800, 520]` with a dot texture and vertical gradient; the collection region is a dashed ellipse centered at (960, 640), rx 250, ry 92;
  - Photon events `EV = [[900,470,.4,2.3], [1080,540,6.5,.9], [760,430,7.0,.9], [1010,600,7.4,.9], [840,520,7.9,.9], [1160,460,8.3,.9], [700,560,8.7,.9], [1020,410,9.1,.9]]`, each entry being x, absorption depth y, start time and flight time;
  - A photon is a green wave packet that flies down from the filter to its absorption depth, flashes and disappears; **a separate electron object then appears at the same spot** (the photon does not morph into the electron) and drifts into the collection region in about 0.8 s, landing in turn on `SLOTS = [[930,640],[968,628],[1006,645],[892,655],[948,668],[990,676],[1032,662],[910,616]]`;
  - The first event plays in slow motion with labels; later events are faster.
- **Required text**: `G filter`, `Silicon`, `Collection region`, `Photoelectron`, `Absorbed here`, `Photoelectric conversion`, `Schematic: only a few representative photons and electrons are shown`.
- **`state(t)`**: `{ absorbed, electrons }`.

#### S05 Exposure: letting the signal build up (11.7 s)
- **Picture and action**:
  - On the left, the collection-region box `BOX = [200, 250, 700, 470]`, ellipse centered at (550, 560), rx 230, ry 100; electrons land in rows of 6 at `[550 − 95 + c·38 + (r%2)·19, 600 − r·30]`;
  - On the right, the chart `G = [1080, 250, 640, 470]`, x-axis exposure time, y-axis average signal charge;
  - Run 1 (dim light): 9 electrons arrive at a constant rate between 1.0 and 5.0 s while the curve is drawn in sync;
  - Run 2 (bright light): 6.8–10.8 s, the box is cleared first, then 18 electrons arrive and the curve's slope is twice that of run 1; run 1's curve remains as a translucent ghost.
- **Required text**: `Dim light`, `Bright light`, `Signal charge`, `Exposure time`, `Average signal charge`, `All else equal · not saturated`.
- **`state(t)`**: `{ run: 0|1|2, electrons, curveHeight }`, where `curveHeight = electrons × constant`.
- **Transition**: the scene ends with 18 electrons, which carry into S06.

#### S06 Charge transfers to FD and the FD voltage drops (15.87 s): the physical core of the film
- **Composition**: the whole group is wrapped in `translate(-40,-20) scale(1.12)` so the main subject is large.
- **Potential-well cross-section**: one SVG path:
  ```
  M230 430 L300 430 L300 650 L650 650 L650 by L740 by L740 fd L900 fd L900 430 L960 430
  ```
  - `by` is the barrier height: 470 when closed, 628 when open;
  - `fd = 720 − 70·arrivedRaw(t)`, so the FD well floor rises as charge arrives;
  - The path is closed down to y=800 and filled with the silicon gradient; the profile line is `#c3cbd6`, 2.5px.
- **Transfer gate**:
  - Opening `k = smooth(ramp(t, 2.6, 3.4)) × (1 − smooth(ramp(t, 10.0, 10.6)))`, `by = mix(470, 628, k)`;
  - The gate is a rounded bar at x 656–734, y 368: orange with glow when open, gray when closed;
  - The label shows `Transfer gate TX · open` when k > .5, otherwise `Transfer gate TX · closed`.
- **18 electrons**:
  - Start on the PPD well-floor grid: `[338 + c·31 + (r%2)·8, 628 − r·26]`, 10 per row;
  - End on the grid inside the FD well: `[767 + c·24 + (r%2)·6, fd − 20 − r·23]`, 5 per row;
  - Departure order: sorted so that electrons closer to the gate leave first; the electron at position rank departs at `3.2 + 6.4 × .82 × rank / 18` s and takes 1.3 s with inOutCubic easing;
  - The path is a quadratic Bézier with its control point at the barrier midpoint, at `by − 26`, so the electrons "climb over" the barrier;
  - Thermal jitter before departure: `dx = 1.6·sin(5.3t + 1.7i)`, `dy = 1.6·cos(4.1t + 2.3i)`, fading to 0 over the 0.4 s before departure;
  - Look: radial-gradient glow (r 16, opacity .55) plus a solid core (r 6.5, `#bff6ff`).
- **Voltage meter**:
  - Vertical axis at x=1400, titled `FD node voltage`;
  - A dashed line at y=360 labeled `Reset level`;
  - Level marker at `y = 360 + 300 × arrived(t)`, where `arrived(t)` is the average arrival progress of the 18 electrons. **The voltage changes only with the charge that has actually arrived**;
  - A dashed line leads from the top right of FD to the level marker.
- **Change in level**: from 3.4 to 4.0 s an orange bracket fades in, spanning from the reset level to the current level, labeled `Change in level`.
- **Handoff to the ADC**:
  - 12.4–13.4 s: the cross-section fades out;
  - 12.6–15.0 s: the bracket rotates from vertical to horizontal while moving to screen position (700, 552);
  - From 14.0 s: `Voltage signal ——→ Analog-to-digital converter (ADC)` pops in.
- **Required text**:
  - `Common 4T CMOS pixel · charge transfer schematic (electron positions in the potential wells)`;
  - `Photodiode PPD`, `Floating diffusion FD`, `Transfer gate TX · closed` (2.0 s), `Transfer gate TX · open` (6.0 s);
  - `FD node voltage`, `Reset level`, `Change in level`;
  - `Collected charge` (below the PPD, 0–3 s);
  - `Charge in, voltage down` (below FD, fades in when arrived > .1, fades out after 10.5 s);
  - `Voltage signal`, `Analog-to-digital converter (ADC)` (after 14.5 s).
- **`state(t)`**: `{ count: 18, arrived, barrierY: by, voltageY, fdFloor }`.

#### S07 ADC: from voltage to number (14.83 s)
- **Picture and action**:
  - At the top, a zoomed-in slice of the signal-level axis: x 400–1600 maps to values 124.5–131.5, at y=300, a continuous orange axis with ticks;
  - Below, 7 quantization-bin cards 125…131, top at y=600, height 120, width 1200/7, dark rounded cards;
  - An orange sample point moves along the axis at position `v(t)` (in code-value units):
    ```js
    function volt(t) {
      if (t < 6.3) return 127.0 + .75 * Math.sin(t * .9) + .25 * Math.sin(t * 2.3);   // continuous wandering
      const a = 127.0 + .75 * Math.sin(6.3 * .9) + .25 * Math.sin(6.3 * 2.3);
      if (t < 7.4) return K.mix(a, 126.75, K.inOutSine(K.ramp(t, 6.3, 7.4)));
      if (t < 8.5) return K.mix(126.75, 127.3, K.inOutSine(K.ramp(t, 7.4, 8.5)));      // moving within bin 127
      return K.mix(127.3, 127.86, K.outCubic(K.ramp(t, 8.5, 9.4)));                    // crosses 127.5 and locks at 128 at 9.4 s
    }
    ```
  - The current bin card is highlighted with an orange stroke, and a dashed line connects the sample point to that card;
  - From 10.2 s, the 128 card lifts and enlarges, labeled `Code value of this measurement · not an electron count`.
- **Required text**:
  - `Signal level`, `Voltage change`, `Continuous`, `Quantization scale`;
  - `ADC`, `Code value`, `Discrete`;
  - `8-bit quantization example · zoomed in`, `8 bit / 0–255`;
  - `Constant within a bin, jumps only at the boundary` (6.5–10 s);
  - `Code value of this measurement · not an electron count` (12 s).
- **`state(t)`**: `{ v, code }`, with `code = floor(v + .5)`.

#### S08 The number returns to its place (11.77 s)
- **Picture and action**:
  - 0–3 s: the 128 card from S07 shrinks and drops into the protagonist cell's position in the RAW array. This is a logical position; do not draw it flying back to the photodiode;
  - 3–8 s: the other cells fill in with their code values in a ripple ordered by distance from the protagonist cell;
  - 7–11 s: the camera pulls back to show the full 20×11 RAW array (same position as in S01).
- **Required text**: `Bayer RAW` (top left), `One sample value per site`.
- **`state(t)`**: `{ filled: number of filled cells, selValue, values: all 220 code values }`.

#### S09 Why it is not a color photo yet (10.97 s)
- **Picture and action**:
  - The array shrinks and moves to the left;
  - On the right, a record card for the protagonist site appears with three rows: `R to be reconstructed` (dashed box), `G 128 measured` (solid), `B to be reconstructed` (dashed box);
  - At about 6.2 s an arrow appears: `Further image processing` → `Color photo`, ending at a thumbnail of the photo from S01. No algorithm is shown.
- **Required text**: `This site recorded`, `Measured`, `To be reconstructed`, `Further image processing`, `Color photo`.
- **`state(t)`**: `{ measured: {G: 128}, pending: ['R', 'B'] }`.

#### S10 The full loop (12.33 s)
- **Picture and action**:
  - 0.6–3.4 s: 5 nodes pop in one after another: `Light`, `Charge`, `Voltage`, `Number`, `RAW`. Node centers at x = 960 + (i − 2)·310, y = 420, size 170. Each node has a small icon (light wave, electron, voltmeter, the number 128, a 2×2 RGGB quad) in `--light`, `--e`, `--v`, `--ink` and `--g` respectively, with arrows between nodes. This is a signal chain, not one object morphing;
  - 3.7–7.3 s: the node chain moves up; the RAW array returns at 0.74× scale at y=300;
  - From 7.8 s: the photo glows through from behind its own code values; finally the title `How does light become a number?` settles.
- **Required text**: `Light`, `Charge`, `Voltage`, `Number`, `RAW`, `How does light become a number?` (11 s).

---

## Reproduction document section 8.2: Project assertions (`project_checks.py`)

**`REQUIRED_LABELS`**: take the "required text" of each scene above. Where a time is given in parentheses, check at that time; otherwise check at 60% of the scene's duration.

The assertions in **`run(page)`** are listed below; each scans the whole scene in 1/30 s steps:

| Name | Assertion |
|---|---|
| `s03_filter_passes_mostly_green` | In the side-view phase, `G > R > 0` and `G > B > 0` |
| `s04_electron_per_absorbed_photon` | `electrons == absorbed` at every moment; 8 at the end |
| `s05_curve_proportional` | `curveHeight / electrons` is constant (when electrons > 0); `electrons == 18` at the end of run 2 |
| `s06_charge_conserved` | `count == 18` at every moment |
| `s06_arrival_monotonic` | `arrived` never decreases; 0 for t < 3.2; 1 for t ≥ 11.0 |
| `s06_voltage_follows_charge` | `abs(voltageY − (360 + 300·arrived)) < 1e-6` |
| `s06_barrier_timing` | `barrierY == 470` for t ≤ 2.6; `barrierY == 628` for 3.4 ≤ t ≤ 10.0; 470 for t ≥ 10.6 |
| `s06_fd_fills` | `fdFloor == 720 − 70·arrivedRaw` and never increases |
| `s07_code_matches_bin` | `code == floor(v + .5)`; code changes only when v crosses `n + .5`; 128 at the end |
| `s08_same_values_as_s01` | `selValue == 128`; `values` exactly equal `RAW.cells()`; the whole array has exactly one 128 |
| `s09_record` | `measured.G == 128` and `pending` is `['R','B']` |

---

## Report requirements

When finished, report the following as described in section 9 of the reproduction document:
- the full `verification.json`;
- the path to the sheet of 3 keyframes per scene;
- any failed check, any design decision that deviates from this prompt, and anything not yet implemented.

Do not just say "done"; give evidence that can be checked.
