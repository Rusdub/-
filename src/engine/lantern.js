/* УЛИЧНЫЙ ФОНАРЬ. Настоящая вещь под светодиод 5 мм: столб с кольцами, гранёная головка, открытая к растению, острая крыша и шпиль.
   Внутри столба канал Ø4,8 для проводов от батарейки в платформе; светодиод сидит во втулке Ø5,3, повёрнутой ровно на слово.
   Миллиметры печати; +x — к растению, светодиод в точке (0, h, 0), столб стоит на высоте from. Каждый раз фонарь немного другой. */
import { toolkit } from './figures.js';
import { rngOf } from './evolve.js';
const { min, max, sin, cos, tan, PI, floor } = Math, TAU = 2 * PI, DEG = PI / 180;

export function lantern(M, { h = 88, from = 23, tilt = 10, seed = 1, finial = 'ball' }) {
  const K = toolkit(M, 1.7), R = rngOf(seed * 71 + 9), r = (a, b) => a + R() * (b - a), { Manifold, CrossSection, lathe, flat, add } = K, n = [4, 4, 6, 6, 8][floor(R() * 5)], Y = (m) => m.rotate([-90, 0, 0]);
  // гранёное тело: [радиус до грани, высота]; грань смотрит на растение
  const k = cos(PI / n), faced = (pr) => Manifold.hull(pr.map(([q, y]) => Y(Manifold.cylinder(0.02, q / k, q / k, n).rotate([0, 0, 180 / n])).translate([0, y, 0]))), stack = (pr) => add(...pr.slice(1).map((p, i) => faced([pr[i], p])));
  const w = n === 4 ? r(12.4, 13.2) : r(12, 13), lo = n === 4 ? w - r(1, 1.7) : r(9, 10), y0 = -12.6, y1 = r(11.5, 13), roof = r(13, 18), ov = w + 2.4, th = 2.1, cupH = lo - 4.4;
  // столб
  const L = h + y0 - cupH + 0.2 - from, sk = [4, 6, 8, 40][floor(R() * 4)], pole = [[r(9.6, 11), 0], [r(9.6, 11), r(3, 5)], [r(7.4, 8.4), r(6, 8)], [r(7.4, 8.4), r(10, 13)], [5.4, r(14.5, 18)], [4.7, L + 0.5]], ring = (y, q, e) => lathe([[4.4, 0], [q, e], [q, e + 1.4], [4.4, e * 2 + 1.4]], 40).translate([0, y, 0]);
  pole[1][0] = pole[0][0]; pole[3][0] = pole[2][0]; const base = sk < 40 ? add(...pole.slice(1).map((p, i) => { const q = pole[i], c = cos(PI / sk); return Manifold.hull([q, p].map(([a, y]) => Y(Manifold.cylinder(0.02, a / (i > 3 ? 1 : c ** 0.5), a / (i > 3 ? 1 : c ** 0.5), i > 3 ? 32 : sk).rotate([0, 0, 180 / sk])).translate([0, y, 0]))); })) : lathe(pole, 40);
  const post = add(base, ring(L * r(0.42, 0.55), r(6.8, 7.6), 2.4), ...(R() < 0.6 ? [ring(L * r(0.62, 0.72), r(6.2, 7), 2)] : []), ring(L - 6.8, r(7.6, 8.4), 2.8)).translate([0, from, 0]);
  // головка: чаша, стенки с окнами, крыша, шпиль
  const cup = add(faced([[4.6, y0 - cupH], [lo, y0]]), faced([[lo, y0 - 0.1], [lo + 1.5, y0 + 1.2]]), faced([[lo + 1.5, y0 + 1.1], [lo + 1.5, y0 + 2.6]])), wall = (d) => faced([[lo + 0.4 - d, y0 + 1 - (d ? 0.02 : 0)], [w - d, y1 + (d ? 0.4 : 0)]]);
  const span = (y) => lo + 0.4 + (w - lo - 0.4) * (y - y0 - 1) / (y1 - y0 - 1), wy0 = y0 + 5, wy1 = y1 - 2.4, win = (half) => { const a = min(half, 40), s = max(1.4, a); return flat([[-a, wy0], [a, wy0], [a, wy1 - s], [0.6, wy1], [-0.6, wy1], [-a, wy1 - s]], 30).translate([15, 0, 0]); };
  // окна по бокам — узкие, вперёд — всё открыто на ±62°, сзади стенка со звёздочками: она держит светодиод и не пускает свет назад
  const side = [], pane = 2 * tan(PI / n); for (let i = 1; i < n; i++) { const a = i * 360 / n, off = min(a, 360 - a); if (off < (n === 4 ? 60 : 80) || off > 125) continue; side.push(win(span(0) * pane / 2 - 2.1).rotate([0, a, 0])); }
  const star = flat(Array.from({ length: 10 }, (_, i) => { const q = PI / 2 + i / 10 * TAU, e = i % 2 ? 1.15 : 2.5; return [cos(q) * e, sin(q) * e]; }), 12).translate([-w, r(4, 6.5), 0]), stars = n === 4 ? [star] : [-1, 0, 1].map(i => star.rotate([0, i * 360 / n, 0]));
  // проём к растению: пирамида света от светодиода (±40° вбок, 31° вверх) со стрельчатым верхом — печатается без подпорок
  const sec = (x) => { const a = 2.6 + 0.6 * x, t = 0.6 + 0.55 * x; return [[-a, y0 + 2.6], [a, y0 + 2.6], [a, t], [0.1, t + a], [-0.1, t + a], [-a, t]].map(([z, y]) => K.box(0.02, 0.02, 0.02).translate([x, y, z])); };
  const front = Manifold.hull([...sec(0.2), ...sec(34)]).trimByPlane([0, -1, 0], -(y1 + 0.3)), hood = faced([[w - th - 0.4, y1 - 2.5], [w - th, y1 - 0.2], [0.03, y1 + (w - th) * 1.1]]);
  const roofM = add(faced([[w - 0.2, y1 - 2.2], [ov, y1 + 0.4]]), faced([[ov, y1 + 0.3], [ov, y1 + 1.5]]), stack(R() < 0.5 ? [[ov, y1 + 1.4], [1.6, y1 + 1.4 + roof]] : [[ov, y1 + 1.4], [ov * 0.56, y1 + 1.4 + roof * 0.52], [1.5, y1 + 1.4 + roof * 1.08]])).subtract(add(hood, front)), tip = y1 + 1.4 + roof * 1.08;
  const top = finial === 'moon' ? moon(K, 5).translate([0, tip + 5.4, 0]) : finial === 'star' ? starOn(K, 4.6).translate([0, tip + 3.4, 0]) : add(lathe([[0.05, -1.5], [2.7, 1], [2.9, 2.2], [1.9, 3.8], [0.9, 6.4], [0.05, 8]], 24).translate([0, tip - 1.4, 0]));
  // гнездо светодиода — желобок на ножке: светодиод защёлкивается в него сверху; провод идёт по столбу, под ножкой назад и вверх к его усам
  const along = (m) => K.Y(m).rotate([0, 0, -90 + tilt]), sleeve = K.Y(Manifold.cylinder(4.8, 4.3, 4.3, 28)).translate([0, -5.8, 0]).rotate([0, 0, -90 + tilt]), foot = Manifold.hull([sleeve, K.box(4, 0.4, 8).translate([-3.6, y0 + 1.6, 0])]);
  const led = add(along(Manifold.cylinder(60, 2.62, 2.62, 28).translate([0, 0, -20])), K.box(30, 9, 4.5).translate([0, 0.6, 0]).rotate([0, 0, tilt])), wire = Y(Manifold.cylinder(300, 2.4, 2.4, 20)).translate([0, -300 + y0 + 3, 0]), way = Manifold.hull([K.box(7, 2.6, 4.8).translate([-3.6, y0 + 0.9, 0]), K.box(7, 0.02, 0.1).translate([-3.6, y0 + 5.8, 0])]);
  const shell = wall(0).subtract(add(wall(th), front, ...side, ...stars)), head = add(cup, shell, roofM, foot.subtract(led)).subtract(add(way, wire));
  return { parts: [{ c: 'case', name: 'Столб', m: post.translate([0, -h, 0]).subtract(wire).translate([0, h, 0]) }, { c: 'trim', name: 'Фонарь', m: add(head, top).translate([0, h, 0]) }], r: pole[0][0] + 1, half: w, top: h + tip + 10 };
}
function moon(K, r) { const a = K.CrossSection.circle(r, 40).subtract(K.CrossSection.circle(r * 0.76, 40).translate([0, r * 0.6])); return K.add(K.flat(a.toPolygons(), 2.2), K.cyl(4, 1.3, 1.1, 14).translate([0, -r - 2.6, 0])); }
function starOn(K, r) { return K.add(K.flat(Array.from({ length: 10 }, (_, i) => { const q = PI / 2 + i / 10 * TAU, e = i % 2 ? r * 0.5 : r; return [cos(q) * e, sin(q) * e]; }), 2.4), K.cyl(4, 1.6, 1.2, 14).translate([0, -r - 1.4, 0])); }
