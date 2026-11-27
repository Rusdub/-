/* Тень при повороте объекта — тем же растеризатором и той же проверкой, что и основной расчёт. */
import { rasterShadow, compareWithMask, compareCarve } from './raster.js';

let M = null;
self.onmessage = (e) => {
  const d = e.data;
  if (d.type === 'model') { M = d; return; }
  if ((d.type === 'angle' || d.type === 'pose') && M) {
    // поза: поворот модели, сдвиг по столу, другое положение лампы — тень по физике от той же геометрии
    const moved = d.ang || d.dx || d.dz;
    const img = rasterShadow(M.parts, d.lamp || M.lamp, M.view, moved ? { ang: d.ang || 0, cx: M.center.cx, cz: M.center.cz, dx: d.dx || 0, dz: d.dz || 0 } : null);
    const c = M.cmp;
    const r = c.mode === 'carve' ? compareCarve(img, M.view, c.mask, c.region, c.R, c.C, c.mC, c.mR, c.sub, c.rowLimit, c.blurPx)
      : compareWithMask(img, M.view, c.mask, c.R, c.C, c.mC, c.mR, c.sub, c.baseRow, c.blurPx);
    self.postMessage({ type: 'shadow', ang: d.ang, seq: d.seq, img, iou: r.iou }, [img.buffer]);
  }
};
