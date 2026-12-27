/* Фигуры мини-макетов. Готовых моделей нет: каждая фигура вырастает из генов (поза, пропорции, число деталей),
   поэтому при каждом обновлении выходит новая, а смысл остаётся.
   Живое — поле расстояний (капсулы и эллипсоиды, сплавленные плавно), постройки — сложение и вычитание простых тел.
   Местные координаты: y — вверх, фигура смотрит в +x, стоит на y = 0; единица — условная, рост фигуры около 100.
   t — наименьшая толщина в этих единицах: тоньше принтер не напечатает.
   Каждая функция возвращает части [{ c: цвет-роль, m: тело Manifold }]. */
const { min, max, abs, hypot, sin, cos, PI, sqrt, atan2, round, floor, pow } = Math, TAU = 2 * PI, D = PI / 180;

/* ── поле расстояний: функции (x, y, z) → расстояние, внутри меньше нуля. .b — шар [x, y, z, r] вокруг тела: вдали от него само тело можно не считать ── */
const ball = (f, ...b) => { f.b = b; return f; };
const cone = (a, b, ra, rb = ra) => {
  const [ax, ay, az] = a, bx = b[0] - ax, by = b[1] - ay, bz = b[2] - az, L = bx * bx + by * by + bz * bz || 1e-9, dr = rb - ra;
  return ball((x, y, z) => { const p = x - ax, q = y - ay, r = z - az; let h = (p * bx + q * by + r * bz) / L; h = h < 0 ? 0 : h > 1 ? 1 : h; const u = p - bx * h, v = q - by * h, w = r - bz * h; return sqrt(u * u + v * v + w * w) - ra - dr * h; }, ax + bx / 2, ay + by / 2, az + bz / 2, sqrt(L) / 2 + max(ra, rb));
};
/** эллипсоид: c — центр, r — полуоси, a — наклон в плоскости xy (градусы), b — поворот вокруг y */
const egg = (c, r, a = 0, b = 0) => {
  const ca = cos(a * D), sa = sin(a * D), cb = cos(b * D), sb = sin(b * D), m = min(...r);
  return ball((x, y, z) => { const p = x - c[0], q = y - c[1], s = z - c[2], u = p * cb - s * sb, w = p * sb + s * cb, X = (u * ca + q * sa) / r[0], Y = (q * ca - u * sa) / r[1], Z = w / r[2], k = sqrt(X * X + Y * Y + Z * Z), g = sqrt((X / r[0]) ** 2 + (Y / r[1]) ** 2 + (Z / r[2]) ** 2); return g > 1e-9 ? k * (k - 1) / g : -m; }, ...c, max(...r));
};
const mix = (k, ...f) => {
  const n = f.length, B = f.map(g => g.b), all = B.every(Boolean), F = 7 + k, c = all ? [0, 1, 2].map(j => B.reduce((a, b) => a + b[j], 0) / n) : null;
  const m = (x, y, z) => {
    let d = 1e9; for (let i = 0; i < n; i++) {
      const b = B[i]; if (b) { const p = x - b[0], q = y - b[1], r = z - b[2], s = p * p + q * q + r * r, R = b[3] + F; if (s > R * R) { const e = sqrt(s) - b[3]; if (e < d) d = e; continue; } }
      const e = f[i](x, y, z), h = max(k - abs(d - e), 0) / k; d = min(d, e) - h * h * k * 0.25;
    } return d;
  };
  return all ? ball(m, ...c, max(...B.map(b => hypot(b[0] - c[0], b[1] - c[1], b[2] - c[2]) + b[3])) + k) : m;
};
const chain = (pts, r0, r1, k = 3) => mix(k, ...pts.slice(1).map((p, i) => cone(pts[i], p, r0 + (r1 - r0) * i / (pts.length - 1), r0 + (r1 - r0) * (i + 1) / (pts.length - 1))));
const up = (f, h) => (x, y, z) => max(f(x, y, z), h - y);                      // срез снизу: стоит на земле

/** крошки в воздухе (объём меньше 9) и пустоты внутри (объём с минусом) убираем: слайсеру они только мешают */
function clean(M, m) {
  const g = m.getMesh(), T = g.triVerts, V = g.vertProperties, n = g.numProp, up = new Int32Array(V.length / n).map((_, i) => i), root = (i) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; };
  for (let j = 0; j < T.length; j += 3) { const a = root(T[j]); up[root(T[j + 1])] = a; up[root(T[j + 2])] = a; }
  const vol = new Map(); for (let j = 0; j < T.length; j += 3) { const a = T[j] * n, b = T[j + 1] * n, c = T[j + 2] * n, r = root(T[j]); vol.set(r, (vol.get(r) || 0) + (V[a] * (V[b + 1] * V[c + 2] - V[b + 2] * V[c + 1]) - V[a + 1] * (V[b] * V[c + 2] - V[b + 2] * V[c]) + V[a + 2] * (V[b] * V[c + 1] - V[b + 1] * V[c])) / 6); }
  if (vol.size < 2 || ![...vol.values()].some(v => v < 9)) return m; const keep = []; for (let j = 0; j < T.length; j += 3) if (vol.get(root(T[j])) >= 9) keep.push(T[j], T[j + 1], T[j + 2]);
  if (!keep.length) return m; const w = new M.Mesh({ numProp: n, vertProperties: V, triVerts: new Uint32Array(keep) }); return new M.Manifold(w);
}
export function toolkit(M, t, q = 1) {
  const { Manifold, CrossSection } = M;
  /** поле → сетка; box = [x0, y0, z0, x1, y1, z1], e — шаг */
  const mesh = (f, box, e = 2.2, tol = -1) => clean(M, Manifold.levelSet((p) => -f(p[0], p[1], p[2]), { min: box.slice(0, 3), max: box.slice(3) }, e * q, 0, tol).simplify(0.03));
  const Y = (m) => m.rotate([-90, 0, 0]);                                       // из «z вверх» в «y вверх»
  const cyl = (h, a, b = a, n = 32) => Y(Manifold.cylinder(h, a, b, n));
  const box = (x, y, z) => Manifold.cube([x, y, z]).translate([-x / 2, 0, -z / 2]);
  const lathe = (prof, n = 40) => Y(Manifold.revolve([[...prof, [0, prof[prof.length - 1][1]], [0, prof[0][1]]]], n));     // профиль [r, h] снизу вверх
  const flat = (poly, h) => Manifold.extrude(Array.isArray(poly[0][0]) ? poly : [poly], h).translate([0, 0, -h / 2]).rotate([0, 90, 0]);      // контур (z, y) толщиной h вдоль x: смотрит на лампу боком
  const add = (...l) => Manifold.union(l.flat());
  const ring = (n, r, f, a0 = 0) => Array.from({ length: n }, (_, i) => { const a = a0 + i / n * TAU; return f(i, a).rotate([0, -a / D, 0]).translate([r * cos(a), 0, r * sin(a)]); });
  /** стрельчатая арка в плоскости (z, y): верх острый, 45° и круче — печатается без опор */
  const arch = (w, h, d) => { const p = [], s = h - w * 0.95; for (let i = 0; i <= 8; i++) { const a = i / 8; p.push([w / 2 * (1 - a * a * 0.4 - a * 0.6), s + w * 0.95 * (a * (1.35 - 0.35 * a))]); } return flat([[-w / 2, 0], [w / 2, 0], ...p, ...p.slice(0, -1).reverse().map(([x, y]) => [-x, y])], d); };
  return { M, Manifold, CrossSection, t, mesh, Y, cyl, box, lathe, flat, add, ring, arch };
}

