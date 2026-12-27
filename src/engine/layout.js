/* РАССТАНОВКА: где стоят фонарь и растение, какой высоты и ширины выходит слово. Миллиметры. */
import { PLATE } from './plate.js';
export const LAMPS = { point: 3, soft: 5, spot: 2 };   // диаметр светящейся части, мм; spot — направленный (узкий конус)
/** ОДНА КОМПОЗИЦИЯ на платформе. Расстояние от светодиода до стены задаёт стол принтера, растение стоит ближе к стене, сюжет — между
    ним и фонарём. Свет чуть ниже слова, поэтому над фигурами остаётся 6 см свободного места: их тени не заходят на буквы. */
const lim = (v, a, b) => Math.min(b, Math.max(a, v));
export function geometry(P, aspect, bed = 256) {
  const k = bed / 256, D = bed - 8 - PLATE.end, a = Math.max(0.15, aspect), q = lim((P.sizeCm || 18) / 18, 0.55, 1.35), s0 = 0.7 + 0.12 * ((P.pos ?? 0.4) - 0.4);
  const lampDiam = LAMPS[P.lamp] || LAMPS.soft, lampY = lim((P.lampH ?? 8.8) * 10, 72, 130), foot = lim((P.trunkCm ?? 9.2) * 10, 74, 150);      // foot — низ кроны над столом
  const objW = Math.min(186 * k * Math.min(1, q), a * Math.min(84 * q, bed - 12 - foot)), wordW = objW / s0, wordH = wordW / a, wordX = P.wordX || 0;
  const Wb = lampY + (foot - lampY) / s0, lampX = wordX + D * Math.tan(lim(P.alpha ?? 0, -10, 10) * Math.PI / 180);
  return { D, s0, lampDiam, wordH, wordW, Wb, lampX, wordX, lampY, penumbra: lampDiam * (1 - s0) / s0, objToWall: D * (1 - s0), one: true, lift: PLATE.lift };
}
