/* ТЕНЬ ИМЕНИ — генератор объекта по маске тени.
   Единицы: мм. Мир (как в three.js): y вверх, стена — плоскость z = 0, лампа в (Lx, Ly, D).
   Точка надписи на стене W = (u, Wb + v, 0); точка объекта P = L + s·(W − L), s ∈ (0, 1).
   Сдвиг точки вдоль луча (изменение s) не меняет тень — это и есть свобода формы. */
import { mulberry, vnoise, edt, thin, label, dilate } from './grid.js';
import { rasterShadow, compareWithMask, compareCarve, layeredDark } from './raster.js';
import { leaf, rod, fin, pedestal, soupVolume } from './parts.js';
import { soupArea } from '../stl.js';
import { growCrown } from './crown.js';

/* Семейства: tubes — ветки-трубки вдоль скелета букв, разведённые по глубине (природные формы);
   slab — сплошной объём вдоль лучей (камень, волна, складки); carve — цельный предмет со сквозными
   каналами вдоль лучей (ажур: слово светом внутри тени). */
const STYLE = {
  // Space Colonization: ствол → ветки к буквам → лепестки. Разный характер — разные параметры роста.
  tree:    { fam: 'sc', form: 'tree', leafLen: [11, 20], aspect: 1, shape: 0.82, tilt: 1, depth: 0.8, crotch: 0.45, sway: 0.8, merge: 0.3 },
  bonsai:  { fam: 'sc', form: 'tree', leafLen: [8, 13], aspect: 1.35, shape: 0.9, tilt: 0.7, depth: 0.75, crotch: 0.5, sway: 2.6, merge: 0.18, maxLeaves: 300 },
  branch:  { fam: 'sc', form: 'tree', leafLen: [17, 30], aspect: 0.62, shape: 0.75, tilt: 1.15, depth: 0.7, crotch: 0.3, sway: 1.6, merge: 0.4 },
  bush:    { fam: 'sc', form: 'bush', leafLen: [9, 16], aspect: 1.1, shape: 0.85, tilt: 1, depth: 0.95, crotch: 0.06, sway: 0, merge: 0.75, maxLeaves: 280 },
  // цветущие: внутри букв сперва распускаются цветы (flora.js), остаток закрывают листья
  sakura:   { fam: 'sc', form: 'tree', leafLen: [8, 14], aspect: 0.9, shape: 0.8, tilt: 1, depth: 0.85, crotch: 0.45, sway: 1.2, merge: 0.35, maxLeaves: 200, bloom: { kinds: ['blossom', 'blossom', 'blossom', 'blossom', 'bud'], r: [3.4, 8.4], share: 0.8, max: 190, low: [26, 7] } },
  magnolia: { fam: 'sc', form: 'tree', leafLen: [10, 17], aspect: 0.75, shape: 0.85, tilt: 1, depth: 0.85, crotch: 0.4, sway: 1, merge: 0.4, maxLeaves: 200, bloom: { kinds: ['cup', 'cup', 'cup', 'bud'], r: [4.2, 12], share: 0.72, max: 95, low: [28, 6] } },
  rose:     { fam: 'sc', form: 'bush', leafLen: [9, 16], aspect: 0.95, shape: 0.85, tilt: 1, depth: 0.95, crotch: 0.06, sway: 0, merge: 0.75, maxLeaves: 220, bloom: { kinds: ['rose', 'rose', 'rose', 'rose', 'bud'], r: [4.4, 12.5], share: 0.8, max: 105, low: [40, 7] } },
  tulip:    { fam: 'sc', form: 'bush', leafLen: [13, 24], aspect: 0.5, shape: 0.8, tilt: 1.1, depth: 0.95, crotch: 0.06, sway: 0, merge: 0.6, maxLeaves: 220, bloom: { kinds: ['cup', 'cup', 'cup', 'cup', 'bud'], r: [4.2, 11.5], share: 0.72, max: 95, low: [44, 6] } },
  jasmine:  { fam: 'sc', form: 'bush', leafLen: [8, 14], aspect: 0.8, shape: 0.85, tilt: 1, depth: 0.95, crotch: 0.06, sway: 0.2, merge: 0.75, maxLeaves: 220, bloom: { kinds: ['blossom', 'blossom', 'blossom', 'bud'], r: [3.2, 7], share: 0.75, max: 170, low: [40, 6] } },
  coral:   { fam: 'tubes', lean: 'fan', trunk: 0.1, fanK: 1.5, leaves: 0, knobs: true },
  roots:   { fam: 'tubes', lean: 'wave', trunk: 0, fanK: 1.2, leaves: 0 },
  bird:    { fam: 'tubes', lean: 'fan', trunk: 0.2, fanK: 0.8, crownFrom: 0.45, leaves: 160, leafLen: 11, leafUp: 0.3, crownDepth: 0.6, bird: true },
  stone:   { fam: 'slab', lean: 0, crown: 'stone', leaves: 0 },
  wave:    { fam: 'slab', lean: 0, crown: 'wave', leaves: 0 },
  ribbon:  { fam: 'slab', lean: 0, crown: 'ribbon', leaves: 0 },
  vase:    { fam: 'carve', shape: 'vase' },
  lamp:    { fam: 'carve', shape: 'cylinder' },
  sphere:  { fam: 'carve', shape: 'sphere' },
  lantern: { fam: 'carve', shape: 'box' },
};
export const FAMILY = Object.fromEntries(Object.entries(STYLE).map(([k, v]) => [k, v.fam]));

/* Surface nets только по столбцам, где поле не пустое (сильно быстрее на телефоне) */
function surfaceNets(F, nx, ny, nz, colK0, colK1) {
  const sz = nx * ny, cellIx = new Int32Array(nx * ny * nz).fill(-1); const V = []; const T = [];
  const co = [0, 1, nx, nx + 1, sz, sz + 1, sz + nx, sz + nx + 1];
  const cp = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const ed = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  const vals = new Float32Array(8);
  // диапазон по z для окрестности 3×3 столбцов
  const k0 = new Int32Array(sz).fill(nz), k1 = new Int32Array(sz).fill(-1);
  for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) {
    let a = nz, b = -1;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= nx || yy >= ny) continue;
      const j = xx + nx * yy; if (colK1[j] < 0) continue;
      if (colK0[j] < a) a = colK0[j]; if (colK1[j] > b) b = colK1[j];
    }
    k0[x + nx * y] = Math.max(0, a - 1); k1[x + nx * y] = Math.min(nz - 1, b + 1);
  }
  for (let y = 0; y < ny - 1; y++) for (let x = 0; x < nx - 1; x++) {
    const col = x + nx * y; if (k1[col] < 0) continue;
    for (let z = k0[col]; z <= Math.min(k1[col], nz - 2); z++) {
      const i = col + sz * z; let m = 0;
      for (let j = 0; j < 8; j++) { const v = F[i + co[j]]; vals[j] = v; if (v > 0) m |= 1 << j; }
      if (m === 0 || m === 255) continue;
      let n = 0, ax = 0, ay = 0, az = 0;
      for (const [a, b] of ed) {
        if (((m >> a) & 1) === ((m >> b) & 1)) continue;
        const t = vals[a] / (vals[a] - vals[b]);
        ax += cp[a][0] + t * (cp[b][0] - cp[a][0]); ay += cp[a][1] + t * (cp[b][1] - cp[a][1]); az += cp[a][2] + t * (cp[b][2] - cp[a][2]); n++;
      }
      cellIx[i] = V.length / 3; V.push(x + ax / n, y + ay / n, z + az / n);
    }
  }
  const step = [1, nx, sz];
  for (let y = 1; y < ny - 1; y++) for (let x = 1; x < nx - 1; x++) {
    const col = x + nx * y; if (k1[col] < 0) continue;
    for (let z = Math.max(1, k0[col]); z <= Math.min(k1[col], nz - 2); z++) {
      const p = col + sz * z; const inside = F[p] > 0;
      for (let d = 0; d < 3; d++) {
        const q = p + step[d]; if ((F[q] > 0) === inside) continue;
        const u = step[(d + 1) % 3], w = step[(d + 2) % 3];
        const c0 = cellIx[p - u - w], c1 = cellIx[p - w], c2 = cellIx[p], c3 = cellIx[p - u];
        if (c0 < 0 || c1 < 0 || c2 < 0 || c3 < 0) continue;
        if (inside) T.push(c0, c1, c2, c0, c2, c3); else T.push(c0, c2, c1, c0, c3, c2);
      }
    }
  }
  return { V: new Float32Array(V), T: new Uint32Array(T) };
}

