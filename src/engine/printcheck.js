/* Проверка «печатается ли без поддержек». Модель разбивается на вертикальные столбики (сетка h, мм); в каждом по числу
   оборотов поверхности находятся сплошные отрезки — пересечения ветвей и листьев не мешают. Низ каждого отрезка
   должен опираться: либо на стол, либо рядом (на расстоянии d) ниже на d / tg(угла) уже есть материал.
   Что не опирается, собирается в пятна: пятно без единой опоры по краю — «начало в воздухе» (так печатать нельзя),
   пятно с опорой — нависание круче предела; его площадь и ширину сообщаем. side — опорой считается и сосед по слою,
   который сам на чём-то лежит: слой там сплошной, это навес, а не начало в воздухе. */
export function printCheck(soups, { h = 0.8, angle = 55, minArea = 3, side = false } = {}) {
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, yMin = 1e9;
  for (const S of soups) for (let j = 0; j < S.length; j += 3) { x0 = Math.min(x0, S[j]); x1 = Math.max(x1, S[j]); z0 = Math.min(z0, S[j + 2]); z1 = Math.max(z1, S[j + 2]); yMin = Math.min(yMin, S[j + 1]); }
  if (x1 < x0) return { islands: 0, over: 0, area: 0, spots: [] };
  x0 -= h * 4.137; z0 -= h * 4.219; const nx = Math.ceil((x1 - x0) / h) + 5, nz = Math.ceil((z1 - z0) / h) + 5, col = new Array(nx * nz);
  for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const ax = S[j], ay = S[j + 1], az = S[j + 2], bx = S[j + 3], by = S[j + 4], bz = S[j + 5], cx = S[j + 6], cy = S[j + 7], cz = S[j + 8];
    const den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(den) < 1e-9) continue;
    const i0 = Math.ceil((Math.min(ax, bx, cx) - x0) / h), i1 = Math.floor((Math.max(ax, bx, cx) - x0) / h), k0 = Math.ceil((Math.min(az, bz, cz) - z0) / h), k1 = Math.floor((Math.max(az, bz, cz) - z0) / h);
    for (let k = k0; k <= k1; k++) for (let i = i0; i <= i1; i++) {
      const x = x0 + i * h, z = z0 + k * h, u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / den, v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / den, w = 1 - u - v;
      if (u < 0 || v < 0 || w < 0) continue;
      const q = k * nx + i; (col[q] || (col[q] = [])).push(u * ay + v * by + w * cy, den > 0 ? 1 : -1);   // den > 0 — нормаль вверх или вниз, одинаково для всех сеток
    }
  }
  // отрезки [низ, верх] каждого столбика
  const seg = new Array(nx * nz);
  for (let q = 0; q < col.length; q++) {
    const a = col[q]; if (!a) continue; const n = a.length / 2, id = Array.from({ length: n }, (_, i) => i).sort((p, r) => a[2 * p] - a[2 * r]), out = [];
    let wn = 0, lo = 0; const sg = Math.sign(a[2 * id[0] + 1]);
    for (const i of id) { const was = wn; wn += a[2 * i + 1] * sg; if (was <= 0 && wn > 0) lo = a[2 * i]; else if (was > 0 && wn <= 0) { if (out.length && lo - out[out.length - 1] < 0.15) out[out.length - 1] = a[2 * i]; else if (a[2 * i] - lo > 0.05) out.push(lo, a[2 * i]); } }
    seg[q] = out;
  }
  const solid = (q, y) => { const s = seg[q]; if (s) for (let i = 0; i < s.length; i += 2) if (y >= s[i] - 0.05 && y <= s[i + 1] + 0.05) return true; return false; };
  const t = Math.tan(angle * Math.PI / 180), nb = [];
  for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) { const d = Math.hypot(a, b); if (d && d <= 3.2) nb.push([a, b, d * h / t]); }
  const bad = new Map();
  for (let k = 3; k < nz - 3; k++) for (let i = 3; i < nx - 3; i++) {
    const q = k * nx + i, s = seg[q]; if (!s) continue;
    for (let e = 0; e < s.length; e += 2) { const y = s[e]; if (y < yMin + 0.4) continue; if (!nb.some(([a, b, dy]) => solid(q + b * nx + a, y - dy))) { if (!bad.has(q)) bad.set(q, []); bad.get(q).push(y); } }
  }
  // пятна
  const spots = [];
  for (const [q0, ys] of bad) while (ys.length) {
    const st = [[q0, ys.pop()]]; let n = 0, held = false, lowY = 1e9, sx = 0, sz = 0, sy = 0;
    while (st.length) {
      const [q, y] = st.pop(); n++; lowY = Math.min(lowY, y); sx += q % nx; sz += (q / nx) | 0; sy += y;
      for (const d of [1, -1, nx, -nx, nx + 1, nx - 1, -nx + 1, -nx - 1]) {
        const b = bad.get(q + d); let took = false; if (b) for (let i = b.length - 1; i >= 0; i--) if (Math.abs(b[i] - y) < 2 * h) { st.push([q + d, b[i]]); b.splice(i, 1); took = true; }
        if (!took && !held && (solid(q + d, y - h * 0.5) || side && !b && solid(q + d, y + h * 0.4))) held = true;
      }
    }
    if (n * h * h >= minArea || (!held && n * h * h > 1)) spots.push({ x: x0 + sx / n * h, y: sy / n, z: z0 + sz / n * h, area: n * h * h, held, low: lowY });
  }
  spots.sort((a, b) => b.area - a.area);
  return { islands: spots.filter(s => !s.held).length, over: spots.filter(s => s.held).length, area: spots.reduce((a, s) => a + s.area, 0), max: spots[0]?.area || 0, spots };
}

