# 方法与契约（详细参考）

本文件是 SKILL.md 的详细展开：渲染原理、引擎接口、设计规范、版面规则、检查项和已知坑。写代码前通读一遍；之后按需查阅。

---

## 1. 渲染原理

```
config.json + timeline.json + overrides.json(可选)
        │  capture.py 生成 web/timeline.js（window.CONFIG / window.TIMELINE）
        ▼
web/index.html ── lib.js → main.js → shared.js → scenes/*.js
        │  Playwright 驱动无头 Chromium：for 帧号 f：render(f/fps) → 截图
        ▼
PNG 管道 → FFmpeg（编码由 config.output 决定，默认 H.264 mp4）→ out/*.mp4（+ .srt）
        │
check.py ── 视频检查 + 页面检查 + project_checks.py 中的项目断言 → verification.json
```

- **画面只由时间决定**：`window.render(T)` 是唯一入口。禁止 `setTimeout`、`setInterval`、`requestAnimationFrame`、CSS animation/transition、`Math.random`、`Date.now`，也不在帧与帧之间保存状态。需要随机时用 `K.rng(固定种子)`。
- **好处**：
  - 任何一帧都能单独重渲，改一个镜头不必重出整片；
  - 截图慢也不会掉帧；
  - 同一时刻的结果逐字节相同，可以自动比对。
- **成熟替代方案**：同样原理的开源框架是 Remotion（React + TSX，`useCurrentFrame()`）。本引擎不依赖 Node，几个文件就能跑；如果项目已有 Node/React 环境、需要实时预览，也可以改用 Remotion，但本文的设计规范、版面规则和检查方法同样适用。

---

## 2. 项目目录与文件契约

```text
film/
├── config.json           画布、帧率、字幕区、安全区
├── timeline.json         时间轴（见第 3 节）
├── overrides.json        可选：{"S07_02": "修订后的字幕"}
├── project_checks.py     必需标注 + 项目断言
├── capture.py, check.py  引擎（从 assets/engine 复制，一般不改）
└── web/
    ├── index.html        舞台骨架；镜头脚本标签由 capture.py 自动生成
    ├── style.css         设计规范
    ├── lib.js, main.js   引擎（一般不改）
    ├── shared.js         跨镜头共用的数据与资产
    └── scenes/sNN_名称.js 每个镜头一个文件，按文件名顺序加载
```

### 2.1 `config.json`

| 字段 | 默认 | 含义 |
|---|---|---|
| `width`, `height` | 1920, 1080 | 画布，横屏、竖屏、方形任意 |
| `fps` | 30 | 整数，或 `"30000/1001"`、`29.97`、`23.976` 这类小数帧率 |
| `lang` | `"zh-CN"` | 写入 `<html lang>`，影响字体回退和断行；字体在 `style.css` 的 `--font` 中按语言调整 |
| `captions` | `"burn"` | `burn`：烧录进画面并导出 .srt；`srt`：只导出 .srt；`none`：不要字幕 |
| `caption_y` | 自动 | 字幕区上沿。烧录字幕时默认为画布高度的 83.5%，否则等于画布底边 |
| `safe` | 自动 | 标注安全区 [x0, y0, x1, y1]。默认四边各留约 2–3%，烧录字幕时下沿避开字幕区 |
| `grain` | true | 胶片颗粒 |
| `scrim` | true | 字幕下方渐暗带，只随字幕出现；`scrim_idle` 可设无字幕时的底色强度 |
| `background` | `"opaque"` | `transparent`：截图保留透明，默认改用 ProRes 4444（`.mov`），用于叠加到其他视频上 |
| `output` | H.264 | `{codec, pix_fmt, crf, preset, extra}`，原样传给 FFmpeg。例如 webm 用 `{"codec":"libvpx-vp9","pix_fmt":"yuv420p","crf":30,"preset":null,"extra":["-b:v","0"]}` |

