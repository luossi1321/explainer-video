---
name: explainer-video
description: 用代码逐帧生成动画视频：网页（HTML/SVG/CSS/Canvas）按时间绘制每一帧，无头浏览器截图，FFmpeg 编码，脚本自动验收版面、确定性和数值一致性；可选旁白、配乐和字幕。适用于科普讲解、原理/流程演示、数据可视化短片、产品机制演示、片头片尾等 motion graphics；横屏、竖屏、方形、透明背景、任意语言均可。触发词：“做一支讲解/科普/动画视频”“把这个过程做成动画”“code-generated video / motion graphics / explainer / 像 Claude 一样做视频”。Claude、Codex、Grok 通用，附带可直接复制的渲染引擎。
---

# 代码生成动画视频（explainer-video）

本 skill 让任何能写代码、跑命令的 Agent，都能用 Claude 的做法做出动画视频：不用剪辑软件，每一帧都是写出来的。已验证的成品是一支 127 秒、1080p30 的相机成像科普片，带旁白、字幕和配乐。引擎另外在竖屏、英文、29.97fps、外部图片素材、透明背景 ProRes 输出几种配置下实测通过。

## 适用范围
- **适合**：能用矢量图形、图表、文字和图片表达的动画，如原理讲解、流程演示、数据短片、产品机制、片头片尾。
- **不适合**：真人实拍剪辑、以现成视频素材为主的剪辑、写实 3D 渲染、纯幻灯片（用 html-slides / frontend-slides）。
- **不得复刻**具体已有作品的角色、美术或镜头，可以借鉴类型和手法。

## 必须遵守的核心（方法成立的前提）

1. **每一帧是时间的纯函数**：`render(T)` 不用计时器、CSS 动画/过渡、`Math.random`、`Date.now`；需要随机时用 `K.rng(固定种子)`。这样任何一帧都能单独重渲，两次出片逐字节相同。
2. **时间轴先行**：镜头时长和字幕（或旁白）的起止时间先定下来，画面和声音都按它对齐。
3. **画面由数值驱动**：每个镜头导出 `state(t)`，画面从它推出；画面背后的事实，如数量、因果、数值映射，用断言检查。
4. **版面不冲突**：标注不压在主要图形上、不超出安全区、不进字幕区，由 `check.py` 自动检查。
5. **概念与颜色一一对应**：用什么颜色由你决定，但一个概念全片只用一种颜色。
6. **边做边看**：每完成一个镜头，就出关键帧、亲眼看图、跑检查，然后再写下一个。没有通过检查，不说完成。

**以上之外的风格全部由你决定**：配色、字体、字号档位、动效风格、颗粒/暗角/渐暗带开不开、叙事结构、音乐风格。`references/method.md` 第 4、5 节给出的是经过验证的默认做法和建议，可以直接采用，也可以按题材另作设计。

## 工作流程（逐阶段推进，每阶段都有把关）

### 阶段 0　环境
- 需要 Python 3.11 以上，`pip install playwright pillow`，`python -m playwright install chromium`（有系统 Chrome 时会优先使用），以及 FFmpeg。
- 在受限沙箱中运行时设 `FILM_NO_SANDBOX=1`。找不到 FFmpeg 时设环境变量 `FFMPEG` / `FFPROBE`。
- **把关**：`ffmpeg -version` 和 `python -c "import playwright"` 都能运行。

### 阶段 1　规格（`film/SPEC.md`）
- 按 `references/project-prompt-template.md` 填写：主题与观众、画幅与帧率、语言与字幕方式、风格方向、镜头列表、素材清单和输出格式。
- 每个镜头写清：版面分区、动作与时间点、必须出现的文字、`state` 字段、与前后镜头的衔接。
- 示例见 `references/example-light-to-raw.md`。
- **把关**：把规格交给用户确认后，再写代码。用户已给出完整规格时，跳过确认。

