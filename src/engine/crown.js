/* Дерево / куст / бонсай / ветка: «СНАЧАЛА ЛИСТЬЯ, ПОТОМ ДЕРЕВО, КОТОРОЕ ИХ ДЕРЖИТ».

   Точка P = L + s·(W − L) даёт одну и ту же тень W при любом s. Отсюда:
   1. ЛИСТ — ЭТО КУСОЧЕК СЛОВА. На стене буквы выкладываются силуэтами листьев (от крупных к мелким), край листа
      подрезается по контуру буквы. Затем каждая вершина уходит по своему лучу на глубину s(вдоль, поперёк):
      лист наклонён, выгнут, сложен по жилке — а его тень остаётся точно той же. Толщина тоже отложена вдоль луча.
   2. ГЛУБИНА — «голубой шум» внутри кроны: листья равномерно заполняют объём, спереди это пышная крона.
   3. ВЕТВИ — дерево кратчайших путей (Прим — Дейкстра) по случайным точкам внутри лучей букв и свободной зоны
      под словом: сначала главные ветви к дальним листьям, затем остальные ответвляются от ближайшей ветки.
      Ни одной ветки без листа на конце и ни одного висящего листа.
   4. Толщина по да Винчи (2,1), в буквах — не толще штриха; ветви сглажены и вытянуты гладкими трубками.
   Единицы: мм. Мир: y вверх, стена z = 0, лампа (Lx, Ly, D). */
import { edt } from './grid.js';

const ALPHA = 2.1, PED_H = 9;
const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const len3 = (v) => Math.hypot(v[0], v[1], v[2]);
const dist3 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const norm = (v) => { const l = len3(v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const cross = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
const tri = (o, a, b, c) => { o.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); };

class Heap {
  constructor() { this.k = []; this.v = []; }
  push(key, val) { const { k, v } = this; let i = k.length; k.push(key); v.push(val); while (i > 0) { const p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; } k[i] = key; v[i] = val; }
  pop() {
    const { k, v } = this, top = [k[0], v[0]], lk = k.pop(), lv = v.pop(), n = k.length;
    if (n) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && k[c + 1] < k[c]) c++; if (k[c] >= lk) break; k[i] = k[c]; v[i] = v[c]; i = c; } k[i] = lk; v[i] = lv; }
    return top;
  }
  get size() { return this.k.length; }
}

/** Гладкая трубка по точкам с радиусами: замкнутая, рамка переносится параллельно; bark — рельеф коры. */
function tube(out, pts, rad, sides, bark = 0, ph = 0) {
  const n = pts.length; if (n < 2) return;
  const rings = []; let x = null;
  for (let i = 0; i < n; i++) {
    const d = norm(sub(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]));
    if (!x) x = norm(cross(Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0], d));
    else { const k = x[0] * d[0] + x[1] * d[1] + x[2] * d[2]; x = norm([x[0] - k * d[0], x[1] - k * d[1], x[2] - k * d[2]]); }
    const y = cross(d, x), ring = [];
    for (let j = 0; j < sides; j++) {
      const t = j / sides * TAU, r = rad[i] * (1 + bark * (0.6 * Math.sin(5 * t + ph + i * 0.35) + 0.4 * Math.sin(3 * t - i * 0.6))), c = Math.cos(t) * r, s = Math.sin(t) * r;
      ring.push([pts[i][0] + x[0] * c + y[0] * s, pts[i][1] + x[1] * c + y[1] * s, pts[i][2] + x[2] * c + y[2] * s]);
    }
    rings.push(ring);
  }
  for (let i = 0; i + 1 < n; i++) for (let j = 0; j < sides; j++) { const k = (j + 1) % sides, A = rings[i], B = rings[i + 1]; tri(out, A[j], A[k], B[k]); tri(out, A[j], B[k], B[j]); }
  const d1 = norm(sub(pts[n - 1], pts[n - 2])), tip = [0, 1, 2].map(q => pts[n - 1][q] + d1[q] * rad[n - 1] * 0.7);
  for (let j = 0; j < sides; j++) { const k = (j + 1) % sides; tri(out, pts[0], rings[0][k], rings[0][j]); tri(out, tip, rings[n - 1][j], rings[n - 1][k]); }
}

