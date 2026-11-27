/* Замкнутые (watertight) мелкие детали в виде «суп»-треугольников: лист, веточка, ножка-пластина, подставка.
   Все треугольники ориентированы нормалью наружу. Координаты мира, мм. */

// Контур листа в локальных координатах: x ∈ [-0.5, 0.5] (длина), y — ширина, z ∈ [-0.5, 0.5] (толщина)
const LEAF_N = 7;
export const LEAF_OUTLINE = (() => {
  const pts = [];
  for (let i = 0; i <= LEAF_N; i++) { const t = i / LEAF_N, x = t - 0.5, w = 0.5 * Math.pow(Math.sin(Math.PI * t), 0.85) * (1 - 0.25 * t); pts.push([x, w]); }
  for (let i = LEAF_N - 1; i >= 1; i--) { const t = i / LEAF_N, x = t - 0.5, w = 0.5 * Math.pow(Math.sin(Math.PI * t), 0.85) * (1 - 0.25 * t); pts.push([x, -w]); }
  return pts.reverse(); // против часовой стрелки при взгляде с +z
})();

function tri(out, a, b, c) { out.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); }

/** Призма по выпуклому контуру (против ч.с. при взгляде вдоль +n): нижнее кольцо B, верхнее T */
function prism(out, B, T) {
  const n = B.length;
  for (let i = 1; i < n - 1; i++) { tri(out, T[0], T[i], T[i + 1]); tri(out, B[0], B[i + 1], B[i]); }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; tri(out, B[i], B[j], T[j]); tri(out, B[i], T[j], T[i]); }
}

/** Лист: a — ось длины (уже умноженная на длину), b — ширины, n — толщины, c — центр */
export function leaf(out, a, b, n, c) {
  const B = [], T = [];
  for (const [x, y] of LEAF_OUTLINE) {
    const p = [c[0] + a[0] * x + b[0] * y, c[1] + a[1] * x + b[1] * y, c[2] + a[2] * x + b[2] * y];
    B.push([p[0] - n[0] * 0.5, p[1] - n[1] * 0.5, p[2] - n[2] * 0.5]);
    T.push([p[0] + n[0] * 0.5, p[1] + n[1] * 0.5, p[2] + n[2] * 0.5]);
  }
  // проверяем ориентацию (a×b)·n > 0 → верх = +n
  const cr = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  if (cr[0] * n[0] + cr[1] * n[1] + cr[2] * n[2] >= 0) prism(out, B, T); else prism(out, T, B);
}

function basis(d) {
  const l = Math.hypot(d[0], d[1], d[2]) || 1, z = [d[0] / l, d[1] / l, d[2] / l];
  const h = Math.abs(z[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  let x = [h[1] * z[2] - h[2] * z[1], h[2] * z[0] - h[0] * z[2], h[0] * z[1] - h[1] * z[0]];
  const xl = Math.hypot(x[0], x[1], x[2]); x = x.map(v => v / xl);
  const y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
  return { x, y, z, l };
}

/** Тонкая веточка — 6-гранный цилиндр от p к q радиуса r */
export function rod(out, p, q, r, sides = 6) {
  const d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], { x, y } = basis(d);
  const B = [], T = [];
  for (let i = 0; i < sides; i++) {
    const a = (i / sides) * Math.PI * 2, cx = Math.cos(a) * r, cy = Math.sin(a) * r;
    const o = [x[0] * cx + y[0] * cy, x[1] * cx + y[1] * cy, x[2] * cx + y[2] * cy];
    B.push([p[0] + o[0], p[1] + o[1], p[2] + o[2]]); T.push([q[0] + o[0], q[1] + o[1], q[2] + o[2]]);
  }
  prism(out, B, T);
}

/** Ножка «ребром к свету»: пластина в плоскости, проходящей через лампу L и точки A, B.
    Ширина вдоль луча w (мм), толщина th (мм). Её тень — линия толщиной th/s. */
export function fin(out, L, A, B, w, th) {
  const ra = [A[0] - L[0], A[1] - L[1], A[2] - L[2]], rb = [B[0] - L[0], B[1] - L[1], B[2] - L[2]];
  const la = Math.hypot(...ra), lb = Math.hypot(...rb);
  const ua = ra.map(v => v / la), ub = rb.map(v => v / lb);
  let n = [ra[1] * rb[2] - ra[2] * rb[1], ra[2] * rb[0] - ra[0] * rb[2], ra[0] * rb[1] - ra[1] * rb[0]];
  const nl = Math.hypot(...n) || 1; n = n.map(v => v / nl * th * 0.5);
  const h = w / 2;
  const q = [
    [A[0] - ua[0] * h, A[1] - ua[1] * h, A[2] - ua[2] * h],
    [B[0] - ub[0] * h, B[1] - ub[1] * h, B[2] - ub[2] * h],
    [B[0] + ub[0] * h, B[1] + ub[1] * h, B[2] + ub[2] * h],
    [A[0] + ua[0] * h, A[1] + ua[1] * h, A[2] + ua[2] * h],
  ];
  const Bt = q.map(p => [p[0] - n[0], p[1] - n[1], p[2] - n[2]]), Tp = q.map(p => [p[0] + n[0], p[1] + n[1], p[2] + n[2]]);
  // ориентация: (q1-q0)×(q3-q0) должна смотреть по +n
  const e1 = [q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2]], e2 = [q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2]];
  const cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
  if (cr[0] * n[0] + cr[1] * n[1] + cr[2] * n[2] >= 0) prism(out, Bt, Tp); else prism(out, Tp, Bt);
}

/** Подставка: эллипс (cx, cz, rx, rz), низ y = 0, верх — наклонная плоскость topY(z) */
export function pedestal(out, ped, topY, seg = 72) {
  const B = [], T = [];
  for (let i = 0; i < seg; i++) {
    // против часовой стрелки при взгляде сверху (+y): x = cos, z = −sin
    const a = (i / seg) * Math.PI * 2, x = ped.cx + Math.cos(a) * ped.rx, z = ped.cz - Math.sin(a) * ped.rz;
    B.push([x, 0, z]); T.push([x, topY(z), z]);
  }
  prism(out, B, T);
}

export function soupVolume(S) {
  let v = 0;
  for (let j = 0; j < S.length; j += 9)
    v += (S[j] * (S[j + 4] * S[j + 8] - S[j + 5] * S[j + 7]) - S[j + 1] * (S[j + 3] * S[j + 8] - S[j + 5] * S[j + 6]) + S[j + 2] * (S[j + 3] * S[j + 7] - S[j + 4] * S[j + 6])) / 6;
  return v;
}
