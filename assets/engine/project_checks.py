"""Project assertions (filled in by each project). check.py loads this file automatically.

REQUIRED_LABELS: [(scene id, seconds within the scene, text that must appear), ...]
run(page, scenes): returns {assertion name: bool}. Read a scene's numeric state via page.evaluate("STATE('S01', t)"),
scan the scene in 1/fps steps and assert. Assert only the facts behind the picture (conservation, cause and effect, consistent values),
never pixels.
"""

REQUIRED_LABELS = [
    ('S01', 1.5, 'Example: a growing block'),
]


def scan(page, scene):
    """Return the state of every frame in the scene (fps from config.json; fractional rates supported)."""
    return page.evaluate(
        "([id, dur]) => { const f = CONFIG.fps_float, n = Math.round(dur * f);"
        " return Array.from({length: n}, (_, i) => STATE(id, i / f)); }",
        [scene['id'], scene['duration']])


def run(page, scenes):
    out = {}
    st = scan(page, scenes['S01'])
    ks = [s['k'] for s in st]
    out['s01_grows_monotonic'] = all(a <= b + 1e-9 for a, b in zip(ks, ks[1:])) and ks[-1] == 1
    return out
