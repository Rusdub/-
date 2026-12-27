/* Цвета печати: что заправлено в сопла принтера и какая часть модели каким соплом печатается.
   Оттенки катушек — те же, что в приложении «Печать C5»: цвет из файла точно совпадает с цветом катушки,
   и части сами ложатся на нужные сопла. Близость цветов считается так же (Lab, яркость с половинным весом). */
export const SPOOLS = {
  white: ['белый', 0xF4F4F0], yellow: ['жёлтый', 0xF5D400], gold: ['золотой', 0xC9A227, 'metal'], orange: ['оранжевый', 0xF07800],
  red: ['красный', 0xD01F25], pink: ['розовый', 0xF26DA8], magenta: ['пурпурный', 0xD5208A], violet: ['фиолетовый', 0x7A3FB0],
  blue: ['синий', 0x1E4FB5], sky: ['голубой', 0x00A6D6], green: ['зелёный', 0x1F9B47], lime: ['салатовый', 0x8CC63F],
  brown: ['коричневый', 0x6B4226], beige: ['бежевый', 0xD9C3A0], grey: ['серый', 0x8A8D91], black: ['чёрный', 0x202020],
  copper: ['медный', 0xB87333, 'metal'], clear: ['прозрачный', 0xDDE6E8, 'clear'],
};
export const SLOTS0 = ['brown', 'green', 'gold', 'grey'];
const FILE = { white: 'belyi', yellow: 'zheltyi', gold: 'zolotoi', orange: 'oranzhevyi', red: 'krasnyi', pink: 'rozovyi', magenta: 'purpurnyi', violet: 'fioletovyi', blue: 'sinii', sky: 'goluboi', green: 'zelenyi', lime: 'salatovyi', brown: 'korichnevyi', beige: 'bezhevyi', grey: 'seryi', black: 'chernyi', copper: 'mednyi', clear: 'prozrachnyi' };
export const spoolName = (id) => SPOOLS[id]?.[0] || '—';
export const spoolFile = (id) => FILE[id] || 'model';
export const spoolKind = (id) => SPOOLS[id]?.[2] || '';
export const spoolHex = (id) => '#' + (SPOOLS[id]?.[1] ?? 0x8A8D91).toString(16).padStart(6, '0').toUpperCase();
export const spoolRgb = (id) => { const c = SPOOLS[id]?.[1] ?? 0x8A8D91; return [c >> 16 & 255, c >> 8 & 255, c & 255]; };
/** что стоит в соплах: 4 места, null — пусто; мусор из памяти телефона не ломает приложение */
export function cleanSlots(s) { const a = Array.isArray(s) ? s.slice(0, 4).map(v => SPOOLS[v] ? v : null) : []; while (a.length < 4) a.push(null); return a.some(Boolean) ? a : [...SLOTS0]; }

const LAB = {};
const lab = (id) => LAB[id] ||= (() => {
  const v = spoolRgb(id).map(c => { const u = c / 255; return u <= 0.04045 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4; }), f = (t) => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
  const X = f((0.4124 * v[0] + 0.3576 * v[1] + 0.1805 * v[2]) / 0.95047), Y = f(0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]), Z = f((0.0193 * v[0] + 0.1192 * v[1] + 0.9505 * v[2]) / 1.08883);
  return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)];
})();
export const dE = (a, b) => { const p = lab(a), q = lab(b); return Math.hypot((p[0] - q[0]) * 0.5, p[1] - q[1], p[2] - q[2]); };

/* ───── Темы: какие цвета у вещи бывают в природе (по порядку: первый — самый естественный) ─────
   how — где второй цвет листьев: top — освещённая верхушка, dots — ягоды и цветы, patch — пятна осени. */
