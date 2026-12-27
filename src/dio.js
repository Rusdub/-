/* Цвета земли, камня, фонаря и фигур: у каждой детали есть «свой» цвет, а печатается она ближайшей катушкой из заправленных.
   Соседние детали одной фигуры по возможности получают разные катушки, земля — не ту, что у главной фигуры. */
import { dE, spoolName } from './colors.js';
import { soupArea } from './stl.js';
import { NAMES } from './engine/plots.js';
/* по порядку: первый — самый естественный. Роза без красной катушки станет розовой, белой или золотой, но не коричневой */
const WANT = Object.fromEntries(`lion gold yellow orange beige copper|mane brown copper orange|dark black brown|horse brown black white grey copper|wolf grey black white|pale white beige gold|cat orange grey black white gold|deer copper brown orange beige|bear brown black|camel beige gold copper
white white clear beige yellow gold|orange orange yellow gold red|yellow yellow gold orange|bird sky blue yellow red green gold|night blue violet black|red red orange magenta gold|grey grey black|rose red pink white yellow magenta orange gold|leaf green lime|tulip pink red yellow violet white gold|pink pink white magenta red violet gold
dress pink red violet sky white green gold|skin beige white copper gold|hair brown black gold|scarf white sky beige gold|pattern red blue green brown|coat blue black green brown|kid lime sky orange yellow green gold|wall white beige gold grey|dome gold green sky copper|door brown black|black black|gold gold yellow copper|wood brown copper black
cover green red blue brown|moon gold yellow white|star yellow gold white orange|sky sky blue clear green|sun yellow gold orange|rock grey black beige brown|roof red brown orange green|gem red violet blue sky green|steel grey white black clear|heart red pink magenta gold|flame orange yellow red gold|crystal sky clear blue violet white green|water sky blue clear green|case black brown grey blue|trim gold copper yellow white|stone grey beige white black brown copper
man brown blue copper black grey orange|woman white pink red gold violet beige grey|kid grey sky orange lime yellow pink gold|white white grey beige clear gold|bread gold yellow orange beige|fruit red orange magenta gold|bowl gold copper brown beige|basket gold beige copper brown|sack brown beige copper grey|clay copper orange brown beige gold|soil brown black copper|rug red violet blue gold copper brown|base brown black grey copper blue|sign gold yellow copper white orange`.split(/[|\n]/).map(l => { const [k, ...v] = l.trim().split(' '); return [k, v]; }));
const cost = (role, id) => { const d = Math.min(...(WANT[role] || ['grey']).map((w, i) => dE(w, id) + i * 5)); return d > 45 ? d + 45 : d; };      // совсем чужой цвет (зелёное лицо) хуже, чем два одинаковых рядом
const LAND = { grass: 'green', sand: 'beige', stone: 'grey' };
/** сопла платформы: верх — цвет земли, основание — тёмное */
export function boardSlots(spools, land = 'grass') { const S = spools.flatMap((id, i) => id ? [i] : []), pick = (f) => S.reduce((a, s) => f(s) < f(a) ? s : a, S[0]), top = pick(s => dE(LAND[land] || 'green', spools[s])); return { top, base: pick(s => cost('base', spools[s]) + (s === top ? 60 : 0)) }; }
const GREENERY = new Set(['leaf', 'soil']);
/** части с ролями → части по соплам; petal — сопло лепестков самого растения. Соседи (человек и его стул, хлеб и стол) получают разные катушки */
export function dress(parts, spools, land = 'grass', petal = null) {
  const S = spools.flatMap((id, i) => id ? [i] : []), { top: gs, base: bs } = boardSlots(spools, land), pick = (f) => S.reduce((a, s) => f(s) < f(a) ? s : a, S[0]), one = (role, not = []) => pick(s => cost(role, spools[s]) + (not.includes(s) ? 60 : 0)), slot = new Map(), done = [];
  const sg = one('sign', [bs]), cs = one('case', [gs]), ts = one('trim', [cs]), figs = new Map();
  for (const p of parts) { if (!(p.fig >= 0)) continue; let g = figs.get(p.fig); if (!g) figs.set(p.fig, g = { roles: new Map(), box: [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], thing: p.thing }); g.roles.set(p.c, (g.roles.get(p.c) || 0) + soupArea(p.soup)); for (let j = 0; j < p.soup.length; j++) { const k = j % 3, v = p.soup[j]; if (v < g.box[k]) g.box[k] = v; if (v > g.box[k + 3]) g.box[k + 3] = v; } }
  const touch = (a, b) => [0, 1, 2].every(k => a[k] < b[k + 3] + 1.2 && b[k] < a[k + 3] + 1.2), size = (g) => [...g.roles.values()].reduce((a, b) => a + b, 0);
  for (const [f, g] of [...figs].sort((a, b) => (a[1].thing - b[1].thing) || size(b[1]) - size(a[1]))) {
    const roles = [...g.roles.keys()].slice(0, 6), tot = size(g), w = roles.map(r => 0.35 + 0.65 * Math.sqrt(g.roles.get(r) / tot)), near = done.filter(d => touch(g.box, d.box)); let best = null, bc = 1e9; const cur = [];
    const go = (i, c) => { if (c >= bc) return; if (i === roles.length) { bc = c; best = cur.slice(); return; } for (const s of S) { let q = c + w[i] * cost(roles[i], spools[s]); if (s === gs && !GREENERY.has(roles[i])) q += 34 * w[i]; for (const d of near) q += 26 * w[i] * (d.main === s ? 1 : 0); for (let j = 0; j < i; j++) if (cur[j] === s && dE((WANT[roles[i]] || ['grey'])[0], (WANT[roles[j]] || ['grey'])[0]) > 20) q += 55 * Math.min(w[i], w[j]); cur[i] = s; go(i + 1, q); } cur.length = i; };
    go(0, 0); roles.forEach((r, i) => slot.set(f + r, best[i])); done.push({ box: g.box, main: best[w.indexOf(Math.max(...w))] });
  }
  const of = (p) => p.fig >= 0 ? slot.get(p.fig + p.c) ?? gs : { ground: gs, base: bs, sign: sg, case: cs, trim: ts, petal: petal ?? gs }[p.c] ?? gs;
  return parts.map(p => ({ role: 'dio', c: p.c, fig: p.fig, ground: p.c === 'ground' || p.c === 'base', name: NAMES[p.name] ? NAMES[p.name][0].toUpperCase() + NAMES[p.name].slice(1) : p.name, slot: of(p), soup: p.soup, mesh: p.mesh, birth: p.birth, src: p }));
}
/** каких катушек не хватает, чтобы фигуры были «своих» цветов */
export function wish(parts, spools) {
  const have = spools.filter(Boolean), g = new Map(); for (const p of parts) if (p.fig >= 0 && WANT[p.c]) g.set(WANT[p.c][0], (g.get(WANT[p.c][0]) || 0) + soupArea(p.soup));
  return [...g].filter(([id]) => Math.min(...have.map(h => dE(id, h))) > 34).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([id]) => spoolName(id));
}
/** размер вещи: { x, y, z, cx, cz } */
export function boxOf(soups) {
  let x0 = 1e9, x1 = -1e9, y1 = 0, z0 = 1e9, z1 = -1e9; for (const S of soups) for (let j = 0; j < S.length; j += 3) { const x = S[j], y = S[j + 1], z = S[j + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  return { x: x1 - x0, y: y1, z: z1 - z0, cx: (x0 + x1) / 2, cz: (z0 + z1) / 2 };
}
