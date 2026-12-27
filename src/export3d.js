/* Экспорт для 3D-печати: 3MF, OBJ (+MTL), STL — сразу по цветам, не больше четырёх (по соплам принтера).
   Мир: y вверх → 3MF и STL: z вверх, низ на z = 0. OBJ по обычаю этого формата остаётся «y вверх»:
   так его и ждут 3D-программы и «Печать C5» (она сама ставит модель на стол). Единицы — мм. */
import { binaryStl } from './stl.js';
import { spoolName, spoolFile, spoolHex, spoolRgb } from './colors.js';

const cat = (arrs) => { let n = 0; for (const a of arrs) n += a.length; const o = new Float32Array(n); let k = 0; for (const a of arrs) { o.set(a, k); k += a.length; } return o; };
/** суп треугольников части (у цельных форм сетка с индексами) */
export function soupOf(p) {
  if (!p.idx) return p.soup;
  const out = new Float32Array(p.idx.length * 3), S = p.soup;
  for (let i = 0; i < p.idx.length; i++) { const j = p.idx[i] * 3; out[3 * i] = S[j]; out[3 * i + 1] = S[j + 1]; out[3 * i + 2] = S[j + 2]; }
  return out;
}
/** Сколько раз принтер сменит сопло: слои 0,2 мм; порядок как у движка — слой начинается соплом, которым кончился прошлый */
export function nozzleChanges(parts, k, h = 0.2) {
  const S = parts.map(soupOf); let y0 = 1e9, y1 = -1e9; for (const s of S) for (let i = 1; i < s.length; i += 3) { if (s[i] < y0) y0 = s[i]; if (s[i] > y1) y1 = s[i]; }
  const use = new Uint8Array(Math.max(1, Math.ceil((y1 - y0) * k / h) + 1)), q = k / h;
  parts.forEach((p, j) => { const s = S[j]; for (let i = 0; i < s.length; i += 9) { const a = s[i + 1], b = s[i + 4], c = s[i + 7], m = 1 << (p.tri ? p.tri[i / 9] : p.slot); for (let l = Math.floor((Math.min(a, b, c) - y0) * q), e = Math.floor((Math.max(a, b, c) - y0) * q); l <= e; l++) use[l] |= m; } });
  let cur = 0, n = 0;                              // cur — биты сопел, которыми мог кончиться прошлый слой
  for (const u of use) { if (!u) continue; const c = (u & 1) + (u >> 1 & 1) + (u >> 2 & 1) + (u >> 3 & 1), same = cur & u; n += cur && !same ? c : c - 1; cur = c === 1 ? u : c === 2 && same && !(same & (same - 1)) ? u & ~same : u; }
  return n;
}
const xf = (S, k, o, yUp) => {                     // мир → координаты печати
  const out = new Float32Array(S.length);
  for (let i = 0; i < S.length; i += 3) { const x = (o.x - S[i]) * k, y = S[i + 1] * k, z = (o.z - S[i + 2]) * k;      // на столе вещь стоит фонарём назад: в заднем углу у принтера башня прочистки
    out[i] = x; out[i + 1] = yUp ? y : -z; out[i + 2] = yUp ? z : y; }
  return out;
};
/** общие вершины: индексированная сетка из супа; tri — номер цвета треугольника (вырожденные треугольники выпадают) */
function weld(S, tri) {
  const map = new Map(), V = [], T = [], M = [], id = [0, 0, 0];
  for (let i = 0; i < S.length; i += 9) {
    for (let q = 0; q < 3; q++) {
      const a = S[i + 3 * q], b = S[i + 3 * q + 1], c = S[i + 3 * q + 2], key = `${Math.round(a * 1000)},${Math.round(b * 1000)},${Math.round(c * 1000)}`;
      let j = map.get(key); if (j === undefined) { j = V.length / 3; map.set(key, j); V.push(a, b, c); }
      id[q] = j;
    }
    if (id[0] !== id[1] && id[1] !== id[2] && id[0] !== id[2]) { T.push(id[0], id[1], id[2]); if (tri) M.push(tri[i / 9]); }
  }
  return { V, T, M };
}
const f4 = (v) => (Math.round(v * 1e4) / 1e4).toString();
const xml = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const slotsOf = (parts) => [...new Set(parts.flatMap(p => p.tri ? [...new Set(p.tri)] : [p.slot]))].sort((a, b) => a - b);

export function buildStl(parts, slots, k, o, base, split) {
  if (!split) return [{ name: `${base}.stl`, data: binaryStl(parts.map(soupOf), k, o, 'Ten Imeni'), mime: 'model/stl' }];
  return [...new Set(parts.map(p => p.slot))].sort((a, b) => a - b).map(s => ({ name: `${base}_${s + 1}_${spoolFile(slots[s])}.stl`, data: binaryStl(parts.filter(p => p.slot === s).map(soupOf), k, o, 'Ten Imeni - ' + spoolFile(slots[s])), mime: 'model/stl' }));
}

