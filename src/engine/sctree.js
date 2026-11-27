/* Дерево для теневой скульптуры: Space Colonization (Runions et al. 2007) с аттракторами на лучах маски.
   1. Аттракторы — только на лучах пикселей маски, на разной глубине (ray-freedom: тень от глубины не зависит).
   2. Ствол — кривая от основания вверх по самому толстому штриху; делится к буквам (связным компонентам)
      путями, которые почти не выходят из букв (между буквами — только тонкие стебли).
   3. Space Colonization: узлы растут к аттракторам своей буквы, достигнутые аттракторы удаляются.
   4. Толщина — от концов к стволу по да Винчи (α = 2,1), но не толще, чем «позволяет» буква в проекции.
   5. 120–160 лепестков: тонкие пластины почти ребром к свету (нормаль под 70–85° к лучу),
      на ножках вдоль луча разной длины (глубина 0,2–0,9).
   Единицы: мм. Мир: y вверх, стена z = 0, лампа (Lx, Ly, D). */
import { edt } from './grid.js';
import { leaf, rod, pedestal } from './parts.js';

const ALPHA = 2.1;

class Heap {   // мин-куча для Дейкстры
  constructor() { this.k = []; this.v = []; }
  push(key, val) { const k = this.k, v = this.v; let i = k.length; k.push(key); v.push(val); while (i > 0) { const p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; } k[i] = key; v[i] = val; }
  get topKey() { return this.k[0]; }
  pop() {
    const k = this.k, v = this.v, top = v[0], lk = k.pop(), lv = v.pop(), n = k.length;
    if (n) { let i = 0; while (true) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && k[c + 1] < k[c]) c++; if (k[c] >= lk) break; k[i] = k[c]; v[i] = v[c]; i = c; } k[i] = lk; v[i] = lv; }
    return top;
  }
  get size() { return this.k.length; }
}

/** Дейкстра по сетке: дёшево внутри букв, дорого по фону. Возвращает предков для восстановления пути. */
function dijkstra(mask, e, R, C, src) {
  const dist = new Float64Array(R * C).fill(1e30), prev = new Int32Array(R * C).fill(-1);
  const h = new Heap(); dist[src] = 0; h.push(0, src);
  const N = [-C - 1, -C, -C + 1, -1, 1, C - 1, C, C + 1], W = [1.414, 1, 1.414, 1, 1, 1.414, 1, 1.414];
  while (h.size) {
    const kq = h.topKey, q = h.pop(), dq = dist[q], qc = q % C; if (kq > dq) continue;   // устаревшая запись
    for (let j = 0; j < 8; j++) {
      const w = q + N[j], wc = w % C; if (w < 0 || w >= R * C || Math.abs(wc - qc) > 1) continue;
      // внутри буквы — дешевле ближе к середине штриха; по фону — очень дорого
      const cost = W[j] * (mask[w] ? 1 + 2.5 / (1 + e[w]) : 150);
      const nd = dq + cost; if (nd < dist[w]) { dist[w] = nd; prev[w] = q; h.push(nd, w); }
    }
  }
  return { dist, prev };
}
const pathTo = (prev, t) => { const p = []; for (let q = t; q >= 0; q = prev[q]) p.push(q); return p.reverse(); };

