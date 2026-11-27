/* Честная тень: каждая грань модели проецируется из точечной лампы на стену (z = 0)
   и закрашивается на растре. Используется и для проверки (IoU), и для окна «Так выглядит тень»,
   и для ползунка «Повернуть объект». */

/**
 * @param parts  [{pos: Float32Array, idx: Uint32Array|null}]  мировые координаты, мм
 * @param L      {Lx, Ly, D, Wb}   лампа (Lx, Ly, D); Wb — высота низа надписи на стене
 * @param view   {u0, v1, px, W, H}  пиксель (x,y) ↔ стена u = u0+(x+.5)px, высота = Wb + v1 − (y+.5)px
 * @param rot    {ang, cx, cz} | null — поворот объекта вокруг вертикальной оси
 * @param out    Uint8Array(W*H) | undefined
 */
export function rasterShadow(parts, L, view, rot, out) {
  const { W, H, px, u0, v1 } = view;
  const img = out && out.length === W * H ? out : new Uint8Array(W * H);
  img.fill(0);
  const { Lx, Ly, D, Wb } = L;
  const ca = rot ? Math.cos(rot.ang) : 1, sa = rot ? Math.sin(rot.ang) : 0, rcx = rot ? rot.cx : 0, rcz = rot ? rot.cz : 0;
  const ipx = 1 / px, top = Wb + v1;
  for (const part of parts) {
    const P = part.pos, nV = P.length / 3;
    if (!nV) continue;
    const X = new Float32Array(nV), Y = new Float32Array(nV), ok = new Uint8Array(nV);
    for (let v = 0, j = 0; v < nV; v++, j += 3) {
      let x = P[j], y = P[j + 1], z = P[j + 2];
      if (rot) { const dx = x - rcx, dz = z - rcz; x = rcx + dx * ca - dz * sa + (rot.dx || 0); z = rcz + dx * sa + dz * ca + (rot.dz || 0); }   // поворот вокруг оси подставки + сдвиг по столу
      const den = D - z;
      if (den < 1) { ok[v] = 0; continue; }
      const t = D / den, wx = Lx + t * (x - Lx), wy = Ly + t * (y - Ly);
      X[v] = (wx - u0) * ipx - 0.5; Y[v] = (top - wy) * ipx - 0.5; ok[v] = 1;
    }
    const I = part.idx, nT = I ? I.length / 3 : nV / 3;
    for (let t = 0; t < nT; t++) {
      const a = I ? I[3 * t] : 3 * t, b = I ? I[3 * t + 1] : 3 * t + 1, c = I ? I[3 * t + 2] : 3 * t + 2;
      if (!ok[a] || !ok[b] || !ok[c]) continue;
      const ax = X[a], ay = Y[a], bx = X[b], by = Y[b], cx = X[c], cy = Y[c];
      let x0 = Math.ceil(Math.min(ax, bx, cx)), x1 = Math.floor(Math.max(ax, bx, cx));
      let y0 = Math.ceil(Math.min(ay, by, cy)), y1 = Math.floor(Math.max(ay, by, cy));
      if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
      if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 >= W) x1 = W - 1; if (y1 >= H) y1 = H - 1;
      let ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
      if (Math.abs(ar) < 1e-12) continue;
      const inv = 1 / ar;
      for (let y = y0; y <= y1; y++) {
        const row = y * W;
        for (let x = x0; x <= x1; x++) {
          const w0 = ((bx - x) * (cy - y) - (by - y) * (cx - x)) * inv;
          if (w0 < -1e-6) continue;
          const w1 = ((cx - x) * (ay - y) - (cy - y) * (ax - x)) * inv;
          if (w1 < -1e-6 || w0 + w1 > 1 + 1e-6) continue;
          img[row + x] = 1;
        }
      }
    }
  }
  return img;
}

/** Сравнение тени с маской слова. Эталон — само слово под той же лампой (маска, размытая той же
    полутенью): так модель сравнивается с идеальной тенью, а не с бесконечно резкой.
    Растр: sub×sub пикселей на клетку маски, поля mC/mR клеток. Ниже линии низа надписи — тень стола
    и подставки, она в сравнение не входит (как и полоса полутени над этой линией). */
export function compareWithMask(img, view, mask, R, C, mC, mR, sub, baseRow, blurPx = 0, darkIn = null) {
  const W = view.W, H = view.H;
  // darkIn — готовая карта темноты (слои с разной полутенью уже сложены)
  const dark = darkIn || blurBox(img, W, H, blurPx / 2);
  const mr = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) { const r = ((y / sub) | 0) - mR; if (r < 0 || r >= R) continue; for (let x = 0; x < W; x++) { const c = ((x / sub) | 0) - mC; if (c >= 0 && c < C && mask[r * C + c]) mr[y * W + x] = 1; } }
  const ideal = blurBox(mr, W, H, blurPx / 2);
  let I = 0, U = 0, extra = 0, miss = 0, M = 0;
  const half = (sub * sub) / 2, VC = (W / sub) | 0, VR = (H / sub) | 0, band = Math.ceil(blurPx / 2 / sub);
  const err = new Uint8Array(VC * VR);            // 1 — лишняя тень, 2 — недостающая
  for (let rr = 0; rr < VR; rr++) {
    const r = rr - mR; if (r > baseRow) continue;
    for (let cc = 0; cc < VC; cc++) {
      let ca = 0, cb = 0;
      const y0 = rr * sub, x0 = cc * sub;
      for (let dy = 0; dy < sub; dy++) for (let dx = 0; dx < sub; dx++) { const i = (y0 + dy) * W + x0 + dx; if (dark[i] >= 0.5 || (dark[i] >= 0.3 && ideal[i] < 0.1)) ca++; if (ideal[i] >= 0.5) cb++; }   // заметная нитка (≥30 %) тоже считается
      const a = ca >= half ? 1 : 0, b = cb >= half ? 1 : 0;
      if (a && !b && r > baseRow - band) continue;  // край тени подставки у линии низа
      if (a && b) I++; if (a || b) U++;
      if (a && !b) { extra++; err[rr * VC + cc] = 1; }
      if (b && !a) { miss++; err[rr * VC + cc] = 2; }
      if (b) M++;
    }
  }
  return { iou: I / Math.max(1, U), extra: extra / Math.max(1, M), miss: miss / Math.max(1, M), err, VC, VR };
}

