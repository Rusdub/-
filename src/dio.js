/* Цвета мини-макета и фонаря: у каждой детали есть «свой» цвет, а печатается она ближайшей катушкой из заправленных.
   Соседние детали одной фигуры по возможности получают разные катушки, земля — не ту, что у главной фигуры. */
import { dE, spoolName } from './colors.js';
import { soupArea } from './stl.js';
import { NAMES } from './engine/plots.js';
/* по порядку: первый — самый естественный. Роза без красной катушки станет розовой, белой или золотой, но не коричневой */
const WANT = Object.fromEntries(`lion gold yellow orange beige copper|mane brown copper orange|dark black brown|horse brown black white grey copper|wolf grey black white|pale white beige gold|cat orange grey black white gold|deer copper brown orange beige|bear brown black|camel beige gold copper
white white clear beige yellow gold|orange orange yellow gold red|yellow yellow gold orange|bird sky blue yellow red green gold|night blue violet black|red red orange magenta gold|grey grey black|rose red pink white yellow magenta orange gold|leaf green lime|tulip pink red yellow violet white gold|pink pink white magenta red violet gold
dress pink red violet sky white green gold|skin beige white copper gold|hair brown black gold|scarf white sky beige gold|pattern red blue green brown|coat blue black green brown|kid lime sky orange yellow green gold|wall white beige gold grey|dome gold green sky copper|door brown black|black black|gold gold yellow copper|wood brown copper black
cover green red blue brown|moon gold yellow white|star yellow gold white orange|sky sky blue clear green|sun yellow gold orange|rock grey black beige brown|roof red brown orange green|gem red violet blue sky green|steel grey white black clear|heart red pink magenta gold|flame orange yellow red gold|crystal sky clear blue violet white green|water sky blue clear green|case black brown grey blue|trim gold copper yellow white`.split(/[|\n]/).map(l => { const [k, ...v] = l.trim().split(' '); return [k, v]; }));
const cost = (role, id) => { const d = Math.min(...(WANT[role] || ['grey']).map((w, i) => dE(w, id) + i * 5)); return d > 45 ? d + 45 : d; };      // совсем чужой цвет (зелёное лицо) хуже, чем два одинаковых рядом
const LAND = { grass: 'green', sand: 'beige', stone: 'grey' };
/** части с ролями → части по соплам */
export function dress(parts, spools, land = 'grass') {
  const S = spools.flatMap((id, i) => id ? [i] : []), figs = new Map(), slot = new Map();
  for (const p of parts) { if (p.c === 'ground') continue; const f = p.fig ?? 0, g = figs.get(f) || figs.set(f, new Map()).get(f); g.set(p.c, (g.get(p.c) || 0) + soupArea(p.soup)); }
  let main = -1, mate = -1;
  for (const [f, g] of [...figs].sort((a, b) => a[0] - b[0])) {
    const roles = [...g.keys()].slice(0, 6), tot = [...g.values()].reduce((a, b) => a + b, 0), w = roles.map(r => 0.35 + 0.65 * Math.sqrt(g.get(r) / tot)); let best = null, bc = 1e9; const cur = [];
    const go = (i, c) => { if (c >= bc) return; if (i === roles.length) { bc = c; best = cur.slice(); return; } for (const s of S) { let q = c + w[i] * cost(roles[i], spools[s]); for (let j = 0; j < i; j++) if (cur[j] === s && dE((WANT[roles[i]] || ['grey'])[0], (WANT[roles[j]] || ['grey'])[0]) > 20) q += 55 * Math.min(w[i], w[j]); cur[i] = s; go(i + 1, q); } cur.length = i; };
    go(0, 0); roles.forEach((r, i) => slot.set(f + r, best[i])); const m = best[w.indexOf(Math.max(...w))]; if (main < 0) main = m; else if (mate < 0) mate = m;
  }
  let gs = S[0], gb = 1e9; for (const s of S) { const q = dE(LAND[land] || 'green', spools[s]) + (s === main ? 45 : 0) + (s === mate ? 15 : 0); if (q < gb) { gb = q; gs = s; } }
  return parts.map(p => ({ role: 'dio', ground: p.c === 'ground', name: NAMES[p.name] ? NAMES[p.name][0].toUpperCase() + NAMES[p.name].slice(1) : p.name, slot: p.c === 'ground' ? gs : slot.get((p.fig ?? 0) + p.c) ?? gs, soup: p.soup, mesh: p.mesh }));
}
/** каких катушек не хватает, чтобы фигуры были «своих» цветов */
export function wish(parts, spools) {
  const have = spools.filter(Boolean), g = new Map(); for (const p of parts) if (WANT[p.c]) g.set(WANT[p.c][0], (g.get(WANT[p.c][0]) || 0) + soupArea(p.soup));
  return [...g].filter(([id]) => Math.min(...have.map(h => dE(id, h))) > 34).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([id]) => spoolName(id));
}
/** размер вещи: { x, y, z, cx, cz } */
export function boxOf(soups) {
  let x0 = 1e9, x1 = -1e9, y1 = 0, z0 = 1e9, z1 = -1e9; for (const S of soups) for (let j = 0; j < S.length; j += 3) { const x = S[j], y = S[j + 1], z = S[j + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  return { x: x1 - x0, y: y1, z: z1 - z0, cx: (x0 + x1) / 2, cz: (z0 + z1) / 2 };
}
