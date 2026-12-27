/* Что макету нужно знать о дереве, и тень самого макета на стене. Отдельно от diorama.js, чтобы основной поток не тащил генератор фигур. */
import { rasterShadow, blurBox } from './raster.js';
const { min, max, floor } = Math;
/** нижняя огибающая растения: y — на какой высоте над столом висит самая низкая ветка; где стоит ствол — почти 0 */
export function lowGrid(soups, x0, x1, z0, z1, h = 4) {
  const nx = Math.ceil((x1 - x0) / h), nz = Math.ceil((z1 - z0) / h), g = { x0, z0, h, nx, nz, y: new Float32Array(nx * nz).fill(1e9) };
  for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const y = min(S[j + 1], S[j + 4], S[j + 7]), a0 = floor((min(S[j], S[j + 3], S[j + 6]) - x0) / h), a1 = floor((max(S[j], S[j + 3], S[j + 6]) - x0) / h), b0 = floor((min(S[j + 2], S[j + 5], S[j + 8]) - z0) / h), b1 = floor((max(S[j + 2], S[j + 5], S[j + 8]) - z0) / h);
    for (let b = max(0, b0); b <= min(nz - 1, b1); b++) for (let a = max(0, a0); a <= min(nx - 1, a1); a++) { const k = b * nx + a; if (y < g.y[k]) g.y[k] = y; }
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
