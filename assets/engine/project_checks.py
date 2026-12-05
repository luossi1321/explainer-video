"""项目断言（由每个项目自己填写）。check.py 会自动加载本文件。

REQUIRED_LABELS：[(镜头 id, 镜头内秒数, 必须出现的文字), ...]
run(page, scenes)：返回 {断言名: bool}。通过 page.evaluate("STATE('S01', t)") 读取镜头的数值状态，
在镜头内按 1/fps 步长扫描并断言。只断言画面背后的“事实”（数量守恒、因果关系、数值一致），
不要断言像素。
"""

REQUIRED_LABELS = [
    ('S01', 1.5, '示例：一个会生长的方块'),
]


def scan(page, scene):
    """返回镜头内每一帧的 state 列表（帧率取自 config.json，支持小数帧率）。"""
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
