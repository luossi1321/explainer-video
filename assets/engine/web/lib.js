// 确定性动画工具：每一帧都是时间的纯函数。
// 禁止计时器、Math.random、Date.now，也不在帧与帧之间保存状态。
'use strict';

const CFG = window.CONFIG || {};
const K = {
  W: CFG.width || 1920, H: CFG.height || 1080, FPS: CFG.fps_float || 30,
  clamp: (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  mix: (a, b, k) => a + (b - a) * k,
  // t 在 t0→t1 之间线性升到 1：用来定义“某个动作何时发生”
  ramp(t, t0, t1) { return t1 > t0 ? K.clamp((t - t0) / (t1 - t0)) : +(t >= t0); },
  smooth(x) { x = K.clamp(x); return x * x * (3 - 2 * x); },
  outCubic(x) { x = K.clamp(x); return 1 - (1 - x) ** 3; },
  inOutCubic(x) { x = K.clamp(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; },
  outExpo(x) { x = K.clamp(x); return x === 1 ? 1 : 1 - 2 ** (-10 * x); },
  inOutSine(x) { x = K.clamp(x); return -(Math.cos(Math.PI * x) - 1) / 2; },

  // 阻尼弹簧阶跃响应，从 t0 起步。freq 为频率（Hz），damping<1 时有轻微回弹。
  spring(t, t0, freq = 1.6, damping = .72) {
    const x = t - t0;
    if (x <= 0) return 0;
    const w = 2 * Math.PI * freq, z = damping, wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + (z * w / wd) * Math.sin(wd * x));
  },
  // 弹入、弹出（用于会离场的元素）
  inOut(t, tin, tout, freq = 1.8) {
    return K.spring(t, tin, freq, .8) * (1 - K.spring(t, tout, freq * 1.2, .95));
  },

  // 可复现的伪随机数（mulberry32）。同一种子永远得到同一序列。
  rng(seed) {
    return () => {
      seed |= 0; seed = seed + 0x6D2B79F5 | 0;
      let r = Math.imul(seed ^ seed >>> 15, 1 | seed);
      r = r + Math.imul(r ^ r >>> 7, 61 | r) ^ r;
      return ((r ^ r >>> 14) >>> 0) / 4294967296;
    };
  },

  el(tag, cls, parent, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html !== undefined) e.innerHTML = html;
    if (parent) parent.appendChild(e);
    return e;
  },
  svg(tag, attrs = {}, parent) {
    const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  },
  set(e, attrs) { for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); },
  css(e, props) { Object.assign(e.style, props); },
  // 统一入场方式：透明度、上移、模糊同时过渡
  reveal(e, k, { dy = 18, blur = 10, scale = 0 } = {}) {
    e.style.opacity = K.clamp(k);
    const off = (1 - k) * dy, s = 1 - (1 - k) * scale;
    e.style.transform = `translateY(${off}px) scale(${s})`;
    e.style.filter = k < .999 ? `blur(${(1 - K.clamp(k)) * blur}px)` : 'none';
  },
  // 发光滤镜。必须用 userSpaceOnUse，否则水平或垂直直线会消失。
  glow(defs, id, sd = 6) {
    const f = K.svg('filter', { id, filterUnits: 'userSpaceOnUse', x: -400, y: -400,
      width: K.W + 800, height: K.H + 800 }, defs);
    K.svg('feGaussianBlur', { stdDeviation: sd, result: 'b' }, f);
    const m = K.svg('feMerge', {}, f);
    K.svg('feMergeNode', { in: 'b' }, m); K.svg('feMergeNode', { in: 'SourceGraphic' }, m);
    return f;
  },
  // SVG 标注文字：自动加 data-label，供检查脚本核对是否齐全、是否被遮挡
  label(parent, x, y, text, { size = 34, fill = 'var(--ink)', weight = 500, anchor = 'middle' } = {}) {
    const e = K.svg('text', { x, y, fill, 'font-size': size, 'font-weight': weight,
      'text-anchor': anchor, 'font-family': 'var(--font)', 'data-label': '' }, parent);
    e.textContent = text;
    return e;
  },
};

window.K = K;
