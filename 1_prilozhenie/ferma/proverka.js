/* Быстрая проверка G-code прямо на странице. Те же правила, что в 0_proverka: konec.py, spusk.py, bystro.py, kuski_cveta.py, часть golovki.py.
   Сверка с ними на настоящих файлах: test/sverka.cjs. Полную проверку (сдвиг, висит, куски, дно, посадки) делает мастерская. */
'use strict';
function Proverka() {
  const P = { nan: 0, sloev: 0, verh: 0, sek: 0, grVsego: 0, gr: [], tip: [], cveta: [], vtyag: 0, vtyagStroka: 0, spusk: null, spuskov: 0, bystryh: [], holod: 0, holodStroka: 0, ramka: [1e9, -1e9, 1e9, -1e9], temp: [0, 0, 0, 0], stol: 0, kuski: [], nachalo: false, konec: false, slotyPechati: [] };
  let n = 0, rel = false, e0 = 0;                                          // konec: весь файл
  let on = false, stop = false, z = 0, verh = 0, low = false, otn = false;  // spusk
  const T = []; let bz = null;                                             // bystro
  let t = null, kx = 0, ky = 0, kz = 0, cur = 0, idet = false, kst = false; const L = new Map();   // kuski_cveta
  let gol = null, tg = [0, 0, 0, 0], x = 0, y = 0, telo = false; const gde = new Set();             // головки, рамка
  const num = (l, c) => { const i = l.indexOf(' ' + c); if (i < 0) return null; const v = parseFloat(l.slice(i + 2)); return v === v ? v : null; };
  const kusok = () => { if (cur) { if (!L.has(t)) L.set(t, []); L.get(t).push([cur, kz]); cur = 0; } };
  P.stroka = l0 => {
    n++; if (/\bnan\b/i.test(l0)) P.nan++;
    const c0 = l0[0];
    if (c0 === ';') {
      if (l0.startsWith(';LAYER:')) { on = true; idet = true; P.sloev++; if (l0.startsWith(';LAYER:0')) bz = 0; }
      else if (l0.startsWith(';TIME_ELAPSED:')) { if (!stop) T.push([parseFloat(l0.slice(14)), 0]); }
      else if (l0.startsWith(';end_gcode')) { stop = true; kst = true; P.konec = true; }
      else if (l0.includes('start_gcode end')) { telo = true; P.nachalo = true; }
      else if (l0.includes(' = ')) {
        const v = l0.slice(l0.indexOf(' = ') + 3).trim();
        if (/estimated printing time/.test(l0)) { const q = k => +((v.match(new RegExp('(\\d+)' + k)) || [0, 0])[1]); P.sek = q('d') * 86400 + q('h') * 3600 + q('m') * 60 + q('s'); }
        else if (l0.startsWith('; filament used [g]')) P.gr = v.split(/[,;]/).map(parseFloat);
        else if (l0.startsWith('; total filament used [g]')) P.grVsego = parseFloat(v);
        else if (l0.startsWith('; filament_type')) P.tip = v.split(';');
        else if (l0.startsWith('; filament_colour')) P.cveta = v.split(';');
      }
      return;
    }
    const l = l0.includes(';') ? l0.slice(0, l0.indexOf(';')) : l0, c3 = l.slice(0, 3), hod = c3 === 'G1 ' || c3 === 'G0 ';
    // втягивание всей нити (весь файл, и после концовки)
    if (c3 === 'M83') rel = true; else if (c3 === 'M82') rel = false;
    else if ((hod || c3 === 'G92') && l.includes(' E')) { const v = num(l, 'E'); if (v != null) { if (c3 === 'G92') e0 = v; else { const d = rel ? v : v - e0; e0 = rel ? e0 + v : v; if (d < -P.vtyag) { P.vtyag = -d; P.vtyagStroka = n; } } } }
    if (stop) return;
    if (c3 === 'G90') otn = false; else if (c3 === 'G91') otn = true;
    if (c0 === 'T' && l[1] >= '0' && l[1] <= '9') { kusok(); t = l.slice(0, 2); gol = +l[1]; return; }
    if (c0 === 'M') { const m = l.match(/^M10[49]\b/), s = m && num(l, 'S'), k = m && num(l, 'T'); if (m && s != null) { const g = k == null ? gol : k; if (g != null) { tg[g] = s; P.temp[g] = Math.max(P.temp[g], s); } } else if (/^M1[49]0\b/.test(l)) { const q = num(l, 'S'); if (q) P.stol = Math.max(P.stol, q); } return; }
    if (!hod) return;
    const X = num(l, 'X'), Y = num(l, 'Y'), Z = num(l, 'Z'), E = num(l, 'E');
    // спуск ниже готового
    if (on) { if (Z != null) { z = Z + (otn ? z : 0); const d = z < verh - 1; if (d && !low) { P.spuskov++; if (!P.spusk || verh - z > P.spusk[2] - P.spusk[1]) P.spusk = [n, z, verh]; } low = d; } if (z > verh && E != null && E >= 0 && (X != null || Y != null)) verh = z; }
    // быстрые слои
    if (T.length && c3 === 'G1 ' && E != null && !T[T.length - 1][1] && bz) T[T.length - 1][1] = bz;
    if (Z != null) bz = Z;
    // кусочки второго цвета
    { const nx = X == null ? kx : X, ny = Y == null ? ky : Y, d = Math.hypot(nx - kx, ny - ky); if ((E || 0) > 0 && d > 0) { if (idet) cur += d; } else if (d > .7 || (E || 0) < 0) kusok(); kz = Z == null ? kz : Z; kx = nx; ky = ny; }
    // холодное сопло и рамка
    if (telo && E > 0) { const g = gol == null ? 0 : gol; if (tg[g] < 180) { P.holod++; P.holodStroka = P.holodStroka || n; } if (idet && (X != null || Y != null)) { const nx = X == null ? x : X, ny = Y == null ? y : Y; if (nx !== x || ny !== y) { gde.add(g); P.ramka[0] = Math.min(P.ramka[0], nx, x); P.ramka[1] = Math.max(P.ramka[1], nx, x); P.ramka[2] = Math.min(P.ramka[2], ny, y); P.ramka[3] = Math.max(P.ramka[3], ny, y); } } }
    if (X != null) x = X; if (Y != null) y = Y;
  };
  P.itog = () => {
    kusok(); P.verh = verh; P.slotyPechati = [...gde].sort();
    const q = T.slice(0, -1).map((a, i) => [a, T[i + 1]]).slice(3); P.bystryh = q.filter(([a, b]) => b[0] - a[0] >= 0 && b[0] - a[0] < 3 && a[1]).map(([a]) => a[1]);
    if (L.size > 1) { const sum = k => L.get(k).reduce((a, b) => a + b[0], 0), kl = [...L.keys()], gl = kl.reduce((a, b) => sum(b) > sum(a) ? b : a); for (const k of kl.sort()) { if (k === gl) continue; const m = L.get(k).filter(a => a[0] < 3), h = {}; m.forEach(a => { const q = Math.floor(a[1] / 5); h[q] = (h[q] || 0) + 1; }); const w = Object.keys(h).reduce((a, b) => a == null || h[b] > h[a] ? b : a, null); P.kuski.push([k, L.get(k).length, m.length, w == null ? 0 : w * 5, w == null ? 0 : h[w]]); } }
    return P;
  };
  return P;
}
/* итог словами: [{u: stop|vnim|ok, t}] */
Proverka.slova = P => {
  const S = [], st = (u, t) => S.push({ u, t });
  if (!P.sloev) return [{ u: 'stop', t: 'Это не файл печати: слоёв в нём нет.' }];
  if (P.nan) st('stop', 'В файле ошибки чисел (NaN), ' + P.nan + ' мест: не печатать.');
  if (P.vtyag > 30) st('stop', `Втягивает ${chislo(P.vtyag)} мм нити разом (строка ${P.vtyagStroka}): принтер отменит печать. Приложение 23.1 и новее исправит это само при отправке.`);
  if (P.spusk && P.spusk[2] - P.spusk[1] > 3.2) st('stop', `Сопло спускается до ${chislo(P.spusk[1], 1)} мм, когда деталь уже ${chislo(P.spusk[2], 1)} мм (строка ${P.spusk[0]}): каретка сомнёт деталь.`);
  if (P.holod) st('stop', `Нить идёт из холодного сопла: ${P.holod} строк, первая ${P.holodStroka}.`);
  if (P.ramka[0] < .4 || P.ramka[2] < .4 || P.ramka[1] > 255.6 || P.ramka[3] > 255.6) st('stop', `Выходит за стол: X ${chislo(P.ramka[0], 1)}–${chislo(P.ramka[1], 1)}, Y ${chislo(P.ramka[2], 1)}–${chislo(P.ramka[3], 1)}, а стол печатает 0,5–255,5.`);
  if (P.bystryh.length > 10) st('stop', `Слоёв быстрее 3 секунд: ${P.bystryh.length}, высота ${chislo(Math.min(...P.bystryh), 1)}–${chislo(Math.max(...P.bystryh), 1)} мм. Не остынут и поплывут.`);
  else if (P.bystryh.length) st('vnim', `Слоёв быстрее 3 секунд: ${P.bystryh.length}, высота ${chislo(Math.min(...P.bystryh), 1)}–${chislo(Math.max(...P.bystryh), 1)} мм.`);
  for (const [k, n, m, h, c] of P.kuski) if (m > 40) st(m > 150 ? 'stop' : 'vnim', `Слот ${+k[1] + 1}: ${m} кусочков короче 3 мм из ${n}, больше всего на высоте ${h}–${h + 5} мм. Будут комки и волоски.`);
  if (!P.konec) st('vnim', 'Конец файла не найден: файл мог скачаться не целиком.');
  if (!S.length) st('ok', 'Быстрая проверка замечаний не нашла.');
  return S;
};
/* файл читается кусками, страница не замирает */
Proverka.fayl = async (f, hod) => {
  const P = Proverka(), dek = new TextDecoder(), SH = 4 << 20; let hvost = '';
  for (let i = 0; i < f.size; i += SH) { const s = hvost + dek.decode(await f.slice(i, i + SH).arrayBuffer(), { stream: i + SH < f.size }), L = s.split('\n'); hvost = L.pop(); for (const l of L) P.stroka(l); hod && hod(Math.min(1, (i + SH) / f.size)); await new Promise(r => setTimeout(r)); }
  if (hvost) P.stroka(hvost); return P.itog();
};
if (typeof module !== 'undefined') module.exports = Proverka;
