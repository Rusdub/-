/* Дерево / куст / бонсай / ветка, которые ПЕЧАТАЮТСЯ БЕЗ ПОДДЕРЖЕК.

   Точка P = L + s·(W − L) даёт одну и ту же тень W при любом s. Отсюда:
   0. ВСЁ РАСТЁТ СНИЗУ ВВЕРХ. Ни ветка, ни лист, ни стебель не наклонены больше чем на TH от вертикали, и у каждого
      внизу есть, на чём стоять. Поэтому сначала считаем, до каких мест буквы можно дорасти снизу (reach); туда, куда
      нельзя (точки, перекладины, петли), ставим СТЕБЛИ-ОПОРЫ — они начинаются на нижней ветке и держат верхнюю.
      Стебель плоский, ребром к лампе: в тени тонкий, а вдоль луча широкий и крепкий.
   1. ЛИСТ — ЭТО КУСОЧЕК СЛОВА, растёт от основания вверх. Край подрезан по контуру буквы, каждая вершина уходит по
      своему лучу на любую глубину — тень от этого не меняется.
   2. ВЕТВИ — направленный граф (рёбра только вверх, внутри конуса TH), Прим — Дейкстра от ствола. Если крона шире,
      чем достаёт один ствол, с подставки поднимаются дополнительные.
   3. РАСПОРКИ между соседними ветвями — ветви опираются друг на друга и не качаются при печати.
   4. Толщина по да Винчи, но не тоньше минимума для печати; в узком штрихе сечение вытянуто вдоль луча.
   Единицы: мм. Мир: y вверх, стена z = 0, лампа (Lx, Ly, D). */
import { edt } from './grid.js';
import { printCheck, pieces } from './printcheck.js';
import { rose, blossom, cup, bud, blade as leafBlade } from './flora.js';
const BLOOM = { rose, blossom, cup };
import { depth as onPlate } from './plate.js';
import { rngOf } from './evolve.js';

const ALPHA = 2.3, TH = 48 * Math.PI / 180, TT = Math.tan(TH);
const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const len3 = (v) => Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
const dist3 = (a, b) => { const x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; return Math.sqrt(x * x + y * y + z * z); };      // Math.hypot в разы медленнее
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

