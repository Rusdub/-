/* Что макету нужно знать о дереве, и тень самого макета на стене. Отдельно от diorama.js, чтобы основной поток не тащил генератор фигур. */
import { rasterShadow, blurBox } from './raster.js';
const { min, max, hypot, floor } = Math;
/** нижняя огибающая дерева: foot — радиус его подставки, y — на какой высоте над столом висит самая низкая ветка снаружи подставки */
export function lowGrid(soups, cx, cz, r = 170, h = 4) {
  const nx = Math.ceil(2 * r / h), g = { x0: cx - r, z0: cz - r, h, nx, nz: nx, y: new Float32Array(nx * nx).fill(1e9), foot: 0 };
  for (const S of soups) for (let j = 0; j < S.length; j += 3) if (S[j + 1] < 6) g.foot = max(g.foot, hypot(S[j] - cx, S[j + 2] - cz));
  for (const S of soups) for (let j = 0; j < S.length; j += 9) for (let q = 0; q < 4; q++) {      // вершины и середина: треугольники мельче клетки
    const m = q === 3, x = m ? (S[j] + S[j + 3] + S[j + 6]) / 3 : S[j + 3 * q], y = m ? (S[j + 1] + S[j + 4] + S[j + 7]) / 3 : S[j + 3 * q + 1], z = m ? (S[j + 2] + S[j + 5] + S[j + 8]) / 3 : S[j + 3 * q + 2];
    if (hypot(x - cx, z - cz) < g.foot + 0.5) continue;
    const i = floor((x - g.x0) / h), k = floor((z - g.z0) / h); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const u = i + a, v = k + b; if (u >= 0 && v >= 0 && u < nx && v < nx && y < g.y[v * nx + u]) g.y[v * nx + u] = y; }
  }
  return g;
}
/** тень самого макета на стене: L — {x, y, z}, d — сдвиг вместе с деревом */
export function shadeOf(soups, L, dx = 0, dz = 0, px = 3) {
  let u0 = 1e9, u1 = -1e9, v1 = 0; for (const S of soups) for (let j = 0; j < S.length; j += 3) { const z = S[j + 2] + dz, q = L.z / max(1, L.z - z), u = L.x + (S[j] + dx - L.x) * q, v = L.y + (S[j + 1] - L.y) * q; if (u < u0) u0 = u; if (u > u1) u1 = u; if (v > v1) v1 = v; }
  if (!(u1 > u0) || u1 - u0 > 6000) return null; u0 -= 24; u1 += 24; v1 = min(v1 + 24, 2500);
  const view = { u0, v1, px, W: Math.ceil((u1 - u0) / px), H: Math.ceil(v1 / px) }, img = rasterShadow(soups.map(pos => ({ pos, idx: null })), { Lx: L.x, Ly: L.y, D: L.z, Wb: 0 }, view, dx || dz ? { ang: 0, cx: 0, cz: 0, dx, dz } : null);
  return { ...view, img: blurBox(img, view.W, view.H, 1.6) };
}