function fixCheckerboard(Fld, nx, ny, nz, colK0, colK1) {
  // «шахматные» грани (две клетки внутри только по диагонали) дают неманифолдные рёбра — соединяем их
  {
    const sz = nx * ny, st = [1, nx, sz];
    for (let it = 0; it < 3; it++) {
      let fixed = 0;
      for (let y = 0; y < ny - 1; y++) for (let x = 0; x < nx - 1; x++) {
        const col = x + nx * y; if (colK1[col] < 0 && colK1[col + 1] < 0 && colK1[col + nx] < 0 && colK1[col + nx + 1] < 0) continue;
        let ka = nz, kb = -1;
        for (const j of [col, col + 1, col + nx, col + nx + 1]) if (colK1[j] >= 0) { ka = Math.min(ka, colK0[j]); kb = Math.max(kb, colK1[j]); }
        for (let z = Math.max(0, ka - 1); z <= Math.min(nz - 2, kb + 1); z++) {
          const i = col + sz * z;
          for (let a = 0; a < 3; a++) for (let b = a + 1; b < 3; b++) {
            const i1 = i + st[a], i2 = i + st[b], i3 = i + st[a] + st[b];
            const p0 = Fld[i] > 0, p1 = Fld[i1] > 0, p2 = Fld[i2] > 0, p3 = Fld[i3] > 0;
            if (p0 === p3 && p1 === p2 && p0 !== p1) {
              // поднимаем «внешнюю» клетку с наибольшим значением
              const [u, v] = p0 ? [i1, i2] : [i, i3];
              const w = Fld[u] > Fld[v] ? u : v; Fld[w] = 0.05; fixed++;
              const wc = w % sz; if (colK1[wc] < 0) { colK0[wc] = colK1[wc] = (w / sz) | 0; } else { colK0[wc] = Math.min(colK0[wc], (w / sz) | 0); colK1[wc] = Math.max(colK1[wc], (w / sz) | 0); }
            }
          }
        }
      }
      if (!fixed) break;
    }
  }
}

function taubin(P, T, iters) {
  const n = P.length / 3, deg = new Int32Array(n + 1);
  for (let i = 0; i < T.length; i += 3) { deg[T[i]] += 2; deg[T[i + 1]] += 2; deg[T[i + 2]] += 2; }
  const off = new Int32Array(n + 1); for (let i = 0; i < n; i++) off[i + 1] = off[i] + deg[i];
  const nb = new Int32Array(off[n]), fill = off.slice(0, n);
  for (let i = 0; i < T.length; i += 3) { const a = T[i], b = T[i + 1], c = T[i + 2]; nb[fill[a]++] = b; nb[fill[a]++] = c; nb[fill[b]++] = a; nb[fill[b]++] = c; nb[fill[c]++] = a; nb[fill[c]++] = b; }
  const Q = new Float32Array(P.length);
  for (let it = 0; it < iters * 2; it++) {
    const lam = it % 2 ? -0.53 : 0.5;
    for (let v = 0; v < n; v++) {
      const k = off[v + 1] - off[v];
      if (!k) { Q[3 * v] = P[3 * v]; Q[3 * v + 1] = P[3 * v + 1]; Q[3 * v + 2] = P[3 * v + 2]; continue; }
      let sx = 0, sy = 0, sz = 0; for (let j = off[v]; j < off[v + 1]; j++) { const u = nb[j]; sx += P[3 * u]; sy += P[3 * u + 1]; sz += P[3 * u + 2]; }
      Q[3 * v] = P[3 * v] + lam * (sx / k - P[3 * v]); Q[3 * v + 1] = P[3 * v + 1] + lam * (sy / k - P[3 * v + 1]); Q[3 * v + 2] = P[3 * v + 2] + lam * (sz / k - P[3 * v + 2]);
    }
    P.set(Q);
  }
}

/**
 * job = { params, R, C, cell, ink }
 * params: style, lush, seed, s0, D, lampX, lampY, Wb, lampDiam, wordX, dilMM
 */
