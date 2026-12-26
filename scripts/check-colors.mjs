// Раскраска и экспорт: каждая часть попадает на заправленное сопло, ни один треугольник не потерян,
// прозрачный пластик не даёт тени и поэтому не ставится на ветви и листья, 3MF — ОДНА деталь посередине стола,
// каждый цвет сращён в цельное тело без двойных перекрытий (иначе слайсер рвёт стыки веток).
import Manifold3d from 'manifold-3d';
import { generate } from '../src/engine/generator.js';
import { SPOOLS, palettes, choose, paintParts, spoolKind, spoolHex } from '../src/colors.js';
import { buildExport, soupOf, nozzleChanges } from '../src/export3d.js';
import { fuse } from '../src/engine/solid.js';
const R = 120, C = 200, cell = 3.6, ink = new Uint8Array(R * C);
for (let r = 20; r < 105; r++) for (let c = 0; c < C; c++) if (Math.abs(c - 50) < 5 || Math.abs(c - 100) < 5 || Math.abs(c - 150) < 5 || r > 95 && c > 45 && c < 155) ink[r * C + c] = 1;
const base = { lush: 0.4, seed: 11, s0: 0.42, D: 900, lampX: 900, lampY: 80, Wb: 220, lampDiam: 8, wordX: 0, dilMM: 2, marks: 'rods' };
const sets = [['brown', 'green', 'gold', 'black'], ['black', 'red', 'white', 'clear'], ['brown', 'pink', 'white', 'black'], [null, 'white', null, null], ['clear', 'green', null, 'brown'], ['yellow', 'orange', 'red', 'pink'], ['white', 'sky', 'blue', 'grey']];
const M = await Manifold3d(); M.setup();
/** лучи вдоль x: какая доля тела накрыта больше чем одной оболочкой. У цельного тела — ноль, у груды трубок — десятки процентов */
function overlap(S, n = 500) {
  let y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < S.length; i += 3) { y0 = Math.min(y0, S[i + 1]); y1 = Math.max(y1, S[i + 1]); z0 = Math.min(z0, S[i + 2]); z1 = Math.max(z1, S[i + 2]); }
  let a = 7, twice = 0, all = 0; const rnd = () => (a = (a * 16807) % 2147483647) / 2147483647, hits = Array.from({ length: n }, () => ({ y: y0 + (y1 - y0) * rnd(), z: z0 + (z1 - z0) * rnd(), h: [] }));
  for (let i = 0; i < S.length; i += 9) {
    const ay = S[i + 1], az = S[i + 2], by = S[i + 4], bz = S[i + 5], cy = S[i + 7], cz = S[i + 8], D = (by - ay) * (cz - az) - (bz - az) * (cy - ay); if (!D) continue;
    const lo = Math.min(ay, by, cy), hi = Math.max(ay, by, cy), zl = Math.min(az, bz, cz), zh = Math.max(az, bz, cz);
    for (const r of hits) { if (r.y < lo || r.y > hi || r.z < zl || r.z > zh) continue; const u = ((r.y - ay) * (cz - az) - (r.z - az) * (cy - ay)) / D, v = ((by - ay) * (r.z - az) - (bz - az) * (r.y - ay)) / D; if (u >= 0 && v >= 0 && u + v <= 1) r.h.push([S[i] + u * (S[i + 3] - S[i]) + v * (S[i + 6] - S[i]), D > 0 ? -1 : 1]); }
  }
  for (const r of hits) { let w = 0; r.h.sort((p, q) => p[0] - q[0]); r.h.forEach(([x, s], i) => { w += s; const len = i + 1 < r.h.length ? r.h[i + 1][0] - x : 0; if (w) all += len; if (w > 1 || w < 0) twice += len; }); }
  return all ? twice / all : 0;
}
const pc = (v) => (v * 100).toFixed(1) + ' %';
const volume = (S) => { let v = 0; for (let i = 0; i < S.length; i += 9) v += S[i] * (S[i + 4] * S[i + 8] - S[i + 5] * S[i + 7]) - S[i + 1] * (S[i + 3] * S[i + 8] - S[i + 5] * S[i + 6]) + S[i + 2] * (S[i + 3] * S[i + 7] - S[i + 4] * S[i + 6]); return v / 6; };
let fail = 0; const bad = (t) => { fail = 1; console.log('ПЛОХО', t); };
const cat = (l) => { const o = new Float32Array(l.reduce((a, x) => a + x.length, 0)); let k = 0; for (const x of l) { o.set(x, k); k += x.length; } return o; };
const dec = new TextDecoder(), entry = (u8, name) => { const dv = new DataView(u8.buffer, u8.byteOffset); for (let o = 0; dv.getUint32(o, true) === 0x04034b50;) { const n = dv.getUint32(o + 18, true), l = dv.getUint16(o + 26, true), x = dv.getUint16(o + 28, true), nm = dec.decode(u8.subarray(o + 30, o + 30 + l)); if (nm === name) return dec.decode(u8.subarray(o + 30 + l + x, o + 30 + l + x + n)); o += 30 + l + x + n; } return ''; };
for (const style of ['tree', 'bird', 'stone', 'vase']) {
  const d = generate({ params: { ...base, style }, R, C, cell, ink }).msg, tris = (d.idx ? d.idx.length / 3 : d.pos.length / 9) + (d.leaves.length + d.twigs.length + d.ped.length + (d.sup ? d.sup.length : 0)) / 9;
  let n = 0;
  for (const slots of sets) for (const p of palettes(style, slots)) {
    const parts = paintParts(d, p, 5), used = [...new Set(parts.flatMap(q => q.tri ? [q.slot, q.trim] : [q.slot]))], tag = `${style} ${slots.join('/')} «${p.name}»`; n++;
    if (parts.reduce((a, q) => a + soupOf(q).length / 9, 0) !== tris) bad(`${tag}: треугольники потеряны`);
    if (used.some(s => !slots[s])) bad(`${tag}: пустое сопло`);
    if (slots.some(s => s && spoolKind(s) !== 'clear') && parts.some(q => !['base', 'sup'].includes(q.role) && spoolKind(slots[q.slot]) === 'clear')) bad(`${tag}: прозрачные ветви или листья`);
  }
  const slots = sets[0], { pal } = choose(style, slots, null, 3), parts = paintParts(d, pal, 5), k = 0.5, used = [...new Set(parts.flatMap(q => q.tri ? [q.slot, q.trim] : [q.slot]))];
  const xml = entry(buildExport(d, parts, slots, k, 't', '3mf', { title: 'т<е>ст', bed: 220 })[0].data, '3D/3dmodel.model'), cnt = (re) => (xml.match(re) || []).length;
  if (cnt(/<item /g) !== 1 || cnt(/<component /g) !== parts.length) bad(`${style}: 3MF — деталей ${cnt(/<item /g)}, частей ${cnt(/<component /g)} из ${parts.length}`);
  if (cnt(/<base /g) !== used.length || used.some(s => !xml.includes(spoolHex(slots[s]) + 'FF'))) bad(`${style}: 3MF — цвета не те`);
  if (!xml.includes('0 0 1 110 110 0"') || xml.includes('т<е>ст')) bad(`${style}: 3MF — место на столе или имя`);
  const z = [...xml.matchAll(/ z="([-\d.]+)"/g)].map(m => +m[1]), lo = z.reduce((a, b) => Math.min(a, b)), hi = z.reduce((a, b) => Math.max(a, b)); if (Math.abs(lo) > 0.05 && d.ped.length) bad(`${style}: 3MF висит на ${lo}`);
  const [w1] = fuse(M, parts, 'obj'), obj = dec.decode(buildExport(d, [w1], slots, k, 't', 'obj')[0].data); if ((obj.match(/^usemtl /gm) || []).length !== used.length) bad(`${style}: OBJ — цветов не ${used.length}`);
  const y = [...obj.matchAll(/^v [-\d.]+ ([-\d.]+) /gm)].map(m => +m[1]), oy = y.reduce((a, b) => Math.max(a, b)); if (Math.abs(oy - hi) > 0.01) bad(`${style}: OBJ — верх не по Y (${oy} и ${hi})`);
  const bySlot = fuse(M, parts, 'stl'), stl = buildExport(d, bySlot, slots, k, 't', 'stl').length; if (stl !== new Set(parts.map(q => q.slot)).size || bySlot.length > stl && !parts.some(q => q.tri)) bad(`${style}: STL файлов ${stl}, тел ${bySlot.length}`);
  const t0 = performance.now(), one = fuse(M, parts), ms = performance.now() - t0;
  for (const p of one) if (p.tri && overlap(p.soup) > 0.003) bad(`${style}: «${p.name}» — поверхность в два слоя`);
  for (const p of one) if (!p.tri) { const w = overlap(p.soup); if (p.raw || w > 0.003 || !(volume(p.soup) > 0)) bad(`${style}: «${p.name}» не цельная — незамкнутых ${p.raw}, двойных перекрытий ${pc(w)}, объём ${volume(p.soup).toFixed(0)}`); }
  if (new Set(one.filter(p => p.role !== 'sup' && !p.tri).map(p => p.slot)).size !== one.filter(p => p.role !== 'sup' && !p.tri).length) bad(`${style}: два тела на одном сопле`);
  const box = (l) => { let h = -1e9, x = 1e9; for (const p of l) { const S = soupOf(p); for (let i = 0; i < S.length; i += 3) { h = Math.max(h, S[i + 1]); x = Math.min(x, S[i]); } } return [h, x]; }, A = box(parts), B = box(one);
  if (Math.abs(A[0] - B[0]) > 0.05 || Math.abs(A[1] - B[1]) > 0.05) bad(`${style}: сращивание изменило размер`);
  const share = (l) => { const a = [0, 0, 0, 0]; for (const p of l) { const S = soupOf(p); for (let i = 0; i < S.length; i += 9) { const u = [S[i + 3] - S[i], S[i + 4] - S[i + 1], S[i + 5] - S[i + 2]], v = [S[i + 6] - S[i], S[i + 7] - S[i + 1], S[i + 8] - S[i + 2]]; a[p.tri ? p.tri[i / 9] : p.slot] += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); } } return a; };
  { const w = overlap(w1.soup), a = share(one), b = share([w1]); if (w1.raw || w > 0.003 || [0, 1, 2, 3].some(q => a[q] > 0 && !(b[q] > 0.35 * a[q] && b[q] < 1.05 * a[q]))) bad(`${style}: одна оболочка для OBJ — перекрытий ${pc(w)}, площадь цветов ${b.map(x => x.toFixed(0))} вместо ${a.map(x => x.toFixed(0))}`); }
  console.log(`    ${style}: сращено за ${ms.toFixed(0)} мс — ${one.map(p => p.tri ? `${p.name} (два цвета)` : `${p.name}: ${p.shells} → 1, двойных перекрытий было ${pc(overlap(cat(parts.filter(q => !q.tri && q.slot === p.slot && (q.role === 'sup') === (p.role === 'sup')).map(soupOf))))}, стало ${pc(overlap(p.soup))}`).join('; ')}; смен сопла ${nozzleChanges(parts, k)}`);
  console.log(`ok  ${style}: раскрасок ${n}, частей ${parts.length}, соплов ${used.length}, высота ${hi.toFixed(0)} мм, STL ${stl}`);
}
if (Object.keys(SPOOLS).length < 16) bad('список катушек');
process.exit(fail);
