/* Общие алгоритмы на сетке: расстояния, скелет, компоненты, шум. Без зависимостей. */

export function mulberry(seed) {
  let a = (seed >>> 0) || 1;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hash3(x, y, z, s) {
  let h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16;
  return (h & 0xffff) / 32767.5 - 1;
}

export function vnoise(x, y, z, s) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = x - xi, yf = y - yi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
  const l = (a, b, t) => a + (b - a) * t;
  return l(l(l(hash3(xi, yi, zi, s), hash3(xi + 1, yi, zi, s), u), l(hash3(xi, yi + 1, zi, s), hash3(xi + 1, yi + 1, zi, s), u), v),
    l(l(hash3(xi, yi, zi + 1, s), hash3(xi + 1, yi, zi + 1, s), u), l(hash3(xi, yi + 1, zi + 1, s), hash3(xi + 1, yi + 1, zi + 1, s), u), v), w);
}

/** Евклидова карта расстояний (Felzenszwalb). feature[i]=1 → расстояние 0. Возвращает расстояние в клетках. */
export function edt(feature, R, C) {
  const INF = 1e20, n = Math.max(R, C), f = new Float64Array(n), d = new Float64Array(n), v = new Int32Array(n), z = new Float64Array(n + 1);
  const g = new Float64Array(R * C);
  for (let i = 0; i < R * C; i++) g[i] = feature[i] ? 0 : INF;
  const dt1 = (len) => {
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < len; q++) {
      let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
      while (s <= z[k]) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); }
      k++; v[k] = q; z[k] = s; z[k + 1] = INF;
    }
    k = 0;
    for (let q = 0; q < len; q++) { while (z[k + 1] < q) k++; d[q] = (q - v[k]) * (q - v[k]) + f[v[k]]; }
  };
  for (let c = 0; c < C; c++) { for (let r = 0; r < R; r++) f[r] = g[r * C + c]; dt1(R); for (let r = 0; r < R; r++) g[r * C + c] = d[r]; }
  for (let r = 0; r < R; r++) { for (let c = 0; c < C; c++) f[c] = g[r * C + c]; dt1(C); for (let c = 0; c < C; c++) g[r * C + c] = d[c]; }
  const out = new Float32Array(R * C);
  for (let i = 0; i < R * C; i++) out[i] = Math.sqrt(g[i]);
  return out;
}

/** Утолщение штриха: какой радиус наращивания нужен, чтобы штрих был ≥ 3 полутеней. */
export function strokeInfo(ink, R, C) {
  const inv = new Uint8Array(R * C);
  let n = 0;
  for (let i = 0; i < R * C; i++) { inv[i] = ink[i] ? 0 : 1; if (ink[i]) n++; }
  if (!n) return { halfW: 0, area: 0 };
  const e = edt(inv, R, C);
  let s = 0; for (let i = 0; i < R * C; i++) if (ink[i]) s += e[i];
  // для штриха полуширины w среднее расстояние ≈ w/2
  return { halfW: 2 * s / n, area: n };
}

export function dilationFor(ink, R, C, cell, penumbra, wordH) {
  const { halfW } = strokeInfo(ink, R, C);
  const need = 1.5 * penumbra;                       // полуширина ≥ 1.5 полутени → штрих ≥ 3 полутени
  const base = 1.5;                                  // мм — минимальная подушка
  return Math.min(0.07 * wordH, Math.max(base, need - halfW * cell));
}

export function dilate(ink, R, C, dilMM, cell) {
  const dInk = edt(ink, R, C), mask = new Uint8Array(R * C), dil = dilMM / cell;
  for (let i = 0; i < R * C; i++) mask[i] = dInk[i] <= dil + 0.01 ? 1 : 0;
  return mask;
}

/** Утончение Чжана–Суэня → скелет */
export function thin(mask, R, C) {
  const im = Uint8Array.from(mask); const del = []; let changed = true;
  while (changed) {
    changed = false;
    for (let pass = 0; pass < 2; pass++) {
      del.length = 0;
      for (let r = 1; r < R - 1; r++) for (let c = 1; c < C - 1; c++) {
        const i = r * C + c; if (!im[i]) continue;
        const p2 = im[i - C], p3 = im[i - C + 1], p4 = im[i + 1], p5 = im[i + C + 1], p6 = im[i + C], p7 = im[i + C - 1], p8 = im[i - 1], p9 = im[i - C - 1];
        const B = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9; if (B < 2 || B > 6) continue;
        const A = (!p2 && p3) + (!p3 && p4) + (!p4 && p5) + (!p5 && p6) + (!p6 && p7) + (!p7 && p8) + (!p8 && p9) + (!p9 && p2);
        if (A !== 1) continue;
        if (pass === 0) { if (p2 * p4 * p6 || p4 * p6 * p8) continue; } else { if (p2 * p4 * p8 || p2 * p6 * p8) continue; }
        del.push(i);
      }
      for (const i of del) im[i] = 0;
      if (del.length) changed = true;
    }
  }
  return im;
}

export function label(mask, R, C) {
  const lab = new Int32Array(R * C); let n = 0; const st = [];
  for (let i = 0; i < R * C; i++) if (mask[i] && !lab[i]) {
    n++; lab[i] = n; st.push(i);
    while (st.length) {
      const p = st.pop(), r = (p / C) | 0, c = p % C;
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        const rr = r + dr, cc = c + dc; if (rr < 0 || cc < 0 || rr >= R || cc >= C) continue;
        const q = rr * C + cc; if (mask[q] && !lab[q]) { lab[q] = n; st.push(q); }
      }
    }
  }
  return { lab, n };
}
