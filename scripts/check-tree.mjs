// Дерево Space Colonization: ствол/ветки/лепестки, число лепестков 120–160, совпадение тени и время.
import { generate } from '../src/engine/generator.js';
const R = 140, C = 240, cell = 3.2, ink = new Uint8Array(R * C);
const seg = (x0, y0, x1, y1, w) => { for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy))); if (Math.hypot(c - x0 - t * dx, r - y0 - t * dy) < w) ink[r * C + c] = 1; } };
seg(40, 125, 40, 25, 5); seg(75, 125, 75, 30, 5); seg(30, 125, 120, 125, 5); seg(140, 125, 170, 60, 5); seg(170, 60, 200, 125, 5); seg(215, 125, 215, 40, 6);
for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (Math.hypot(c - 160, r - 22) < 7) ink[r * C + c] = 1;
let fail = 0;
for (const lush of [0, 0.5, 1]) {
  const d = generate({ params: { style: 'tree', lush, seed: 11, s0: 0.42, D: 900, lampX: 200, lampY: 15, Wb: 15, lampDiam: 8, wordX: 0, dilMM: 2, marks: 'rods' }, R, C, cell, ink }).msg;
  const m = d.metrics;
  console.log(`lush ${lush}: ${m.ms} мс, совпадение ${(m.iou * 100).toFixed(1)} %, лишняя ${(m.extra * 100).toFixed(1)} %, узлов ${m.nodes}, лепестков ${m.nLeaves}, ветки ${(d.pos.length / 9) | 0} тр., лепестки ${(d.leaves.length / 9) | 0} тр.`);
  if (m.nLeaves < 120 || m.nLeaves > 160 || m.iou < 0.85 || m.extra > 0.12) fail = 1;
}
process.exit(fail);