/** lift — на сколько мм растение поднято над столом (стоит на платформе): растим от нуля, потом поднимаем вместе со светом и словом */
export function generate(job, progress = () => {}) {
  const lift = job.params.lift || 0; if (!lift) return growOne(job, progress);
  const out = growOne({ ...job, params: { ...job.params, lift: 0, lampY: job.params.lampY - lift, Wb: job.params.Wb - lift } }, progress), m = out.msg, up = (a) => { if (a) for (let i = 1; i < a.length; i += 3) a[i] += lift; };
  for (const a of new Set([m.pos, m.leaves, m.twigs, m.ped, m.sup])) up(a); m.lamp = { ...m.lamp, Ly: m.lamp.Ly + lift, Wb: m.lamp.Wb + lift }; m.pedInfo = { ...m.pedInfo, y: lift }; m.lift = lift; return out;
}
function growOne(job, progress) {
  const t0 = performance.now();
  const p = job.params, R = job.R, C = job.C, cell = job.cell, ink = job.ink;
  const S = STYLE[p.style] || STYLE.tree, style = p.style;
  const rnd = mulberry(p.seed * 7919 + 13);
  const Lx = p.lampX, Ly = p.lampY, D = p.D, ux = p.wordX || 0, Wb = p.Wb;
  const lush = p.lush;
  progress(0.03, 'Маска');
  // 1. маска = буквы, утолщённые так, чтобы штрих был ≥ 3 полутеней
  const mask = dilate(ink, R, C, p.dilMM, cell);
  if (S.fam === 'carve') return generateCarve(job, mask, S, progress, t0);
  let { lab, n: ncomp } = label(mask, R, C);
  let maxRow = 0, minRow = R;
  for (let i = 0; i < R * C; i++) if (mask[i]) { const r = (i / C) | 0; if (r > maxRow) maxRow = r; if (r < minRow) minRow = r; }
  if (maxRow < minRow) throw new Error('Пустая маска');
  const hRows = maxRow - minRow + 1, band = Math.max(2, Math.round(hRows * 0.06));
  const compLow = new Int32Array(ncomp + 1);
  for (let i = 0; i < R * C; i++) if (lab[i]) compLow[lab[i]] = Math.max(compLow[lab[i]], (i / C) | 0);
  const isMain = new Uint8Array(ncomp + 1);
  for (let k = 1; k <= ncomp; k++) isMain[k] = compLow[k] >= maxRow - band ? 1 : 0;
  if (p.marks === 'remove') {   // отдельные точки и огласовки убрать
    for (let i = 0; i < R * C; i++) if (lab[i] && !isMain[lab[i]]) { mask[i] = 0; lab[i] = 0; }
  }
  const baseRow = maxRow;
  if (S.fam === 'sc') return generateSC(job, { p, S, R, C, cell, mask, lab, ncomp, isMain, baseRow, maxRow, minRow, rnd }, progress, t0);
  progress(0.08, 'Карта расстояний');
  const e = edt(mask.map(v => v ? 0 : 1), R, C);
  progress(0.14, 'Скелет');
  const sk = thin(mask, R, C);
  const N8 = [-C - 1, -C, -C + 1, -1, 1, C - 1, C, C + 1], S8 = [Math.SQRT2, 1, Math.SQRT2, 1, 1, Math.SQRT2, 1, Math.SQRT2];
  const deg = new Uint8Array(R * C);
  for (let i = 0; i < R * C; i++) if (sk[i]) { let d = 0; for (const o of N8) if (sk[i + o]) d++; deg[i] = d; }
  // 3. граф от нижних точек (корни) каждой компоненты
  const root = new Int32Array(ncomp + 1).fill(-1);
  for (let i = 0; i < R * C; i++) if (sk[i] && lab[i]) { const k = lab[i]; if (root[k] < 0 || ((i / C) | 0) > ((root[k] / C) | 0)) root[k] = i; }
  const g = new Float32Array(R * C).fill(-1), par = new Int32Array(R * C).fill(-1), order = [];
  const sC = new Float32Array(R * C), lean = new Float32Array(R * C);
  const leanMax = S.lean;
  for (let k = 1; k <= ncomp; k++) if (root[k] >= 0) { const r0 = root[k]; g[r0] = 0; order.push(r0); sC[r0] = p.s0 + (rnd() - 0.5) * 0.03; }
  for (let h = 0; h < order.length; h++) {
    const q = order[h];
    for (let j = 0; j < 8; j++) { const c = q + N8[j]; if (!sk[c] || g[c] >= 0) continue; g[c] = g[q] + S8[j]; par[c] = q; order.push(c); }
  }
  const gtip = Float32Array.from(g);
  for (let h = order.length - 1; h >= 0; h--) { const q = order[h]; if (par[q] >= 0) gtip[par[q]] = Math.max(gtip[par[q]], gtip[q]); }
  // 4. ветки расходятся по глубине (вдоль лучей) — тень от этого не меняется
  const hTot = hRows * cell;
  const spread = Math.min(0.16, Math.max(0.04, (S.fanK || 1) * 0.5 * hTot * p.s0 / D));
  if (S.fam === 'tubes') {
    const raw = new Float32Array(R * C), ph = new Float32Array(R * C), seg = new Float32Array(R * C);
    const L0 = spread / (0.45 * hTot);                       // наклон, s на мм длины ветки
    for (const q of order) if (par[q] < 0) { raw[q] = p.s0 + (rnd() - 0.5) * spread * 0.35; ph[q] = rnd() * 6.283; }
    for (const q of order) {
      const pq = par[q]; if (pq < 0) continue;
      const h = g[q] * cell, step = (g[q] - g[pq]) * cell, fork = deg[pq] > 2 || par[pq] < 0;
      let ln = lean[pq]; ph[q] = ph[pq] + (fork && deg[pq] > 2 ? (rnd() - 0.5) * 3 : 0); seg[q] = fork ? 0 : seg[pq] + step;
      if (S.lean === 'fan' || S.lean === 'scurve') {
        if (fork) ln = (rnd() < 0.5 ? -1 : 1) * L0 * (0.6 + 0.8 * rnd()) * (S.lean === 'scurve' ? 0.6 : 1);
        else if (seg[q] > 45) { ln += (rnd() - 0.5) * L0 * 0.9; seg[q] = 0; }       // ветка изгибается
        const tz = S.trunk * hTot; if (h < tz) ln *= 0.15 + 0.85 * h / tz;          // ствол почти вертикален
      } else if (S.lean === 'reach') {
        if (par[pq] < 0) ln = (rnd() < 0.5 ? -1 : 1) * L0 * 1.1;
        else if (fork) ln = lean[pq] * (0.5 + rnd());
        else if (seg[q] > 45) { ln *= 0.8 + 0.4 * rnd(); seg[q] = 0; }
      }
      lean[q] = ln;
      raw[q] = raw[pq] + ln * step;
    }
    for (const q of order) {
      let x = raw[q];
      const h = g[q] * cell;
      if (S.lean === 'scurve') x += spread * 0.45 * Math.sin(6.283 * h / (0.55 * hTot) + ph[q]);
      if (S.lean === 'wave') x += spread * 0.5 * Math.sin(6.283 * h / 95 + ph[q]) * Math.min(1, h / 25);
      sC[q] = p.s0 + spread * Math.tanh((x - p.s0) / spread);
    }
    // сглаживание вдоль скелета
    for (let it = 0; it < 4; it++) for (const q of order) {
      if (par[q] < 0) continue;
      let sum = sC[q] * 2, n = 2;
      for (const o of N8) if (sk[q + o]) { sum += sC[q + o]; n++; }
      sC[q] = sum / n;
    }
  } else {
    for (const q of order) { const pq = par[q]; if (pq >= 0) sC[q] = sC[pq]; }
  }
  // ближайшая точка скелета для каждой клетки маски
  const near = new Int32Array(R * C).fill(-1); const qq = [];
  for (const q of order) { near[q] = q; qq.push(q); }
  for (let h = 0; h < qq.length; h++) {
    const q = qq[h];
    for (const o of [-C, C, -1, 1]) { const c = q + o; if (c >= 0 && c < R * C && mask[c] && near[c] < 0) { near[c] = near[q]; qq.push(c); } }
  }
  for (let i = 0; i < R * C; i++) if (mask[i] && near[i] < 0) mask[i] = 0;
  progress(0.22, 'Форма объекта');
  const Cc = new Float32Array(R * C), Rn = new Float32Array(R * C), Fr = new Float32Array(R * C), Gt = new Float32Array(R * C);
  for (let i = 0; i < R * C; i++) if (mask[i]) { const s = near[i]; Cc[i] = sC[s]; Rn[i] = Math.max(1, e[s]); Fr[i] = g[s] / Math.max(1, gtip[s]); Gt[i] = gtip[s]; }
  const blur = (A, rad) => {
    const B = new Float32Array(R * C);
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const i = r * C + c; if (!mask[i]) continue; let s = 0, w = 0; for (let d = -rad; d <= rad; d++) { const cc = c + d; if (cc < 0 || cc >= C) continue; const j = r * C + cc; if (mask[j]) { s += A[j]; w++; } } B[i] = s / w; }
    const D2 = new Float32Array(R * C);
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const i = r * C + c; if (!mask[i]) continue; let s = 0, w = 0; for (let d = -rad; d <= rad; d++) { const rr = r + d; if (rr < 0 || rr >= R) continue; const j = rr * C + c; if (mask[j]) { s += B[j]; w++; } } D2[i] = s / w; }
    return D2;
  };
  const Cb = S.fam === 'tubes' ? Cc : blur(blur(Cc, 3), 3);
  const cx0 = (C - 1) / 2;
  const U = (c) => (c - cx0) * cell + ux, Vv = (r) => (baseRow - r) * cell;
  const rayLen = (u, v) => Math.hypot(u - Lx, Wb + v - Ly, D);
  const H = new Float32Array(R * C), crownDom = new Uint8Array(R * C);
  let emax = 1, ebest = -1;
  for (let i = 0; i < R * C; i++) if (mask[i] && e[i] > emax) { emax = e[i]; }
  // птица: самое толстое место в верхних 70% надписи
  if (style === 'bird') {
    let be = 0;
    for (let i = 0; i < R * C; i++) if (mask[i]) { const r = (i / C) | 0; if (r < maxRow - hRows * 0.3 && e[i] > be) { be = e[i]; ebest = i; } }
    if (ebest < 0) for (let i = 0; i < R * C; i++) if (mask[i] && e[i] >= emax) ebest = i;
  }
  const birdR = ebest >= 0 ? Math.max(3, e[ebest] * 1.6) : 0, birdR0 = ebest >= 0 ? (ebest / C) | 0 : 0, birdC0 = ebest >= 0 ? ebest % C : 0;
  let birdAt = null;
  const birdA = 0.035 + 0.03 * lush;
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    const i = r * C + c; if (!mask[i]) continue;
    const u = U(c), v = Vv(r), dist = rayLen(u, v);
    if (style === 'stone') Cb[i] = p.s0 + 0.02 * vnoise(c / 18, r / 18, 0, p.seed);
    if (style === 'wave') Cb[i] = p.s0 + 0.045 * Math.sin(v / 55 + u / 120 + (lab[i] || 0));
    if (S.crown === 'ribbon') {   // лента, сложенная гармошкой: тонкий лист, зигзаг вдоль лучей
      const per = 70, A = 0.012 + 0.02 * lush, f = ((u + 0.35 * v) / per) - Math.floor((u + 0.35 * v) / per);
      Cb[i] = p.s0 + A * (2 * Math.abs(2 * f - 1) - 1);
      H[i] = Math.max(1.8 / dist, 0.65 * 4 * A * cell * 1.06 / per); crownDom[i] = 0; continue;
    }
    const s = Cb[i], ee = Math.min(e[i], Rn[i]);
    // «стволы и ветки»: круглое сечение
    const trunk = s * cell * Math.sqrt(Math.max(ee * (2 * Rn[i] - ee), 0)) / dist * 0.95 + 0.0015;
    let crown = 0;
    const t = Math.min(1, Math.max(0, (Fr[i] - 0.3) / 0.7));
    if (S.crown === 'tree' || S.crown === 'bonsai') {
      const tall = Math.min(1, Math.max(0, (Gt[i] * cell - 100) / 80));
      const pads = S.crown === 'tree' ? 0.35 + 0.65 * Math.pow(Math.max(Math.cos(2 * Math.PI * (t * 2.2 - 0.1)), 0), 0.8)
        : 0.15 + 0.85 * Math.pow(Math.max(Math.cos(2 * Math.PI * (t * 1.8 - 0.15)), 0), 1.2);
      const amp = S.crown === 'tree' ? 0.022 + 0.035 * lush : 0.03 + 0.04 * lush;
      crown = amp * Math.pow(Math.sin(Math.PI * t), 0.5) * pads * tall * Math.pow(ee / Rn[i], 0.35);
    } else if (S.crown === 'branch') {
      const tb = Math.min(1, Math.max(0, (Fr[i] - 0.15) / 0.85));
      const pads = 0.25 + 0.75 * Math.pow(Math.max(Math.cos(2 * Math.PI * (tb * 3.1 + 0.2)), 0), 1.4);
      crown = (0.012 + 0.022 * lush) * Math.pow(Math.sin(Math.PI * tb), 0.6) * pads * Math.pow(ee / Rn[i], 0.4);
    } else if (S.crown === 'stone') crown = (0.025 + 0.04 * lush) * Math.pow(e[i] / emax, 0.6);
    else if (S.crown === 'wave') crown = (0.006 + 0.012 * lush) * (0.5 + 0.5 * Math.sin(v / 9)) * Math.sqrt(ee / Rn[i]) + trunk * 0.2;
    else if (S.crown === 'bird' && birdR) {
      const dd = Math.hypot(r - birdR0, c - birdC0) / birdR;
      if (dd < 1) crown = birdA * Math.sqrt(1 - dd * dd) * Math.pow(ee / Rn[i], 0.25);
    }
    H[i] = Math.max(trunk, crown); crownDom[i] = crown > trunk ? 1 : 0;
    if (S.fam === 'tubes') crownDom[i] = S.leaves && Fr[i] >= S.crownFrom ? 1 : 0;
  }
  // птица: тело вытянуто вдоль луча, голова и хвост — сдвиг по s
  const birdBlobs = [];
  if (style === 'bird' && birdR && S.fam !== 'tubes') {
    const sc = Cb[ebest];
    birdBlobs.push({ r: birdR0 - birdR * 0.35, c: birdC0, R: birdR * 0.6, s: sc + birdA * 1.0, A: birdA * 0.45 });   // голова
    birdBlobs.push({ r: birdR0 + birdR * 0.15, c: birdC0, R: birdR * 0.45, s: sc - birdA * 1.15, A: birdA * 0.55 }); // хвост
  }
  // 5. тело — поле в координатах (столбец, строка, s)
  let smin = 1, smax = 0, dsum = 0, dn = 0;
  for (let i = 0; i < R * C; i += 7) if (mask[i]) { const r = (i / C) | 0, c = i % C; dsum += rayLen(U(c), Vv(r)); dn++; }
  const dmean = dsum / Math.max(1, dn), target = Math.max(0.7, cell * p.s0 * 0.9) / dmean;
  // трубки: сферы вдоль скелета; проекция сферы радиуса e·cell·s — диск радиуса e клеток, т.е. внутри буквы
  const pts = [];
  if (S.fam === 'tubes') {
    const gl = new Float32Array(R * C).fill(-1e9), sl = new Float32Array(R * C);
    for (const q of order) {
      const pq = par[q], last = pq >= 0 ? gl[pq] : -1e9, lastS = pq >= 0 ? sl[pq] : sC[q];
      const depthJump = Math.abs(sC[q] - lastS) * D / Math.max(0.5, e[q] * cell * sC[q]);   // скачок вдоль луча в радиусах
      if (pq < 0 || deg[q] !== 2 || g[q] - last >= Math.max(1, e[q] * 0.35) || depthJump > 0.35) { pts.push([(q / C) | 0, q % C, sC[q], e[q]]); gl[q] = g[q]; sl[q] = sC[q]; }
      else { gl[q] = last; sl[q] = lastS; }
      if (S.knobs && deg[q] === 1 && pq >= 0) {     // коралл: бугорки на концах
        const dS_ = e[q] * cell * sC[q] / rayLen(U(q % C), Vv((q / C) | 0));
        pts.push([(q / C) | 0, q % C, sC[q] + 1.5 * dS_, e[q] * 0.85], [(q / C) | 0, q % C, sC[q] - 1.5 * dS_, e[q] * 0.8]);
      }
    }
    if (S.bird && ebest >= 0) {                     // птица: овальное тело вдоль луча
      const r0 = birdR0, c0 = birdC0, eb = e[ebest], sb = sC[near[ebest]] + (rnd() < 0.5 ? -1 : 1) * spread * 0.25;
      const step = eb * cell * sb / rayLen(U(c0), Vv(r0)) * 0.85;
      { const wu = [Lx - U(c0), Ly - Wb - Vv(r0), D], wl = Math.hypot(...wu); birdAt = { c: [Lx - sb * wu[0], Ly - sb * wu[1], D - sb * wu[2]], dir: wu.map(z => z / wl), R: eb * cell * sb * 1.25, L: 7 * step * (0.9 + 0.3 * lush) * wl }; }   // где птица — для раскраски
      [0.5, 0.78, 0.95, 1, 0.97, 0.88, 0.72, 0.55].forEach((f, j) => pts.push([r0, c0, sb + (j - 3.5) * step * (0.9 + 0.3 * lush), eb * f]));
    }
    for (const [r, c, sq, ee] of pts) { const hs = (ee + 2) * cell * sq / rayLen(U(c), Vv(r)); smin = Math.min(smin, sq - hs); smax = Math.max(smax, sq + hs); }
  }
  for (let i = 0; i < R * C; i++) if (mask[i]) { smin = Math.min(smin, Cb[i] - 1.35 * H[i]); smax = Math.max(smax, Cb[i] + 1.35 * H[i]); }
  for (const b of birdBlobs) { smin = Math.min(smin, b.s - 1.2 * b.A); smax = Math.max(smax, b.s + 1.2 * b.A); }
  const NK = Math.max(40, Math.min(220, Math.ceil((smax - smin) / target)));
  const dS = (smax - smin) / NK, S0 = smin - dS;
  const nx = C + 2, ny = R + 2, nz = NK + 3;
  const Fld = new Float32Array(nx * ny * nz).fill(-1);
  const colK0 = new Int32Array(nx * ny).fill(nz), colK1 = new Int32Array(nx * ny).fill(-1);
  const nsc = style === 'stone' ? 0.35 : 0.25, nfreq = style === 'stone' ? 16 : 10;
  progress(0.3, 'Объём');
  if (S.fam === 'tubes') {
    const colPos = new Uint8Array(nx * ny);
    for (const [rq, cq, sq, ee] of pts) {
      const dist = rayLen(U(cq), Vv(rq)), lat = cell * sq, rho = (ee + 0.5) * lat, rad = Math.ceil(ee + 1.5);
      for (let dr = -rad; dr <= rad; dr++) for (let dc = -rad; dc <= rad; dc++) {
        const r = rq + dr, c = cq + dc; if (r < 0 || c < 0 || r >= R || c >= C || !mask[r * C + c]) continue;
        const dl = Math.hypot(dr, dc) * lat; if (dl > rho + lat) continue;
        const hs = Math.sqrt(Math.max(0, (rho + lat) ** 2 - dl * dl)) / dist;
        const k0 = Math.max(0, Math.floor((sq - hs - S0) / dS)), k1 = Math.min(nz - 1, Math.ceil((sq + hs - S0) / dS));
        const col = (c + 1) + nx * (r + 1);
        if (k0 < colK0[col]) colK0[col] = k0; if (k1 > colK1[col]) colK1[col] = k1;
        for (let k = k0; k <= k1; k++) {
          const ds = (S0 + k * dS - sq) * dist, f = (rho - Math.hypot(dl, ds)) / lat;
          const v = f > 1 ? 1 : f < -1 ? -1 : f, idx = col + nx * ny * k;
          if (v > Fld[idx]) { Fld[idx] = v; if (v > 0) colPos[col] = 1; }
        }
      }
    }
    // клетки буквы, не накрытые ни одной сферой (острые углы), — тонкая пластина вдоль луча
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const i = r * C + c, col = (c + 1) + nx * (r + 1); if (!mask[i] || colPos[col]) continue;
      const cc = Cb[i], hc = Math.max(H[i] * 0.5, 0.9 * cell * cc / rayLen(U(c), Vv(r)));
      const k0 = Math.max(0, Math.floor((cc - 1.4 * hc - S0) / dS) - 1), k1 = Math.min(nz - 1, Math.ceil((cc + 1.4 * hc - S0) / dS) + 1);
      colK0[col] = Math.min(colK0[col], k0); colK1[col] = Math.max(colK1[col], k1);
      for (let k = k0; k <= k1; k++) { const idx = col + nx * ny * k, v = Math.max(-1, Math.min(1, (hc - Math.abs(S0 + k * dS - cc)) / dS)); if (v > Fld[idx]) Fld[idx] = v; }
    }
  } else {
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    const i = r * C + c; if (!mask[i]) continue;
    const hc = H[i], cc = Cb[i];
    let k0 = Math.max(0, Math.floor((cc - 1.4 * hc - S0) / dS) - 1), k1 = Math.min(nz - 1, Math.ceil((cc + 1.4 * hc - S0) / dS) + 1);
    const blobs = [];
    for (const b of birdBlobs) {
      const dd = Math.hypot(r - b.r, c - b.c) / b.R;
      if (dd < 1) { const hb = b.A * Math.sqrt(1 - dd * dd); blobs.push([b.s, hb]); k0 = Math.min(k0, Math.max(0, Math.floor((b.s - hb - S0) / dS) - 1)); k1 = Math.max(k1, Math.min(nz - 1, Math.ceil((b.s + hb - S0) / dS) + 1)); }
    }
    const col = (c + 1) + nx * (r + 1);
    colK0[col] = k0; colK1[col] = k1;
    for (let k = k0; k <= k1; k++) {
      const s = S0 + k * dS; let h = hc;
      if (crownDom[i]) h = hc * Math.max(0.72, 1 + nsc * vnoise(c / nfreq, r / nfreq, (s - S0) / (dS * nfreq * 0.6), p.seed));
      let f = h - Math.abs(s - cc);
      for (const [bs, bh] of blobs) f = Math.max(f, bh - Math.abs(s - bs));
      Fld[col + nx * ny * k] = Math.max(-1, Math.min(1, f / dS));   // ±1: граница ровно посередине между клетками
    }
  }
  }
  fixCheckerboard(Fld, nx, ny, nz, colK0, colK1);
  progress(0.45, 'Поверхность');
  const sn = surfaceNets(Fld, nx, ny, nz, colK0, colK1);
  const tField = performance.now();
  progress(0.62, 'Сглаживание');
  const P = new Float32Array(sn.V.length);
  const toWorld = (cf, rf, s, out, o) => { const u = U(cf), v = Vv(rf); out[o] = Lx + s * (u - Lx); out[o + 1] = Ly + s * (Wb + v - Ly); out[o + 2] = D + s * (0 - D); };
  for (let j = 0; j < sn.V.length; j += 3) toWorld(sn.V[j] - 1, sn.V[j + 1] - 1, S0 + sn.V[j + 2] * dS, P, j);
  taubin(P, sn.T, S.fam === 'tubes' ? 8 : 5);
  const pr = pruneMesh(P, sn.T);   // связность: оторванные микрочастицы не попадут в STL
  const T = pr.T;
  let vol = 0, area = 0;
  for (let j = 0; j < T.length; j += 3) {
    const a = 3 * T[j], b = 3 * T[j + 1], c = 3 * T[j + 2];
    const ux_ = P[b] - P[a], uy_ = P[b + 1] - P[a + 1], uz_ = P[b + 2] - P[a + 2], vx_ = P[c] - P[a], vy_ = P[c + 1] - P[a + 1], vz_ = P[c + 2] - P[a + 2];
    area += 0.5 * Math.hypot(uy_ * vz_ - uz_ * vy_, uz_ * vx_ - ux_ * vz_, ux_ * vy_ - uy_ * vx_);
    vol += (P[a] * (P[b + 1] * P[c + 2] - P[b + 2] * P[c + 1]) - P[a + 1] * (P[b] * P[c + 2] - P[b + 2] * P[c]) + P[a + 2] * (P[b] * P[c + 1] - P[b + 1] * P[c])) / 6;
  }
  if (vol < 0) { for (let j = 0; j < T.length; j += 3) { const tmp = T[j + 1]; T[j + 1] = T[j + 2]; T[j + 2] = tmp; } vol = -vol; }
  const W3 = (r, c, s) => { const o = [0, 0, 0]; toWorld(c, r, s, o, 0); return o; };
  const Lp = [Lx, Ly, D];
  progress(0.7, 'Листья');
  // 6. листья. Лист, чья тень целиком внутри буквы, может висеть перед/за кроной вдоль луча в любой
  //    ориентации. Листья, торчащие НАРУЖУ маски, — только ребром к свету (плоскость листа содержит луч),
  //    толщина 1,2 мм: их тень — нитка, которую растворяет полутень.
  const leaves = [], twigs = [];
  let stray = 0, nLeaves = 0, nEdge = 0;
  const edgeRanges = [];
  const nL = S.leaves ? Math.round(S.leaves * (0.25 + 0.75 * lush)) : 0;
  const edgeMax = Math.round(nL * (p.lampDiam >= 6 ? 0.22 : 0.12)), th = 1.2;   // при точечной лампе нитки заметнее
  const toCell = (X) => { const t = D / (D - X[2]); const wx = Lx + t * (X[0] - Lx), wy = Ly + t * (X[1] - Ly); return [Math.round(baseRow - (wy - Wb) / cell), Math.round((wx - ux) / cell + cx0)]; };
  const deepInside = (X) => { const [r, c] = toCell(X); return r >= 0 && c >= 0 && r < R && c < C && mask[r * C + c] && e[r * C + c] >= 1.5; };
  const rndUnit = () => { let v; do { v = [rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1]; } while (Math.hypot(...v) > 1 || Math.hypot(...v) < 0.2); const l = Math.hypot(...v); return v.map(z => z / l); };
  const cross = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const add = (A, v, k) => [A[0] + v[0] * k, A[1] + v[1] * k, A[2] + v[2] * k];
  if (nL) {
    const cand = [], wts = [];
    const useAll = style === 'branch' || style === 'bird';
    for (let i = 0; i < R * C; i++) if (mask[i] && (crownDom[i] || (useAll && Fr[i] > 0.35 && sk[i]))) { cand.push(i); wts.push(Math.max(H[i], 0.004)); }
    const cum = new Float32Array(wts.length); let acc = 0; for (let j = 0; j < wts.length; j++) { acc += wts[j]; cum[j] = acc; }
    for (let L = 0; L < nL * 2 && nLeaves < nL && cand.length; L++) {
      const x = rnd() * acc; let lo = 0, hi = cum.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (cum[m] < x) lo = m + 1; else hi = m; }
      const i = cand[lo], r = (i / C) | 0, c = i % C;
      if (birdR && Math.hypot(r - birdR0, c - birdC0) < birdR * 1.1) continue;     // не на птице
      const len = S.leafLen + rnd() * 8, wid = len * (0.36 + rnd() * 0.12);
      // а) свободный лист вдоль луча
      const side = rnd() < 0.5 ? -1 : 1, sl = Cb[i] + side * (H[i] * (1.0 + 0.3 * rnd()) + 0.004 + rnd() * (0.006 + 0.03 * lush) * (S.crownDepth || 1));
      if (sl > 0.08 && sl < 0.92) {
        const Pb = W3(r, c, sl);
        let placed = false;
        for (let tries = 0; tries < 4 && !placed; tries++) {
          const a0 = rndUnit(); let b = cross(a0, rndUnit()); const bl = Math.hypot(...b); if (bl < 0.1) continue; b = b.map(z => z / bl);
          const n = cross(a0, b), Pc = add(Pb, a0, len * 0.5);
          if (!deepInside(Pb) || !deepInside(add(Pb, a0, len)) || !deepInside(add(Pc, b, wid * 0.5)) || !deepInside(add(Pc, b, -wid * 0.5))) continue;
          leaf(leaves, a0.map(z => z * len), b.map(z => z * wid), n.map(z => z * th), Pc);
          rod(twigs, W3(r, c, Cb[i] + side * H[i] * 0.5), add(Pb, a0, 1.5), 0.8);       // веточка вдоль луча — тень точка
          placed = true; nLeaves++;
        }
        if (placed) continue;
      }
      if (nEdge >= edgeMax) continue;
      // б) лист наружу — строго ребром к свету
      const s = Cb[i] + (rnd() * 2 - 1) * 0.75 * H[i];
      const P0 = W3(r, c, s);
      const wv = [U(c) - Lx, Wb + Vv(r) - Ly, -D], wl = Math.hypot(...wv); const rh = wv.map(z => z / wl);
      let q = [rnd() - 0.5, rnd() - 0.5 + S.leafUp, rnd() - 0.5];
      const dq = q[0] * rh[0] + q[1] * rh[1] + q[2] * rh[2]; q = q.map((z, k) => z - dq * rh[k]); const ql = Math.hypot(...q) || 1; q = q.map(z => z / ql);
      const dd = 2.5 + rnd() * (style === 'bonsai' ? 5 : 8);
      const Pb = add(P0, q, dd);
      const phi = (rnd() < 0.5 ? -1 : 1) * (0.55 + 0.6 * rnd()), a0 = q.map((z, k) => z * Math.cos(phi) + rh[k] * Math.sin(phi));
      const n = cross(q, rh); const nl = Math.hypot(...n) || 1; for (let k = 0; k < 3; k++) n[k] /= nl;
      const b = cross(n, a0);
      const Pc = add(Pb, a0, len * 0.5);
      const l0 = leaves.length, t0 = twigs.length;
      leaf(leaves, a0.map(z => z * len), b.map(z => z * wid), n.map(z => z * th), Pc);
      fin(twigs, Lp, P0, add(Pb, a0, 1.5), 1.6, th);
      edgeRanges.push([l0, leaves.length, t0, twigs.length]);                                     // черешок — тоже ребром к свету
      nLeaves++; nEdge++;
      const sp = (D - Pc[2]) / D;  // s листа
      stray = Math.max(stray, Math.min(1, (th / sp) / Math.max(0.1, p.lampDiam * (1 - sp) / sp)));
    }
  }
  // 7. отдельные точки и огласовки — на тонких ножках-пластинах ребром к свету
  const mainSk = []; for (const q of order) if (lab[q] && isMain[lab[q]]) mainSk.push(q);
  let rodStray = 0, nMarks = 0;
  for (let k = 1; k <= ncomp; k++) {
    if (isMain[k] || root[k] < 0) continue;
    const a = root[k], ar = (a / C) | 0, ac = a % C; let best = -1, bd = 1e9;
    for (const q of mainSk) { const d = Math.hypot(((q / C) | 0) - ar, (q % C) - ac); if (d < bd) { bd = d; best = q; } }
    if (best < 0) continue;
    const A = W3(ar, ac, sC[a]), B = W3((best / C) | 0, best % C, sC[best]);
    fin(twigs, Lp, A, B, 3.0, 1.2); nMarks++;
    rodStray = Math.max(rodStray, Math.min(1, (1.2 / p.s0) / Math.max(0.1, p.lampDiam * (1 - p.s0) / p.s0)));
  }
  // 8. подставка: верх — наклонная плоскость «лампа — низ надписи», её тень не попадает в слово
  let rx0 = 1e9, rx1 = -1e9, rz0 = 1e9, rz1 = -1e9;
  for (let k = 1; k <= ncomp; k++) if (isMain[k] && root[k] >= 0) { const q = root[k], w = W3((q / C) | 0, q % C, sC[q]); rx0 = Math.min(rx0, w[0]); rx1 = Math.max(rx1, w[0]); rz0 = Math.min(rz0, w[2]); rz1 = Math.max(rz1, w[2]); }
  let bx0 = 1e9, bx1 = -1e9, bz0 = 1e9, bz1 = -1e9;
  for (let j = 0; j < P.length; j += 3) { bx0 = Math.min(bx0, P[j]); bx1 = Math.max(bx1, P[j]); bz0 = Math.min(bz0, P[j + 2]); bz1 = Math.max(bz1, P[j + 2]); }
  const ped = { cx: (rx0 + rx1) / 2, cz: (rz0 + rz1) / 2, rx: (rx1 - rx0) / 2 + Math.max(18, 0.2 * (bx1 - bx0)), rz: (rz1 - rz0) / 2 + Math.max(18, 0.22 * (bz1 - bz0)) };
  const topY = (z) => Ly + (1 - z / D) * (Wb - Ly) + 0.3;
  ped.hMin = topY(ped.cz + ped.rz); ped.hMax = topY(ped.cz - ped.rz);
  const pedTris = [];
  pedestal(pedTris, ped, topY);
  progress(0.8, 'Проверка тени');
  // 9. проверка: растеризуем тень всей модели на стену и сравниваем с маской
  const sub = 2, mC = Math.round(C * 0.35) + 4, mR = Math.round(R * 0.25) + 4;
  const view = { u0: U(-0.5 - mC), v1: (baseRow + 0.5 + mR) * cell, px: cell / sub, W: (C + 2 * mC) * sub, H: (R + 2 * mR) * sub };
  const lampG = { Lx, Ly, D, Wb };
  const blurPx = (p.lampDiam * (1 - p.s0) / p.s0) / view.px;   // ширина полутени в пикселях растра
  const posPed = new Float32Array(pedTris);
  let posLeaves, posTwigs, shadow, cmp;
  let leafArr = leaves, twigArr = twigs, ranges = edgeRanges;
  for (let pass = 0; ; pass++) {
    posLeaves = new Float32Array(leafArr); posTwigs = new Float32Array(twigArr);
    const parts = [{ pos: P, idx: T }, { pos: posTwigs, idx: null }, { pos: posLeaves, idx: null }, { pos: posPed, idx: null }];
    shadow = rasterShadow(parts, lampG, view, null);
    cmp = compareWithMask(shadow, view, mask, R, C, mC, mR, sub, baseRow, blurPx);
    if (cmp.iou >= 0.975 || pass >= 5 || !ranges.length) break;
    // убираем листья «наружу», чья тень попала в лишнюю (красную) зону — проверка честная, по растру
    const top = Wb + view.v1, inv = 1 / (view.px * sub);
    const bad = (A, i0, i1) => {
      for (let j = i0; j < i1; j += 3) {
        const t = D / (D - A[j + 2]); const wx = Lx + t * (A[j] - Lx), wy = Ly + t * (A[j + 1] - Ly);
        const cc = Math.floor((wx - view.u0) * inv), rr = Math.floor((top - wy) * inv);
        if (cc >= 0 && rr >= 0 && cc < cmp.VC && rr < cmp.VR && cmp.err[rr * cmp.VC + cc] === 1) return true;
      }
      return false;
    };
    const drop = new Set(); ranges.forEach((r, k) => { if (bad(leafArr, r[0], r[1]) || bad(twigArr, r[2], r[3])) drop.add(k); });
    if (!drop.size) break;
    const nl = [], nt = [], nr = [];
    let lp = 0, tp = 0;
    ranges.forEach((r, k) => {
      for (let j = lp; j < r[0]; j++) nl.push(leafArr[j]); for (let j = tp; j < r[2]; j++) nt.push(twigArr[j]);
      if (!drop.has(k)) { const a = nl.length, b = nt.length; for (let j = r[0]; j < r[1]; j++) nl.push(leafArr[j]); for (let j = r[2]; j < r[3]; j++) nt.push(twigArr[j]); nr.push([a, nl.length, b, nt.length]); }
      lp = r[1]; tp = r[3];
    });
    for (let j = lp; j < leafArr.length; j++) nl.push(leafArr[j]); for (let j = tp; j < twigArr.length; j++) nt.push(twigArr[j]);
    nLeaves -= drop.size; nEdge -= drop.size; leafArr = nl; twigArr = nt; ranges = nr;
  }
  progress(0.95, 'Готово');
  const pedVol = soupVolume(posPed), leafVol = soupVolume(posLeaves), twigVol = soupVolume(posTwigs);
  const maskOut = new Uint8Array(mask);
  const msg = {
    styleId: p.style, bird: birdAt, pos: P, idx: T, leaves: posLeaves, twigs: posTwigs, ped: posPed, pedInfo: ped,
    mask: maskOut, R, C, cell, baseRow, mC, mR, sub, view, blurPx, lamp: lampG, shadow, err: cmp.err, errVC: cmp.VC, errVR: cmp.VR,
    metrics: {
      iou: cmp.iou, extra: cmp.extra, miss: cmp.miss,
      vol: vol / 1000, area: area / 100, pedVol: pedVol / 1000, leafVol: leafVol / 1000, twigVol: twigVol / 1000,
      nLeaves, nEdge, nMarks, parts: pr.parts, removed: pr.removed, stray: Math.max(stray, rodStray), blur: p.lampDiam * (1 - p.s0) / p.s0,
      ms: Math.round(performance.now() - t0), msField: Math.round(tField - t0), grid: `${C}×${R}×${NK}`, tris: T.length / 3 + (leaves.length + twigs.length + pedTris.length) / 9,
    },
  };
  return { msg, transfer: [P.buffer, T.buffer, posLeaves.buffer, posTwigs.buffer, posPed.buffer, maskOut.buffer, shadow.buffer, cmp.err.buffer] };
}