/** Основная функция. ctx: маска и геометрия из generate(). Возвращает детали и данные для анимации роста. */
export function growTree(ctx) {
  const { p, R, C, cell, mask, lab, ncomp, isMain, baseRow, maxRow, minRow, rnd } = ctx;
  const Lx = p.lampX, Ly = p.lampY, D = p.D, Wb = p.Wb, s0 = p.s0, lush = p.lush;
  const cx0 = (C - 1) / 2, ux = p.wordX || 0;
  // параметры стиля: дерево / бонсай / ветка / куст — один алгоритм, разный характер роста
  const st = { petals: 120, petalsLush: 20, petalLen: 9, stalk: 20, up: 0.32, jitter: 0.12, split: 0.4, wobble: 0.6, density: 1, ...(ctx.S || {}) };
  const U = (c) => (c - cx0) * cell + ux, V = (r) => (baseRow - r) * cell;
  const W3 = (r, c, s) => [Lx + s * (U(c) - Lx), Ly + s * (Wb + V(r) - Ly), D * (1 - s)];
  const sOf = (P) => 1 - P[2] / D;
  const proj = (P) => { const t = D / (D - P[2]); const wx = Lx + t * (P[0] - Lx), wy = Ly + t * (P[1] - Ly); return [baseRow - (wy - Wb) / cell, (wx - ux) / cell + cx0]; };
  const cellOf = (P) => { const [rf, cf] = proj(P); const r = Math.round(rf), c = Math.round(cf); return r < 0 || c < 0 || r >= R || c >= C ? -1 : r * C + c; };
  const e = edt(mask.map(v => v ? 0 : 1), R, C);                 // расстояние до фона (в клетках)
  // косой свет: тень шара на стене вытянута в 1/cos(угла падения) раз → допустимый радиус меньше
  const cosInc = (P) => { const [rf, cf] = proj(P); return D / Math.hypot(U(cf) - Lx, Wb + V(rf) - Ly, D); };
  const room = (P) => { const i = cellOf(P); return i < 0 || !mask[i] ? 0 : (e[i] - 0.15) * cell * sOf(P) * cosInc(P); };
  const hRows = maxRow - minRow + 1, hTot = hRows * cell;
  const spread = Math.min(0.17, Math.max(0.05, 0.6 * hTot * s0 / D));   // разброс глубины (доля пути лампа→стена)
  const sLo = s0 - spread, sHi = s0 + spread;
  // ── ЦИЛИНДР НАД ПОДСТАВКОЙ. Ось — на луче к центру слова на доле пути s0; радиус — чтобы через цилиндр
  //    прошёл луч каждого пикселя слова. Любая точка дерева = точка своего луча ВНУТРИ цилиндра:
  //    тень та же (точка на луче), а объект стоит вертикально над круглой подставкой при любом угле света.
  let iMinC = C, iMaxC = -1, iMinR = R, iMaxR = -1;
  for (let i = 0; i < R * C; i++) if (mask[i]) { const r = (i / C) | 0, c = i % C; if (c < iMinC) iMinC = c; if (c > iMaxC) iMaxC = c; if (r < iMinR) iMinR = r; if (r > iMaxR) iMaxR = r; }
  const uMid = (U(iMinC) + U(iMaxC)) / 2;
  const axis = W3((iMinR + iMaxR) / 2, (iMinC + iMaxC) / 2, s0), xc = axis[0], zc = axis[2];
  const Rb = (U(iMaxC) - U(iMinC)) / 2 * s0 + 8;                   // радиус подставки, мм
  const Rin = Rb - 4;                                                // ветки не ближе 4 мм к краю
  const ivCache = new Map();
  const interval = (r, c) => {                                       // s-отрезок луча (r, c) внутри цилиндра
    const key = r * C + c; let iv = ivCache.get(key); if (iv) return iv;
    const u = U(c), ax = Lx - xc, az = D - zc, bx = u - Lx, bz = -D;
    const A = bx * bx + bz * bz, B = 2 * (ax * bx + az * bz), Cq = ax * ax + az * az - Rin * Rin, disc = B * B - 4 * A * Cq;
    if (disc <= 0) iv = [s0, s0]; else { const q = Math.sqrt(disc); iv = [Math.max(0.08, (-B - q) / (2 * A)), Math.min(0.92, (-B + q) / (2 * A))]; }
    ivCache.set(key, iv); return iv;
  };
  const clampS = (r, c, sv) => { const [a, b] = interval(Math.round(r), Math.round(c)); return Math.min(b, Math.max(a, sv)); };
  const inCyl = (P) => Math.hypot(P[0] - xc, P[2] - zc) <= Rin;
  let comX = 0, nInk = 0;
  for (let i = 0; i < R * C; i++) if (mask[i]) { comX += i % C; nInk++; }
  comX /= Math.max(1, nInk);

  // ── узлы дерева ──
  const X = [], Y = [], Z = [], par = [], birth = [], kind = [], comp = [];
  const addNode = (P, parent, b, k) => { X.push(P[0]); Y.push(P[1]); Z.push(P[2]); par.push(parent); birth.push(b); kind.push(k); const i = cellOf(P); comp.push(i >= 0 && mask[i] ? lab[i] : -1); return X.length - 1; };
  const P3 = (i) => [X[i], Y[i], Z[i]];
  const step = Math.max(1.6, 1.5 * cell * s0);                    // шаг роста, мм

  // полилиния на стене → узлы в 3D с плавной глубиной (каждая точка — на луче своего пикселя)
  const walk = (cells, fromNode, s1, s2, b0, k, wobble) => {
    let last = fromNode, acc = 0;
    const n = cells.length, ph = rnd() * 6.28;
    for (let j = 1; j < n; j++) {
      acc += Math.hypot(((cells[j] / C) | 0) - ((cells[j - 1] / C) | 0), (cells[j] % C) - (cells[j - 1] % C)) * cell * s0;
      if (acc < step && j < n - 1) continue;
      acc = 0;
      const t = j / (n - 1), ease = t * t * (3 - 2 * t);
      let s = s1 + (s2 - s1) * ease + wobble * spread * 0.18 * Math.sin(ph + t * 5);
      // стебель над фоном — ближе к лампе: его тонкая тень там бледнее (темнота ≈ d / (лампа·(1−s)))
      let gap = 0; for (let q = -2; q <= 2; q++) { const jj = Math.min(n - 1, Math.max(0, j + q)); if (!mask[cells[jj]]) gap++; }
      if (gap) { const [ia, ib] = interval((cells[j] / C) | 0, cells[j] % C); s = ia + (ib - ia) * 0.12; }   // над фоном — у края цилиндра со стороны лампы
      s = clampS((cells[j] / C) | 0, cells[j] % C, s);
      last = addNode(W3((cells[j] / C) | 0, cells[j] % C, s), last, b0 + t, k);
    }
    return last;
  };
  // 1–2. КОРНЕВОЙ МОСТ И СТВОЛЫ.
  //   Каждая буква, стоящая на нижней линии (компонента касается линии), получает свой ствол, растущий
  //   из ОБЩЕЙ подставки-корня. Подставка и корни лежат ниже плоскости «лампа — низ надписи», поэтому
  //   их тень падает под слово (на стол) — а скульптура остаётся одним телом даже при пробеле между
  //   словами («بسم الله»). Висящие знаки (точки, огласовки) потом подвешиваются тонкими стеблями.
  const cArea = new Int32Array(ncomp + 1); for (let i = 0; i < R * C; i++) if (lab[i]) cArea[lab[i]]++;
  const compCx = new Float64Array(ncomp + 1); for (let i = 0; i < R * C; i++) if (lab[i]) compCx[lab[i]] += i % C;
  for (let k = 1; k <= ncomp; k++) compCx[k] /= Math.max(1, cArea[k]);
  const splitRow = Math.round(maxRow - st.split * hRows), bandRows = Math.max(2, Math.round(0.06 * hRows));
  const roots = [], hasTrunk = new Uint8Array(ncomp + 1);
  const compLow = new Int32Array(ncomp + 1); for (let i = 0; i < R * C; i++) if (lab[i]) compLow[lab[i]] = Math.max(compLow[lab[i]], (i / C) | 0);
  for (let k = 1; k <= ncomp; k++) {
    // свой ствол: буква на нижней линии, или крупная буква чуть выше неё (например, после «م» с хвостом)
    const onLine = isMain[k] && cArea[k] >= 12;
    const nearLine = cArea[k] >= 0.03 * nInk && compLow[k] >= maxRow - 0.3 * hRows;
    if (!onLine && !nearLine) continue;
    let bk = -1, bs = -1e9;
    for (let r = Math.max(0, compLow[k] - bandRows); r <= compLow[k]; r++) for (let c = 0; c < C; c++) {
      const i = r * C + c; if (lab[i] !== k) continue;
      const sc = e[i] * 2 - Math.abs(c - compCx[k]) * 0.1; if (sc > bs) { bs = sc; bk = i; }
    }
    if (bk < 0) continue;
    const djk = dijkstra(mask, e, R, C, bk);
    let split = bk, bestS = 1e30;
    const sRow = Math.round(compLow[k] - st.split * (compLow[k] - minRow));
    for (let i = 0; i < R * C; i++) {
      if (lab[i] !== k) continue; const r = (i / C) | 0; if (r > sRow + 2 || r < sRow - 6) continue;
      const sc = djk.dist[i] + Math.abs(i % C - compCx[k]) * 0.6 - e[i] * 3; if (sc < bestS) { bestS = sc; split = i; }
    }
    const sB = clampS((bk / C) | 0, bk % C, s0 + (rnd() - 0.5) * spread * 0.25);
    const rb = (bk / C) | 0, cb = bk % C;
    // корень — на подставке (нижняя линия); если буква выше, к ней идёт тонкая «ножка» вверх
    const hasLeg = rb < maxRow - 1, ivL = interval(maxRow, cb), sLeg = ivL[0] + (ivL[1] - ivL[0]) * 0.1;   // ножка — ближе к лампе: её нитка бледнее
    const rootN = addNode(W3(maxRow, cb, hasLeg ? sLeg : sB), -1, 0, 0);
    let top = rootN;
    if (hasLeg) { const leg = []; for (let r = maxRow; r >= rb; r--) leg.push(r * C + cb); top = walk(leg, rootN, sLeg, sLeg, 0, 0, 0); }
    if (split !== bk) walk(pathTo(djk.prev, split), top, sB, sB + (rnd() - 0.5) * spread * 0.4, 0, 0, st.wobble);
    roots.push(rootN); hasTrunk[k] = 1;
  }
  if (!roots.length) throw new Error('Пустая маска');
  // 3. ветви к буквам: каждая новая буква присоединяется к ближайшей уже «выросшей» через самый
  //    короткий промежуток фона (как минимальное остовное дерево) — между буквами только тонкие стебли
  const nodeMap = () => {        // ближайший узел дерева для каждой клетки маски (BFS по проекциям)
    const nm = new Int32Array(R * C).fill(-1), q = [];
    for (let i = 0; i < X.length; i++) { const ci = cellOf(P3(i)); if (ci >= 0 && nm[ci] < 0) { nm[ci] = i; q.push(ci); } }
    for (let h = 0; h < q.length; h++) { const v = q[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || nm[w] >= 0) continue; nm[w] = nm[v]; q.push(w); } }
    return nm;
  };
  {
    const done = Uint8Array.from(hasTrunk);                 // буквы со своим стволом уже соединены подставкой
    for (let guard = 0; guard < ncomp; guard++) {
      if (done.every((v, k) => k === 0 || v || !cArea[k])) break;
      // многоисточниковая Дейкстра от всех выросших букв
      const dist = new Float64Array(R * C).fill(1e30), prev = new Int32Array(R * C).fill(-1), h = new Heap();
      for (let i = 0; i < R * C; i++) if (lab[i] && done[lab[i]]) { dist[i] = 0; h.push(0, i); }
      let hit = -1;
      while (h.size) {
        const kv = h.topKey, v = h.pop(); if (kv > dist[v]) continue; if (lab[v] && !done[lab[v]]) { hit = v; break; }
        const vc = v % C;
        for (const o of [-C - 1, -C, -C + 1, -1, 1, C - 1, C, C + 1]) {
          const w = v + o, wc = w % C; if (w < 0 || w >= R * C || Math.abs(wc - vc) > 1) continue;
          const nd = dist[v] + (mask[w] ? 1 : 40) * (o === -C - 1 || o === -C + 1 || o === C - 1 || o === C + 1 ? 1.414 : 1);
          if (nd < dist[w]) { dist[w] = nd; prev[w] = v; h.push(nd, w); }
        }
      }
      if (hit < 0) break;
      const k = lab[hit]; done[k] = 1;
      const path = pathTo(prev, hit);
      const nm = nodeMap(), from = nm[path[0]];
      if (from < 0) continue;
      // заходим в новую букву поглубже: к её самому толстому месту
      let a = hit, be = -1; for (let i = 0; i < R * C; i++) if (lab[i] === k && e[i] > be) { be = e[i]; a = i; }
      const inner = dijkstra(mask, e, R, C, hit);
      const full = path.concat(pathTo(inner.prev, a).slice(1));
      const sFrom = sOf(P3(from)), sk = Math.min(sHi, Math.max(sLo, sFrom + (rnd() * 2 - 1) * spread * 0.6));
      walk(full, from, sFrom, sk, 1, 1, 0.5);
    }
  }
  // 4. аттракторы на лучах пикселей маски
  const ax = [], ay = [], az = [], acomp = [];
  const keep = Math.min(1, st.density * Math.max((700 + 500 * lush) / Math.max(1, nInk), 0.16 + 0.1 * lush));   // плотность аттракторов
  for (let i = 0; i < R * C; i++) {
    if (!mask[i] || rnd() > keep) continue;
    const rr = (i / C) | 0, cc = i % C;
    if (rr > maxRow - 0.16 * hRows && rnd() < 0.65) continue;            // у основания реже — ствол не прячется в клубке
    const [ia, ib] = interval(rr, cc);                                   // глубина — внутри цилиндра над подставкой
    const s = ia + (ib - ia) * (0.5 + 0.5 * (rnd() + rnd() - 1));
    const P = W3(rr, cc, s); ax.push(P[0]); ay.push(P[1]); az.push(P[2]); acomp.push(lab[i]);
  }
  // 5. Space Colonization
  const di = step * 9, dk = step * 1.6, di2 = di * di, dk2 = dk * dk;
  const HS = di, key = (x, y, z) => `${Math.floor(x / HS)},${Math.floor(y / HS)},${Math.floor(z / HS)}`;
  const hash = new Map();
  const hashAdd = (i) => { const k = key(X[i], Y[i], Z[i]); let a = hash.get(k); if (!a) hash.set(k, a = []); a.push(i); };
  for (let i = 0; i < X.length; i++) hashAdd(i);
  const alive = new Uint8Array(ax.length).fill(1);
  const nearest = (j) => {
    const x = ax[j], y = ay[j], z = az[j], gx = Math.floor(x / HS), gy = Math.floor(y / HS), gz = Math.floor(z / HS);
    let best = -1, bd = di2;
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) {
      const arr = hash.get(`${gx + a},${gy + b},${gz + c}`); if (!arr) continue;
      for (const i of arr) { if (comp[i] !== acomp[j]) continue; const d = (X[i] - x) ** 2 + (Y[i] - y) ** 2 + (Z[i] - z) ** 2; if (d < bd) { bd = d; best = i; } }
    }
    return [best, bd];
  };
  const firstSC = X.length;
  let iter = 0, round = 0;
  for (; iter < 220; iter++) {
    const acc = new Map();
    let any = false;
    for (let j = 0; j < ax.length; j++) {
      if (!alive[j]) continue;
      const [i, d2] = nearest(j); if (i < 0) continue;
      if (d2 < dk2) { alive[j] = 0; continue; }
      const d = Math.sqrt(d2); let v = acc.get(i); if (!v) acc.set(i, v = [0, 0, 0, 0]);
      v[0] += (ax[j] - X[i]) / d; v[1] += (ay[j] - Y[i]) / d; v[2] += (az[j] - Z[i]) / d; v[3]++;
    }
    const added = [];
    for (const [i, v] of acc) {
      const l = Math.hypot(v[0], v[1], v[2]); if (l < 1e-6) continue;
      // лёгкая тяга вверх и шум — живее
      const nx = v[0] / l + (rnd() - 0.5) * st.jitter, ny = v[1] / l + st.up + (rnd() - 0.5) * st.jitter, nz = v[2] / l + (rnd() - 0.5) * st.jitter, nl = Math.hypot(nx, ny, nz);   // рост вверх
      const P = [X[i] + step * nx / nl, Y[i] + step * ny / nl, Z[i] + step * nz / nl];
      const ci = cellOf(P); if (ci < 0 || !mask[ci] || lab[ci] !== comp[i]) continue;   // рост только внутри своей буквы
      if (!inCyl(P)) continue;                                        // крона — строго над подставкой
      added.push(addNode(P, i, 2 + Math.min(1, iter / 90), 2)); any = true;
    }
    for (const n of added) {
      hashAdd(n);
      for (let j = 0; j < ax.length; j++) if (alive[j] && (ax[j] - X[n]) ** 2 + (ay[j] - Y[n]) ** 2 + (az[j] - Z[n]) ** 2 < dk2) alive[j] = 0;
    }
    if (!any || iter % 30 === 29) {
      // рост встал (или пора проверить), но остались далёкие аттракторы → ветка к самому дальнему внутри буквы, и растём дальше
      if (round++ >= 14) { if (!any) break; else continue; }
      const prevC = new Int32Array(R * C).fill(-2), seedNode = new Int32Array(R * C).fill(-1), q = [];
      for (let i = 0; i < X.length; i++) { const ci = cellOf(P3(i)); if (ci >= 0 && mask[ci] && prevC[ci] === -2) { prevC[ci] = -1; seedNode[ci] = i; q.push(ci); } }
      const dCell = new Int32Array(R * C).fill(-1); for (const c0 of q) dCell[c0] = 0;
      for (let h = 0; h < q.length; h++) { const v = q[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || prevC[w] !== -2 || !mask[w]) continue; prevC[w] = v; dCell[w] = dCell[v] + 1; q.push(w); } }
      // самая далёкая от дерева клетка буквы (по пути внутри буквы)
      let far = -1, fd = 7;
      for (let i = 0; i < R * C; i++) if (mask[i] && dCell[i] > fd) { fd = dCell[i]; far = i; }
      if (far < 0) { if (!any) break; else continue; }
      const path = []; for (let v = far; v >= 0; v = prevC[v]) path.push(v);
      path.reverse();
      const from = seedNode[path[0]]; if (from < 0) break;
      walk(path, from, sOf(P3(from)), Math.min(sHi, Math.max(sLo, sOf(P3(from)) + (rnd() - 0.5) * spread)), 1.5, 1, 0.4);
      // оживляем аттракторы вдоль новой ветки — пусть она обрастёт
      for (let j = 0; j < ax.length; j++) if (!alive[j]) { const ci = cellOf([ax[j], ay[j], az[j]]); if (ci >= 0 && dCell[ci] > fd * 0.4) alive[j] = 1; }
      hash.clear(); for (let i = 0; i < X.length; i++) hashAdd(i);
    }
  }
  // толщина по да Винчи: от концов к стволу (α = 2,1), но не толще «запаса» буквы в проекции
  const rTip = Math.max(0.95, 0.9 * cell * s0 * 0.5), rStem = 0.6, rMin = 0.6;   // концы веток заметные, без «щетины»
  const radii = () => {
    const N = X.length, nChild = new Int32Array(N); for (let i = 0; i < N; i++) if (par[i] >= 0) nChild[par[i]]++;
    const rA = new Float64Array(N);
    for (let i = N - 1; i >= 0; i--) { if (!nChild[i]) rA[i] += rTip ** ALPHA; if (par[i] >= 0) rA[par[i]] += rA[i]; }
    const rad = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      let r = Math.pow(rA[i], 1 / ALPHA);
      const rm = room(P3(i));
      r = rm > 0 ? Math.min(r, rm * 0.97) : Math.min(r, rStem);
      rad[i] = Math.max(rMin, r);
    }
    return { nChild, rad };
  };
  // 5б. добор: края штрихов, которые ветки не накрыли, — короткие веточки от ближайшего узла своей буквы
  {
    const cov = new Uint8Array(R * C);
    const stamp = (P, rc) => { const [rf, cf] = proj(P); const rr = Math.round(rf), c0 = Math.round(cf); for (let a = -rc; a <= rc; a++) for (let b = -rc; b <= rc; b++) { if (a * a + b * b > rc * rc + 0.5) continue; const r = rr + a, c = c0 + b; if (r >= 0 && c >= 0 && r < R && c < C) cov[r * C + c] = 1; } };
    const r0 = radii().rad;                                      // покрытие — по настоящей толщине веток
    for (let i = 0; i < X.length; i++) {
      const P = P3(i), rc = r0[i] / (cell * sOf(P)); stamp(P, Math.max(0, Math.floor(rc)));
      const pi = par[i]; if (pi < 0) continue;
      const Q = P3(pi), Ls = Math.ceil(Math.hypot(X[i] - Q[0], Y[i] - Q[1], Z[i] - Q[2]) / (cell * s0)) + 1;
      for (let t = 1; t < Ls; t++) stamp([Q[0] + (P[0] - Q[0]) * t / Ls, Q[1] + (P[1] - Q[1]) * t / Ls, Q[2] + (P[2] - Q[2]) * t / Ls], Math.max(0, Math.floor(Math.min(r0[i], r0[pi]) / (cell * sOf(P)))));
    }
    const nm = new Int32Array(R * C).fill(-1), qn = [];          // ближайший узел — только по клеткам буквы
    for (let i = 0; i < X.length; i++) { const ci = cellOf(P3(i)); if (ci >= 0 && mask[ci] && nm[ci] < 0) { nm[ci] = i; qn.push(ci); } }
    for (let h = 0; h < qn.length; h++) { const v = qn[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || nm[w] >= 0 || !mask[w]) continue; nm[w] = nm[v]; qn.push(w); } }
    let added = 0;
    const order = []; for (let i = 0; i < R * C; i++) if (mask[i] && !cov[i]) order.push(i);
    for (let k = order.length - 1; k > 0; k--) { const j = (rnd() * (k + 1)) | 0; [order[k], order[j]] = [order[j], order[k]]; }
    for (const i of order) {
      if (cov[i] || added > 1600) continue;
      const r = (i / C) | 0, c = i % C, best = nm[i];
      if (best < 0 || comp[best] !== lab[i]) continue;
      const [rb, cb] = proj(P3(best)); if ((rb - r) ** 2 + (cb - c) ** 2 > 1100) continue;
      let clear = true; const Ls = Math.ceil(Math.hypot(rb - r, cb - c));
      for (let t = 1; t < Ls && clear; t++) { const rr = Math.round(rb + (r - rb) * t / Ls), cc = Math.round(cb + (c - cb) * t / Ls); if (!mask[rr * C + cc]) clear = false; }
      if (!clear) continue;                                           // веточка не должна резать фон
      const P = W3(r, c, clampS(r, c, sOf(P3(best)) + (rnd() - 0.5) * 0.01));
      const ni = addNode(P, best, 2.6 + rnd() * 0.4, 3); added++;
      // накрываем отрезок
      const [r0, c0] = proj(P3(best)); const L = Math.ceil(Math.hypot(r - r0, c - c0)) + 1;
      for (let t = 0; t <= L; t++) stamp([X[best] + (X[ni] - X[best]) * t / L, Y[best] + (Y[ni] - Y[best]) * t / L, Z[best] + (Z[ni] - Z[best]) * t / L], 1);
    }
  }
  const N = X.length;
  // 6. толщина по да Винчи (уже посчитана вместе с добором)
  const { nChild, rad } = radii();
  // 7. меш веток: усечённые конусы + шарики в узлах ветвления
  const wood = [], woodBirth = [];
  const tmax = 3;
  const pushBirth = (arr, from, b) => { for (let j = from; j < arr.length / 3; j++) woodBirth.push(b / tmax); };
  let vol = 0, area = 0, sGapSum = 0, nGap = 0;
  const gapW = [], gapBirth = [];
  for (let i = 0; i < N; i++) {
    const pi = par[i]; if (pi < 0) continue;
    const a = P3(pi), b = P3(i), from = wood.length / 3;
    // отрезок не толще, чем позволяет буква в его середине и на четвертях (иначе конус нависает над фоном)
    let cap = 1e9;
    for (const t of [0.25, 0.5, 0.75]) { const rm = room([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]); cap = Math.min(cap, rm > 0 ? rm : rStem); }
    cap = Math.max(rMin, cap);
    const ra = Math.min(rad[pi], cap), rb = Math.min(rad[i], cap);
    const overGap = room(a) <= 0 && room(b) <= 0;                 // стебель над фоном — отдельный слой тени
    if (overGap) {
      const g0 = gapW.length / 3; frustum(gapW, a, b, ra, rb, 5); for (let q = g0; q < gapW.length / 3; q++) gapBirth.push(birth[i] / tmax);
      sGapSum += sOf(a) + sOf(b); nGap += 2;
    } else frustum(wood, a, b, ra, rb, Math.max(ra, rb) > 2 ? 8 : Math.max(ra, rb) > 1.1 ? 6 : 5);
    pushBirth(wood, from, birth[i]);
    const h = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    vol += Math.PI * h * (rad[pi] ** 2 + rad[pi] * rad[i] + rad[i] ** 2) / 3; area += Math.PI * (rad[pi] + rad[i]) * h;
    if (nChild[i] > 1 || (nChild[i] === 0 && rad[i] > 1.1)) { const f2 = wood.length / 3; ball(wood, b, Math.min(rad[i], cap * 1.05)); pushBirth(wood, f2, birth[i]); }
  }
  // 8. лепестки: на концах веток, почти ребром к свету, на ножках вдоль луча
  const petals = [], petBirth = [], stalks = [], stalkBirth = [];
  const tips = [];
  for (let i = firstSC; i < N; i++) if (!nChild[i]) tips.push(i);
  if (!tips.length) for (let i = 0; i < N; i++) if (!nChild[i]) tips.push(i);
  const yMin = Math.min(...tips.map(i => Y[i])), yMax = Math.max(...tips.map(i => Y[i])) + 1e-6;
  const eAt = (i) => { const ci = cellOf(P3(i)); return ci >= 0 && mask[ci] ? Math.min(1, e[ci] / 4) : 0; };
  const tw = new Map(tips.map(i => [i, rnd() + 0.6 * (Y[i] - yMin) / (yMax - yMin) + 0.8 * eAt(i)]));   // по всей кроне, чаще в толстых местах букв   // по всей кроне, чуть чаще сверху
  tips.sort((i, j) => tw.get(j) - tw.get(i));
  const nPet = Math.round(st.petals + st.petalsLush * lush), th = 1.0;
  const L = [Lx, Ly, D];
  let tries = 0, placed = 0, attempt = 0;
  for (let k = 0; placed < nPet && tips.length && attempt < nPet * 30; k++, attempt++) {
    const t = tips[k % tips.length], T0 = P3(t);
    const rh = norm([T0[0] - L[0], T0[1] - L[1], T0[2] - L[2]]);
    // ножка вдоль луча (тень — точка): глубина 0,2–0,9 от длины ножки
    const depth = 0.2 + 0.7 * rnd(); let sl = (rnd() < 0.5 ? -1 : 1) * depth * st.stalk;            // глубина 0,2–0,9 длины ножки
    let B = [T0[0] + rh[0] * sl, T0[1] + rh[1] * sl, T0[2] + rh[2] * sl];
    if (!inCyl(B)) { sl = -sl; B = [T0[0] + rh[0] * sl, T0[1] + rh[1] * sl, T0[2] + rh[2] * sl]; if (!inCyl(B)) { sl = 0; B = T0; } }
    // нормаль лепестка под 70–85° к лучу → пластина почти ребром
    const w = perp(rh, rnd), phi = (70 + 15 * rnd()) * Math.PI / 180;
    const n = norm([Math.cos(phi) * rh[0] + Math.sin(phi) * w[0], Math.cos(phi) * rh[1] + Math.sin(phi) * w[1], Math.cos(phi) * rh[2] + Math.sin(phi) * w[2]]);
    const t1 = norm(cross(n, w)), t2 = norm(cross(n, t1)), beta = rnd() * Math.PI * 2;
    let a = [Math.cos(beta) * t1[0] + Math.sin(beta) * t2[0], Math.cos(beta) * t1[1] + Math.sin(beta) * t2[1], Math.cos(beta) * t1[2] + Math.sin(beta) * t2[2]];
    if (a[1] < -0.2) a = a.map(v => -v);                           // лепестки чаще смотрят вверх
    const b = norm(cross(n, a)), len = st.petalLen * (0.85 + 0.6 * rnd()) * Math.max(0.5, 1 - attempt / (nPet * 30) * 0.7), wid = len * (0.42 + 0.1 * rnd());
    const Cc = [B[0] + a[0] * len * 0.5, B[1] + a[1] * len * 0.5, B[2] + a[2] * len * 0.5];
    // тень лепестка целиком внутри буквы (с запасом в клетку): проверяем 9 точек контура
    let outside = 0;
    for (const [ta, tb] of [[0, 0], [0.25, 0.6], [0.25, -0.6], [0.5, 1], [0.5, -1], [0.75, 0.6], [0.75, -0.6], [1, 0], [0.5, 0]]) {
      const X0 = [B[0] + a[0] * len * ta + b[0] * wid * 0.5 * tb, B[1] + a[1] * len * ta + b[1] * wid * 0.5 * tb, B[2] + a[2] * len * ta + b[2] * wid * 0.5 * tb];
      const ci = cellOf(X0); if (ci < 0 || !mask[ci] || e[ci] < 1.2) { outside++; break; }
    }
    if (outside > 0) { if (tries < 8) { tries++; k--; } else tries = 0; continue; }   // тень лепестка вылезает за букву — другой поворот или другой кончик
    tries = 0; placed++;
    const s1 = stalks.length / 3; rod(stalks, T0, B, 0.6, 5); for (let j = s1; j < stalks.length / 3; j++) stalkBirth.push(1);
    const p1 = petals.length / 3;
    leaf(petals, a.map(v => v * len), b.map(v => v * wid), n.map(v => v * th), Cc);
    for (let j = p1; j < petals.length / 3; j++) petBirth.push(1);
  }
  // 9. ПОДСТАВКА-КОРЕНЬ: одна под всеми стволами; верх — плоскость «лампа — низ надписи»
  const topY = (z) => Ly + (1 - z / D) * (Wb - Ly) + 0.3;
  let rx0 = 1e9, rx1 = -1e9, rz0 = 1e9, rz1 = -1e9, bx0 = 1e9, bx1 = -1e9, bz0 = 1e9, bz1 = -1e9;
  for (const r of roots) { rx0 = Math.min(rx0, X[r]); rx1 = Math.max(rx1, X[r]); rz0 = Math.min(rz0, Z[r]); rz1 = Math.max(rz1, Z[r]); }
  for (let i = 0; i < N; i++) { bx0 = Math.min(bx0, X[i]); bx1 = Math.max(bx1, X[i]); bz0 = Math.min(bz0, Z[i]); bz1 = Math.max(bz1, Z[i]); }
  const ped = { cx: xc, cz: zc, rx: Rb + 6, rz: Rb + 6 };                // круглая подставка, ось дерева — её центр
  const PED_H = 8, plane = (z) => Ly + (1 - z / D) * (Wb - Ly);
  const tallTrunk = plane(zc) - PED_H > 22;                          // слово поднято — под кроной есть место для ствола
  const pedTop = tallTrunk ? () => PED_H : topY;
  ped.hMin = pedTop(ped.cz + ped.rz); ped.hMax = pedTop(ped.cz - ped.rz);
  const pedTris = []; pedestal(pedTris, ped, pedTop);
  const insidePed = (x, z) => ((x - ped.cx) / (ped.rx - 4)) ** 2 + ((z - ped.cz) / (ped.rz - 4)) ** 2 <= 1;
  const tube = (pts, r0, r1, b) => {           // гладкая трубка по точкам, радиус плавно r0 → r1
    for (let j = 1; j < pts.length; j++) {
      const t0 = (j - 1) / (pts.length - 1), t1 = j / (pts.length - 1), f = wood.length / 3;
      frustum(wood, pts[j - 1], pts[j], r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1, 10);
      if (j < pts.length - 1) ball(wood, pts[j], r0 + (r1 - r0) * t1);
      for (let q = f; q < wood.length / 3; q++) woodBirth.push(b);
    }
  };
  if (tallTrunk) {
    // ВЫСОКИЙ СТВОЛ. Всё ниже плоскости «лампа — низ слова» отбрасывает тень ПОД слово, поэтому здесь можно
    // ставить настоящий толстый ствол: от плоской подставки вверх до развилки, а от неё «руки» к стволам букв.
    const rr = roots.map(r => rad[r]);
    const rMain = Math.max(5, 1.15 * Math.pow(rr.reduce((a, v) => a + Math.pow(Math.max(v, 2.2), ALPHA), 0), 1 / ALPHA));   // да Винчи
    const yTop = plane(zc) - Math.max(rMain, 6);
    const lean = (rnd() - 0.5) * Math.min(Rb * 0.4, 25), ph = rnd() * 6.28;
    const trunk = [];
    for (let j = 0; j <= 10; j++) {              // изгиб как у бонсая, в пределах подставки
      const t = j / 10, sway = Math.sin(ph + t * 3.2) * lean * Math.sin(Math.PI * t);
      trunk.push([xc + sway * Math.cos(ph), PED_H - 2 + (yTop - PED_H + 2) * t, zc + sway * Math.sin(ph) * 0.6]);
    }
    tube(trunk, rMain * 1.25, rMain, 0);
    const crotch = trunk[trunk.length - 1];
    for (let q = 0; q < roots.length; q++) {     // руки к основаниям букв — чуть ниже плоскости света
      const r = roots[q], end = [X[r], plane(Z[r]) - Math.max(rr[q], 2.2) * 0.6, Z[r]];
      const mid = [(crotch[0] + end[0]) / 2, Math.min(plane((crotch[2] + end[2]) / 2) - Math.max(rr[q], 2.2) - 1, (crotch[1] + end[1]) / 2 + 6), (crotch[2] + end[2]) / 2];
      tube([crotch, mid, end], Math.max(rMain * 0.75, rr[q]), Math.max(rr[q], 2.2), 0.05);
    }
    for (let q = 0; q < 5; q++) {                // корни-лапы у основания ствола по подставке
      const a = (q / 5) * Math.PI * 2 + rnd() * 0.7, L = rMain * 2.2 + 10 * rnd();
      const x1 = xc + Math.cos(a) * L, z1 = zc + Math.sin(a) * L;
      if (insidePed(x1, z1)) tube([[xc, PED_H + rMain * 0.5, zc], [x1, PED_H + 0.6, z1]], rMain * 0.55, 1.2, 0);
    }
  } else {
    // корни по верху подставки: наполовину утоплены, выступают на ~0,4 r — тень остаётся у нижней линии
    const rootTube = (x0, z0, x1, z1, r0, r1, bend) => {
      const seg = 10; let px = x0, pz = z0, pr = r0;
      const nx = -(z1 - z0), nz = x1 - x0, nl = Math.hypot(nx, nz) || 1;
      for (let j = 1; j <= seg; j++) {
        const t = j / seg, b = Math.sin(Math.PI * t) * bend;
        const x = x0 + (x1 - x0) * t + nx / nl * b, z = z0 + (z1 - z0) * t + nz / nl * b, r = r0 + (r1 - r0) * t;
        if (!insidePed(x, z)) break;
        const f = wood.length / 3;
        frustum(wood, [px, topY(pz) - 0.55 * pr, pz], [x, topY(z) - 0.55 * r, z], pr, r, 6);
        for (let q = f; q < wood.length / 3; q++) woodBirth.push(0);
        px = x; pz = z; pr = r;
      }
    };
    const rs = [...roots].sort((a, b) => X[a] - X[b]);
    const rRoot = Math.min(3.2, 1.6 + 1.2 * lush);
    for (let j = 0; j + 1 < rs.length; j++) rootTube(X[rs[j]], Z[rs[j]], X[rs[j + 1]], Z[rs[j + 1]], rRoot, rRoot * 0.9, (rnd() - 0.5) * 18);
    for (const r of rs) {
      const nRoots = 3 + Math.round(2 * lush);
      for (let q = 0; q < nRoots; q++) {
        const a = (q / nRoots) * Math.PI * 2 + rnd() * 0.8, L = 14 + 16 * rnd();
        rootTube(X[r], Z[r], X[r] + Math.cos(a) * L, Z[r] + Math.sin(a) * L, rRoot * 0.9, 0.9, (rnd() - 0.5) * 8);
      }
    }
  }
  return {
    woodMain: new Float32Array(wood), wood: new Float32Array(wood.concat(gapW)), woodBirth: new Float32Array(woodBirth.concat(gapBirth)), gap: new Float32Array(gapW), sGap: nGap ? sGapSum / nGap : s0,
    petals: new Float32Array(petals), petBirth: new Float32Array(petBirth),
    stalks: new Float32Array(stalks), stalkBirth: new Float32Array(stalkBirth),
    ped: new Float32Array(pedTris), pedInfo: ped,
    stats: { trunks: roots.length, nodes: N, attractors: ax.length, reached: ax.length - alive.reduce((a, b) => a + b, 0), iter, petals: placed, vol, area, rTrunk: rad[roots[0]] },
  };
}