/* Сколько отдельных кусков в модели: поверхность раскладывается по вокселям h, соседние — один кусок. */
export function pieces(soups, h = 0.7) {
  let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
  for (const S of soups) for (let j = 0; j < S.length; j += 3) { const x = S[j], y = S[j + 1], z = S[j + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  if (x1 < x0) return 0;
  const NX = Math.ceil((x1 - x0) / h) + 4, NY = Math.ceil((y1 - y0) / h) + 4, NZ = Math.ceil((z1 - z0) / h) + 4, SY = NZ, SX = NZ * NY, bits = new Uint32Array((NX * SX >>> 5) + 1), st = [], D = [];
  for (const S of soups) for (let j = 0; j < S.length; j += 9) {
    const ax = S[j] - x0, ay = S[j + 1] - y0, az = S[j + 2] - z0, ux = S[j + 3] - S[j], uy = S[j + 4] - S[j + 1], uz = S[j + 5] - S[j + 2], vx = S[j + 6] - S[j], vy = S[j + 7] - S[j + 1], vz = S[j + 8] - S[j + 2];
    const n = Math.max(1, Math.ceil(Math.sqrt(Math.max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz, (ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2)) / 0.6));
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) { const u = a / n, v = b / n, q = (((ax + ux * u + vx * v) / h | 0) + 1) * SX + (((ay + uy * u + vy * v) / h | 0) + 1) * SY + ((az + uz * u + vz * v) / h | 0) + 1; bits[q >>> 5] |= 1 << (q & 31); }
  }
  for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) D.push(x * SX + y * SY + z);
  let n = 0;
  for (let w = 0; w < bits.length; w++) while (bits[w]) {
    const s = w * 32 + (31 - Math.clz32(bits[w] & -bits[w])); n++; bits[w] &= bits[w] - 1; st.push(s);
    while (st.length) { const v = st.pop(); for (let k = 0; k < 26; k++) { const q = v + D[k], m = 1 << (q & 31); if (bits[q >>> 5] & m) { bits[q >>> 5] &= ~m; st.push(q); } } }
  }
  return n;
}
