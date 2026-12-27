/* КОМПОЗИЦИЯ. Одна платформа понятной формы — овал, квадрат или треугольник. У стены растение, чья тень — слово; у другого края
   уличный фонарь; между ними ОДНА сцена со смыслом слова, каждый раз новая (story.js), и не больше одной вещи-символа.
   Ничего лишнего: пустое место вокруг сцены нужно, чтобы её было видно.
   – отбор: сначала считаются девять скелетов сцены (без сеток, миллисекунды), в дело идёт лучший;
   – свет: луч к слову свободен — всё, что стоит на платформе, ниже его, поэтому тени фигур не заходят на буквы;
   – место: сцена крупная, но не задевает стволы, ветви и фонарь;
   – печать: один кусок без поддержек. Внутри платформы — гнездо батарейки и канал для провода.
   Координаты и миллиметры — как в сцене. */
import { FIGURES, toolkit, cone, mix, up } from './figures.js';
import { printCheck, pieces } from './printcheck.js';
import { rngOf } from './evolve.js';
import { tell, thing, isThing } from './story.js';
import { FRAMES } from './plots.js';
import { lantern } from './lantern.js';
import { PLATE, outlineOf, inset, depth, edge, hull, LAYERS } from './plate.js';
import { BATTERY } from './battery.js';
export { feetOf } from './feet.js';
export { BATTERY };
const { min, max, hypot, sin, cos, atan2, PI, floor, ceil, sqrt, abs } = Math, TAU = 2 * PI, DEG = PI / 180;

export const soup = (m) => { const g = m.getMesh(), n = g.numProp, T = g.triVerts, V = g.vertProperties, o = new Float32Array(T.length * 3); for (let i = 0, k = 0; i < T.length; i++) { const v = T[i] * n; o[k++] = V[v]; o[k++] = V[v + 1]; o[k++] = V[v + 2]; } return o; };
/** та же сетка с номерами вершин — для точного сращивания (solid.js) */
export const mesh = (m) => { const g = m.getMesh(), n = g.numProp, V = g.vertProperties; let P = V; if (n > 3) { P = new Float32Array(V.length / n * 3); for (let i = 0, k = 0; i < V.length; i += n) { P[k++] = V[i]; P[k++] = V[i + 1]; P[k++] = V[i + 2]; } } return { P, tri: g.triVerts }; };
/** чем фигура опирается вниз под точкой (x, z): верх ближайшего тела ниже y */
function floorAt(soups, x, z, y, b) {
  for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const ax = S[j] - x, az = S[j + 2] - z, bx = S[j + 3] - x, bz = S[j + 5] - z, cx = S[j + 6] - x, cz = S[j + 8] - z; if (min(ax, bx, cx) > 0 || max(ax, bx, cx) < 0 || min(az, bz, cz) > 0 || max(az, bz, cz) < 0) continue;
    const d = (bx - ax) * (cz - az) - (bz - az) * (cx - ax); if (abs(d) < 1e-9) continue; const u = (bx * cz - bz * cx) / d, v = (cx * az - cz * ax) / d, w = 1 - u - v; if (u < 0 || v < 0 || w < 0) continue; const h = u * S[j + 1] + v * S[j + 4] + w * S[j + 7]; if (h < y && h > b) b = h;
  } return b;
}
/** ближайшая точка тела, из которой наклонная опора дойдёт до (x, y, z) не положе 45°; y0 — что стоит прямо под ней */
function nearBelow(soups, x, y, z, y0) {
  let b = [x, y0, z], L = (y - y0) * 0.86;
  for (const S of soups) for (let j = 0; j < S.length; j += 3) { const dv = y - S[j + 1]; if (dv < 1.2 || dv > L) continue; const dh = hypot(S[j] - x, S[j + 2] - z); if (dh > dv * 0.95) continue; const l = hypot(dv, dh); if (l < L) { L = l; b = [S[j], S[j + 1], S[j + 2]]; } }
  return b;
}
/** рост вещей рядом с человеком (взрослый — 92) */
const TALL = { palm: 98, cypress: 92, mosque: 98, kaaba: 62, church: 98, castle: 92, lighthouse: 98, house: 66, yurt: 56, mount: 78, tree: 84, apple: 84, bush: 26, grass: 15, stone: 17, bloomlet: 16, rose: 44, roseBig: 50, tulip: 36, lily: 36, jasmine: 44, sunflower: 76, daisy: 28, poppy: 32, lotus: 18, moon: 60, star: 56, sunrise: 54, ship: 62, gull: 24, shell: 24, books: 20, rehal: 34, crown: 28, sword: 74, heart: 42, candle: 34, gem: 30, cup: 44, dove: 22, bird: 18, swallow: 24, swan: 34, owl: 32, eagle: 42, falcon: 36 };
/** c: { g — расстановка (geometry), shape, L: {x, y, z} — светодиод, Wb, Hw — низ и высота слова на стене, soil — где стоят стволы, bed, low — нижняя огибающая растения,
    lamp: {seed, finial}, side — с какой стороны смотрит зритель: 1 или -1 }; topics — смыслы слова, seed — зерно, turn — номер предложения, pure — без людей и животных */