字幕的位置和字号按画布比例自动计算（`style.css` 中的 `#caption` 用 `--W`、`--H` 换算）。

### 2.2 镜头接口

```js
scene('S06', (() => {
  const PPD = [300, 650, 650], TX_OPEN = [2.6, 3.4];    // 关键常量集中写在顶部
  function state(t) { ... return { arrived, voltageY }; } // 纯函数，不读 DOM
  function build(root, s) { ... return ctx; }             // 只调用一次：建好全部节点
  function render(ctx, t, s) { ... }                       // 每帧调用：只改属性
  return { build, render, state };
})());
```

- `render` 只改位置、透明度、路径 `d`、文字等属性，不新增或删除节点。
- **画面必须从 `state(t)` 推出**：例如电压表的位置由 `state(t).voltageY` 决定，而不是另算一遍。这样断言 `state` 就等于断言画面。
- **标注**：说明文字加 `data-label`（SVG 文字用 `K.label(...)` 会自动加上）。
- **主要图形**：需要参加遮挡检查的图形对象（卡片、方格网、节点、主体图形）加 `data-obj="名称"`。
  `data-obj` 要标在**紧贴的形状**上（柱子本身、卡片矩形），不要标在整组图表上：组的包围盒会把坐标轴范围、柱子上方的空白都算进去，放在空白处的数值标注会被误判为遮挡。
- **允许的叠放**：卡片里的文字是卡片的子元素，不算遮挡；确属设计需要的叠放，在容器上加 `data-allow-overlap`，并在汇报中说明理由。

### 2.3 页面暴露的检查接口（`main.js`）

| 接口 | 返回 |
|---|---|
| `render(T)` | 当前镜头 id |
| `SCENE_IDS()` | 已实现的镜头 |
| `STATE(id, t)` | 该镜头 `state(t)` |
| `LABELS()` / `OBJECTS()` | 可见标注 / 图形：文字、有效透明度、包围盒 |
| `OVERLAPS(minOp, captionY)` | 标注与标注、标注与图形之间的遮挡列表 |
| `OUT_OF_SAFE(safe)` | 超出安全区的标注 |

有效透明度等于自身及全部祖先透明度之积；`display:none` 视为不可见。

### 2.4 渲染技术与外部素材

- **HTML / SVG / CSS**：首选，矢量清晰，标注可以参加自动检查。
- **Canvas 2D**：适合大量粒子、像素和图表。在 `render(t)` 中同步画完整帧；随机数用 `K.rng`。画在 Canvas 里的文字不会被 `LABELS()` 识别，需要参加检查的标注仍用 SVG/HTML 文字，叠在 Canvas 上面。
- **WebGL / three.js**：可以用，但须满足三点：
  1. 创建上下文时设 `preserveDrawingBuffer: true`；
  2. 在 `render(t)` 中按 t 设置相机和物体，再同步调用 `renderer.render()`；
  3. 不用 `THREE.Clock`、物理引擎的实时步进或 `requestAnimationFrame`。
  
  无头浏览器通常用软件渲染，速度较慢。本 skill 未实测 WebGL，用之前先跑 `determinism` 检查。
- **外部素材**：可以使用用户提供的或许可明确的图片、SVG、字体和 Logo，放在 `web/assets/`，在规格的素材清单里记下来源和许可。
  - 位图用 `<img>`：引擎每帧会等待图片解码完再截图，不会缺帧。CSS 背景图和 SVG `<image>` 不在等待范围内，需要先在 `shared.js` 里用 `<img>` 预加载。
  - **视频素材**不要用 `<video>` 直接播放，因为播放进度不受 `render(t)` 控制。先用 FFmpeg 抽成图片序列，按帧号显示对应图片。
  - 不得使用来源不明、许可不清的素材。

---

## 3. 时间轴