function norm(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }
function cross(u, v) { return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; }
function perp(d, rnd) { const r = [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5]; const k = r[0] * d[0] + r[1] * d[1] + r[2] * d[2]; return norm([r[0] - k * d[0], r[1] - k * d[1], r[2] - k * d[2]]); }
function tri(out, a, b, c) { out.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); }
/** Усечённый конус a(ra) → b(rb), замкнутый */
function frustum(out, a, b, ra, rb, n) {
  const d = norm([b[0] - a[0], b[1] - a[1], b[2] - a[2]]);
  const h = Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  const x = norm(cross(h, d)), y = cross(d, x);
  const A = [], B = [];
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2, cs = Math.cos(t), sn = Math.sin(t);
    A.push([a[0] + (x[0] * cs + y[0] * sn) * ra, a[1] + (x[1] * cs + y[1] * sn) * ra, a[2] + (x[2] * cs + y[2] * sn) * ra]);
    B.push([b[0] + (x[0] * cs + y[0] * sn) * rb, b[1] + (x[1] * cs + y[1] * sn) * rb, b[2] + (x[2] * cs + y[2] * sn) * rb]);
  }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; tri(out, A[i], A[j], B[j]); tri(out, A[i], B[j], B[i]); }
  for (let i = 1; i < n - 1; i++) { tri(out, B[0], B[i], B[i + 1]); tri(out, A[0], A[i + 1], A[i]); }
}
/** Низкополигональный шарик (октаэдр, разбитый один раз) */
const OCT = (() => {
  const v = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  const f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]];
  const out = [];
  const mid = (a, b) => norm([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]);
  for (const [i, j, k] of f) { const a = v[i], b = v[j], c = v[k], ab = mid(a, b), bc = mid(b, c), ca = mid(c, a); out.push([a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]); }
  return out;
})();
function ball(out, c, r) { for (const [a, b, d] of OCT) tri(out, [c[0] + a[0] * r, c[1] + a[1] * r, c[2] + a[2] * r], [c[0] + b[0] * r, c[1] + b[1] * r, c[2] + b[2] * r], [c[0] + d[0] * r, c[1] + d[1] * r, c[2] + d[2] * r]); }

export { Heap, dijkstra, pathTo, frustum, ball, norm, cross, perp };