export function compose(M, c, topics, seed, turn = 0, pure = false) {
  const { Manifold } = M, R = rngOf(seed * 13 + 5), L = c.L, D = L.z, top = PLATE.h, K = toolkit(M, 1.7), { add, box } = K, Y = (m) => m.rotate([-90, 0, 0]);
  K.coarse = toolkit(M, 1.7, 1.35); const bare = !topics.length, known = topics.filter(t => FRAMES[t]), list = known.length ? known : ['garden'], topic = list[turn % list.length], next = list[(turn + 1) % list.length], F = FRAMES[topic], P0 = outlineOf(c.shape, c.g), P1 = inset(P0, PLATE.inset + 2.4);
  // ── платформа: основание, верх, знак по бокам, гнездо батарейки
  const lay = (Q) => add(...Q.slice(1).map(([y, d], i) => Manifold.hull([...inset(P0, Q[i][1]).map(([x, z]) => [x, Q[i][0], z]), ...inset(P0, d).map(([x, z]) => [x, y, z])])));
  const { w: bw, d: bd, h: bh } = BATTERY, fits = (a, b, z) => [[a, b], [-a, b], [a, -b], [-a, -b]].every(([x, q]) => depth(P0, L.x + x / 2, z + q / 2) > 3.2), seat = (a, b) => { let z = D + PLATE.end - 3.2 - b / 2; while (z > D - 80 && !fits(a, b, z)) z -= 0.5; return z; };
  let Bw = bw, Bd = bd, Bz = seat(bw, bd); if (Bz + Bd / 2 < D + 3) { Bw = bd; Bd = bw; Bz = seat(bd, bw); }      // у острого угла батарейка лежит вдоль
  const front = edge(P0, L.x, D, 0, 1).p[1], roofY = min(bh + (min(Bw, Bd) - 14) / 2, 19), cut = roofY - bh, win = front - (Bz + Bd / 2) + 3;
  const cav = add(box(Bw, bh + 3, Bd).translate([L.x, -3, Bz]), Manifold.hull([box(Bw, 0.02, Bd).translate([L.x, bh - 0.02, Bz]), box(Bw - 2 * cut, 0.02, Bd - 2 * cut).translate([L.x, roofY, Bz])]), Manifold.hull([box(14, 5.4, win).translate([L.x, 2.6, front + 1.5 - win / 2]), box(2.4, 0.1, win).translate([L.x, 14, front + 1.5 - win / 2])]), Y(Manifold.cylinder(60, 2.4, 2.4, 20)).translate([L.x, 5, D]));
  const base = lay(LAYERS.base), slab = lay(LAYERS.top), zc = P0.reduce((a, q) => [min(a[0], q[1]), max(a[1], q[1])], [1e9, -1e9]).reduce((a, b) => a + b) / 2, sign = [];
  for (const s of [1, -1]) { const e = edge(P0, L.x, zc, s, 0); if (e) sign.push(emblem(K, F.sign).rotate([0, atan2(-e.n[1], e.n[0]) / DEG, 0]).translate([e.p[0], 8.9, e.p[1]])); }
  // ── фонарь смотрит на середину слова
  const wx = c.g.wordX || 0, far = hypot(L.x - wx, D), yaw = atan2(D, wx - L.x) / DEG, tilt = atan2(c.Wb + c.Hw * 0.5 - L.y, far) / DEG, lamp = lantern(M, { h: L.y, from: top - 0.4, tilt, seed: c.lamp?.seed || 1, finial: c.lamp?.finial });
  // ── свет: над платформой столько места, чтобы тень фигур осталась ниже слова
  const roof = (z) => min(L.y - 1.5, L.y + (c.Wb - 5 - L.y) * (D - z) / D) - top, rx = c.low, low = (x, z) => { if (!rx) return 1e9; const i = floor((x - rx.x0) / rx.h), j = floor((z - rx.z0) / rx.h); return i < 0 || j < 0 || i >= rx.nx || j >= rx.nz ? 1e9 : rx.y[j * rx.nx + i] - top; };
  const free = min(roof(D * 0.3), roof(D * 0.8)), soil = c.soil.length ? c.soil : [[wx, D * 0.3]], placed = [], figs = [];
  /** группа тел стоит на платформе: контур следа внутри, не задевает стволы, фонарь, ветви и соседей */
  const foot = (parts) => {
    const pts = [], V = []; for (const p of parts) {
      const g = p.m.getMesh(), v = g.vertProperties, n = g.numProp, t = g.triVerts, N = v.length / n, s1 = max(1, floor(N / 2000)), s2 = max(1, floor(N / 700)), at = (i) => [v[i * n], v[i * n + 1], v[i * n + 2]];
      for (let i = 0; i < N; i++) { if (i % s1 === 0) pts.push([v[i * n], v[i * n + 2]]); if (i % s2 === 0) V.push(at(i)); }
      if (N < 6000) for (let j = 0; j < t.length; j += 3) { const a = at(t[j]), b = at(t[j + 1]), d = at(t[j + 2]), l = max(hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), hypot(b[0] - d[0], b[1] - d[1], b[2] - d[2]), hypot(d[0] - a[0], d[1] - a[1], d[2] - a[2])); if (l < 5) continue; const k = min(14, ceil(l / 4)); for (let q = 0; q <= k; q++) for (let w = 0; w <= k - q; w++) { const e = k - q - w; V.push([0, 1, 2].map(i => (a[i] * q + b[i] * w + d[i] * e) / k)); } }      // крупные грани — с точками внутри
    }
    const H = hull(pts); return { H, V, r: max(...H.map(q => hypot(...q))), top: V.reduce((m, q) => max(m, q[1]), 0) }; };
  const turnBy = (H, a, x, z) => { const ca = cos(a), sa = sin(a); return H.map(([u, v]) => [x + u * ca + v * sa, z - u * sa + v * ca]); };
  const gapTo = (A, B) => { let g = -1e9; for (const [P, Q] of [[A, B], [B, A]]) for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n], ux = b[0] - a[0], uz = b[1] - a[1], l = hypot(ux, uz) || 1; let m = 1e9; for (const q of Q) m = min(m, -(ux * (q[1] - a[1]) - uz * (q[0] - a[0])) / l); g = max(g, m); } return g; };
  const post = Array.from({ length: 8 }, (_, i) => [L.x + (lamp.r + 1.5) * cos(-i * PI / 4), D + (lamp.r + 1.5) * sin(-i * PI / 4)]), ring = hull(post);
  const good = (f, a, x, z, gap) => {
    const H = turnBy(f.H, a, x, z); let d = 1e9; for (const [u, v] of H) d = min(d, depth(P1, u, v)); if (d < 0.4) return -1; for (const s of soil) if (depth(H, s[0], s[1]) > -3.4) return -1; if (gapTo(H, ring) < 1) return -1;
    let g = 30; for (const p of placed) { g = min(g, gapTo(H, p.H)); if (g < gap) return -1; }
    const ca = cos(a), sa = sin(a); for (const [u, y, v] of f.V) { const X = x + u * ca + v * sa, Z = z - u * sa + v * ca; if (y > roof(Z) || y + 1.2 > low(X, Z)) return -1; } return min(g, d * 1.6);
  };
  const seatOf = (f, turns, want, gap, tries, rnd) => { let best = null; for (let i = 0; i < tries; i++) { const a = turns(), z = 8 + rnd() * (D - 6), w = 100, x = L.x + (rnd() * 2 - 1) * w, g = good(f, a, x, z, gap); if (g < 0) continue; const v = want(x, z, g) + rnd() * 0.15; if (!best || v > best.v) best = { v, a, x, z }; } return best; };
  const stand = (parts, f, b, name, thingy) => { const n0 = figs.length; figs.push(...parts.map(p => ({ c: p.c, name: p.tag || name, fig: p.id === undefined ? n0 : p.id, thing: thingy, m: p.m.rotate([0, b.a / DEG, 0]).translate([b.x, top - 0.3, b.z]) }))); placed.push({ H: turnBy(f.H, b.a, b.x, b.z), at: [b.x, b.z, f.r], name }); };
  const scaled = (parts, s) => parts.map(p => ({ ...p, m: p.m.scale(s) })), solidOf = (parts) => parts.filter(p => !p.m.isEmpty()), acts = [], say = [], R3 = (a, b) => a + R() * (b - a);
  /** середина следа — в нуле: сцена встаёт крупнее */
  const centred = (parts) => { const b = parts.map(p => p.m.boundingBox()), x = (min(...b.map(q => q.min[0])) + max(...b.map(q => q.max[0]))) / 2, z = (min(...b.map(q => q.min[2])) + max(...b.map(q => q.max[2]))) / 2; return parts.map(p => ({ ...p, m: p.m.translate([-x, 0, -z]) })); };
  let U = 0.7, id = 0, symbol = ''; const mark = (parts) => { const m = new Map(); return parts.map(p => { if (!m.has(p.who)) m.set(p.who, id++); return { ...p, id: m.get(p.who) }; }); }, zs0 = max(...soil.map(q => q[1])) + 8, need = pure || bare || !F.set.length ? null : F.set[floor(R() * F.set.length)], mid = [(L.x + wx) / 2 + (c.side || 1) * 15, zs0 + (D - lamp.r - zs0) * (need ? 0.6 : 0.52)];
  // откуда смотрят: сцена развёрнута к зрителю и сдвинута из-за фонаря, а символ стоит за ней, у растения, и никого не загораживает
  const eye = (c.side || 1) * 0.55, cx = sin(eye), cz = cos(eye), look = (act, w) => { const q = R3(-0.1, w); return ['rest', 'pray'].includes(act) ? R3(-w, w) * 0.4 : R() < 0.5 ? eye - q : eye + PI + q; };      // герой повёрнут к зрителю в три четверти
  // ── ОДНА СЦЕНА: девять скелетов сюжета, лучший вырастает крупно — по высоте до самого луча, по ширине до фонаря и стволов
  const centre = (f) => (x, z, g) => -hypot(x - mid[0], z - mid[1]) / 60 - max(0, lamp.r + 0.8 * f.r - (c.side || 1) * ((x - L.x) * cz - (z - D) * cx)) / 26 + 0.01 * g;      // ближе к середине, но не за фонарём
  if (bare) say.push([]);
  else if (!pure) {
    const dry = toolkit(M, 6), cube = Manifold.cube(1); dry.mesh = () => cube; const room = { w: 124, top: 92 }; let b = null;
    // дела одного смысла идут по очереди: «Другие» всегда показывает другое; не поместилось — берётся любое
    const deeds = [...new Set(F.acts)], now = deeds[floor(turn / list.length) % deeds.length];
    for (const deed of [now, '']) {
      b = null; for (let i = 0; i < 9; i++) { const s = seed * 131 + turn * 17 + i * 7919 + (deed ? 0 : 53), t = tell(dry, rngOf(s), topic, room, deed), v = t.cost + rngOf(s + 1)() * 3.5; if (!b || v < b.v) b = { v, s }; }
      const s = tell(K, rngOf(b.s), topic, room, deed), full = centred(solidOf(s.parts)), f1 = foot(full), most = min(0.98, (free - 0.5) / s.top, 60 / f1.r);
      for (const q of [1, 0.93, 0.86, 0.78, 0.7, 0.62, 0.54]) { const parts = scaled(full, most * q), f = foot(parts), at = seatOf(f, () => look(s.act, 0.6), centre(f), 2.2, 160, R) || seatOf(f, () => look(s.act, 1.35), centre(f), 2.2, 160, R); if (!at) continue; U = most * q; stand(mark(parts), f, at, s.act); acts.push(s.act); say.push(s.say); break; }
      if (placed.length) break;
    }
  } else {
    const list = F.relic.length ? F.relic : ['moon'], main = list[floor(R() * list.length)], ps = solidOf(FIGURES[main](K, rngOf(seed * 977 + 7))), f1 = foot(ps);
    for (const q of [1, 0.9, 0.8, 0.68, 0.55]) { const parts = scaled(ps, min(free * 0.99 / f1.top, 62 / f1.r) * q), f = foot(parts), at = seatOf(f, () => eye + PI / 2 * (R() < 0.5 ? 1 : -1) + R3(-0.3, 0.3), centre(f), 2, 220, R); if (at) { stand(mark(parts.map(p => ({ ...p, who: 0 }))), f, at, main); break; } }
    say.push([main]);
  }
  // ── ОДИН СИМВОЛ, без которого смысл не читается: мечеть для веры, корабль для моря. Стоит в стороне и сцену не теснит; не помещается — не нужен
  if (need && placed.length) {
    const Rf = rngOf(seed * 389 + 3), H = min(TALL[need] || 40, 90) * U; let ps = isThing(need) ? solidOf(thing(K, Rf, need, 1).parts) : solidOf(FIGURES[need](toolkit(M, 1.7, 1.25), Rf)); const f1 = foot(ps), k0 = isThing(need) ? U : min(H, free - 0.5) / f1.top;
    for (const q of [1, 0.88, 0.76, 0.64]) { const parts = scaled(ps, k0 * q), f = foot(parts), at = seatOf(f, () => eye + PI / 2 * (R() < 0.5 ? 1 : -1) + R3(-0.35, 0.35), (x, z, g) => { const [sx, sz, sr] = placed[0].at, dx = x - sx, dz = z - sz, ov = max(0, 1 - abs(dx * cz - dz * cx) / (0.8 * (sr + f.r))); return 0.03 * min(g, 6) - z / 260 - (dx * cx + dz * cz > 0 ? 4 : 0.7) * ov; }, 3, 260, R); if (!at) continue; stand(mark(parts.map(p => ({ ...p, who: 0 }))), f, at, need, true); symbol = need; break; }
  }
  const all = [{ c: 'base', name: 'Основание', m: base.subtract(cav) }, { c: 'ground', name: 'Верх платформы', m: slab.subtract(cav) }, ...(sign.length ? [{ c: 'sign', name: 'Знак', m: add(...sign) }] : []), ...lamp.parts.map(p => ({ ...p, m: p.m.rotate([0, yaw, 0]).translate([L.x, 0, D]).subtract(cav) })), ...figs].filter(p => !p.m.isEmpty()); shed(Manifold, all); const S = all.map(p => soup(p.m)), props = []; let pc = null;
  // ── что начинается в воздухе, получает стебель снизу; потолок гнезда и навес фонаря печатаются мостом
  const mine = (s) => s.y > top + 0.5 && !(hypot(s.x - L.x, s.z - D) < 18), iF = all.findIndex(p => p.fig !== undefined), own = S.slice(iF < 0 ? S.length : iF);
  for (let i = 0; i < 3 && own.length; i++) {
    pc = printCheck([S[1], ...own, ...props.map(p => p.s)], { h: 0.7, side: true }); pc.spots = pc.spots.filter(mine); const all0 = pc.spots.filter(s => !s.held || s.area > 18).slice(0, 40); if (!all0.length || i === 2) break;
    // опора растёт от ближайшего тела наискосок (не положе 45°) и того же цвета, что фигура, — сливается с ней; в пол уходит, только если рядом ничего нет
    const by = new Map(); for (const s of all0) { let b = 1e9, w = 0; own.forEach((A, k) => { for (let j = 0; j < A.length; j += 9) { const e = (A[j] - s.x) ** 2 + (A[j + 1] - s.y) ** 2 + (A[j + 2] - s.z) ** 2; if (e < b) { b = e; w = k; } } }); (by.get(w) || by.set(w, []).get(w)).push(s); }
    for (const [w, spots] of by) { const fs = [], b = [1e9, 1e9, -1e9, -1e9], grow = (x, z, q) => { b[0] = min(b[0], x - q); b[1] = min(b[1], z - q); b[2] = max(b[2], x + q); b[3] = max(b[3], z + q); }; for (const s of spots) { const r = max(0.95, min(2.6, sqrt(s.area / PI) * 0.8)), y1 = min(s.y, s.low + 1), o = nearBelow(own, s.x, y1, s.z, floorAt(own, s.x, s.z, s.low - 0.5, top)), d = [o[0] - s.x, o[1] - y1, o[2] - s.z], l = hypot(...d) || 1; fs.push(cone([o[0] + d[0] / l, o[1] + d[1] / l, o[2] + d[2] / l], [s.x, s.y + r * 0.2, s.z], r * 1.2 + 0.3, r)); grow(s.x, s.z, 4); grow(o[0], o[2], 5); }
    const m = K.mesh(up(mix(0.8, ...fs), top - 0.4), [b[0] - 2, top - 1, b[1] - 2, b[2] + 2, max(...spots.map(s => s.y)) + 6, b[3] + 2], 1.1); if (!m.isEmpty()) props.push({ s: soup(m), mesh: mesh(m), n: spots.length, of: all[iF + w] }); }
  }
  const parts = all.map((p, i) => ({ c: p.c, fig: p.fig ?? -1, thing: !!p.thing, name: p.name, soup: S[i], mesh: mesh(p.m) })); for (const p of props) parts.push({ c: p.of.c, fig: p.of.fig, thing: !!p.of.thing, name: p.of.name, soup: p.s, mesh: p.mesh });
  let topW = 0; for (const p of parts) if (p.fig >= 0) for (let j = 0; j < p.soup.length; j += 3) { const w = L.y + (p.soup[j + 1] - L.y) * D / max(1, D - p.soup[j + 2]); if (p.soup[j + 2] < D - 12 && w > topW) topW = w; }
  const xs = P0.map(q => q[0]), zs = P0.map(q => q[1]);
  return { parts, info: { topic, title: F.title, acts, say, symbol, figs: placed.length, clear: topW < c.Wb, top: topW, air: pc ? pc.spots.filter(s => !s.held).length : 0, over: pc ? pc.spots.filter(s => s.held && s.area > 18).length : 0, props: props.reduce((a, p) => a + p.n, 0), w: max(...xs) - min(...xs), d: max(...zs) - min(...zs), tilt, yaw, land: F.land, spot: placed[0]?.at, shape: c.shape, outline: P0, battery: { x: L.x, z: Bz, w: Bw, d: Bd }, scale: U } };
}
/** крошки, которые ни к чему не приросли (кончик пальмового листа), — убрать: напечатать их нельзя */
function shed(Manifold, all) {
  const k = Manifold.union(all.map(p => p.m)).decompose(); if (k.length < 2) return; const v = k.map(m => m.volume()), main = v.indexOf(max(...v)), bits = k.filter((_, i) => i !== main && v[i] < 90).map(m => m.boundingBox()); if (!bits.length) return;
  for (const p of all) { const q = p.m.decompose(); if (q.length < 2) continue; const keep = q.filter(m => { const b = m.boundingBox(); return !bits.some(c => [0, 1, 2].every(i => b.min[i] > c.min[i] - 0.02 && b.max[i] < c.max[i] + 0.02)); }); if (keep.length && keep.length < q.length) p.m = Manifold.union(keep); }
}
/** гранёный знак на борт платформы: стоит в плоскости (z, y), выступает по +x */
function emblem(K, kind) {
  const { Manifold } = K, V = (pts, r, h) => K.add(...pts.map((a, i) => { const b = pts[(i + 1) % pts.length]; return Manifold.hull([[-1.4, a[1] * r, a[0] * r], [-1.4, b[1] * r, b[0] * r], [-1.4, 0, 0], [0.5, a[1] * r, a[0] * r], [0.5, b[1] * r, b[0] * r], [h, 0, 0]]); })), poly = (n, f) => Array.from({ length: n }, (_, i) => { const a = PI / 2 + i / n * TAU, q = f(i, a); return [cos(a) * q, sin(a) * q]; });
  const dome = (z, y, a, b, h) => Manifold.sphere(1, 24).scale([h, b, a]).translate([0.2, y, z]);
  if (kind === 'moon') { const c = K.CrossSection.circle(6.4, 40).subtract(K.CrossSection.circle(5, 40).translate([2.2, 1.6])); return K.flat(c.toPolygons(), 4).translate([-0.2, 0, 0]); }
  if (kind === 'paw') return K.add(dome(0, -2, 4.2, 3.3, 2.4), ...[[-4.9, 1.6], [-1.8, 4.3], [1.8, 4.3], [4.9, 1.6]].map(([z, y]) => dome(z, y, 1.55, 1.9, 2)));
  if (kind === 'rose') return K.add(...poly(6, () => 3.9).map(([z, y]) => dome(z, y, 2.6, 2.6, 1.9)), dome(0, 0, 2.3, 2.3, 3));
  if (kind === 'heart') return V(Array.from({ length: 36 }, (_, i) => { const t = -i / 36 * TAU; return [0.92 * sin(t) ** 3, (13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)) / 16 + 0.12]; }), 6.6, 3);
  if (kind === 'crown') return V([[0.95, -0.7], [1, 0.62], [0.5, 0.05], [0, 0.95], [-0.5, 0.05], [-1, 0.62], [-0.95, -0.7]], 6.6, 2.8);
  if (kind === 'leaf') return V(poly(24, (i, a) => { const s = abs(sin(a)); return 0.42 + 0.6 * s ** 5; }), 6.6, 2.8);
  return V(poly(16, (i) => i % 2 ? 0.62 : 1), 6.8, 3);
}
export const whole = (parts) => pieces(parts.map(p => p.soup), 0.8);
