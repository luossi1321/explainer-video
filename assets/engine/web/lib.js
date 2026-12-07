// Deterministic animation helpers: every frame is a pure function of time.
// No timers, Math.random or Date.now, and no state kept between frames.
'use strict';

const CFG = window.CONFIG || {};
const K = {
  W: CFG.width || 1920, H: CFG.height || 1080, FPS: CFG.fps_float || 30,
  clamp: (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  mix: (a, b, k) => a + (b - a) * k,
  // Rises linearly from 0 to 1 as t goes from t0 to t1: defines when an action happens
  ramp(t, t0, t1) { return t1 > t0 ? K.clamp((t - t0) / (t1 - t0)) : +(t >= t0); },
  smooth(x) { x = K.clamp(x); return x * x * (3 - 2 * x); },
  outCubic(x) { x = K.clamp(x); return 1 - (1 - x) ** 3; },
  inOutCubic(x) { x = K.clamp(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; },
  outExpo(x) { x = K.clamp(x); return x === 1 ? 1 : 1 - 2 ** (-10 * x); },
  inOutSine(x) { x = K.clamp(x); return -(Math.cos(Math.PI * x) - 1) / 2; },

  // Damped-spring step response starting at t0. freq is in Hz; damping < 1 gives a slight overshoot.
  spring(t, t0, freq = 1.6, damping = .72) {
    const x = t - t0;
    if (x <= 0) return 0;
    const w = 2 * Math.PI * freq, z = damping, wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + (z * w / wd) * Math.sin(wd * x));
  },
  // Spring in, then spring out (for elements that leave the frame)
  inOut(t, tin, tout, freq = 1.8) {
    return K.spring(t, tin, freq, .8) * (1 - K.spring(t, tout, freq * 1.2, .95));
  },

  // Reproducible pseudo-random numbers (mulberry32). The same seed always gives the same sequence.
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
  // Standard entrance: opacity, upward shift and blur transition together
  reveal(e, k, { dy = 18, blur = 10, scale = 0 } = {}) {
    e.style.opacity = K.clamp(k);
    const off = (1 - k) * dy, s = 1 - (1 - k) * scale;
    e.style.transform = `translateY(${off}px) scale(${s})`;
    e.style.filter = k < .999 ? `blur(${(1 - K.clamp(k)) * blur}px)` : 'none';
  },
  // Glow filter. Must use userSpaceOnUse, otherwise horizontal or vertical lines disappear.
  glow(defs, id, sd = 6) {
    const f = K.svg('filter', { id, filterUnits: 'userSpaceOnUse', x: -400, y: -400,
      width: K.W + 800, height: K.H + 800 }, defs);
    K.svg('feGaussianBlur', { stdDeviation: sd, result: 'b' }, f);
    const m = K.svg('feMerge', {}, f);
    K.svg('feMergeNode', { in: 'b' }, m); K.svg('feMergeNode', { in: 'SourceGraphic' }, m);
    return f;
  },
  // SVG label text: adds data-label automatically so the checker can verify presence and occlusion
  label(parent, x, y, text, { size = 34, fill = 'var(--ink)', weight = 500, anchor = 'middle' } = {}) {
    const e = K.svg('text', { x, y, fill, 'font-size': size, 'font-weight': weight,
      'text-anchor': anchor, 'font-family': 'var(--font)', 'data-label': '' }, parent);
    e.textContent = text;
    return e;
  },
};

window.K = K;