```json
[{ "id": "S01", "number": 1, "start": 0.0, "duration": 9.3667, "end": 9.3667, "frames": 281,
   "clips": [{ "id": "S01_01", "subtitle": "……", "local_start": 0.5, "local_end": 3.32 }] }]
```

- 镜头首尾相接：上一镜头的 `end` 等于下一镜头的 `start`。
- `frames = round(duration × fps)`，全片帧数等于各镜头帧数之和。
- `local_start` / `local_end` 是镜头内秒数，同一镜头内的字幕按时间排列、互不重叠。
- **有旁白时**，时间轴由旁白决定：先合成旁白，量出每句时长，再排时间轴（见 `audio.md`）。**没有旁白时**，按阅读速度估算，再加上动作所需的时间：中文约每秒 4–5 字，英文约每秒 2.5–3 个词，其他语言按同等阅读负担折算。

---

## 4. 默认风格（可直接采用，也可另作设计）

本节是在已验证成品中用过的做法，**不是硬性规定**。只有“概念与颜色一一对应”和“文字可读”是必须的。

### 4.1 颜色
- 配色不设限：深色或浅色、冷色或暖色、高饱和或低饱和，由 agent 按主题、观众和风格决定，也可以采用用户或品牌指定的配色。
- 颜色都写成 `style.css` 中 `:root` 的变量，镜头只引用变量。引擎自带的灰色只是占位。
- **每个概念固定一种颜色**（必须）。例如某支片里电子永远是青色、电压永远是橙色，观众就不用重新认。
- 文字与背景对比要足够，字幕在任何画面上都看得清（必须）。

### 4.2 字体与字号
- 字体按语言选择，写在 `--font` 中。
- 字号档位建议少而固定。引擎默认的 64、34、26 和字幕约为画布短边的 4% 只是起点，可按画幅和风格调整。

### 4.3 分层
- 从下到上依次为：背景（`#ground`）、镜头（`#stage .scene`）、颗粒（`#grain`）、字幕渐暗带（`#scrim`）、字幕（`#caption`）。
- 环境光、暗角、颗粒、渐暗带都可以通过 `config.json` 或 CSS 变量关闭，或改成别的颜色。

### 4.4 可选的质感手法
- **入场**：弹簧（`K.spring`），或透明度、位移、模糊同时过渡（`K.reveal`）。也可以按风格改用线性、阶跃或手绘式的动效。
- **层次**：发光（`K.glow`）、面板描边和渐变、景深虚化（`filter: blur()`）。
- **空间感**：CSS 3D（`perspective`、`rotateX/Y`、`translateZ`）。

### 4.5 动画写法

```js
值 = K.mix(起点, 终点, 缓动(K.ramp(t, 开始秒, 结束秒)))
```

- 多个对象依次出发时，第 rank 个的开始时间写成 `t0 + 间隔 × rank`，不用随机数。
- 路径动画可以用贝塞尔曲线；微小抖动用正弦叠加，并随动作开始逐渐减弱为 0。

---

## 5. 版面与叙事规则（从测试中总结的教训）

一次独立复现测试中，执行者把数据和物理都做对了，但出现了标题被方格盖住、标题被画面顶边截断、放大的卡片挡住相邻数字、括号和标签分离、交接时只剩一条孤线等问题。下面第 1–5 条是版面规则，必须遵守，其中一部分由 `check.py` 自动检查；第 6–9 条是叙事建议，按题材取舍。

