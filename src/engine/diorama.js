/* Мини-макет вокруг дерева. Сюжет приходит из смысла слова (meaning.js), остальное решают случай и физика:
   – фигуры (figures.js) вырастают из зерна: новое зерно — новый макет с тем же смыслом;
   – свет: луч лампы под словом свободен, поэтому рост каждой фигуры ограничен так, чтобы её тень осталась НИЖЕ слова;
   – место: фигуры не задевают ветви (дерево опускается в гнездо сверху), их тени по возможности не сливаются с тенью ствола;
   – печать: места без опоры находит printCheck, под них вырастают камни и стебли — они остаются частью макета.
   Дерево и фонарь от макета не зависят: дерево вставляется в круглое гнездо, фонарь стоит отдельно.
   Координаты и миллиметры — как в сцене; k — во сколько раз модель уменьшат при печати. */
import { FIGURES, toolkit, cone, egg, mix, up } from './figures.js';
import { printCheck, pieces } from './printcheck.js';
import { rngOf } from './evolve.js';
import { PLOTS } from './plots.js';
const { min, max, hypot, sin, cos, atan2, PI, floor, sqrt, abs } = Math, TAU = 2 * PI, DEG = PI / 180;

const SMALL = { grass: ['grass', 'bloomlet', 'bush', 'stone', 'bloomlet'], sand: ['stone', 'grass', 'stone', 'bush'], stone: ['stone', 'grass', 'stone', 'cypress'] };
const LIVING = new Set(['mother', 'father', 'couple', 'family', 'swan', 'owl', 'lion', 'lioness', 'cub', 'horse', 'wolf', 'dog', 'cat', 'deer', 'gazelle', 'lamb', 'bear', 'camel', 'dove', 'eagle', 'falcon', 'bird', 'swallow', 'gull', 'church']);      // этого нет в макетах святых слов
const FACE = { side: ['mother', 'ship', 'swan', 'owl', 'shell'], pair: ['father', 'couple', 'family'] };       // side — боком к лампе (тень-профиль), pair — лицом к зрителю, остальные — фасадом
const SIDE = new Set([...FACE.side, 'lion', 'lioness', 'cub', 'horse', 'wolf', 'dog', 'cat', 'deer', 'gazelle', 'lamb', 'bear', 'camel', 'dove', 'eagle', 'falcon', 'bird', 'swallow', 'gull']);
/** желаемый радиус главной фигуры, мм в сцене; рост ограничит свет */
const BIG = { mosque: 52, church: 34, castle: 44, mount: 54, sunrise: 46, yurt: 40, house: 36, kaaba: 46, mother: 24, father: 28, couple: 28, family: 30, lighthouse: 17, sword: 38, cup: 30, candle: 28, gem: 28, crown: 34, heart: 34, palm: 34, tree: 30, apple: 30, cypress: 13, books: 28, owl: 26 };

export const soup = (m) => { const g = m.getMesh(), n = g.numProp, T = g.triVerts, V = g.vertProperties, o = new Float32Array(T.length * 3); for (let i = 0, k = 0; i < T.length; i++) { const v = T[i] * n; o[k++] = V[v]; o[k++] = V[v + 1]; o[k++] = V[v + 2]; } return o; };
/** та же сетка с номерами вершин — для точного сращивания (solid.js) */
export const mesh = (m) => { const g = m.getMesh(), n = g.numProp, V = g.vertProperties; let P = V; if (n > 3) { P = new Float32Array(V.length / n * 3); for (let i = 0, k = 0; i < V.length; i += n) { P[k++] = V[i]; P[k++] = V[i + 1]; P[k++] = V[i + 2]; } } return { P, tri: g.triVerts }; };
/** чем фигура опирается вниз под точкой (x, z): верх ближайшего тела ниже y */
function floorAt(soups, x, z, y) {
  let b = 0; for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const ax = S[j] - x, az = S[j + 2] - z, bx = S[j + 3] - x, bz = S[j + 5] - z, cx = S[j + 6] - x, cz = S[j + 8] - z; if (min(ax, bx, cx) > 0 || max(ax, bx, cx) < 0 || min(az, bz, cz) > 0 || max(az, bz, cz) < 0) continue;
    const d = (bx - ax) * (cz - az) - (bz - az) * (cx - ax); if (abs(d) < 1e-9) continue; const u = (bx * cz - bz * cx) / d, v = (cx * az - cz * ax) / d, w = 1 - u - v; if (u < 0 || v < 0 || w < 0) continue; const h = u * S[j + 1] + v * S[j + 4] + w * S[j + 7]; if (h < y && h > b) b = h;
  } return b;
}

