// Проверка: каждая деталь — замкнутая поверхность (каждое ребро ровно у 2 треугольников, ориентация согласована).
import { generate } from '../src/engine/generator.js';
function check(name, pos, idx) {
  const key = (a, b) => a + ',' + b, E = new Map();
  const vid = new Map(), id = (j) => { const k = pos[j].toFixed(4) + ',' + pos[j + 1].toFixed(4) + ',' + pos[j + 2].toFixed(4); if (!vid.has(k)) vid.set(k, vid.size); return vid.get(k); };
  const n = idx ? idx.length / 3 : pos.length / 9;
  for (let t = 0; t < n; t++) {
    const v = [0, 1, 2].map(k => idx ? idx[3 * t + k] : id(9 * t + 3 * k));
    for (let k = 0; k < 3; k++) { const a = v[k], b = v[(k + 1) % 3]; E.set(key(a, b), (E.get(key(a, b)) || 0) + 1); }
  }
  let bad = 0; for (const [k, c] of E) { const [a, b] = k.split(','); if (c !== 1 || E.get(key(b, a)) !== 1) bad++; }
  console.log(name.padEnd(7), 'треугольников', n, 'плохих рёбер', bad);
  return bad;
}
const R = 120, C = 200, ink = new Uint8Array(R * C);
for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { if (c > 40 && c < 52 && r > 20 && r < 110) ink[r * C + c] = 1; if (r > 100 && r < 110 && c > 30 && c < 170) ink[r * C + c] = 1; if (Math.hypot(r - 60, c - 120) < 30 && Math.hypot(r - 60, c - 120) > 20) ink[r * C + c] = 1; if (Math.hypot(r - 15, c - 120) < 6) ink[r * C + c] = 1; }
const d = generate({ params: { style: 'coral', lush: 0.8, seed: 3, s0: 0.42, D: 900, lampX: 200, lampY: 30, Wb: 100, lampDiam: 8, wordX: 0, dilMM: 2 }, R, C, cell: 3, ink }).msg;
let bad = check('тело', d.pos, d.idx);
// мелкие детали — суп из отдельных призм; проверяем по-детально (вершины совпадают только внутри детали)
bad += check('подст.', d.ped, null);
console.log('IoU', (d.metrics.iou * 100).toFixed(1), 'листьев', d.metrics.nLeaves, 'точек на ножках', d.metrics.nMarks);
process.exit(bad ? 1 : 0);
