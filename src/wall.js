/* Рисует стену спереди с тенью. Тень — растр из того же расчёта, что и проверка, размытый полутенью лампы. */
import { blurBox } from './engine/raster.js';

const WALL = [238, 230, 216], TABLE = [92, 72, 54], SH = [44, 36, 30];

/**
 * o: { img, W, H, px (мм/пиксель), top (высота стены у верхнего края, мм), blurPx,
 *      err?, errVC?, errSub?, showErr?, label? }
 */
export function drawWall(canvas, o) {
  const { W, H } = o;
  const dark = o.dark || blurBox(o.img, W, H, (o.blurPx || 0) / 2);   // o.dark — готовая карта темноты из расчёта
  const off = document.createElement('canvas'); off.width = W; off.height = H;
  const ctx = off.getContext('2d');
  const im = ctx.createImageData(W, H), d = im.data;
  const cx = W / 2, cy = H * 0.45, rr = Math.hypot(W, H) * 0.6;
  for (let y = 0; y < H; y++) {
    const wallY = o.top - (y + 0.5) * o.px;      // высота над столом, мм
    for (let x = 0; x < W; x++) {
      const i = y * W + x, k = 4 * i;
      let base, lit;
      if (wallY < 0) { base = TABLE; lit = 0.75; }
      else { base = WALL; const q = Math.hypot(x - cx, y - cy) / rr; lit = 1.02 - 0.42 * q * q; }
      const t = wallY < 0 ? Math.min(1, dark[i]) * 0.25 : Math.min(1, dark[i]) * 0.86;   // стол видим сверху — тень на нём слабая
      let r = base[0] * lit * (1 - t) + SH[0] * t, g = base[1] * lit * (1 - t) + SH[1] * t, b = base[2] * lit * (1 - t) + SH[2] * t;
      if (o.showErr && o.err) {
        const e = o.err[((y / o.errSub) | 0) * o.errVC + ((x / o.errSub) | 0)];
        if (e === 1) { r = r * 0.35 + 235 * 0.65; g = g * 0.35 + 50 * 0.65; b = b * 0.35 + 40 * 0.65; }
        else if (e === 2) { r = r * 0.5 + 60 * 0.5; g = g * 0.5 + 150 * 0.5; b = b * 0.5 + 230 * 0.5; }
      }
      d[k] = r; d[k + 1] = g; d[k + 2] = b; d[k + 3] = 255;
    }
  }
  ctx.putImageData(im, 0, 0);
  // авто-рамка: границы тени (и ошибок) + 15 % отступа, чтобы длинные слова не обрезались
  let sx = 0, sy = 0, sw = W, sh = H;
  if (o.fit !== false) {
    let x0 = W, x1 = -1, y0 = H, y1 = -1;
    for (let y = 0; y < H; y++) {
      if (o.top - (y + 0.5) * o.px < -20) continue;              // далеко под столом не смотрим
      for (let x = 0; x < W; x++) {
        const e = o.err && o.showErr ? o.err[((y / o.errSub) | 0) * o.errVC + ((x / o.errSub) | 0)] : 0;
        if (dark[y * W + x] > 0.12 || e) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
    }
    if (x1 > x0 && y1 > y0) {
      const bw = x1 - x0 + 1, bh = y1 - y0 + 1, pad = 0.15 * Math.max(bw, bh);
      sx = x0 - pad; sy = y0 - pad; sw = bw + 2 * pad; sh = bh + 2 * pad;
    }
  }
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const cw = canvas.clientWidth || 320, ch = canvas.clientHeight || 200;
  canvas.width = Math.round(cw * dpr); canvas.height = Math.round(ch * dpr);
  const c2 = canvas.getContext('2d');
  c2.fillStyle = 'rgb(' + WALL.map(v => Math.round(v * 0.62)).join(',') + ')';
  c2.fillRect(0, 0, canvas.width, canvas.height);
  // рамку подгоняем под пропорции окна (растягиваем меньшую сторону), центр — по центру тени
  const ar = canvas.width / canvas.height;
  if (sw / sh < ar) { const nw = sh * ar; sx -= (nw - sw) / 2; sw = nw; } else { const nh = sw / ar; sy -= (nh - sh) / 2; sh = nh; }
  const k = canvas.width / sw;
  c2.imageSmoothingEnabled = true; c2.imageSmoothingQuality = 'high';
  c2.drawImage(off, sx, sy, sw, sh, 0, 0, canvas.width, canvas.height);
  const dx = 0, dy = 0, dw = canvas.width, dh = canvas.height;
  // масштабная линейка 10 см
  const tenCm = 100 / o.px * k;
  if (tenCm > 20 && tenCm < canvas.width * 0.6) {
    c2.strokeStyle = 'rgba(40,32,26,.65)'; c2.lineWidth = 2 * dpr; c2.fillStyle = 'rgba(40,32,26,.8)';
    const x0 = dx + dw - tenCm - 12 * dpr, y0 = dy + dh - 22 * dpr;
    c2.beginPath(); c2.moveTo(x0, y0); c2.lineTo(x0 + tenCm, y0); c2.moveTo(x0, y0 - 4 * dpr); c2.lineTo(x0, y0 + 4 * dpr); c2.moveTo(x0 + tenCm, y0 - 4 * dpr); c2.lineTo(x0 + tenCm, y0 + 4 * dpr); c2.stroke();
    c2.font = `${11 * dpr}px system-ui, sans-serif`; c2.fillText('10 см', x0 + 4 * dpr, y0 + 15 * dpr);
  }
  return { dx, dy, k };
}

/** Предпросмотр шага 1: маска (R×C клеток) → растр 2×2 на клетку */
export function drawMaskPreview(canvas, m) {
  const sub = 2, mC = Math.round(m.C * 0.06), mR = Math.round(m.R * 0.06);
  const W = (m.C + 2 * mC) * sub, H = (m.R + 2 * mR) * sub, img = new Uint8Array(W * H);
  let maxRow = 0; for (let i = 0; i < m.R * m.C; i++) if (m.mask[i]) maxRow = Math.max(maxRow, (i / m.C) | 0);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const r = ((y / sub) | 0) - mR, c = ((x / sub) | 0) - mC;
    if (r >= 0 && c >= 0 && r < m.R && c < m.C && m.mask[r * m.C + c]) img[y * W + x] = 1;
  }
  const px = m.cell / sub;
  const top = m.geom.Wb + (maxRow + 0.5 + mR) * m.cell;
  return drawWall(canvas, { img, W, H, px, top, blurPx: m.geom.penumbra / px });
}
