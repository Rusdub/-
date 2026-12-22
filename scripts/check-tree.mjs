// Природные формы: совпадение тени ≥ 80 %, печать без поддержек слайсера, модель БЕЗ съёмных опор — один кусок, замкнутые сетки,
// устойчивость, повторяемость. Аргумент: fixed — постоянные гены, tree/bush/bonsai/branch — отбор для этой формы.
import { printCheck } from '../src/engine/printcheck.js';
import { evolve } from '../src/engine/evolve.js';
import { generate } from '../src/engine/generator.js';
const R = 140, C = 240, cell = 3.2, ink = new Uint8Array(R * C);
const seg = (x0, y0, x1, y1, w) => { for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy))); if (Math.hypot(c - x0 - t * dx, r - y0 - t * dy) < w) ink[r * C + c] = 1; } };
seg(40, 125, 40, 25, 5); seg(75, 125, 75, 30, 5); seg(30, 125, 120, 125, 5); seg(140, 125, 170, 60, 5); seg(170, 60, 200, 125, 5); seg(215, 125, 215, 40, 6);
for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (Math.hypot(c - 160, r - 22) < 7) ink[r * C + c] = 1;
let fail = 0;
const badEdges = (S) => {   // каждое ребро должно встретиться столько же раз в обратную сторону
  const e = new Map(), k = (i) => Math.round(S[i] * 1e3) + ',' + Math.round(S[i + 1] * 1e3) + ',' + Math.round(S[i + 2] * 1e3);
  for (let j = 0; j < S.length; j += 9) { const v = [k(j), k(j + 3), k(j + 6)]; for (let q = 0; q < 3; q++) { const a = v[q], b = v[(q + 1) % 3]; if (a === b) continue; const s = a < b ? 1 : -1, id = a < b ? a + '|' + b : b + '|' + a; e.set(id, (e.get(id) || 0) + s); } }
  let n = 0; for (const v of e.values()) if (v) n++; return n;
};
// Цельность для печати: всё тело (с подставкой) по вокселям 0,7 мм должно быть одним куском.
const islands = (...soups) => {
  const h = 0.7, set = new Set(), K = (x, y, z) => (x + 1024) * 4194304 + (y + 1024) * 2048 + z + 1024;
  for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const L = (a, b) => Math.hypot(S[j + a] - S[j + b], S[j + a + 1] - S[j + b + 1], S[j + a + 2] - S[j + b + 2]), n = Math.max(1, Math.ceil(Math.max(L(0, 3), L(3, 6), L(0, 6)) / 0.6));
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) { const u = a / n, v = b / n, w = 1 - u - v; set.add(K(...[0, 1, 2].map(k => Math.floor((S[j + k] * w + S[j + 3 + k] * u + S[j + 6 + k] * v) / h)))); }
  }
  let n = 0; const D = []; for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) D.push(x * 4194304 + y * 2048 + z);
  for (const s of set) { n++; const st = [s]; set.delete(s); while (st.length) { const v = st.pop(); for (const d of D) if (set.delete(v + d)) st.push(v + d); } }
  return n;
};
const base = { s0: 0.42, D: 900, lampX: 900, lampY: 80, Wb: 220, lampDiam: 8, wordX: 0, dilMM: 2, marks: 'rods' }, only = process.argv[2] || 'all';
const grow = (q) => generate({ params: { ...base, ...q }, R, C, cell, ink }).msg;
const check = (d, name) => {
  const m = d.metrics, bad = badEdges(d.pos) + badEdges(d.leaves) + badEdges(d.sup), parts = islands(d.pos, d.leaves, d.twigs, d.ped), pc = printCheck([d.pos, d.leaves, d.twigs, d.ped, d.sup]);
  const ok = !pc.islands && pc.over <= 4 && m.iou >= 0.8 && parts === 1 && !bad && m.nLeaves >= 30 && m.tip >= 15; if (!ok) fail = 1;
  console.log(`${ok ? 'ok ' : 'ПЛОХО'} ${name}: тень ${(m.iou * 100).toFixed(1)} %, в воздухе ${pc.islands}, нависаний ${pc.over} (${pc.area.toFixed(0)} мм²), кусков без опор ${parts}, плохих рёбер ${bad}, наклон ${m.tip}°, стволов ${m.trunks}, листьев ${m.nLeaves}, съёмных ${m.snaps}, ${m.ms} мс`);
};
if (only === 'all' || only === 'fixed') for (const [style, lush] of [['tree', 0], ['tree', 0.5], ['tree', 1], ['bush', 0.5], ['bonsai', 0.5], ['branch', 0.5]]) check(grow({ style, lush, seed: 11 }), `${style} lush ${lush}`);
for (const style of ['tree', 'bush', 'bonsai', 'branch']) if (only === 'all' || only === style) {
  const pool = await evolve({ style, seed: 5, founders: 4, gens: 1, kids: 3, evaluate: async ({ genes, seed }) => { const d = grow({ style, lush: 0.65, genes, seed }); return { metrics: d.metrics, d }; } });
  check(pool[0].out.d, `отбор ${style}`);
}
// сид фиксирован → одна и та же модель
{
  const job = () => ({ params: { style: 'bush', lush: 0.5, seed: 11, s0: 0.42, D: 900, lampX: 900, lampY: 80, Wb: 220, lampDiam: 8, wordX: 0, dilMM: 2, marks: 'rods' }, R, C, cell, ink });
  const a = generate(job()).msg, b = generate(job()).msg;
  const same = a.pos.length === b.pos.length && a.leaves.length === b.leaves.length && a.pos.every((v, i) => v === b.pos[i]);
  console.log('сид повторяем:', same); if (!same) fail = 1;
}
process.exit(fail);
