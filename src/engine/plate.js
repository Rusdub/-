/* ПЛАТФОРМА. Понятная форма: овал, квадрат или треугольник со скруглёнными углами; тёмное основание, цветной верх, знак сбоку.
   Длинная ось — по лучу света: у стены растение, у другого края фонарь, между ними сюжет. Батарейка — внутри, под фонарём.
   Углы у фонаря узкие не случайно: там у принтера стоит башня прочистки. Считается без тяжёлых библиотек — сцена рисует её сразу. */
const { min, max, abs, sin, cos, sqrt, sign, PI, hypot } = Math;
export const PLATE = { h: 23, base: 17.4, inset: 3.4, lift: 18.4, end: 25, back: 1.5 };      // мм: вся высота, основание, отступ верха, на сколько поднято растение, запас за фонарём, зазор у стены
export const SHAPES = { oval: 'Овал', square: 'Квадрат', tri: 'Треугольник' };
/** форму платформы выбирает человек или случай (auto) */
export const shapeOf = (shape, seed) => SHAPES[shape] ? shape : ['oval', 'square', 'oval', 'tri', 'oval'][((seed * 7 + 3) % 5 + 5) % 5];
/** контур [[x, z] …] против часовой стрелки, если смотреть сверху при z вниз; g — расстановка из geometry() */
export function outlineOf(shape, g) {
  const k = (g.D + PLATE.end) / 248, z0 = PLATE.back, z1 = g.D + PLATE.end, zc = (z0 + z1) / 2, b = (z1 - z0) / 2, cw = g.wordW * g.s0, cx = g.lampX + (g.wordX - g.lampX) * g.s0, xm = (cx + g.lampX) / 2, sh = abs(cx - g.lampX) / 2, P = [];
  if (shape === 'tri') return hull([[xm - (115 - 18) * k, z0 + 18 * k, 18 * k], [xm + (115 - 18) * k, z0 + 18 * k, 18 * k], [g.lampX, z1 - 25 * k, 25 * k]].flatMap(([x, z, r]) => Array.from({ length: 40 }, (_, i) => [x + r * cos(i / 20 * PI), z + r * sin(i / 20 * PI)])));
  if (shape === 'square') { const a = 82 * k, r = 20 * k; return hull([[1, 1], [-1, 1], [-1, -1], [1, -1]].flatMap(([p, q]) => Array.from({ length: 24 }, (_, i) => [xm + p * (a - r) + r * cos(i / 12 * PI), zc + q * (b - r) + r * sin(i / 12 * PI)]))); }
  const a = min(95 * k, max(74 * k, cw / 2 + 5) + sh), n = 2 / 2.7; for (let i = 0; i < 120; i++) { const t = i / 60 * PI, c = cos(t), s = sin(t); P.push([xm + a * sign(c) * abs(c) ** n, zc + b * sign(s) * abs(s) ** n]); } return hull(P);
}
/** выпуклая оболочка */
export function hull(P) {
  const Q = [...P].sort((a, b) => a[0] - b[0] || a[1] - b[1]), x = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), half = (L) => { const h = []; for (const p of L) { while (h.length > 1 && x(h[h.length - 2], h[h.length - 1], p) <= 1e-7) h.pop(); h.push(p); } h.pop(); return h; }; return [...half(Q), ...half(Q.reverse())];
}
/** выпуклый контур, отступивший внутрь на d */
export function inset(P, d) {
  const n = P.length, E = P.map((p, i) => { const q = P[(i + 1) % n], l = hypot(q[0] - p[0], q[1] - p[1]) || 1; return { p, u: [(q[0] - p[0]) / l, (q[1] - p[1]) / l], l }; }).filter(e => e.l > 1e-6), S = E.map(e => ({ p: [e.p[0] - e.u[1] * d, e.p[1] + e.u[0] * d], u: e.u })); const out = [];
  for (let i = 0; i < S.length; i++) { const a = S[(i + S.length - 1) % S.length], b = S[i], c = a.u[0] * b.u[1] - a.u[1] * b.u[0]; if (abs(c) < 1e-4) { out.push(b.p); continue; } const t = ((b.p[0] - a.p[0]) * b.u[1] - (b.p[1] - a.p[1]) * b.u[0]) / c; out.push([a.p[0] + a.u[0] * t, a.p[1] + a.u[1] * t]); } return hull(out);
}
/** насколько точка внутри контура (минус — снаружи) */
export const depth = (P, x, z) => { let d = 1e9; for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n], ux = b[0] - a[0], uz = b[1] - a[1]; d = min(d, (ux * (z - a[1]) - uz * (x - a[0])) / (hypot(ux, uz) || 1)); } return d; };
/** точка контура в сторону (dx, dz) от (x, z) и нормаль наружу */
export function edge(P, x, z, dx, dz) { for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n], ux = b[0] - a[0], uz = b[1] - a[1], c = dx * uz - dz * ux; if (abs(c) < 1e-9) continue; const t = ((a[0] - x) * uz - (a[1] - z) * ux) / c, s = ((a[0] - x) * dz - (a[1] - z) * dx) / c; if (t > 0 && s >= 0 && s <= 1) { const l = hypot(ux, uz); return { p: [x + dx * t, z + dz * t], n: [uz / l, -ux / l] }; } } return null; }
/** слои платформы: [высота, отступ внутрь] — основание и верх со скруглённой кромкой */
export const LAYERS = { base: [[0, 0.9], [0.9, 0], [PLATE.base - 1.6, 0], [PLATE.base - 0.5, 0.55], [PLATE.base, 1.6]], top: [[PLATE.base - 0.6, PLATE.inset], [PLATE.h - 1.9, PLATE.inset], [PLATE.h - 0.6, PLATE.inset + 0.6], [PLATE.h, PLATE.inset + 1.9]] };
/** та же платформа треугольниками — чтобы стояла в сцене с первой секунды */
export function plateSoup(P, part) {
  const R = LAYERS[part].map(([y, d]) => ({ y, L: ringOf(P, d) })), o = [], tri = (a, b, c) => o.push(...a, ...b, ...c), v = (r, i) => [r.L[i % r.L.length][0], r.y, r.L[i % r.L.length][1]];
  for (let k = 0; k + 1 < R.length; k++) for (let i = 0; i < R[k].L.length; i++) { const a = v(R[k], i), b = v(R[k], i + 1), c = v(R[k + 1], i + 1), e = v(R[k + 1], i); tri(a, c, b); tri(a, e, c); }
  for (const [r, up] of [[R[0], false], [R[R.length - 1], true]]) { const m = [r.L.reduce((s, p) => s + p[0], 0) / r.L.length, r.y, r.L.reduce((s, p) => s + p[1], 0) / r.L.length]; for (let i = 0; i < r.L.length; i++) up ? tri(m, v(r, i + 1), v(r, i)) : tri(m, v(r, i), v(r, i + 1)); } return new Float32Array(o);
}
/** контур с отступом, но с тем же числом точек: луч из середины */
function ringOf(P, d) { const Q = d ? inset(P, d) : P, cx = P.reduce((s, p) => s + p[0], 0) / P.length, cz = P.reduce((s, p) => s + p[1], 0) / P.length, n = 144; return Array.from({ length: n }, (_, i) => { const a = i / n * 2 * PI; return edge(Q, cx, cz, cos(a), sin(a))?.p || [cx, cz]; }); }