1. **先分区再画**：每个镜头先写出版面分区，即每块内容的矩形范围，例如“标题区 y 60–140；主图 x 200–1300；仪表 x 1400–1800；注释区 y 760–860”。标注放在分区里，不压在图形上。
2. **镜头推拉时，标注跟着重排**：推近或放大会让图形扩张，必须在同一时段把标注移开或淡出，并确认它在任一时刻都不与图形重叠。
3. **标注贴近对象**：标签和它指向的对象要相邻或用引线相连。括号、刻度、数值标注要贴着被测量的东西，不能隔着另一个元素。
4. **放大不挤邻居**：选中的卡片放大时，要么相邻卡片让位（左右移开），要么选中卡片向上抬离同一行。
5. **交接要有上下文**：写出每个镜头最后一帧和下一镜头第一帧的画面状态。过渡中至少保留一个参照物（坐标轴、容器或同一对象），不要只剩孤立的线条。
6. **（建议）用一个主角对象串起全片**：适合讲“过程”的片子；数据短片、产品介绍等可以按别的结构组织。例如一个像素、一个数值，全片跟着它走，首尾共用 `shared.js` 中的同一份数据。
7. **（建议）因果关系由数值驱动**：因果关系写进 `state()`，例如“电压只随实际到达的电荷变化”，并用断言检查。
8. **（建议）一处一事**：同一时刻只讲一件事。新标注出现前，旧标注在同一区域先淡出。
9. **（建议）写明边界**：画面内容是示意或举例时，在画面上注明（如“示意”“教学示例”），避免误导观众。

---

## 6. 检查项（`check.py`）

| 检查 | 内容 |
|---|---|
| `format` | 分辨率、帧率（支持小数帧率）、帧数（用 `-count_frames` 实际数出）、时长与时间轴一致 |
| `subtitles` | `captions` 为 burn 或 srt 时，视频旁有 .srt 文件 |
| `decode` | 完整解码无错误 |
| `black` | `blackdetect=d=0.25:pix_th=0.02` 无区间（透明背景时跳过） |
| `audio` | 有音轨时，音画长度一致 |
| `determinism` | 同一时刻渲染两次，PNG 字节相同 |
| `labels` | `REQUIRED_LABELS` 中的文字在指定时刻都能找到 |
| `overlap` | 每 0.2 秒抽查，标注与标注、标注与图形之间无遮挡 |
| `safe_zone` | 标注不超出安全区 |
| `project.*` | `project_checks.run()` 中的项目断言 |
| `pageerror` | 全程无 JS 报错 |

- 用法：`check.py FILM VIDEO`；只查页面时用 `check.py FILM --quick`，写镜头时随时可跑。
- **断言写法**：只断言画面背后的事实，例如守恒（`count == 18`）、单调（`arrived` 不减）、函数关系（`voltageY == 360 + 300·arrived`）、离散映射（`code == floor(v + .5)`）、跨镜头一致（S08 的数值等于 S01 的）。不要断言像素。

---

## 7. 已知坑

| 现象 | 原因与对策 |
|---|---|
| 水平或垂直的 SVG 线条加了滤镜或渐变后消失 | 包围盒为零。滤镜和直线上的渐变一律用 `userSpaceOnUse`（`K.glow` 已处理） |
| 首帧字体不对 | 截图前要等 `document.fonts.ready`（引擎已处理） |
| 中英文混排时标点上浮 | 不要自己把文字画成位图，交给浏览器排版 |
| 沙箱中 Chromium 启动失败 | 设 `FILM_NO_SANDBOX=1`，只加载本地文件 |
| 找不到 FFmpeg | 设环境变量 `FFMPEG` / `FFPROBE`，或把它们放进 PATH |
| 出片慢 | 每帧一次截图约 0.1–0.2 秒。写镜头阶段只出关键帧（`stills` / `sheet`），最后再出整片 |
| CSS 动画导致两次渲染结果不同 | 禁止 transition 和 animation，所有变化都由 `render(t)` 设定 |
| 外部图片偶尔缺帧 | 用 `<img>`，引擎会等它解码；CSS 背景图需要先预加载 |
| `<video>` 素材每次出片都不一样 | 抽成图片序列，按帧号显示 |
| 柱顶数值被误报遮挡 | `data-obj` 标在了整组图表上；改标在柱子本身 |
| 3D 变换后包围盒偏大 | `getBoundingClientRect` 返回的是变换后的外接矩形。倾斜平面上的标注，放到平面外的固定位置 |
