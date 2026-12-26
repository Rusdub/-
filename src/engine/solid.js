/* Сращивание: каждый цвет — одно цельное тело.
   Ветки и листья собраны из сотен оболочек, которые входят друг в друга. Пока цвет один, слайсер объединяет их сам. Но если
   цветов два и больше, CuraEngine («Печать C5», Cura) вырезает части друг из друга и места двойного перекрытия считает
   пустотой: в каждом втором слое стыки веток разорваны, а иногда движок и вовсе падает. Поэтому перед сохранением оболочки
   одного сопла объединяются. Форма и тень не меняются. Библиотека Manifold (Apache-2.0) работает в телефоне без интернета. */
import { soupOf } from '../export3d.js';

/** суп треугольников → отдельные оболочки. Связь — по общим рёбрам, а не вершинам: трубки, которые выходят из одного узла,
    делят точку донышка, но это разные оболочки (вместе они накладывались бы сами на себя) */
export function shells(S) {
  const id = new Map(), V = [], n = S.length / 9, T = new Uint32Array(n * 3), up = Int32Array.from({ length: n }, (_, i) => i), root = (a) => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; };
  for (let i = 0; i < S.length; i += 3) {
    const k = `${Math.round(S[i] * 2000)},${Math.round(S[i + 1] * 2000)},${Math.round(S[i + 2] * 2000)}`; let v = id.get(k);
    if (v === undefined) { v = V.length / 3; id.set(k, v); V.push(S[i], S[i + 1], S[i + 2]); }
    T[i / 3] = v;
  }
  const N = V.length / 3, ok = (t) => T[3 * t] !== T[3 * t + 1] && T[3 * t + 1] !== T[3 * t + 2] && T[3 * t] !== T[3 * t + 2], E = new Map(), G = new Map();
  for (let t = 0; t < n; t++) if (ok(t)) for (let e = 0; e < 3; e++) { const a = T[3 * t + e], b = T[3 * t + (e + 1) % 3], k = a < b ? a * N + b : b * N + a, q = E.get(k); if (q) q.push(t); else E.set(k, [t]); }
  for (const q of E.values()) if (q.length === 2) up[root(q[0])] = root(q[1]);          // ребро, где сошлись четыре грани, — касание двух оболочек, его не считаем связью
  for (let t = 0; t < n; t++) if (ok(t)) { const a = root(t); let g = G.get(a); if (!g) G.set(a, g = []); g.push(T[3 * t], T[3 * t + 1], T[3 * t + 2]); }
  return [...G.values()].map(t => {
    const at = new Map(), P = [], tri = new Uint32Array(t.length); let vol = 0;
    t.forEach((v, i) => { let q = at.get(v); if (q === undefined) { q = P.length / 3; at.set(v, q); P.push(V[3 * v], V[3 * v + 1], V[3 * v + 2]); } tri[i] = q; });
    for (let i = 0; i < tri.length; i += 3) { const a = tri[i] * 3, b = tri[i + 1] * 3, c = tri[i + 2] * 3; vol += P[a] * (P[b + 1] * P[c + 2] - P[b + 2] * P[c + 1]) - P[a + 1] * (P[b] * P[c + 2] - P[b + 2] * P[c]) + P[a + 2] * (P[b] * P[c + 1] - P[b + 1] * P[c]); }
    if (vol < 0) for (let i = 0; i < tri.length; i += 3) { const q = tri[i + 1]; tri[i + 1] = tri[i + 2]; tri[i + 2] = q; }   // вывернутая оболочка вычла бы себя из модели
    return { P: new Float32Array(P), tri };
  });
}