### 阶段 2　搭架子
```sh
cp -R <本skill目录>/assets/engine film
python film/capture.py film sheet out/sheet      # 用示例镜头确认引擎能跑
```
- 编辑 `film/config.json`（画幅、帧率、语言、字幕方式、颗粒、背景、编码，见 method.md 第 2.1 节）和 `film/timeline.json`。
- 删掉示例镜头，为每个镜头放一个只显示编号的占位镜头，然后运行 `capture.py film video out/draft.mp4`，跑通全片。
- **把关**：帧数、时长、字幕时间都正确。

### 阶段 3　风格与共享数据
- 在 `web/style.css` 中定义本片的配色、字体和字号档位。引擎自带的灰色只是占位，必须替换。
- 在 `web/shared.js` 中写跨镜头共用的数据和资产。
- 外部素材放进 `web/assets/`，在规格中记下来源和许可。
- **把关**：用 `stills` 出一张图，亲眼确认风格符合规格。

### 阶段 4　逐个实现镜头（最重要）
先做最难、约束最多的镜头。每个镜头都走一遍下面的循环：

1. 写 `web/scenes/sNN_*.js`，包括 `build`、`render`、`state`。标注用 `K.label`（自动加 `data-label`），主要图形加 `data-obj`。
2. 在 `project_checks.py` 中补上这个镜头的 `REQUIRED_LABELS` 和断言。
3. 运行 `python film/capture.py film sheet out/sheet SNN`，输出 25%、55%、90% 三张关键帧，**打开图片亲眼检查**：
   - 有没有遮挡、截断，标注是否贴近对象；
   - 交接帧是否与相邻镜头衔接；
   - 风格是否与规格一致，有没有空洞或孤立的元素。
4. 运行 `python film/check.py film --quick`，确认 `overlap`、`safe_zone`、`labels` 和断言都通过。
5. 修到通过，再写下一个镜头。**禁止先把所有镜头写完再第一次渲染。**

### 阶段 5　（可选）旁白与配乐
按 `references/audio.md` 制作。有旁白时，时间轴以旁白为准，旁白改动后要回到阶段 2 重新核对时长。

### 阶段 6　出片与验收
```sh
python film/capture.py film video out/final.mp4 [--audio out/mix.wav]   # captions 为 burn 或 srt 时，同时输出 .srt
python film/check.py film out/final.mp4          # 写入 out/verification.json，失败时退出码为 1
```
- 再看一遍 `out/CONTACT_SHEET.png`，从头到尾播放一次。
- **把关**：`passed: true`，而且亲眼看过没有问题。

### 阶段 7　汇报
- 给出 `verification.json` 的结论、成片和拼图的路径；
- 列出偏离规格的决定、未实现的部分和已知问题；
- 只给出能核对的证据，不只说“完成”。

## 文件索引

| 路径 | 用途 |
|---|---|
| `assets/engine/` | 可直接复制的引擎：`capture.py`、`check.py`、`project_checks.py` 模板、`config.json`、`timeline.json`、`web/`（lib/main/style/index 和示例镜头） |
| `references/method.md` | 详细契约：配置项、镜头接口、检查接口、渲染技术与素材、默认风格、版面规则、检查项、已知坑 |
| `references/project-prompt-template.md` | 项目规格模板 |
| `references/example-light-to-raw.md` | 真实项目规格示例 |
| `references/audio.md` | 旁白适配算法、配乐合成与混音 |

## 常见失败（务必避开）

- 数据都对，但标题被图形盖住、被画面边缘截断。对策：按版面分区放置，并运行 `overlap` / `safe_zone` 检查。
- 放大的元素挡住相邻元素。对策：让邻居让位，或把放大的元素抬离原来那一行。
- 镜头交接时画面只剩一根孤线。对策：交接过程中保留参照物。
- 一口气写完所有镜头才第一次渲染，问题到最后集中爆发。对策：严格执行阶段 4 的循环。
- 用了 CSS transition、`Math.random` 或会自己播放的 `<video>`，导致两次出片不一致。
- 字幕区放了画面内容。对策：内容放在 `config.caption_y` 以上。
