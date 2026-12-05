// 跨镜头共用的数据与资产（例如片头的图和片尾的同一份数据）。
// 图像可以程序绘制，也可以使用 web/assets/ 中来源和许可明确的素材（见 method.md 第 2.4 节）。
// 随机一律用 K.rng(固定种子)；CSS 背景图等非 <img> 素材请在这里预加载。
'use strict';

const SHARED = {};
window.SHARED = SHARED;