/** у макета и фонаря связи вершин известны точно (mesh) — разбирать суп на оболочки не нужно */
const bodies = (p) => p.mesh ? [p.mesh] : shells(soupOf(p));
/** оболочки → одно тело; tri — номер сопла у каждого треугольника результата */
function unite(M, list) {
  const { Manifold, Mesh } = M, id0 = Manifold.reserveIDs(4), good = [], raw = [];
  for (const { s, slot } of list) {
    let m = null;
    try { m = new Manifold(new Mesh({ numProp: 3, vertProperties: s.P, triVerts: s.tri, runIndex: new Uint32Array([0, s.tri.length]), runOriginalID: new Uint32Array([id0 + slot]) })); if (m.status() !== 'NoError' || m.isEmpty()) m = null; } catch { m = null; }
    if (m) good.push(m); else raw.push({ s, slot });      // незамкнутую оболочку не теряем — кладём как есть
  }
  const r = good.length ? Manifold.union(good).getMesh() : null, n = r ? r.triVerts.length : 0, all = n + raw.reduce((a, q) => a + q.s.tri.length, 0), soup = new Float32Array(all * 3), tri = new Uint8Array(all / 3); let k = 0;
  for (let i = 0; i < n; i++) { const v = r.triVerts[i] * r.numProp; soup[k++] = r.vertProperties[v]; soup[k++] = r.vertProperties[v + 1]; soup[k++] = r.vertProperties[v + 2]; }
  if (r) for (let q = 0; q < r.runOriginalID.length; q++) tri.fill(r.runOriginalID[q] - id0, r.runIndex[q] / 3, (r.runIndex[q + 1] ?? n) / 3);
  for (const { s, slot } of raw) { tri.fill(slot, k / 9, k / 9 + s.tri.length / 3); for (const v of s.tri) { soup[k++] = s.P[3 * v]; soup[k++] = s.P[3 * v + 1]; soup[k++] = s.P[3 * v + 2]; } }
  return { soup, tri, shells: list.length, raw: raw.length };
}

/** M — загруженный модуль Manifold, parts — из paintParts. Возвращает части: у каждого сопла одно тело, съёмные опоры — отдельно.
    fmt: 'obj' — вся модель одной оболочкой с цветом у каждого треугольника (там одна сетка на всё); 'stl' — опоры вместе
    со стволом: файл на сопло один, отдельным телом они легли бы в нём внахлёст */
export function fuse(M, parts, fmt = '3mf') {
  if (fmt === 'obj') {
    const list = []; for (const p of parts) for (const s of bodies(p)) list.push({ s, slot: p.slot });
    const u = unite(M, list), two = parts.filter(p => p.tri);
    if (two.length) {      // у цельной сетки в два цвета цвет берём у ближайшего исходного треугольника
      const cell = 2, H = new Map(), key = (x, y, z) => `${Math.floor(x / cell)},${Math.floor(y / cell)},${Math.floor(z / cell)}`, mid = (S, i) => [0, 1, 2].map(q => (S[i + q] + S[i + 3 + q] + S[i + 6 + q]) / 3);
      for (const p of two) { const S = soupOf(p); for (let i = 0; i < S.length; i += 9) { const c = mid(S, i), k = key(...c); (H.get(k) || H.set(k, []).get(k)).push([c, p.tri[i / 9]]); } }
      const own = new Set(two.map(p => p.slot));
      for (let i = 0; i < u.soup.length; i += 9) { if (!own.has(u.tri[i / 9])) continue; const c = mid(u.soup, i); let b = null, bd = cell * cell; for (let a = -1; a < 2; a++) for (let e = -1; e < 2; e++) for (let g = -1; g < 2; g++) for (const [q, t] of H.get(key(c[0] + a * cell, c[1] + e * cell, c[2] + g * cell)) || []) { const d = (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 + (q[2] - c[2]) ** 2; if (d < bd) { bd = d; b = t; } } if (b !== null) u.tri[i / 9] = b; }
    }
    return [{ role: 'model', name: 'Модель', slot: parts[0].slot, trim: parts[0].slot, ...u }];
  }
  const groups = new Map(), out = [];
  for (const p of parts) {
    if (p.tri) { out.push({ role: p.role, name: p.name, slot: p.slot, trim: p.trim, tri: p.tri, soup: soupOf(p) }); continue; }   // цельная сетка в два цвета — и так одна поверхность
    const key = p.role === 'sup' && fmt !== 'stl' ? 'sup' : p.slot; let g = groups.get(key);
    if (!g) { g = { role: p.role, names: [], slot: p.slot, soups: [] }; groups.set(key, g); out.push(g); }
    g.names.push(p.name); g.soups.push(p);
  }
  return out.map(g => {
    if (!g.soups) return g;
    const u = unite(M, g.soups.flatMap(bodies).map(s => ({ s, slot: g.slot })));
    return { role: g.role, name: [...new Set(g.names)].join(', '), slot: g.slot, soup: u.soup, shells: u.shells, raw: u.raw };
  });
}
