/* Чему научились, в действии: что сказать до печати, подходит ли файл к катушкам, сколько стоит, поиск по правилам и каталогу. */
'use strict';
const Baza = { katalog: [], pravila: [], proverki: [], plastiki: [] };
const SLOTY0 = [{ tip: 'PLA', nazv: 'хамелеон', cvet: '#4C8E86', cvet2: '#8A5AA8', pl: 'pla-ham' }, { tip: 'PLA', nazv: 'медный шёлк', cvet: '#A0522D', pl: 'pla-med' }, { tip: 'PETG', nazv: 'жёлтый', cvet: '#F2C21C', pl: 'petg-zhel' }, { tip: 'PETG', nazv: 'серый', cvet: '#8C9196', pl: 'petg-ser' }];
const CENY0 = { PLA: 7000, PETG: 8000, TPU: 13000, drugoi: 9000, kvt: 28, vatt: 300, iznos: 25, procheye: 0, nacenka: 150 };
const Delo = {
  printer() { const p = Hran.list('sostoyanie/printer') || {}; return { rezhim: 'svoboden', rabota: null, ...p, sloty: p.sloty && p.sloty.length === 4 ? p.sloty : SLOTY0, izvestno: !!p.sloty }; },
  ceny() { return { ...CENY0, ...(Hran.list('nastroyki/cena') || {}) }; },
  plastiki() { const svoi = new Map(Hran.spisok('plastik').map(p => [p.id, p])), L = Baza.plastiki.map(p => ({ ...p, ...(svoi.get(p.id) || {}) })); svoi.forEach((p, id) => { if (!Baza.plastiki.some(q => q.id === id)) L.push(p); }); return L.filter(p => !p.ubran); },
  model(id) { return Baza.katalog.find(m => m.id === id); },
  ochered() { return Hran.spisok('ochered').sort((a, b) => (a.mesto || 0) - (b.mesto || 0)); },
  // цена как в приложении (Cost.java): пластик, свет, износ; к времени 9 минут на нагрев
  cena(nit, sek, c = Delo.ceny()) { const pl = nit.reduce((s, n) => s + n.g * (c[/TPU/i.test(n.t) ? 'TPU' : /PETG/i.test(n.t) ? 'PETG' : /PLA/i.test(n.t) ? 'PLA' : 'drugoi'] || 0) / 1000, 0), h = sek / 3600 + .15, sv = h * c.vatt / 1000 * c.kvt, iz = h * c.iznos; return { pl, sv, iz, pr: c.procheye || 0, itog: pl + sv + iz + (c.procheye || 0) }; }
};
const tipN = t => /TPU/i.test(t) ? 'TPU' : /PETG/i.test(t) ? 'PETG' : /PLA/i.test(t) ? 'PLA' : String(t || '');
const koren = s => norm(s).replace(/шелк|матовый|силк|silk/g, '').split(/[\s,-]+/).filter(w => w.length > 2).map(w => w.slice(0, 5));
/* нить файла против слота: 2 совпало, 1 тот же пластик другого цвета, 0 не тот пластик */
const sovpalo = (n, sl) => !sl || tipN(n.t) !== tipN(sl.tip) ? 0 : !n.n ? 2 : koren(n.n).some(a => koren(sl.nazv).includes(a)) ? 2 : 1;
const ochki = nit => nit && nit.length ? Math.min(...nit.map(n => sovpalo(n, Delo.printer().sloty[n.s - 1]))) : 0;
/* советы перед печатью; z: {sek, gr, nit, stop, vnim, bylo, put, kol} */
function sovety(z) {
  const S = [], P = Delo.printer(), st = (u, t) => S.push({ u, t }), nit = z.nit || [], pl = new Map(Delo.plastiki().map(p => [p.id, p]));
  if (z.stop) st('stop', 'Не печатать: ' + z.stop + '.');
  for (const n of nit) {
    const s = P.sloty[n.s - 1], k = sovpalo(n, s), imya = `${tipN(n.t)}${n.n ? ' ' + n.n : ''}`;
    if (k === 0) st('stop', `Слот ${n.s}: файлу нужен ${imya}, а стоит ${s.tip} ${s.nazv}. Сменить катушку или взять файл под другой слот.`);
    else if (k === 1) st('vnim', `Слот ${n.s}: файл сделан под ${imya}, стоит ${s.nazv}. Напечатает, но другим цветом.`);
    const p = s && pl.get(s.pl), nado = n.g * (z.kol || 1);
    if (k && p && p.ostalos != null && p.ostalos < nado) st('stop', `Слот ${n.s}: нужно ${gr(nado)}, а на катушке осталось ${gr(p.ostalos)}.`);
    if (k && p && p.stach) st('vnim', `Слот ${n.s}: светящийся пластик стачивает сопло, только для мелочей.`);
  }
  if (nit.some(n => tipN(n.t) === 'TPU')) st('vnim', 'TPU перед печатью просушить: сырой белый уже забил сопло. Режим «Умный» не включать.');
  if (nit.some(n => tipN(n.t) === 'PLA') && nit.some(n => tipN(n.t) === 'PETG')) st('vnim', 'PLA и PETG между собой не сцепляются: держатся только замком.');
  if (z.sek > 3 * 3600) st('vnim', 'Дольше трёх часов: перед отправкой выключить принтер на 30 секунд. Длинные файлы у нас обрывались.');
  else if (z.sek && z.sek < 3600) st('ok', 'Короткая печать: режим «Стандартный», «Умный» первые полчаса идёт на 60 %.');
  if (z.vnim) st('vnim', z.vnim[0].toUpperCase() + z.vnim.slice(1) + '.');
  if (z.bylo === 'b') st('vnim', 'Прошлая печать этой вещи вышла с браком.');
  else if (z.bylo === 'n') st('ok', 'Эту вещь ещё не печатали: на первых слоях и через час посмотреть камеру.');
  return S;
}
/* поиск по словам: совпадения в заголовке дороже */
const slova = q => norm(q).split(/[^a-zа-яәғқңөұүһі0-9]+/i).filter(w => w.length > 2).map(w => w.length > 5 ? w.slice(0, w.length - 2) : w);
function naytiPravila(q, skolko = 8) { const w = slova(q); if (!w.length) return []; return Baza.pravila.map(p => { const a = norm(p.zag), b = norm(p.tekst); return [w.reduce((s, x) => s + (a.includes(x) ? 3 : b.includes(x) ? 1 : 0), 0), p]; }).filter(a => a[0]).sort((a, b) => b[0] - a[0] || b[1].n - a[1].n).slice(0, skolko).map(a => a[1]); }
function naytiModeli(q, skolko = 8) { const w = slova(q); return Baza.katalog.map(m => { const a = norm(m.nazv), b = norm(m.razdel + ' ' + m.opis + ' ' + m.chasti.map(c => c.imya).join(' ')); return [w.reduce((s, x) => s + (a.includes(x) ? 4 : b.includes(x) ? 1 : 0), 0), m]; }).filter(a => a[0]).sort((a, b) => b[0] - a[0]).slice(0, skolko).map(a => a[1]); }
const pechatnye = m => m.chasti.filter(c => c.sek);
const itogModeli = m => { const C = pechatnye(m).filter(c => !/желани/.test(c.imya)); return { sek: C.reduce((a, c) => a + c.sek, 0), gr: C.reduce((a, c) => a + c.gr, 0), nit: C.flatMap(c => c.nit), chastey: C.length }; };
/* дела: ставить, запускать, заканчивать — одни и те же для кнопок и для Claude */
const Dela = {
  async vOchered(m, c, kol = 1) { const L = Delo.ochered(); return Hran.dobavit('ochered', { model: m.id, nazv: m.nazv, chast: c.imya, put: c.put, sek: c.sek, gr: c.gr, nit: c.nit, foto: m.foto, bylo: m.bylo, kol, mesto: (L.length ? L[L.length - 1].mesto : 0) + 1, kogda: Date.now(), ...(c.stop ? { stop: c.stop } : {}), ...(c.vnim ? { vnim: c.vnim } : {}) }); },
  async poshla(z) { await Hran.pravit('sostoyanie/printer', { sloty: Delo.printer().sloty, rezhim: 'pechat', rabota: { id: z.id, nazv: z.nazv, chast: z.chast, put: z.put || '', sek: z.sek, gr: z.gr, nit: z.nit, foto: z.foto || '', model: z.model || '', t0: Date.now() } }); },
  async gotovo(horosho, zametka = '') {
    const r = Delo.printer().rabota; if (!r) return; const t1 = Date.now(), sek = Math.min(r.sek, Math.max(60, (t1 - r.t0) / 1e3)), dolya = horosho ? 1 : Math.min(1, sek / Math.max(1, r.sek)), nit = r.nit.map(n => ({ ...n, g: Math.round(n.g * dolya * 10) / 10 })), pl = new Map(Delo.plastiki().map(p => [p.id, p])), S = Delo.printer().sloty;
    await Hran.dobavit('istoriya', { nazv: r.nazv, chast: r.chast, put: r.put, model: r.model, foto: r.foto, sek: Math.round(sek), raschet: r.sek, gr: Math.round(r.gr * dolya * 10) / 10, nit, horosho, zametka, t0: r.t0, t1, cena: Math.round(Delo.cena(nit, sek).itog) });
    for (const n of nit) { const p = pl.get((S[n.s - 1] || {}).pl); if (p && p.ostalos != null) await Hran.pravit('plastik/' + p.id, { ostalos: Math.max(0, Math.round((p.ostalos - n.g) * 10) / 10) }); }
    const o = Hran.odin('ochered', r.id); if (o && horosho) o.kol > 1 ? await Hran.pravit('ochered/' + r.id, { kol: o.kol - 1 }) : await Hran.ubrat('ochered/' + r.id);
    await Hran.pravit('sostoyanie/printer', { rezhim: 'ubrat', rabota: null });
  },
  stolPust: () => Hran.pravit('sostoyanie/printer', { sloty: Delo.printer().sloty, rezhim: 'svoboden', rabota: null }),
  slot(i, p) { const S = Delo.printer().sloty.map(s => ({ ...s })); S[i] = { tip: p.tip, nazv: p.nazv, cvet: p.cvet, cvet2: p.cvet2 || '', pl: p.id }; return Hran.pravit('sostoyanie/printer', { sloty: S }); }
};
/* что уже идёт: прошло, осталось — по расчётному времени файла, не с принтера */
const hodRaboty = () => { const r = Delo.printer().rabota; if (!r) return null; const pr = (Date.now() - r.t0) / 1e3; return { ...r, proshlo: pr, ostalos: Math.max(0, r.sek - pr), dolya: Math.min(1, pr / Math.max(1, r.sek)), konec: r.t0 + r.sek * 1e3 }; };
