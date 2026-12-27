/* ЦВЕТЫ ПО ФОРМУЛАМ. Готовых моделей нет: каждый цветок растёт из чисел.
   Лепестки идут по золотому углу (137,5°), как в природе: внутренние прямые и тугие, внешние шире и раскрыты сильнее.
   Профиль лепестка — это угол к вертикали, проинтегрированный от основания к краю. Угол ограничен: цветок печатается
   чашей вверх без опор, положе идёт только самый край (отгиб в пару слоёв).
   Местные координаты: основание в нуле, ось — вверх, размеры в мм. */
const GOLD = Math.PI * (3 - Math.sqrt(5)), TAU = Math.PI * 2, { sin, cos, exp, abs, min, max, hypot, pow, round, PI } = Math;
const mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, x) => { const t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const tri = (o, a, b, c) => { o.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); };

/** лист с толщиной: g[v][u] — точки средней поверхности; оболочка замкнута */
function sheet(out, g, th) {
  const n = g.length - 1, m = g[0].length - 1, f = out.length, A = [], B = [];
  for (let i = 0; i <= n; i++) {
    const a = [], b = [];
    for (let j = 0; j <= m; j++) {
      const P = g[i][j], U = g[i][min(m, j + 1)], u = g[i][max(0, j - 1)], V = g[min(n, i + 1)][j], v = g[max(0, i - 1)][j];
      const x = [U[0] - u[0], U[1] - u[1], U[2] - u[2]], y = [V[0] - v[0], V[1] - v[1], V[2] - v[2]];
      let N = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]; const l = hypot(...N) || 1, t = (typeof th === 'function' ? th(i / n, j / m) : th) / 2 / l;
      a.push([P[0] + N[0] * t, P[1] + N[1] * t, P[2] + N[2] * t]); b.push([P[0] - N[0] * t, P[1] - N[1] * t, P[2] - N[2] * t]);
    }
    A.push(a); B.push(b);
  }
  const q = (a, b, c, d) => { tri(out, a, b, c); tri(out, a, c, d); };
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { q(A[i][j], A[i][j + 1], A[i + 1][j + 1], A[i + 1][j]); q(B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]); }
  for (let i = 0; i < n; i++) { q(A[i][0], A[i + 1][0], B[i + 1][0], B[i][0]); q(A[i][m], B[i][m], B[i + 1][m], A[i + 1][m]); }
  for (let j = 0; j < m; j++) { q(A[0][j], B[0][j], B[0][j + 1], A[0][j + 1]); q(A[n][j], A[n][j + 1], B[n][j + 1], B[n][j]); }
  outward(out, f);
}
/** тело вращения по профилю [r, y] снизу вверх */
function lathe(out, prof, k = 12, wob = 0) {
  const f = out.length, R = prof.map(([r, y], i) => Array.from({ length: k }, (_, j) => { const a = j / k * TAU + wob * i, s = r; return [cos(a) * s, y, sin(a) * s]; })), n = prof.length - 1, c0 = [0, prof[0][1], 0], c1 = [0, prof[n][1], 0];
  for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const e = (j + 1) % k; tri(out, R[i][j], R[i + 1][e], R[i][e]); tri(out, R[i][j], R[i + 1][j], R[i + 1][e]); }
  for (let j = 0; j < k; j++) { const e = (j + 1) % k; tri(out, c0, R[0][j], R[0][e]); tri(out, c1, R[n][e], R[n][j]); }
  outward(out, f);
}
function outward(o, f) { let v = 0; for (let j = f; j < o.length; j += 9) v += o[j] * (o[j + 4] * o[j + 8] - o[j + 5] * o[j + 7]) - o[j + 1] * (o[j + 3] * o[j + 8] - o[j + 5] * o[j + 6]) + o[j + 2] * (o[j + 3] * o[j + 7] - o[j + 4] * o[j + 6]); if (v < 0) for (let j = f; j < o.length; j += 9) for (let k = 0; k < 3; k++) { const t = o[j + 3 + k]; o[j + 3 + k] = o[j + 6 + k]; o[j + 6 + k] = t; } }

const STEEP = 0.8;            // предел наклона лепестка к вертикали, рад (46°)
/** профиль лепестка: [радиус, высота] вдоль его длины; ang(v) — угол к вертикали */
const profile = (r0, y0, len, ang, n) => { let r = r0, y = y0; const P = [[r, y]]; for (let i = 1; i <= n; i++) { const a = ang((i - 0.5) / n); r += sin(a) * len / n; y += cos(a) * len / n; P.push([r, y]); } return P; };