/** c: { cx, cz, rH — радиус подставки дерева, hP — её высота, L: {x, y, z}, Wb — низ слова на стене, k, bed, low: { x0, z0, h, nx, nz, y } — нижняя огибающая дерева }
    topics — сюжеты слова, seed — зерно, turn — номер предложения (чтобы предложения не повторяли друг друга) */
export function diorama(M, c, topics, seed, turn = 0, pure = false) {
  const { Manifold, CrossSection } = M, R = rngOf(seed * 13 + 5), pick = (a, n = floor(R() * a.length)) => a[((n % a.length) + a.length) % a.length], k = c.k, T = 3.4 / k, tmin = 1.5 / k;
  const topic = topics[turn % topics.length], other = topics[(turn + 1) % topics.length], ok = (a) => { const q = pure ? a.filter(f => !LIVING.has(f)) : a; return q.length ? q : ['moon', 'palm', 'cypress']; }, [title, ms0, mt0, land] = PLOTS[topic], mains = ok(ms0), mates = ok(mt0), step = floor(turn / topics.length), main = pick(mains, step);
  // спутники: у составного имени («Айгуль» — луна и цветок) второй смысл встаёт рядом с первым
  const mate = other !== topic && step % 2 === 0 ? pick(ok(PLOTS[other][1]), step) : pick(mates, step + floor(step / mates.length)), two = R() < 0.4, plan = [[main, 1], [mate, 0.62], ...(two ? [[pick(mates.filter(m => m !== mate).concat(mate)), 0.5]] : []), ...Array.from({ length: 3 + floor(R() * 4) }, () => [pick(SMALL[land]), 0.27])];
  const D = c.L.z, roof = (z) => c.L.y + (c.Wb - 7 - c.L.y) * (D - z) / D, dl = [c.L.x - c.cx, D - c.cz], ll = hypot(...dl), Ld = [dl[0] / ll, dl[1] / ll], fit = (c.bed - 8) / k, inner = c.rH + 0.35 / k, placed = [], figs = [], rx = c.low, back = c.cz - c.rH - 9;
  const low = (x, z) => { if (!rx) return 1e9; const i = floor((x - rx.x0) / rx.h), j = floor((z - rx.z0) / rx.h); return i < 0 || j < 0 || i >= rx.nx || j >= rx.nz ? 1e9 : rx.y[j * rx.nx + i]; };
  const ground = [], gh = (x, z) => { let y = T; for (const g of ground) { const q = 1 - ((x - g.x) / g.r) ** 2 - ((z - g.z) / g.r) ** 2; if (q > 0) y = max(y, T * 0.5 + g.h * sqrt(q)); } return y; };
  plan.forEach(([name, size], n) => {
    const Rf = rngOf(seed * 977 + n * 131 + 7), want = (BIG[name] || 38) * (n ? 1.12 : 1.3) * size * (0.92 + Rf() * 0.16) * min(1, 0.8 / k * 1.02), est = want / 40, K = toolkit(M, min(6.5, tmin / est), 1 + max(0, 0.75 - est) * 0.8);
    let parts; try { parts = FIGURES[name](K, Rf).filter(p => !p.m.isEmpty()); } catch (e) { return; } if (!parts.length) return;
    const b = parts.reduce((a, p) => { const q = p.m.boundingBox(); return { y: max(a.y, q.max[1]), r: max(a.r, hypot(max(q.max[0], -q.min[0]), max(q.max[2], -q.min[2])) * 0.86) }; }, { y: 0, r: 0 });
    let best = null; const Rp = rngOf(seed * 389 + n * 17 + 3);
    for (let i = 0; i < 90; i++) {
      const s0 = want / max(b.r, b.y * 0.42) * (i > 60 ? 0.8 : 1), r0 = b.r * s0, a = Rp() * TAU, d = inner + 6 + r0 * 0.92 + Rp() * (n > 2 || size < 0.4 ? 62 : 16), x = c.cx + cos(a) * d, z = c.cz + sin(a) * d; if (z - r0 * 0.7 < back || z > D - 60) continue;
      const s = min(s0, (roof(z + (c.L.y > c.Wb ? r0 : -r0) * 0.6) * 0.97 - T) / b.y), r = b.r * s; if (s < s0 * 0.45) continue;
      if (placed.some(p => hypot(p.x - x, p.z - z) < (p.r + r) * (size < 0.4 ? 0.86 : 0.93))) continue;
      const px = abs(cos(a) * -Ld[1] + sin(a) * Ld[0]) * d, behind = cos(a) * Ld[0] + sin(a) * Ld[1] < -0.55 && px < r + c.rH * 0.4;      // px — насколько тень фигуры отойдёт от тени ствола
      const x0 = min(c.cx - inner - 9, x - r, ...placed.map(p => p.x - p.r)), x1 = max(c.cx + inner + 9, x + r, ...placed.map(p => p.x + p.r)), z1 = max(c.cz + inner + 9, z + r, ...placed.map(p => p.z + p.r)); if (x1 - x0 > fit - 14 || z1 - back > fit - 14) continue;
      const v = (n === 0 ? 1.5 : 0.7) * sin(a) + (n < 3 ? 1.1 * min(1, px / (r + 14)) : 0) - (behind ? 1.6 : 0) - ((x1 - x0) + (z1 - back)) / 420 + s / s0 * 0.8 + Rp() * 0.5; if (!best || v > best.v) best = { v, x, z, s, r, a };
    }
    if (!best) return;
    // холмик под фигурой, поворот к свету и зрителю
    const { x, z, s, r } = best; if (size > 0.4 && Rp() < 0.75) ground.push({ x, z, r: r * 1.22 + 5, h: min(T * 0.5 + 2 + Rp() * 5, low(x, z) - T - 4) });
    const to = [c.L.x - x, D - z], tl = hypot(...to), ld = [to[0] / tl, to[1] / tl], jit = (Rp() - 0.5) * 26 * DEG; let ry;
    if (SIDE.has(name)) { let q = [-ld[1], ld[0]]; if (q[1] < -0.05 || (abs(q[1]) < 0.3 && (c.cx - x) * q[0] < 0)) q = [-q[0], -q[1]]; ry = atan2(-q[1], q[0]) + jit; } else { let q = [ld[0] * 0.55, ld[1] * 0.55 + 0.6]; ry = FACE.pair.includes(name) ? atan2(-q[0], -q[1]) + jit * 0.6 : atan2(-q[1], q[0]) + jit * 0.6; }
    const y0 = min(...[0, 1, 2, 3, 4, 5, 6, 7, 8].map(i => gh(x + (i ? cos(i * PI / 4) * r * 0.5 : 0), z + (i ? sin(i * PI / 4) * r * 0.5 : 0)))) - 0.5; let sc = s, ms;
    for (let i = 0; i < 6; i++) {              // дерево вставляют сверху: над фигурой не должно быть веток ниже её верха, тень — ниже слова
      ms = parts.map(p => ({ c: p.c, m: p.m.scale(sc).rotate([0, ry / DEG, 0]).translate([x, y0, z]) })); let bad = false;
      for (const p of ms) { const g = p.m.getMesh(), V = g.vertProperties; for (let j = 0; j < V.length && !bad; j += g.numProp) if (V[j + 1] + 2 > low(V[j], V[j + 2]) || V[j + 1] > roof(V[j + 2]) || hypot(V[j] - c.cx, V[j + 2] - c.cz) < inner + 1.5 && V[j + 1] < c.hP + 3) bad = true; if (bad) break; }
      if (!bad) break; ms = null; sc *= 0.86;
    }
    if (!ms) return; placed.push({ x, z, r: r * sc / s, name }); figs.push({ name, parts: ms });
  });
  // земля: остров вокруг гнезда и фигур; задний край ровный — ставится вдоль стены
  const disc = (x, z, r) => CrossSection.circle(r, 40).translate([x, -z]), shape = pick(['smooth', 'wavy', 'facet', 'round', 'petal']), pts = [disc(c.cx, c.cz, inner + 9), ...placed.map(p => disc(p.x, p.z, p.r + 4))]; let out = CrossSection.hull(pts);
  const poly = out.toPolygons()[0], box = poly.reduce((a, [x, y]) => [min(a[0], x), min(a[1], y), max(a[2], x), max(a[3], y)], [1e9, 1e9, -1e9, -1e9]), mx = (box[0] + box[2]) / 2, my = (box[1] + box[3]) / 2;
  if (shape === 'wavy' || shape === 'petal') { const n = shape === 'petal' ? 8 + 2 * floor(R() * 4) : 5 + floor(R() * 4), p = R() * TAU, q = shape === 'petal' ? 4 : 5; out = new CrossSection([out.simplify(0.01).offset(2, 'Round', 2, 64).toPolygons()[0]]).warp((v) => { const a = atan2(v[1] - my, v[0] - mx), w = shape === 'petal' ? abs(cos(a * n / 2 + p)) * q : (sin(a * n + p) + 0.6 * sin(a * (n * 2 - 1) + p * 2)) * q * 0.5 + q * 0.6; v[0] += cos(a) * w; v[1] += sin(a) * w; }); }
  if (shape === 'round') { const r = max(...poly.map(([x, y]) => hypot(x - mx, y - my))); if (r * 2 < fit - 4) out = CrossSection.circle(r + 2, 72).translate([mx, my]); }
  if (shape === 'facet') { const n = 9 + floor(R() * 4), P = Array.from({ length: n }, (_, i) => { const a = i / n * TAU + (R() - 0.5) * 0.25, u = [cos(a), sin(a)]; return [u, max(...poly.map(([x, y]) => x * u[0] + y * u[1]))]; }); const pg = P.map(([u, d], i) => { const [v, e] = P[(i + 1) % n], t = u[0] * v[1] - u[1] * v[0]; return [(d * v[1] - e * u[1]) / t, (u[0] * e - v[0] * d) / t]; }); out = new CrossSection([pg]); }
  out = out.intersect(CrossSection.square([4000, 4000]).translate([-2000, -back - 4000]));
  const Yup = (m) => m.rotate([-90, 0, 0]), hole = (r, h) => Yup(Manifold.cylinder(h, r, r, 72)).translate([c.cx, -1, c.cz]), bev = min(1.2 / k, T * 0.4), base = Yup(Manifold.union(Manifold.extrude(out.toPolygons(), T - bev), Manifold.extrude(out.offset(-bev, 'Round').toPolygons(), T)));
  const ob = out.bounds(), KT = toolkit(M, tmin); let land3 = base; if (ground.length) { const f = mix(7, ...ground.map(g => egg([g.x, T * 0.5, g.z], [g.r, g.h, g.r]))), top = max(...ground.map(g => g.h)) + T; land3 = base.add(KT.mesh(up(f, 0.2), [ob.min[0], 0, -ob.max[1], ob.max[0], top + 2, -ob.min[1]], 3).intersect(Yup(Manifold.extrude(out.offset(-bev, 'Round').toPolygons(), top + 4)))); }
  land3 = land3.subtract(hole(inner, 200));
  // метка на краю: смотрит на фонарь
  let mark = null; { let e = inner + 6; for (; e < 400; e += 1) { const x = c.cx + Ld[0] * e, z = c.cz + Ld[1] * e; if (!inPoly(out.toPolygons(), x, -z)) break; } const x = c.cx + Ld[0] * (e - 1), z = c.cz + Ld[1] * (e - 1); mark = [x, z]; land3 = land3.subtract(Yup(Manifold.cylinder(60, 2.6 / k, 2.6 / k, 3)).rotate([0, -atan2(Ld[1], Ld[0]) / DEG + 180, 0]).translate([x, -1, z])); }
  // опоры-камни: что начинается в воздухе или нависает круче предела, получает столбик снизу
  const all = [{ c: 'ground', name: 'Земля', m: land3 }, ...figs.flatMap((f, i) => f.parts.map(p => ({ c: p.c === 'ground' ? 'ground' : p.c, fig: i, name: f.name, m: p.m })))], S = all.map(p => soup(p.m)), props = []; let pc = null;
  for (let i = 0; i < 4; i++) {
    pc = printCheck([...S, ...props.map(p => p.s)], { h: 0.9 }); const spots = pc.spots.filter(s => !s.held || s.area > 4).slice(0, 48); if (!spots.length || i === 3) break;
    const post = (big) => (s) => { const y0 = floorAt(S, s.x, s.z, s.y - 0.8), r = max(tmin * 0.62, min(big ? 7 : 3.4, sqrt(s.area / PI) * (big ? 0.95 : 0.8))); return cone([s.x, y0 - 0.4, s.z], [s.x, s.y + r * 0.2, s.z], r * 1.35 + 0.6, r); };
    // широкое место — под ним вырастает камень, узкое — травинка
    const wide = spots.filter(s => s.area > 14), thin = spots.filter(s => s.area <= 14), pw = R() * 9, fs = [...(wide.length ? [((g) => (x, y, z) => g(x, y, z) + 0.7 * sin(x * 0.55 + pw) * sin(z * 0.5 + y * 0.3))(mix(7, ...wide.map(post(true))))] : []), ...thin.map(post(false))];
    const b = spots.reduce((a, s) => [min(a[0], s.x), min(a[1], s.z), max(a[2], s.x), max(a[3], s.z)], [1e9, 1e9, -1e9, -1e9]), m = KT.mesh(up(mix(1.2, ...fs), 0.3), [b[0] - 14, 0, b[1] - 14, b[2] + 14, max(...spots.map(s => s.y)) + 9, b[3] + 14], 1.6).subtract(hole(inner, 200)); props.push({ s: soup(m), mesh: mesh(m), n: spots.length });
  }
  const parts = all.map((p, i) => ({ c: p.c, fig: p.fig ?? -1, name: p.name, soup: S[i], mesh: mesh(p.m) })); for (const p of props) parts.push({ c: 'ground', fig: -1, name: 'Камни-опоры', soup: p.s, mesh: p.mesh });
  let top = 0; for (const p of parts) for (let j = 0; j < p.soup.length; j += 3) { const w = c.L.y + (p.soup[j + 1] - c.L.y) * D / (D - p.soup[j + 2]); if (w > top) top = w; }
  return { parts, info: { topic, title, main, mates: figs.slice(1).map(f => f.name), figs: figs.length, shape, clear: top < c.Wb, top, air: pc.islands, over: pc.spots.filter(s => s.held && s.area > 4).length, props: props.reduce((a, p) => a + p.n, 0), w: ob.max[0] - ob.min[0], d: ob.max[1] - ob.min[1], mark, lamp: ll } };
}
const inPoly = (P, x, y) => { let c = false; for (const p of P) for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
export const whole = (parts) => pieces(parts.map(p => p.soup), 0.8);

/* ── Фонарь: настоящая вещь под светодиод 5 мм. Миллиметры печати, +x — к дереву, свет в точке (0, h, 0).
   Низ — коробочка под держатель CR2032 или 2×AAA (гнездо Ø58×14,6, снизу окно к выключателю), по стойке идёт канал Ø4,8 для провода,
   в головке — стенка с отверстием Ø5,3, повёрнутым на слово. Спереди окно открыто, рёбра света не касаются.
   Стойка — отдельный кусок (post), чтобы в сцене фонарь рос за пальцем. ── */
export const LANTERN = { minH: 31, led: 5, slot: '58×14,6' };
export function lantern(M, { h = 60, tilt = 14, seed = 1, moonTop = false }) {
  const K = toolkit(M, 1.7), R = rngOf(seed * 71 + 9), { cyl, add, lathe, flat, box, Manifold } = K, Ht = 16.4, Ri = 29, n = [6, 8, 12, 64][floor(R() * 4)], Ro = 31.6 / cos(PI / n), y1 = max(h, LANTERN.minH) - Ht, sp = 180 / n;
  const pr = (hh, a, b = a) => cyl(hh, a, b, n).rotate([0, sp, 0]);
  const tray = pr(Ht, Ro).subtract(add(cyl(Ht, Ri, Ri, 64).translate([0, 1.8, 0]), box(27, 6, 14).translate([0, -1, 0]))).add(cyl(1.6, 30.4, 30.4, 64).subtract(cyl(4, 29.1, 29.1, 64).translate([0, -1, 0])).translate([0, Ht - 0.01, 0]));
  const wire = cyl(400, 2.4, 2.4, 20).translate([0, -100, 0]), groove = cyl(2.1, 30.75, 30.75, 64).subtract(cyl(4, 28.75, 28.75, 64).translate([0, -1, 0])).translate([0, -0.1, 0]), foot = 9 + R() * 5;
  const lid = add(pr(2.2, Ro), pr(1.4, Ro, Ro - 1.4).translate([0, 2.2, 0]), lathe([[24, 0], [17, 1.6], [foot, 3.2], [6.4, 7.5]], 40).translate([0, 3.5, 0])).subtract(add(groove, wire));
  const pn = [6, 8, 28][floor(R() * 3)], tw = pn < 28 ? (R() < 0.5 ? 60 : 0) + R() * 90 : 0, postL = max(0.5, y1 - 20 - 3), post = (len) => Manifold.extrude(K.CrossSection.circle(5.4, pn).toPolygons(), len, 24, tw).rotate([-90, 0, 0]).subtract(wire);
  const rb = 16.4 + R() * 1.6, H = 23 + R() * 6, bulge = R() * 1.8, ph = [52, -52, 111, -111, 180], th = 2.7, prof = (o) => Array.from({ length: 15 }, (_, i) => { const u = i / 14, y = 20 + u * H, r = (rb - o) * (1 - u ** 1.9) + bulge * sin(u * PI); return [max(0.05, r), y]; });
  // головка: низ в нуле — на 20 мм ниже света
  const rib = (() => { const a = [[rb, 5], ...prof(0)], b = [...prof(3.1).reverse(), [rb - 3.1, 5]]; const pl = [...a, ...b]; let ar = 0; pl.forEach(([x, y], i) => { const [q, w] = pl[(i + 1) % pl.length]; ar += x * w - q * y; }); return flat(ar < 0 ? pl.reverse() : pl, th).rotate([0, 90, 0]); })();
  const cage = add(ph.map(a => rib.rotate([0, 180 + a, 0])), lathe([[0.95, 0], [3.2, 2.3], [2, 4.6], [0.05, 6.6]], 24).translate([0, 19.7 + H * 0.97, 0]), ...(moonTop ? [cyl(5, 1.6, 1.4, 14).translate([0, 22.5 + H, 0]), moonOn(K, 4.6).translate([0, 31 + H, 0])] : [Manifold.sphere(2.7, 20).translate([0, 24.6 + H, 0])]));
  const plate = add(cyl(12, 5.3, rb + 1.2, 48).translate([0, -7, 0]), cyl(2.6, rb + 1.2, rb + 1.2, 48).translate([0, 4.9, 0])).trimByPlane([0, 1, 0], -7);
  const holder = box(3, 22, 13).translate([-3.5, 6, 0]), led = K.Y(Manifold.cylinder(40, 2.65, 2.65, 28)).translate([0, -20, 0]).rotate([0, 0, -90 + tilt]).translate([0, 20, 0]), rim = K.Y(Manifold.cylinder(6, 3.1, 3.1, 28)).rotate([0, 0, 90 + tilt]).translate([-4.2, 20 - 4.2 * Math.tan(tilt * DEG), 0]), way = K.arch(6, 7.5, 8).translate([-3.5, 7, 0]);
  const pat = Array.from({ length: 5 }, (_, i) => (i - 2) * 24), shield = cyl(20, rb - 0.6, rb - 0.6, 64).subtract(cyl(30, rb - 2.2, rb - 2.2, 64).translate([0, -2, 0])).subtract(add(box(80, 60, 80).translate([40 - 5.6, -10, 0]), ...(R() < 0.7 ? pat.map(a => flat(Array.from({ length: 10 }, (_, i) => { const q = PI / 2 + i / 10 * TAU, r = i % 2 ? 1.25 : 2.7; return [cos(q) * r, sin(q) * r]; }), 12).translate([-rb, 11, 0]).rotate([0, a, 0])) : []))).translate([0, 7, 0]);
  const head = add(plate, holder, shield).subtract(add(wire.trimByPlane([0, -1, 0], -7.6).translate([0, 0, 0]), led, rim, way));
  const g = (m, c) => ({ c, soup: soup(m) });
  return { h: y1 + Ht, base: [g(tray, 'case'), g(lid.translate([0, Ht, 0]), 'case')], baseTop: Ht + 7, post: (L) => soup(post(L)), headDy: -20, head: [g(head, 'case'), g(cage, 'trim')],
    print: () => { const up1 = add(lid, post(postL + 8).translate([0, 3, 0]), head.translate([0, y1 - 20, 0])).subtract(groove).trimByPlane([0, 1, 0], 0); return [{ c: 'case', name: 'Фонарь', soup: soup(up1), mesh: mesh(up1) }, ...[['trim', 'Рёбра и купол', cage.translate([0, y1 - 20, 0]).trimByPlane([0, 1, 0], 0.4)], ['case', 'Коробочка для батарейки', tray.translate([Ro * 2 + 6, 0, 0])]].map(([c, name, m]) => ({ c, name, soup: soup(m), mesh: mesh(m) }))]; } };
}
function moonOn(K, r) { const a = K.CrossSection.circle(r, 40).subtract(K.CrossSection.circle(r * 0.76, 40).translate([0, r * 0.6])); return K.flat(a.toPolygons(), 2); }
