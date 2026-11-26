/* Тень при повороте объекта — тем же растеризатором и той же проверкой, что и основной расчёт. */
import { rasterShadow, compareWithMask, compareCarve } from './raster.js';

let M = null;
self.onmessage = (e) => {
  const d = e.data;
  if (d.type === 'model') { M = d; return; }
  if (d.type === 'angle' && M) {
    const img = rasterShadow(M.parts, M.lamp, M.view, d.ang ? { ang: d.ang, cx: M.center.cx, cz: M.center.cz } : null);
    const c = M.cmp;
    const r = c.mode === 'carve' ? compareCarve(img, M.view, c.mask, c.region, c.R, c.C, c.mC, c.mR, c.sub, c.rowLimit, c.blurPx)
      : compareWithMask(img, M.view, c.mask, c.R, c.C, c.mC, c.mR, c.sub, c.baseRow, c.blurPx);
    self.postMessage({ type: 'shadow', ang: d.ang, img, iou: r.iou }, [img.buffer]);
  }
};