/** РОЗА. R — радиус, g: open 0…1 (бутон → распустилась), full 0…1 (сколько лепестков), curl — отгиб края. th — толщина лепестка */
export function rose(R, g, rnd, th = 0.95) {
  const n = round(mix(5, 8, g.full) + min(6, max(0, (R - 5) * 0.55))), spin = rnd() * TAU, pet = [], NV = R > 8 ? 6 : 5, NU = R > 8 ? 5 : 4, L = [];
  for (let i = 0; i < n; i++) {
    const k = n > 1 ? i / (n - 1) : 1, lean = mix(0.04, 0.4, pow(k, 1.25)) * mix(0.6, 1.15, g.open), len = mix(1.15, 1.32, k), curl = mix(0.05, 0.85, k * k) * mix(0.35, 1, g.open) * g.curl;
    const ang = (v) => { const a = min(STEEP, lean + 0.75 * exp(-v * mix(9, 3.2, k)) * mix(0.5, 1, k)); return a + curl * smooth(0.72, 1, v); };
    L.push({ k, len, ang, r0: mix(0.05, 0.13, k), y0: mix(0.2, 0.02, k), az: i * GOLD + spin, wide: mix(1.55, 0.8, pow(k, 0.7)), ph: rnd() * TAU });
  }
  const last = profile(L[n - 1].r0, L[n - 1].y0, L[n - 1].len, L[n - 1].ang, 24), S = R / max(...last.map(p => p[0])), top = Math.max(...last.map(p => p[1]));
  for (const q of L) {
    const P = profile(q.r0, q.y0, q.len, q.ang, 24), G = [];
    for (let i = 0; i <= NV; i++) {
      const row = []; for (let j = 0; j <= NU; j++) {
        const u = j / NU * 2 - 1, v = i / NV * (1 - 0.3 * pow(abs(u), 2.6)), t = v * 24, a = min(23, t | 0), f = t - a, wv = 0.045 * sin(5 * u + q.ph) * v * v * v * q.k, r = mix(P[a][0], P[a + 1][0], f) * (1 + 0.05 * u) + wv, y = mix(P[a][1], P[a + 1][1], f) + wv * 0.7, z = q.az + u * q.wide;
        row.push([cos(z) * r * S, y * S, sin(z) * r * S]);
      }
      G.push(row);
    }
    sheet(pet, G, th);
  }
  // сердцевина: без неё лепестки держались бы только у основания
  const core = [], c = profile(0.1, 0, 1, (v) => min(STEEP, mix(0.75, 0.05, smooth(0, 0.45, v))), 8).map(([r, y]) => [r * S * 0.96, y * S * 0.98]);
  lathe(pet, [...c, [c[8][0] * 0.55, c[8][1] + 0.1 * S], [0.02, c[8][1] + 0.13 * S]], 14);
  // чашелистики
  const cal = []; for (let i = 0; i < 5; i++) { const az = i / 5 * TAU + spin, G = []; for (let a = 0; a <= 4; a++) { const v = a / 4, r = mix(0.12, 0.5, v) * S, y = (0.36 * v + 0.02) * S; G.push([-1, 0, 1].map(u => { const w = u * 0.5 * (1 - v * v * 0.96) * (0.3 + v); return [cos(az + w) * r, y, sin(az + w) * r]; })); } sheet(cal, G, th * 0.85); }
  lathe(cal, [[max(0.8, 0.1 * R), -0.12 * R], [0.2 * R, 0.1 * R], [0.24 * R, 0.24 * R], [0.05, 0.3 * R]], 10);
  return { pet, core, cal, h: top * S };
}
/** ЦВЕТОК САКУРЫ (яблони, жасмина): пять лепестков чашей, выемка на краю, тычинки */
export function blossom(R, g, rnd, th = 0.95) {
  const n = g.five || 5, spin = rnd() * TAU, pet = [], core = [], cal = [], lean = mix(0.55, 0.78, g.open), NV = 4, NU = 4, r0 = 0.12, len = (1 - r0) / sin(lean), w0 = PI / n;
  for (let i = 0; i < n; i++) {
    const az = i / n * TAU + spin + (rnd() - 0.5) * 0.12, tw = (rnd() - 0.5) * 0.12, G = [];
    for (let a = 0; a <= NV; a++) {
      const row = []; for (let j = 0; j <= NU; j++) {
        const u = j / NU * 2 - 1, edge = 1 - 0.26 * u * u - (g.notch ?? 0.13) * exp(-u * u / 0.05), v = a / NV * edge, w = w0 * (0.8 + 0.34 * sin(PI * min(1, v * 0.86 + 0.1))), ang = min(STEEP, lean + 0.1 * (0.5 - v)), r = r0 + sin(ang) * len * v, y = cos(ang) * len * v + 0.05 * u * u + tw * u * v;
        row.push([cos(az + u * w) * r * R, y * R, sin(az + u * w) * r * R]);
      }
      G.push(row);
    }
    sheet(pet, G, th);
  }
  lathe(core, [[0.1 * R, 0], [0.24 * R, 0.17 * R], [0.24 * R, 0.3 * R], [0.13 * R, 0.4 * R], [0.02, 0.42 * R]], 10);
  lathe(cal, [[max(0.75, 0.09 * R), -0.12 * R], [0.15 * R, 0.03 * R], [0.2 * R, 0.1 * R], [0.03, 0.14 * R]], 8);
  return { pet, core, cal, h: cos(lean) * len * R };
}
/** БОКАЛ (тюльпан, магнолия): шесть широких лепестков в два ряда, остриё на краю; open — от закрытого бокала до распахнутой чаши */
export function cup(R, g, rnd, th = 0.95) {
  const spin = rnd() * TAU, pet = [], core = [], cal = [], NV = 5, NU = 4, S0 = []; let S = 1;
  for (const pass of [0, 1]) for (let i = 0; i < 6; i++) {
    const out = i < 3 ? 1 : 0, lean = mix(0.06, 0.34, g.open) * (0.75 + 0.35 * out), len = 1.5 - 0.1 * out, P = profile(0.09 + 0.04 * out, 0.02, len, (v) => min(STEEP, lean + 0.95 * exp(-v * 4.2) - mix(0.42, 0, g.open) * smooth(0.55, 1, v) + 0.35 * g.open * out * smooth(0.8, 1, v)), 20);
    if (!pass) { S0.push(Math.max(...P.map(p => p[0]))); continue; } S = R / Math.max(...S0);
    const az = i * TAU / 3 + out * PI / 3 + spin, wide = 0.82 - 0.05 * out, ph = (rnd() - 0.5) * 0.05, G = [];
    for (let a = 0; a <= NV; a++) { const row = []; for (let j = 0; j <= NU; j++) { const u = j / NU * 2 - 1, v = a / NV * (1 - 0.34 * pow(abs(u), 1.7)), t = min(19.99, v * 20), q = t | 0, e = t - q, r = mix(P[q][0], P[q + 1][0], e) + ph * v * u, y = mix(P[q][1], P[q + 1][1], e), z = az + u * wide; row.push([cos(z) * r * S, y * S, sin(z) * r * S]); } G.push(row); }
    sheet(pet, G, th);
  }
  lathe(core, [[0.1 * S, 0], [0.2 * S, 0.12 * S], [0.17 * S, 0.5 * S], [0.2 * S, 0.62 * S], [0.1 * S, 0.72 * S], [0.02, 0.74 * S]], 9);
  lathe(cal, [[max(0.8, 0.08 * R), -0.12 * R], [0.17 * S, 0.02 * S], [0.24 * S, 0.12 * S], [0.04, 0.16 * S]], 8);
  return { pet, core, cal, h: 1.4 * S };
}
/** БУТОН: капля в чашелистиках */
export function bud(R, g, rnd) {
  const pet = [], cal = [], tw = 0.18 + 0.2 * rnd();
  lathe(pet, [[0.5 * R, 0.3 * R], [R, 1.05 * R], [0.98 * R, 1.6 * R], [0.62 * R, 2.35 * R], [0.05, 2.9 * R]], 9, tw);
  lathe(cal, [[max(0.75, 0.3 * R), -0.2 * R], [0.62 * R, 0.25 * R], [1.08 * R, 0.95 * R], [0.8 * R, 1.25 * R], [0.1, 1.3 * R]], 9);
  return { pet, core: [], cal, h: 2.9 * R };
}
/** ЛИСТ НА ЧЕРЕШКЕ: L — длина, w — полуширина; растёт из нуля вдоль +X и вверх, к вертикали не положе STEEP */
export function blade(L, w, rnd, th = 1.1) {
  const out = [], a0 = 0.25 + 0.2 * rnd(), a1 = 0.6 + 0.2 * rnd(), side = (rnd() - 0.5) * 0.5, fold = 0.25 + 0.25 * rnd(), NV = 6, n0 = 0.18, G = []; let x = 0, y = 0, z = 0;
  for (let i = 0; i <= NV; i++) {
    const v = i / NV, a = min(STEEP, mix(a0, a1, v)), s = L / NV; if (i) { x += sin(a) * s; y += cos(a) * s; z += side * s * v; }
    const u = max(0, (v - n0) / (1 - n0)), h = v < n0 ? 0.7 : 0.7 + w * pow(sin(PI * pow(u, 0.72)), 0.9) * (1 + 0.1 * (i % 2)), t = v === 1 ? 0.25 : h;
    G.push([-1, -0.5, 0, 0.5, 1].map(q => [x - cos(a) * abs(q) * t * fold * 0.5, y + sin(a) * abs(q) * t * fold * 0.5 + abs(q) * t * 0.12, z + q * t]));
  }
  sheet(out, G, (v) => v < 0.35 ? th * 1.5 : th); return out;
}
