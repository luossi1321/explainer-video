// 场景注册与逐帧入口 window.render(T)（T 为全片秒数）。
// 另外暴露 STATE / LABELS / OBJECTS / OVERLAPS，供 check.py 做数值与版面检查。
'use strict';

const SCENES = {};
function scene(id, def) { SCENES[id] = def; }   // def = { build(root, s) → ctx, render(ctx, t, s), state(t) }

(function () {
  const stage = document.getElementById('stage');
  const caption = document.getElementById('caption');
  const scrim = document.getElementById('scrim');
  const grain = document.getElementById('grain');
  const timeline = window.TIMELINE;
  const cfg = window.CONFIG || {};
  const burn = (cfg.captions || 'burn') === 'burn';   // srt / none 时不在画面上显示字幕
  const useScrim = burn && cfg.scrim !== false;
  const useGrain = cfg.grain !== false;
  const built = {};
  if (!burn) caption.style.display = 'none';
  if (!useScrim) scrim.style.display = 'none';
  if (!useGrain) grain.style.display = 'none';

  // 静态胶片颗粒：固定种子生成一次，每帧只按帧号平移
  if (useGrain) (function makeGrain() {
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const g = c.getContext('2d'), img = g.createImageData(256, 256), r = K.rng(11);
    for (let i = 0; i < img.data.length; i += 4) {
      const v = 128 + (r() - .5) * 255;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    grain.style.backgroundImage = `url(${c.toDataURL()})`;
  })();

  function captionAt(s, t) {
    for (const c of s.clips || []) {
      const a = c.local_start, b = c.local_end;
      if (t >= a - .15 && t <= b + .15) {
        const k = Math.min(K.smooth(K.ramp(t, a - .15, a + .1)), 1 - K.smooth(K.ramp(t, b - .05, b + .15)));
        return [c.subtitle, k];
      }
    }
    return [null, 0];
  }

  window.render = function (T) {
    let s = timeline[timeline.length - 1];
    for (const x of timeline) if (T >= x.start && T < x.end) { s = x; break; }
    const t = T - s.start;
    for (const id in built) built[id].root.style.display = id === s.id ? 'block' : 'none';
    const def = SCENES[s.id];
    if (def) {
      if (!built[s.id]) {
        const root = K.el('div', 'scene', stage);
        built[s.id] = { root, ctx: def.build(root, s) || {} };
      }
      built[s.id].root.style.display = 'block';
      def.render(built[s.id].ctx, t, s);
    }
    if (burn) {
      const [text, k] = captionAt(s, t);
      caption.textContent = text || '';
      caption.style.opacity = k;
      // 渐暗带只随字幕出现；cfg.scrim_idle 为无字幕时的底色强度（默认 0）
      if (useScrim) scrim.style.opacity = (cfg.scrim_idle || 0) + (1 - (cfg.scrim_idle || 0)) * k;
    }
    if (useGrain) {
      const r = K.rng(Math.floor(T * K.FPS + 1e-6) + 1);
      grain.style.transform = `translate(${Math.floor(r() * 64)}px, ${Math.floor(r() * 64)}px)`;
    }
    return s.id;
  };

  window.SCENE_IDS = () => Object.keys(SCENES);
  window.STATE = (id, t) => (SCENES[id] && SCENES[id].state) ? SCENES[id].state(t) : null;

  // 有效透明度 = 自身及全部祖先透明度之积；display:none 或 visibility:hidden 视为不可见
  function effective(e) {
    let op = 1;
    for (let n = e; n && n.nodeType === 1; n = n.parentNode) {
      const cs = getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility === 'hidden') return 0;
      op *= +cs.opacity;
    }
    return op;
  }
  function collect(sel, kind) {
    const out = [];
    for (const e of document.querySelectorAll(sel)) {
      const op = effective(e);
      if (op <= .05) continue;
      const b = e.getBoundingClientRect();
      if (b.width < 1 || b.height < 1) continue;
      out.push({ e, kind, op, text: (e.getAttribute('data-obj') || e.textContent || '').trim(),
                 box: { x: b.x, y: b.y, w: b.width, h: b.height } });
    }
    return out;
  }
  const plain = xs => xs.map(({ e, ...rest }) => rest);
  window.LABELS = () => plain(collect('[data-label]', 'label'));
  window.OBJECTS = () => plain(collect('[data-obj]', 'obj'));

  // 版面冲突：标注与标注、标注与主要图形对象之间的遮挡。
  // 互为祖先/后代（如卡片里的文字）或任一方带 data-allow-overlap 的不算。
  window.OVERLAPS = (minOp = .3, captionY = 1e9, minArea = 4) => {
    const labels = collect('[data-label]', 'label').filter(x => x.op > minOp && x.box.y < captionY);
    const objs = collect('[data-obj]', 'obj').filter(x => x.op > minOp);
    const hit = (a, b) => {
      const w = Math.min(a.box.x + a.box.w, b.box.x + b.box.w) - Math.max(a.box.x, b.box.x);
      const h = Math.min(a.box.y + a.box.h, b.box.y + b.box.h) - Math.max(a.box.y, b.box.y);
      return w > 0 && h > 0 ? w * h : 0;
    };
    const skip = (a, b) => a.e.contains(b.e) || b.e.contains(a.e) ||
      a.e.closest('[data-allow-overlap]') || b.e.closest('[data-allow-overlap]');
    const found = [];
    const pairs = [];
    for (let i = 0; i < labels.length; i++) for (let j = i + 1; j < labels.length; j++) pairs.push([labels[i], labels[j]]);
    for (const a of labels) for (const b of objs) pairs.push([a, b]);
    for (const [a, b] of pairs) {
      if (skip(a, b)) continue;
      const area = hit(a, b);
      if (area > minArea) found.push({ a: a.text, b: b.text, kinds: a.kind + '/' + b.kind, area: Math.round(area) });
    }
    return found;
  };

  // 安全区：标注不得超出 [x0, y0, x1, y1]
  window.OUT_OF_SAFE = (safe) => collect('[data-label]', 'label')
    .filter(x => x.op > .3 && (x.box.x < safe[0] || x.box.y < safe[1] ||
      x.box.x + x.box.w > safe[2] || x.box.y + x.box.h > safe[3]))
    .map(x => ({ text: x.text, box: x.box }));
})();
