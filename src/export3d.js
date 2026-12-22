/* Экспорт для 3D-печати: STL, OBJ (+MTL), 3MF — сразу разделено по цветам (ствол, ветви, листья, подставка).
   Мир: y вверх → файл: z вверх, стол z = 0, центр подставки в начале координат, мм. */
import { binaryStl } from './stl.js';

const HEX = (c) => '#' + c.map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();

function expand(pos, idx) {
  if (!idx) return pos;
  const out = new Float32Array(idx.length * 3);
  for (let i = 0; i < idx.length; i++) { const j = idx[i] * 3; out[3 * i] = pos[j]; out[3 * i + 1] = pos[j + 1]; out[3 * i + 2] = pos[j + 2]; }
  return out;
}
function cat(arrs) { let n = 0; for (const a of arrs) n += a.length; const o = new Float32Array(n); let k = 0; for (const a of arrs) { o.set(a, k); k += a.length; } return o; }

/** Части модели по цветам печати. Каждая — суп треугольников в координатах мира. */
export function colorParts(d) {
  const body = expand(d.pos, d.idx), parts = [];
  const nT = !d.idx && d.trunkTris ? d.trunkTris * 9 : 0;
  if (d.carve) parts.push({ key: 'telo', name: 'Тело', color: [217, 199, 168], soup: body });
  else if (nT) {
    parts.push({ key: 'stvol', name: 'Ствол', color: [91, 58, 34], soup: body.subarray(0, nT) });
    parts.push({ key: 'vetki', name: 'Ветви', color: [138, 90, 51], soup: cat([body.subarray(nT), d.twigs]) });
  } else parts.push({ key: 'telo', name: 'Тело', color: [138, 90, 51], soup: cat([body, d.twigs]) });
  if (d.leaves.length) parts.push({ key: 'listya', name: 'Листья', color: [201, 146, 90], soup: d.leaves });
  if (d.ped.length) parts.push({ key: 'podstavka', name: 'Подставка', color: [43, 33, 26], soup: d.ped });
  if (d.sup && d.sup.length) parts.push({ key: 'opory', name: 'Опоры (снять)', color: [120, 170, 190], soup: d.sup });
  return parts.filter(p => p.soup.length);
}

const xf = (S, k, o) => {                     // мир → координаты печати
  const out = new Float32Array(S.length);
  for (let i = 0; i < S.length; i += 3) { out[i] = (S[i] - o.x) * k; out[i + 1] = -(S[i + 2] - o.z) * k; out[i + 2] = S[i + 1] * k; }
  return out;
};
/** общие вершины (для OBJ/3MF): индексированная сетка из супа */
function weld(S) {
  const map = new Map(), V = [], T = new Uint32Array(S.length / 3);
  for (let i = 0; i < S.length; i += 3) {
    const key = `${Math.round(S[i] * 1000)},${Math.round(S[i + 1] * 1000)},${Math.round(S[i + 2] * 1000)}`;
    let j = map.get(key); if (j === undefined) { j = V.length / 3; map.set(key, j); V.push(S[i], S[i + 1], S[i + 2]); }
    T[i / 3] = j;
  }
  return { V, T };
}
const f4 = (v) => (Math.round(v * 1e4) / 1e4).toString();

export function buildStl(parts, k, o, base, split) {
  if (!split) return [{ name: `${base}.stl`, data: binaryStl(parts.map(p => p.soup), k, o, 'Ten Imeni'), mime: 'model/stl' }];
  return parts.map(p => ({ name: `${base}_${p.key}.stl`, data: binaryStl([p.soup], k, o, 'Ten Imeni - ' + p.key), mime: 'model/stl', part: p }));
}

export function buildObj(parts, k, o, base) {
  const enc = new TextEncoder();
  let obj = `# Тень Имени — по цветам: ${parts.map(p => p.name).join(', ')}\nmtllib ${base}.mtl\n`, off = 1;
  let mtl = '# Тень Имени — цвета печати\n';
  for (const p of parts) {
    const c = p.color.map(v => (v / 255).toFixed(4));
    mtl += `newmtl ${p.key}\nKd ${c.join(' ')}\nKa 0 0 0\nKs 0.1 0.1 0.1\nd 1\nillum 2\n\n`;
    const { V, T } = weld(xf(p.soup, k, o)), lines = [`o ${p.key}`, `usemtl ${p.key}`];
    for (let i = 0; i < V.length; i += 3) lines.push(`v ${f4(V[i])} ${f4(V[i + 1])} ${f4(V[i + 2])} ${c.join(' ')}`);   // + цвет вершины
    for (let i = 0; i < T.length; i += 3) lines.push(`f ${T[i] + off} ${T[i + 1] + off} ${T[i + 2] + off}`);
    off += V.length / 3; obj += lines.join('\n') + '\n';
  }
  return [{ name: `${base}.obj`, data: enc.encode(obj), mime: 'model/obj' }, { name: `${base}.mtl`, data: enc.encode(mtl), mime: 'text/plain' }];
}

export function build3mf(parts, k, o, base) {
  const enc = new TextEncoder();
  const objs = [], items = [];
  parts.forEach((p, n) => {
    const { V, T } = weld(xf(p.soup, k, o)), id = n + 2, vs = [], ts = [];
    for (let i = 0; i < V.length; i += 3) vs.push(`<vertex x="${f4(V[i])}" y="${f4(V[i + 1])}" z="${f4(V[i + 2])}"/>`);
    for (let i = 0; i < T.length; i += 3) if (T[i] !== T[i + 1] && T[i + 1] !== T[i + 2] && T[i] !== T[i + 2]) ts.push(`<triangle v1="${T[i]}" v2="${T[i + 1]}" v3="${T[i + 2]}"/>`);
    objs.push(`<object id="${id}" name="${p.name}" type="model" pid="1" pindex="${n}"><mesh><vertices>${vs.join('')}</vertices><triangles>${ts.join('')}</triangles></mesh></object>`);
    items.push(`<item objectid="${id}"/>`);
  });
  const model = `<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="ru-RU" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">${base}</metadata><metadata name="Application">Тень Имени</metadata>
<resources><basematerials id="1">${parts.map(p => `<base name="${p.name}" displaycolor="${HEX(p.color)}FF"/>`).join('')}</basematerials>
${objs.join('\n')}</resources>
<build>${items.join('')}</build></model>`;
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

/** Файлы для сохранения: формат 'stl' | 'obj' | '3mf', split — по цветам */
export function buildExport(d, k, base, fmt, split = true) {
  const parts = colorParts(d), o = { x: d.pedInfo.cx, z: d.pedInfo.cz };
  if (fmt === 'obj') return buildObj(split ? parts : [{ ...parts[0], key: 'model', name: 'Модель', soup: cat(parts.map(p => p.soup)) }], k, o, base);
  if (fmt === '3mf') return build3mf(split ? parts : [{ ...parts[0], key: 'model', name: 'Модель', soup: cat(parts.map(p => p.soup)) }], k, o, base);
  return buildStl(parts, k, o, base, split);
}
