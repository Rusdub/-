/* Декоративное дерево / куст для теневой скульптуры — «СКЕЛЕТ СНАЧАЛА».
   Цель: предмет читается как дерево или куст и без тени, а тень от лампы складывается в слово.

   1. СКЕЛЕТ в «свободной зоне» — ниже плоскости «лампа — низ слова»: всё, что там стоит, бросает тень
      ПОД надпись (на стол), поэтому ствол может быть настоящим и толстым.
        • дерево: один ствол от подставки → развилка → 3–5 главных ветвей к буквам;
        • куст: 4–7 почти равных стеблей по L-системе
            аксиома [+F][++F][-F][--F], правило F → FF[+F][-F], угол 25–30° ± 8°, длина ×0,7 ± 12 %.
          Число итераций ограничено бюджетом узлов (4–5 итераций дали бы 1000+ узлов).
   2. ВНУТРИ БУКВ: каждая главная ветвь входит в букву снизу и идёт по её «хребту» (путь Дейкстры
      по середине штриха), затем Space Colonization — аттракторы ТОЛЬКО на лучах пикселей маски, в ещё
      не закрытых местах, рост со сдвигом вверх (0; 0,4; 0). Между буквами — только тонкие стебли.
      Всего на модель — не больше 120 узлов.
   3. ТОЛЩИНА по да Винчи: r_parent = (Σ r_child^2,1)^(1/2,1); кончики ≥ 0,4 мм, ствол — в 4–6 раз толще.
      В буквах ветка не толще, чем «позволяет» штрих в проекции (иначе тень вылезет за букву).
   4. ЛЕПЕСТКИ 80–120 шт., 8–12 мм, только на концевых сегментах внутри букв. Плоскость лепестка — под
      75–85° к лучу света (нормаль отклонена от луча на 5–15°): лепесток почти «лицом» к лампе, его тень —
      пятно, из таких пятен и складывается слово. Глубина вдоль луча — широкий разброс (тень от неё не
      меняется, меняется только размер пятна). Ставятся жадно: каждый следующий — туда, где тень слова
      ещё не закрыта, и только если его тень целиком внутри буквы. Сид фиксирован → результат повторяем.
   Единицы: мм. Мир: y вверх, стена z = 0, лампа (Lx, Ly, D). */
import { edt } from './grid.js';
import { leaf, rod, pedestal, LEAF_OUTLINE } from './parts.js';
import { dijkstra, pathTo, frustum, ball, norm, cross, perp } from './sctree.js';

const ALPHA = 2.1;
export const NODE_MAX = 100;
const R_TIP = 1.0, R_MIN = 0.5, R_STEM = 0.6;           // кончик (≥ 0,4 мм — печатается), минимум, стебель над фоном

