/* Экспорт STL (двоичный). Мир: y вверх → STL: z вверх, стол z = 0, центр подставки в начале координат. */

function expand(pos, idx) {
  if (!idx) return pos;
  const out = new Float32Array(idx.length * 3);
  for (let i = 0; i < idx.length; i++) { const j = idx[i] * 3; out[3 * i] = pos[j]; out[3 * i + 1] = pos[j + 1]; out[3 * i + 2] = pos[j + 2]; }
  return out;
}

export function binaryStl(soups, k, origin, name = 'Ten Imeni') {
  let n = 0; for (const s of soups) n += s.length / 9;
  const buf = new ArrayBuffer(84 + 50 * n), dv = new DataView(buf);
  const head = new TextEncoder().encode(name.slice(0, 79)); new Uint8Array(buf, 0, 80).set(head);
  dv.setUint32(80, n, true);
  let o = 84;
  const p = [0, 0, 0, 0, 0, 0, 0, 0, 0];
  for (const S of soups) for (let t = 0; t < S.length; t += 9) {
    for (let v = 0; v < 3; v++) {
      const x = S[t + 3 * v], y = S[t + 3 * v + 1], z = S[t + 3 * v + 2];
      p[3 * v] = (x - origin.x) * k; p[3 * v + 1] = -(z - origin.z) * k; p[3 * v + 2] = y * k;
    }
    const ux = p[3] - p[0], uy = p[4] - p[1], uz = p[5] - p[2], vx = p[6] - p[0], vy = p[7] - p[1], vz = p[8] - p[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1;
    dv.setFloat32(o, nx / l, true); dv.setFloat32(o + 4, ny / l, true); dv.setFloat32(o + 8, nz / l, true);
    for (let i = 0; i < 9; i++) dv.setFloat32(o + 12 + 4 * i, p[i], true);
    o += 50;
  }
  return new Uint8Array(buf);
}

/** Возвращает три файла: всё вместе, «ствол» (тело+веточки+подставка), «листья» */
export function buildStlFiles(d, k, baseName) {
  const origin = { x: d.pedInfo.cx, z: d.pedInfo.cz };
  const body = expand(d.pos, d.idx);
  const trunk = [body, d.twigs, d.ped], leaves = [d.leaves];
  const files = [
    { name: `${baseName}.stl`, data: binaryStl([...trunk, ...leaves], k, origin, 'Ten Imeni - vse'), mime: 'model/stl' },
    { name: `${baseName}_stvol.stl`, data: binaryStl(trunk, k, origin, 'Ten Imeni - stvol'), mime: 'model/stl' },
  ];
  if (d.leaves.length) files.push({ name: `${baseName}_listya.stl`, data: binaryStl(leaves, k, origin, 'Ten Imeni - listya'), mime: 'model/stl' });
  return files;
}

export function soupArea(S) {
  let a = 0;
  for (let t = 0; t < S.length; t += 9) {
    const ux = S[t + 3] - S[t], uy = S[t + 4] - S[t + 1], uz = S[t + 5] - S[t + 2], vx = S[t + 6] - S[t], vy = S[t + 7] - S[t + 1], vz = S[t + 8] - S[t + 2];
    a += 0.5 * Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx);
  }
  return a;
}
