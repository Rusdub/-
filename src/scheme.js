/* «Схема»: вид сверху — вся вещь вплотную к стене. Дерево и фонарь уже стоят на своих местах, мерить расстояния не нужно. */
import { BATTERY } from './engine/battery.js';
import { outlineOf } from './engine/plate.js';
const cm = (mm) => (mm / 10).toFixed(1).replace('.', ',');

export function schemeSvg(g, ped, comp, plate = 'oval') {
  const VW = 360, VH = 400, W = g.wordW, out = comp?.info.outline || outlineOf(plate, g), bat = comp?.info.battery, act = comp?.info.spot, xs = [...out.map(p => p[0]), g.wordX - W / 2, g.wordX + W / 2, g.lampX], x0 = Math.min(...xs) - 12, x1 = Math.max(...xs) + 12, s = Math.min((VW - 24) / (x1 - x0), (VH - 96) / (g.D + 40));
  const X = (x) => VW / 2 + (x - (x0 + x1) / 2) * s, Y = (z) => 52 + z * s, P = [], u0 = X(g.wordX - W / 2), u1 = X(g.wordX + W / 2), lx = X(g.lampX), ly = Y(g.D);
  P.push(`<rect x="0" y="${Y(0) - 12}" width="${VW}" height="12" class="sw"/><rect x="${u0}" y="${Y(0) - 4}" width="${u1 - u0}" height="4" class="sword"/><text x="${VW / 2}" y="${Y(0) - 18}" class="t" text-anchor="middle">СТЕНА · слово шириной ${cm(W)} см</text>`);
  if (out.length) P.push(`<path d="M${out.map(p => `${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join('L')}Z" class="sland"/>`);
  P.push(`<path d="M${lx} ${ly}L${u0} ${Y(0)}L${u1} ${Y(0)}Z" class="slight"/><path d="M${u0} ${Y(0)}L${lx} ${ly}L${u1} ${Y(0)}" class="sray" stroke-width="1.5" stroke-dasharray="5 4" fill="none"/>`);
  P.push(`<ellipse cx="${X(ped.cx)}" cy="${Y(ped.cz)}" rx="${Math.max(16, g.wordW * g.s0 / 2) * s}" ry="${26 * s}" class="sobj" stroke-width="1.5"/><text x="${X(ped.cx)}" y="${Y(ped.cz) + 4}" class="t d" text-anchor="middle">растение</text>`);
  if (act) P.push(`<circle cx="${X(act[0])}" cy="${Y(act[1])}" r="${act[2] * s}" class="sact"/><text x="${X(act[0])}" y="${Y(act[1]) + 4}" class="t d" text-anchor="middle">сюжет</text>`);
  if (bat) P.push(`<rect x="${X(bat.x - bat.w / 2)}" y="${Y(bat.z - bat.d / 2)}" width="${bat.w * s}" height="${bat.d * s}" rx="3" class="srock" stroke-dasharray="4 3"/>`);
  P.push(`<circle cx="${lx}" cy="${ly}" r="7" class="slamp" stroke-width="2"/><text x="${lx}" y="${ly + 26 * s + 18}" class="t" text-anchor="middle">фонарь, под ним — батарейка</text>`);
  const svg = `<svg class="sch" viewBox="0 0 ${VW} ${VH}" xmlns="http://www.w3.org/2000/svg">
<style>.t{font:12px system-ui,sans-serif;fill:var(--quiet)}.d{fill:var(--ink);font-weight:600}.sbg{fill:var(--card)}.sw{fill:var(--line2)}.sword{fill:var(--ink)}.sray{stroke:var(--copper)}.slight{fill:#ffcf8a;opacity:.16}.sland{fill:#3f5a37;stroke:var(--line2)}.sobj{fill:#7a5034;stroke:var(--copper);opacity:.9}.srock{fill:none;stroke:#ffe7a8}.sact{fill:#c9a227;opacity:.55}.slamp{fill:#ffe7a8;stroke:var(--bg)}</style>
<rect width="100%" height="100%" class="sbg"/>${P.join('\n')}</svg>`;
  const notes = [
    `Приставьте платформу тем краем, где дерево, <b>вплотную к светлой стене</b>. Больше ничего мерить не нужно: дерево и фонарь уже стоят на своих местах.`,
    `Снимите голубые на экране опоры, если они есть: ими держались верхние знаки, пока шла печать.`,
    `Светодиод — 5 мм, белый, 3 В, широкий угол (120°). Вставьте его в отверстие фонаря, оно уже наклонено на слово. Провода идут внутри столба в платформу.`,
    `Снизу в платформе гнездо ${BATTERY.w}×${BATTERY.d}×${Math.round(BATTERY.h)} мм: держатель CR2032 или 2×AAA. Окно сзади — под выключатель. К 2×AAA добавьте резистор 10–22 Ом.`,
    `Выключите верхний свет. Слово появится на стене на высоте от <b>${cm(g.Wb)}</b> до <b>${cm(g.Wb + g.wordH)} см</b>.`,
  ];
  return { svg, notes };
}
