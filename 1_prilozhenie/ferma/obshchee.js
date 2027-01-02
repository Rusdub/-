/* Общее: сборка элементов (чужой текст только текстом), числа по-русски, знаки, окно, сообщения. */
'use strict';
const el = (tag, svoistva, ...deti) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(svoistva || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style') Object.assign(e.style, v);
    else if (k === 'klass') e.className = v;
    else if (k in e && k !== 'list' && k !== 'form') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const d of deti.flat(9)) if (d != null && d !== false) e.append(d.nodeType ? d : String(d));
  return e;
};
const ZNAKI = {   // контуры 24×24
  obzor: 'M3 11 12 4l9 7M5.5 9.5V20h13V9.5M10 20v-6h4v6', printer: 'M4 4h16v16H4zM4 8h16M8 8v3.5M12 8v5M7.5 17h9M10.5 17v-2.5h3V17', ochered: 'M4 6h3v3H4zM4 15h3v3H4zM11 7.5h9M11 16.5h9',
  fayly: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z', zakazy: 'M4 8.5 12 4l8 4.5v8L12 21l-8-4.5zM4 8.5l8 4.5 8-4.5M12 13v8', istoriya: 'M4 12a8 8 0 1 0 2.6-5.9M4 4v4h4M12 7.5V12l3 2',
  plastik: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM20.5 12v8.5H12', cena: 'M6 5h12M6 9.5h12M12 9.5V20', statistika: 'M4 20V10M10 20V4M16 20v-7M3 20h18', uhod: 'M14.5 5.5a4 4 0 0 0-5 5L4 16v4h4l5.5-5.5a4 4 0 0 0 5-5l-2.6 2.6-3-.9-.9-3z',
  znaniya: 'M5 4h10a4 4 0 0 1 4 4v12H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6', proverka: 'M6 3h8l4 4v14H6zM14 3v4h4M9 14l2.2 2.2L15.5 12', claude: 'M4 5h16v11h-8l-5 4v-4H4zM8 9.5h8M8 12.5h5', eshche: 'M5 12h.01M12 12h.01M19 12h.01',
  masterskaya: 'M3.5 20.5 12 12M9.5 6.5l8 8M8 8l5.5-5.5 8 8L16 16z', poisk: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5 20 20', plus: 'M12 5v14M5 12h14', krest: 'M6 6l12 12M18 6 6 18', vverh: 'M12 19V5M6 11l6-6 6 6', vniz: 'M12 5v14M6 13l6 6 6-6', stop: 'M12 3.5 21 19.5H3zM12 10v4.5M12 17v.01', vnim: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v5M12 16v.01',
  ok: 'M5 12.5 10 17.5 19.5 7', foto: 'M4 7h4l1.5-2h5L16 7h4v12H4zM12 10a3 3 0 1 0 0 6 3 3 0 0 0 0-6z', poslat: 'M4 12 20 4l-5 16-3.5-6.5z', stopkv: 'M7 7h10v10H7z'
};
const znak = n => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS(s.namespaceURI, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'znak'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ZNAKI[n] || ''); if (n === 'eshche') s.style.strokeWidth = 3.4; s.append(p); return s; };
const chislo = (n, d = 0) => Number(n || 0).toLocaleString('ru-RU', { maximumFractionDigits: d });
const gr = n => n >= 1000 ? chislo(n / 1000, 2) + ' кг' : chislo(n, n < 10 ? 1 : 0) + ' г';
const tenge = n => chislo(Math.round(n)) + ' ₸';
const dlit = s => { const m = Math.max(0, Math.round(s / 60)), h = Math.floor(m / 60); return h ? h + ' ч' + (m % 60 ? ' ' + m % 60 + ' мин' : '') : m + ' мин'; };
const skolko = (n, a, b, c) => { const k = Math.abs(n) % 100, j = k % 10; return n + ' ' + (k > 10 && k < 20 ? c : j === 1 ? a : j > 1 && j < 5 ? b : c); };
const DEN = 864e5, den0 = t => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); };
const chasy = t => new Date(t).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
const kogda = t => { const n = Math.round((den0(t) - den0(Date.now())) / DEN); return (n === 0 ? 'сегодня' : n === 1 ? 'завтра' : n === -1 ? 'вчера' : new Date(t).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })) + ' ' + chasy(t); };
const deng = t => new Date(t).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });
const norm = s => String(s || '').toLowerCase().replace(/ё/g, 'е').replace(/[«»"“”]/g, '').trim();
const cvet = (c, c2) => c2 ? `linear-gradient(135deg, ${c} 30%, ${c2} 75%)` : c || '#9aa9ad';
const kav = n => /[«»]/.test(n || '') ? n : `«${n}»`;
const novyiId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);

/* окно: одно на страницу; введённое хранится, пока форму не сохранили */
const Chern = {};
const Okno = {
  otkryt(zagolovok, telo, niz, imya) {
    const o = document.getElementById('okno'), T = el('div', { klass: 'o-telo' }, telo);
    o.replaceChildren(el('div', { klass: 'o-zag' }, el('h2', {}, zagolovok), el('button', { klass: 'kn kv tonk', ariaLabel: 'Закрыть', onclick: () => Okno.zakryt() }, znak('krest'))), T, niz && niz.length ? el('div', { klass: 'o-niz' }, niz) : '');
    if (imya) { const c = Chern[imya] = Chern[imya] || {}; T.querySelectorAll('input[id],textarea[id],select[id]').forEach(p => { if (p.type !== 'file' && p.id in c) p.type === 'checkbox' ? p.checked = c[p.id] : p.value = c[p.id]; }); T.addEventListener('input', e => { if (e.target.id && e.target.type !== 'file') c[e.target.id] = e.target.type === 'checkbox' ? e.target.checked : e.target.value; }); }
    Okno.imya = imya || ''; if (!o.open) o.showModal(); T.scrollTop = 0;
  },
  zakryt(gotovo) { if (gotovo && Okno.imya) delete Chern[Okno.imya]; document.getElementById('okno').close(); }
};
document.getElementById('okno').addEventListener('click', e => { if (e.target.id === 'okno') Okno.zakryt(); });
const vest = (tekst, knopka, delo) => {
  const d = el('div', {}, el('span', {}, tekst), knopka && el('button', { onclick: () => { d.remove(); delo(); } }, knopka));
  document.getElementById('vesti').append(d); setTimeout(() => d.remove(), knopka ? 9000 : 4500);
};
const pole = (podpis, ch) => el('label', { klass: 'pole' }, podpis, ch);
const sovetyUl = L => el('ul', { klass: 'soveti' }, L.map(s => el('li', { klass: s.u }, znak(s.u === 'stop' ? 'stop' : s.u === 'ok' ? 'ok' : 'vnim'), el('span', {}, s.t))));