export function buildObj(parts, slots, k, o, base) {
  const enc = new TextEncoder(), used = slotsOf(parts), mat = (s) => `soplo${s + 1}_${spoolFile(slots[s])}`, col = (s) => spoolRgb(slots[s]).map(v => (v / 255).toFixed(4)).join(' ');
  let off = 1; const obj = [`# Тень Имени: ${used.map(s => `сопло ${s + 1} ${spoolName(slots[s])}`).join(', ')}`, `mtllib ${base}.mtl`];
  const mtl = '# Тень Имени: цвета печати\n' + used.map(s => `newmtl ${mat(s)}\nKd ${col(s)}\nKa 0 0 0\nKs 0.1 0.1 0.1\nd 1\nillum 2\n`).join('\n');
  for (const p of parts) for (const s of slotsOf([p])) {
    let S = soupOf(p); if (p.tri) { const w = []; for (let i = 0; i < p.tri.length; i++) if (p.tri[i] === s) w.push(S.subarray(9 * i, 9 * i + 9)); S = cat(w); }
    const { V, T } = weld(xf(S, k, o, true)), c = col(s); obj.push(`o ${p.role}_${s + 1}`, `usemtl ${mat(s)}`);
    for (let i = 0; i < V.length; i += 3) obj.push(`v ${f4(V[i])} ${f4(V[i + 1])} ${f4(V[i + 2])} ${c}`);   // + цвет вершины: не потеряется и без MTL
    for (let i = 0; i < T.length; i += 3) obj.push(`f ${T[i] + off} ${T[i + 1] + off} ${T[i + 2] + off}`);
    off += V.length / 3;
  }
  return [{ name: `${base}.obj`, data: enc.encode(obj.join('\n') + '\n'), mime: 'model/obj' }, { name: `${base}.mtl`, data: enc.encode(mtl), mime: 'text/plain' }];
}

/** 3MF: ОДНА модель из частей (сборка), у каждой части — свой пластик. Раздельные детали нельзя: принтер опустит
    каждую на стол, и дерево рассыплется. Модель стоит посередине стола. */
export function build3mf(parts, slots, k, o, base, title, bed = 256) {
  const enc = new TextEncoder(), used = slotsOf(parts), at = new Map(used.map((s, i) => [s, i])), objs = [], comps = [];
  parts.forEach((p, n) => {
    const { V, T, M } = weld(xf(soupOf(p), k, o), p.tri), id = n + 2, vs = [], ts = [], main = at.get(p.slot);
    for (let i = 0; i < V.length; i += 3) vs.push(`<vertex x="${f4(V[i])}" y="${f4(V[i + 1])}" z="${f4(V[i + 2])}"/>`);
    for (let i = 0; i < T.length; i += 3) { const m = p.tri ? at.get(M[i / 3]) : main; ts.push(`<triangle v1="${T[i]}" v2="${T[i + 1]}" v3="${T[i + 2]}"${m === main ? '' : ` pid="1" p1="${m}"`}/>`); }
    objs.push(`<object id="${id}" name="${xml(p.name)}" type="model" pid="1" pindex="${main}"><mesh><vertices>${vs.join('')}</vertices><triangles>${ts.join('')}</triangles></mesh></object>`);
    comps.push(`<component objectid="${id}"/>`);
  });
  const all = parts.length + 2, c = f4(bed / 2);
  const model = `<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="ru-RU" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">${xml(title || base)}</metadata><metadata name="Application">Ten Imeni</metadata>
<resources><basematerials id="1">${used.map(s => `<base name="${s + 1} ${spoolName(slots[s])}" displaycolor="${spoolHex(slots[s])}FF"/>`).join('')}</basematerials>
${objs.join('\n')}
<object id="${all}" name="${xml(title || base)}" type="model"><components>${comps.join('')}</components></object></resources>
<build><item objectid="${all}" transform="1 0 0 0 1 0 0 0 1 ${c} ${c} 0"/></build></model>`;
  const files = [
    ['[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'],
    ['_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'],
    ['3D/3dmodel.model', model],
  ].map(([n, t]) => [n, enc.encode(t)]);
  return [{ name: `${base}.3mf`, data: zipStore(files), mime: 'model/3mf' }];
}

/* ── ZIP без сжатия (store) — для 3MF ── */
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(u8) { let c = 0xFFFFFFFF; for (let i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
export function zipStore(files) {
  const enc = new TextEncoder(), local = [], central = []; let off = 0;
  for (const [name, data] of files) {
    const nm = enc.encode(name), crc = crc32(data);
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
    h.setUint16(10, 0, true); h.setUint16(12, 0x21, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true);
    h.setUint16(26, nm.length, true); h.setUint16(28, 0, true);
    local.push(new Uint8Array(h.buffer), nm, data);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
    c.setUint16(12, 0, true); c.setUint16(14, 0x21, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
    c.setUint16(28, nm.length, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), nm);
    off += 30 + nm.length + data.length;
  }
  let cs = 0; for (const a of central) cs += a.length;
  const e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, cs, true); e.setUint32(16, off, true);
  const all = [...local, ...central, new Uint8Array(e.buffer)];
  let n = 0; for (const a of all) n += a.length;
  const out = new Uint8Array(n); let k = 0; for (const a of all) { out.set(a, k); k += a.length; }
  return out;
}

/** Файлы для сохранения. parts — из paintParts, slots — катушки в соплах, split — по цветам (иначе одно тело) */
export function buildExport(d, parts, slots, k, base, fmt, { split = true, title = '', bed = 256 } = {}) {
  const o = { x: d.pedInfo.cx, z: d.pedInfo.cz }, ps = split ? parts : [{ role: 'model', name: 'Модель', slot: parts[0].slot, soup: cat(parts.map(soupOf)) }];
  if (fmt === 'obj') return buildObj(ps, slots, k, o, base);
  if (fmt === '3mf') return build3mf(ps, slots, k, o, base, title, bed);
  return buildStl(ps, slots, k, o, base, split);
}