/** Размытие полутенью: разделимый «ящик» радиуса r пикселей (дробный радиус — с весом края). */
export function blurBox(src, W, H, r) {
  const out = new Float32Array(W * H);
  for (let i = 0; i < W * H; i++) out[i] = src[i];
  if (!(r > 0.25)) return out;
  const ri = Math.floor(r), fr = r - ri, norm = 1 / (2 * r + 1);
  const line = new Float32Array(Math.max(W, H)), tmp = new Float32Array(Math.max(W, H));
  const pass = (len, get, set) => {
    for (let i = 0; i < len; i++) line[i] = get(i);
    // префиксные суммы
    let acc = 0; const pre = tmp; for (let i = 0; i < len; i++) { acc += line[i]; pre[i] = acc; }
    const P = (i) => i < 0 ? 0 : pre[Math.min(len - 1, i)];
    for (let i = 0; i < len; i++) {
      let s = P(i + ri) - P(i - ri - 1);
      if (fr > 0) { if (i + ri + 1 < len) s += fr * line[i + ri + 1]; if (i - ri - 1 >= 0) s += fr * line[i - ri - 1]; }
      set(i, s * norm);
    }
  };
  for (let y = 0; y < H; y++) { const o = y * W; pass(W, (i) => out[o + i], (i, v) => { out[o + i] = v; }); }
  for (let x = 0; x < W; x++) pass(H, (i) => out[i * W + x], (i, v) => { out[i * W + x] = v; });
  return out;
}

/** Ажур: слово — это СВЕТ внутри тени предмета. Сравниваем освещённые места внутри силуэта. */
export function compareCarve(img, view, idealDark, region, R, C, mC, mR, sub, rowLimit, blurPx = 0) {
  const W = view.W, H = view.H;
  const dark = blurBox(img, W, H, blurPx / 2);
  const mr = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) { const r = ((y / sub) | 0) - mR; if (r < 0 || r >= R) continue; for (let x = 0; x < W; x++) { const c = ((x / sub) | 0) - mC; if (c >= 0 && c < C && idealDark[r * C + c]) mr[y * W + x] = 1; } }
  const ideal = blurBox(mr, W, H, blurPx / 2);
  let I = 0, U = 0, extra = 0, miss = 0, M = 0;
  const half = (sub * sub) / 2, VC = (W / sub) | 0, VR = (H / sub) | 0;
  const err = new Uint8Array(VC * VR);
  // край силуэта (там, где стенка идёт вдоль луча) не сравниваем: слово всегда внутри
  const band = Math.ceil(blurPx / 2 / sub) + 1;
  const inner = new Uint8Array(R * C);
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    if (!region[r * C + c]) continue; let ok = 1;
    for (let d = 1; d <= band && ok; d++) { if (c - d < 0 || c + d >= C || r - d < 0 || r + d >= R || !region[r * C + c - d] || !region[r * C + c + d] || !region[(r - d) * C + c] || !region[(r + d) * C + c]) ok = 0; }
    inner[r * C + c] = ok;
  }
  for (let rr = 0; rr < VR; rr++) {
    const r = rr - mR; if (r < 0 || r >= R || r > rowLimit) continue;
    for (let cc = 0; cc < VC; cc++) {
      const c = cc - mC; if (c < 0 || c >= C || !inner[r * C + c]) continue;
      let ca = 0, cb = 0;
      for (let dy = 0; dy < sub; dy++) for (let dx = 0; dx < sub; dx++) { const i = (rr * sub + dy) * W + cc * sub + dx; if (dark[i] < 0.5) ca++; if (ideal[i] < 0.5) cb++; }
      const a = ca >= half ? 1 : 0, b = cb >= half ? 1 : 0;    // 1 = светло
      if (a && b) I++; if (a || b) U++; if (b) M++;
      if (b && !a) { extra++; err[rr * VC + cc] = 1; }        // должно быть светло, а темно (перемычка/стенка)
      if (a && !b) { miss++; err[rr * VC + cc] = 2; }         // лишний свет
    }
  }
  return { iou: I / Math.max(1, U), extra: extra / Math.max(1, M), miss: miss / Math.max(1, M), err, VC, VR };
}

/** Тень из двух слоёв с разной полутенью (что ближе к лампе — размыто сильнее). Темнота складывается
    как 1 − (1 − a)(1 − b): доли закрытого диска лампы. */
export function layeredDark(imgA, blurA, imgB, blurB, W, H) {
  const a = blurBox(imgA, W, H, blurA / 2), b = blurBox(imgB, W, H, blurB / 2);
  for (let i = 0; i < a.length; i++) a[i] = 1 - (1 - Math.min(1, a[i])) * (1 - Math.min(1, b[i]));
  return a;
}
