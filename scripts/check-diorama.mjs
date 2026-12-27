/* Проверка композиций: node scripts/check-diorama.mjs [доля из скольких] — например «1 4».
   Для каждого смысла: одна сцена и не больше одного символа, тень фигур ниже слова, вся вещь с растением — один кусок,
   в воздухе ничего нет, помещается на стол, угол для башни прочистки свободен, провод проходит от фонаря до батарейки,
   после сращивания каждый цвет замкнут; одно зерно — та же композиция, другое — другая. Форма платформы — по очереди. */
import Module from 'manifold-3d';
import { compose } from '../src/engine/diorama.js';
import { lowGrid } from '../src/engine/around.js';
import { FRAMES, NAMES, tale } from '../src/engine/plots.js';
import { SHAPES, PLATE, outlineOf } from '../src/engine/plate.js';
import { generate } from '../src/engine/generator.js';
import { lantern } from '../src/engine/lantern.js';
import { fuse } from '../src/engine/solid.js';
import { geometry } from '../src/engine/layout.js';
import { dress } from '../src/dio.js';
import { meaning, about } from '../src/meaning.js';

const part = +process.argv[2] || 1, of = +process.argv[3] || 1, M = await Module(); M.setup(); const { Manifold } = M; let bad = 0; const ok = (c, t) => { if (!c) { bad++; console.log('  ✗ ' + t); } return c; };
// слово-проверка и растение под него на каждой платформе
const R = 140, C = 240, ink = new Uint8Array(R * C), seg = (x0, y0, x1, y1, w) => { for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy))); if (Math.hypot(c - x0 - t * dx, r - y0 - t * dy) < w) ink[r * C + c] = 1; } };
seg(40, 125, 40, 25, 7); seg(75, 125, 75, 30, 7); seg(30, 125, 120, 125, 7); seg(140, 125, 170, 60, 7); seg(170, 60, 200, 125, 7); seg(215, 125, 215, 40, 8);
let r0 = R, r1 = 0, c0 = C, c1 = 0; for (let i = 0; i < ink.length; i++) if (ink[i]) { const c = i % C, r = (i / C) | 0; r0 = Math.min(r0, r); r1 = Math.max(r1, r); c0 = Math.min(c0, c); c1 = Math.max(c1, c); }
const plants = new Map(), plant = (shape, bed = 256) => { const id = shape + bed; if (!plants.has(id)) {
  const g = geometry({}, (c1 - c0 + 1) / (r1 - r0 + 1), bed), t = generate({ params: { ...g, style: 'tree', marks: 'rods', lush: 0.65, seed: 5, bed, dilMM: 2, plate: outlineOf(shape, g) }, R, C, cell: g.wordH / (r1 - r0 + 1), ink }).msg, S = [t.pos, t.twigs, t.leaves, t.sup].filter(a => a.length), L = t.lamp;
  plants.set(id, { S, c: { g, side: 1, shape, soil: t.pedInfo.soil, L: { x: L.Lx, y: L.Ly, z: L.D }, Wb: L.Wb, Hw: g.wordH, bed, low: lowGrid(S, -190, 190, 0, bed), lamp: { seed: 3, finial: 'ball' } } }); } return plants.get(id); };
const solidOf = (p) => { const m = new M.Mesh({ numProp: 3, vertProperties: Float32Array.from(p.mesh.P), triVerts: Uint32Array.from(p.mesh.tri) }); m.merge(); return new Manifold(m); };
const open = (P) => { let o = 0; for (const { soup: s } of P) { const e = new Map(), id = (i) => `${Math.fround(s[i])},${Math.fround(s[i + 1])},${Math.fround(s[i + 2])}`; for (let j = 0; j < s.length; j += 9) { const v = [id(j), id(j + 3), id(j + 6)]; if (v[0] === v[1] || v[1] === v[2] || v[0] === v[2]) continue; for (let q = 0; q < 3; q++) { const a = v[q], b = v[(q + 1) % 3], f = a < b ? a + '|' + b : b + '|' + a; e.set(f, (e.get(f) || 0) + (a < b ? 1 : -1)); } } for (const n of e.values()) if (n) o++; } return o; };
const sum = (d) => d.parts.reduce((a, p) => { for (let i = 0; i < p.soup.length; i += 97) a = (a * 31 + Math.round(p.soup[i] * 100)) | 0; return a; }, 7), lowOk = (parts, low) => { for (const p of parts) if (p.fig >= 0) for (let j = 0; j < p.soup.length; j += 3) { const i = Math.floor((p.soup[j] - low.x0) / low.h), n = Math.floor((p.soup[j + 2] - low.z0) / low.h); if (i >= 0 && n >= 0 && i < low.nx && n < low.nz && p.soup[j + 1] > low.y[n * low.nx + i]) return false; } return true; };

