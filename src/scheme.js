/* «Схема установки»: вид сверху — где лампа, где объект, где стена; расстояния в см и угол в градусах. */
const cm = (mm) => (mm / 10).toFixed(mm < 1000 ? 1 : 0).replace('.', ',');

export function schemeSvg(g, ped, P, k = 1) {
  const D = g.D * k, lx = g.lampX * k, wW = g.wordW * k, cx = ped.cx * k, cz = ped.cz * k, rx = ped.rx * k, rz = ped.rz * k;
  const xmin = Math.min(-wW / 2, lx, cx - rx) - 60 * k - 40, xmax = Math.max(wW / 2, lx, cx + rx) + 60 * k + 40;
  const zmax = D + 80;
  const VW = 360, VH = 470, pad = 34;
  const s = Math.min((VW - 2 * pad) / (xmax - xmin), (VH - 2 * pad - 30) / (zmax + 20));
  const X = (x) => pad + (x - xmin) * s, Y = (z) => pad + 24 + z * s;
  const wallY = Y(0);
  const ax = X(lx), ay = Y(D);
  const ang = P.alpha;
  const lines = [];
  // стена и надпись
  lines.push(`<rect x="0" y="${wallY - 12}" width="${VW}" height="12" class="sw"/>`);
  lines.push(`<rect x="${X(-wW / 2)}" y="${wallY - 4}" width="${wW * s}" height="4" class="sword"/>`);
  lines.push(`<text x="${VW / 2}" y="${wallY - 18}" class="t" text-anchor="middle">СТЕНА · тень ${cm(g.wordW * k)} см шириной</text>`);
  // лучи
  lines.push(`<path d="M${ax} ${ay} L${X(-wW / 2)} ${wallY} M${ax} ${ay} L${X(wW / 2)} ${wallY}" class="sray" stroke-width="1.5" stroke-dasharray="5 4" fill="none"/>`);
  lines.push(`<path d="M${ax} ${ay} L${X(0)} ${wallY}" class="sray" stroke-width="1" opacity=".6" fill="none"/>`);
  // нормаль к стене от центра надписи и угол
  lines.push(`<path d="M${X(0)} ${wallY} L${X(0)} ${ay}" class="snorm" stroke-width="1" stroke-dasharray="2 4"/>`);
  if (Math.abs(ang) >= 1) {
    const R = Math.min(70, (ay - wallY) * 0.45), a0 = Math.PI / 2, a1 = Math.PI / 2 - ang * Math.PI / 180;
    const p0 = [X(0) + R * Math.cos(a0), wallY + R * Math.sin(a0)], p1 = [X(0) + R * Math.cos(a1), wallY + R * Math.sin(a1)];
    lines.push(`<path d="M${p0[0]} ${p0[1]} A${R} ${R} 0 0 ${ang > 0 ? 0 : 1} ${p1[0]} ${p1[1]}" class="sray" fill="none" stroke-width="1.5"/>`);
    lines.push(`<text x="${X(0) + (ang > 0 ? 8 : -8)}" y="${wallY + R + 14}" class="t a" text-anchor="${ang > 0 ? 'start' : 'end'}">${Math.abs(ang)}°</text>`);
  }
  // объект
  lines.push(`<ellipse cx="${X(cx)}" cy="${Y(cz)}" rx="${Math.max(3, rx * s)}" ry="${Math.max(3, rz * s)}" class="sobj" stroke-width="1.5"/>`);
  lines.push(`<text x="${X(cx) + rx * s + 6}" y="${Y(cz) + 4}" class="t">объект</text>`);
  // лампа
  lines.push(`<circle cx="${ax}" cy="${ay}" r="9" class="slamp" stroke-width="2"/>`);
  lines.push(`<text x="${ax}" y="${ay + 26}" class="t" text-anchor="middle">лампа</text>`);
  // размеры
  const dim = (x, z0, z1, label, side = 1) => {
    const xx = X(x) + side * 0, y0 = Y(z0), y1 = Y(z1);
    lines.push(`<path d="M${xx} ${y0} L${xx} ${y1} M${xx - 4} ${y0} L${xx + 4} ${y0} M${xx - 4} ${y1} L${xx + 4} ${y1}" class="sdim" stroke-width="1.2"/>`);
    lines.push(`<text x="${xx + 6 * side}" y="${(y0 + y1) / 2 + 4}" class="t d" text-anchor="${side > 0 ? 'start' : 'end'}">${label}</text>`);
  };
  const leftX = xmin + 16 / s, rightX = xmax - 16 / s;
  dim(leftX, 0, D, `${cm(D)} см`, 1);
  dim(rightX, 0, cz, `${cm(cz)} см`, -1);
  if (Math.abs(lx) > 5) {
    const y = ay + 40;
    lines.push(`<path d="M${X(0)} ${y} L${ax} ${y} M${X(0)} ${y - 4} L${X(0)} ${y + 4} M${ax} ${y - 4} L${ax} ${y + 4}" class="sdim" stroke-width="1.2"/>`);
    lines.push(`<text x="${(X(0) + ax) / 2}" y="${y + 16}" class="t d" text-anchor="middle">вбок ${cm(Math.abs(lx))} см</text>`);
  }
  const svg = `<svg class="sch" viewBox="0 0 ${VW} ${VH + 30}" xmlns="http://www.w3.org/2000/svg">
<style>.t{font:12px system-ui,sans-serif;fill:var(--quiet)}.d{fill:var(--ink);font-weight:600}.a{fill:var(--copper);font-weight:700}.sbg{fill:var(--card)}.sw{fill:var(--line2)}.sword{fill:var(--ink)}.sray{stroke:var(--copper)}.snorm{stroke:var(--dim)}.sobj{fill:#7a5034;stroke:var(--copper)}.slamp{fill:#ffe7a8;stroke:var(--bg)}.sdim{stroke:var(--ink)}</style>
<rect width="100%" height="100%" class="sbg"/>
<text x="10" y="18" class="t">Вид сверху</text>
${lines.join('\n')}
</svg>`;
  const lampH = g.lampY * k, wb = g.Wb * k, wt = (g.Wb + g.wordH) * k;
  const notes = [
    `Лампа: ${P.lamp === 'point' ? 'точечная (светодиод без рассеивателя)' : 'обычная, светящаяся часть ≈ ' + Math.round(g.lampDiam) + ' мм'}; центр света на высоте <b>${cm(lampH)} см</b> над столом.`,
    `Лампа — стена: <b>${cm(D)} см</b>, ${Math.abs(P.alpha) < 1 ? 'прямо напротив надписи' : `угол к стене <b>${Math.abs(P.alpha)}°</b> (${P.alpha > 0 ? 'справа' : 'слева'}, вбок ${cm(Math.abs(lx))} см)`}.`,
    `Объект: центр подставки в <b>${cm(cz)} см</b> от стены${Math.abs(cx) > 5 ? `, вбок ${cm(Math.abs(cx))} см ${cx > 0 ? 'вправо' : 'влево'}` : ''}. Повернуть так, чтобы тень собралась в слово.`,
    `Тень на стене: от <b>${cm(wb)}</b> до <b>${cm(wt)} см</b> над столом${P.beta > 0 ? ` (лампа светит снизу вверх под ${P.beta}°)` : ''}.`,
    `Выключите верхний свет. Если буквы двоятся — у лампы несколько светодиодов, нужен один.`,
  ];
  if (k !== 1) notes.unshift(`Модель уменьшена до <b>${Math.round(k * 100)}%</b>, чтобы поместиться на стол 256×256 мм — все расстояния уже пересчитаны.`);
  return { svg, notes };
}