export function growCrown(ctx, progress = () => {}) {
  const { p, R, C, cell, mask, lab, ncomp, maxRow, minRow, baseRow, rnd } = ctx;
  const st = {
    form: 'tree', leafLen: [10, 19], aspect: 0.5, shape: 0.8, tilt: 1, depth: 0.8, crotch: 0.45, sway: 1, merge: 0.3, maxLeaves: 240, ...(ctx.S || {}),
  };
  const Lx = p.lampX, Ly = p.lampY, D = p.D, Wb = p.Wb, s0 = p.s0, lush = p.lush ?? 0.65, ux = p.wordX || 0, cx0 = (C - 1) / 2;
  const L = [Lx, Ly, D];
  const U = (c) => (c - cx0) * cell + ux, V = (r) => (baseRow - r) * cell;
  const W3 = (r, c, s) => [Lx + s * (U(c) - Lx), Ly + s * (Wb + V(r) - Ly), D * (1 - s)];
  const proj = (P) => { const t = D / (D - P[2]); return [baseRow - (Ly + t * (P[1] - Ly) - Wb) / cell, (Lx + t * (P[0] - Lx) - ux) / cell + cx0]; };
  const rayLen = (r, c) => Math.hypot(U(c) - Lx, Wb + V(r) - Ly, D);
  const plane = (z) => Ly + (1 - z / D) * (Wb - Ly);

  // ── расстояние со знаком до края буквы (клетки, субпиксельно). sdL — для листьев; sdB — для ветвей:
  //    под нижней линией слова «можно всё», поэтому вход ветки снизу не сужается.
  //    Буквы редко стоят на одной строке точно: если низ штриха выше общей линии на пару клеток, вход тоже открыт.
  const band = Math.max(2, Math.round((maxRow - minRow + 1) * 0.045)), foot = new Int32Array(C).fill(R + 99);
  for (let c = 0; c < C; c++) for (let r = maxRow; r >= maxRow - band && r >= 0; r--) if (mask[r * C + c]) { foot[c] = r; break; }
  const PAD = 6, R2 = R + 2 * PAD, C2 = C + 2 * PAD;
  const signed = (open) => {
    const inn = new Uint8Array(R2 * C2), out = new Uint8Array(R2 * C2);
    for (let r = 0; r < R2; r++) for (let c = 0; c < C2; c++) { const a = r - PAD, b = c - PAD, m = (open && (a > maxRow || (b >= 0 && b < C && a > foot[b]))) || (a >= 0 && b >= 0 && a < R && b < C && mask[a * C + b]); (m ? inn : out)[r * C2 + c] = 1; }
    const di = edt(out, R2, C2), dn = edt(inn, R2, C2), f = new Float32Array(R2 * C2);
    for (let i = 0; i < f.length; i++) f[i] = inn[i] ? di[i] - 0.5 : 0.5 - dn[i];
    return (r, c) => {
      const y = clamp(r + PAD, 0, R2 - 1.001), x = clamp(c + PAD, 0, C2 - 1.001), y0 = y | 0, x0 = x | 0, fy = y - y0, fx = x - x0, i = y0 * C2 + x0;
      return (f[i] * (1 - fx) + f[i + 1] * fx) * (1 - fy) + (f[i + C2] * (1 - fx) + f[i + C2 + 1] * fx) * fy;
    };
  };
  const sdL = signed(false), sdB = signed(true);

  // ── цилиндр кроны над подставкой; глубина сужается к верхушке (силуэт кроны, а не ящика)
  let c0 = C, c1 = -1, nInk = 0; const ink = [];
  for (let i = 0; i < R * C; i++) if (mask[i]) { nInk++; ink.push(i); const c = i % C; if (c < c0) c0 = c; if (c > c1) c1 = c; }
  if (!nInk) throw new Error('Пустая маска');
  const axis = W3((minRow + maxRow) / 2, (c0 + c1) / 2, s0), xc = axis[0], zc = axis[2];
  const Rb = (c1 - c0 + 1) / 2 * cell * s0 + 8, Rin = Math.max(24, Rb - 4), hRows = maxRow - minRow + 1;
  const span = (r, c) => {                    // [s середины, полуразмах s] на луче
    const ax = Lx - xc, az = D - zc, bx = U(c) - Lx, bz = -D, A = bx * bx + bz * bz, B = ax * bx + az * bz, disc = B * B - A * (ax * ax + az * az - Rin * Rin);
    const mid = -B / A, half = disc > 0 ? Math.sqrt(disc) / A : 0, h = clamp((maxRow - r) / hRows, 0, 1);
    const prof = 0.45 + 0.55 * Math.sin(Math.PI * (0.22 + 0.72 * h));
    return [mid, Math.max(9 / rayLen(r, c), half * st.depth * prof)];
  };

  // ── 1. ЛИСТЬЯ: выкладываем слово силуэтами листьев ─────────────────────────────────────────────
  progress(0.12, 'Листья по контуру букв');
  const mm = 1 / (cell * s0);                 // мм объекта → клетки стены
  const cov = new Uint8Array(R * C), NA = 9;
  const profile = (a) => Math.pow(Math.sin(Math.PI * Math.pow(a, st.shape)), 0.85);
  const outline = (r, c, ang, Lc, Wc, bend) => {   // лист: жилка-дуга, полуширины слева/справа подрезаны буквой
    const mid = [], wl = [], wr = [], nr = []; let trunc = 0, full = 0;
    let y = r, x = c;
    for (let i = 0; i <= NA; i++) {
      const a = i / NA, th = ang + bend * (a - 0.5), dy = -Math.sin(th), dx = Math.cos(th);
      if (i) { y += dy * Lc / NA; x += dx * Lc / NA; }
      if (sdL(y, x) < 0.35) return null;
      const w = Math.max(0.12, Wc * profile(a)), ny = dx, nx = -dy;     // нормаль «вправо» от жилки
      const march = (sg) => { let t = 0; while (t < w) { const d = sdL(y + sg * ny * t, x + sg * nx * t); if (d <= 0.02) break; t += Math.max(0.15, d * 0.9); } return Math.min(w, t); };
      const a1 = march(1), a2 = march(-1);
      mid.push([y, x]); nr.push([ny, nx]); wr.push(a1); wl.push(a2); full += 2 * w; trunc += 2 * w - a1 - a2;
    }
    for (const w of [wl, wr]) for (let k = 0; k < 2; k++) for (let i = 1; i < NA; i++) w[i] = Math.min(w[i], (w[i - 1] + 2 * w[i] + w[i + 1]) / 4 + 0.35);   // без «зубцов»
    return { mid, wl, wr, nr, trunc: trunc / full };
  };
  const cells = (o) => {                      // клетки под листом
    const poly = []; for (let i = 0; i <= NA; i++) poly.push([o.mid[i][0] + o.nr[i][0] * o.wr[i], o.mid[i][1] + o.nr[i][1] * o.wr[i]]);
    for (let i = NA; i >= 0; i--) poly.push([o.mid[i][0] - o.nr[i][0] * o.wl[i], o.mid[i][1] - o.nr[i][1] * o.wl[i]]);
    let r0 = 1e9, r1 = -1; for (const q of poly) { r0 = Math.min(r0, q[0]); r1 = Math.max(r1, q[0]); }
    const res = [];
    for (let r = Math.max(0, Math.ceil(r0)); r <= Math.min(R - 1, Math.floor(r1)); r++) {
      const xs = []; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [ya, xa] = poly[i], [yb, xb] = poly[j]; if ((ya > r) !== (yb > r)) xs.push(xa + (r - ya) / (yb - ya) * (xb - xa)); }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) for (let c = Math.max(0, Math.ceil(xs[k] - 0.3)); c <= Math.min(C - 1, xs[k + 1] + 0.3); c++) res.push(r * C + c);
    }
    return res;
  };
  const leaves = [];
  // средняя толщина штриха задаёт рост листа: в жирных буквах листья крупнее
  let sw = 0; for (const i of ink) sw = Math.max(sw, sdL((i / C) | 0, i % C)); const half = sw / mm;   // мм объекта
  const big = clamp(half / 7, 0.8, 1.45);
  const cap = Math.round(st.maxLeaves * (0.75 + 0.5 * lush));
  let left = nInk;
  const stages = [[1, 0.42], [0.72, 0.34], [0.5, 0.26], [0.34, 0.16]];   // размер, минимальная доля новой тени
  for (const [k, need] of stages) {
    let fails = 0;
    while (leaves.length < cap && left > 0.012 * nInk && fails < 26) {
      let best = null, bs = 0;
      const open = []; for (let t = 0; t < 400 && open.length < 7; t++) { const i = ink[(rnd() * nInk) | 0]; if (!cov[i]) open.push(i); }
      if (!open.length) for (const i of ink) if (!cov[i]) { open.push(i); if (open.length > 6) break; }
      if (!open.length) break;
      const Lmm = (st.leafLen[0] + (st.leafLen[1] - st.leafLen[0]) * rnd()) * big * k;
      for (const i of open) for (let q = 0; q < 16; q++) {
        const ang = (q + rnd()) / 16 * TAU, Lc = Math.max(4, Lmm * mm), Wc = Lc * st.aspect * (0.42 + 0.14 * rnd()), at = 0.3 + 0.4 * rnd();
        const o = outline(((i / C) | 0) + Math.sin(ang) * Lc * at, (i % C) - Math.cos(ang) * Lc * at, ang, Lc, Wc, (rnd() - 0.5) * 0.9);
        if (!o || o.trunc > 0.45) continue;
        const cs = cells(o); if (!cs.length) continue; let nw = 0; for (const v of cs) if (!cov[v]) nw++;
        const f = nw / cs.length; if (f < need) continue;
        const sc = nw * (0.4 + f) * (1 - 0.7 * o.trunc) * (1 + 0.25 * Math.sin(ang)) * (0.85 + 0.3 * rnd());   // чуть охотнее вверх
        if (sc > bs) { bs = sc; best = { o, cs, Lc, Wc }; }
      }
      if (!best) { fails++; continue; }
      fails = 0; for (const v of best.cs) if (!cov[v] && mask[v]) { cov[v] = 1; left--; }
      leaves.push(best);
    }
  }
  // ПЫШНОСТЬ: лист целиком внутри буквы не портит тень, сколько бы их ни было, — крону можно сделать сколь угодно густой
  {
    const cnt = new Uint8Array(R * C); for (const l of leaves) for (const v of l.cs) cnt[v]++;
    const more = Math.round(leaves.length * 1.1 * lush);
    for (let q = 0, g = 0; q < more && g < more * 3; g++) {
      let best = null, bs = 0;
      for (let t = 0; t < 14; t++) {
        const i = ink[(rnd() * nInk) | 0], ang = rnd() * TAU, Lc = Math.max(4, (st.leafLen[0] + (st.leafLen[1] - st.leafLen[0]) * rnd()) * big * (0.6 + 0.4 * rnd()) * mm), at = 0.3 + 0.4 * rnd();
        const o = outline(((i / C) | 0) + Math.sin(ang) * Lc * at, (i % C) - Math.cos(ang) * Lc * at, ang, Lc, Lc * st.aspect * (0.42 + 0.14 * rnd()), (rnd() - 0.5) * 0.9);
        if (!o || o.trunc > 0.35) continue;
        const cs = cells(o); let sc = 0; for (const v of cs) sc += 1 / (1 + cnt[v] * cnt[v]); sc *= (1 - o.trunc) * (1 + 0.25 * Math.sin(ang)) / Math.sqrt(cs.length + 1);
        if (sc > bs) { bs = sc; best = { o, cs, Lc, Wc: Lc * st.aspect * 0.5 }; }
      }
      if (best) { for (const v of best.cs) cnt[v]++; leaves.push(best); q++; }
    }
  }
  // глубина каждого листа — «голубой шум» по объёму кроны
  const placed = [];
  for (const lf of leaves) {
    const [r, c] = lf.o.mid[NA >> 1], [m, h] = span(r, c);
    let bs = -1, sv = m;
    for (let t = 0; t < 14; t++) {
      const s = m + h * (rnd() * 2 - 1), P = W3(r, c, s); let d = 60; for (const q of placed) d = Math.min(d, dist3(P, q));
      if (d > bs) { bs = d; sv = s; }
    }
    lf.s = sv; lf.out = Math.sign(sv - m) || 1; placed.push(W3(r, c, sv));
  }

  // ── 2. ГРАФ точек внутри лучей букв и в свободной зоне ─────────────────────────────────────────
  progress(0.35, 'Ветви к листьям');
  const H0 = plane(zc) - PED_H, bush = st.form === 'bush';
  const yCrotch = PED_H + H0 * (bush ? 0.06 : st.crotch);
  const N = [], free = [], fixed = [];
  const isFree = (P) => { const [r] = proj(P); return r > maxRow + 0.6; };
  const add = (P, fx = false) => { N.push(P); free.push(isFree(P)); fixed.push(fx); return N.length - 1; };
  // ствол: плавный изгиб от подставки до развилки
  const phS = rnd() * TAU, hT = yCrotch - PED_H, amp = Math.min(Rin * 0.3, hT * 0.11 * st.sway);
  const trunkAt = (t) => { const u = Math.min(1, t * 2.2), k = u * u * (3 - 2 * u) * (Math.sin(Math.PI * t) * amp + Math.sin(TAU * t) * amp * 0.45);   // у пола ствол стоит прямо
    return [xc + Math.cos(phS) * k, PED_H - 3 + (yCrotch - PED_H + 3) * t, zc + Math.sin(phS) * k]; };
  // скелет в свободной зоне: у дерева — ствол, у куста — веер из 5–6 стеблей от общего корня
  const root = add(trunkAt(0), true), scaffold = [];
  if (bush) {
    const k = 5 + (rnd() * 2 | 0), a0 = rnd() * TAU, top = plane(zc) - 12;
    for (let q = 0; q < k; q++) {
      const a = a0 + (q + 0.5 * rnd()) / k * TAU, R1 = Rin * (0.4 + 0.3 * rnd()); let up = root;
      for (let i = 1; i <= 4; i++) { const t = i / 4, d = 3 + R1 * Math.pow(t, 1.5), P = [xc + Math.cos(a + 0.4 * t) * d, 0, zc + Math.sin(a + 0.4 * t) * d]; P[1] = Math.min(PED_H + (top - PED_H) * t * (0.75 + 0.25 * rnd()), plane(P[2]) - 6); const n = add(P, true); scaffold.push([n, up]); up = n; }
    }
  } else for (let i = 1, up = root; i <= 9; i++) { const n = add(trunkAt(i / 9), true); scaffold.push([n, up]); up = n; }
  const nPts = Math.round(clamp(nInk * 0.5, 2200, 4200));
  for (let k = 0, g = 0; k < nPts && g < nPts * 4; g++) {
    const i = ink[(rnd() * nInk) | 0], r = ((i / C) | 0) + rnd() - 0.5, c = (i % C) + rnd() - 0.5, d = sdB(r, c);
    if (d < 0.7 || (d < sw * 0.35 && rnd() < 0.5)) continue;
    const [m, h] = span(r, c); add(W3(r, c, m + h * (rnd() * 2 - 1))); k++;
  }
  for (let k = 0; k < 700; k++) {
    const a = rnd() * TAU, q = Math.sqrt(rnd()) * Rin * 0.95, P = [xc + Math.cos(a) * q, 0, zc + Math.sin(a) * q], hi = plane(P[2]) - 3, lo = bush ? PED_H + (plane(P[2]) - PED_H) * 0.45 : yCrotch + 2 + 0.35 * q;
    if (hi <= lo) continue; P[1] = lo + (hi - lo) * rnd(); add(P);
  }
  // соединения через фон: буквы и точки, не стоящие на линии, — одним коротким тонким стеблем
  //   Тонкий стебель «растворяется» в полутени: его темнота ≈ толщина / полутень < 0,3. Поэтому тяжёлую часть
  //   держат несколько тонких стеблей в разных местах, а не один толстый, который был бы виден в слове.
  const gaps = [], rThin = clamp(0.135 * p.lampDiam * (1 - s0), 0.6, 0.9);
  {
    const area = new Int32Array(ncomp + 1), on = new Uint8Array(ncomp + 1); let todo = 0;
    for (const i of ink) { area[lab[i]]++; if (((i / C) | 0) >= maxRow - band) on[lab[i]] = 1; }
    for (let k = 1; k <= ncomp; k++) if (area[k] && !on[k]) todo++;
    const inside = (i) => {      // от края — вглубь штриха, чтобы стебель врастал в ветку
      let r = (i / C) | 0, c = i % C;
      for (let t = 0; t < 6; t++) { let br = r, bc = c, bd = sdB(r, c); for (const [a, b] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, 1], [-1, 1], [1, -1]]) { const d = sdB(r + a, c + b); if (d > bd + 0.05 && r + a >= 0 && c + b >= 0 && r + a < R && c + b < C) { bd = d; br = r + a; bc = c + b; } } r = br; c = bc; }
      return [r, c];
    };
    const bridge = (only, ban, maxLen) => {    // кратчайший путь через фон от связанного к несвязанному (или к части only)
      const src = new Int32Array(R * C).fill(-1), dc = new Float32Array(R * C).fill(1e9), h = new Heap();
      for (const i of ink) if (on[lab[i]] && lab[i] !== only) { src[i] = i; dc[i] = 0; h.push(0, i); }
      for (let c = 0; c < C; c++) { const i = maxRow * C + c; if (!mask[i]) { src[i] = -2 - c; dc[i] = 1; h.push(1, i); } }
      while (h.size) {
        const [k, v] = h.pop(); if (k > dc[v]) continue; if (k > maxLen) return null;
        if (lab[v] && (only ? lab[v] === only : !on[lab[v]])) { if (ban.every(b => Math.hypot(((v / C) | 0) - b[0], v % C - b[1]) > 13 * mm)) return [src[v], v]; continue; }
        const vc = v % C; for (const o of [-C - 1, -C, -C + 1, -1, 1, C - 1, C, C + 1]) { const w = v + o; if (w < 0 || w >= R * C || Math.abs(w % C - vc) > 1) continue; const nd = k + (Math.abs(o) === 1 || Math.abs(o) === C ? 1 : 1.414); if (nd < dc[w]) { dc[w] = nd; src[w] = src[v]; h.push(nd, w); } }
      }
      return null;
    };
    const stem = ([s, hit], extra) => {
      const B = inside(hit), A = s <= -2 ? [maxRow + 8 * mm, -2 - s] : inside(s), [ma, ha] = span(Math.min(maxRow, A[0]), A[1]), [mb, hb] = span(B[0], B[1]), k = extra ? rnd() - 0.5 : -0.25;
      gaps.push({ a: add(W3(A[0], A[1], ma + ha * k), true), b: add(W3(B[0], B[1], mb + hb * k), true), r: rThin, extra });
    };
    while (todo-- > 0) {
      const g = bridge(0, [], 1e9); if (!g) break; const k = lab[g[1]]; on[k] = 1; stem(g, false);
      const ban = [[(g[1] / C) | 0, g[1] % C]];
      for (let q = 0; q < (area[k] > 0.2 * nInk ? 3 : area[k] > 0.06 * nInk ? 1 : 0); q++) { const x = bridge(k, ban, 75 * mm); if (!x) break; ban.push([(x[1] / C) | 0, x[1] % C]); stem(x, true); }
    }
  }
  // гарантированный вход снизу в каждую букву, стоящую на строке: самое широкое место у её подошвы
  const doors = [];
  for (let k = 1; k <= ncomp; k++) {
    let bc = -1, bd = 0; for (let c = 0; c < C; c++) { if (foot[c] > maxRow || lab[foot[c] * C + c] !== k) continue; const d = sdB(foot[c] - 2, c); if (d > bd) { bd = d; bc = c; } }
    if (bc < 0) continue; const [m, h] = span(maxRow, bc), s = m - h * 0.2;
    doors.push([add(W3(foot[bc] - Math.min(2, bd), bc, s), true), add(W3(maxRow + 1 + 5 * mm, bc, s), true)]);
  }
  const nGraph = N.length;
  for (const lf of leaves) { const [r, c] = lf.o.mid[0]; lf.slopeA = lf.out * (0.35 + 0.9 * rnd()) * st.tilt; lf.node = add(W3(r, c, lf.s - lf.slopeA * lf.Lc / mm / 2 / rayLen(r, c)), true); }
  const segOk = (A, B) => { const n = Math.ceil(dist3(A, B) / 1.6); for (let i = 1; i < n; i++) { const [r, c] = proj(lerp(A, B, i / n)); if (r <= maxRow + 0.6 && sdB(r, c) < 0.45) return false; } return true; };
  const HS = 13, hash = new Map(), key = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512;
  for (let i = 0; i < nGraph; i++) { const P = N[i], k = key(Math.floor(P[0] / HS), Math.floor(P[1] / HS), Math.floor(P[2] / HS)); let a = hash.get(k); if (!a) hash.set(k, a = []); a.push(i); }
  const adj = Array.from({ length: N.length }, () => []);
  const link = (i, j, w) => { adj[i].push(j, w); adj[j].push(i, w); };
  const near = (P, rad, self) => { const q = Math.ceil(rad / HS), x = Math.floor(P[0] / HS), y = Math.floor(P[1] / HS), z = Math.floor(P[2] / HS), res = []; for (let a = -q; a <= q; a++) for (let b = -q; b <= q; b++) for (let c = -q; c <= q; c++) for (const j of hash.get(key(x + a, y + b, z + c)) || []) if (j !== self) { const d = dist3(P, N[j]); if (d < rad) res.push([d, j]); } return res.sort((u, v) => u[0] - v[0]); };
  const weight = (i, j, d) => { const [r, c] = proj(lerp(N[i], N[j], 0.5)); return d * Math.sqrt(1 + d / 6) * (r > maxRow + 0.6 ? 0.9 : 1 + 0.9 / (0.6 + Math.max(0, sdB(r, c)) / mm)); };
  const seen = new Set();
  const join = (i, rad, kMax) => { let k = 0; for (const [d, j] of near(N[i], rad, i)) { if (k >= kMax) break; const id = i < j ? i * 65536 + j : j * 65536 + i; if (seen.has(id)) { k++; continue; } if (!segOk(N[i], N[j])) continue; seen.add(id); link(i, j, weight(i, j, d)); k++; } return k; };
  for (let i = 0; i < nGraph; i++) if (!fixed[i]) join(i, free[i] ? 26 : HS, free[i] ? 16 : 12);
  if (bush) for (const [n] of scaffold.filter((_, i) => i % 4 > 1)) join(n, 34, 24); else join(scaffold[8][0], Math.max(45, H0, Rin), 60);
  for (const g of gaps) { join(g.a, 30, 14); join(g.b, 30, 14); if (!g.extra) link(g.a, g.b, dist3(N[g.a], N[g.b]) * 1.4); }
  for (const [a, b] of doors) { link(a, b, dist3(N[a], N[b]) * 1.1); join(a, 34, 14); if (!join(b, 45, 14)) join(b, 400, 6); }
  for (const lf of leaves) if (!join(lf.node, 14, 8)) join(lf.node, 40, 4);

  // ── 3. ДЕРЕВО: Прим — Дейкстра (новая ветка отходит от ближайшей уже выросшей) ─────────────────
  const dst = new Float64Array(N.length).fill(1e18), prev = new Int32Array(N.length).fill(-1), par = new Int32Array(N.length).fill(-1), inT = new Uint8Array(N.length), PL = new Float64Array(N.length);
  const hp = new Heap();
  const relax = () => { while (hp.size) { const [k, v] = hp.pop(); if (k > dst[v]) continue; const a = adj[v]; for (let q = 0; q < a.length; q += 2) { const w = a[q]; if (inT[w]) continue; const up = (N[w][1] - N[v][1]) / (dist3(N[v], N[w]) || 1), nd = k + a[q + 1] * (1 + 0.9 * Math.max(0, -up)); if (nd < dst[w] - 1e-9) { dst[w] = nd; prev[w] = v; if (w < nGraph) hp.push(nd, w); } } } };
  inT[root] = 1; dst[root] = 0; hp.push(0, root);
  for (const [n, up] of scaffold) { inT[n] = 1; par[n] = up; PL[n] = PL[up] + dist3(N[n], N[up]); dst[n] = bush ? 0 : PL[n] * st.merge; hp.push(dst[n], n); }
  relax();
  const attach = (t) => {
    if (inT[t] || prev[t] < 0) return; const path = []; let v = t; while (!inT[v]) { path.push(v); v = prev[v]; }
    let up = v; for (const q of path.reverse()) { par[q] = up; inT[q] = 1; PL[q] = PL[up] + dist3(N[q], N[up]); dst[q] = PL[q] * st.merge; if (q < nGraph) hp.push(dst[q], q); up = q; }
    relax();
  };
  let rest = leaves.map(l => l.node).filter(i => prev[i] >= 0);
  const main = [];                              // скелет: самые далёкие друг от друга концы кроны
  for (let k = 0; k < Math.min(7, rest.length); k++) { let b = -1, bs = -1; for (const i of rest) { if (main.includes(i)) continue; let d = dst[i] * 0.4; for (const m of main) d = Math.min(d, dist3(N[i], N[m])); if (d > bs) { bs = d; b = i; } } if (b >= 0) main.push(b); }
  for (const i of main) attach(i);
  rest = rest.filter(i => !inT[i]);
  while (rest.length) { let b = 0; for (let k = 1; k < rest.length; k++) if (dst[rest[k]] < dst[rest[b]]) b = k; attach(rest[b]); rest.splice(b, 1); }
  const alive = leaves.filter(l => inT[l.node]);
  for (const g of gaps) if (g.extra) { attach(g.a); attach(g.b); g.ok = inT[g.a] && inT[g.b]; }
  { const has = new Uint8Array(N.length); for (const l of alive) has[l.node] = 1; for (const g of gaps) if (g.extra && g.ok) has[g.a] = has[g.b] = 1; const all = []; for (let i = 0; i < N.length; i++) if (inT[i]) all.push(i); all.sort((a, b) => PL[b] - PL[a]); for (const i of all) { if (!has[i]) inT[i] = i === root ? 1 : 0; else if (par[i] >= 0) has[par[i]] = 1; } }   // стебель без листьев не нужен

  // ── 4. ТОЛЩИНА и СГЛАЖИВАНИЕ ───────────────────────────────────────────────────────────────────
  progress(0.55, 'Толщина ветвей');
  const order = []; for (let i = 0; i < N.length; i++) if (inT[i]) order.push(i); order.sort((a, b) => PL[b] - PL[a]);
  const kids = Array.from({ length: N.length }, () => []); for (const i of order) if (par[i] >= 0) kids[par[i]].push(i);
  const acc = new Float64Array(N.length), rad = new Float32Array(N.length), rLeaf = 0.75;
  for (const i of order) { const r = Math.pow(acc[i] || rLeaf ** ALPHA, 1 / ALPHA); rad[i] = r; if (par[i] >= 0) acc[par[i]] += r ** ALPHA; }
  const rTrunk = clamp(rad[root] * (bush ? 0.62 : 1), bush ? 3 : 4.8, 9.5), fat = bush ? 1 : rTrunk / Math.max(rad[root], 1e-6);
  const room = (P) => { const [r, c] = proj(P); if (r > maxRow + 0.6) return 99; const s = 1 - P[2] / D; return Math.max(0.55, (sdB(r, c) - 0.1) * cell * s * D / rayLen(r, c) * 0.94); };
  for (let it = 0; it < 5; it++) for (const i of order) {
    if (fixed[i] || par[i] < 0 || !kids[i].length) continue;
    let m = kids[i][0]; for (const k of kids[i]) if (rad[k] > rad[m]) m = k;
    const Q = lerp(N[i], lerp(N[par[i]], N[m], 0.5), 0.55);
    if (segOk(N[par[i]], Q) && kids[i].every(k => segOk(Q, N[k])) && room(Q) > 0.7) N[i] = Q;
  }
  const maxPL = Math.max(1, ...order.map(i => PL[i])), T0 = 0.22;           // рост: ствол → ветви → листья
  const birthOf = (i) => T0 + (0.85 - T0) * PL[i] / maxPL;
  const trunk = [], trunkB = [], wood = [], woodB = [], gapW = [], gapB = [];
  const gapEdge = new Map(); for (const g of gaps) if (!g.extra) { gapEdge.set(g.a + ',' + g.b, g.r); gapEdge.set(g.b + ',' + g.a, g.r); }
  let nBranches = 0, sGap = 0, nG = 0;
  const emit = (ids, b0, b1) => {               // цепочка узлов → сплайн Катмулла — Рома → трубка
    const n = ids.length; if (n < 2) return; nBranches++;
    const P = ids.map(i => N[i]), r0 = ids.map((i, k) => k === 0 && i !== root ? Math.min(rad[ids[1]] * 1.5, rad[i] * 0.85) : rad[i]), pts = [], rs = [];
    for (let i = 0; i + 1 < n; i++) {
      const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(n - 1, i + 2)], m = Math.max(1, Math.round(dist3(b, c) / 3));
      for (let q = 0; q < m; q++) { const t = q / m, t2 = t * t, t3 = t2 * t; let S = [0, 1, 2].map(k => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t3)); if (!isFree(S)) { const [r, cc] = proj(S); if (sdB(r, cc) < 0.45) S = lerp(b, c, t); } pts.push(S); rs.push(r0[i] + (r0[i + 1] - r0[i]) * t); }
    }
    pts.push(P[n - 1]); rs.push(r0[n - 1]);
    for (let i = 0; i < pts.length; i++) { const y = Math.max(0, pts[i][1] - PED_H); rs[i] = Math.min(rs[i] * (1 + (fat - 1) * Math.min(1, rs[i] / rad[root])) * (y < H0 && isFree(pts[i]) ? 1 + 0.5 * Math.exp(-y / (rTrunk * 1.4)) : 1), room(pts[i])); }
    for (let i = 1; i < rs.length; i++) rs[i] = Math.min(room(pts[i]), Math.max(rs[i], rs[i - 1] * 0.9));   // плавное сужение без ступенек
    for (let k = 0; k < 2; k++) for (let i = 1; i + 1 < rs.length; i++) rs[i] = Math.min(rs[i], (rs[i - 1] + 2 * rs[i] + rs[i + 1]) / 4 + 0.05);
    const thick = Math.max(...rs), big = rs[0] > 2.4, out = big ? trunk : wood, B = big ? trunkB : woodB, f = out.length / 3;
    tube(out, pts, rs, thick > 4 ? 18 : thick > 2 ? 11 : thick > 1.2 ? 8 : 6, thick > 3 ? 0.06 : 0, rnd() * TAU);
    const m = out.length / 3 - f; for (let q = 0; q < m; q++) B.push(b0 + (b1 - b0) * q / m);
  };
  for (const g of gaps) if (g.extra && g.ok) { const f = gapW.length / 3; tube(gapW, [N[g.a], lerp(N[g.a], N[g.b], 0.5), N[g.b]], [g.r, g.r, g.r], 6); for (let q = f; q < gapW.length / 3; q++) gapB.push(0.86); sGap += 1 - N[g.b][2] / D; nG++; }
  const sideQ = [...kids[root]].sort((a, b) => rad[a] - rad[b]).map(k => [root, k]);
  // боковые ветви: каждая — своя цепочка от узла родителя
  while (sideQ.length) {
    const [s, k] = sideQ.pop(); let prevN = s, v = k, ids = [s];
    for (;;) {
      const g = gapEdge.get(prevN + ',' + v);
      if (g) { emit(ids, birthOf(ids[0]), birthOf(prevN)); const f = gapW.length / 3; tube(gapW, [N[prevN], lerp(N[prevN], N[v], 0.5), N[v]], [g, g, g], 6); for (let q = f; q < gapW.length / 3; q++) gapB.push(birthOf(v)); sGap += 1 - N[v][2] / D; nG++; ids = [v]; } else ids.push(v);
      if (!kids[v].length) break;
      let m = kids[v][0]; for (const q of kids[v]) if (rad[q] > rad[m]) m = q;
      for (const q of kids[v]) if (q !== m) sideQ.push([v, q]);
      prevN = v; v = m;
    }
    emit(ids, birthOf(ids[0]), birthOf(ids[ids.length - 1]));
  }
  // корневые лапы на подставке
  const base = trunkAt(0), nR = bush ? 6 : 7;
  for (let q = 0; q < nR; q++) {
    const a = (q + 0.6 * rnd()) / nR * TAU, Lr = rTrunk * (2.2 + 1.4 * rnd()), bend = (rnd() - 0.5) * 0.9, pts = [], rs = [];
    for (let i = 0; i <= 6; i++) { const t = i / 6, an = a + bend * t, d = rTrunk * 0.2 + Lr * t; pts.push([base[0] + Math.cos(an) * d, PED_H + rTrunk * 0.75 * (1 - t) ** 2 - 0.3, base[2] + Math.sin(an) * d]); rs.push(rTrunk * (0.52 * (1 - t) + 0.12)); }
    const f = trunk.length / 3; tube(trunk, pts, rs, 8); for (let k = f; k < trunk.length / 3; k++) trunkB.push(0);
  }

  // ── 5. МЕШ ЛИСТЬЕВ: каждая вершина — на своём луче, глубина свободна ───────────────────────────
  progress(0.65, 'Листья');
  const petals = [], petB = [], ribs = [], ribB = [], X = [-1, -0.55, 0, 0.55, 1];
  for (const lf of alive) {
    const o = lf.o, len = lf.Lc / mm, wid = lf.Wc / mm, sA = lf.slopeA, sB = (rnd() - 0.5) * 1.7 * st.tilt, fold = 0.35 + 0.35 * rnd(), curl = (0.12 + 0.25 * rnd()) * len * lf.out;
    const RL = rayLen(o.mid[0][0], o.mid[0][1]), th = 1.2 * Math.sqrt(1 + sA * sA + sB * sB) / RL, side = rnd() < 0.5 ? 1 : -1;
    const depth = (a, x) => lf.s + (sA * len * (a - 0.5) + curl * (a * a - a) + sB * x + side * fold * Math.abs(x)) / RL;
    const top = [], bot = [];
    for (let i = 0; i <= NA; i++) {
      const a = i / NA, T = [], B = [];
      for (const q of X) { const w = q < 0 ? o.wl[i] : o.wr[i], r = o.mid[i][0] + o.nr[i][0] * w * q, c = o.mid[i][1] + o.nr[i][1] * w * q, s = depth(a, w * q / mm); T.push(W3(r, c, s - th / 2)); B.push(W3(r, c, s + th / 2)); }
      top.push(T); bot.push(B);
    }
    const f = petals.length / 3, m = X.length - 1;
    const quad = (a, b, c, d) => { tri(petals, a, b, c); tri(petals, a, c, d); };
    for (let i = 0; i < NA; i++) {
      for (let j = 0; j < m; j++) { quad(top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]); quad(bot[i][j], bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1]); }
      quad(top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0]); quad(top[i][m], bot[i][m], bot[i + 1][m], top[i + 1][m]);
    }
    for (let j = 0; j < m; j++) { quad(top[0][j], bot[0][j], bot[0][j + 1], top[0][j + 1]); quad(top[NA][j], top[NA][j + 1], bot[NA][j + 1], bot[NA][j]); }
    const b = 0.86 + 0.13 * PL[lf.node] / maxPL; for (let k = f; k < petals.length / 3; k++) petB.push(b);
    const rp = [], rr = []; for (let i = 0; i <= 6; i++) { const [r, c] = o.mid[i]; rp.push(W3(r, c, depth(i / NA, 0))); rr.push(Math.min(0.85 - 0.08 * i, room(rp[i]))); }   // жилка держит лист
    const g = ribs.length / 3; tube(ribs, rp, rr, 5); for (let k = g; k < ribs.length / 3; k++) ribB.push(b);
    lf.wid = wid;
  }
  // ориентация супа листьев: наружу (знак объёма)
  { let v = 0; for (let j = 0; j < Math.min(petals.length, 9 * 184); j += 9) v += petals[j] * (petals[j + 4] * petals[j + 8] - petals[j + 5] * petals[j + 7]) - petals[j + 1] * (petals[j + 3] * petals[j + 8] - petals[j + 5] * petals[j + 6]) + petals[j + 2] * (petals[j + 3] * petals[j + 7] - petals[j + 4] * petals[j + 6]); if (v < 0) for (let j = 0; j < petals.length; j += 9) for (let k = 0; k < 3; k++) { const t = petals[j + 3 + k]; petals[j + 3 + k] = petals[j + 6 + k]; petals[j + 6 + k] = t; } }

  // ── 6. ПОДСТАВКА: точёный диск ─────────────────────────────────────────────────────────────────
  const Rp = clamp(Rb * 0.72, 34, 90), ped = { cx: xc, cz: zc, rx: Rp, rz: Rp, hMin: PED_H, hMax: PED_H }, pedT = [], SEG = 72;
  const prof = [[Rp - 1.5, 0], [Rp, 1.2], [Rp, 4], [Rp - 1.6, 5.2], [Rp - 2.2, 6.4], [Rp - 3.4, 8.2], [Rp - 5.5, PED_H]];
  const ring = (R0, y) => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * TAU; return [xc + Math.cos(a) * R0, y, zc - Math.sin(a) * R0]; }), rg = prof.map(q => ring(q[0], q[1]));
  for (let k = 0; k + 1 < rg.length; k++) for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; tri(pedT, rg[k][i], rg[k][j], rg[k + 1][j]); tri(pedT, rg[k][i], rg[k + 1][j], rg[k + 1][i]); }
  for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; tri(pedT, [xc, 0, zc], rg[0][j], rg[0][i]); tri(pedT, [xc, PED_H, zc], rg[rg.length - 1][i], rg[rg.length - 1][j]); }

  const F = (...a) => { let n = 0; for (const x of a) n += x.length; const o = new Float32Array(n); let k = 0; for (const x of a) { o.set(x, k); k += x.length; } return o; };
  return {
    woodMain: F(trunk, wood), wood: F(trunk, wood, gapW), woodBirth: F(trunkB, woodB, gapB), trunkTris: trunk.length / 9,
    gap: F(gapW), sGap: nG ? sGap / nG : s0,
    petals: F(petals), petBirth: F(petB), stalks: F(ribs), stalkBirth: F(ribB), ped: F(pedT), pedInfo: ped,
    stats: { form: st.form, leaves: alive.length, lost: leaves.length - alive.length, branches: nBranches, nodes: order.length, stems: gaps.length, limbs: bush ? kids[root].length : Math.max(1, ...order.filter(i => rad[i] > 2.4).map(i => kids[i].filter(k => rad[k] > 1.8).length)), rTrunk, cover: 1 - left / nInk },
  };
}