const WOOD = ['brown', 'black', 'copper', 'grey'], BASE = ['black', 'brown', 'grey', 'white', 'beige', 'copper', 'gold', 'blue'];
const PLANT = [
  { id: 'summer', name: 'Лето', how: 'top', tipName: 'Верхушка', wood: WOOD, leaf: ['green', 'lime'], tip: ['lime', 'yellow', 'gold'] },
  { id: 'berry', name: 'С ягодами', how: 'dots', tipName: 'Ягоды', wood: WOOD, leaf: ['green', 'lime'], tip: ['red', 'orange', 'magenta', 'violet'] },
  { id: 'bloom', name: 'В цвету', how: 'dots', tipName: 'Цветы', wood: WOOD, leaf: ['green', 'lime'], tip: ['pink', 'white', 'magenta', 'violet'] },
  { id: 'autumn', name: 'Осень', how: 'patch', tipName: 'Багрянец', wood: WOOD, leaf: ['gold', 'yellow', 'orange', 'copper'], tip: ['red', 'orange', 'copper', 'green', 'lime'] },
  { id: 'maple', name: 'Клён', how: 'patch', tipName: 'Золото', wood: WOOD, leaf: ['red', 'orange', 'magenta'], tip: ['gold', 'yellow', 'orange'] },
  { id: 'sakura', name: 'Сакура', how: 'patch', tipName: 'Лепестки', wood: WOOD, leaf: ['pink'], tip: ['white', 'magenta', 'red'] },
  { id: 'birch', name: 'Берёза', how: 'top', tipName: 'Верхушка', wood: ['white', 'beige'], leaf: ['green', 'lime'], tip: ['yellow', 'gold', 'lime'] },
  { id: 'birch2', name: 'Берёза осенью', how: 'patch', tipName: 'Багрянец', wood: ['white', 'beige'], leaf: ['yellow', 'gold'], tip: ['orange', 'red', 'copper'] },
  { id: 'winter', name: 'Зимняя рябина', how: 'dots', tipName: 'Ягоды', wood: WOOD, leaf: ['white'], tip: ['red', 'orange', 'magenta'] },
  { id: 'frost', name: 'Иней', how: 'top', tipName: 'Верхушка', wood: ['black', 'grey', 'brown', 'blue'], leaf: ['white'], tip: ['sky', 'blue', 'grey'] },
  { id: 'wisteria', name: 'Глициния', how: 'patch', tipName: 'Соцветия', wood: WOOD, leaf: ['violet', 'magenta'], tip: ['pink', 'white', 'sky'] },
  { id: 'moon', name: 'Лунная ночь', how: 'top', tipName: 'Верхушка', wood: ['black', 'blue', 'grey'], leaf: ['sky', 'blue'], tip: ['white', 'grey', 'gold'] },
  { id: 'metal', name: 'Медь и золото', how: 'top', tipName: 'Верхушка', wood: ['black', 'brown', 'copper'], leaf: ['copper', 'gold'], tip: ['gold', 'copper', 'white'] },
];
/* Цветущие: какими бывают лепестки (по порядку) и стебли. Сердцевина берёт цвет, который в этом слое и так печатается: лишних смен сопла нет */
const GREENS = ['green', 'lime'], FLOWER = {
  sakura: { wood: [...WOOD, ...GREENS], pet: ['pink', 'white', 'magenta', 'red', 'gold', 'yellow', 'orange', 'violet'], core: ['yellow', 'gold', 'white', 'red', 'brown'] },
  magnolia: { wood: [...WOOD, ...GREENS], pet: ['white', 'pink', 'magenta', 'violet', 'beige', 'yellow', 'gold', 'red', 'orange'], core: ['yellow', 'gold', 'pink', 'green', 'brown'] },
  rose: { wood: ['green', 'lime', 'brown', 'black'], pet: ['red', 'pink', 'white', 'magenta', 'yellow', 'orange', 'gold', 'violet', 'sky'], core: ['red', 'pink', 'yellow', 'gold', 'white'] },
  tulip: { wood: ['green', 'lime', 'brown', 'black'], pet: ['red', 'yellow', 'orange', 'pink', 'violet', 'magenta', 'white', 'gold'], core: ['black', 'yellow', 'gold', 'green'] },
  jasmine: { wood: ['green', 'lime', 'brown', 'black'], pet: ['white', 'yellow', 'beige', 'gold', 'pink', 'sky', 'orange', 'red'], core: ['yellow', 'gold', 'orange', 'green', 'brown'] },
};
/* Цельные вещи: тело, кайма (верх и низ или гребень) и подставка */
const SOLID = {
  coral: [{ name: 'Коралл', body: ['red', 'orange', 'pink', 'magenta'], trim: ['white', 'pink', 'yellow'], base: ['beige', 'white', 'sky', 'black'] }],
  roots: [{ name: 'Корни', body: ['brown', 'copper', 'black'], trim: ['green', 'lime', 'gold'], base: BASE }],
  stone: [{ name: 'Камень и мох', body: ['grey', 'black', 'beige', 'white'], trim: ['green', 'lime', 'gold'], base: ['black', 'brown', 'grey'] }],
  wave: [{ name: 'Волна', body: ['blue', 'sky', 'green'], trim: ['white', 'sky'], base: ['black', 'blue', 'brown'] }],
  ribbon: [{ name: 'Шёлк', body: ['red', 'magenta', 'violet', 'pink', 'gold', 'blue'], trim: ['gold', 'white', 'yellow'], base: BASE }],
  vase: [{ name: 'Фарфор', body: ['white', 'beige', 'sky'], trim: ['gold', 'blue', 'copper', 'red', 'black'] }, { name: 'Терракота', body: ['copper', 'brown', 'orange'], trim: ['black', 'gold', 'white'] }],
  lamp: [{ name: 'Абажур', body: ['white', 'beige', 'yellow'], trim: ['gold', 'copper', 'brown', 'black'] }],
  sphere: [{ name: 'Золотой шар', body: ['gold', 'copper', 'white'], trim: ['black', 'brown', 'red'] }, { name: 'Жемчужина', body: ['white', 'beige'], trim: ['gold', 'copper', 'sky'] }],
  lantern: [{ name: 'Кованый фонарь', body: ['black', 'brown', 'grey'], trim: ['gold', 'copper', 'red'] }, { name: 'Медный фонарь', body: ['copper', 'gold'], trim: ['black', 'brown'] }],
};
export const isPlant = (style) => !SOLID[style];