/** Гладкая трубка по точкам: замкнутая. ry — полуразмер вдоль луча лампы, rad — поперёк (его видно в тени); bark — кора. */
function tube(out, pts, rad, sides, bark = 0, ph = 0, L = null, ry = rad) {
  const n = pts.length; if (n < 2) return;
  const rings = [];
  for (let i = 0; i < n; i++) {
    const d = norm(sub(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)])), e = L ? norm(sub(pts[i], L)) : [0, 0, 1], k = e[0] * d[0] + e[1] * d[1] + e[2] * d[2];
    const y = norm([e[0] - k * d[0], e[1] - k * d[1], e[2] - k * d[2]]), x = cross(y, d), ring = [];
    for (let j = 0; j < sides; j++) {
      const t = j / sides * TAU, q = 1 + bark * (0.6 * Math.sin(5 * t + ph + i * 0.35) + 0.4 * Math.sin(3 * t - i * 0.6)), c = Math.cos(t) * rad[i] * q, s = Math.sin(t) * ry[i] * q;
      ring.push([pts[i][0] + x[0] * c + y[0] * s, Math.max(0.4, pts[i][1] + x[1] * c + y[1] * s), pts[i][2] + x[2] * c + y[2] * s]);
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
  const G = p.genes; if (G) { for (const k of ['crotch', 'sway', 'merge', 'depth', 'aspect', 'shape', 'tilt']) st[k] = G[k]; st.leafLen = [10 * G.leaf, 18 * G.leaf]; st.maxLeaves = Math.round(270 / Math.max(0.8, G.leaf)); }
  const twist = G ? G.twist : 0, gnarl = G ? G.gnarl : 0, nLimbs = G ? Math.round(G.limbs) : 7, stand = G ? G.stand : 90, peak = G ? G.peak : 0.22;
  const one = !!p.one, PED_H = one ? 4.6 : 9;      // one — всё на общей земле вместе с фонарём: подставка низкая, глубина кроны ограничена стеной и фонарём
  const Lx = p.lampX, Ly = p.lampY, D = p.D, Wb = p.Wb, s0 = p.s0, lush = p.lush ?? 0.65, ux = p.wordX || 0, cx0 = (C - 1) / 2;
  const L = [Lx, Ly, D];
  const U = (c) => (c - cx0) * cell + ux, V = (r) => (baseRow - r) * cell;
  const W3 = (r, c, s) => [Lx + s * (U(c) - Lx), Ly + s * (Wb + V(r) - Ly), D * (1 - s)];
  const proj = (P) => { const t = D / (D - P[2]); return [baseRow - (Ly + t * (P[1] - Ly) - Wb) / cell, (Lx + t * (P[0] - Lx) - ux) / cell + cx0]; };
  const rayLen = (r, c) => Math.hypot(U(c) - Lx, Wb + V(r) - Ly, D);
  const plane = (z) => Ly + (1 - z / D) * (Wb - Ly);

  // масштаб, в котором модель встанет на стол: толщины считаем так, чтобы минимум остался минимумом ПОСЛЕ уменьшения
  const cosA = clamp(D / Math.hypot(ux - Lx, D), 0.55, 1), kp = clamp(((p.bed || 256) - 8) / Math.max(1, W3(minRow, cx0, s0)[1]), 0.5, 1);
  const T = (mm) => mm / kp, KW = TT / Math.max(cosA, 0.78);            // KW — на сколько клеток вбок можно уйти за строку
  const up3 = (A, B) => { const dy = B[1] - A[1]; return dy > 0 && Math.hypot(B[0] - A[0], B[2] - A[2]) <= TT * dy; };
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
  const ez = one ? clamp(Math.min(zc - 9, D - zc - 48, 64) / Rin, 0.12, 1) : 1;      // крона — эллипс: у стены и у фонаря места мало
  const span = (r, c) => {                    // [s середины, полуразмах s] на луче
    const ax = Lx - xc, az = (D - zc) / ez, bx = U(c) - Lx, bz = -D / ez, A = bx * bx + bz * bz, B = ax * bx + az * bz, disc = B * B - A * (ax * ax + az * az - Rin * Rin);
    const mid = -B / A, half = disc > 0 ? Math.sqrt(disc) / A : 0, h = clamp((maxRow - r) / hRows, 0, 1);
    const prof = 0.45 + 0.55 * Math.sin(Math.PI * (peak + (0.94 - peak) * h));
    return [mid, Math.max((one ? 7 : 9) / rayLen(r, c), half * st.depth * prof)];
  };

  // ── 0. ОПОРА: куда можно дорасти снизу, и стебли туда, куда нельзя ─────────────────────────────
  const mmc = 1 / (cell * s0), reach = new Uint8Array(R * C), kRow = (r) => Math.floor(KW * (r + 1)) - Math.floor(KW * r);
  const climb = (seed, r0) => {               // заливка вверх внутри буквы: строка за строкой, вбок не больше kRow
    let cur = seed; const res = [];
    for (let r = r0; r >= 0; r--) {
      const k = kRow(r), nx = []; const was = new Uint8Array(C);
      for (const c of cur) for (let q = -k; q <= k; q++) { const x = c + q; if (x >= 0 && x < C && !was[x] && mask[r * C + x]) { was[x] = 1; nx.push(x); if (!reach[r * C + x]) res.push(r * C + x); } }
      if (!nx.length) break; cur = nx;
    }
    return res;
  };
  for (let r = Math.min(R - 1, maxRow); r >= 0; r--) { const k = kRow(r); for (let c = 0; c < C; c++) { const i = r * C + c; if (!mask[i]) continue; if (r > maxRow - 1 || r >= foot[c]) { reach[i] = 1; continue; } for (let q = -k; q <= k; q++) if (c + q >= 0 && c + q < C && (reach[i + C + q] || r + 1 > foot[c + q])) { reach[i] = 1; break; } } }
  const stems = [], drop = (r, c, m) => {      // вниз от точки до первой опоры: доступный штрих или свободная зона
    for (let q = 1, bg = 0; ; q++) { const y = r + q, x = Math.round(c + m * q); if (x < 1 || x >= C - 1) return null; if (y > maxRow || y > foot[x] || reach[y * C + x]) return { y, x, bg }; if (!mask[y * C + x]) bg++; }
  };
  {
    const total = mask.reduce((a, v) => a + v, 0), minGain = Math.max(5 * mmc * mmc, total * 0.0025), wStem = T(1.6) * mmc;
    for (let it = 0; it < 60; it++) {
      const un = []; for (let i = 0; i < R * C; i++) if (mask[i] && !reach[i] && (i + C >= R * C || !mask[i + C] || rnd() < 0.04)) un.push(i);
      if (!un.length) break;
      let best = null, bs = 0.6;
      for (let t = 0; t < 90; t++) {
        const i = un[(rnd() * un.length) | 0], r = (i / C) | 0, c = i % C, m = (rnd() * 2 - 1) * KW * 0.8 * rnd(), f = drop(r, c, m); if (!f) continue; const { y, x, bg } = f;
        const add = climb([c - 1, c, c + 1], r); if (add.length < minGain) continue;
        const sc = add.length / ((bg + 3 * mmc) * wStem); if (sc > bs) { bs = sc; best = { r, c, y, x, add, bg }; }
      }
      if (!best) break;
      for (const i of best.add) reach[i] = 1; stems.push(best);
    }
  }
  const sdR = (r, c) => { const y = Math.round(r), x = Math.round(c); return y > maxRow || (x >= 0 && x < C && y > foot[x]) ? 1 : y >= 0 && x >= 0 && x < C ? reach[y * C + x] : 0; };

  const mm = 1 / (cell * s0);                 // мм объекта → клетки стены
  let sw = 0; for (const i of ink) sw = Math.max(sw, sdL((i / C) | 0, i % C)); const half = sw / mm;   // мм объекта
  // ЧИСТАЯ ПОЛОСА под строкой: сквозь неё идут только отдельные ветви-ножки с просветами — слово не сливается с деревом
  const CLR = one ? 13 : 17, legs = [];
  for (let c = 0; c < C;) {
    if (foot[c] > maxRow) { c++; continue; }
    let e = c; while (e + 1 < C && foot[e + 1] <= maxRow) e++;
    const w = e - c + 1, n = Math.max(1, Math.round(w / (13 * mm))); for (let k = 0; k < n; k++) legs.push(Math.round(c + (k + 0.5) * w / n - 0.5));
    c = e + 1;
  }
  const clear = (r, c) => { if (r <= maxRow + 0.6 || r > maxRow + CLR * mm) return true; for (const x of legs) if (Math.abs(x - c) < 1.1 * mm) return true; return false; };

  // ── 1. ГРАФ точек внутри лучей букв и в свободной зоне ─────────────────────────────────────────
  progress(0.35, 'Ветви к листьям');
  const H0 = plane(zc) - PED_H, bush = st.form === 'bush';
  const Rp = clamp(Rb * 0.8, 36, 100), yCrotch = PED_H + (bush ? Math.min(7, H0 * 0.1) : clamp(H0 - Rin * 0.75 / TT, H0 * 0.14, H0 * st.crotch));
  const N = [], free = [], fixed = [];
  const isFree = (P) => { const [r] = proj(P); return r > maxRow + 0.6; };
  const add = (P, fx = false) => { N.push(P); free.push(isFree(P)); fixed.push(fx); return N.length - 1; };
  // ствол: плавный изгиб от подставки до развилки
  const phS = rnd() * TAU, hT = yCrotch - PED_H, amp = Math.min(Rin * 0.3, hT * 0.11 * st.sway, hT * 0.55 / (1 + twist * TAU));
  const trunkAt = (t) => { const u = Math.min(1, t * 2.2), k = u * u * (3 - 2 * u) * (Math.sin(Math.PI * t) * amp + Math.sin(TAU * t) * amp * 0.45);   // у пола ствол стоит прямо
    const an = phS + twist * TAU * t; return [xc + Math.cos(an) * k, PED_H - 3 + (yCrotch - PED_H + 3) * t, zc + Math.sin(an) * k]; };
  // ствол невысок, если крона широкая: ветвям нужно место, чтобы подняться под своим углом
  const root = add(trunkAt(0), true), scaffold = [];
  for (let i = 1, up = root; i <= 9; i++) { const n = add(trunkAt(i / 9), true); scaffold.push([n, up]); up = n; }
  const nPts = Math.round(clamp(nInk * 0.6, 2800, 5200));
  for (let k = 0, g = 0; k < nPts && g < nPts * 4; g++) {
    const i = ink[(rnd() * nInk) | 0], r = ((i / C) | 0) + rnd() - 0.5, c = (i % C) + rnd() - 0.5, d = sdB(r, c);
    if (d < 0.7 || !sdR(r, c) || (d < sw * 0.35 && rnd() < 0.5)) continue;
    const [m, h] = span(r, c); add(W3(r, c, m + h * (rnd() * 2 - 1))); k++;
  }
  for (let k = 0; k < 1100; k++) {
    const a = rnd() * TAU, q = Math.sqrt(rnd()) * Rin * 0.95, P = [xc + Math.cos(a) * q, 0, zc + Math.sin(a) * q * ez], hi = plane(P[2]) - 3, lo = PED_H + 6 + (bush ? 0 : 0.2 * q);
    if (hi <= lo) continue; P[1] = lo + (hi - lo) * rnd(); add(P);
  }
  // ножки: столбики точек под каждым входом, на разной глубине
  for (const c of legs) for (let k = 0; k < 5; k++) {
    const f = Math.min(foot[c], maxRow), [m, h] = span(maxRow, c), q = m + h * 0.8 * ((k + rnd()) / 2.5 - 1);
    for (const r of [f - Math.min(2, Math.max(0.6, sdB(f - 2, c))), maxRow + 2 * mm, maxRow + 7 * mm, maxRow + 12 * mm, maxRow + (CLR + 3) * mm]) add(W3(r, c + (rnd() - 0.5) * 0.5 * mm, q));
  }
  // запасные стволы: точки на подставке (дороже основного ствола — вырастают, только если он не достаёт)
  const feet = []; for (let k = 0; k < (p.plate ? 72 : 40) && feet.length < 40; k++) { const a = k * 2.39996, q = Math.sqrt((k + 0.5) / (p.plate ? 52 : 40)) * (one ? Math.min(Rin, 98) : Math.min(Rin, Math.max(12, Rp - 4 - T(9)))), x = xc + Math.cos(a) * q, z = zc + Math.sin(a) * q * ez; if (p.plate && onPlate(p.plate, x, z) < 9.5) continue; feet.push(add([x, PED_H - 3, z], true)); }      // все стволы стоят на платформе
  const nGraph = N.length, gaps = [];
  const segOk = (A, B) => { const n = Math.ceil(dist3(A, B) / 1.6); for (let i = 1; i < n; i++) { const [r, c] = proj(lerp(A, B, i / n)); if (r <= maxRow + 0.6 ? sdB(r, c) < 0.45 : !clear(r, c)) return false; } return true; };
  const HS = 13, hash = new Map(), key = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512;
  for (let i = 0; i < nGraph; i++) { const P = N[i], k = key(Math.floor(P[0] / HS), Math.floor(P[1] / HS), Math.floor(P[2] / HS)); let a = hash.get(k); if (!a) hash.set(k, a = []); a.push(i); }
  const adj = Array.from({ length: N.length }, () => []), grow = (P) => { const i = add(P, true); adj.push([]); dst.push(1e18); prev.push(-1); par.push(-1); inT.push(0); PL.push(0); return i; };
  const dst = N.map(() => 1e18), prev = N.map(() => -1), par = N.map(() => -1), inT = N.map(() => 0), PL = N.map(() => 0);
  const link = (i, j, w) => { if (N[i][1] < N[j][1]) adj[i].push(j, w); else adj[j].push(i, w); };        // только вверх
  const near = (P, rad, self) => { const q = Math.ceil(rad / HS), x = Math.floor(P[0] / HS), y = Math.floor(P[1] / HS), z = Math.floor(P[2] / HS), res = []; for (let a = -q; a <= q; a++) for (let b = -q; b <= q; b++) for (let c = -q; c <= q; c++) for (const j of hash.get(key(x + a, y + b, z + c)) || []) if (j !== self) { const d = dist3(P, N[j]); if (d < rad) res.push([d, j]); } return res.sort((u, v) => u[0] - v[0]); };
  const wv = Array.from({ length: 4 }, () => [rnd() * 0.16, rnd() * 0.1, rnd() * 0.16, rnd() * TAU]), rough = (P) => { let v = 0; for (const w of wv) v += Math.sin(w[0] * P[0] + w[1] * P[1] + w[2] * P[2] + w[3]); return 1 + gnarl * Math.max(0, v) * 0.6; };   // неровное поле: ветви обходят «трудные» места
  const weight = (i, j, d) => { const M = lerp(N[i], N[j], 0.5), [r, c] = proj(M); return d * Math.sqrt(1 + d / 6) * rough(M) * (r > maxRow + 0.6 ? 2.6 : 1 + 0.9 / (0.6 + Math.max(0, sdB(r, c)) / mm)); };
  const seen = new Set();
  const join = (i, rad, kMax) => {              // поровну связей вверх и вниз, только внутри конуса
    let up = 0, dn = 0; const h = kMax / 2;
    for (const [d, j] of near(N[i], rad, i)) {
      if (up >= h && dn >= h) break; const hi = N[j][1] > N[i][1]; if (hi ? up >= h : dn >= h) continue; if (!(hi ? up3(N[i], N[j]) : up3(N[j], N[i]))) continue;
      const id = i < j ? i * 65536 + j : j * 65536 + i; if (!seen.has(id)) { if (!segOk(N[i], N[j])) continue; seen.add(id); link(i, j, weight(i, j, d)); } if (hi) up++; else dn++;
    }
    return up + dn;
  };
  for (let i = 0; i < nGraph; i++) if (!fixed[i]) join(i, free[i] ? 28 : 22, free[i] ? 18 : 20);
  for (let i = bush ? 0 : 4; i < 9; i++) join(scaffold[i][0], Math.max(45, Math.min(H0, 80)), i === 8 ? 80 : 24);
  for (const f of feet) join(f, 45, 14);

  // ── 3. ДЕРЕВО: Прим — Дейкстра (новая ветка отходит от ближайшей уже выросшей) ─────────────────
  const hp = new Heap();
  const relax = () => { while (hp.size) { const [k, v] = hp.pop(); if (k > dst[v]) continue; const a = adj[v]; for (let q = 0; q < a.length; q += 2) { const w = a[q]; if (inT[w]) continue; const up = (N[w][1] - N[v][1]) / (dist3(N[v], N[w]) || 1), nd = k + a[q + 1] * (1 + 0.9 * Math.max(0, -up)); if (nd < dst[w] - 1e-9) { dst[w] = nd; prev[w] = v; if (adj[w].length) hp.push(nd, w); } } } };
  inT[root] = 1; dst[root] = 0; hp.push(0, root);
  for (const [n, up] of scaffold) { inT[n] = 1; par[n] = up; PL[n] = PL[up] + dist3(N[n], N[up]); dst[n] = bush ? 0 : PL[n] * st.merge; hp.push(dst[n], n); }
  for (const f of feet) { inT[f] = 1; dst[f] = stand + 1.2 * Math.hypot(N[f][0] - xc, N[f][2] - zc); hp.push(dst[f], f); }
  relax();
  const attach = (t) => {
    if (inT[t] || prev[t] < 0) return; const path = []; let v = t; while (!inT[v]) { path.push(v); v = prev[v]; }
    let up = v; for (const q of path.reverse()) { par[q] = up; inT[q] = 1; PL[q] = PL[up] + dist3(N[q], N[up]); dst[q] = PL[q] * st.merge; if (adj[q].length) hp.push(dst[q], q); up = q; }
    relax();
  };
  // опора для точки (r, c): уже доступные ветви под ней в пределах конуса; возвращает варианты глубины
  let RS = null; const scan = () => { RS = []; for (let i = 0; i < N.length; i++) if ((prev[i] >= 0 || inT[i]) && N[i][1] > PED_H + 2) { const q = proj(N[i]); RS.push([q[0], q[1], 1 - N[i][2] / D, i]); } };
  const anchors = (r, c, far, want) => {
    const res = [], n = RS.length, o = (rnd() * n) | 0, w = far * mm;
    for (let q = 0; q < n && res.length < want; q++) {
      const e = RS[(q + o) % n], dr = e[0] - r; if (dr < 0.3 * mm || dr > w * 1.25 || Math.abs(e[1] - c) > w * 1.5) continue;
      const J = N[e[3]], RL = rayLen(r, c); for (const k of [(rnd() * 2 - 1) * 0.7 * dr / mm / RL, 0]) { const P = W3(r, c, e[2] + k); if (up3(J, P) && dist3(J, P) <= far && segOk(J, P)) { res.push({ s: e[2] + k, P, j: e[3] }); break; } }
    }
    return res;
  };
  // СТЕБЛИ-ОПОРЫ: низ — на доступной ветке, верх врастает в штрих; дальше от него растут ветви этой части слова
  scan();
  for (let todo = stems, pass = 0; todo.length && pass < 9; pass++) {
    const no = [];
    for (const q of todo) {
      const inn = Math.min(2.2 * mm, 3), A = [q.y + (q.y > maxRow ? (CLR + 2) * mm : inn), q.x], B = [q.r - inn * 0.6, q.c], [mb, hb] = span(B[0], B[1]); let b = null, bd = 1e9;
      for (const a of anchors(A[0], A[1], q.y > maxRow ? 45 : 20, 30)) for (let t = 0; t < 8; t++) {
        const PB = W3(B[0], B[1], mb + hb * (rnd() * 2 - 1)), dy = PB[1] - a.P[1], h = Math.hypot(PB[0] - a.P[0], PB[2] - a.P[2]); if (h > TT * dy) continue;
        const k = h / dy + 0.2 * rnd(); if (k < bd) { bd = k; b = [a, PB]; }
      }
      if (!b) { let f = null; for (let t = 0; t < 9 && !f; t++) f = drop(q.r, q.c, (rnd() * 2 - 1) * KW * 0.85); no.push(f ? { ...q, ...f } : q); continue; }        // не вышло — тот же верх, другой наклон
      const a = grow(b[0].P), e = grow(b[1]), j = b[0].j; adj[j].push(a, dist3(N[j], N[a])); adj[a].push(e, dist3(N[a], N[e]) * 1.6);
      prev[a] = j; dst[a] = dst[j] + dist3(N[j], N[a]); prev[e] = a; dst[e] = dst[a] + dist3(N[a], N[e]) * 1.6; join(e, 26, 30); hp.push(dst[e], e); relax();
      gaps.push({ a, b: e, r: T(0.6), ry: T(2.8) }); scan();
    }
    todo = no;
  }
  const nBase = N.length;
  // где лист может начаться: чуть выше любой доступной ветки
  const anc = new Uint8Array((R + 60) * C); for (const [r, c] of RS) for (let d = 0; d <= 9 * mm; d++) { const y = Math.round(r - d), w = d * KW * 0.7; if (y < 0 || y >= R + 60) continue; for (let x = Math.max(0, Math.round(c - w)); x <= Math.min(C - 1, Math.round(c + w)); x++) anc[y * C + x] = 1; }

  // ── 2. ЛИСТЬЯ: выкладываем слово силуэтами листьев ─────────────────────────────────────────────
  progress(0.12, 'Листья по контуру букв');
  const cov = new Uint8Array(R * C), NA = 9;
  const profile = (a) => Math.pow(Math.sin(Math.PI * Math.pow(a, st.shape)), 0.85);
  const outline = (r, c, ang, Lc, Wc, bend) => {   // лист: жилка-дуга, полуширины слева/справа подрезаны буквой
    const mid = [], wl = [], wr = [], nr = []; let trunc = 0, full = 0;
    let y = r, x = c;
    for (let i = 0; i <= NA; i++) {
      const a = i / NA, th = ang + bend * (a - 0.5), dy = -Math.sin(th), dx = Math.cos(th);
      if (i) { y += dy * Lc / NA; x += dx * Lc / NA; }
      if (sdB(y, x) < 0.35 || y > maxRow + 0.4 * mm || (!i && !anc[Math.round(y) * C + Math.round(x)])) return null;
      const w = Math.max(0.12, Wc * profile(a)), ny = dx, nx = -dy;     // нормаль «вправо» от жилки
      const march = (sg) => { let t = 0; while (t < w) { const d = sdB(y + sg * ny * t, x + sg * nx * t); if (d <= 0.02) break; t += Math.max(0.15, d * 0.9); } return Math.min(w, t); };
      const a1 = march(1), a2 = march(-1);
      mid.push([y, x]); nr.push([ny, nx]); wr.push(a1); wl.push(a2); full += 2 * w; trunc += 2 * w - a1 - a2;
    }
    for (const w of [wl, wr]) for (let k = 0; k < 2; k++) for (let i = 1; i < NA; i++) w[i] = Math.min(w[i], (w[i - 1] + 2 * w[i] + w[i + 1]) / 4 + 0.35);   // без «зубцов»
    // нижний край листа расширяется не положе предела — иначе он повиснет в воздухе
    for (const [w, sg] of [[wr, 1], [wl, -1]]) {
      w[0] = Math.min(w[0], 0.6 * mm);
      for (let i = 1; i <= NA; i++) for (let g = 0; g < 12; g++) {
        const dy = (mid[i - 1][0] + sg * nr[i - 1][0] * w[i - 1]) - (mid[i][0] + sg * nr[i][0] * w[i]), dx = (mid[i][1] + sg * nr[i][1] * w[i]) - (mid[i - 1][1] + sg * nr[i - 1][1] * w[i - 1]);
        if (dx * sg * nr[i][1] <= 0 || Math.abs(dx) <= KW * dy) break; w[i] *= 0.86;
      }
    }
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
  const leaves = [], upAng = () => Math.PI / 2 + Math.atan(Math.tan(0.74) / cosA) * (rnd() * 2 - 1), bendOf = () => (rnd() - 0.5) * 0.4;
  const at0 = (i, ang, Lc, at) => [((i / C) | 0) + Math.sin(ang) * Lc * at, (i % C) - Math.cos(ang) * Lc * at];
  // средняя толщина штриха задаёт рост листа: в жирных буквах листья крупнее
  const big = clamp(half / 7, 0.8, 1.45);
  const cap = Math.round(st.maxLeaves * (0.75 + 0.5 * lush));
  let left = nInk; const placed = [];
  const stages = [[1, 0.42], [0.72, 0.34], [0.5, 0.26], [0.34, 0.16]];   // размер, минимальная доля новой тени
  const settle = (list) => { for (const lf of list) {
    const [r, c] = lf.o.mid[0], RL = rayLen(r, c); let bs = -1, b = null; lf.node = -1;
    for (const a of anchors(r, c, 15, 9)) { let d = 60; for (const q of placed) d = Math.min(d, dist3(a.P, q)); if (d > bs) { bs = d; b = a; } }
    if (!b) continue;
    const [m] = span(r, c); lf.out = Math.sign(b.s - m) || 1; lf.slopeA = lf.out * (0.15 + 0.55 * rnd()) * Math.min(1, st.tilt); lf.s = b.s + lf.slopeA * lf.Lc / mm / 2 / RL;
    lf.node = grow(b.P); const w = dist3(N[b.j], b.P); adj[b.j].push(lf.node, w); prev[lf.node] = b.j; dst[lf.node] = dst[b.j] + w; placed.push(b.P);
  } return list.filter(l => l.node >= 0); };
  // ── ЦВЕТЫ: сначала самые крупные, целиком внутри букв. Место случайное, размер — сколько позволяет штрих. Настоящую тень считаем
  //    по лепесткам: все их точки проецируем на стену и уменьшаем цветок, пока он не войдёт в букву
  const project = (S) => {                    // клетки в тени сетки S
    const res = [], on = project.on ||= new Uint8Array(R * C); for (let j = 0; j < S.length; j += 9) {
      const a = proj([S[j], S[j + 1], S[j + 2]]), b = proj([S[j + 3], S[j + 4], S[j + 5]]), c = proj([S[j + 6], S[j + 7], S[j + 8]]), y0 = Math.max(0, Math.ceil(Math.min(a[0], b[0], c[0]))), y1 = Math.min(R - 1, Math.floor(Math.max(a[0], b[0], c[0])));
      for (let y = y0; y <= y1; y++) { let lo = 1e9, hi = -1e9; for (const [p, q] of [[a, b], [b, c], [c, a]]) if ((p[0] <= y) !== (q[0] <= y)) { const x = p[1] + (q[1] - p[1]) * (y - p[0]) / (q[0] - p[0]); lo = Math.min(lo, x); hi = Math.max(hi, x); } for (let x = Math.max(0, Math.ceil(lo)); x <= Math.min(C - 1, Math.floor(hi)); x++) { const i = y * C + x; if (!on[i]) { on[i] = 1; res.push(i); } } }
    }
    for (const i of res) on[i] = 0; return res;
  };
  const flower = (lf, Rr) => {
    const q = lf.bloom, rq = rngOf(q.seed), g = { ...q.g, open: q.g.open * [1, 0.55, 0.2][lf.tame || 0] }, f = q.kind === 'bud' ? bud(Rr, g, rq) : BLOOM[q.kind](Rr, g, rq, T(0.95)), P = N[lf.node];
    const e = norm([P[0] - xc, 0, (P[2] - zc) / ez]), lean = q.lean * (lf.tame ? 0 : 1), ax = norm([e[0] * lean, 1, e[2] * lean]), X = norm(cross(ax, [0.31, 0.12, 0.94])), Z = cross(X, ax);
    const put = (a) => { const o = new Float32Array(a.length); for (let i = 0; i < a.length; i += 3) for (let k = 0; k < 3; k++) o[i + k] = P[k] + X[k] * a[i] + ax[k] * (a[i + 1] + 0.12 * Rr) + Z[k] * a[i + 2]; return o; };
    return { pet: put(f.pet), core: put(f.core), cal: put(f.cal), R: Rr };
  };
  const inside = (S) => { for (let i = 0; i < S.length; i += 3) { const [y, x] = proj([S[i], S[i + 1], S[i + 2]]); if (y > maxRow + 0.7 * mm || sdB(y, x) < -0.12 * mm) return false; } return true; };
  const bs0 = st.bloom, share = bs0 ? (G ? G.bloom ?? bs0.share : bs0.share) : 0;
  if (bs0) {
    const size = G ? G.size ?? 1 : 1, r1 = T(bs0.r[1]) * size, r0 = T(bs0.r[0]), kinds = bs0.kinds, extraN = () => Math.round((bs0.max || 110) * 0.75 * lush); let done = 0, fails = 0;
    for (let more = 0; leaves.length < (bs0.max || 110);) {      // сперва закрываем буквы, потом добавляем пышности: цветы за цветами, на другой глубине
      const deep = done >= share * nInk || fails > 9; if (deep && more >= extraN()) break; if (deep) { more++; }
      let best = null, top = 0;
      for (let t = 0; t < 70; t++) {
        const i = ink[(rnd() * nInk) | 0]; if (cov[i] && !deep) continue; const y = (i / C) | 0, x = i % C, rho = Math.min(sdL(y, x) * 1.08, r1 * mm * (0.62 + 0.38 * rnd())); if (rho < r0 * mm) continue;
        const yb = Math.round(y + rho * 0.55), xb = Math.round(x + (rnd() - 0.5) * rho * 0.4); if (yb >= R || xb < 0 || xb >= C || !anc[yb * C + xb] || yb > maxRow || sdB(yb, xb) < 0.5) continue;
        let nw = 0, n = 0; for (let a = 0; a < 16; a++) { const q = rho * (a % 2 ? 0.9 : 0.5), yy = Math.round(y + Math.sin(a) * q), xx = Math.round(x + Math.cos(a) * q); if (yy < 0 || xx < 0 || yy >= R || xx >= C || !mask[yy * C + xx]) continue; n++; if (!cov[yy * C + xx]) nw++; }
        const f = deep ? 0.6 + 0.4 * rnd() : nw / Math.max(1, n), sc = Math.pow(rho, 1.6) * f * (0.55 + 0.9 * rnd()); if (f > 0.55 && sc > top) { top = sc; best = { y, x, yb, xb, rho }; }
      }
      if (!best) { fails++; continue; } if (!deep) fails = 0;
      const { y, x, yb, xb, rho } = best; for (let a = -Math.ceil(rho); a <= rho; a++) for (let b = -Math.ceil(rho); b <= rho; b++) if (a * a + b * b < rho * rho * 0.8) { const yy = Math.round(y + a), xx = Math.round(x + b); if (yy >= 0 && xx >= 0 && yy < R && xx < C && mask[yy * C + xx] && !cov[yy * C + xx]) { cov[yy * C + xx] = 1; done++; } }
      const kind = kinds[(rnd() * kinds.length) | 0], open = clamp((G ? G.open ?? 0.8 : 0.8) + (rnd() - 0.5) * 0.35, 0.15, 1);
      leaves.push({ o: { mid: [[yb, xb]] }, cs: [], Lc: 0, Wc: 0, bloom: { kind, rho, seed: 1 + ((rnd() * 1e9) | 0), lean: 0.02 + 0.13 * rnd(), g: { open, full: G ? G.full ?? 0.6 : 0.6, curl: 0.5 + 0.5 * rnd(), notch: 0.05 + 0.13 * rnd() } } });
    }
    const spots = []; const got = settle(leaves.splice(0)).filter(l => {
      let Rr = l.bloom.rho * cell * l.s * 1.04; for (let t = 0; t < 12; t++, Rr *= 0.92) { if (Rr < r0 * 0.75) break; const f = flower(l, Rr), S = [f.pet, f.cal]; if (S.every(inside)) { const P = N[l.node], Q = [P[0], P[1] + Rr * 0.6, P[2]]; if (spots.some(q => dist3(q[0], Q) < (q[1] + Rr) * 0.72)) return false; spots.push([Q, Rr]); l.R = Rr; l.vol = 1.3 * Rr ** 3; l.cs = project(f.pet); return true; } }
      return false;
    });
    leaves.push(...got); cov.fill(0); for (const l of leaves) for (const v of l.cs) if (mask[v]) cov[v] = 1; left = 0; for (const v of ink) if (!cov[v]) left++;
  }
  const nBloom = leaves.length, kinds0 = (bs0?.kinds || ['rose']).filter(k => k !== 'bud'), F0 = (a, b) => { const o = new Float32Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
  for (let round = 0; round < 3; round++) { const from = leaves.length;
  for (const [k, need] of round ? stages.slice(1) : stages) {
    let fails = 0;
    while (leaves.length < cap + nBloom && left > 0.012 * nInk && fails < 26) {
      let best = null, bs = 0;
      const open = []; for (let t = 0; t < 400 && open.length < 7; t++) { const i = ink[(rnd() * nInk) | 0]; if (!cov[i]) open.push(i); }
      if (!open.length) for (const i of ink) if (!cov[i]) { open.push(i); if (open.length > 6) break; }
      if (!open.length) break;
      const Lmm = (st.leafLen[0] + (st.leafLen[1] - st.leafLen[0]) * rnd()) * big * k;
      for (const i of open) for (let q = 0; q < 16; q++) {
        const ang = upAng(), Lc = Math.max(4, Lmm * mm), Wc = Lc * st.aspect * (0.42 + 0.14 * rnd()), at = 0.15 + 0.6 * rnd();
        const o = outline(((i / C) | 0) + Math.sin(ang) * Lc * at, (i % C) - Math.cos(ang) * Lc * at, ang, Lc, Wc, bendOf());
        if (!o || o.trunc > 0.6) continue;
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
  // глубина листа — там, где под ним есть ветка; из вариантов берём самый далёкий от соседей
  const got = settle(leaves.splice(from)); leaves.push(...got); cov.fill(0); for (const l of leaves) for (const v of l.cs) if (mask[v]) cov[v] = 1; left = 0; for (const v of ink) if (!cov[v]) left++;
  }
  // ПЫШНОСТЬ: лист целиком внутри буквы не портит тень, сколько бы их ни было, — крону можно сделать сколь угодно густой
  {
    const cnt = new Uint8Array(R * C); for (const l of leaves) for (const v of l.cs) cnt[v]++;
    const extra = [], more = Math.round((leaves.length - nBloom) * (st.bloom ? 0.7 : 2) * lush);
    for (let q = 0, g = 0; q < more && g < more * 3; g++) {
      let best = null, bs = 0;
      for (let t = 0; t < 14; t++) {
        const i = ink[(rnd() * nInk) | 0], ang = upAng(), Lc = Math.max(4, (st.leafLen[0] + (st.leafLen[1] - st.leafLen[0]) * rnd()) * big * (0.6 + 0.4 * rnd()) * mm), at = 0.3 + 0.4 * rnd();
        const o = outline(((i / C) | 0) + Math.sin(ang) * Lc * at, (i % C) - Math.cos(ang) * Lc * at, ang, Lc, Lc * st.aspect * (0.42 + 0.14 * rnd()), bendOf());
        if (!o || o.trunc > 0.5) continue;
        const cs = cells(o); let sc = 0; for (const v of cs) sc += 1 / (1 + cnt[v] * cnt[v]); sc *= (1 - o.trunc) * (1 + 0.25 * Math.sin(ang)) / Math.sqrt(cs.length + 1);
        if (sc > bs) { bs = sc; best = { o, cs, Lc, Wc: Lc * st.aspect * 0.5 }; }
      }
      if (best) { for (const v of best.cs) cnt[v]++; extra.push(best); q++; }
    }
    leaves.push(...settle(extra));
  }
  let rest = leaves.map(l => l.node).filter(i => i >= 0 && prev[i] >= 0);
  const main = [];                              // скелет: самые далёкие друг от друга концы кроны
  for (let k = 0; k < Math.min(nLimbs, rest.length); k++) { let b = -1, bs = -1; for (const i of rest) { if (main.includes(i)) continue; let d = dst[i] * 0.4; for (const m of main) d = Math.min(d, dist3(N[i], N[m])); if (d > bs) { bs = d; b = i; } } if (b >= 0) main.push(b); }
  for (const i of main) attach(i);
  rest = rest.filter(i => !inT[i]);
  while (rest.length) { let b = 0; for (let k = 1; k < rest.length; k++) if (dst[rest[k]] < dst[rest[b]]) b = k; attach(rest[b]); rest.splice(b, 1); }
  { const deg = N.map(() => 0); for (let i = 0; i < N.length; i++) if (inT[i] && par[i] >= 0) deg[par[i]]++;       // одинокий лист на длинном пруте не нужен
    for (const l of leaves) if (l.node >= 0 && inT[l.node]) { let v = l.node, d = 0; while (par[v] >= 0 && (v === l.node || deg[v] < 2) && !fixed[v] | (v === l.node)) { d += dist3(N[v], N[par[v]]); v = par[v]; } if (d > 42) { inT[l.node] = 0; deg[par[l.node]]--; } } }
  const alive = leaves.filter(l => l.node >= 0 && inT[l.node]);
  for (const g of gaps) { attach(g.a); attach(g.b); g.ok = inT[g.a] && inT[g.b]; }
  { const has = new Uint8Array(N.length); for (const l of alive) has[l.node] = 1; for (const g of gaps) if (g.ok) has[g.a] = has[g.b] = 1; const all = []; for (let i = 0; i < N.length; i++) if (inT[i]) all.push(i); all.sort((a, b) => PL[b] - PL[a]); for (const i of all) { if (!has[i]) inT[i] = i === root ? 1 : 0; else if (par[i] >= 0) has[par[i]] = 1; } }   // стебель без листьев не нужен

  // ── 4. ТОЛЩИНА и СГЛАЖИВАНИЕ ───────────────────────────────────────────────────────────────────
  progress(0.55, 'Толщина ветвей');
  const order = []; for (let i = 0; i < N.length; i++) if (inT[i]) order.push(i); order.sort((a, b) => PL[b] - PL[a]);
  const kids = Array.from({ length: N.length }, () => []); for (const i of order) if (par[i] >= 0) kids[par[i]].push(i);
  const acc = new Float64Array(N.length), rad = new Float32Array(N.length), rLeaf = T(1.05), tipVol = new Map(); for (const l of alive) if (l.bloom) { acc[l.node] = T(1.35) ** ALPHA; tipVol.set(l.node, l.vol); }
  for (const i of order) { const r = Math.pow(acc[i] || rLeaf ** ALPHA, 1 / ALPHA); rad[i] = r; if (par[i] >= 0) acc[par[i]] += r ** ALPHA; }
  // ИЗГИБ. Момент у основания каждой ветви: её вес на плече + боковой толчок 1 Н у дальнего конца (сопло, палец).
  // Круглое сечение держит M = σ·π·r³/4 → r = ∛(4M / πσ). PETG поперёк слоёв ≈ 20 МПа, запас 2 → σ = 10 МПа.
  const RHO = 1.27e-6 * 9.81, SIG = 10, mass = new Float64Array(N.length), mx = new Float64Array(N.length), mz = new Float64Array(N.length), arm = new Float64Array(N.length), Mb = new Float64Array(N.length);
  for (const i of order) {                      // от концов к корню
    const k = par[i], d = k >= 0 ? dist3(N[i], N[k]) * kp : 0;
    Mb[i] = Math.hypot(mx[i] - mass[i] * N[i][0], mz[i] - mass[i] * N[i][2]) * kp + 1 * Math.max(2, arm[i]);
    rad[i] = Math.max(rad[i], T(Math.cbrt(4 * Mb[i] / (Math.PI * SIG))));
    if (k >= 0) { const w = (Math.PI * (rad[i] * kp) ** 2 * d + (tipVol.get(i) ?? (kids[i].length ? 0 : 160))) * RHO, X = lerp(N[i], N[k], 0.5); mass[k] += mass[i] + w; mx[k] += mx[i] + w * X[0]; mz[k] += mz[i] + w * X[2]; arm[k] = Math.max(arm[k], arm[i] + d); }
  }
  let holdN = 99; const strength = (r, ry, M) => { holdN = Math.min(holdN, 20 * Math.PI * (r * kp) ** 2 * Math.min(ry, r * 2.6) * kp / 4 / Math.max(M, 1e-6)); };   // сколько ньютонов держит самое слабое место
  const rTrunk = clamp(rad[root], T(bush ? 4.5 : 5), T(8.5)), fat = Math.min(1.45, rTrunk / Math.max(rad[root], 1e-6));
  const room = (P) => { const [r, c] = proj(P); if (r > maxRow + 0.6) { const d = (r - maxRow) / mm; return d < CLR ? T(1.6) : T(1.7) + (d - CLR) * 0.3; } const s = 1 - P[2] / D; return Math.max(T(0.75), (sdB(r, c) - 0.1) * cell * s * D / rayLen(r, c) * 0.94); };
  for (let it = 0; it < 5; it++) for (const i of order) {
    if (fixed[i] || par[i] < 0 || !kids[i].length) continue;
    let m = kids[i][0]; for (const k of kids[i]) if (rad[k] > rad[m]) m = k;
    const Q = lerp(N[i], lerp(N[par[i]], N[m], 0.5), 0.55);
    if (up3(N[par[i]], Q) && kids[i].every(k => up3(Q, N[k])) && segOk(N[par[i]], Q) && kids[i].every(k => segOk(Q, N[k])) && room(Q) > 0.7) N[i] = Q;
  }
  const maxPL = Math.max(1, ...order.map(i => PL[i])), T0 = 0.22;           // рост: ствол → ветви → листья
  const birthOf = (i) => T0 + (0.85 - T0) * PL[i] / maxPL;
  const trunk = [], trunkB = [], wood = [], woodB = [], gapW = [], gapB = [];
  const gapEdge = new Map(); for (const g of gaps) if (g.ok) gapEdge.set(g.a + ',' + g.b, g);
  // СЪЁМНЫЕ ОПОРЫ: части слова связываем перемычками ВНУТРИ штрихов (в тени их не видно). Стебель, без которого
  // модель и так остаётся одним куском, нужен только на время печати: он отдельным телом, с тонкой шейкой — отломить.
  const ties = [], supW = [], temp = new Uint8Array(N.length), prop = (G ? G.prop : 36) / kp;
  if (p.stems !== 'keep') {
    const uf = N.map((_, i) => i), find = (x) => { while (uf[x] !== x) x = uf[x] = uf[uf[x]]; return x; };
    for (const i of order) if (par[i] >= 0 && !gapEdge.has(par[i] + ',' + i)) uf[find(i)] = find(par[i]);
    for (const f of [...feet, ...scaffold.map(q => q[0])]) if (inT[f]) uf[find(f)] = find(root);   // стволы держит подставка
    const Q = [];                             // точки вдоль ветвей внутри букв: [место, часть]
    for (const i of order) { const k = par[i]; if (isFree(N[i])) continue; Q.push([N[i], find(i), i]); if (k < 0 || gapEdge.has(k + ',' + i)) continue; const n = Math.floor(dist3(N[i], N[k]) / 3.5); for (let q = 1; q < n; q++) { const P = lerp(N[i], N[k], q / n); if (!isFree(P)) Q.push([P, find(i), i]); } }
    const cand = [], M2 = 28;
    for (let a = 0; a < Q.length; a++) for (let b = a + 1; b < Q.length; b++) {
      const A = Q[a], B = Q[b]; if (A[1] === B[1] || Math.abs(A[0][0] - B[0][0]) > M2 || Math.abs(A[0][1] - B[0][1]) > M2) continue; const d = dist3(A[0], B[0]); if (d > M2 || d < 1) continue;
      cand.push([d, A, B, up3(A[0], B[0]) || up3(B[0], A[0])]);
    }
    cand.sort((a, b) => a[0] - b[0]); const cnt = new Map(), mids = [];
    for (const steep of [true, false]) for (const [, A, B, ok] of cand) {      // сначала наклонные (печатаются сами), пологий мостик — только если иначе кусок отвалится
      const i = A[2], j = B[2]; if (ok !== steep || !steep && find(i) === find(j)) continue;
      const k = Math.min(A[1], B[1]) + ',' + Math.max(A[1], B[1]), q = cnt.get(k) || 0; if (q >= 3) continue;
      const M = lerp(A[0], B[0], 0.5); if (find(i) === find(j) && mids.some(m => dist3(m, M) < 8) || !segOk(A[0], B[0])) continue;
      mids.push(M); cnt.set(k, q + 1); ties.push([A[0], B[0], i, j]); uf[find(i)] = find(j);
    }
    for (const g of [...gaps].filter(g => g.ok).sort((a, b) => dist3(N[a.a], N[a.b]) - dist3(N[b.a], N[b.b]))) { const a = find(g.a), b = find(g.b); if (a === b) g.snap = true; else uf[a] = b; }
    // ВЫЛЕТ: по штриху от любой точки слова до ближайшей постоянной ветви снизу — не дальше prop (рычаг). Иначе стебель оставляем навсегда.
    const hold = []; for (const i of order) { const k = par[i]; if (k >= 0 && !isFree(N[i]) && isFree(N[k]) && !gapEdge.has(k + ',' + i)) hold.push(N[i]); } for (const g of gaps) if (g.ok && !g.snap) hold.push(N[g.b]);
    for (;;) {
      let far = null, fd = prop; for (const q of Q) { let d = 1e9; for (const h of hold) { const e = dist3(q[0], h); if (e < d) d = e; } if (d > fd) { fd = d; far = q[0]; } } if (!far) break;
      let b = null, bd = fd * 0.8; for (const g of gaps) if (g.snap) { const d = dist3(N[g.b], far); if (d < bd) { bd = d; b = g; } } if (!b) break; b.snap = false; hold.push(N[b.b]);
    }
    // ветвь, которая несёт только съёмные опоры, снимается вместе с ними — пеньков не остаётся
    for (let pass = 0; pass < 40; pass++) {
      const live = new Uint8Array(N.length); for (const l of alive) live[l.node] = 1; for (const g of gaps) if (g.ok && !g.snap) live[g.a] = live[g.b] = 1; temp.fill(0);
      for (const i of order) { if (!live[i]) { temp[i] = 1; continue; } const k = par[i], g = k >= 0 && gapEdge.get(k + ',' + i); if (k >= 0 && !(g && g.snap)) live[k] = 1; }
      for (const [i] of scaffold) temp[i] = 0; temp[root] = 0;
      // контроль: остаётся ли модель одним куском, когда съёмное убрано? Если нет — возвращаем стебель, который соединяет
      for (let i = 0; i < N.length; i++) uf[i] = i; for (const f of [...feet, ...scaffold.map(q => q[0])]) if (!temp[f]) uf[find(f)] = find(root);
      for (const i of order) { const k = par[i], g = k >= 0 && gapEdge.get(k + ',' + i); if (k >= 0 && !temp[i] && !temp[k] && !(g && g.snap)) uf[find(i)] = find(k); }
      for (const g of gaps) if (g.ok && !g.snap) uf[find(g.a)] = find(g.b);
      for (const t of ties) if (!temp[t[2]] && !temp[t[3]]) uf[find(t[2])] = find(t[3]);
      const back = gaps.find(g => g.snap && !temp[g.b] && find(g.b) !== find(root)); if (!back) break; back.snap = false;
    }
  }
  let nBranches = 0, sGap = 0, nG = 0;
  const emit = (ids, b0, b1, taper) => {               // цепочка узлов → сплайн Катмулла — Рома → трубка
    const n = ids.length; if (n < 2) return; nBranches++;
    const tmp = temp[ids[1]], P = ids.map(i => N[i]), r0 = ids.map((i, k) => k === 0 && par[i] >= 0 ? Math.min(rad[ids[1]], rad[i] * 0.7) : rad[i]), pts = [], rs = [];
    for (let i = 0; i + 1 < n; i++) {
      const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(n - 1, i + 2)], m = Math.max(1, Math.round(dist3(b, c) / 3));
      for (let q = 0; q < m; q++) { const t = q / m, t2 = t * t, t3 = t2 * t; let S = [0, 1, 2].map(k => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t3)); if (!isFree(S)) { const [r, cc] = proj(S); if (sdB(r, cc) < 0.45) S = lerp(b, c, t); } if (pts.length && !up3(pts[pts.length - 1], S)) S = lerp(b, c, t); pts.push(S); rs.push(r0[i] + (r0[i + 1] - r0[i]) * t); }
    }
    pts.push(P[n - 1]); rs.push(r0[n - 1]);
    for (let i = 0; i < pts.length; i++) { const y = Math.max(0, pts[i][1] - PED_H); rs[i] = Math.min(rs[i] * (1 + (fat - 1) * Math.min(1, rs[i] / rad[root])) * (y < H0 && isFree(pts[i]) ? 1 + 0.3 * Math.exp(-y / (rTrunk * 1.4)) : 1), room(pts[i])); }
    if (ids[0] === root) for (let i = 0; i < rs.length; i++) rs[i] = Math.min(room(pts[i]), Math.max(rs[i], rTrunk * Math.exp(-i * 3 / Math.max(12, H0 * 0.8))));
    if (taper) for (let i = 0; i < rs.length; i++) { const u = (i + 1) / rs.length, e = T(1.7); if (rs[i] > e) rs[i] = e + (rs[i] - e) * Math.min(1, 1.25 * (1 - u)) ; }     // к стеблю ветвь сходит на нет, а не обрывается пнём
    else for (let i = 1; i < rs.length; i++) rs[i] = Math.min(room(pts[i]), Math.max(rs[i], rs[i - 1] * 0.9));   // плавное сужение без ступенек
    if (par[ids[0]] >= 0) { rs[0] = Math.min(rs[0], Math.max(T(0.8), rad[ids[0]] * 0.7)); for (let i = 1; i < rs.length; i++) rs[i] = Math.min(rs[i], rs[i - 1] + 0.1 * dist3(pts[i], pts[i - 1])); }   // начало спрятано в родителе
    for (let k = 0; k < 2; k++) for (let i = 1; i + 1 < rs.length; i++) rs[i] = Math.min(rs[i], (rs[i - 1] + 2 * rs[i] + rs[i + 1]) / 4 + 0.05);
    // узкий штрих: недостающую толщину добираем вдоль луча — в тени её не видно, а ветка крепкая
    const want = pts.map((_, i) => { const t = i / Math.max(1, pts.length - 1) * (n - 1), a = Math.min(n - 1, t | 0), b = Math.min(n - 1, a + 1); return r0[a] + (r0[b] - r0[a]) * (t - a); }), ry = rs.map((v, i) => Math.max(v, Math.min(v * 2.6, Math.max(want[i], T(1.2)))));
    for (let i = 1; i + 1 < pts.length; i++) { const t = i / (pts.length - 1) * (n - 1), a = Math.min(n - 2, t | 0); if (!tmp) strength(rs[i], ry[i], Mb[ids[a]] + (Mb[ids[a + 1]] - Mb[ids[a]]) * (t - a)); }
    if (tmp) { const f = supW.length / 3; for (let i = 0; i < rs.length; i++) rs[i] = Math.min(rs[i], T(2.2), T(1.1) + 0.12 * i * 3); rs[0] = Math.min(rs[0], T(0.9)); tube(supW, pts, rs, 9, 0, 0, L); return; }
    const thick = Math.max(...rs), big = rs[0] > 2.4, out = big ? trunk : wood, B = big ? trunkB : woodB, f = out.length / 3;
    tube(out, pts, rs, thick > 4 ? 18 : thick > 2 ? 11 : thick > 1.2 ? 8 : 6, thick > 3 ? 0.06 : 0, rnd() * TAU, L, ry);
    const m = out.length / 3 - f; for (let q = 0; q < m; q++) B.push(b0 + (b1 - b0) * q / m);
  };
  const blade = (g, bt) => {                    // стебель: плоский, ребром к лампе, к концам расширяется
    if (g.snap) { const P = [0, 0.1, 0.3, 0.8, 0.95, 1].map(t => lerp(N[g.a], N[g.b], t)); tube(supW, P, [0.7, 1, 1, 1, 0.7, 0.6].map(k => g.r * k), 10, 0, 0, L, [0.3, 0.6, 1, 1, 0.45, 0.22].map(k => g.ry * k)); g.done = true; return; }
    const f = gapW.length / 3, u = clamp(g.ry * 1.1 / dist3(N[g.a], N[g.b]), 0.12, 0.45), P = [0, u, 0.5, 0.82, 1].map(t => lerp(N[g.a], N[g.b], t));
    tube(gapW, P, [1.35, 1, 1, 1, 1.35].map(k => g.r * k), 10, 0, 0, L, [0.35, 1, 1, 1, 0.9].map(k => g.ry * k)); for (let q = f; q < gapW.length / 3; q++) gapB.push(bt); sGap += 1 - N[g.b][2] / D; nG++; g.done = true;
  };
  const sideQ = []; for (const f of [...feet, root]) if (inT[f]) for (const k of [...kids[f]].sort((a, b) => rad[a] - rad[b])) sideQ.push([f, k]);
  // боковые ветви: каждая — своя цепочка от узла родителя
  while (sideQ.length) {
    const [s, k] = sideQ.pop(); let prevN = s, v = k, ids = [s];
    for (;;) {
      const g = gapEdge.get(prevN + ',' + v);
      if (g) { emit(ids, birthOf(ids[0]), birthOf(prevN), kids[prevN].filter(q => temp[q] === temp[prevN]).length <= 1); blade(g, birthOf(v)); ids = [v]; } else ids.push(v);
      if (!kids[v].length) break;
      const same = kids[v].filter(q => temp[q] === temp[v]); if (!same.length) { for (const q of kids[v]) sideQ.push([v, q]); break; }
      let m = same[0]; for (const q of same) if (rad[q] > rad[m]) m = q;
      for (const q of kids[v]) if (q !== m) sideQ.push([v, q]);
      prevN = v; v = m;
    }
    emit(ids, birthOf(ids[0]), birthOf(ids[ids.length - 1]));
  }
  for (const g of gaps) if (g.ok && !g.done) blade(g, 0.86);
  for (const [i, j, ni, nj] of ties) {
    if (temp[ni] || temp[nj]) continue;
    const P = [0, 0.25, 0.5, 0.75, 1].map(t => lerp(i, j, t)), f = wood.length / 3;
    tube(wood, P, P.map(q => Math.min(room(q), T(1.3))), 8, 0, 0, L, P.map(() => T(1.5))); for (let q = f; q < wood.length / 3; q++) woodB.push(0.84);
  }
  // РАСПОРКИ: соседние ветви, далёкие друг от друга по дереву, соединяем наклонным стеблем — они держат друг друга
  let nBraces = 0;
  {
    const top = (i) => { const a = new Map(); let k = 0; for (let v = i; v >= 0; v = par[v]) a.set(v, k++); return a; }, ids = order.filter(i => par[i] >= 0 && !temp[i] && i < nBase && kids[i].length && rad[i] > rLeaf * 1.15), cand = [];
    for (let t = 0; t < 6000 && ids.length > 8; t++) {
      const i = ids[(rnd() * ids.length) | 0], j = ids[(rnd() * ids.length) | 0], d = dist3(N[i], N[j]); if (d < 9 || d > 34 || !up3(N[i], N[j]) || !segOk(N[i], N[j]) || isFree(N[j]) && rnd() < 0.8) continue;
      const a = top(i); let v = j, k = 0; while (v >= 0 && !a.has(v)) { v = par[v]; k++; } const loop = v < 0 ? 300 : PL[i] + PL[j] - 2 * PL[v]; if (loop < 2.6 * d) continue;
      cand.push([loop / d - 0.05 * d, i, j]);
    }
    cand.sort((a, b) => b[0] - a[0]); const mids = [], max = Math.round(10 + 10 * lush);
    for (const [, i, j] of cand) {
      if (nBraces >= max) break; const M = lerp(N[i], N[j], 0.5); if (mids.some(m => dist3(m, M) < 15)) continue; mids.push(M);
      const P = [0, 0.25, 0.5, 0.75, 1].map(t => lerp(N[i], N[j], t)), rs = P.map((q, k) => Math.min(room(q), T(k === 0 || k === 4 ? 1.7 : 1.25))), f = wood.length / 3;
      tube(wood, P, rs, 8, 0, 0, L, rs.map(v => Math.max(v, T(1.25)))); for (let q = f; q < wood.length / 3; q++) woodB.push(0.84); nBraces++;
    }
  }
  // НИЗ РАСТЕНИЯ: ниже строки тень слова не страдает — здесь стебли в листве, а цветы крупнее всех
  const low = [];
  if (one && bs0) {
    const okLow = (S) => { for (let i = 0; i < S.length; i += 3) { if (S[i + 1] < PED_H + 1 || S[i + 2] < 6) return false; const [y] = proj([S[i], S[i + 1], S[i + 2]]); if (y < maxRow + CLR * 0.62 * mm) return false; } return true; };
    const twig = order.filter(i => par[i] >= 0 && isFree(N[i]) && !temp[i] && N[i][1] > PED_H + 10), at = [], want = Math.round((bs0.low?.[0] ?? 34) * (0.6 + 0.6 * lush)), big = bs0.low?.[1] ?? 6; let nb = 0;
    for (let g = 0; g < want * 14 && low.length < want && twig.length; g++) {
      const i = twig[(rnd() * twig.length) | 0], P = lerp(N[i], N[par[i]], rnd()), d = norm(sub(N[i], N[par[i]])); if (at.some(q => dist3(q, P) < 5.5)) continue;
      const out = Math.atan2((P[2] - zc) / ez, P[0] - xc), az = rnd() < 0.7 ? out + (rnd() - 0.5) * 2 : rnd() * TAU, ca = Math.cos(az), sa = Math.sin(az), bloomy = nb < big && rnd() < 0.5, put = (S, k = 1) => { const o = new Float32Array(S.length); for (let j = 0; j < S.length; j += 3) { o[j] = P[0] + (ca * S[j] - sa * S[j + 2]) * k; o[j + 1] = P[1] + S[j + 1] * k; o[j + 2] = P[2] + (sa * S[j] + ca * S[j + 2]) * k; } return o; };
      if (d[1] < 0.5) continue; const birth = birthOf(i) + 0.05;
      if (bloomy) {
        const Rr = T(bs0.r[1]) * (0.85 + 0.5 * rnd()), kind = kinds0[(rnd() * kinds0.length) | 0], q = { open: 0.75 + 0.25 * rnd(), full: 0.6 + 0.4 * rnd(), curl: 0.7 + 0.3 * rnd() }, f = BLOOM[kind](Rr * (kind === 'rose' ? 1 : 0.82), q, rnd, T(1)), h = 8 + 8 * rnd(), lx = 5 + 5 * rnd(), sh = (S) => { const o = S.slice(); for (let j = 0; j < o.length; j += 3) { o[j] += lx; o[j + 1] += h + 0.1 * Rr; } return put(o); };
        const m = { petals: sh(f.pet), core: sh(f.core), ribs: sh(f.cal) }; if (!okLow(m.petals) || at.some(q => dist3(q, [P[0] + ca * lx, P[1] + h, P[2] + sa * lx]) < Rr * 1.5)) continue;
        const st0 = []; tube(st0, [[0, 0, 0], [lx * 0.35, h * 0.35, 0], [lx * 0.8, h * 0.72, 0], [lx, h, 0]], [1.7, 1.5, 1.5, 1.6].map(v => T(v)), 8); m.ribs = F0(m.ribs, put(st0)); m.kind = 1; m.birth = Math.min(0.92, birth + 0.1); low.push(m); nb++; at.push(P, [P[0] + ca * lx, P[1] + h, P[2] + sa * lx]);
      } else { const S = put(leafBlade(T(11 + 8 * rnd()), T(3.2 + 2.2 * rnd()), rnd, T(1.1))); if (!okLow(S)) continue; low.push({ petals: S, core: [], ribs: [], kind: 0, birth }); at.push(P); }
    }
  }
  // корневые лапы на подставке
  const base = trunkAt(0), nR = 7;
  for (let q = 0; q < nR; q++) {
    const a = (q + 0.6 * rnd()) / nR * TAU, Lr = rTrunk * (2.2 + 1.4 * rnd()), bend = (rnd() - 0.5) * 0.9, pts = [], rs = [];
    for (let i = 0; i <= 6; i++) { const t = i / 6, an = a + bend * t, d = rTrunk * 0.2 + Lr * t; pts.push([base[0] + Math.cos(an) * d, PED_H + rTrunk * 0.75 * (1 - t) ** 2 - 0.3, base[2] + Math.sin(an) * d]); rs.push(rTrunk * (0.52 * (1 - t) + 0.12)); }
    const f = trunk.length / 3; tube(trunk, pts, rs, 8); for (let k = f; k < trunk.length / 3; k++) trunkB.push(0);
  }

  // ── 6. ПОДСТАВКА: точёный диск ─────────────────────────────────────────────────────────────────
  let Rq = one ? 20 : Rp; const soil = []; for (let k = 0; k < trunk.length; k += 3) if (trunk[k + 1] < PED_H + 2) { Rq = Math.max(Rq, Math.hypot(trunk[k] - xc, trunk[k + 2] - zc) + 6); if (one && k % 27 === 0) soil.push([trunk[k], trunk[k + 2]]); }   // все стволы целиком на подставке
  // УСТОЙЧИВОСТЬ: центр тяжести над подставкой; расширяем её, пока модель не держит наклон 15°
  let mv = 0, gx = 0, gy = 0, gz = 0; for (const A of [trunk, wood, gapW]) for (let j = 0; j < A.length; j += 9) { const v = (A[j] * (A[j + 4] * A[j + 8] - A[j + 5] * A[j + 7]) - A[j + 1] * (A[j + 3] * A[j + 8] - A[j + 5] * A[j + 6]) + A[j + 2] * (A[j + 3] * A[j + 7] - A[j + 4] * A[j + 6])) / 6; mv += v; gx += v * (A[j] + A[j + 3] + A[j + 6]) / 4; gy += v * (A[j + 1] + A[j + 4] + A[j + 7]) / 4; gz += v * (A[j + 2] + A[j + 5] + A[j + 8]) / 4; }
  mv = Math.abs(mv) || 1; const lv = alive.reduce((a, l) => a + l.cs.length * (cell * s0) ** 2 * T(1.3) + 40, 0); let sg = gy < 0 ? -1 : 1; gx *= sg; gy *= sg; gz *= sg;
  for (const l of alive) { const P = N[l.node], v = lv / alive.length; gx += P[0] * v; gy += (P[1] + 8) * v; gz += P[2] * v; } mv += lv;
  const tipOf = (Rr) => { const pv = Math.PI * Rr * Rr * PED_H, M = mv + pv, ox = Math.hypot((gx + xc * pv) / M - xc, (gz + zc * pv) / M - zc), h = (gy + pv * PED_H / 2) / M; return Math.atan2(Rr - ox, h) * 180 / Math.PI; };
  if (!one) while (tipOf(Rq) < 15 && Rq < 120) Rq += 2; const tip = one ? 30 : tipOf(Rq);
  const ped = { cx: xc, cz: zc, rx: Rq, rz: Rq, hMin: PED_H, hMax: PED_H, soil }, pedT = [], SEG = 72;
  const prof = one ? [[Rq - 1, 0], [Rq, 1], [Rq, PED_H - 1.2], [Rq - 1.6, PED_H]] : [[Rq - 0.8, 0], [Rq, 1.2], [Rq, 4], [Rq - 1.6, 5.2], [Rq - 2.2, 6.4], [Rq - 3.4, 8.2], [Rq - 5.5, PED_H]];
  const ring = (R0, y) => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * TAU; return [xc + Math.cos(a) * R0, y, zc - Math.sin(a) * R0]; }), rg = prof.map(q => ring(q[0], q[1]));
  for (let k = 0; k + 1 < rg.length; k++) for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; tri(pedT, rg[k][i], rg[k][j], rg[k + 1][j]); tri(pedT, rg[k][i], rg[k + 1][j], rg[k + 1][i]); }
  for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; tri(pedT, [xc, 0, zc], rg[0][j], rg[0][i]); tri(pedT, [xc, PED_H, zc], rg[rg.length - 1][i], rg[rg.length - 1][j]); }

  const F = (...a) => { let n = 0; for (const x of a) n += x.length; const o = new Float32Array(n); let k = 0; for (const x of a) { o.set(x, k); k += x.length; } return o; };
  // ── 5. МЕШ ЛИСТЬЕВ: каждая вершина — на своём луче, глубина свободна ───────────────────────────
  progress(0.65, 'Листья');
  const X = [-1, -0.55, 0, 0.55, 1];
  const mesh = (lf) => {
    if (lf.bloom) {
      const f = flower(lf, lf.R * [1, 0.86, 0.72][lf.tame || 0]), b = 0.84 + 0.12 * PL[lf.node] / maxPL, B = (S, a, z) => { const o = []; for (let k = 0; k < S.length / 3; k++) o.push(a + (z - a) * k / (S.length / 3)); return o; };
      return { petals: f.pet, petB: B(f.pet, b, b + 0.05), ribs: f.cal, ribB: B(f.cal, b - 0.02, b), core: f.core, coreB: B(f.core, b + 0.03, b + 0.05) };
    }
    const petals = [], petB = [], ribs = [], ribB = [], q0 = lf.rnd || (lf.rnd = [rnd(), rnd(), rnd(), rnd()]), tm = lf.tame || 0, calm = [1, 0.4, 0][tm] ?? 0;
    const o = { ...lf.o, wl: lf.o.wl.map(w => w * [1, 0.75, 0.5][tm]), wr: lf.o.wr.map(w => w * [1, 0.75, 0.5][tm]) }, len = lf.Lc / mm, wid = lf.Wc / mm, sA = lf.slopeA * calm, sB = -(ux - Lx) / Math.hypot(ux - Lx, D) * 0.8 + (q0[0] - 0.5) * 0.7 * st.tilt * calm, fold = (0.12 + 0.2 * q0[1]) * calm, curl = (0.05 + 0.12 * q0[2]) * len * lf.out * calm;
    const RL = rayLen(o.mid[0][0], o.mid[0][1]), th = T(1.3) * Math.sqrt(1 + sA * sA + sB * sB) / RL, side = q0[3] < 0.5 ? 1 : -1;
    const depth = (a, x) => lf.s - lf.slopeA * len / 2 / RL + (sA * len * a + curl * (a * a - a) + sB * x + side * fold * Math.abs(x)) / RL;
    // край листа в объёме: расширяется вверх не положе предела, и каждая точка стоит на предыдущей
    const at = (i, q) => { const w = q < 0 ? o.wl[i] : o.wr[i]; return W3(o.mid[i][0] + o.nr[i][0] * w * q, o.mid[i][1] + o.nr[i][1] * w * q, depth(i / NA, w * q / mm)); };
    for (const q of [-1, 1]) { const w = q < 0 ? o.wl : o.wr; for (let i = 1; i <= NA; i++) for (let g = 0; g < 16; g++) { const A = at(i - 1, q), B = at(i, q), dy = B[1] - A[1], h = Math.hypot(B[0] - A[0], B[2] - A[2]); if (dy > 0 && h <= TT * 0.94 * dy || w[i] < w[i - 1] * 0.8 || w[i] < 0.15) break; w[i] *= 0.86; } }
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
    const rp = [], rr = []; for (let i = 0; i <= 6; i++) { const [r, c] = o.mid[i]; rp.push(W3(r, c, depth(i / NA, 0))); rr.push(Math.min(T(1.05 - 0.09 * i), room(rp[i]))); }   // жилка держит лист
    const g = ribs.length / 3; tube(ribs, rp, rr, 6, 0, 0, L); for (let k = g; k < ribs.length / 3; k++) ribB.push(b);
    // ориентация супа листьев: наружу (знак объёма)
    { let v = 0; for (let j = 0; j < Math.min(petals.length, 9 * 184); j += 9) v += petals[j] * (petals[j + 4] * petals[j + 8] - petals[j + 5] * petals[j + 7]) - petals[j + 1] * (petals[j + 3] * petals[j + 8] - petals[j + 5] * petals[j + 6]) + petals[j + 2] * (petals[j + 3] * petals[j + 7] - petals[j + 4] * petals[j + 6]); if (v < 0) for (let j = 0; j < petals.length; j += 9) for (let k = 0; k < 3; k++) { const t = petals[j + 3 + k]; petals[j + 3 + k] = petals[j + 6 + k]; petals[j + 6 + k] = t; } }

    return { petals, petB, ribs, ribB };
  };
  // самопроверка печати: лист, который где-то повис, сужаем и выпрямляем; не помогло — убираем
  const woodF = F(trunk, wood, gapW), supF = F(supW), pedF = F(pedT); let bad = null, keep = alive;
  for (const lf of keep) lf.m = mesh(lf);
  for (let it = 0; it < 6; it++) {
    bad = printCheck([woodF, supF, F(...keep.map(l => l.m.petals)), F(...keep.map(l => l.m.ribs)), F(...keep.map(l => l.m.core || [])), F(...low.filter(m => !m.off).flatMap(m => [m.petals, m.ribs, m.core])), pedF]); if (!bad.spots.length) break;
    const hit = new Set();
    for (const q of bad.spots) { let b = null, bd = 9; const X = [q.x, q.y, q.z]; { let lb = null, ld = 5; for (const m of low) if (!m.off) for (const S of [m.petals, m.ribs]) for (let k = 0; k < S.length; k += 9) { const d = Math.abs(S[k] - q.x) + Math.abs(S[k + 1] - q.y) + Math.abs(S[k + 2] - q.z); if (d < ld) { ld = d; lb = m; } } if (lb) { lb.off = true; hit.add(lb); continue; } } if (ties.some(([a, e]) => { for (let t = 0; t <= 1; t += 0.1) if (dist3(lerp(a, e, t), X) < 3) return true; return false; })) continue; for (const l of keep) for (const S of l.bloom ? [l.m.petals, l.m.ribs, l.m.core] : [l.m.petals, l.m.ribs]) for (let k = 0; k < S.length; k += 9) { const d = Math.abs(S[k] - q.x) + Math.abs(S[k + 1] - q.y) + Math.abs(S[k + 2] - q.z); if (d < bd) { bd = d; b = l; } } if (b) hit.add(b); }
    if (!hit.size) break; for (const l of hit) { if (l.off) continue; l.tame = (l.tame || 0) + 1; if (l.tame < 3) l.m = mesh(l); } keep = keep.filter(l => !(l.tame > 2));
  }
  for (const m of low) { const c = (S, v) => new Array(S.length / 3).fill(v); m.petB = c(m.petals, m.birth); m.ribB = c(m.ribs, m.birth - 0.02); m.coreB = c(m.core, m.birth + 0.03); }
  const lowOk = () => low.filter(m => !m.off);
  const one1 = [...keep, ...lowOk().map(m => ({ m, bloom: m.kind === 1 }))].flatMap(({ m, bloom }) => bloom && m.core.length ? [m, { petals: m.core, petB: m.coreB, ribs: [], ribB: [], kind: 2 }] : [m]); keep.forEach(l => { l.m.kind = l.bloom ? 1 : 0; }); one1.forEach(m => { m.kind ??= 0; });   // сердцевина цветка — отдельный «лист»: у неё свой цвет
  const petals = F(...one1.map(m => m.petals)), petB = F(...one1.map(m => m.petB)), ribs = F(...one1.map(m => m.ribs)), ribB = F(...one1.map(m => m.ribB));

  const whole = pieces([woodF, petals, ribs, pedF]);   // без съёмных опор
  const leafLens = new Uint32Array(one1.length * 2), leafKind = new Uint8Array(one1.length); one1.forEach((m, i) => { leafLens[2 * i] = m.petals.length / 9; leafLens[2 * i + 1] = m.ribs.length / 9; leafKind[i] = m.kind; });   // границы листьев в супе — для раскраски
  return {
    woodMain: F(trunk, wood), wood: woodF, woodBirth: F(trunkB, woodB, gapB), trunkTris: trunk.length / 9,
    sup: supF, gap: F(gapW), sGap: nG ? sGap / nG : s0,
    petals, petBirth: petB, stalks: ribs, stalkBirth: ribB, leafLens, leafKind, ped: pedF, pedInfo: ped,
    stats: { form: st.form, blooms: keep.filter(l => l.bloom).length, leaves: keep.length, lost: 0, air: bad.islands, over: bad.over, steep: bad.spots.filter(s => s.held && s.area > 12).length, minT: 1.2, parts: whole, holdN: Math.round(holdN * 100) / 100, tip: Math.round(tip), branches: nBranches, nodes: order.length, stems: gaps.filter(g => g.ok && !g.snap).length, snaps: gaps.filter(g => g.snap).length, ties: ties.length, braces: nBraces, trunks: 1 + feet.filter(f => inT[f] && kids[f].length).length, limbs: bush ? kids[root].length : Math.max(1, ...order.filter(i => rad[i] > 2.4).map(i => kids[i].filter(k => rad[k] > 1.8).length)), rTrunk, cover: 1 - left / nInk },
  };
}