/* ── звери: один генератор, вид задают пропорции, позу и мелочи — случай ── */
const BEAST = {
  lion: { L: 40, H: 35, c: 13, h: 10, neck: [10, 15, 9.5], head: 9, sn: [5.6, 5.8], ear: ['round', 4], tail: 'tuft', mane: 'lion', leg: 4.4, pose: ['sit', 'lie', 'walk', 'stand', 'roar'], col: ['lion', 'mane', 'dark'] },
  lioness: { L: 40, H: 33, c: 11, h: 9.6, neck: [10, 12, 8], head: 8.4, sn: [7.5, 5], ear: ['round', 4], tail: 'tuft', leg: 4, pose: ['sit', 'lie', 'stand'], col: ['lion', 'mane', 'dark'] },
  cub: { L: 27, H: 23, c: 9.4, h: 9, neck: [7, 9, 7.5], head: 9.6, sn: [5.5, 4.4], ear: ['round', 4.4], tail: 'tuft', leg: 4, pose: ['sit', 'lie', 'stand'], col: ['lion', 'mane', 'dark'] },
  horse: { L: 42, H: 52, c: 11.5, h: 11, neck: [17, 27, 6.6], head: 6.8, sn: [16, 4.6], ear: ['point', 5], tail: 'horse', mane: 'horse', leg: 3.6, pose: ['walk', 'stand', 'rear'], col: ['horse', 'dark', 'dark'] },
  wolf: { L: 36, H: 36, c: 10, h: 8.4, neck: [11, 13, 7.6], head: 7.6, sn: [11, 3.8], ear: ['point', 7], tail: 'bush', leg: 3.6, pose: ['sit', 'stand', 'walk', 'howl'], col: ['wolf', 'pale', 'dark'] },
  dog: { L: 32, H: 30, c: 9.6, h: 8.6, neck: [9, 13, 6.6], head: 8, sn: [8.5, 4.4], ear: ['drop', 7], tail: 'up', leg: 3.7, pose: ['sit', 'stand', 'lie'], col: ['horse', 'pale', 'dark'] },
  cat: { L: 26, H: 23, c: 8.4, h: 8.6, neck: [6, 11, 6], head: 8.4, sn: [4.4, 3.6], ear: ['point', 7], tail: 'long', leg: 3.4, pose: ['sit', 'sit', 'lie'], col: ['cat', 'pale', 'dark'] },
  deer: { L: 34, H: 46, c: 9.4, h: 8.6, neck: [12, 22, 5.2], head: 6, sn: [10.5, 3.5], ear: ['side', 7], tail: 'stub', horn: 'antler', leg: 3.1, pose: ['stand', 'walk', 'lie'], col: ['deer', 'pale', 'dark'] },
  gazelle: { L: 31, H: 44, c: 8.6, h: 8, neck: [10, 23, 4.6], head: 5.6, sn: [9, 3.2], ear: ['side', 7], tail: 'stub', horn: 'spire', leg: 3, pose: ['stand', 'walk', 'lie'], col: ['deer', 'dark', 'dark'] },
  lamb: { L: 25, H: 25, c: 12, h: 12, neck: [8, 9, 6.4], head: 6.6, sn: [6.6, 4], ear: ['drop', 6], tail: 'stub', mane: 'wool', leg: 3.4, pose: ['stand', 'lie', 'stand'], col: ['pale', 'dark', 'dark'] },
  bear: { L: 38, H: 31, c: 14.5, h: 14, neck: [9, 8, 10.4], head: 10, sn: [8, 5], ear: ['round', 4.4], tail: 'stub', leg: 6.2, pose: ['sit', 'walk', 'stand'], col: ['bear', 'pale', 'dark'] },
  camel: { L: 40, H: 52, c: 11.4, h: 10, neck: [22, 12, 5.2], head: 6, sn: [9, 4], ear: ['round', 2.6], tail: 'tuft', horn: 'hump', leg: 3.6, pose: ['lie', 'stand', 'walk'], col: ['camel', 'mane', 'dark'] },
};
/** goal: pose — поза, drink — высота миски, к которой опущена морда, mono — без мелких пятнышек. Возвращает части и точки, за которые можно взяться */
export function beast(K, kind, R, goal = {}) {
  const b = BEAST[kind], pick = (a) => a[floor(R() * a.length)], v = (x, d = 0.1) => x * (1 + (R() * 2 - 1) * d), pose = goal.pose && !b.pose.includes(goal.pose) ? pick(b.pose.filter(q => goal.drink ? q === 'stand' || q === 'lie' : q !== 'rear')) || 'stand' : goal.pose || pick(b.pose), low = max(b.leg, K.t * 0.62);
  const L = v(b.L), H = v(b.H, 0.07), rc = v(b.c, 0.07), rh = v(b.h, 0.07), w = rc * 0.56, body = [], hair = [], dots = [];
  let sh = [L / 2, H, 0], hip = [-L / 2, H * 0.97, 0], nk = b.neck.slice();
  const leg = (sx, sy, z, fx, bend, r) => { const k = [(sx + fx) / 2 + bend, sy * 0.47, z]; body.push(cone([sx, sy, z * 0.8], k, r * 1.75, r * 1.05), cone(k, [fx, r * 0.9, z], r * 1.05, r * 0.92), egg([fx + r * 0.7, r * 0.75, z], [r * 1.65, r * 0.95, r * 1.12])); };
  if (pose === 'sit') {
    hip = [-L * 0.3, rh * 1.02, 0]; sh = [L * 0.2, H * 1.02, 0]; body.push(cone(hip, sh, rh * 1.06, rc * 0.92), cone([hip[0] + L * 0.18, hip[1] + H * 0.32, 0], sh, rc * 1.02, rc * 0.98));
    for (const s of [-1, 1]) { body.push(egg([hip[0] + L * 0.1, rh * 0.95, s * rh * 0.62], [rh * 1.12, rh * 0.98, rh * 0.62], 20), egg([hip[0] + L * 0.42, low * 0.8, s * rh * 0.8], [low * 2.5, low * 0.95, low * 1.15])); leg(sh[0] + 1, sh[1] * 0.93, s * w * 0.85, sh[0] + L * 0.1 + R() * 2, 1, low); }
  } else if (pose === 'lie') {
    hip = [-L / 2, rh * 0.94, 0]; sh = [L / 2, rc * 1.05, 0]; body.push(cone(hip, sh, rh, rc));
    for (const s of [-1, 1]) { body.push(egg([hip[0] + 2, rh * 0.82, s * rh * 0.72], [rh * 1.2, rh * 0.86, rh * 0.6], 12), egg([hip[0] + rh * 1.25, low * 0.75, s * rh * 0.98], [low * 2.6, low * 0.9, low * 1.1]), cone([sh[0] - 2, rc * 0.7, s * w * 0.9], [sh[0] + v(17, 0.25), low * 0.92, s * w * (0.7 + R() * 0.3)], low * 1.6, low * 0.98)); }
  } else if (pose === 'rear') {
    hip = [-L * 0.26, H * 0.78, 0]; sh = [L * 0.24, H * 1.28, 0]; body.push(cone(hip, sh, rh, rc)); nk = [nk[0] * 0.5, nk[1] * 1.08, nk[2]];
    for (const s of [-1, 1]) { leg(hip[0] - 1, hip[1], s * w, hip[0] + 4 + s * 4, -7, low * 1.15); const kx = sh[0] + v(15, 0.2), ky = sh[1] - 2 + s * 4; body.push(cone([sh[0] + 4, sh[1] - 5, s * w * 0.8], [kx, ky, s * w], low * 1.7, low * 1.05), cone([kx, ky, s * w], [kx + 3, ky - 11, s * w], low * 1.02, low * 0.95)); }
  } else {
    body.push(cone(hip, sh, rh, rc), egg([0, H - 1, 0], [L * 0.45, rh * 0.92, rh * 0.8])); const st = pose === 'walk' || pose === 'roar' ? v(8.5, 0.35) : 2, ph = R() < 0.5 ? 1 : -1;
    for (const s of [-1, 1]) { leg(sh[0], H * 0.94, s * w, sh[0] + 1 + s * ph * st, 1.5, low); leg(hip[0], H * 0.94, s * w, hip[0] - 2 - s * ph * st, -3.6, low * 1.06); }
  }
  // шея, голова, морда; поворот головы — случай
  const roar = pose === 'roar' || pose === 'howl', lift = (R() - 0.3) * 6 + (pose === 'howl' ? 7 : 0), turn = goal.drink ? 0 : (R() * 2 - 1) * 34, hd = [sh[0] + nk[0], sh[1] + nk[1] + lift, 0], ct = cos(turn * D), stt = sin(turn * D), pit = goal.drink ? -0.62 : pose === 'howl' ? 0.95 : roar ? 0.2 : -0.22;
  const hr = v(b.head, 0.06), [sl, sr] = b.sn; if (goal.drink) { hd[0] = sh[0] + max(rc + hr * 0.5, hypot(nk[0], nk[1]) * 0.88); hd[1] = goal.drink + sl * 0.62 + hr * 0.42; }
  const at = (f, u, s) => [hd[0] + f * ct - s * stt, hd[1] + u, f * stt + s * ct];
  body.push(cone([sh[0] - 2, sh[1] + 1, 0], hd, rc * 0.86, nk[2]), cone(hd, hd, hr), cone(at(hr * 0.42, -hr * 0.1, 0), at(hr * 0.42 + sl, sl * pit - hr * 0.12, 0), sr * 1.15, sr));
  if (roar && kind === 'lion') body.push(cone(at(hr * 0.4, -hr * 0.5, 0), at(hr * 0.3 + sl * 0.85, -hr * 1.02, 0), sr * 0.85, sr * 0.6));
  if (!roar && sl < 9 && pose !== 'rear' && !goal.drink) (b.mane === 'lion' ? hair : body).push(cone(at(hr * 0.42 + sl * 0.72, sl * pit - hr * 0.12 - sr * 0.42, 0), [sh[0] + rc * 0.42, hd[1] - hr * 0.5 - sl - sr * 1.5, 0], sr * 0.72, sr * (b.mane === 'lion' ? 1.35 : 1.1)));
  if (!goal.mono) dots.push(cone(at(hr * 0.5 + sl + sr * 0.55, sl * pit + sr * 0.25, 0), at(hr * 0.5 + sl + sr * 0.55, sl * pit + sr * 0.25, 0), max(sr * 0.52, K.t * 0.6)));
  const [et, er] = b.ear;
  for (const s of [-1, 1]) {
    if (et === 'round') body.push(egg(at(-hr * 0.1, hr * 0.86, s * hr * 0.68), [er * 0.72, er, er], 0, -turn));
    if (et === 'point') body.push(cone(at(-hr * 0.1, hr * 0.6, s * hr * 0.56), at(-hr * 0.12, hr * 0.7 + er, s * hr * 0.74), er * 0.52, max(0.9, K.t * 0.42)));
    if (et === 'drop') body.push(cone(at(-hr * 0.1, hr * 0.62, s * hr * 0.8), at(0, hr * 0.62 - er, s * (hr * 0.8 + er * 0.42)), er * 0.38, er * 0.42));
    if (et === 'side') body.push(cone(at(-hr * 0.2, hr * 0.6, s * hr * 0.6), at(-hr * 0.4, hr * 0.6 + er * 0.85, s * (hr * 0.6 + er * 0.75)), er * 0.27, max(1, K.t * 0.45)));
  }
  // хвост
  const tb = [hip[0] - rh * 0.72, hip[1] + rh * 0.35, 0], sw = (R() * 2 - 1) * 12, lw = max(1.7, K.t * 0.6), ground = pose === 'sit' || pose === 'lie';
  if (b.tail === 'tuft' || b.tail === 'long') {
    const e = ground ? [[tb[0] - 7, lw + 3, sw * 0.4], [tb[0] - 6 + abs(sw) * 0.5, lw * 1.2, rh * 1.1 * (sw < 0 ? -1 : 1)], [tb[0] + 15, lw * 1.3, rh * 1.75 * (sw < 0 ? -1 : 1)]] : [[tb[0] - 6, tb[1] - 7, sw * 0.3], [tb[0] - 8, tb[1] - 17, sw * 0.6], [tb[0] - 13, tb[1] - 24, sw]];
    body.push(chain([tb, ...e], lw * 1.35, lw)); if (b.tail === 'tuft') { const l = e[2]; hair.push(egg([l[0], max(l[1], 3.2), l[2]], [4.6, 3.2, 3.2], ground ? 0 : 35)); }
  } else if (b.tail === 'bush') body.push(chain(ground ? [tb, [tb[0] - 9, 5, sw * 0.5], [tb[0] - 6, 4.2, sw + 9]] : [tb, [tb[0] - 8, tb[1] - 8, sw * 0.4], [tb[0] - 11, tb[1] - 20, sw * 0.6]], 3.4, 4.6));
  else if (b.tail === 'horse') hair.push(chain([[tb[0] + 10, tb[1] - 3, 0], [tb[0] + 3, tb[1], 0], [tb[0] - 6, tb[1] - 2, sw * 0.3], [tb[0] - 10, tb[1] - 17, sw * 0.6], [tb[0] - 10, tb[1] - 29, sw * 0.8]], 3, 4));
  else if (b.tail === 'up') body.push(chain([tb, [tb[0] - 6, tb[1] + 7, sw * 0.3], [tb[0] - 4, tb[1] + 14, sw * 0.4]], 2.8, lw));
  else body.push(egg(tb, [4.4, 3.6, 3.4], 30));
  // грива, шерсть, рога, горбы
  if (b.mane === 'lion') { const n = 9 + floor(R() * 5), big = v(1, 0.12), rr = hr * 1.66 * big, ph = R() * TAU; hair.push(egg([hd[0] - hr * 0.3 * ct, hd[1] - hr * 0.05, -hr * 0.3 * stt], [hr * 0.98 * big, rr, rr], 0, -turn), egg([sh[0] + nk[0] * 0.3, sh[1] + nk[1] * 0.22, 0], [rc * 0.95, rc * 1.12, rc * 0.98], -25)); for (let i = 0; i < n; i++) { const a = ph + i / n * TAU, u = sin(a), s = cos(a); if (u < -0.75) continue; hair.push(cone([hd[0] - hr * 0.42 * ct - s * rr * 0.55 * stt, hd[1] + u * rr * 0.6, -hr * 0.42 * stt + s * rr * 0.55 * ct], [hd[0] - hr * 0.8 * ct - s * rr * 1.12 * stt, hd[1] + u * rr * 1.18, -hr * 0.8 * stt + s * rr * 1.12 * ct], hr * 0.5, hr * 0.24)); } }
  if (b.mane === 'horse') for (let i = 0; i <= 5; i++) { const q = i / 5, x = sh[0] - 5 + (hd[0] - sh[0]) * q, y = sh[1] + rc * 0.6 + (hd[1] + hr * 0.5 - sh[1] - rc * 0.6) * q; hair.push(cone([x + 1, y + 1.6, 0], [x - 5, y - 3.5 + R() * 2, (R() - 0.5) * 4], 3, 2.4)); }
  const wool = b.mane === 'wool' ? (() => { const f1 = mix(4, cone([hip[0] - 1, hip[1] + 1, 0], sh, rh * 1.3, rc * 1.24), cone([sh[0], sh[1] + 2, 0], [hd[0] - hr * 0.7, hd[1] + 1, 0], rc * 0.8, hr * 0.85)), p = R() * 9; return (x, y, z) => max(f1(x, y, z) - 2.4 * abs(sin(x * 0.42 + p) * sin(y * 0.42 + 1) * sin(z * 0.42 + 2)), low * (pose === 'lie' ? 0.7 : 2.6) - y); })() : null;
  if (b.horn === 'antler') for (const s of [-1, 1]) { const g = (f, u, o) => at(f, hr * 0.7 + u, s * o), hw = max(1.5, K.t * 0.56), sp = v(1, 0.15); hair.push(chain([g(-1, 0, 2.4), g(-5, 10 * sp, 6), g(-3, 21 * sp, 11), g(1, 29 * sp, 11)], hw * 1.15, hw), cone(g(-5, 10 * sp, 6), g(3, 18 * sp, 6.5), hw, hw * 0.9), cone(g(-3, 21 * sp, 11), g(-9, 29 * sp, 13), hw, hw * 0.9)); }
  if (b.horn === 'spire') for (const s of [-1, 1]) hair.push(chain([at(-0.6, hr * 0.7, s * 2), at(-4, hr + 8, s * 3.6), at(-3, hr + 17, s * 4.6)], max(1.5, K.t * 0.6), max(1.1, K.t * 0.5)));
  if (b.horn === 'hump') { const two = R() < 0.6; for (const x of two ? [-9, 9] : [0]) body.push(cone([x, (hip[1] + sh[1]) / 2 + rc * 0.4, 0], [x - 1, (hip[1] + sh[1]) / 2 + rc * (two ? 1.7 : 1.95), 0], two ? 7.5 : 10.5, 3.4)); }
  const top = max(hd[1] + hr * 2 + (b.horn ? 42 : 12), hip[1] + rh + 24, sh[1] + rc * 1.6 + 18, 40), B = [-L / 2 - 36, 0, -rc - 26, L / 2 + 50, top, rc + 26], [c1, c2, c3] = b.col, out = [{ c: c1, m: K.mesh(up(mix(3.4, ...body), 0), B, 1.9) }];
  if (hair.length) out.push({ c: c2, m: K.mesh(up(mix(2.6, ...hair), 0), B, 1.9) });
  if (wool) { out[0].c = 'dark'; out.push({ c: c1, m: K.mesh(up(wool, 0), B, 1.9) }); }
  if (dots.length) out.push({ c: c3, m: K.mesh(up(dots[0], 0), B, 1.4) }); if (!goal.pose) return out;
  const bk = [(hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2 + max(rh, rc) * 0.96, 0]; if (b.horn === 'hump') bk[1] += rc * 0.5; return { parts: out, back: bk, neck: [sh[0] + nk[0] * 0.2, sh[1] + rc * 0.95, 0], muzzle: at(hr * 0.42 + sl, sl * pit - hr * 0.12, 0), head: hd, chest: sh, side: [0, 0, rc], top: max(hd[1] + hr * 1.9 + (b.horn && b.horn !== 'hump' ? 26 : 0), bk[1] + 1), len: L + rh + rc };
}

/* ── птицы ── */
/** поднятое крыло: S — плечо, side — сторона, W — размах, ch — ширина у тела, lift — подъём (круче 50° — печатается без опор) */
const wing = (S, side, W, ch, lift, sweep, w, n) => {
  const nr = (v) => { const l = hypot(...v); return v.map(q => q / l); }, a = lift * D, U = nr([sweep, sin(a), side * cos(a)]), b0 = [-1, -0.1, side * 0.12], q0 = b0[0] * U[0] + b0[1] * U[1] + b0[2] * U[2], B = nr(b0.map((v, i) => v - q0 * U[i])), N = [U[1] * B[2] - U[2] * B[1], U[2] * B[0] - U[0] * B[2], U[0] * B[1] - U[1] * B[0]];
  return (x, y, z) => { const p = x - S[0], q = y - S[1], r = z - S[2], u = (p * U[0] + q * U[1] + r * U[2]) / W, b = p * B[0] + q * B[1] + r * B[2], v = p * N[0] + q * N[1] + r * N[2], c = max(0, min(1, u)), f = pow(abs(sin(PI * (c * n + b / ch * 0.35))), 0.55), lead = -ch * 0.2 * sin(PI * min(1, c * 1.2)) + ch * 0.62 * pow(c, 4), tail = ch * (1 - 0.36 * c) * (0.84 + 0.16 * f); return hypot(max(0, -u * W, (u - 1) * W, lead - b, b - tail), v) - w * (1.25 - 0.4 * c) + (b > ch * 0.3 ? 0.7 * (1 - f) : 0); };
};
const BIRD = {
  dove: { l: 15, w: 9, neck: [9, 8], head: 6, beak: 5, tail: [17, 8], wing: 32, col: ['white', 'white', 'orange'] },
  eagle: { l: 16, w: 10, neck: [7, 13], head: 6.8, beak: 8, hook: 1, tail: [17, 9], wing: 46, col: ['bear', 'bear', 'yellow'], pale: 1 },
  falcon: { l: 14, w: 8.4, neck: [6, 11], head: 6.4, beak: 5.6, hook: 1, tail: [20, 6], wing: 42, col: ['wolf', 'wolf', 'yellow'] },
  bird: { l: 12, w: 8, neck: [7, 7], head: 6, beak: 6, tail: [16, 5], wing: 24, col: ['bird', 'bird', 'dark'] },
  swallow: { l: 12.5, w: 7, neck: [8, 5], head: 5.4, beak: 5, tail: [22, 9], fork: 1, wing: 38, col: ['night', 'night', 'red'] },
  gull: { l: 15, w: 8.4, neck: [9, 7], head: 5.8, beak: 8, tail: [15, 6], wing: 40, col: ['white', 'grey', 'orange'] },
  swan: { l: 21, w: 12, neck: null, head: 5.4, beak: 8, tail: [12, 7], wing: 26, col: ['white', 'white', 'orange'] },
  owl: { l: 13, w: 11.6, neck: [2, 17], head: 11, beak: 4, hook: 1, tail: [13, 7], wing: 0, col: ['bear', 'bear', 'yellow'] },
};
function bird(K, kind, R, y0 = 0) {
  const b = BIRD[kind], v = (x, d = 0.1) => x * (1 + (R() * 2 - 1) * d), open = kind !== 'owl' && kind !== 'swan' && R() < 0.55, pit = kind === 'owl' ? 74 : kind === 'swan' ? 8 : 42 + R() * 16, ca = cos(pit * D), sa = sin(pit * D), l = v(b.l), w = v(b.w), body = [], feather = [], bk = [], tw = max(1.5, K.t * 0.55);
  const c = [0, y0 + max(w * 0.9, l * sa * 0.75) + (kind === 'swan' ? -1.5 : 2.5), 0], P = (f, u, s) => [c[0] + f * ca - u * sa, c[1] + f * sa + u * ca, s];
  body.push(egg(c, [l, w, w * 0.94], pit));
  let hd;
  if (kind === 'swan') { const h = v(33, 0.15); hd = [c[0] + l * 0.98, c[1] + h, 0]; body.push(chain([[c[0] + l * 0.6, c[1] + 2, 0], [c[0] + l * 1.12, c[1] + h * 0.3, 0], [c[0] + l * 0.82, c[1] + h * 0.68, 0], hd], 5.4, 3.7)); } else { hd = [c[0] + l * 0.55 * ca + b.neck[0] * 0.55, c[1] + l * 0.55 * sa + b.neck[1] * 0.75, 0]; body.push(cone(P(l * 0.35, 0, 0), hd, w * 0.82, b.head * 0.84)); }
  const head = [cone(hd, hd, v(b.head, 0.06))];
  bk.push(cone([hd[0] + b.head * 0.7, hd[1] - 0.6, 0], [hd[0] + b.head * 0.7 + b.beak, hd[1] - (b.hook ? 3.4 : 1.6), 0], max(2.5, tw), tw * 0.72));
  if (kind === 'owl') for (const s of [-1, 1]) { head.push(cone([hd[0], hd[1] + 6, s * 6], [hd[0] - 0.5, hd[1] + 14, s * 8.6], 3.4, tw * 0.8)); bk.push(egg([hd[0] + 8.6, hd[1] + 1.6, s * 4.3], [2.4, 3.4, 3.4])); }
  // хвост — веер перьев, у ласточки вилкой
  const [tl, tn] = b.tail; for (let i = -2; i <= 2; i++) { const a = i / 2, s = b.fork ? 0.62 + abs(a) * 0.55 : 1 - abs(a) * 0.1; feather.push(cone(P(-l * 0.6, 0, a * 2), P(-l * 0.72 - tl * s, 1.2, a * tn), 3, max(2, tw))); }
  // крылья: сложены вдоль тела или подняты вверх (так они печатаются без опор)
  if (open) { const lift = 56 + R() * 14, sweep = -0.15 - R() * 0.35, n = 5 + floor(R() * 3); for (const s of [-1, 1]) feather.push(wing(P(l * 0.42, w * 0.4, s * w * 0.62), s, b.wing * v(1, 0.08), l * 1.5, lift, sweep, max(1.5, K.t * 0.6), n)); } else if (b.wing) for (const s of [-1, 1]) { feather.push(egg(P(-l * 0.2, w * 0.1, s * w * 0.8), [l * 1.02, w * 0.66, w * 0.34], pit - 5, s * 5), cone(P(-l * 0.6, 0, s * w * 0.66), P(-l * 1.35, 1, s * w * 0.42), 3.4, tw)); if (kind === 'swan') feather.push(egg([c[0] - l * 0.25, c[1] + w * 0.8, s * w * 0.62], [l * 0.9, w * 0.72, w * 0.36], 24, s * 9)); }
  else for (const s of [-1, 1]) feather.push(egg(P(-1, 0, s * w * 0.84), [l * 0.98, w * 0.62, w * 0.3], pit));
  if (kind !== 'swan') for (const s of [-1, 1]) bk.push(cone([c[0] + 1, c[1] - w * 0.5, s * w * 0.4], [c[0] + 2, y0 + 1, s * w * 0.42], max(2.2, tw), max(2, tw)));
  const s = b.wing + 34, B = [-l - tl - 14, 0, -s, l + 44, c[1] + b.wing + 62, s], lo = min(y0, 0), [c1, c2, c3] = b.col;
  const out = [{ c: c1, m: K.mesh(up(mix(3, ...body, ...(b.pale ? [] : head)), lo), B, 1.8) }, { c: c2 === c1 ? c1 : c2, m: K.mesh(up(mix(1.6, ...feather), lo), B, 1.8) }, { c: c3, m: K.mesh(up(mix(0.6, ...bk), lo), B, 1.4) }];
  if (b.pale) out.push({ c: 'white', m: K.mesh(mix(3, ...head, cone(hd, P(l * 0.5, 2, 0), b.head * 0.95, w * 0.62)), B, 1.8) });
  return out;
}

/* ── цветы ── */
/** роза: лепестки — одна закрученная стенка, она раскрывается кверху и кончается волной */
function roseHead(K, R, x, y, z, rad, tint = 'rose') {
  const H = rad * (1.12 + R() * 0.3), N = max(1.6, rad * 0.9 / max(K.t * 1.75, 4.4)), ph = R() * TAU, np = 1.25 + R() * 0.35, w = K.t * 0.62, op = 0.34 + R() * 0.12, dr = 0.55 + R() * 0.25;
  const f = (X, Y, Z) => {
    const h = max(0, min(1.15, Y / H)), fl = op + (1 - op) * pow(h, 0.72), r = hypot(X, Z), a = atan2(Z, X) / TAU, sc = fl * rad; let best = 1e9;
    for (let m = 0; m <= N + 1; m++) { const u = m + ((a + ph) % 1 + 1) % 1; if (u > N) break; const q = u / N, rr = q * sc * 0.97, lobe = pow(abs(sin(PI * u * np)), 0.45), top = H * (1 - 0.42 * q * q) * (0.8 + 0.2 * lobe) + (q > 0.7 ? 0 : 1), curl = q > 0.55 ? (q - 0.55) * dr * max(0, h - 0.55) * rad : 0, d = hypot(r - rr - curl, max(0, Y - top)) - w; if (d < best) best = d; }
    return min(best, max(hypot(X, Z) - (0.24 + 0.5 * h) * rad, Y - H * 0.4));
  }, m = K.mesh(up(f, 0), [-rad * 1.5, 0, -rad * 1.5, rad * 1.5, H * 1.2, rad * 1.5], min(1.5, K.t * 0.56)).translate([x, y, z]);
  const cup = K.mesh(mix(2, egg([0, 0, 0], [rad * 0.36, rad * 0.26, rad * 0.36]), ...Array.from({ length: 5 }, (_, i) => { const a = i / 5 * TAU + ph; return cone([0, 0, 0], [cos(a) * rad * 0.66, rad * 0.42, sin(a) * rad * 0.66], rad * 0.14, max(1.2, K.t * 0.5)); })), [-rad, -rad * 0.4, -rad, rad, rad * 0.8, rad], 1.8).translate([x, y, z]);
  return [{ c: tint, m }, { c: 'leaf', m: cup }];
}
/** лист или лепесток: выгнутая пластина от точки (0,0,0) в сторону az, наклон lean от вертикали */
const blade = (az, lean, len, wid, w, curl = 0.12, r0 = 0) => {
  const ca = cos(az), sa = sin(az), cl = cos(lean), sl = sin(lean), hy = len * cl, um = r0 + len * (sl + curl) / 2;
  return ball((X, Y, Z) => { const u = X * ca + Z * sa, s = -X * sa + Z * ca, h = max(0, min(1, Y / hy)), mid = r0 + len * (sl * h + curl * h * h), hw = wid * pow(max(0.02, sin(PI * min(1, 0.1 + 0.9 * h))), 0.75) * (h > 0.94 ? 0.75 : 1), cup = s * s / (wid * 3.2); return hypot((u - mid + cup) * cl, max(0, abs(s) - hw + w, Y - hy + w)) - w; }, ca * um, hy / 2, sa * um, hypot(len * (sl + curl), hy) / 2 + wid * 1.3 + w + 2);
};
const moved = (f, x, y, z) => ball((X, Y, Z) => f(X - x, Y - y, Z - z), f.b[0] + x, f.b[1] + y, f.b[2] + z, f.b[3]);
function petals(K, R, kind, x, y, z, s) {
  const w = K.t * 0.6, L = { tulip: [[3, 7, 1, 0.62, 0.02], [3, 10, 1.02, 0.62, 0.02]], lily: [[3, 30, 1.05, 0.4, 0.2], [3, 24, 0.96, 0.42, 0.16]], lotus: [[8, 41, 0.86, 0.42, 0.06], [7, 26, 0.96, 0.42, 0.04], [5, 11, 1, 0.42, 0]], jasmine: [[5, 41, 0.8, 0.44, 0.1]], poppy: [[4, 38, 0.86, 0.78, 0.04], [3, 22, 0.8, 0.74, 0]] }[kind] || [], ph = R() * TAU, fs = [], len = s * (1 + R() * 0.12);
  L.forEach(([n, lean, q, wd, curl], j) => { for (let i = 0; i < n; i++) fs.push(blade(ph + (i + j * 0.5) / n * TAU, (lean + (R() - 0.5) * 5) * D, len * q, len * wd * 0.62, w, curl, s * 0.1)); });
  const B = [-s * 1.25, 0, -s * 1.25, s * 1.25, s * 1.3, s * 1.25], tint = { tulip: 'tulip', lily: 'white', lotus: 'pink', jasmine: 'white', poppy: 'red' }[kind];
  const out = [{ c: tint, m: K.mesh(up(mix(0.8, ...fs, egg([0, s * 0.08, 0], [s * 0.26, s * 0.2, s * 0.26])), 0), B, min(1.7, K.t * 0.62)).translate([x, y, z]) }];
  if (kind !== 'tulip') out.push({ c: 'yellow', m: K.mesh(mix(1, egg([0, s * 0.22, 0], [s * 0.2, s * 0.22, s * 0.2]), ...(kind === 'lily' ? [0, 1, 2].map(i => cone([0, 0, 0], [cos(i * 2.1) * s * 0.16, s * 0.72, sin(i * 2.1) * s * 0.16], K.t * 0.5, K.t * 0.72)) : [])), B, 1.6).translate([x, y, z]) });
  return out;
}
/** подсолнух или ромашка: диск смотрит вверх и чуть к свету */
function daisy(K, R, x, y, z, s, sun) {
  const n = 11 + floor(R() * 5), ph = R() * TAU, fs = Array.from({ length: n }, (_, i) => blade(ph + i / n * TAU, 47 * D, s * 0.92, s * 0.3, K.t * 0.6, 0.02, s * 0.2)), B = [-s * 1.3, -2, -s * 1.3, s * 1.3, s, s * 1.3];
  return [{ c: sun ? 'yellow' : 'white', m: K.mesh(up(mix(1, ...fs, cone([0, 0, 0], [0, s * 0.3, 0], s * 0.24, s * 0.44)), 0), B, 1.7).translate([x, y, z]) }, { c: sun ? 'bear' : 'yellow', m: K.mesh(egg([0, s * 0.36, 0], [s * 0.42, s * 0.24, s * 0.42]), B, 1.8).translate([x, y, z]) }];
}
/** куст цветов: стебли выходят из одной точки, расходятся не больше чем на 30° */
function bloom(K, kind, R) {
  const n = 1 + floor(R() * 3), out = [], stem = [], th = max(2, K.t * 0.8), big = kind === 'rose' ? 21 : kind === 'sunflower' ? 22 : 25;
  for (let i = 0; i < n; i++) {
    const a = R() * TAU / n + i / n * TAU, h = (n === 1 ? 52 : 38 + i * 13) * (0.9 + R() * 0.22), lean = n === 1 ? 4 : 13 + R() * 13, x = cos(a) * h * Math.tan(lean * D), z = sin(a) * h * Math.tan(lean * D), s = big * (n === 1 ? 1.18 : 0.92) * (0.88 + R() * 0.24);
    stem.push(chain([[0, 0, 0], [x * 0.3, h * 0.45, z * 0.3], [x, h, z]], th * 1.3, th));
    const L = 1 + floor(R() * 2); for (let j = 0; j < L; j++) { const q = 0.18 + 0.32 * R(), b = blade(R() * TAU, (30 + R() * 12) * D, 17 + R() * 8, 6.4, K.t * 0.58, 0.08), sx = x * 0.3 * q / 0.45, sy = h * q, sz = z * 0.3 * q / 0.45; stem.push(moved(b, sx, sy, sz)); }
    out.push(...(kind === 'rose' ? roseHead(K, R, x, h - 1, z, s) : kind === 'sunflower' || kind === 'daisy' ? daisy(K, R, x, h - 2, z, s * 0.8, kind === 'sunflower') : petals(K, R, kind, x, h - 1, z, s * 1.05)));
  }
  out.push({ c: 'leaf', m: K.mesh(up(mix(1.4, ...stem), 0), [-60, 0, -60, 60, 100, 60], 1.7) }); return out;
}
/** одна большая роза прямо на земле, с листьями вокруг */
function bigRose(K, R) { const s = 31, out = roseHead(K, R, 0, 13, 0, s), n = 3 + floor(R() * 3), ph = R() * TAU; out.push({ c: 'leaf', m: K.mesh(up(mix(1.6, cone([0, 0, 0], [0, 14, 0], 9, 7), ...Array.from({ length: n }, (_, i) => blade(ph + i / n * TAU, (44 + R() * 4) * D, 36, 12, K.t * 0.62, 0.1, 5))), 0), [-52, 0, -52, 52, 46, 52], 1.9) }); return out; }

/* ── люди: без лиц, как статуэтки; одежда до земли, поэтому стоят и печатаются без опор ── */
function person(K, R, { h = 78, kind = 'she', arm = [0, 0], baby = false, tint = 'dress' } = {}) {
  const k = h / 78, V = (x, y, z) => [x * k, y * k, z * k], v = (x, d = 0.1) => x * (1 + (R() * 2 - 1) * d) * k, sway = (R() - 0.5) * 3, robe = [], skin = [], hair = [], wrap = [], kid = kind === 'kid', male = kind === 'he';
  const wide = male ? 9.6 : kid ? 11 : 14.5, folds = 7 + floor(R() * 5), ph = R() * TAU, dep = male ? 0.5 : 1.15, sr = male ? 9.2 : 7.4;
  const cloak = mix(5 * k, cone(V(0, 0, 0), V(sway * 0.4, 40, 0), v(wide), v(male ? 8.4 : 5.8)), cone(V(sway * 0.4, 38, 0), V(sway, 56, 0), v(male ? 8 : 5.8), v(sr * 0.86)), egg(V(sway, 57, 0), [5.6 * k, 4.6 * k, sr * 1.18 * k]));
  robe.push((x, y, z) => cloak(x, y, z) + dep * k * cos(folds * atan2(z, x) + ph) * max(0, 1 - y / (40 * k)));
  const nod = baby ? 3 : (R() - 0.3) * 2.5, hr = kid ? 8.4 : 6.9, hd = V(sway + 1 + nod, 70.5, 0); skin.push(cone(V(sway, 57, 0), hd, 2.9 * k, 3.4 * k), egg(hd, [hr * 0.93 * k, hr * 1.12 * k, hr * 0.9 * k], -8));
  const style = male ? (R() < 0.5 ? 'cap' : 'short') : kid ? (R() < 0.5 ? 'bun' : 'short') : ['scarf', 'bun', 'long'][floor(R() * 3)], H = (x, y, z) => [hd[0] + x * k, hd[1] + y * k, hd[2] + z * k];
  if (style === 'scarf') wrap.push((x, y, z) => max(mix(3 * k, egg(H(-1.4, 0.8, 0), [hr * 1.18 * k, hr * 1.32 * k, hr * 1.16 * k]), cone(H(-1.6, -5, 0), V(sway - 1, 54, 0), 6.6 * k, 8.8 * k))(x, y, z), (x - hd[0]) * 0.94 + (y - hd[1]) * -0.1 - hr * 0.42 * k)); else {
    hair.push((x, y, z) => max(egg(H(-1, 1, 0), [hr * 1.12 * k, hr * 1.24 * k, hr * 1.08 * k])(x, y, z), (x - hd[0]) * 0.8 - (y - hd[1]) * 0.6 - hr * 0.12 * k));
    if (style === 'bun') hair.push(cone(H(-hr * 0.95, hr * 0.62, 0), H(-hr * 0.95, hr * 0.62, 0), 3.7 * k)); if (style === 'long') hair.push(cone(H(-3, 0, 0), V(sway - 5.6, 49, 0), 5.6 * k, 3.6 * k)); if (style === 'cap') wrap.push((x, y, z) => max(cone(H(-0.4, hr * 0.5, 0), H(-0.4, hr * 1.12, 0), hr * 1.02 * k, hr * 0.9 * k)(x, y, z), hd[1] + hr * 0.42 * k - y));
  }
  if (male && R() < 0.45) hair.push(egg(H(3.4, -hr * 0.82, 0), [3.6 * k, 4.4 * k, 4.4 * k]));
  const parts = [], hold = [];
  for (const s of [-1, 1]) {
    const S = V(sway + 0.5, 57, s * sr * 1.02), up1 = arm[s < 0 ? 0 : 1]; let el, hn;
    if (baby) { el = V(sway + 6.4, 44.5, s * 9); hn = V(sway + 12, 47 + s, s * 2.6); } else if (up1 && up1.to) { hn = up1.to; el = [(S[0] + hn[0]) / 2 + 1.5 * k, (S[1] + hn[1]) / 2 - 2.4 * k, (S[2] + hn[2]) / 2 + s * 1.5 * k]; } else { el = V(sway + 1.6, 44, s * (sr + 2.6)); hn = V(sway + 4.4, 33.5, s * (sr + 1.2)); }
    robe.push(cone(S, el, 3.5 * k, 3 * k), cone(el, hn, 3 * k, 2.5 * k)); skin.push(cone(hn, hn, max(2.5 * k, K.t * 0.6)));
  }
  if (baby) { const c = V(sway + 11, 50, 0); hold.push(cone([c[0], c[1] - 1.5 * k, 6 * k], [c[0] + 0.6 * k, c[1] + 1.8 * k, -4.5 * k], 4.3 * k, 4.7 * k)); skin.push(cone([c[0] + 1.2 * k, c[1] + 4.4 * k, -8 * k], [c[0] + 1.2 * k, c[1] + 4.4 * k, -8 * k], 4.3 * k)); robe.push(cone(V(sway + 7, 40, 0), V(sway + 10, 45, 0), 5 * k, 4 * k)); }
  const w = 32 * k, B = [-w, 0, -w - 8 * k, w + 8 * k, 100 * k, w + 8 * k], e = max(1.2, 1.75 * min(1, k * 1.15)), push = (c, l, s) => { if (l.length) parts.push({ c, m: K.mesh(up(mix(s, ...l), 0), B, e) }); };
  push(tint, robe, 2.6 * k); push('skin', skin, 1.2 * k); push(male ? 'dark' : 'hair', hair, 1.4 * k); push(male ? 'pattern' : 'scarf', wrap, 1); push('white', hold, 1); return parts;
}
const shift = (parts, x, y, z, ry = 0, s = 1) => parts.map(p => ({ ...p, m: p.m.scale(s).rotate([0, ry, 0]).translate([x, y, z]) }));
function people(K, kind, R) {
  const kidH = 40 + R() * 10, gap = 20 + R() * 3;
  if (kind === 'mother' && R() < 0.5) return person(K, R, { baby: true });
  const pair = (h1, h2, k1, k2, t1, t2) => { const hy = min(h1 * 0.5, h2 * 0.86), mid = [3, hy, 0]; return [...shift(person(K, R, { h: h1, kind: k1, tint: t1, arm: [0, { to: [mid[0], hy, gap * 0.5] }] }), 0, 0, -gap / 2), ...shift(person(K, R, { h: h2, kind: k2, tint: t2, arm: [{ to: [mid[0], hy, -gap * 0.5] }, 0] }), 0, 0, gap / 2)].map(p => ({ ...p, m: p.m.rotate([0, 90, 0]) })); };
  if (kind === 'mother') return pair(78, kidH, 'she', 'kid', 'dress', 'kid');
  if (kind === 'father') return pair(82, kidH, 'he', 'kid', 'coat', 'kid');
  if (kind === 'couple') return pair(82, 75, 'he', 'she', 'coat', 'dress');
  const a = pair(82, 75, 'he', 'she', 'coat', 'dress'), c = person(K, R, { h: kidH, kind: 'kid', tint: 'kid' }); return [...a, ...shift(c, 0, 0, 14, -90 + (R() - 0.5) * 30)];   // семья
}

/* ── постройки и предметы ── */
const onion = (r, h, n = 12, q = 0.16) => Array.from({ length: n + 1 }, (_, i) => { const u = i / n; return [max(0.01, r * (u < 0.36 ? 1 + q * sin(u / 0.36 * PI) : cos((u - 0.36) / 0.64 * PI / 2) ** 0.92 * (1 - 0.12 * sin((u - 0.36) / 0.64 * PI)))), h * u]; });
function moonShape(K, r, w, a = 0, th = 6) {        // полумесяц рогами вверх: так у него нет нависаний
  const c = K.CrossSection.circle(r, 56), d = K.CrossSection.circle(r * (1 - w * 0.42), 56).translate([0, r * w]); let m = c.subtract(d).rotate(a);
  return K.flat(m.toPolygons(), th);
}
const starPoly = (n, r, q = 0.42, a = 0) => Array.from({ length: 2 * n }, (_, i) => { const b = PI / 2 + a + i / n * PI, s = i % 2 ? r * q : r; return [cos(b) * s, sin(b) * s]; });
function finial(K, y, s, moon = true) { const t = K.t, l = [K.cyl(s * 1.1, t * 0.62, t * 0.55, 12).translate([0, y - s * 0.25, 0]), K.Manifold.sphere(max(t * 0.85, s * 0.2), 16).translate([0, y + s * 0.18, 0])]; if (moon) l.push(moonShape(K, max(s * 0.5, t * 1.9), 0.62, 0, t * 1.15).translate([0, y + s * 0.5 + max(s * 0.5, t * 1.9), 0])); return K.add(l); }
function mosque(K, R) {
  const { box, cyl, lathe, add, arch, t } = K, W = 40 + R() * 12, Dp = 34 + R() * 8, H = 21 + R() * 7, r = min(W, Dp) * (0.36 + R() * 0.07), dh = r * (1.15 + R() * 0.5), dr = 5 + R() * 5, sharp = 0.08 + R() * 0.14, nm = [1, 2, 2, 4][floor(R() * 4)], mh = H + dr + dh + 6 + R() * 20, mr = max(3.3, t * 1.5), wall = [box(Dp, H, W)], dome = [], cut = [], dark = [];
  wall.push(cyl(dr, r * 1.04, r * 1.0, 36).translate([0, H, 0]), box(Dp + 3, 2.4, W + 3).subtract(box(Dp - 5, 9, W - 5).translate([0, -1, 0])).translate([0, H - 0.2, 0]));
  dome.push(lathe(onion(r, dh, 14, sharp), 44).translate([0, H + dr, 0]), finial(K, H + dr + dh, 9));
  const small = R() < 0.6; if (small) for (const s of [-1, 1]) for (const q of [-1, 1]) { const rs = r * 0.36; wall.push(cyl(3, rs * 1.05, rs, 24).translate([q * (Dp / 2 - rs * 1.2), H, s * (W / 2 - rs * 1.2)])); dome.push(lathe(onion(rs, rs * 1.35, 8, sharp), 24).translate([q * (Dp / 2 - rs * 1.2), H + 3, s * (W / 2 - rs * 1.2)])); }
  const dw = 9 + R() * 3, dhh = H * 0.78; wall.push(box(5, H + 4, dw + 7).translate([Dp / 2 + 1, 0, 0])); cut.push(arch(dw, dhh, 8).translate([Dp / 2 + 4.6, 0, 0])); dark.push(arch(dw + 1, dhh + 0.6, 2.4).translate([Dp / 2 + 0.8, 0, 0]));
  const nw = 2 + floor(R() * 2); for (const s of [-1, 1]) for (let i = 0; i < nw; i++) { const x = ((i + 0.5) / nw - 0.5) * Dp * 0.86; cut.push(arch(5, H * 0.56, 4).rotate([0, 90, 0]).translate([x, H * 0.18, s * W / 2])); dark.push(arch(5.6, H * 0.58, 2).rotate([0, 90, 0]).translate([x, H * 0.17, s * (W / 2 - 2)])); }
  for (let i = 0; i < 2; i++) { const s = i ? 1 : -1; cut.push(arch(5, H * 0.52, 4).translate([Dp / 2, H * 0.2, s * W * 0.34])); dark.push(arch(5.6, H * 0.54, 2).translate([Dp / 2 - 2, H * 0.19, s * W * 0.34])); }
  const spots = [[1, 1], [1, -1], [-1, 1], [-1, -1]].slice(0, nm); for (const [q, s] of spots) {
    const x = q * (Dp / 2 + 1), z = s * (W / 2 + mr * 1.3), b1 = mh * 0.7; wall.push(add(cyl(H * 0.45, mr * 1.5, mr * 1.35, 10), cyl(mh, mr * 1.08, mr * 0.92, 20), cyl(mr * 0.95, mr, mr * 1.8, 20).translate([0, b1, 0]), cyl(2.2, mr * 1.8, mr * 1.8, 20).translate([0, b1 + mr * 0.95 - 0.1, 0])).translate([x, 0, z]));
    dome.push(add(lathe([[mr * 1.22, 0], [mr * 0.95, mr * 1.1], [0.02, mr * 4.2]], 20), finial(K, mr * 4, 6)).translate([x, mh - 0.2, z]));
  }
  return [{ c: 'wall', m: add(wall).subtract(add(cut)) }, { c: 'dome', m: add(dome) }, { c: 'door', m: add(dark) }];
}
function kaaba(K, R) {
  const { box, add, t } = K, s = 38 + R() * 5, h = s * 1.16, steps = [box(s + 9, 3, s + 9)], arcs = [], n = 7 + floor(R() * 4), ra = s * 1.06, a0 = PI * (0.62 + R() * 0.1);
  if (R() < 0.7) for (let i = 0; i < n; i++) { const a = a0 + (TAU - 2 * a0) * i / (n - 1), w = (TAU - 2 * a0) * ra / (n - 1) * 1.04, hh = 17; arcs.push(box(4, hh, w).subtract(K.arch(w * 0.56, hh * 0.74, 9)).rotate([0, -a / D, 0]).translate([ra * cos(a), 0, ra * sin(a)])); }
  const out = [{ c: 'black', m: box(s, h, s).translate([0, 2.8, 0]) }, { c: 'gold', m: add(box(s + 1.2, 5.4, s + 1.2).translate([0, 2.8 + h * 0.66, 0]), box(1.6, h * 0.42, 9).translate([s / 2, 8, s * 0.2]), box(s + 1, max(1.6, t), s + 1).translate([0, 2.8, 0])) }, { c: 'wall', m: add(steps, arcs) }]; return out;
}
function rehal(K, R) {                 // раскрытая книга на подставке: обе створки под 45°
  const w = 25 + R() * 5, L = 36 + R() * 8, th = max(3.4, K.t * 1.3), pg = 3.6, X = (s) => [[-s * w * 0.62, 0], [-s * (w * 0.62 - th * 1.5), 0], [s * w, w * 0.62 + w - th * 0.4], [s * (w - th), w * 0.62 + w]];
  const slab = (a, b, off0, off1) => { const [x0, y0] = a, [x1, y1] = b, l = hypot(x1 - x0, y1 - y0), nx = -(y1 - y0) / l, ny = (x1 - x0) / l; return [[x0 + nx * off0, y0 + ny * off0], [x1 + nx * off0, y1 + ny * off0], [x1 + nx * off1, y1 + ny * off1], [x0 + nx * off1, y0 + ny * off1]]; };
  const ex = (p, d) => { let a = 0; p.forEach(([x, y], i) => { const [q, r] = p[(i + 1) % p.length]; a += x * r - q * y; }); return K.flat(a < 0 ? [...p].reverse() : p, d); }, c0 = [0, w * 0.62], wood = [], page = [], cover = [];
  for (const s of [-1, 1]) { const top = [s * w, w * 1.62], bot = [-s * w * 0.6, 0]; wood.push(ex(slab(bot, top, -th / 2, th / 2), L * 0.72)); const n0 = s > 0 ? 1 : -1; cover.push(ex(slab([c0[0], c0[1] + 1], [top[0] + s * 3, top[1] + 4], n0 * th * 0.5, n0 * (th * 0.5 + K.t * 0.9)), L)); page.push(ex(slab([c0[0], c0[1] + 1], [top[0] + s * 1.4, top[1] + 2.4], n0 * (th * 0.5 + K.t * 0.7), n0 * (th * 0.5 + K.t * 0.9 + pg)), L - 3)); }
  wood.push(K.box(L * 0.72, w * 0.3, w * 0.62)); return [{ c: 'wood', m: K.add(wood) }, { c: 'cover', m: K.add(cover) }, { c: 'white', m: K.add(page) }];
}
function moon(K, R) {                  // полумесяц на облаке или холме, звезда между рогами
  const r = 27 + R() * 5, a = (R() - 0.5) * 36, th = max(7, K.t * 2.4), y = r + 7, st = R() < 0.75, c = moonShape(K, r, 0.56 + R() * 0.12, a, th).translate([0, y, 0]), n = R() < 0.5 ? 5 : 8, rs = 8.5 + R() * 2.5, out = [{ c: 'moon', m: c }];
  if (st) { const sx = sin(-a * D) * r * 0.05; out.push({ c: 'star', m: K.add(K.flat(starPoly(n, rs, n === 5 ? 0.45 : 0.72), th * 0.72).translate([0, y + r * 0.42, sx]), K.cyl(r * 0.8, max(2.2, K.t), max(1.7, K.t * 0.8), 12).translate([0, y - r * 0.42, sx])) }); }
  out.push({ c: R() < 0.5 ? 'white' : 'ground', m: K.mesh(up(mix(5, egg([0, 5, 0], [11, 8, 15]), egg([1, 3, 13], [9, 8, 9]), egg([-1, 3, -13], [9, 7 + R() * 3, 9])), 0), [-24, 0, -34, 24, 20, 34], 2.4) }); return out;
}
function star(K, R) { const n = R() < 0.7 ? 5 : 8, r = 27 + R() * 5, th = max(7, K.t * 2.2), y = r * (n === 5 ? 0.86 : 0.96) + 5, m = n === 5 ? 3 : 2, tr = Array.from({ length: m }, (_, i) => { const a = (i - (m - 1) / 2) * 13, l = 9 + R() * 6; return K.flat(starPoly(5, 6.4, 0.46), th * 0.7).translate([6, 5 + l * 0.5, a * 1.7 + 9]); }); return [{ c: 'star', m: K.add(K.flat(starPoly(n, r, n === 5 ? 0.47 : 0.74, n === 8 ? PI / 8 : 0), th).translate([0, y, 0]), tr) }, { c: 'white', m: K.mesh(up(mix(5, egg([0, 4, 0], [12, 8, 17]), egg([2, 3, 15], [11, 8, 10]), egg([1, 3, -15], [10, 7 + R() * 3, 10])), 0), [-24, 0, -34, 24, 20, 34], 2.4) }]; }
function sunrise(K, R) {               // солнце встаёт за холмами; лучи — выпуклые, край ровный, нависаний нет
  const r = 40 + R() * 8, th = max(5, K.t * 2), n = 9 + 2 * floor(R() * 3), half = (q, h) => K.cyl(h, q, q, 64).rotate([0, 0, 90]).translate([h / 2, 0, 0]).trimByPlane([0, 1, 0], 0), rays = [], y = 4, core = r * (0.44 + R() * 0.08);
  for (let i = 0; i < n; i++) { const a = PI * (i + 0.5) / n, w = 0.36 * PI / n, r1 = r * (i % 2 ? 0.97 : 0.84), p = [[cos(a - w) * core * 1.14, sin(a - w) * core * 1.14], [cos(a - w * 0.5) * r1, sin(a - w * 0.5) * r1], [cos(a + w * 0.5) * r1, sin(a + w * 0.5) * r1], [cos(a + w) * core * 1.14, sin(a + w) * core * 1.14]]; rays.push(K.flat(p, th + 2.6)); }
  const hill = (z, h, w) => egg([2, 0, z], [15, h, w]); return [{ c: 'sky', m: half(r, th).translate([0, y, 0]) }, { c: 'sun', m: K.add(half(core, th + 4.4), rays).translate([0, y, 0]) }, { c: 'ground', m: K.mesh(up(mix(4, hill(-22, 13 + R() * 7, 26), hill(18, 11 + R() * 8, 30), egg([0, 0, 0], [13, 8, 44])), 0), [-22, 0, -58, 26, 30, 58], 2.6) }];
}
function mount(K, R) {
  const n = 3 + floor(R() * 2), pk = Array.from({ length: n }, (_, i) => ({ z: (i - (n - 1) / 2) * 24 + (R() - 0.5) * 9, x: (R() - 0.5) * 12, h: 38 + R() * 32, s: 0.62 + R() * 0.16 })), big = pk.reduce((a, b) => a.h > b.h ? a : b); big.h = 72 + R() * 14;
  const p1 = R() * 9, rough = (x, y, z) => 1.7 * sin(x * 0.31 + p1) * sin(z * 0.27 + 1) + 1.1 * sin(x * 0.7 + z * 0.6 + p1), f = (x, y, z) => { let d = 1e9; for (const q of pk) { const a = atan2(z - q.z, x - q.x), rr = (q.h - y) * q.s * 0.56 * (1 + 0.16 * abs(sin(a * 2.5 + q.h))), e = (hypot(x - q.x, z - q.z) - rr) * 0.82; if (e < d) d = e; } return d + rough(x, y, z) * 0.8; };
  const B = [-42, 0, -84, 42, 96, 84], cap = (x, y, z) => max(f(x, y, z) - 0.5, big.h * 0.66 + 3.4 * sin(z * 0.5 + p1) + 2 * sin(x * 0.7) - y); return [{ c: 'rock', m: K.mesh(up(f, 0), B, 2.8) }, { c: 'white', m: K.mesh(cap, B, 2.4) }];
}
function yurt(K, R) {
  const { cyl, lathe, add, box, ring } = K, r = 27 + R() * 5, h = 15 + R() * 4, dh = 14 + R() * 5, rt = 6.4, n = 14 + floor(R() * 8), body = add(cyl(h, r, r * 1.01, 48), lathe([[r * 1.01, 0], [r * 0.86, dh * 0.42], [rt * 1.35, dh * 0.92], [rt, dh]], 48).translate([0, h - 0.1, 0]));
  const belt = add(cyl(2.8, r + 1.1, r + 1.2, 48).subtract(cyl(4, r - 2, r - 2, 48).translate([0, -0.5, 0])).translate([0, h - 3.2, 0]), ring(n, r * 0.965, () => K.flat([[-2.6, 0], [2.6, 0], [0, 6.4]], 3.4).translate([0, 2.4, 0])), ring(4, 0, (i, a) => cyl(1, 0.01, 0.01, 4)).slice(0, 0));
  const top = add(cyl(3, rt + 0.6, rt + 1.4, 28), K.lathe([[rt * 0.98, 0], [rt * 0.6, 2.4], [0.02, 3.8]], 24).translate([0, 2.8, 0])).translate([0, h + dh - 0.6, 0]), door = add(box(3.4, h * 0.88, 10.6).translate([r * 0.985, 0, 0])), dk = box(4.6, h * 0.76, 7).translate([r * 0.985, 0, 0]);
  return [{ c: 'white', m: body }, { c: 'pattern', m: add(belt, top, door.subtract(dk.translate([1, 0, 0]))) }, { c: 'door', m: dk.translate([-0.6, 0, 0]) }];
}
function house(K, R, church = false) {
  const { box, cyl, flat, add, lathe, t } = K, W = 34 + R() * 10, Dp = 27 + R() * 6, H = 20 + R() * 6, rh = W * (0.42 + R() * 0.1), cut = [], dk = [], ex = 2.4, roofs = [flat([[-W / 2 - ex, H - ex * 0.9], [-W / 2, H - ex * 0.1], [W / 2, H - ex * 0.1], [W / 2 + ex, H - ex * 0.9], [W / 2 + ex, H + 1], [0, H + rh], [-W / 2 - ex, H + 1]], Dp + 3)], wall = [box(Dp, H, W)];
  if (church) {
    const r = 7.6 + R() * 2, th = H + rh + 9 + R() * 6, one = (x, z, q, y) => { wall.push(cyl(y, r * q, r * q, 20).translate([x, 0, z])); const o = lathe(onion(r * q * 1.02, r * q * 2.7, 12, 0.24), 28), top = y + r * q * 2.6, w = max(t, 1.9), cr = 5 * q + 3; roofs.push(o.translate([x, y - 0.1, z]), add(box(w, cr * 2.3, w), flat([[-cr * 0.62, cr * 1.55], [0, cr * 0.93], [cr * 0.62, cr * 1.55], [cr * 0.62, cr * 1.55 + w * 0.9], [-cr * 0.62, cr * 1.55 + w * 0.9]], w)).translate([x, top - 1, z])); };
    one(0, 0, 1, th); if (R() < 0.6) for (const [a, b] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) one(a * Dp * 0.33, b * W * 0.33, 0.52, th * 0.8); else one(-Dp / 2 - 3, 0, 0.95, th * 1.12);
  } else { wall.push(box(6, H + rh * 0.95, 6).translate([-Dp * 0.18, 0, W * 0.24])); if (R() < 0.6) wall.push(box(8, 8, W * 0.7).translate([Dp / 2 + 2, 0, 0]).subtract(box(20, 5, 7.6).translate([Dp / 2 + 5, 3, 0]))); }
  const win = (x, y, z, ry) => { cut.push(K.arch(5.6, 9, 3).rotate([0, ry, 0]).translate([x, y, z])); dk.push(K.arch(6.4, 9.6, 2).rotate([0, ry, 0]).translate([x - (ry ? 0 : 1.6), y - 0.3, z - (ry ? Math.sign(z) * 1.6 : 0)])); };
  for (const s of [-1, 1]) { win(Dp / 2, H * 0.34, s * W * 0.29, 0); win(-Dp * 0.22, H * 0.34, s * W / 2, 90); win(Dp * 0.22, H * 0.34, s * W / 2, 90); } cut.push(K.arch(8, H * 0.72, 3).translate([Dp / 2, 0, 0])); dk.push(K.arch(8.8, H * 0.76, 2).translate([Dp / 2 - 1.6, 0, 0]));
  return [{ c: 'wall', m: add(wall).subtract(add(cut)) }, { c: church ? 'dome' : 'roof', m: add(roofs) }, { c: 'door', m: add(dk) }];
}
function tower(K, R, sea) {            // маяк у моря или крепостная башня
  const { cyl, add, ring, box, lathe } = K, h = 58 + R() * 14, r = 11 + R() * 2;
  if (sea) { const n = 3, body = [], band = []; for (let i = 0; i < 2 * n; i++) { const a = i / (2 * n), b = (i + 1) / (2 * n); (i % 2 ? band : body).push(cyl(h / (2 * n) + 0.1, r * (1 - 0.36 * a), r * (1 - 0.36 * b), 32).translate([0, h * a, 0])); } const rt = r * 0.64; return [{ c: 'white', m: add(body) }, { c: 'red', m: add(band, cyl(3.4, rt, rt * 1.62, 32).translate([0, h, 0]), cyl(2, rt * 1.62, rt * 1.62, 32).translate([0, h + 3.3, 0]), lathe([[rt * 1.24, 0], [rt * 0.7, 5], [0.02, 9]], 32).translate([0, h + 14, 0])) }, { c: 'sun', m: cyl(9.6, rt * 0.86, rt * 1.2, 24).translate([0, h + 5, 0]) }]; }
  const one = (q, hh) => add(cyl(hh, r * q, r * q * 0.94, 28), cyl(4 * q, r * q * 0.94, r * q * 1.24, 28).translate([0, hh, 0]), cyl(3, r * q * 1.24, r * q * 1.24, 28).translate([0, hh + 4 * q - 0.1, 0]), ring(6, r * q * 1.0, () => box(4.4 * q, 5, 5 * q).translate([0, hh + 4 * q + 2.6, 0]))), g = 21 + R() * 4, wl = box(6, 25, g * 2).subtract(K.arch(12, 17, 20)), cr = Array.from({ length: 5 }, (_, i) => box(6, 4, 4.4).translate([0, 24.8, (i - 2) * g * 0.36]));
  return [{ c: 'rock', m: add(one(0.86, h * 0.72).translate([0, 0, -g]), one(0.86, h * (0.6 + R() * 0.3)).translate([0, 0, g]), wl, cr) }, { c: 'red', m: add([-1, 1].map(s => K.lathe([[r * 0.7, 0], [0.02, 17]], 24).translate([0, h * 0.72 + 6, s * g]))).trimByPlane([0, 1, 0], h * 0.72) }, { c: 'door', m: K.arch(11.6, 16.6, 2.4) }].filter((p, i) => i !== 1);
}
function crown(K, R) {                 // корона на подушке
  const { cyl, add, ring, lathe, Manifold } = K, r = 23 + R() * 3, n = 5 + floor(R() * 4), h = 13, th = max(3.2, K.t * 1.4), y = 14, sh = add(cyl(h, r, r * 1.1, 60).subtract(cyl(h + 2, r - th, r * 1.1 - th, 60).translate([0, -1, 0])), ring(n, r * 1.07 - th / 2, () => K.flat([[-PI * r / n * 0.98, 0], [PI * r / n * 0.98, 0], [0, 17 + R() * 3]], th * 0.96).translate([0, h - 3, 0]).rotate([0, 0, -7])));
  const gems = add(ring(n, r * 1.25, () => Manifold.sphere(max(3, K.t * 1.2), 18).translate([0, h + 14.6, 0])), ring(n, r * 1.05, () => Manifold.sphere(3.4, 12).scale([0.55, 1, 1]).translate([0, 6.6, 0]), PI / n)), cu = K.mesh(up((x, z0, z) => { const q = (pow(abs(x) / 31, 3.2) + pow(abs(z) / 31, 3.2)) ** (1 / 3.2), hh = 13 * (1 - 0.52 * q * q); return max((q - 1) * 14, z0 - 7 - hh * 0.62, -z0 - 1) + 0.4; }, 0), [-36, 0, -36, 36, 22, 36], 2.4);
  return [{ c: 'gold', m: sh.translate([0, y - 1, 0]) }, { c: 'gem', m: gems.translate([0, y - 1, 0]) }, { c: 'red', m: cu }];
}
function sword(K, R) {                 // меч в камне, щит рядом
  const { box, add, flat, cyl, Manifold, t } = K, h = 54 + R() * 12, w = 6.6 + R() * 1.6, b = max(3.4, t * 1.4), g = 9.5, y = 12, tilt = (R() - 0.5) * 14, blade1 = flat([[-w * 0.5, 0], [w * 0.5, 0], [w * 0.62, h], [-w * 0.62, h]], b), guard = flat([[-3, h - 2], [3, h - 2], [g + 3, h + 5], [g + 3, h + 8.6], [-g - 3, h + 8.6], [-g - 3, h + 5]], b + 3), grip = cyl(15, 2.9, 2.6, 16).translate([0, h + 8, 0]), pom = Manifold.sphere(4.3, 20).translate([0, h + 25, 0]), sh = 17 + R() * 3, sz = R() < 0.5 ? 1 : -1;
  const heater = [[0, 0], [sh * 0.55, sh * 0.62], [sh * 0.94, sh * 1.36], [sh, sh * 2.3], [0, sh * 2.42], [-sh, sh * 2.3], [-sh * 0.94, sh * 1.36], [-sh * 0.55, sh * 0.62]], shd = (m) => m.rotate([0, 0, 9]).translate([13, 0, sz * 23]);
  const rock = K.mesh(up(((p) => { const f = mix(5, egg([0, 4, 0], [15, 16, 17]), egg([-5, 2, -sz * 14], [12, 11, 12]), egg([5, 2, sz * 16], [12, 9, 14])); return (x, Y, z) => f(x, Y, z) + 1.2 * sin(x * 0.5 + p) * sin(z * 0.46) + 0.9 * sin(Y * 0.7 + z * 0.4 + p); })(R() * 9), 0), [-32, 0, -40, 32, 26, 40], 2.4);
  return [{ c: 'steel', m: blade1.rotate([tilt, 0, 0]).translate([0, y, 0]) }, { c: 'gold', m: add(add(guard, pom).rotate([tilt, 0, 0]).translate([0, y, 0]), shd(flat(R() < 0.5 ? starPoly(5 + floor(R() * 4), sh * 0.56, 0.46) : starPoly(4, sh * 0.68, 0.34), 3).translate([3.4, sh * 1.44, 0]))) }, { c: 'wood', m: grip.rotate([tilt, 0, 0]).translate([0, y, 0]) }, { c: 'red', m: shd(flat(heater, max(5, t * 2))) }, { c: 'rock', m: rock }];
}
function heart(K, R) {                 // сердце стоит на холмике; иногда два
  const one = (s, x, z, a) => { const f = (X, Y, Z) => { const c = cos(a), d = sin(a), u = (Z - z) * c - (Y - s * 1.05) * d, v = (Z - z) * d + (Y - s * 1.05) * c, X1 = u / s, Y1 = v / s * 1.02, W = (X - x) / s * 2.1, q = X1 * X1 + 0.92 * Y1 * Y1 + W * W - 0.72, k = q * q * q - X1 * X1 * Y1 * Y1 * Y1 * 1.05 - 0.05 * W * W * Y1 * Y1 * Y1; return max(-6, min(6, k * s * 0.8)); }; return f; }, two = R() < 0.45, s = two ? 23 : 31, f = [one(s, 0, two ? -13 : 0, (R() - 0.5) * 0.3)]; if (two) f.push(one(s * 0.74, 4, 17, 0.15 + R() * 0.2));
  return [{ c: 'heart', m: K.mesh(up((x, y, z) => min(...f.map(q => q(x, y, z))), 1), [-26, 0, -52, 30, 78, 52], 1.9, 0.05) }, { c: 'ground', m: K.mesh(up(mix(5, egg([0, 0, two ? -13 : 0], [16, 12, 19]), egg([3, 0, 15], [14, 9, 15])), 0), [-24, 0, -42, 26, 20, 42], 2.6) }];
}
function candle(K, R) {                // свечи разной высоты
  const n = 2 + floor(R() * 3), wax = [], fire = [], cup = []; for (let i = 0; i < n; i++) { const a = i * 2.4 + R(), d = i ? 14 + R() * 4 : 0, x = cos(a) * d, z = sin(a) * d, h = (i ? 24 : 42) + R() * 20, r = 6.6 + R() * 2, p = R() * TAU; wax.push((X, Y, Z) => { const q = atan2(Z - z, X - x); return max(hypot(X - x, Z - z) - r - 0.9 * max(0, sin(q * 3 + p)) * (Y > h * (0.5 + 0.25 * sin(q * 2 + p)) ? 1 : 0), Y - h); }); fire.push(cone([x, h - 1, z], [x, h + 6.5, z], K.t * 0.6, 3.7), cone([x, h + 6.5, z], [x + (R() - 0.5) * 3, h + 17, z], 3.7, max(0.8, K.t * 0.4))); cup.push(egg([x, 1, z], [r + 5, 4, r + 5])); }
  const B = [-34, 0, -34, 34, 92, 34]; return [{ c: 'white', m: K.mesh(up(mix(0.6, ...wax), 0), B, 1.9) }, { c: 'flame', m: K.mesh(mix(2, ...fire), B, 1.7) }, { c: 'gold', m: K.mesh(up(mix(2, ...cup), 0), B, 2) }];
}
function gem(K, R) { const { cyl, add } = K, r = 21 + R() * 5, n = 8 + 2 * floor(R() * 3), c = r * 0.36, p = r * 0.98, tilt = (R() - 0.5) * 16; return [{ c: 'crystal', m: add(cyl(p, 0.6, r, n), cyl(c, r, r * 0.6, n).translate([0, p - 0.05, 0])).rotate([tilt, 0, 0]).translate([0, 6, 0]) }, { c: 'gold', m: add(cyl(12, r * 0.66, r * 0.72, 40), cyl(4, r * 0.95, r * 0.7, 40)) }]; }
function cup(K, R) { const s = 0.9 + R() * 0.25, pr = [[17, 0], [17, 5], [9, 8], [3.6, 14], [3.4, 24], [6, 28], [15 * s, 38], [19 * s, 50], [20.5 * s, 62]], b = K.lathe(pr, 44).subtract(K.lathe([[8, 0], [15 * s, 10], [17.6 * s, 24]], 40).translate([0, 40, 0])), lv = Array.from({ length: 9 }, (_, i) => (i - 4)).flatMap(i => [-1, 1].map(q => { const y = 20 + (i + 4) * 5, z = q * (13 + 15 * sin((i + 4) / 9 * PI * 0.8)); return egg([0, y, z], [K.t * 0.85, 4.8, 2.5], 0, 0); })); return [{ c: 'gold', m: b }, { c: 'leaf', m: K.mesh(up(mix(1.4, ...lv, ...[-1, 1].map(q => chain([[0, 5, q * 10], [0, 24, q * 19], [0, 46, q * 27], [0, 60, q * 24]], K.t * 0.9, K.t * 0.7))), 0), [-9, 0, -38, 9, 72, 38], 1.8) }]; }
function ship(K, R) {
  const { add, flat, cyl } = K, L = 33 + R() * 6, hull = K.mesh((x, y, z) => { const u = z / L, h = (y - 4) / 13, w = 10.5 * sqrt(max(0, 1 - u * u * 0.98)) * (0.5 + 0.5 * h), top = 15 + 5.5 * u * u; return max(abs(x) - w, y - top, 2 - y, abs(z) - L * (0.8 + 0.2 * h)); }, [-15, 0, -44, 15, 28, 44], 2.1), mh = 52 + R() * 12, mast = [cyl(mh, max(2, K.t * 0.9), max(1.6, K.t * 0.7), 14).translate([0, 10, 0])], sail = [], bl = R() * 0.4;
  const tri = (z0, dir, h0, h1, w) => { const p = [[z0, h0], [z0, h1], [z0 + dir * w, h0 + w * 0.92]]; return flat(dir > 0 ? [p[0], p[2], p[1]] : p, max(2.4, K.t)); }; sail.push(tri(1, 1, 19, mh + 6, 23 + R() * 5), tri(-1, -1, 17, mh + 8, 19 + R() * 5));
  const f = R() * 9, wave = K.mesh(up((x, y, z) => { const e = hypot(x / 24, z / 47); return max(y - 8.6 - 2.3 * sin(z * 0.27 + f + x * 0.1) - 1.2 * sin(x * 0.4 + z * 0.13), (e - 1) * 22); }, 0), [-28, 0, -52, 28, 14, 52], 2.4); return [{ c: 'wood', m: add(hull, mast) }, { c: 'white', m: add(sail) }, { c: 'water', m: wave }];
}
function shell(K, R) { const n = 7 + floor(R() * 3), r = 25, th = K.t * 0.95, fan = (lean) => (x, y, z) => { const c = cos(lean), s = sin(lean), X = x + 11, u = X * c + y * s, v = -X * s + y * c, rr = hypot(u, z), a = atan2(z, u), rib = 1.3 * abs(cos(a * n * 0.62)), edge = r * 1.5 * (0.93 + 0.07 * abs(cos(a * n * 0.62))); return max(abs(v - 5.5 * sin(min(1, rr / (r * 1.5)) * PI) * 1 - rib) - th, rr - edge, abs(a) - 1.06 - 0.6 / max(3, rr)); }; return [{ c: 'pink', m: K.mesh(up(mix(2, fan(62 * D), egg([4, 2, 0], [22, 5.5, 26])), 0), [-24, 0, -42, 40, 50, 42], 1.9) }, { c: 'white', m: K.mesh(egg([7, 13, 0], [9, 9, 9]), [-6, 0, -14, 20, 26, 14], 1.9) }]; }
function palm(K, R) { const h = 48 + R() * 16, b = (R() - 0.5) * 16, n = 7 + floor(R() * 3), tr = chain([[0, 0, 0], [b * 0.2, h * 0.4, 0], [b * 0.65, h * 0.75, 0], [b, h, 0]], 5, 3.3), ph = R() * TAU, lv = []; for (let i = 0; i < n; i++) { const f = blade(ph + i / n * TAU, (i % 2 ? 40 : 28) * D, 31 + R() * 6, 6, K.t * 0.58, 0.2, 1); lv.push(moved(f, b, h - 2, 0)); } const B = [-44, 0, -44, 44, h + 42, 44]; return [{ c: 'wood', m: K.mesh(up((x, y, z) => tr(x, y, z) - 0.6 * abs(sin(y * 0.62)), 0), B, 1.9) }, { c: 'leaf', m: K.mesh(mix(1.2, ...lv, egg([b, h, 0], [4.6, 4, 4.6])), B, 1.8) }, { c: 'gold', m: K.mesh(mix(0.6, ...[0, 1, 2, 3, 4].map(i => cone([b + cos(i * 1.26) * 4, h - 1, sin(i * 1.26) * 4], [b + cos(i * 1.26) * 4.4, h - 3.4, sin(i * 1.26) * 4.4], 2.7))), B, 1.6) }]; }
function tree(K, R, fruit) { const h = 22 + R() * 8, r = 17 + R() * 5, p = R() * 9, n = 6 + floor(R() * 5), cr = mix(5, egg([0, h + r * 0.95, 0], [r * 0.96, r, r * 0.96]), cone([0, h * 0.5, 0], [0, h + r * 0.75, 0], 4, r * 0.9), cone([0, h * 0.8, 0], [6, h + r * 0.95, 9], 4, r * 0.62), cone([0, h * 0.8, 0], [-7, h + r * 1.05, -8], 4, r * 0.62)), B = [-38, 0, -38, 38, h + r * 2.2 + 8, 38], o = [{ c: 'leaf', m: K.mesh((x, y, z) => cr(x, y, z) + 1.5 * max(0, min(1, (y - h - r * 0.55) / (r * 0.4))) * sin(x * 0.5 + p) * sin(y * 0.52) * sin(z * 0.5), B, 2.1) }, { c: 'wood', m: K.mesh(up(cone([0, 0, 0], [0, h, 0], 5.4, 3.8), 0), B, 2) }]; if (fruit) o.push({ c: 'red', m: K.mesh(mix(0.5, ...Array.from({ length: n }, (_, i) => {
  const a = i * 2.4 + p, q = -0.35 + 1.15 * (i + 0.5) / n, c = sqrt(1 - q * q), P = (d) => [cos(a) * c * d, h + r * 0.95 + q * d, sin(a) * c * d]; let d = r * 0.4; while (d < r * 2 && cr(...P(d)) < -0.4) d += 0.4; return cone(P(d), P(d), 3.2); })), [B[0] - 8, 0, B[2] - 8, B[3] + 8, B[4] + 8, B[5] + 8], 1.6) }); return o; }
function books(K, R) { const n = 3 + floor(R() * 2), cs = ['red', 'night', 'leaf', 'cover'], out = [], pg = []; let y = 0; for (let i = 0; i < n; i++) { const w = 40 - i * 4 + R() * 3, d = 29 - i * 2.4, h = 7 + R() * 3, a = (R() - 0.5) * 34, c = max(1.7, K.t * 0.8), P = (m) => m.rotate([0, a, 0]).translate([0, y, 0]); out.push({ c: cs[(i + floor(R() * 4)) % 4], m: P(K.box(d, h, w).subtract(K.box(d, h - 2 * c, w - c * 1.2 + 9).translate([c, c, 0]))) }); pg.push(P(K.box(d - 2.4, h - 2 * c + 0.4, w - 3).translate([0.2, c - 0.2, 0]))); y += h - 0.05; } out.push({ c: 'white', m: K.add(pg) }); out.top = y; return out; }
const at = (parts, x, y, z, s = 1, ry = 0) => shift(parts, x, y, z, ry, s);

/** всё, что умеет расти: имя → функция (K, случай) → части */
export const FIGURES = {
  ...Object.fromEntries(Object.keys(BEAST).map(k => [k, (K, R) => beast(K, k, R)])),
  ...Object.fromEntries(Object.keys(BIRD).filter(k => k !== 'swan' && k !== 'owl').map(k => [k, (K, R) => {      // птица сидит на камне или на пне
    const h = 9 + R() * 12, stump = R() < 0.4, p = R() * 9, f = stump ? mix(2, cone([0, 0, 0], [0, h, 0], 12, 9), cone([5, 1, 6], [13, 1, 13], 4, 2.4), cone([-5, 1, -5], [-13, 1, -10], 4, 2.4)) : mix(4, egg([0, 0, 0], [14, h + 1.4, 13]), egg([-6, 0, 8], [11, h * 0.6, 11]));
    return [...bird(K, k, R, h - 1), { c: stump ? 'wood' : 'rock', m: K.mesh(up((x, y, z) => max(f(x, y, z) + (stump ? 0 : 0.9 * sin(x * 0.5 + p) * sin(z * 0.5 + y * 0.3)), y - h), 0), [-24, 0, -24, 24, 28, 24], 2.2) }];
  }])),
  swan: (K, R) => { const p = R() * 9; return [...at(bird(K, 'swan', R), 0, 5, 0), { c: 'water', m: K.mesh(up((x, y, z) => max(y - 7 - 1.1 * sin(hypot(x, z) * 0.62 + p), (hypot(x / 40, z / 30) - 1) * 24), 0), [-44, 0, -34, 44, 12, 34], 2.4) }]; },
  owl: (K, R) => { const b = books(K, R); return [...b, ...at(bird(K, 'owl', R, 0), 0, b.top - 1, 0, 0.92)]; },
  rose: (K, R) => bloom(K, 'rose', R), roseBig: bigRose, tulip: (K, R) => bloom(K, 'tulip', R), lily: (K, R) => bloom(K, 'lily', R), jasmine: (K, R) => bloom(K, 'jasmine', R), poppy: (K, R) => bloom(K, 'poppy', R), sunflower: (K, R) => bloom(K, 'sunflower', R), daisy: (K, R) => bloom(K, 'daisy', R),
  lotus: (K, R) => [...petals(K, R, 'lotus', 0, 4, 0, 36), { c: 'leaf', m: K.mesh(up((x, y, z) => { const a = atan2(z, x); return max(abs(y - 3.4 - 0.004 * (x * x + z * z)) - K.t * 0.9, hypot(x, z) - 33 - 2 * sin(a * 5), abs(y) - 9); }, 0), [-40, 0, -40, 40, 12, 40], 1.9) }],
  ...Object.fromEntries(['mother', 'father', 'couple', 'family'].map(k => [k, (K, R) => people(K, k, R)])),
  mosque, kaaba, rehal, moon, star, sunrise, mount, yurt, house: (K, R) => house(K, R), church: (K, R) => house(K, R, true), castle: (K, R) => tower(K, R, false), lighthouse: (K, R) => tower(K, R, true),
  crown, sword, heart, candle, gem, cup, ship, shell, palm, tree: (K, R) => tree(K, R, false), apple: (K, R) => tree(K, R, true), books,
  cypress: (K, R) => { const h = 62 + R() * 22, r = 9.5 + R() * 3, p = R() * 9; return [{ c: 'leaf', m: K.mesh(up((x, y, z) => { const q = y / h; return (hypot(x, z) - min(3.4 + max(0, y - 4) * 0.9, r * pow(max(0, sin(PI * min(1, 0.16 + 0.84 * q))), 0.8) * (q > 0.99 ? 0 : 1)) + 0.8 * min(1, max(0, y - 6) / 8) * sin(atan2(z, x) * 5 + y * 0.35 + p)) * 0.9; }, 4), [-17, 0, -17, 17, h, 17], 2) }, { c: 'wood', m: K.cyl(9, 3.6, 3, 12) }]; },
  bush: (K, R) => { const p = R() * 9, f = mix(4, ...[0, 1, 2, 3].map(i => egg([cos(i * 2.1 + p) * 8, 6, sin(i * 2.1 + p) * 8], [10, 9 + R() * 6, 10]))); return [{ c: 'leaf', m: K.mesh(up((x, y, z) => f(x, y, z) + 1.1 * sin(x * 0.6 + p) * sin(y * 0.6) * sin(z * 0.6), 0), [-24, 0, -24, 24, 26, 24], 2.2) }]; },
  stone: (K, R) => { const p = R() * 9, f = mix(4, egg([0, 0, 0], [11 + R() * 5, 9 + R() * 6, 12]), egg([5, 0, 8], [8, 6 + R() * 4, 8])); return [{ c: 'rock', m: K.mesh(up((x, y, z) => f(x, y, z) + 1.3 * sin(x * 0.5 + p) * sin(z * 0.45) + 0.8 * sin(y * 0.7 + p), 0), [-22, 0, -20, 22, 20, 24], 2.2) }]; },
  grass: (K, R) => { const n = 6 + floor(R() * 4), w = K.t * 0.56; return [{ c: 'leaf', m: K.mesh(up(mix(1, ...Array.from({ length: n }, (_, i) => { const a = i * 2.4 + R(), d = 2 + R() * 5, h = 12 + R() * 13; return cone([cos(a) * d * 0.5, 0, sin(a) * d * 0.5], [cos(a) * (d + h * 0.3), h, sin(a) * (d + h * 0.3)], w * 1.7, w * 0.95); })), 0), [-18, 0, -18, 18, 28, 18], 1.7) }]; },
  bloomlet: (K, R) => [...petals(K, R, ['tulip', 'jasmine', 'poppy'][floor(R() * 3)], 0, 13, 0, 11), { c: 'leaf', m: K.mesh(up(mix(1, cone([0, 0, 0], [0, 14, 0], max(1.8, K.t * 0.7), max(1.6, K.t * 0.62)), blade(R() * TAU, 32 * D, 13, 4.4, K.t * 0.56, 0.06)), 0), [-14, 0, -14, 14, 18, 14], 1.6) }],
};
export { cone, egg, mix, up };