/* ───────── Ажур: цельный предмет, сквозные каналы вдоль лучей → слово светом внутри тени ───────── */
function generateCarve(job, word, S, progress, t0) {
  const p = job.params, cell = job.cell, R0 = job.R, C0 = job.C;
  const Lx = p.lampX, Ly = p.lampY, D = p.D, Wb = p.Wb, s0 = p.s0, T = 3.6;
  let minR = R0, maxR = -1, minC = C0, maxC = -1;
  for (let i = 0; i < R0 * C0; i++) if (word[i]) { const r = (i / C0) | 0, c = i % C0; if (r < minR) minR = r; if (r > maxR) maxR = r; if (c < minC) minC = c; if (c > maxC) maxC = c; }
  if (maxR < 0) throw new Error('Пустая маска');
  const cx00 = (C0 - 1) / 2, base0 = maxR;
  const wordW = (maxC - minC + 1) * cell, wordH = (maxR - minR + 1) * cell;
  const uc = ((minC + maxC) / 2 - cx00) * cell + (p.wordX || 0);
  const marginW = 0.1 * Math.max(wordW, wordH) + 4 * cell;
  // ось предмета — на луче к центру надписи, на доле пути s0
  const xc = Lx + s0 * (uc - Lx), zc = D * (1 - s0);
  // нужная полуширина (мир) по высоте мира y: надпись + поле, увеличенная для передней стенки
  const half = new Float32Array(R0);
  for (let r = 0; r < R0; r++) { let m = -1; for (let c = 0; c < C0; c++) if (word[r * C0 + c]) m = Math.max(m, Math.abs((c - cx00) * cell + (p.wordX || 0) - uc)); half[r] = m; }
  const mRows = Math.ceil(marginW / cell);
  const reqWall = (hw) => {    // полуширина на стене для высоты hw (с полем)
    const r = Math.round(base0 - (hw - Wb) / cell); let m = -1;
    for (let rr = r - mRows; rr <= r + mRows; rr++) if (rr >= 0 && rr < R0 && half[rr] >= 0) m = Math.max(m, half[rr]);
    return m < 0 ? -1 : m + marginW;
  };
  let Rmax = 0; for (let r = minR; r <= maxR; r++) Rmax = Math.max(Rmax, half[r] + marginW);
  Rmax *= s0;
  const sF = Math.max(0.12, s0 - Rmax / D);                       // передняя стенка ближе к лампе
  const hwTop = Wb + wordH + marginW, hwLow = Wb - marginW;
  let H = Math.max(Ly + sF * (hwTop - Ly), 20);
  const yLowWord = Math.max(0, Ly + s0 * (hwLow - Ly));
  const shape = S.shape;
  const sc = s0;                                                  // ширина силуэта — с глубины оси
  const reqY = (y) => { const hw = Ly + (y - Ly) / sc; const w = reqWall(hw); return w < 0 ? 0 : w * sc; };
  let Rp, sd, Rb, Htop = H;
  if (shape === 'cylinder') {
    const Rc = Rmax * 1.03;
    Rp = () => Rc; Rb = Rc;
  } else if (shape === 'vase') {
    const prof = (t) => { t = Math.min(1, Math.max(0, t)); return 0.7 + 0.3 * Math.sin(Math.PI * Math.min(1, 0.1 + t * 0.85)) + (t > 0.9 ? (t - 0.9) * 0.8 : 0); };
    H = Math.max(H, 1.4 * Rmax); Htop = H;                       // ваза выше, чем шире
    let K = Rmax * 1.02;                                            // плавная форма вазы, не уже надписи
    for (let y = 0; y <= H; y += H / 80) { const rq = reqY(y); if (rq > 0) K = Math.max(K, rq * 1.03 / prof(y / H)); }
    Rp = (y) => K * prof(y / H); Rb = K * 1.05;
    for (let y = 0; y <= H; y += H / 60) Rb = Math.max(Rb, Rp(y));
  }
  let ycS = 0, Rs = 0, hx = 0, hz = 0, cth = 1, sth = 0;
  if (shape === 'sphere') {
    ycS = (yLowWord + H) / 2;
    Rs = Math.hypot(Rmax, (H - yLowWord) / 2) * 1.05; Rb = Rs; Htop = ycS + 0.86 * Rs;
  } else if (shape === 'box') {
    hx = Rmax * 1.03; hz = hx * 0.85; Rb = Math.hypot(hx, hz);
    const th = Math.atan2(Lx - xc, D - zc); cth = Math.cos(th); sth = Math.sin(th);
  }
  const SD = (x, y, z) => {          // знаковое расстояние до стенок (отрицательно — внутри материала)
    if (y < -1) return 1;
    if (shape === 'sphere') {
      const d3 = Math.hypot(x - xc, y - ycS, z - zc) - Rs;
      let f = Math.max(Math.abs(d3 + T / 2) - T / 2, -y, y - Htop);
      if (ycS - Rs < 0) { const rr = Math.sqrt(Math.max(0, Rs * Rs - ycS * ycS)); f = Math.min(f, Math.max(y - T, -y, Math.hypot(x - xc, z - zc) - rr)); }
      return f;
    }
    let d;
    if (shape === 'box') { const lx = (x - xc) * cth - (z - zc) * sth, lz = (x - xc) * sth + (z - zc) * cth; d = Math.max(Math.abs(lx) - hx, Math.abs(lz) - hz); }
    else d = Math.hypot(x - xc, z - zc) - Rp(Math.max(0, Math.min(H, y)));
    const side = Math.max(Math.abs(d + T / 2) - T / 2, -y, y - H);
    const bottom = Math.max(y - T, -y, d);
    return Math.min(side, bottom);
  };
  // сетка: проекция ограничивающего цилиндра на стену
  let uMin = 1e9, uMax = -1e9, hMin = 1e9, hMax = -1e9;
  for (const yy of [0, Htop + 2]) for (let a = 0; a < 16; a++) {
    const x = xc + (Rb + T) * Math.cos(a * Math.PI / 8), z = zc + (Rb + T) * Math.sin(a * Math.PI / 8), t = D / (D - z);
    const wx = Lx + t * (x - Lx) - (p.wordX || 0), wy = Ly + t * (yy - Ly);
    uMin = Math.min(uMin, wx); uMax = Math.max(uMax, wx); hMin = Math.min(hMin, wy); hMax = Math.max(hMax, wy);
  }
  const cLo = Math.floor(uMin / cell + cx00) - 2, cHi = Math.ceil(uMax / cell + cx00) + 2;
  const rLo = Math.floor(base0 - (hMax - Wb) / cell) - 2, rHi = Math.ceil(base0 - (hMin - Wb) / cell) + 2;
  const offC = -Math.min(0, cLo), offR = -Math.min(0, rLo);
  const C = Math.max(C0 + offC, cHi + offC + 1), R = Math.max(R0 + offR, rHi + offR + 1);
  const cx0 = cx00 + offC, baseRow = base0 + offR;
  const carve = new Uint8Array(R * C);
  for (let r = 0; r < R0; r++) for (let c = 0; c < C0; c++) if (word[r * C0 + c]) carve[(r + offR) * C + c + offC] = 1;
  const U = (c) => (c - cx0) * cell + (p.wordX || 0), HW = (r) => Wb + (baseRow - r) * cell;
  const smin = Math.max(0.03, 1 - (zc + Rb + T + 2) / D), smax = Math.min(0.97, 1 - (zc - Rb - T - 2) / D);
  const dmean = Math.hypot(uc - Lx, Wb + wordH / 2 - Ly, D);
  const target = Math.max(0.7, cell * s0 * 0.8) / dmean;
  const NK = Math.max(40, Math.min(190, Math.ceil((smax - smin) / target)));
  const dS = (smax - smin) / NK, S0 = smin - dS;
  const nx = C + 2, ny = R + 2, nz = NK + 3, sz = nx * ny;
  const Fld = new Float32Array(sz * nz).fill(-1);
  const colK0 = new Int32Array(sz).fill(nz), colK1 = new Int32Array(sz).fill(-1);
  const sil = new Uint8Array(R * C);
  // орнамент-маскировка: отверстия только в ОДНОЙ из двух стенок на луче — свет не проходит, тень не меняется,
  // а буквы на самом предмете теряются в узоре
  const dWord = edt(carve, R, C), strokeMM = Math.max(8, p.dilMM * 2 + 6);
  const orn = p.lush > 0.02 ? (() => {
    const sp = Math.max(10, strokeMM * (2.6 - 1.2 * p.lush)), rad = sp * (0.2 + 0.14 * p.lush), rowH = sp * 0.866;
    return (u, hw, i) => {
      if (dWord[i] < 2.2) return 0;                                    // возле букв стенку не трогаем
      const j = Math.round(hw / rowH), off = (j & 1) * sp / 2, k = Math.round((u - off) / sp);
      const du = u - off - k * sp, dv = hw - j * rowH;
      if (du * du + dv * dv > rad * rad) return 0;
      return ((k + j) & 1) ? 1 : 2;                                     // 1 — передняя стенка, 2 — задняя
    };
  })() : null;
  let nOrn = 0;
  const colBuf = new Float32Array(nz);
  progress(0.15, 'Форма предмета');
  const fillCol = (r, c, useCarve) => {
    const u = U(c), hw = HW(r), col = (c + 1) + nx * (r + 1);
    // интервал s, где луч внутри ограничивающего цилиндра
    const ax = Lx - xc, az = D - zc, bx = u - Lx, bz = -D;
    const A = bx * bx + bz * bz, B = 2 * (ax * bx + az * bz), Cq = ax * ax + az * az - (Rb + T + 1) ** 2, disc = B * B - 4 * A * Cq;
    if (disc <= 0) return;
    const sq = Math.sqrt(disc); let sa = (-B - sq) / (2 * A), sb = (-B + sq) / (2 * A);
    const k0 = Math.max(0, Math.floor((sa - S0) / dS) - 1), k1 = Math.min(nz - 1, Math.ceil((sb - S0) / dS) + 1);
    let any = false, kk0 = nz, kk1 = -1;
    const stepMM = dS * Math.hypot(u - Lx, hw - Ly, D);
    const ornT = useCarve && orn && !carve[r * C + c] ? orn(u, hw, r * C + c) : 0;
    if (ornT) colBuf.fill(-1, k0, k1 + 1);
    for (let k = k0; k <= k1; k++) {
      const s = S0 + k * dS, x = Lx + s * (u - Lx), y = Ly + s * (hw - Ly), z = D * (1 - s);
      const sdv = SD(x, y, z), f = -sdv / Math.max(cell * s, stepMM);
      if (f <= -1) { const jump = Math.floor((0.7 * sdv - cell * s) / stepMM); if (jump > 1) k += jump - 1; continue; }   // далеко от стенки — шагаем крупно
      { let v = f > 1 ? 1 : f; if (v > 0) any = true; if (useCarve && carve[r * C + c]) v = -1; Fld[col + sz * k] = v; if (ornT) colBuf[k] = v; if (k < kk0) kk0 = k; if (k > kk1) kk1 = k; }
    }
    if (ornT && kk1 >= 0) {           // ровно две стенки на луче → открываем только одну из них
      const runs = []; let st = -1;
      for (let k = kk0; k <= kk1 + 1; k++) { const pos = k <= kk1 && colBuf[k] > 0; if (pos && st < 0) st = k; if (!pos && st >= 0) { runs.push([st, k - 1]); st = -1; } }
      if (runs.length === 2) { const [a, b] = runs[ornT - 1]; for (let k = a - 1; k <= b + 1; k++) if (k >= 0 && k < nz) Fld[col + sz * k] = -1; nOrn++; }
    }
    if (any) sil[r * C + c] = 1;
    if (kk1 >= 0) { colK0[col] = Math.min(colK0[col], kk0); colK1[col] = Math.max(colK1[col], kk1); }
  };
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) fillCol(r, c, true);
  progress(0.35, 'Перемычки');
  // перемычки: материал вне букв должен быть одним куском (островки в «о», «ه» иначе выпадут)
  const solid = new Uint8Array(R * C), bridge = new Uint8Array(R * C);
  for (let i = 0; i < R * C; i++) solid[i] = sil[i] && !carve[i] ? 1 : 0;
  const N4 = [-C, C, -1, 1];
  for (let pass = 0; pass < 40; pass++) {
    const lab = new Int32Array(R * C); let n = 0, best = 0, bestSize = 0; const sizes = [0];
    for (let i = 0; i < R * C; i++) if (solid[i] && !lab[i]) {
      n++; let cnt = 0; const st = [i]; lab[i] = n;
      while (st.length) { const q = st.pop(); cnt++; const r = (q / C) | 0, c = q % C; for (const o of N4) { const w = q + o; if (w < 0 || w >= R * C || (o === -1 && c === 0) || (o === 1 && c === C - 1)) continue; if (solid[w] && !lab[w]) { lab[w] = n; st.push(w); } } }
      sizes.push(cnt); if (cnt > bestSize) { bestSize = cnt; best = n; }
    }
    if (n <= 1) break;
    // BFS от главного куска через вырезанные клетки до ближайшего другого куска
    const prev = new Int32Array(R * C).fill(-2), qq = [];
    for (let i = 0; i < R * C; i++) if (lab[i] === best) { prev[i] = -1; qq.push(i); }
    let hit = -1;
    for (let h = 0; h < qq.length && hit < 0; h++) {
      const q = qq[h], c = q % C;
      for (const o of N4) { const w = q + o; if (w < 0 || w >= R * C || (o === -1 && c === 0) || (o === 1 && c === C - 1) || prev[w] !== -2 || !sil[w]) continue; prev[w] = q; if (lab[w] && lab[w] !== best) { hit = w; break; } qq.push(w); }
    }
    if (hit < 0) break;
    for (let q = prev[hit]; q >= 0 && !(lab[q] === best); q = prev[q]) { bridge[q] = 1; solid[q] = 1; }
  }
  let nBridges = 0;
  for (let i = 0; i < R * C; i++) if (bridge[i]) { nBridges++; fillCol((i / C) | 0, i % C, false); }
  fixCheckerboard(Fld, nx, ny, nz, colK0, colK1);
  progress(0.5, 'Поверхность');
  const sn = surfaceNets(Fld, nx, ny, nz, colK0, colK1);
  const tField = performance.now();
  progress(0.7, 'Сглаживание');
  const P = new Float32Array(sn.V.length);
  for (let j = 0; j < sn.V.length; j += 3) {
    const u = U(sn.V[j] - 1), hw = HW(sn.V[j + 1] - 1), s = S0 + sn.V[j + 2] * dS;
    P[j] = Lx + s * (u - Lx); P[j + 1] = Ly + s * (hw - Ly); P[j + 2] = D * (1 - s);
  }
  taubin(P, sn.T, 9);
  const pr = pruneMesh(P, sn.T);
  const Tr = pr.T; let vol = 0, area = 0;
  for (let j = 0; j < Tr.length; j += 3) {
    const a = 3 * Tr[j], b = 3 * Tr[j + 1], c = 3 * Tr[j + 2];
    const ux_ = P[b] - P[a], uy_ = P[b + 1] - P[a + 1], uz_ = P[b + 2] - P[a + 2], vx_ = P[c] - P[a], vy_ = P[c + 1] - P[a + 1], vz_ = P[c + 2] - P[a + 2];
    area += 0.5 * Math.hypot(uy_ * vz_ - uz_ * vy_, uz_ * vx_ - ux_ * vz_, ux_ * vy_ - uy_ * vx_);
    vol += (P[a] * (P[b + 1] * P[c + 2] - P[b + 2] * P[c + 1]) - P[a + 1] * (P[b] * P[c + 2] - P[b + 2] * P[c]) + P[a + 2] * (P[b] * P[c + 1] - P[b + 1] * P[c])) / 6;
  }
  if (vol < 0) { for (let j = 0; j < Tr.length; j += 3) { const t = Tr[j + 1]; Tr[j + 1] = Tr[j + 2]; Tr[j + 2] = t; } vol = -vol; }
  progress(0.82, 'Проверка тени');
  const sub = 2, mC = Math.round(C * 0.12) + 4, mR = Math.round(R * 0.1) + 4;
  const view = { u0: U(-0.5 - mC), v1: (baseRow + 0.5 + mR) * cell, px: cell / sub, W: (C + 2 * mC) * sub, H: (R + 2 * mR) * sub };
  const lampG = { Lx, Ly, D, Wb };
  const blurPx = (p.lampDiam * (1 - s0) / s0) / view.px;
  const shadow = rasterShadow([{ pos: P, idx: Tr }], lampG, view, null);
  const ideal = new Uint8Array(R * C);                      // идеальная тень: силуэт минус буквы
  for (let i = 0; i < R * C; i++) ideal[i] = sil[i] && !carve[i] ? 1 : 0;
  const rowLimit = Math.min(R - 1, Math.floor(baseRow + Wb / cell));   // ниже уровня стола стены нет
  const cmp = compareCarve(shadow, view, ideal, sil, R, C, mC, mR, sub, rowLimit, blurPx);
  const empty = new Float32Array(0);
  const msg = {
    styleId: p.style, pos: P, idx: Tr, leaves: empty, twigs: new Float32Array(0), ped: new Float32Array(0),
    pedInfo: { cx: xc, cz: zc, rx: Rb, rz: Rb, hMin: 0, hMax: 0 }, carve: true, shape,
    mask: ideal, region: sil, rowLimit, R, C, cell, baseRow, mC, mR, sub, view, blurPx, lamp: lampG, shadow, err: cmp.err, errVC: cmp.VC, errVR: cmp.VR,
    metrics: {
      iou: cmp.iou, extra: cmp.extra, miss: cmp.miss, vol: vol / 1000, area: area / 100, pedVol: 0, leafVol: 0, twigVol: 0,
      nLeaves: 0, nEdge: 0, nMarks: 0, nBridges, nOrn, parts: pr.parts, removed: pr.removed, stray: 0, blur: p.lampDiam * (1 - s0) / s0,
      ms: Math.round(performance.now() - t0), msField: Math.round(tField - t0), grid: `${C}×${R}×${NK}`, tris: Tr.length / 3,
    },
  };
  return { msg, transfer: [P.buffer, Tr.buffer, shadow.buffer, cmp.err.buffer, ideal.buffer, sil.buffer] };
}

