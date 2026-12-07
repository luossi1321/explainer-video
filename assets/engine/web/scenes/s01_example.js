// S01 example scene: shows how to write build / render / state and how to use data-label and data-obj.
// Replace it with your own scenes; file names start with the lower-case scene id (s01_*.js).
'use strict';

scene('S01', (() => {
  const BOX = [660, 330, 600, 300];             // key object: x, y, w, h
  const GROW = [0.6, 2.2];                      // time span in which the object grows (s)

  // pure function: depends only on t, never reads the DOM
  function state(t) {
    const k = K.outCubic(K.ramp(t, ...GROW));
    return { k, width: BOX[2] * k };
  }

  function build(root) {
    const svg = K.svg('svg', { class: 'full', viewBox: `0 0 ${K.W} ${K.H}` }, root);
    const defs = K.svg('defs', {}, svg);
    K.glow(defs, 'g1', 8);
    const bar = K.svg('rect', { x: BOX[0], y: BOX[1], height: BOX[3], rx: 18,
      fill: 'var(--accent-2)', filter: 'url(#g1)', 'data-obj': 'example-block' }, svg);
    const title = K.label(svg, K.W / 2, 240, 'Example: a growing block', { size: 46 });
    const note = K.label(svg, K.W / 2, 700, 'Labels sit outside the object, never on top of it', { size: 26, fill: 'var(--ink-3)' });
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