/* ───── Подбор: перебираем все раскладки частей по соплам и берём самую естественную ───── */
const near = (id, list, step) => { let m = 1e9; for (let i = 0; i < list.length; i++) m = Math.min(m, dE(id, list[i]) + i * step); return m; };
/** Варианты раскраски от самого естественного: [{ name, how, slot: {роль: номер сопла}, cost }] */
export function palettes(style, slots) {
  const on = [0, 1, 2, 3].filter(i => slots[i]), solid = on.filter(i => spoolKind(slots[i]) !== 'clear'), dark = solid.length ? solid : on;   // прозрачный пропускает свет — тени от него не будет
  const c = (i) => slots[i], out = [], n = on.length;
  const left = (...u) => 7 * (n - new Set(u.filter(x => x >= 0)).size);        // стоит цвет — пусть работает
  const D = slots.map(a => slots.map(b => a && b ? dE(a, b) : 0)), fit = (list, step) => slots.map(id => id ? near(id, list, step) : 0);
  if (FLOWER[style]) {
    const t = FLOWER[style], nb = fit(BASE, 2.5), nw = fit(t.wood, 4), nl = fit(GREENS, 4), np = fit(t.pet, 2.5), ne = fit(t.core, 3);
    for (const p of dark) {
      let best = null; for (const w of dark) for (const l of dark) for (const e of new Set([p, w, l])) for (const b of on) {
        const q = 1.3 * nw[w] + 1.7 * nl[l] + 1.5 * np[p] + 0.35 * ne[e] + (e === p ? 7 : 0) + 0.4 * nb[b] + left(w, l, p, b) + (p === l ? 45 : Math.max(0, 24 - D[p][l])) + (p === w ? 18 : 0) + (b === p ? 6 : 0);
        if (!best || q < best.cost) best = { id: 'pet_' + c(p), name: `Лепестки: ${spoolName(c(p))}`, how: 'bloom', tipName: 'Лепестки', slot: { wood: w, leaf: l, tip: p, tip2: e, base: b, sup: w }, cost: q };
      }
      if (best) out.push(best);
    }
  } else if (isPlant(style)) {
    const nb = fit(BASE, 2.5);
    for (const t of PLANT) {
      const nw = fit(t.wood, 4), nl = fit(t.leaf, 4), na = fit(t.tip, 3), ne = fit([...t.tip, 'white', 'red', 'yellow', 'pink', 'gold'], 2); let best = null;
      for (const w of dark) for (const l of dark) for (const a of dark) for (const e of [-1, ...dark]) for (const b of on) {
        if (e >= 0 && (e === w || e === l || e === a) || t.how === 'dots' && a === l) continue;   // ягоды без своего цвета — не ягоды
        const q = 1.3 * nw[w] + 1.7 * nl[l] + 0.4 * nb[b] + left(w, l, a, e, b) + (e >= 0 ? 3 + 0.25 * ne[e] : 0) + (w === l ? 40 : Math.max(0, 22 - D[w][l]))
          + (a === l ? 14 : 0.8 * na[a] + Math.max(0, 14 - D[a][l]) + (a === w ? 16 : 0)) + (b === w ? 2 : b === l || b === a || b === e ? 7 : 0);   // нет подходящего второго цвета — крона одного цвета
        if (!best || q < best.cost) best = { id: t.id, name: t.name, how: t.how, tipName: t.id === 'autumn' && ['green', 'lime'].includes(c(a)) ? 'Зелень' : t.tipName, slot: { wood: w, leaf: l, tip: a, tip2: e, base: b, sup: w }, cost: q };
      }
      if (best) out.push(best);
    }
  } else {
    for (const t of SOLID[style]) {
      let best = null;
      for (const w of dark) for (const a of dark) for (const b of t.base ? on : [w]) {
        const q = 1.5 * near(c(w), t.body, 4) + (t.base ? 0.5 * near(c(b), t.base, 2.5) : 0) + (a === w ? 14 : 0.8 * near(c(a), t.trim, 3) + Math.max(0, 14 - D[a][w])) + (t.base && b === w ? 4 : 0);
        if (!best || q < best.cost) best = { id: t.name, name: t.name, how: style, slot: { body: w, trim: a, base: b, wood: w, leaf: a, tip: a, tip2: -1, sup: w }, cost: q };
      }
      if (best) out.push(best);
    }
  }
  out.sort((a, b) => a.cost - b.cost);
  const seen = new Set(), keep = out.filter(p => { const k = JSON.stringify([p.slot.tip === p.slot.leaf ? '' : p.how, p.slot]); if (seen.has(k) || p.cost > out[0].cost + 32) return false; seen.add(k); return true; });
  return keep.slice(0, 6);
}