/* ───────── Дерево Space Colonization ───────── */
/* Страховка: редкий неудачный номер варианта (тень хуже 80 % или что-то повисло в воздухе) — пробуем
   ещё один и берём лучший. Перебор всегда один и тот же, поэтому один номер — одна и та же модель. */
function generateSC(job, ctx, progress, t0) {
  if (ctx.p.genes) return buildSC(ctx, progress, t0);        // отбор сам переберёт варианты
  let best = null;
  for (const add of [0, 4001]) {
    const out = buildSC({ ...ctx, p: { ...ctx.p, seed: (ctx.p.seed || 0) + add }, mask: new Uint8Array(ctx.mask) }, progress, t0), m = out.msg.metrics;
    if (!best || m.air < best.msg.metrics.air || m.air === best.msg.metrics.air && m.iou > best.msg.metrics.iou) best = out;
    if (best.msg.metrics.iou >= 0.8 && !best.msg.metrics.air) break;
  }
  return best;
}
function buildSC(ctx, progress, t0) {
  const { p, R, C, cell, mask, baseRow } = ctx;
  progress(0.1, 'Ствол и ветки');
  const tr = growCrown(ctx, progress);
  progress(0.75, 'Проверка тени');
  const cx0 = (C - 1) / 2, sub = 2, mC = Math.round(C * 0.35) + 4, mR = Math.round(R * 0.25) + 4;
  const view = { u0: (-0.5 - mC - cx0) * cell + (p.wordX || 0), v1: (baseRow + 0.5 + mR) * cell, px: cell / sub, W: (C + 2 * mC) * sub, H: (R + 2 * mR) * sub };
  const lampG = { Lx: p.lampX, Ly: p.lampY, D: p.D, Wb: p.Wb };
  const blurPx = (p.lampDiam * (1 - p.s0) / p.s0) / view.px;
  const parts = [{ pos: tr.wood, idx: null }, { pos: tr.stalks, idx: null }, { pos: tr.petals, idx: null }, { pos: tr.ped, idx: null }];
  const shadow = rasterShadow(parts, lampG, view, null);
  // двухслойная тень: стебли над фоном стоят ближе к лампе — их полутень шире, нитка бледнее
  const mainImg = rasterShadow([{ pos: tr.woodMain, idx: null }, parts[1], parts[2], parts[3]], lampG, view, null);
  const gapImg = rasterShadow([{ pos: tr.gap, idx: null }], lampG, view, null);
  const blurGap = (p.lampDiam * (1 - tr.sGap) / tr.sGap) / view.px;
  const dark = layeredDark(mainImg, blurPx, gapImg, blurGap, view.W, view.H);
  const cmp = compareWithMask(shadow, view, mask, R, C, mC, mR, sub, baseRow, blurPx, dark);
  const maskOut = new Uint8Array(mask);
  const st = tr.stats;
  const msg = {
    styleId: p.style, pos: tr.wood, idx: null, leaves: tr.petals, twigs: tr.stalks, ped: tr.ped, sup: tr.sup, pedInfo: tr.pedInfo, sc: true, dark, trunkTris: tr.trunkTris, leafLens: tr.leafLens, leafKind: tr.leafKind,
    birth: { body: tr.woodBirth, leaves: tr.petBirth, twigs: tr.stalkBirth },
    mask: maskOut, R, C, cell, baseRow, mC, mR, sub, view, blurPx, lamp: lampG, shadow, err: cmp.err, errVC: cmp.VC, errVR: cmp.VR,
    metrics: {
      iou: cmp.iou, extra: cmp.extra, miss: cmp.miss, vol: soupVolume(tr.wood) / 1000, area: soupArea(tr.wood) / 100,
      pedVol: soupVolume(tr.ped) / 1000, leafVol: Math.abs(soupVolume(tr.petals)) / 1000, twigVol: Math.abs(soupVolume(tr.stalks)) / 1000,
      nLeaves: st.leaves, nBlooms: st.blooms, nMarks: st.stems, form: st.form, limbs: st.limbs, branches: st.branches, nodes: st.nodes, lost: st.lost, rTrunk: st.rTrunk, air: st.air, over: st.over, steep: st.steep ?? st.over, braces: st.braces, snaps: st.snaps, ties: st.ties, holdN: st.holdN, tip: st.tip, trunks: st.trunks, cover: st.cover, parts: st.parts, removed: 0, stray: 0,
      blur: p.lampDiam * (1 - p.s0) / p.s0, ms: Math.round(performance.now() - t0), msField: 0, grid: `${C}×${R}`, tris: (tr.wood.length + tr.petals.length + tr.stalks.length + tr.ped.length) / 9,
    },
  };
  return { msg, transfer: [tr.wood.buffer, tr.petals.buffer, tr.stalks.buffer, tr.ped.buffer, tr.sup.buffer, maskOut.buffer, shadow.buffer, cmp.err.buffer, dark.buffer] };
}

