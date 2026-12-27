/* ЖИВЫЕ ФИГУРЫ. Поз и сцен в запасе нет. Есть скелет, цель («руки — к хлебу, взгляд — туда же») и законы:
   рука не длиннее себя, колени гнутся в свою сторону, тело опирается на землю, кисть лежит на том, что стоит снизу, — тогда это печатается.
   Поза ищется отбором: сотни случайных проб, остаётся лучшая. Поэтому каждый раз человек сидит, стоит на колене или наклоняется по-новому.
   Лиц нет. Местные координаты: y — вверх, человек смотрит в +x; рост взрослого — 92 единицы. */
import { cone, egg, mix, up } from './figures.js';
const { min, max, abs, hypot, sin, cos, sqrt, floor, PI } = Math, D = PI / 180;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => hypot(...a), nrm = (a) => mul(a, 1 / (len(a) || 1)), mid = (a, b, k = 0.5) => add(mul(a, 1 - k), mul(b, k));
/** два звена от S к цели H: где локоть (колено). pole — куда он смотрит */
function link(S, H, a, b, pole) {
  let d = sub(H, S), l = len(d); const m = (a + b) * 0.985, miss = max(0, l - m); if (miss) { d = mul(d, m / l); l = m; } const u = mul(d, 1 / l), q = (a * a - b * b + l * l) / (2 * l), h = sqrt(max(0, a * a - q * q)), p = nrm(sub(pole, mul(u, dot(pole, u))));
  return { J: add(add(S, mul(u, q)), mul(p, h)), H: add(S, d), miss, ext: l / (a + b) };
}
const B = { thigh: 19, shin: 19.5, torso: 26, neck: 15.5, head: 10.6, arm: 15, fore: 14.5, sh: 10.4, hip: 5.6 };
/** как можно опереться на землю; y — высота таза, ноги — точки [колено, лодыжка] или стопа для расчёта */
const STANCE = {
  stand: (r) => { const st = r(1, 6) * (r(0, 1) < 0.5 ? 1 : -1); return { y: 42, lean: r(-3, 20), feet: [[st, 6], [-st, 6]], pole: [1, 0, 0.12] }; },
  sit: (r) => { const h = r(17, 21); return { y: h + 7, seat: h, lean: r(-4, 26), feet: [[r(15, 25), 7], [r(15, 25), 7]], pole: [0.7, 1, 0.1] }; },
  half: (r) => { const f = r(0, 1) < 0.5 ? 0 : 1, a = { foot: [r(13, 18), 6.5] }, b = { knee: [r(0, 4), 5.8, 6.5], ank: [-r(14, 18), 4.8, 6] }; return { y: 24, lean: r(0, 34), legs: f ? [a, b] : [b, a], pole: [0.8, 1, 0.1] }; },
  kneel: (r) => ({ y: r(14.5, 20), lean: r(4, 46), legs: [0, 1].map(() => ({ knee: [r(10, 13), 6, 7], ank: [-r(6, 9), 4.8, 5.6] })) }),
  floor: (r) => ({ y: 8.6, lean: r(-2, 24), legs: [{ knee: [r(9, 13), 7, 14.5], ank: [r(13, 16), 4.8, -3] }, { knee: [r(9, 13), 7, 14.5], ank: [r(10, 12), 4.8, 1] }] }),
  ride: (r) => ({ y: 0, lean: r(-4, 12), ride: true, legs: [0, 1].map(() => ({ knee: [r(8, 12), -8, 12], ank: [r(3, 8), -24, 12.5] })) }),
};
/** Поиск позы. goal: { hands: [левая, правая] — точка от центра действия, 'knee' или 'chest'; near — где можно встать: [ближе, дальше]; lean — выше этого наклона не гнётся; r — радиус предмета; look; kinds; top — предел высоты } */
export function settle(R, s, goal) {
  // способ устроиться выбирает случай, но только из тех, что получаются почти так же хорошо, как лучший
  const kinds = [...new Set(goal.kinds)]; if (kinds.length > 1) { const all = kinds.map(k => settle(R, s, { ...goal, kinds: [k] })), low = min(...all.map(p => p.cost)), ok = all.filter(p => p.cost < low + 3.2); return ok[floor(R() * ok.length)]; }
  let best = null; const r = (a, b) => a + R() * (b - a);
  for (let i = 0; i < 170; i++) {
    const kind = kinds[0], q = STANCE[kind](r), y = kind === 'ride' ? goal.y / s : q.y, d = r(goal.near[0], goal.near[1]) / s, a = q.lean * D, dir = [sin(a), cos(a), 0], P = [0, y, 0], S = add(P, mul(dir, B.torso)), tw = goal.twist || 0;
    const legs = [0, 1].map((j) => { const z = j ? 1 : -1, H = [1, y - 0.5, z * B.hip], g = q.legs?.[j]; if (g?.knee) return { H, K: [g.knee[0], g.knee[1] + (q.ride ? y : 0), z * g.knee[2]], A: [g.ank[0], g.ank[1] + (q.ride ? y : 0), z * g.ank[2]], cost: 0 }; const f = g?.foot || q.feet[j], A = [f[0], 5.4, z * f[1]], l = link(H, A, B.thigh, B.shin, [q.pole[0], q.pole[1], z * q.pole[2]]); return { H, K: l.J, A: l.H, cost: l.miss * 2 }; });
    let cost = legs[0].cost + legs[1].cost + R() * 2.5 + (goal.like?.[kind] || 0); const lap = legs.map(l => mid(l.H, l.K, 0.8));
    const arms = [0, 1].map((j) => {
      const z = j ? 1 : -1, sh = add(S, [0, -1.5, z * B.sh]), g = goal.hands[j], own = g === 'knee', t = own ? add(lap[j], [0, 8.4, 0]) : g === 'chest' ? add(mid(P, S, 0.66), [15, 2, z * 3.4]) : [g[0] / s + d, g[1] / s, g[2] / s], l = link(sh, t, B.arm, B.fore, [-0.5, -0.8, z * 0.75]);
      cost += l.miss * 5 + abs(l.ext - (own ? 0.8 : 0.9)) * 16 + max(0, 4 - l.J[1]) * 2 + (own || g === 'chest' ? 0 : max(0, l.H[1] - l.J[1] - 3) * 0.12); return { S: sh, E: l.J, W: l.H };
    });
    const look = goal.look ? [goal.look[0] / s + d, goal.look[1] / s, (goal.look[2] || 0) / s] : [30, y + 30, 0], nd = nrm(sub(look, S)), hd = add(S, mul(nrm(add(mul(dir, 1.5), [0.5 * nd[0], 0.25 * min(0.4, nd[1]), 0.5 * nd[2]])), B.neck));
    for (const l of legs) for (const p of [l.K, l.A]) if (goal.r && !q.ride) { const g = goal.r / s + 6.5 - hypot(p[0] - d, p[2]); if (g > 0) cost += g * 1.4; }     // колени не в столе
    if (goal.r && !q.ride) cost += max(0, hd[0] + B.head * 0.4 - d) * 0.7; if (goal.top) cost += max(0, (hd[1] + B.head) * s - goal.top) * 3;
    if (goal.lean !== undefined) cost += max(0, q.lean - goal.lean) * 0.7;
    cost += max(0, S[0] - 13) * 0.35;                       // не заваливается вперёд
    if (!best || cost < best.cost) best = { cost, kind, d: d * s, s, y, P, S, hd, dir, a, legs, arms, seat: q.seat ? q.seat * s : 0, ride: !!q.ride, tw };
  }
  best.top = (best.hd[1] + B.head) * s; return best;
}
/** валик на оси d вокруг точки c: радиус r, полувысота h, скругление q; r1 — радиус вверху */
const band = (c, d, r, h, q = 1.1, r1 = r) => (x, y, z) => { const a = x - c[0], b = y - c[1], e = z - c[2], u = a * d[0] + b * d[1] + e * d[2], w = sqrt(max(0, a * a + b * b + e * e - u * u)), rr = r + (r1 - r) * max(0, min(1, (u + h) / (2 * h))); return hypot(max(0, w - rr + q), max(0, abs(u) - h + q)) + min(0, max(w - rr + q, abs(u) - h + q)) - q; };
/** какой наряд бывает у кого: выбирает случай */
const WEAR = { man: ['coat', 'pants', 'cape', 'robe'], woman: ['dress', 'dress', 'shawl'], elder: ['robe', 'cape'], kid: ['pants', 'pants', 'coat'], girl: ['dress', 'coat'], pilgrim: ['robe'] }, HEAD = { man: ['none', 'cap', 'hood', 'turban', 'none', 'kalpak'], woman: ['scarf', 'scarf', 'bun', 'tail'], elder: ['turban', 'cap', 'kalpak', 'hood'], kid: ['none', 'cap', 'none'], girl: ['tails', 'bun', 'tail', 'scarf'], pilgrim: ['none', 'cap'] };
/** полотно ткани: треугольник a b c толщиной 2r — рукав от плеча и локтя к телу */
function cloth(a, b, c, r) {
  const m = mul(add(add(a, b), c), 1 / 3), R = max(len(sub(a, m)), len(sub(b, m)), len(sub(c, m))), e = [sub(b, a), sub(c, b), sub(a, c)], v = [a, b, c], X = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], n = X(e[0], mul(e[2], -1)), nn = dot(n, n) || 1e-9, w = e.map(q => X(n, q)), ee = e.map(q => dot(q, q) || 1e-9);
  return (x, y, z) => {
    const g = hypot(x - m[0], y - m[1], z - m[2]) - R; if (g > 9) return g - r; let inside = true, d = 1e18;
    for (let i = 0; i < 3; i++) { const px = x - v[i][0], py = y - v[i][1], pz = z - v[i][2]; if (px * w[i][0] + py * w[i][1] + pz * w[i][2] < 0) inside = false; const t = max(0, min(1, (px * e[i][0] + py * e[i][1] + pz * e[i][2]) / ee[i])); d = min(d, (px - e[i][0] * t) ** 2 + (py - e[i][1] * t) ** 2 + (pz - e[i][2] * t) ** 2); }
    if (inside) d = ((x - a[0]) * n[0] + (y - a[1]) * n[1] + (z - a[2]) * n[2]) ** 2 / nn; return sqrt(d) - r;
  };
}
/** тело по найденной позе → сетка, одним цветом, как статуэтка */
export function body(K, R, p, who = 'man', o = {}) {
  const pick = (a) => a[floor(R() * a.length)], wear = o.wear || pick(WEAR[who]), cap = o.cap || pick(HEAD[who]), fat = 0.94 + R() * 0.14, soft = [], crisp = [], { P, S, hd, dir } = p, side = [dir[1], -dir[0], 0], hr = B.head * p.s ** -0.32, t = max(1.5, K.t * 0.5), skirt = wear === 'dress' || wear === 'robe' || wear === 'shawl' || wear === 'cape';
  const waist = mid(P, S, 0.3), chest = mid(P, S, 0.78), nk = mid(S, hd, 0.38);
  soft.push(cone(P, chest, 9.6 * fat, 9.4 * fat), egg(add(S, mul(dir, -2)), [8.6 * fat, 6.6, 11.6 * fat], 0), egg(add(P, [-1.5, 0, 0]), [10.4 * fat, 9, 10.8 * fat]));
  // ноги: штанины с отворотами и башмаки; платье и халат сшивают их в одно
  p.legs.forEach((l, j) => {
    const z = j ? 1 : -1, down = p.kind === 'kneel' || p.kind === 'floor' || (p.kind === 'half' && l.A[0] < -4), f = down ? (p.kind === 'floor' ? [0.55, 0, -0.8 * z] : [-1, 0, 0]) : [1, 0, 0.12 * z];
    soft.push(cone(l.H, l.K, 7.9 * fat, 6.9), cone(l.K, l.A, 6.7, 5.5)); const c = mid(l.K, l.A, 0.86); crisp.push(cone(mid(l.K, l.A, 0.76), c, 6.9, 7.1));
    const sh = down ? add(l.A, mul(f, 4)) : [l.A[0] + 3.4, p.ride ? l.A[1] - 3 : 4.1, l.A[2] + 0.5 * z]; crisp.push(egg(sh, down ? [6.4, 4.4, 4.5] : [8.2, 4.5, 5]), cone(l.A, sh, 5.1, 4.2));
  });
  if (skirt && !p.ride) {
    const k = mid(p.legs[0].K, p.legs[1].K), a = mid(p.legs[0].A, p.legs[1].A), ph = R() * 9, n = 9 + floor(R() * 5), dep = 0.55 + R() * 0.4;
    const drape = p.kind === 'stand' ? cone([P[0], P[1] + 2, 0], [0, 5, 0], 9.4, 15.5) : p.kind === 'kneel' ? mix(5, egg([2, 3, 0], [17, 10, 15.5]), cone(P, k, 10.5, 10)) : p.kind === 'floor' ? mix(5, egg([5, 2, 0], [18.5, 9, 19]), cone(P, k, 10, 7)) : mix(5, cone(add(P, [0, 1, 0]), add(k, [0, 1, 0]), 10.6, 10.4), cone(k, [a[0] * 0.9 + k[0] * 0.1, 8, 0], 10.4, 12.2));
    soft.push((x, y, z) => drape(x, y, z) + dep * cos(n * Math.atan2(z, x - (p.kind === 'sit' || p.kind === 'half' ? k[0] - 2 : 2)) + ph) * max(0, 1 - y / 32));
  } else if (wear === 'coat') { const e = p.kind === 'stand' ? cone(P, add(P, [0.5, -17, 0]), 10.6, 12.6) : p.kind === 'sit' || p.kind === 'half' ? cone(P, mid(P, mid(p.legs[0].K, p.legs[1].K), 0.55), 10.8, 10.4) : egg([1, 5, 0], [13, 9, 13]); soft.push(e); }
  // печать без подпорок: всё, что висит, — локоть, кисть, подбородок — вырастает из тела под 45°. Выглядит как рукав и ворот
  const bones = [[P, S, 9], ...p.legs.flatMap(l => [[l.H, l.K, 7], [l.K, l.A, 5.6]])], root = (T, r) => { let b = null; for (const [A, C, q] of bones) for (let i = 0; i <= 12; i++) { const o = mid(A, C, i / 12), h = max(0, hypot(T[0] - o[0], T[2] - o[2]) - max(0, q - r)), L = len(sub(T, o)); if (T[1] - o[1] < h * 1.08) continue; if (!b || L < b.L) b = { L, o, q }; } return b; };
  p.arms.forEach((m) => { const b = root(m.E, 3.4); if (b && b.L < 30) crisp.push(cloth(mid(m.S, m.E, 0.25), m.E, b.o, 3)); if (m.W[1] < m.E[1] - 2) { const w = root(m.W, 3); if (w && w.L < 16) crisp.push(cloth(m.E, m.W, w.o, 2.8)); } });
  { const c = add(hd, [0, -hr * 0.34, 0]), b = root(c, 7.4); if (b) soft.push(cone(c, b.o, hr * 0.8, min(9.4, b.q))); }
  // руки: рукав, манжета, варежка с большим пальцем
  p.arms.forEach((m, j) => { const z = j ? 1 : -1, u = nrm(sub(m.W, m.E)), w = sub(m.W, mul(u, 3.2)); soft.push(cone(m.S, m.E, 5.9, 5)); crisp.push(cone(m.E, w, 5, 4.7), cone(sub(w, mul(u, 2.4)), w, 5.5, 5.8), egg(m.W, [4.6, 4, 3.7], Math.atan2(u[1], hypot(u[0], u[2])) / D, -Math.atan2(u[2], u[0]) / D), cone(m.W, add(m.W, add(mul(u, 2.6), [0, 1.6, -z * 3])), 1.9, t)); });
  // пояс, ворот, накидка
  if (wear !== 'cape') crisp.push(band(waist, dir, 11.1 * fat, 1.9, 1.4)); crisp.push(cone(S, nk, 6.6, 5.4), band(add(S, mul(dir, 4.2)), dir, 7.6, 1.8, 1.5));
  if (wear === 'cape' || wear === 'shawl') { const lo = add(P, add(mul(side, -5), [0, p.kind === 'stand' ? -8 : 1, 0])), q = mix(6, cone(add(S, mul(side, -2)), wear === 'cape' ? lo : mid(P, S, 0.42), 12.2, wear === 'cape' ? 14.5 : 13.4), egg(add(S, mul(dir, -1)), [11.4, 8, 14.4], -p.a / D)), n = add(S, mul(side, 3.6)); crisp.push((x, y, z) => max(q(x, y, z), ((x - n[0]) * side[0] + (y - n[1]) * side[1]) - 1.6 * cos(z * 0.24))); }
  // голова — гладкий шар; убор
  const H = (f, h, z = 0) => add(hd, add(add(mul(side, f), mul(dir, h)), [0, 0, z])), tilt = -p.a / D * 0.8; crisp.push(egg(hd, [hr, hr * 1.03, hr])); const rim = (h, r0, r1, hh) => band(H(0, h + hh / 2), dir, r0 + 0.5, hh / 2 + 0.5, 1.2, r1 + 0.5);
  if (cap === 'cap') crisp.push(rim(hr * 0.42, hr * 0.98, hr * 0.8, hr * 0.62)); if (cap === 'turban') crisp.push(egg(H(0, hr * 0.62), [hr * 1.14, hr * 0.46, hr * 1.14], tilt), egg(H(0, hr * 0.95), [hr * 0.72, hr * 0.42, hr * 0.72], tilt)); if (cap === 'kalpak') crisp.push(rim(hr * 0.36, hr * 1.12, hr * 1.02, hr * 0.42), rim(hr * 0.5, hr * 1.02, hr * 0.3, hr * 1.35));
  if (cap === 'bun') crisp.push(egg(H(-hr * 0.8, hr * 0.72), [hr * 0.44, hr * 0.44, hr * 0.44])); if (cap === 'tail') crisp.push(cone(H(-hr * 0.8, hr * 0.5), H(-hr * 1.05, -hr * 0.55), hr * 0.42, hr * 0.26)); if (cap === 'tails') for (const z of [-1, 1]) crisp.push(cone(H(-hr * 0.2, hr * 0.42, z * hr * 1), H(-hr * 0.35, -hr * 0.35, z * hr * 1.24), hr * 0.34, hr * 0.24));
  if (cap === 'scarf' || cap === 'hood') { const w = mix(5, egg(H(-0.9, 0.6), [hr * 1.16, hr * 1.17, hr * 1.14]), cone(H(-2, -hr * 0.55), add(S, mul(dir, 0.5)), hr * 0.86, 11.2), ...(cap === 'hood' ? [cone(H(-hr * 0.6, hr * 0.5), H(-hr * 1.05, hr * 0.62), hr * 0.62, hr * 0.3)] : [])), f = egg(H(hr * 1.02, 0.4), [hr * 0.92, hr * 0.86, hr * 0.74], tilt); crisp.push((x, y, z) => max(w(x, y, z), -f(x, y, z))); }
  const lo = p.ride ? p.y - 34 : 0, fld = mix(1.7, mix(3.2, ...soft), ...crisp), pts = [...p.legs.flatMap(l => [l.K, l.A]), ...p.arms.flatMap(a => [a.E, a.W]), P, S, hd], x0 = min(...pts.map(q => q[0])) - 19, x1 = max(...pts.map(q => q[0])) + 17, zz = max(...pts.map(q => abs(q[2]))) + 19;
  return K.mesh(up(fld, lo), [x0, lo, -zz, x1, hd[1] + hr * 2.1, zz], 1.36).scale(p.s);
}
export { add as plus, sub as minus, nrm, len };
