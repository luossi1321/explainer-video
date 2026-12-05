// S01 示例镜头：演示 build / render / state 的写法，以及 data-label、data-obj 的用法。
// 新项目把它替换为自己的镜头；文件名以镜头 id 小写开头（s01_*.js）。
'use strict';

scene('S01', (() => {
  const BOX = [660, 330, 600, 300];             // 主要对象：x, y, w, h
  const GROW = [0.6, 2.2];                      // 对象生长的时间段（秒）

  // 纯函数：只由 t 决定，不读 DOM
  function state(t) {
    const k = K.outCubic(K.ramp(t, ...GROW));
    return { k, width: BOX[2] * k };
  }

  function build(root) {
    const svg = K.svg('svg', { class: 'full', viewBox: `0 0 ${K.W} ${K.H}` }, root);
    const defs = K.svg('defs', {}, svg);
    K.glow(defs, 'g1', 8);
    const bar = K.svg('rect', { x: BOX[0], y: BOX[1], height: BOX[3], rx: 18,
      fill: 'var(--accent-2)', filter: 'url(#g1)', 'data-obj': '示例方块' }, svg);
    const title = K.label(svg, K.W / 2, 240, '示例：一个会生长的方块', { size: 46 });
    const note = K.label(svg, K.W / 2, 700, '标注放在对象外侧，不与对象重叠', { size: 26, fill: 'var(--ink-3)' });
    return { bar, title, note };
  }

  function render(x, t) {
    const s = state(t);
    K.set(x.bar, { width: Math.max(1, s.width) });
    K.reveal(x.title, K.spring(t, 0.2, 1.4, .8));
    K.reveal(x.note, K.spring(t, 1.6, 1.4, .8));
  }

  return { build, render, state };
})());
