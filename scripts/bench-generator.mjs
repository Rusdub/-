// Быстрый тест генератора в Node: синтетическая «надпись» из штрихов, все стили.
import { generate } from '../src/engine/generator.js';
import { soupVolume } from '../src/engine/parts.js';
import { dilationFor } from '../src/engine/grid.js';

function synth(R, C) {
  const ink = new Uint8Array(R * C);
  const seg = (x0, y0, x1, y1, w) => {
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy)));
      if (Math.hypot(c - x0 - t * dx, r - y0 - t * dy) < w) ink[r * C + c] = 1;
    }
  };
  const pad = 10, base = R - pad;
  seg(30, base, 30, 25, 4); seg(55, base, 55, 30, 4); seg(80, base, 80, 20, 4); seg(20, base, C - 20, base, 4);
  seg(110, base, 140, 60, 4); seg(140, 60, 170, base, 4); seg(C - 40, base, C - 40, 40, 5);
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (Math.hypot(c - 150, r - 30) < 6) ink[r * C + c] = 1; // точка
  return ink;
}
const R = 130, C = 230, wordH = 400, cell = wordH / (R - 20);
for (const style of (process.env.STYLES || 'tree,bonsai,branch,coral,roots,bird,stone,wave,ribbon').split(',')) {
  const ink = synth(R, C);
  const lampDiam = +(process.env.LAMP || 8), s0 = 0.42, pen = lampDiam * (1 - s0) / s0;
  const dilMM = dilationFor(ink, R, C, cell, pen, wordH);
  const out = generate({ params: { style, lush: 0.6, seed: 7, s0, D: 900, lampX: -120, lampY: 30, Wb: 30, lampDiam, wordX: 0, dilMM }, R, C, cell, ink });
  const m = out.msg.metrics;
  console.log(style.padEnd(7), `${m.ms} ms (field ${m.msField})`, 'IoU', (m.iou * 100).toFixed(1), 'extra', (m.extra * 100).toFixed(1), 'miss', (m.miss * 100).toFixed(1),
    'vol', m.vol.toFixed(1), 'ped', m.pedVol.toFixed(1), 'leaf', m.leafVol.toFixed(2), 'twig', m.twigVol.toFixed(3), 'leaves', m.nLeaves, 'marks', m.nMarks, 'tris', m.tris, m.grid, 'dil', dilMM.toFixed(1));
}