if (part === 1) {
  for (const w of ['Арслан:lion', 'Роза:rose', 'мама:mother', 'الله:mercy', 'محمد:faith', 'Айгүл:moon', 'Нұрбек:light', 'Мама Роза:mother']) { const [a, b] = w.split(':'), m = meaning(a); ok(m.known && m.topics[0] === b, `смысл «${a}» → ${m.topics}`); }
  ok(meaning('محمد').pure && !meaning('الله').pure, 'имена пророков — без людей и животных'); ok(!meaning('Привет').known, 'незнакомое слово не выдаётся за знакомое');
  for (const [t, k] of [['храбрый, любит лошадей', 'hero horse'], ['учится на врача', 'book'], ['добрый человек', 'mercy'], ['кошки и собаки', 'cat dog']]) ok(k.split(' ').every(q => about(t).includes(q)), `«${t}» → ${about(t)}`);
}
const spools = ['brown', 'green', 'gold', 'grey'], keys = Object.keys(FRAMES), forms = Object.keys(SHAPES), holy = new Set(['faith', 'kaaba', 'quran', 'palm', 'moon']);
for (const [n, key] of keys.entries()) {
  if (n % of !== part - 1) continue; const shape = forms[n % 3], bed = n % 10 === 4 ? 220 : n % 10 === 7 ? 300 : 256, { c, S } = plant(shape, bed), pure = holy.has(key) && n % 2 === 0, seed = 100 + n * 7, t0 = Date.now(), d = compose(M, c, [key], seed, n % 3, pure), i = d.info, ms = Date.now() - t0;
  const U = Manifold.union(d.parts.map(solidOf)), k = U.decompose().map(m => m.volume()).filter(v => v > 0.3).length, P = fuse(M, dress(d.parts, spools, i.land).map(({ role, name, slot, soup, mesh }) => ({ role, name, slot, soup, mesh })), '3mf'), ho = open(P), slots = new Set(P.flatMap(p => p.tri ? [...new Set(p.tri)] : [p.slot])).size;
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const s of [...S, ...d.parts.map(p => p.soup)]) for (let j = 0; j < s.length; j += 3) { x0 = Math.min(x0, s[j]); x1 = Math.max(x1, s[j]); z0 = Math.min(z0, s[j + 2]); z1 = Math.max(z1, s[j + 2]); }
  const ox = (x0 + x1) / 2, oz = (z0 + z1) / 2, e = bed / 2 - 36; let tower = 0; for (const p of d.parts) for (let j = 0; j < p.soup.length; j += 3) if (ox - p.soup[j] > e && p.soup[j + 2] - oz > e) tower++;
  const wire = U.intersect(Manifold.cylinder(c.L.y - 22, 1.2, 1.2, 12).rotate([-90, 0, 0]).translate([c.L.x, 1, c.L.z])).volume();
  console.log(`${key.padEnd(9)} ${tale(i).join(', ')}${i.symbol ? ' + ' + (NAMES[i.symbol] || i.symbol) : ''} · ${SHAPES[shape].toLowerCase()} ${(i.w / 10).toFixed(0)}×${(i.d / 10).toFixed(0)} см · опор ${i.props} · цветов ${slots} · ${ms} мс`);
  ok(tale(i).length && !/undefined/.test(tale(i).join()), 'сюжет не назван'); ok(i.clear, `тень фигур до ${i.top.toFixed(0)}, слово с ${c.Wb.toFixed(0)}`); ok(i.air === 0, `в воздухе ${i.air}`); ok(i.over <= 2, `нависаний ${i.over}`); ok(k === 1, `кусков ${k}`);
  ok(i.figs >= 1 && i.figs <= 2, `сцен и символов ${i.figs}, а нужно одна сцена и не больше одного символа`); ok(lowOk(d.parts, c.low), 'фигура задевает ветку'); ok(Math.max(x1 - x0, z1 - z0) <= bed - 4, `не влезает на стол: ${(x1 - x0).toFixed(0)}×${(z1 - z0).toFixed(0)}`); ok(!tower || bed !== 256, 'занят угол башни прочистки'); ok(wire < 1, 'канал провода перекрыт'); ok(ho === 0, `открытых рёбер ${ho}`); ok(slots >= 3, 'мало цветов');
  if (n % 9 === 0) { ok(sum(compose(M, c, [key], seed, n % 3, pure)) === sum(d), 'то же зерно дало другую композицию'); ok(sum(compose(M, c, [key], seed + 1, n % 3 + 1, pure)) !== sum(d), 'другое зерно — та же композиция'); }
}
if (part === of) for (const [h, tilt, seed] of [[88, 4, 1], [72, 8, 2], [130, 0, 3], [100, 6, 4]]) { const l = lantern(M, { h, from: PLATE.h - 0.4, tilt, seed, finial: ['ball', 'moon', 'star'][seed % 3] }), u = Manifold.union(l.parts.map(p => p.m)).decompose().filter(m => m.volume() > 0.3).length; console.log(`фонарь ${h} мм: кусков ${u}`); ok(u === 1, `фонарь ${h} мм: кусков ${u}`); }
console.log(bad ? `ОШИБОК: ${bad}` : 'всё верно'); process.exit(bad ? 1 : 0);