/* Проверка связности (Connected Components) по общим вершинам. Части объёмом меньше 30 мм³ и меньше 0,5 %
   от целого — это «крошки» сетки, которые нельзя напечатать: удаляем. Крупные отдельные части (если есть)
   остаются и считаются в metrics.parts — у дерева/кустов их соединяют ножки и подставка. */
function pruneMesh(P, T) {
  const nV = P.length / 3, par = new Int32Array(nV); for (let i = 0; i < nV; i++) par[i] = i;
  const find = (x) => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; };
  for (let t = 0; t < T.length; t += 3) { const a = find(T[t]), b = find(T[t + 1]), c = find(T[t + 2]); par[b] = a; par[find(c)] = a; }
  const vol = new Map();
  for (let t = 0; t < T.length; t += 3) {
    const a = 3 * T[t], b = 3 * T[t + 1], c = 3 * T[t + 2], r = find(T[t]);
    const v = (P[a] * (P[b + 1] * P[c + 2] - P[b + 2] * P[c + 1]) - P[a + 1] * (P[b] * P[c + 2] - P[b + 2] * P[c]) + P[a + 2] * (P[b] * P[c + 1] - P[b + 1] * P[c])) / 6;
    vol.set(r, (vol.get(r) || 0) + v);
  }
  let total = 0; for (const v of vol.values()) total += Math.abs(v);
  const keep = new Set(); let removed = 0;
  for (const [r, v] of vol) { if (Math.abs(v) >= Math.max(30, 0.005 * total)) keep.add(r); else removed++; }
  if (!removed) return { T, parts: keep.size, removed: 0 };
  const out = [];
  for (let t = 0; t < T.length; t += 3) if (keep.has(find(T[t]))) out.push(T[t], T[t + 1], T[t + 2]);
  return { T: new Uint32Array(out), parts: keep.size, removed };
}