export function growSculpture(ctx) {
  const { p, R, C, cell, mask, lab, ncomp, isMain, baseRow, maxRow, minRow, rnd } = ctx;
  const st = { form: 'tree', limbs: 4, crotch: 0.5, lean: 0.5, petals: 95, petalsLush: 25, petalLen: 10, stalk: 14, up: 0.4, jitter: 0.15, ...(ctx.S || {}) };
  const Lx = p.lampX, Ly = p.lampY, D = p.D, Wb = p.Wb, s0 = p.s0, lush = p.lush ?? 0.5;
  const cx0 = (C - 1) / 2, ux = p.wordX || 0;
  const U = (c) => (c - cx0) * cell + ux, V = (r) => (baseRow - r) * cell;
  const W3 = (r, c, s) => [Lx + s * (U(c) - Lx), Ly + s * (Wb + V(r) - Ly), D * (1 - s)];
  const sOf = (P) => 1 - P[2] / D;
  const proj = (P) => { const t = D / (D - P[2]); const wx = Lx + t * (P[0] - Lx), wy = Ly + t * (P[1] - Ly); return [baseRow - (wy - Wb) / cell, (wx - ux) / cell + cx0]; };
  const cellOf = (P) => { const [rf, cf] = proj(P); const r = Math.round(rf), c = Math.round(cf); return r < 0 || c < 0 || r >= R || c >= C ? -1 : r * C + c; };
  const e = edt(mask.map(v => v ? 0 : 1), R, C);
  const cosInc = (P) => { const [rf, cf] = proj(P); return D / Math.hypot(U(cf) - Lx, Wb + V(rf) - Ly, D); };
  const room = (P) => { const i = cellOf(P); return i < 0 || !mask[i] ? 0 : (e[i] - 0.15) * cell * sOf(P) * cosInc(P); };
  // запас поперёк ветки: полуширина буквы в проекции, перпендикулярно направлению ветки (для конусов
  // точнее, чем расстояние до любого края: вертикальный вход в букву снизу не превращается в «шейку»)
  const perpRoom = (P, Dir) => {
    const [rf, cf] = proj(P), [rf2, cf2] = proj([P[0] + Dir[0], P[1] + Dir[1], P[2] + Dir[2]]);
    let nr = -(cf2 - cf), nc = rf2 - rf; const nl = Math.hypot(nr, nc); if (nl < 1e-9) return room(P); nr /= nl; nc /= nl;
    const r0 = Math.round(rf), c0 = Math.round(cf); if (r0 < 0 || c0 < 0 || r0 >= R || c0 >= C || !mask[r0 * C + c0]) return 0;
    let w = 1e9;
    for (const sg of [1, -1]) { let k = 0; for (; k < 80; k += 0.5) { const r = Math.round(rf + sg * nr * k), c = Math.round(cf + sg * nc * k); if (r < 0 || c < 0 || r >= R || c >= C || !mask[r * C + c]) break; } w = Math.min(w, k); }
    return Math.max(0, w - 0.6) * cell * sOf(P) * cosInc(P);
  };
  const plane = (z) => Ly + (1 - z / D) * (Wb - Ly);                 // плоскость «лампа — низ слова»
  const below = (P, m = 0) => P[1] < plane(P[2]) - m;
  const hRows = maxRow - minRow + 1, hTot = hRows * cell;
  const spread = Math.min(0.17, Math.max(0.05, 0.6 * hTot * s0 / D));
  const sLo = s0 - spread, sHi = s0 + spread;
  // цилиндр над круглой подставкой: любая точка = точка своего луча внутри цилиндра
  let iMinC = C, iMaxC = -1, iMinR = R, iMaxR = -1, nInk = 0;
  for (let i = 0; i < R * C; i++) if (mask[i]) { nInk++; const r = (i / C) | 0, c = i % C; if (c < iMinC) iMinC = c; if (c > iMaxC) iMaxC = c; if (r < iMinR) iMinR = r; if (r > iMaxR) iMaxR = r; }
  if (!nInk) throw new Error('Пустая маска');
  const axis = W3((iMinR + iMaxR) / 2, (iMinC + iMaxC) / 2, s0), xc = axis[0], zc = axis[2];
  const Rb = (U(iMaxC) - U(iMinC)) / 2 * s0 + 8, Rin = Rb - 4;
  const ivCache = new Map();
  const interval = (r, c) => {
    const key = r * C + c; let iv = ivCache.get(key); if (iv) return iv;
    const u = U(c), ax = Lx - xc, az = D - zc, bx = u - Lx, bz = -D;
    const A = bx * bx + bz * bz, B = 2 * (ax * bx + az * bz), Cq = ax * ax + az * az - Rin * Rin, disc = B * B - 4 * A * Cq;
    if (disc <= 0) iv = [s0, s0]; else { const q = Math.sqrt(disc); iv = [Math.max(0.08, (-B - q) / (2 * A)), Math.min(0.92, (-B + q) / (2 * A))]; }
    ivCache.set(key, iv); return iv;
  };
  const clampS = (r, c, sv) => { const [a, b] = interval(Math.round(r), Math.round(c)); return Math.min(b, Math.max(a, sv)); };
  const inCyl = (P, m = 0) => Math.hypot(P[0] - xc, P[2] - zc) <= Rin - m;
  const toCyl = (P, m = 2) => { const dx = P[0] - xc, dz = P[2] - zc, d = Math.hypot(dx, dz), lim = Rin - m; return d <= lim ? P : [xc + dx * lim / d, P[1], zc + dz * lim / d]; };

  // ── граф узлов ──
  const X = [], Y = [], Z = [], par = [], birth = [], kind = [], comp = [];
  // kind: 0 — ствол/стебель (свободная зона), 1 — главная ветвь (свободная зона), 2 — хребет буквы, 3 — рост SC, 4 — стебель над фоном
  const addNode = (P, parent, b, k) => { X.push(P[0]); Y.push(P[1]); Z.push(P[2]); par.push(parent); birth.push(b); kind.push(k); const i = cellOf(P); comp.push(i >= 0 && mask[i] ? lab[i] : -1); return X.length - 1; };
  const P3 = (i) => [X[i], Y[i], Z[i]];
  const budget = () => NODE_MAX - X.length;

  // ── компоненты (буквы) ──
  const cArea = new Int32Array(ncomp + 1), compLow = new Int32Array(ncomp + 1), compCx = new Float64Array(ncomp + 1);
  for (let i = 0; i < R * C; i++) if (lab[i]) { const k = lab[i]; cArea[k]++; compCx[k] += i % C; compLow[k] = Math.max(compLow[k], (i / C) | 0); }
  for (let k = 1; k <= ncomp; k++) compCx[k] /= Math.max(1, cArea[k]);
  const bandRows = Math.max(2, Math.round(0.06 * hRows));
  const cands = [];
  for (let k = 1; k <= ncomp; k++) {
    const onLine = isMain[k] && cArea[k] >= 12, nearLine = cArea[k] >= 0.03 * nInk && compLow[k] >= maxRow - 0.3 * hRows;
    if (onLine || nearLine) cands.push(k);
  }
  if (!cands.length) { let bk = 1; for (let k = 1; k <= ncomp; k++) if (cArea[k] > cArea[bk]) bk = k; cands.push(bk); }
  // ширина основания буквы → сколько ветвей в неё может войти
  const bandCells = new Map();
  for (const k of cands) bandCells.set(k, []);
  const compTop = new Int32Array(ncomp + 1).fill(R); for (let i = 0; i < R * C; i++) if (lab[i]) compTop[lab[i]] = Math.min(compTop[lab[i]], (i / C) | 0);
  for (let i = 0; i < R * C; i++) { const k = lab[i]; if (!k || !bandCells.has(k)) continue; const r = (i / C) | 0; if (r >= compLow[k] - Math.max(bandRows, 0.3 * (compLow[k] - compTop[k]))) bandCells.get(k).push(i); }
  const capOf = (k) => { const cs = bandCells.get(k).map(i => i % C); const w = (Math.max(...cs) - Math.min(...cs) + 1) * cell; return Math.max(1, Math.floor(w / 28)); };
  const bush = st.form === 'bush';
  const want = bush ? Math.min(7, Math.max(4, cands.length)) : Math.min(5, Math.max(3, cands.length));
  const nIn = new Map(cands.map(k => [k, 1]));
  for (let extra = Math.max(0, want - cands.length), guard = 0; extra > 0 && guard < 40; guard++) {
    let best = -1, bv = 0;
    for (const k of cands) { const v = (capOf(k) - nIn.get(k)) * cArea[k] / nIn.get(k); if (capOf(k) > nIn.get(k) && v > bv) { bv = v; best = k; } }
    if (best < 0) break; nIn.set(best, nIn.get(best) + 1); extra--;
  }
  // точки входа: в нижней полосе буквы, по самым толстым местам, разнесены по ширине
  const entries = [];
  for (const k of cands) {
    const cells = bandCells.get(k).sort((a, b) => a % C - b % C), m = nIn.get(k);
    for (let g = 0; g < m; g++) {
      const a = Math.floor(g * cells.length / m), b = Math.max(a + 1, Math.floor((g + 1) * cells.length / m));
      let bi = cells[a], bs = -1e9;
      for (let j = a; j < b; j++) {
        const i = cells[j], c = i % C; let low = (i / C) | 0; while (low + 1 <= maxRow && lab[(low + 1) * C + c] === k) low++;
        if (low < ((i / C) | 0) + 0) continue;
        // вход — где буква стоит на нижней линии (нет «шейки» над фоном) и штрих толще
        const sc = Math.min(e[i], 5) * 1.5 - 3 * (maxRow - low) - 0.3 * (low - ((i / C) | 0));
        if (sc > bs) { bs = sc; bi = i; }
      }
      const r = (bi / C) | 0, c = bi % C;
      entries.push({ k, cellI: bi, r, c, s: clampS(r, c, s0 + (rnd() - 0.5) * spread * 0.5) });
    }
  }
  entries.sort((a, b) => a.c - b.c);
  const qRows = 3 + Math.ceil(9 / cell);                              // точка «до входа» — под нижней линией слова
  for (const en of entries) { en.Q = W3(baseRow + qRows, en.c, en.s); en.E = W3(en.r, en.c, en.s); }

  // ── 1. СКЕЛЕТ В СВОБОДНОЙ ЗОНЕ ──
  const PED_H = 8, H0 = plane(zc) - PED_H, tall = H0 > 24;
  const limbsN = bush ? want : Math.min(5, Math.max(Math.min(3, entries.length), Math.min(st.limbs, entries.length)));
  const groups = Array.from({ length: limbsN }, () => []);             // ветви по порядку слева направо
  entries.forEach((en, j) => groups[Math.min(limbsN - 1, Math.floor(j * limbsN / entries.length))].push(en));
  const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const underPlane = (P, m) => [P[0], Math.min(P[1], plane(P[2]) - m), P[2]];
  const roots = [];                                                    // узлы-основания на подставке
  let trunkTop = -1, lsys = { iters: 0, segs: 0 };
  // ветвь: от узла по кривой к точке «до входа», потом вверх в букву
  const toEntry = (from, en, b0) => {
    const A = P3(from), Q = en.Q, mid = underPlane(lerp(A, Q, 0.5), 5);
    mid[1] = Math.max(mid[1], A[1] + 0.25 * (Q[1] - A[1]));
    const a = addNode(toCyl(underPlane([mid[0] + (rnd() - 0.5) * 6, mid[1] + 3, mid[2] + (rnd() - 0.5) * 6], 5)), from, b0 + 0.3, 1);
    const q = addNode(Q, a, b0 + 0.6, 1);
    en.node = addNode(en.E, q, b0 + 0.9, 2);
  };
  if (tall && !bush) {
    // ДЕРЕВО: ствол с мягким изгибом → развилка → 3–5 главных ветвей (с развилками ниже плоскости света)
    const crY = PED_H + H0 * st.crotch, lean = (rnd() - 0.5) * Math.min(Rin * 0.35, 22) * st.lean * 2, ph = rnd() * 6.28;
    let prev = addNode([xc, PED_H - 1.5, zc], -1, 0, 0); roots.push(prev);
    for (let j = 1; j <= 4; j++) {
      const t = j / 4, sway = Math.sin(Math.PI * t * 0.9) * lean;
      prev = addNode(toCyl([xc + sway * Math.cos(ph), PED_H - 1.5 + (crY - PED_H + 1.5) * t, zc + sway * Math.sin(ph) * 0.6]), prev, t * 0.6, 0);
    }
    trunkTop = prev;
    for (const g of groups) {
      if (!g.length) continue;
      const mQ = g.reduce((a, en) => [a[0] + en.Q[0] / g.length, a[1] + en.Q[1] / g.length, a[2] + en.Q[2] / g.length], [0, 0, 0]);
      let from = trunkTop;
      if (g.length > 1) {                                              // развилка ветви — ниже плоскости света
        const F = toCyl(underPlane(lerp(P3(trunkTop), mQ, 0.55), 8));
        F[1] = Math.max(F[1], Y[trunkTop] + 4);
        from = addNode(F, trunkTop, 0.8, 1);
      }
      for (const en of g) toEntry(from, en, 1);
    }
  } else if (tall && bush) {
    // КУСТ: L-система. Веер стеблей раскрыт поперёк луча (на стене — по ширине слова).
    const hd = norm([xc - Lx, 0, zc - D]); let fan = [-hd[2], 0, hd[0]]; if (fan[0] < 0) fan = fan.map(v => -v);
    const n = groups.length, idx = n % 2 ? Array.from({ length: n }, (_, i) => i - (n - 1) / 2) : Array.from({ length: n }, (_, i) => { const h = n / 2; return i < h ? i - h : i - h + 1; });
    const maxI = Math.max(...idx.map(Math.abs));
    const delta = Math.min((27.5 + (rnd() - 0.5) * 16) * Math.PI / 180, 70 * Math.PI / 180 / Math.max(1, maxI));
    let iters = 1; while (n * Math.pow(4, iters + 1) <= 40) iters++;   // F → FF[+F][-F]: 4 отрезка на итерацию
    lsys = { iters, segs: 0 };
    const top = plane(zc) - 8, Lseg = (top - PED_H) / (2 + Math.pow(2, iters) * 0.9);
    const base = addNode([xc, PED_H - 1.5, zc], -1, 0, 0); roots.push(base);
    // поворот вектора d вокруг оси a на угол t
    const rot = (d, a, t) => { const c = Math.cos(t), s = Math.sin(t), k = a[0] * d[0] + a[1] * d[1] + a[2] * d[2], x = cross(a, d); return norm([d[0] * c + x[0] * s + a[0] * k * (1 - c), d[1] * c + x[1] * s + a[1] * k * (1 - c), d[2] * c + x[2] * s + a[2] * k * (1 - c)]); };
    const stemTips = [];
    for (let si = 0; si < n; si++) {
      const tips = [];
      // F на уровне lev: при lev < iters — FF[+F][-F] (длины ×0,7 ± 12 % на каждой итерации)
      const F = (lev, node, dir, len) => {
        if (lev === iters) {
          const P0 = P3(node); let P = [P0[0] + dir[0] * len, P0[1] + dir[1] * len, P0[2] + dir[2] * len];
          P = toCyl(underPlane(P, 6), 3);
          lsys.segs++; return addNode(P, node, 0.2 + 0.6 * (P[1] - PED_H) / Math.max(1, top - PED_H), 0);
        }
        const l2 = len * 0.7 * (1 + (rnd() - 0.5) * 0.24);
        let a = F(lev + 1, node, dir, l2); a = F(lev + 1, a, dir, l2);
        const ang = delta * (1 + (rnd() - 0.5) * 0.55), tw = (rnd() - 0.5) * 0.35;
        const dP = rot(rot(dir, hd, ang), [0, 1, 0], tw), dM = rot(rot(dir, hd, -ang), [0, 1, 0], -tw);
        const t1 = F(lev + 1, a, dP, l2 * 0.85), t2 = F(lev + 1, a, dM, l2 * 0.85);
        if (lev + 1 === iters) tips.push(t1, t2);
        return a;
      };
      const ang0 = idx[si] * delta * 0.55;                               // аксиома [+F][++F][-F][--F]…
      const dir0 = rot([0, 1, 0], hd, ang0);
      const l0 = Lseg * Math.pow(1 / 0.7, iters) * (1 + (rnd() - 0.5) * 0.24) * (1 - 0.08 * Math.abs(idx[si]) / Math.max(1, maxI));
      const end = F(0, base, dir0, l0);
      if (!tips.length) tips.push(end);
      stemTips.push(tips);
    }
    // каждый вход в букву — от ближайшего кончика своего стебля
    groups.forEach((g, gi) => {
      const tips = stemTips[gi];
      g.forEach((en, j) => {
        let bt = tips[j % tips.length], bd = 1e30;
        for (const t of tips) { const d = (X[t] - en.Q[0]) ** 2 + (Z[t] - en.Q[2]) ** 2; if (d < bd) { bd = d; bt = t; } }
        const q = addNode(en.Q, bt, 1.2, 1); en.node = addNode(en.E, q, 1.5, 2);
      });
    });
  } else {
    // слово низко над столом: свободной зоны почти нет — стебли растут прямо из подставки у основания букв
    for (const en of entries) {
      const rt = addNode(W3(maxRow, en.c, en.s), -1, 0, 0); roots.push(rt);
      en.node = addNode(en.E, rt, 0.6, 2);
    }
  }

  // ── 2. ХРЕБТЫ БУКВ: от входа — по середине штриха к дальнему верхнему краю своей части буквы ──
  const stepSp = Math.min(9, Math.max(5, hTot * s0 / 12));            // шаг узлов, мм
  const walk = (cells, fromNode, s1, s2, b0, k, minStep = stepSp) => {
    let last = fromNode, acc = 0; const n = cells.length, ph = rnd() * 6.28;
    for (let j = 1; j < n; j++) {
      acc += Math.hypot(((cells[j] / C) | 0) - ((cells[j - 1] / C) | 0), (cells[j] % C) - (cells[j - 1] % C)) * cell * s0;
      if (acc < minStep && j < n - 1) continue;
      if (budget() <= 0) break;
      acc = 0;
      const t = j / (n - 1), ease = t * t * (3 - 2 * t), r = (cells[j] / C) | 0, c = cells[j] % C;
      let s = s1 + (s2 - s1) * ease + spread * 0.12 * Math.sin(ph + t * 4);
      if (!mask[cells[j]]) { const [ia, ib] = interval(r, c); s = ia + (ib - ia) * 0.12; }   // над фоном — ближе к лампе: нитка бледнее
      last = addNode(W3(r, c, clampS(r, c, s)), last, b0 + t * 0.8, mask[cells[j]] ? k : 4);
    }
    return last;
  };
  {
    // разбиение каждой буквы между её входами (ближайший вход по пути внутри буквы)
    const own = new Int32Array(R * C).fill(-1), dq = new Float64Array(R * C).fill(1e30), q = [];
    entries.forEach((en, j) => { own[en.cellI] = j; dq[en.cellI] = 0; q.push(en.cellI); });
    for (let h = 0; h < q.length; h++) { const v = q[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || own[w] >= 0 || lab[w] !== lab[v]) continue; own[w] = own[v]; dq[w] = dq[v] + 1; q.push(w); } }
    entries.forEach((en, j) => {
      const dj = dijkstra(mask, e, R, C, en.cellI);
      let far = -1, fs = -1;
      for (let i = 0; i < R * C; i++) if (own[i] === j) { const sc = dq[i] + 0.6 * (en.r - ((i / C) | 0)) + 0.5 * e[i]; if (sc > fs) { fs = sc; far = i; } }
      if (far < 0 || far === en.cellI) return;
      const path = pathTo(dj.prev, far);
      en.spineEnd = walk(path, en.node, en.s, clampS((far / C) | 0, far % C, en.s + (rnd() - 0.5) * spread * 1.2), 2, 2);
    });
  }
  // висящие буквы и знаки (точки, огласовки) — тонкий стебель от ближайшей ветви + короткий хребет
  const nodeMap = () => {
    const nm = new Int32Array(R * C).fill(-1), qq = [];
    for (let i = 0; i < X.length; i++) { if (kind[i] < 2) continue; const ci = cellOf(P3(i)); if (ci >= 0 && nm[ci] < 0) { nm[ci] = i; qq.push(ci); } }
    for (let h = 0; h < qq.length; h++) { const v = qq[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || nm[w] >= 0) continue; nm[w] = nm[v]; qq.push(w); } }
    return nm;
  };
  {
    const done = new Uint8Array(ncomp + 1); for (const en of entries) done[en.k] = 1;
    for (let guard = 0; guard < ncomp && budget() > 2; guard++) {
      if (done.every((v, k) => k === 0 || v || !cArea[k])) break;
      const dist = new Float64Array(R * C).fill(1e30), prev = new Int32Array(R * C).fill(-1);
      const hq = []; for (let i = 0; i < R * C; i++) if (lab[i] && done[lab[i]]) { dist[i] = 0; hq.push(i); }
      // 0-1-подобный поиск: Дейкстра с маленькой кучей через сортированные корзины
      const buckets = new Map(); const pushB = (d, v) => { const b = Math.floor(d); let a = buckets.get(b); if (!a) buckets.set(b, a = []); a.push(v); };
      for (const v of hq) pushB(0, v);
      let hit = -1, cur = 0, maxB = 0;
      while (hit < 0) {
        let a = buckets.get(cur); while (!a && cur <= maxB) { cur++; a = buckets.get(cur); }
        if (!a) break; buckets.delete(cur);
        for (const v of a) {
          if (Math.floor(dist[v]) !== cur) continue;
          if (lab[v] && !done[lab[v]]) { hit = v; break; }
          const vc = v % C;
          for (const o of [-C - 1, -C, -C + 1, -1, 1, C - 1, C, C + 1]) {
            const w = v + o, wc = w % C; if (w < 0 || w >= R * C || Math.abs(wc - vc) > 1) continue;
            const nd = dist[v] + (mask[w] ? 1 : 40) * (o === -C - 1 || o === -C + 1 || o === C - 1 || o === C + 1 ? 1.414 : 1);
            if (nd < dist[w]) { dist[w] = nd; prev[w] = v; pushB(nd, w); if (nd > maxB) maxB = Math.floor(nd); }
          }
        }
      }
      if (hit < 0) break;
      const k = lab[hit]; done[k] = 1;
      const path = pathTo(prev, hit), nm = nodeMap(), from = nm[path[0]];
      if (from < 0) continue;
      let a = hit, be = -1; for (let i = 0; i < R * C; i++) if (lab[i] === k && e[i] > be) { be = e[i]; a = i; }
      const inner = dijkstra(mask, e, R, C, hit);
      const sF = sOf(P3(from));
      walk(path.concat(pathTo(inner.prev, a).slice(1)), from, sF, Math.min(sHi, Math.max(sLo, sF + (rnd() - 0.5) * spread)), 2.2, 2, stepSp * 0.8);
    }
  }

  // ── 2б. РУКИ: самая далёкая от ветвей часть буквы получает свою толстую ветвь (от ближайшего узла по
  //    пути внутри буквы), пока такие части есть и хватает бюджета (остаток — на SC)
  for (let round = 0; round < 12 && budget() > 24; round++) {
    const prevC = new Int32Array(R * C).fill(-2), seedN = new Int32Array(R * C).fill(-1), dC = new Int32Array(R * C).fill(-1), qq = [];
    for (let i = 0; i < X.length; i++) { if (kind[i] < 2) continue; const ci = cellOf(P3(i)); if (ci >= 0 && mask[ci] && prevC[ci] === -2) { prevC[ci] = -1; seedN[ci] = i; dC[ci] = 0; qq.push(ci); } }
    for (let h = 0; h < qq.length; h++) { const v = qq[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || prevC[w] !== -2 || !mask[w]) continue; prevC[w] = v; dC[w] = dC[v] + 1; seedN[w] = seedN[v]; qq.push(w); } }
    let far = -1, fd = Math.max(6, Math.round(20 / cell));              // дальше ~20 мм на стене
    for (let i = 0; i < R * C; i++) if (dC[i] > fd + 0.3 * e[i]) { fd = dC[i]; far = i; }
    if (far < 0) break;
    const path = []; for (let v = far; v >= 0; v = prevC[v]) path.push(v); path.reverse();
    // путь по середине штриха: от точки на дереве до дальней — Дейкстрой (дешевле в толстых местах)
    const dj = dijkstra(mask, e, R, C, path[0]), mid = pathTo(dj.prev, far);
    const from = seedN[far]; if (from < 0) break;
    const sF = sOf(P3(from));
    walk(mid.length > 1 ? mid : path, from, sF, clampS((far / C) | 0, far % C, sF + (rnd() - 0.5) * spread), 2.1, 2);
  }

  // ── 3. SPACE COLONIZATION внутри букв — на оставшийся бюджет узлов, только в незакрытых местах ──
  const cov = new Uint8Array(R * C);
  const stamp = (P, rc) => { const [rf, cf] = proj(P); const rr = Math.round(rf), c0 = Math.round(cf); for (let a = -rc; a <= rc; a++) for (let b = -rc; b <= rc; b++) { if (a * a + b * b > rc * rc + 0.5) continue; const r = rr + a, c = c0 + b; if (r >= 0 && c >= 0 && r < R && c < C) cov[r * C + c] = 1; } };
  const stampSeg = (A, B, ra, rb) => { const n = Math.ceil(Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]) / (cell * s0 * 0.7)) + 1; for (let t = 0; t <= n; t++) { const P = lerp(A, B, t / n); stamp(P, Math.max(0, Math.floor((ra + (rb - ra) * t / n) / (cell * sOf(P))))); } };
  const firstSC = X.length;
  let nAttr = 0, reached = 0, iter = 0;
  {
    // предварительная толщина хребтов — чтобы понять, что уже закрыто
    const rPre = (i) => Math.max(0.8, Math.min(room(P3(i)) * 0.85, kind[i] === 2 ? 5.4 * R_TIP : 1.5));
    for (let i = 0; i < X.length; i++) if (par[i] >= 0 && kind[i] >= 2) stampSeg(P3(par[i]), P3(i), rPre(par[i]), rPre(i));
    // расстояние до закрытого (в клетках, внутри маски)
    const dc = new Int32Array(R * C).fill(-1), qq = [];
    for (let i = 0; i < R * C; i++) if (cov[i] && mask[i]) { dc[i] = 0; qq.push(i); }
    for (let h = 0; h < qq.length; h++) { const v = qq[h], vc = v % C; for (const o of [-C, C, -1, 1]) { const w = v + o; if (w < 0 || w >= R * C || (o === -1 && vc === 0) || (o === 1 && vc === C - 1) || dc[w] >= 0 || !mask[w]) continue; dc[w] = dc[v] + 1; qq.push(w); } }
    const far = Math.max(2, Math.round(6 / (cell))), ax = [], ay = [], az = [], acomp = [];
    let cand = 0; for (let i = 0; i < R * C; i++) if (mask[i] && (dc[i] < 0 || dc[i] >= far) && e[i] >= 1) cand++;
    const keep = Math.min(1, 420 / Math.max(1, cand));
    for (let i = 0; i < R * C; i++) {
      if (!mask[i] || !(dc[i] < 0 || dc[i] >= far) || e[i] < 1 || rnd() > keep) continue;
      const rr = (i / C) | 0, cc = i % C, [ia, ib] = interval(rr, cc), s = ia + (ib - ia) * (0.5 + 0.45 * (rnd() + rnd() - 1));
      const P = W3(rr, cc, s); ax.push(P[0]); ay.push(P[1]); az.push(P[2]); acomp.push(lab[i]);
    }
    nAttr = ax.length;
    const step = stepSp * 0.85, di2 = (step * 7) ** 2, dk2 = (step * 1.4) ** 2;
    const alive = new Uint8Array(ax.length).fill(1);
    for (; iter < 60 && budget() > 0; iter++) {
      const acc = new Map();
      for (let j = 0; j < ax.length; j++) {
        if (!alive[j]) continue;
        let bi = -1, bd = di2;
        for (let i = 0; i < X.length; i++) { if (comp[i] !== acomp[j] || kind[i] < 2) continue; const d = (X[i] - ax[j]) ** 2 + (Y[i] - ay[j]) ** 2 + (Z[i] - az[j]) ** 2; if (d < bd) { bd = d; bi = i; } }
        if (bi < 0) continue;
        if (bd < dk2) { alive[j] = 0; reached++; continue; }
        const d = Math.sqrt(bd); let v = acc.get(bi); if (!v) acc.set(bi, v = [0, 0, 0, 0]);
        v[0] += (ax[j] - X[bi]) / d; v[1] += (ay[j] - Y[bi]) / d; v[2] += (az[j] - Z[bi]) / d; v[3]++;
      }
      if (!acc.size) break;
      // бюджет маленький — первыми растут узлы, к которым тянется больше аттракторов
      const order = [...acc.entries()].sort((a, b) => b[1][3] - a[1][3]);
      let grew = 0;
      for (const [i, v] of order) {
        if (budget() <= 0) break;
        const l = Math.hypot(v[0], v[1], v[2]); if (l < 1e-6) continue;
        const nx = v[0] / l + (rnd() - 0.5) * st.jitter, ny = v[1] / l + st.up + (rnd() - 0.5) * st.jitter, nz = v[2] / l + (rnd() - 0.5) * st.jitter, nl = Math.hypot(nx, ny, nz);
        const P = [X[i] + step * nx / nl, Y[i] + step * ny / nl, Z[i] + step * nz / nl];
        const ci = cellOf(P), cm = cellOf(lerp(P3(i), P, 0.5));
        if (ci < 0 || !mask[ci] || lab[ci] !== comp[i] || e[ci] < 0.8 || cm < 0 || !mask[cm] || !inCyl(P)) continue;
        const n = addNode(P, i, 2.4 + Math.min(0.5, iter / 40), 3); grew++;
        for (let j = 0; j < ax.length; j++) if (alive[j] && (ax[j] - X[n]) ** 2 + (ay[j] - Y[n]) ** 2 + (az[j] - Z[n]) ** 2 < dk2) { alive[j] = 0; reached++; }
      }
      if (!grew) break;
    }
  }
  const N = X.length;

  // ── 4. ТОЛЩИНА ПО ДА ВИНЧИ ──
  const nChild = new Int32Array(N), firstChild = new Int32Array(N).fill(-1); for (let i = 0; i < N; i++) if (par[i] >= 0) { nChild[par[i]]++; if (firstChild[par[i]] < 0) firstChild[par[i]] = i; }
  const capAt = (P) => { if (below(P, 0.4)) return 1e9; const rm = room(P); return rm > 0 ? rm * 0.97 : R_STEM; };
  const rMaxFree = 6 * R_TIP, rMinTrunk = 4 * R_TIP;
  // снизу вверх по графу (родитель всегда раньше ребёнка): r = (Σ r_child^2,1)^(1/2,1)
  const acc = new Float64Array(N), rad = new Float32Array(N);
  for (let i = N - 1; i >= 0; i--) {
    let r = nChild[i] ? Math.pow(acc[i], 1 / ALPHA) : R_TIP;
    const P = P3(i);
    // главная ветвь в букве — «мясистая»: почти на ширину штриха (её тень и есть буква), но тоньше ствола
    if (kind[i] === 2) r = Math.max(r, Math.min(0.93 * room(P), 0.9 * rMaxFree));
    if (kind[i] === 0 && !bush) r = Math.min(rMaxFree, Math.max(r, rMinTrunk));   // ствол — в 4–6 раз толще кончиков
    else if (kind[i] === 0) r = Math.min(r, 0.9 * rMaxFree);
    if (kind[i] === 1) r = Math.min(r, 0.85 * rMaxFree);
    let cp = capAt(P);
    if (kind[i] >= 2 && nChild[i] <= 1 && par[i] >= 0 && !below(P, 0.4)) {   // звено цепочки — по ширине поперёк ветки
      const Q = P3(par[i]); let pr = perpRoom(P, [P[0] - Q[0], P[1] - Q[1], P[2] - Q[2]]);
      if (nChild[i] === 1) { const ch = firstChild[i]; pr = Math.min(pr, perpRoom(P, [X[ch] - P[0], Y[ch] - P[1], Z[ch] - P[2]])); }
      cp = Math.max(cp, Math.min(pr * 0.97, cp * 2.5));
    }
    r = Math.max(R_MIN, Math.min(r, cp));
    rad[i] = r; if (par[i] >= 0) acc[par[i]] += r ** ALPHA;
  }
  if (!bush && roots.length) rad[roots[0]] = Math.min(rMaxFree, rad[roots[0]] * 1.12);   // лёгкое расширение у основания

  // ── 5. МЕШ: ствол / ветки / стебли над фоном ──
  const trunk = [], trunkBirth = [], wood = [], woodBirth = [], gapW = [], gapBirth = [];
  const tmax = 3;
  let volWood = 0, area = 0, sGapSum = 0, nGap = 0;
  const pushB = (arr, b, from, out) => { for (let j = from; j < arr.length / 3; j++) out.push(b / tmax); };
  for (let i = 0; i < N; i++) {
    const pi = par[i]; if (pi < 0) continue;
    const a = P3(pi), b = P3(i);
    const dir = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let cap = 1e9; for (const t of [0, 0.25, 0.5, 0.75, 1]) { const Pt = lerp(a, b, t), ce = capAt(Pt); cap = Math.min(cap, ce >= 1e9 ? ce : Math.max(ce, Math.min(perpRoom(Pt, dir) * 0.97, Math.max(ce, 0.6) * 2.5))); }
    if (below(a, 0.4) !== below(b, 0.4)) cap = Math.max(cap, 1.0);   // ножка от ствола к букве — прочнее
    cap = Math.max(R_MIN, cap);
    const ra = Math.min(rad[pi], cap), rb = Math.min(rad[i], cap);
    const free = below(a, 0.4) && below(b, 0.4), overGap = !free && room(a) <= 0 && room(b) <= 0 && !below(a) && !below(b);
    const sides = Math.max(ra, rb) > 2.2 ? 10 : Math.max(ra, rb) > 1.1 ? 7 : 5;
    const [arr, bArr] = free ? [trunk, trunkBirth] : overGap ? [gapW, gapBirth] : [wood, woodBirth];
    const f0 = arr.length / 3; frustum(arr, a, b, ra, rb, sides);
    if (nChild[i] !== 1 || free) ball(arr, b, rb);                       // гладкие сочленения
    pushB(arr, birth[i], f0, bArr);
    if (overGap) { sGapSum += sOf(a) + sOf(b); nGap += 2; }
    const h = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    volWood += Math.PI * h * (ra * ra + ra * rb + rb * rb) / 3; area += Math.PI * (ra + rb) * h;
    if (!free) stampSeg(a, b, ra, rb);
  }

  // ── 6. ЛЕПЕСТКИ: жадно закрываем тень слова ──
  cov.fill(0);
  for (let i = 0; i < N; i++) { const pi = par[i]; if (pi < 0) continue; const a = P3(pi), b = P3(i); if (below(a, 0.4) && below(b, 0.4)) continue; stampSeg(a, b, Math.min(rad[pi], capAt(a)), Math.min(rad[i], capAt(b))); }
  const anchors = [];
  for (let i = 0; i < N; i++) {
    if (nChild[i] || kind[i] < 2 || comp[i] < 0) continue;              // концевые сегменты внутри букв
    for (let j = i, hop = 0; hop < 2 && j >= 0 && par[j] >= 0 && kind[j] >= 2; hop++, j = par[j]) {
      const a = P3(par[j]), b = P3(j);
      for (const t of hop ? [0.5] : [0.35, 0.7, 1]) { const P = lerp(a, b, t), ci = cellOf(P); if (ci >= 0 && mask[ci]) anchors.push({ P, node: j, used: 0 }); }
    }
  }
  if (!anchors.length) for (let i = 0; i < N; i++) { const ci = cellOf(P3(i)); if (kind[i] >= 2 && ci >= 0 && mask[ci]) anchors.push({ P: P3(i), node: i, used: 0 }); }
  const nPet = Math.max(80, Math.min(120, Math.round(st.petals + st.petalsLush * lush)));
  const L = [Lx, Ly, D], th = 1.0;
  const OUT = LEAF_OUTLINE, INNER = [];
  for (let a = 1; a <= 5; a++) for (let b = -1; b <= 1; b++) INNER.push([a / 6 - 0.5, b * 0.28 * Math.sin(Math.PI * a / 6)]);
  const petals = [], petBirth = [], stalks = [], stalkBirth = [];
  let placed = 0, edgeOn = 0, volPet = 0;
  const depths = [];
  const edgeMode = (p.petalMode || 'edge') === 'edge';            // по умолчанию — крупные лепестки почти ребром к свету
  const makeCand = (an, edge, shrink = 1) => {
    const T0 = an.P, rh = norm([T0[0] - L[0], T0[1] - L[1], T0[2] - L[2]]);
    const depth = 0.2 + 0.7 * rnd(); let sl = (rnd() < 0.5 ? -1 : 1) * depth * st.stalk;
    let B = [T0[0] + rh[0] * sl, T0[1] + rh[1] * sl, T0[2] + rh[2] * sl];
    if (!inCyl(B)) { sl = -sl; B = [T0[0] + rh[0] * sl, T0[1] + rh[1] * sl, T0[2] + rh[2] * sl]; if (!inCyl(B)) { sl = 0; B = T0; } }
    const w = perp(rh, rnd), phi = (edge ? (edgeMode ? 75 + 10 * rnd() : 80 + 8 * rnd()) : 5 + 10 * rnd()) * Math.PI / 180;   // угол нормали к лучу: 75–85° — почти ребро
    const n = norm([Math.cos(phi) * rh[0] + Math.sin(phi) * w[0], Math.cos(phi) * rh[1] + Math.sin(phi) * w[1], Math.cos(phi) * rh[2] + Math.sin(phi) * w[2]]);
    const t1 = norm(cross(n, w)), t2 = norm(cross(n, t1)), beta = rnd() * Math.PI * 2;
    let a = [Math.cos(beta) * t1[0] + Math.sin(beta) * t2[0], Math.cos(beta) * t1[1] + Math.sin(beta) * t2[1], Math.cos(beta) * t1[2] + Math.sin(beta) * t2[2]];
    if (a[1] < -0.3) a = a.map(v => -v);                                 // лепестки чаще смотрят вверх
    const b = norm(cross(n, a)), len = (edge && edgeMode ? 12 + 4 * rnd() : 8 + 4 * rnd()) * st.petalLen / 10 * shrink, wid = len * (0.42 + 0.14 * rnd());
    const Cc = [B[0] + a[0] * len * 0.5, B[1] + a[1] * len * 0.5, B[2] + a[2] * len * 0.5];
    const at = (x, y) => [Cc[0] + a[0] * len * x + b[0] * wid * y, Cc[1] + a[1] * len * x + b[1] * wid * y, Cc[2] + a[2] * len * x + b[2] * wid * y];
    const poly = [];
    for (const [x, y] of OUT) { const Pp = at(x, y), ci = cellOf(Pp); if (ci < 0 || !mask[ci] || e[ci] < 0.6) return null; poly.push(proj(Pp)); }
    if (!inCyl(Cc, -4)) return null;
    let gain = 0; for (const [x, y] of INNER) { const ci = cellOf(at(x, y)); if (ci < 0 || !mask[ci]) return null; if (!cov[ci]) gain++; }
    for (const [rr, cc] of poly) { const ci = Math.round(rr) * C + Math.round(cc); if (!cov[ci]) gain += 0.4; }
    // площадь тени (в клетках) — крупные пятна выгоднее
    let ar = 0; for (let j = 0; j < poly.length; j++) { const [y1, x1] = poly[j], [y2, x2] = poly[(j + 1) % poly.length]; ar += x1 * y2 - x2 * y1; }
    ar = Math.abs(ar) / 2;
    return { T0, B, a, b, n, len, wid, Cc, poly, depth: sl, score: gain / (INNER.length + 0.4 * poly.length) * ar - an.used * 6 + rnd() * 0.5, edge };
  };
  const fillPoly = (poly) => {
    let r0 = R, r1 = 0, c0 = C, c1 = 0; for (const [r, c] of poly) { r0 = Math.min(r0, r); r1 = Math.max(r1, r); c0 = Math.min(c0, c); c1 = Math.max(c1, c); }
    for (let r = Math.max(0, Math.floor(r0)); r <= Math.min(R - 1, Math.ceil(r1)); r++) for (let c = Math.max(0, Math.floor(c0)); c <= Math.min(C - 1, Math.ceil(c1)); c++) {
      let ins = false; for (let j = 0, k = poly.length - 1; j < poly.length; k = j++) { const [yi, xi] = poly[j], [yk, xk] = poly[k]; if ((yi > r) !== (yk > r) && c < (xk - xi) * (r - yi) / (yk - yi) + xi) ins = !ins; }
      if (ins) cov[r * C + c] = 1;
    }
  };
  for (let guard = 0; placed < nPet && guard < nPet * 3; guard++) {
    let best = null, bestAn = null;
    for (const an of anchors) {
      if (an.used >= 4) continue;
      for (let k = 0; k < 3; k++) { const cd = makeCand(an, edgeMode); if (cd && (!best || cd.score > best.score)) { best = cd; bestAn = an; } }
    }
    if (!best) {                                                        // в тонких штрихах — лепесток ребром (тень — штрих)
      for (const an of anchors) { if (an.used >= 4) continue; for (let k = 0; k < 4; k++) { const cd = makeCand(an, true, edgeMode ? 0.65 : 1); if (cd && (!best || cd.score > best.score)) { best = cd; bestAn = an; } } }
      if (!best) break;
    }
    bestAn.used++; placed++; if (best.edge) edgeOn++;
    depths.push(best.depth);
    fillPoly(best.poly);
    const s1 = stalks.length / 3; if (best.depth) rod(stalks, best.T0, best.B, 0.6, 5); for (let j = s1; j < stalks.length / 3; j++) stalkBirth.push(2.8 / tmax);
    const p1 = petals.length / 3;
    leaf(petals, best.a.map(v => v * best.len), best.b.map(v => v * best.wid), best.n.map(v => v * th), best.Cc);
    for (let j = p1; j < petals.length / 3; j++) petBirth.push(1);
    volPet += best.len * best.wid * 0.62 * th;
  }

  // ── 7. ПОДСТАВКА ──
  const ped = { cx: xc, cz: zc, rx: Rb + 6, rz: Rb + 6 };
  const pedTop = tall ? () => PED_H : (z) => plane(z) + 0.3;
  ped.hMin = pedTop(ped.cz + ped.rz); ped.hMax = pedTop(ped.cz - ped.rz);
  const pedTris = []; pedestal(pedTris, ped, pedTop);
  let flareNodes = 0;
  if (tall) {
    // корневые лапы у основания — по подставке (каждая — 2 узла)
    const r0 = rad[roots[0]], nF = bush ? 4 : 5;
    for (let q = 0; q < nF && X.length + flareNodes + 2 <= NODE_MAX; q++) {
      const a = (q / nF) * Math.PI * 2 + rnd() * 0.7, Lf = r0 * 2.4 + 6 + 6 * rnd();
      const x1 = xc + Math.cos(a) * Lf, z1 = zc + Math.sin(a) * Lf;
      if (Math.hypot(x1 - ped.cx, z1 - ped.cz) > ped.rx - 4) continue;
      const f0 = trunk.length / 3; frustum(trunk, [xc, PED_H + r0 * 0.9, zc], [x1, PED_H + 0.5, z1], r0 * 0.6, 0.9, 7); ball(trunk, [x1, PED_H + 0.5, z1], 0.9);
      pushB(trunk, 0, f0, trunkBirth); flareNodes += 2;
    }
  }
  const sd = depths.length ? Math.sqrt(depths.reduce((a, v) => a + v * v, 0) / depths.length) : 0;
  return {
    trunk: new Float32Array(trunk), trunkBirth: new Float32Array(trunkBirth),
    woodMain: new Float32Array(trunk.concat(wood)), wood: new Float32Array(trunk.concat(wood, gapW)),
    woodBirth: new Float32Array(trunkBirth.concat(woodBirth, gapBirth)), trunkTris: trunk.length / 9,
    gap: new Float32Array(gapW), sGap: nGap ? sGapSum / nGap : s0,
    petals: new Float32Array(petals), petBirth: new Float32Array(petBirth),
    stalks: new Float32Array(stalks), stalkBirth: new Float32Array(stalkBirth),
    ped: new Float32Array(pedTris), pedInfo: ped,
    stats: {
      form: st.form, trunks: bush ? groups.length : 1, limbs: groups.filter(g => g.length).length, entries: entries.length,
      nodes: N + flareNodes, nodesSC: N - firstSC, attractors: nAttr, reached, iter, lsysIter: lsys.iters, lsysSegs: lsys.segs,
      petals: placed, edgeOn, petalMode: edgeMode ? 'edge' : 'face', depthSd: sd, vol: volWood + volPet, volWood, volPet, area,
      rTrunk: roots.length ? rad[trunkTop >= 0 ? trunkTop : roots[0]] : 0, rTip: R_TIP, tall,
    },
  };
}
