/* Проверка мини-макетов и фонаря: node scripts/check-diorama.mjs [доля из скольких] — например «1 4».
   Каждый сюжет: тень фигур ниже слова, в воздухе ничего нет, макет — один кусок и влезает на стол, дерево не задето,
   после сращивания каждый цвет замкнут; одно зерно — один и тот же макет, другое предложение — другой. */
import Module from 'manifold-3d';
import { diorama, lantern, whole } from '../src/engine/diorama.js';
import { lowGrid } from '../src/engine/around.js';
import { PLOTS, NAMES } from '../src/engine/plots.js';
import { FIGURES } from '../src/engine/figures.js';
import { printCheck, pieces } from '../src/engine/printcheck.js';
import { generate } from '../src/engine/generator.js';
import { fuse } from '../src/engine/solid.js';
import { dress } from '../src/dio.js';
import { meaning } from '../src/meaning.js';

const part = +process.argv[2] || 1, of = +process.argv[3] || 1, M = await Module(); M.setup(); let bad = 0; const ok = (c, t) => { if (!c) { bad++; console.log('  ✗ ' + t); } return c; };
// дерево с надписью-проверкой
const R = 140, C = 240, cell = 2.2, ink = new Uint8Array(R * C), seg = (x0, y0, x1, y1, w) => { for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy))); if (Math.hypot(c - x0 - t * dx, r - y0 - t * dy) < w) ink[r * C + c] = 1; } };
seg(40, 125, 40, 25, 7); seg(75, 125, 75, 30, 7); seg(30, 125, 120, 125, 7); seg(140, 125, 170, 60, 7); seg(170, 60, 200, 125, 7); seg(215, 125, 215, 40, 8);
const t = generate({ params: { s0: 0.48, D: 700, lampX: 834, lampY: 80, Wb: 205, lampDiam: 8, wordX: 0, dilMM: 2, marks: 'rods', style: 'tree', lush: 0.65, seed: 5, bed: 256 }, R, C, cell, ink }).msg, S = [t.pos, t.twigs, t.leaves, t.ped], pi = t.pedInfo, L = t.lamp;
let top = 0; for (const a of S) for (let i = 1; i < a.length; i += 3) top = Math.max(top, a[i]);
const low = lowGrid(S, pi.cx, pi.cz), k = Math.min(1, 248 / top), c = { cx: pi.cx, cz: pi.cz, rH: low.foot, hP: pi.hMax, L: { x: L.Lx, y: L.Ly, z: L.D }, Wb: L.Wb, k, bed: 256, low };
const lowOk = (parts) => { for (const p of parts) if (p.fig >= 0) for (let j = 0; j < p.soup.length; j += 3) { const i = Math.floor((p.soup[j] - low.x0) / low.h), n = Math.floor((p.soup[j + 2] - low.z0) / low.h); if (i >= 0 && n >= 0 && i < low.nx && n < low.nz && p.soup[j + 1] > low.y[n * low.nx + i]) return false; } return true; };
const open = (P) => { let o = 0; for (const { soup: s } of P) { const e = new Map(), id = (i) => `${Math.fround(s[i])},${Math.fround(s[i + 1])},${Math.fround(s[i + 2])}`; for (let j = 0; j < s.length; j += 9) { const v = [id(j), id(j + 3), id(j + 6)]; if (v[0] === v[1] || v[1] === v[2] || v[0] === v[2]) continue; for (let q = 0; q < 3; q++) { const a = v[q], b = v[(q + 1) % 3], f = a < b ? a + '|' + b : b + '|' + a; e.set(f, (e.get(f) || 0) + (a < b ? 1 : -1)); } } for (const n of e.values()) if (n) o++; } return o; };
const sum = (d) => d.parts.reduce((a, p) => { for (let i = 0; i < p.soup.length; i += 97) a = (a * 31 + Math.round(p.soup[i] * 100)) | 0; return a; }, 7);
for (const w of ['Арслан:lion', 'Роза:rose', 'мама:mother', 'الله:faith', 'بِسْمِ اللَّهِ:quran', 'Айгүл:moon', 'Нұрбек:light', 'Мама Роза:mother']) { const [a, b] = w.split(':'), m = meaning(a); ok(m.known && m.topics[0] === b, `смысл «${a}» → ${m.topics}`); }
ok(!meaning('Привет').known, 'незнакомое слово не выдаётся за знакомое'); for (const f of Object.keys(FIGURES)) ok(NAMES[f], 'нет названия: ' + f);
const spools = ['brown', 'green', 'gold', 'black'], keys = Object.keys(PLOTS), pure = new Set(['faith', 'kaaba', 'quran', 'palm']);
for (const [n, key] of keys.entries()) {
  if (n % of !== part - 1) continue; const t0 = Date.now(), d = diorama(M, c, [key], 100 + n * 7, n % 3, pure.has(key)), i = d.info, ms = Date.now() - t0;
  const P = fuse(M, dress(d.parts, spools, PLOTS[key][3]).map(({ role, name, slot, soup, mesh }) => ({ role, name, slot, soup, mesh })), '3mf'), w = whole(d.parts), ho = open(P), slots = new Set(P.map(p => p.slot)).size;
  console.log(`${key.padEnd(9)} ${[i.main, ...i.mates].join(', ')} · ${(i.w * k / 10).toFixed(0)}×${(i.d * k / 10).toFixed(0)} см · опор ${i.props} · нависаний ${i.over} · цветов ${slots} · ${ms} мс`);
  ok(i.clear, `тень фигур до ${i.top.toFixed(0)}, слово с ${L.Wb}`); ok(i.air === 0, `в воздухе ${i.air}`); ok(i.over <= 3, `нависаний ${i.over}`); ok(w === 1, `кусков ${w}`); ok(i.figs >= 3, `фигур ${i.figs}`); ok(lowOk(d.parts), 'фигура задевает ветку'); ok(Math.max(i.w, i.d) * k <= 250, 'не влезает на стол'); ok(ho === 0, `открытых рёбер ${ho}`); ok(slots >= 2, 'один цвет');
  if (n % 9 === 0) { ok(sum(diorama(M, c, [key], 100 + n * 7, n % 3, pure.has(key))) === sum(d), 'то же зерно дало другой макет'); ok(sum(diorama(M, c, [key], 101 + n * 7, n % 3 + 1, pure.has(key))) !== sum(d), 'другое предложение — тот же макет'); }
}
if (part === 1) for (const [h, tilt, seed] of [[61, 10, 1], [61, 10, 2], [120, 3, 3], [31, 14, 4]]) {
  const l = lantern(M, { h, tilt, seed, moonTop: seed % 2 === 0 }), P = l.print(), pc = printCheck(P.map(p => p.soup), { h: 0.6 }), F = fuse(M, P.map(p => ({ role: 'x', name: p.name, slot: p.c === 'trim' ? 2 : 3, soup: p.soup, mesh: p.mesh })), '3mf'), n = pieces(P.map(p => p.soup), 0.8);
  console.log(`фонарь ${h} мм: кусков ${n}, нависания до ${pc.max.toFixed(0)} мм²`); ok(n === 2, 'должно быть две детали'); ok(pc.max < 40, 'нависание'); ok(Math.abs(l.h - h) < 0.01, 'высота света'); ok(open(F) === 0, 'не замкнут');
}
console.log(bad ? `ОШИБОК: ${bad}` : 'всё верно'); process.exit(bad ? 1 : 0);