/* ───── Модель → части по цветам ───── */
const rngOf = (s) => { let a = (s ^ 0x9E3779B9) >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const cat = (arrs) => { let n = 0; for (const a of arrs) n += a.length; const o = new Float32Array(n); let k = 0; for (const a of arrs) { o.set(a, k); k += a.length; } return o; };

/** Каждый лист целиком — одного цвета: 0 основной, 1 второй, 2 третий */
function leafGroups(d, lens, how, two, three, seed) {
  const n = lens.length / 2, G = new Uint8Array(n), C = new Float32Array(n * 3), A = new Float32Array(n), Y = new Float32Array(n * 2), S = d.leaves; if (!n || !two && !three) return G;
  let k = 0, all = 0, y0 = 1e9, y1 = -1e9;
  for (let i = 0; i < n; i++) {
    const m = lens[2 * i] * 9, c = [0, 0, 0]; let a = 0, lo = 1e9, hi = -1e9;
    for (let j = k; j < k + m; j += 9) { for (let q = 0; q < 9; q++) c[q % 3] += S[j + q]; for (let q = 1; q < 9; q += 3) { lo = Math.min(lo, S[j + q]); hi = Math.max(hi, S[j + q]); } const ux = S[j + 3] - S[j], uy = S[j + 4] - S[j + 1], uz = S[j + 5] - S[j + 2], vx = S[j + 6] - S[j], vy = S[j + 7] - S[j + 1], vz = S[j + 8] - S[j + 2]; a += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx); }
    for (let q = 0; q < 3; q++) C[3 * i + q] = c[q] / (m / 3); Y[2 * i] = lo; Y[2 * i + 1] = hi; A[i] = a; all += a; k += m; y0 = Math.min(y0, C[3 * i + 1]); y1 = Math.max(y1, C[3 * i + 1]);
  }
  const rnd = rngOf(seed), H = Math.max(1, y1 - y0), ids = Array.from({ length: n }, (_, i) => i), far = (i, r, g) => ids.every(j => G[j] !== g || Math.hypot(C[3 * i] - C[3 * j], C[3 * i + 1] - C[3 * j + 1], C[3 * i + 2] - C[3 * j + 2]) > r);
  const take = (order, share, g) => { let s = 0; for (const i of order) { if (s >= share * all) break; if (G[i]) continue; G[i] = g; s += A[i]; } };
  // ягоды и цветы: небольшие листья гроздьями на нескольких высотах — смена сопла с башней стоит около 20 с, а слоёв с третьим цветом так почти вдвое меньше
  const dots = (share, g, gap) => {
    const bin = H / 60, has = new Uint8Array(62), luck = ids.map(() => rnd()); let s = 0;
    while (s < share * all) {
      let best = -1, bq = 1e9;
      for (const i of ids) { if (G[i] || !far(i, gap, g)) continue; let add = 0; for (let l = Math.max(0, Math.floor((Y[2 * i] - y0) / bin)), e = Math.min(61, Math.floor((Y[2 * i + 1] - y0) / bin)); l <= e; l++) add += has[l] ? 0 : 1; const q = luck[i] + 0.6 * A[i] / (all / n) + 0.3 * add; if (q < bq) { bq = q; best = i; } }
      if (best < 0) break;
      G[best] = g; s += A[best]; for (let l = Math.max(0, Math.floor((Y[2 * best] - y0) / bin)), e = Math.min(61, Math.floor((Y[2 * best + 1] - y0) / bin)); l <= e; l++) has[l] = 1;
    }
  };
  const ph = [rnd() * 9, rnd() * 9, rnd() * 9], w = 5.5 / H, wave = (i) => 0.5 * Math.sin(C[3 * i] * w + ph[0]) + 1.7 * Math.sin(C[3 * i + 1] * w * 1.3 + ph[1]) + 0.5 * Math.sin(C[3 * i + 2] * w + ph[2]);   // пятна — полосами по высоте
  const by = (f) => ids.map(i => [f(i), i]).sort((a, b) => b[0] - a[0]).map(q => q[1]);
  if (!two) { /* второго цвета нет — вся крона одного цвета */ } else if (how === 'dots') dots(0.14, 1, H * 0.05);
  else if (how === 'patch') take(by(i => wave(i) + 0.5 * rnd()), 0.34, 1);
  else take(by(i => (C[3 * i + 1] - y0) / H + 0.12 * rnd()), 0.3, 1);                               // верхушка, куда падает солнце
  if (three) dots(0.1, 2, H * 0.06);
  return G;
}
/** Части модели с соплами: [{ role, name, slot, soup, idx?, birth?, tri?, thin? }]; tri — свой номер сопла у каждого треугольника */
export function paintParts(d, pal, seed = 1) {
  const s = pal.slot, out = [], add = (role, name, slot, soup, birth, more) => { if (soup && soup.length) out.push({ role, name, slot, soup, birth, ...more }); };
  const bt = d.birth || {}, B = (a, m) => a && a.length === m / 3 ? a : new Float32Array(m / 3);
  // листья: каждый целиком одного цвета, вместе со своей жилкой (lens — сколько треугольников у листа и у жилки)
  const crown = (lens, twigs) => {
    const G = leafGroups(d, lens, pal.how, s.tip !== s.leaf, s.tip2 >= 0, seed), bag = [0, 1, 2].map(() => [[], []]), lb = B(bt.leaves, d.leaves.length), tb = B(bt.twigs, twigs.length); let a = 0, b = 0;
    for (let i = 0; i < G.length; i++) { const p = lens[2 * i] * 9, r = lens[2 * i + 1] * 9, g = bag[G[i]]; g[0].push(d.leaves.subarray(a, a + p), twigs.subarray(b, b + r)); g[1].push(lb.subarray(a / 3, (a + p) / 3), tb.subarray(b / 3, (b + r) / 3)); a += p; b += r; }
    [['leaf', 'Листья', s.leaf], ['tip', pal.tipName || 'Верхушка', s.tip], ['tip2', 'Цветы', s.tip2]].forEach(([r, nm, sl], i) => add(r, nm, sl, cat(bag[i][0]), cat(bag[i][1]), { thin: true }));
  };
  // цельная сетка: где второй цвет — решает правило для треугольника
  const solid = (name, main, trim, rule) => {
    const n = d.idx.length / 3, P = d.pos, tri = new Uint8Array(n).fill(main); let any = false;
    if (rule && trim !== main) for (let i = 0; i < n; i++) if (rule(d.idx[3 * i] * 3, d.idx[3 * i + 1] * 3, d.idx[3 * i + 2] * 3, P)) { tri[i] = trim; any = true; }
    add('body', name, main, P, bt.body, { idx: d.idx, tri: any ? tri : null, trim, thin: !!d.carve });
  };
  // цветы: лепестки, сердцевина, а чашелистики — зелёные, с листьями
  const bloom = () => {
    const K = d.leafKind, bag = [0, 1, 2].map(() => [[], []]), lb = B(bt.leaves, d.leaves.length), tb = B(bt.twigs, d.twigs.length), put = (g, S, A, a, n) => { if (n) { bag[g][0].push(S.subarray(a, a + n)); bag[g][1].push(A.subarray(a / 3, (a + n) / 3)); } }; let a = 0, b = 0;
    for (let i = 0; i < K.length; i++) { const p = d.leafLens[2 * i] * 9, q = d.leafLens[2 * i + 1] * 9; put(K[i], d.leaves, lb, a, p); put(0, d.twigs, tb, b, q); a += p; b += q; }
    [['leaf', 'Листья', s.leaf], ['tip', 'Лепестки', s.tip], ['core', 'Сердцевины', s.tip2 >= 0 ? s.tip2 : s.tip]].forEach(([r, nm, sl], i) => add(r, nm, sl, cat(bag[i][0]), cat(bag[i][1]), { thin: true }));
  };
  if (d.sc) { add('wood', FLOWER[d.styleId] && s.wood === s.leaf ? 'Стебли' : 'Ствол и ветви', s.wood, d.pos, bt.body); if (d.leafKind?.some?.(k => k)) bloom(); else crown(d.leafLens, d.twigs); }
  else if (isPlant(d.styleId)) {
    const b = d.bird, n = d.metrics.nLeaves, per = n ? d.leaves.length / 9 / n : 0;
    solid('Ветви', s.wood, s.tip2 >= 0 ? s.tip2 : s.tip === s.wood ? s.leaf : s.tip, b && ((i, j, k, P) => {   // птица на ветке — своего цвета
      const q = [0, 1, 2].map(m => (P[i + m] + P[j + m] + P[k + m]) / 3 - b.c[m]), t = q[0] * b.dir[0] + q[1] * b.dir[1] + q[2] * b.dir[2], r2 = q[0] ** 2 + q[1] ** 2 + q[2] ** 2 - t * t; return Math.abs(t) < b.L && r2 < b.R * b.R;
    }));
    add('twigs', 'Стебли', s.wood, d.twigs, bt.twigs);
    if (per && Number.isInteger(per)) crown(new Uint32Array(2 * n).map((_, i) => i % 2 ? 0 : per), new Float32Array(0)); else add('leaf', 'Листья', s.leaf, d.leaves, bt.leaves, { thin: true });
  } else {
    let y0 = 1e9, y1 = -1e9; for (let i = 1; i < d.pos.length; i += 3) { y0 = Math.min(y0, d.pos[i]); y1 = Math.max(y1, d.pos[i]); }
    const mid = (a, b, c, P) => ((P[a + 1] + P[b + 1] + P[c + 1]) / 3 - y0) / (y1 - y0);
    const up = (a, b, c, P) => { const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], ny = uz * vx - ux * vz; return ny / (Math.hypot(uy * vz - uz * vy, ny, ux * vy - uy * vx) || 1); };
    solid(TEXT[d.styleId] || 'Тело', s.body, s.trim, d.carve ? (a, b, c, P) => { const y = mid(a, b, c, P); return y > 0.95 || y < 0.05 && Math.abs(up(a, b, c, P)) < 0.7; }      // ободок сверху и снизу; дно не красим — его не видно
      : d.styleId === 'stone' || d.styleId === 'roots' ? (a, b, c, P) => up(a, b, c, P) > 0.72 && mid(a, b, c, P) < 0.75                      // мох лежит сверху
        : (a, b, c, P) => mid(a, b, c, P) > 0.8);                                                                                              // пена на гребне, светлые кончики
    add('twigs', 'Стебли', s.body, d.twigs, bt.twigs); add('leaf', 'Листья', s.trim, d.leaves, bt.leaves, { thin: true });
  }
  add('base', 'Подставка', s.base, d.ped);
  add('sup', 'Опоры (снять)', s.sup, d.sup);
  return out;
}
const TEXT = { coral: 'Коралл', roots: 'Корни', stone: 'Камень', wave: 'Волна', ribbon: 'Лента', vase: 'Ваза', lamp: 'Абажур', sphere: 'Шар', lantern: 'Фонарь' };
/** Выбор раскраски: своя (id) или самая подходящая; среди почти равных решает случай (tone), чтобы модели были разными */
export function choose(style, slots, id, tone = 0) {
  const list = palettes(style, slots), near = list.filter(p => p.cost <= list[0].cost + 8), auto = near[tone % near.length];
  return { list, auto, pal: list.find(p => p.id === id) || auto };
}
