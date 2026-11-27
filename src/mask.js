/* Маска тени: слово или картинка → сетка «чернил» + геометрия установки из понятных величин. */
import '@fontsource/amiri/700.css';
import '@fontsource/reem-kufi/700.css';
import '@fontsource/noto-naskh-arabic/700.css';
import '@fontsource/montserrat/900.css';
import { dilationFor, dilate } from './engine/grid.js';

export const FONTS = [
  { id: 'Amiri', name: 'Amiri', note: 'насх, классика', weight: 700 },
  { id: 'Reem Kufi', name: 'Reem Kufi', note: 'куфи, геометрия', weight: 700 },
  { id: 'Noto Naskh Arabic', name: 'Noto Naskh', note: 'насх, ровный', weight: 700 },
  { id: 'Montserrat', name: 'Montserrat', note: 'кириллица, латиница', weight: 900 },
];
const fontWeight = (id) => (FONTS.find(f => f.id === id) || FONTS[0]).weight;
export const isArabic = (t) => /[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]/.test(t);

export const LAMPS = { point: 3, soft: 8, spot: 2 };   // диаметр светящейся части, мм; spot — направленный (узкий конус)
export const LAMP_HEIGHT = 80;                // центр лампы над полом по умолчанию, мм (лампа на основании-стойке)
const TARGET_CELLS = 30000;                   // размер сетки — компромисс скорость/точность
const CARVE = new Set(['vase', 'lamp', 'sphere', 'lantern']);
export const isCarve = (style) => CARVE.has(style);

/** Понятные величины → геометрия для генератора */
export function geometry(P, aspect) {
  const D = P.Dcm * 10;
  const s0 = 0.6 - 0.3 * P.pos;               // pos: 0 — у лампы, 1 — у стены
  const lampDiam = LAMPS[P.lamp] || LAMPS.soft;
  const objMax = P.sizeCm * 10;
  const wordH = objMax / s0 / Math.max(1, aspect);
  const wordW = wordH * aspect;
  // «ствол»: модель поднимается на trunkCm — слово на стене выше, а под кроной (ниже плоскости света) растёт ствол
  const lampY = Math.max(40, Math.min(300, (P.lampH ?? LAMP_HEIGHT / 10) * 10));   // высота стойки лампы
  const Wb = lampY + D * Math.tan((P.beta || 0) * Math.PI / 180) + (P.trunkCm || 0) * 10 / s0;
  const wordX = P.wordX || 0;                                          // центр слова на стене (двигается вместе с моделью)
  const lampX = wordX + D * Math.tan(P.alpha * Math.PI / 180);
  const penumbra = lampDiam * (1 - s0) / s0;
  return { D, s0, lampDiam, wordH, wordW, Wb, lampX, wordX, lampY, penumbra, objToWall: D * (1 - s0) };
}

/** Рисует источник (текст или картинку) в большой канвас и возвращает обрезанный ч/б прямоугольник. */
async function sourceCanvas(P) {
  if (P.mode === 'image' && P.image) {
    const img = await loadImage(P.image);
    const k = Math.min(1, 1600 / Math.max(img.width, img.height));
    const w = Math.max(1, Math.round(img.width * k)), h = Math.max(1, Math.round(img.height * k));
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const ctx = cv.getContext('2d', { willReadFrequently: true });
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, w, h); ctx.drawImage(img, 0, 0, w, h);
    const d = ctx.getImageData(0, 0, w, h), thr = P.imgThreshold ?? 128;
    const bin = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) {
      const L = 0.299 * d.data[4 * i] + 0.587 * d.data[4 * i + 1] + 0.114 * d.data[4 * i + 2];
      const dark = L < thr;
      bin[i] = (P.imgInvert ? !dark : dark) ? 1 : 0;
    }
    return { bin, w, h };
  }
  const fam = P.font, w8 = fontWeight(fam), text = (P.text || '').trim() || 'الله';
  try { await document.fonts.load(`${w8} 120px "${fam}"`, text); } catch (e) { /* шрифт вшит — ошибка не критична */ }
  try { await document.fonts.load(`900 120px "Montserrat"`, text); } catch (e) { /* */ }
  const FS = 260, rtl = isArabic(text);
  const font = `${w8} ${FS}px "${fam}", "Amiri", "Montserrat", sans-serif`;
  const cv = document.createElement('canvas'), ctx = cv.getContext('2d', { willReadFrequently: true });
  ctx.font = font;
  const mw = Math.ceil(ctx.measureText(text).width) + FS;
  cv.width = Math.min(8000, mw); cv.height = Math.round(FS * 2.4);
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, cv.width, cv.height); ctx.fillStyle = '#fff';
  ctx.font = font; ctx.direction = rtl ? 'rtl' : 'ltr'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  ctx.fillText(text, cv.width / 2, FS * 1.55);
  const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
  const bin = new Uint8Array(cv.width * cv.height);
  for (let i = 0; i < bin.length; i++) bin[i] = d[4 * i] > 127 ? 1 : 0;
  return { bin, w: cv.width, h: cv.height };
}

function loadImage(src) {
  return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error('Не удалось открыть картинку')); im.src = src; });
}

/** Главная функция: P (настройки пользователя) → { R, C, cell, ink, geom, dilMM, mask } */
export async function buildInk(P) {
  const { bin, w, h } = await sourceCanvas(P);
  let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (bin[y * w + x]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) throw new Error(P.mode === 'image' ? 'На картинке нет тёмных участков' : 'Введите слово');
  const iw = x1 - x0 + 1, ih = y1 - y0 + 1, aspect = iw / ih;
  const geom = geometry(P, aspect);
  const cells = isCarve(P.style) ? 12000 : TARGET_CELLS;      // у ажура сетка шире надписи (весь предмет)
  const cell = Math.max(geom.wordH / (isCarve(P.style) ? 110 : 170), Math.sqrt(geom.wordH * geom.wordW / cells));
  const padMM = 0.07 * geom.wordH + 4 * cell;
  const pad = Math.ceil(padMM / cell) + 2;
  const rows = Math.max(4, Math.round(geom.wordH / cell)), cols = Math.max(4, Math.round(geom.wordW / cell));
  // уменьшение с усреднением (площадная выборка)
  const R = rows + 2 * pad, C = cols + 2 * pad, ink = new Uint8Array(R * C);
  const sx = iw / cols, sy = ih / rows;
  for (let r = 0; r < rows; r++) {
    const ya = y0 + r * sy, yb = ya + sy;
    for (let c = 0; c < cols; c++) {
      const xa = x0 + c * sx, xb = xa + sx;
      let on = 0, tot = 0;
      const stepX = Math.max(1, Math.floor(sx / 3)), stepY = Math.max(1, Math.floor(sy / 3));
      for (let y = Math.floor(ya); y < yb; y += stepY) for (let x = Math.floor(xa); x < xb; x += stepX) { tot++; on += bin[y * w + x]; }
      if (on * 2 >= tot) ink[(r + pad) * C + c + pad] = 1;
    }
  }
  const dilMM = dilationFor(ink, R, C, cell, geom.penumbra, geom.wordH);
  return { R, C, cell, ink, geom, dilMM, aspect };
}

/** Быстрый предпросмотр на шаге 1: маска после утолщения */
export async function previewMask(P) {
  const m = await buildInk(P);
  const mask = dilate(m.ink, m.R, m.C, m.dilMM, m.cell);
  return { ...m, mask };
}
