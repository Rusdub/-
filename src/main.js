import '@fontsource/cormorant-garamond/500.css';
import '@fontsource/cormorant-garamond/600.css';
import './style.css';
import { previewMask, buildInk, FONTS, isArabic, geometry, isCarve } from './mask.js';
import { drawWall, drawMaskPreview } from './wall.js';
import { STYLES, GROUPS, I, KNOT, CORNER, divider } from './icons.js';
import { Viewer3D } from './viewer3d.js';
import { buildStlFiles, soupArea } from './stl.js';
import { schemeSvg } from './scheme.js';
import { saveToDownloads, shareFiles, dataUrlToBytes, isNative } from './native.js';
import { listProjects, saveProject, deleteProject, loadCurrent, saveCurrent } from './storage.js';
import { App } from '@capacitor/app';

const VERSION = '1.2.0';
const DEFAULTS = {
  mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  style: 'tree', lush: 0.65, sizeCm: 18, seed: 7,
  alpha: 20, beta: 0, Dcm: 90, pos: 0.4, lamp: 'soft', marks: 'rods',
};
const PRESETS = [
  { label: 'Аллах', text: 'الله' }, { label: 'Бисмиллях', text: 'بسم الله' },
  { label: 'Мухаммад', text: 'محمد' }, { label: 'Марьям', text: 'مريم' },
];
const BEDS = [180, 220, 256, 300];
const LS = { onb: 'tenimeni.onboarded', theme: 'tenimeni.theme', bed: 'tenimeni.bed' };
const ls = { get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* */ } } };

let P = { ...DEFAULTS, ...(loadCurrent() || {}) };
let bed = +ls.get(LS.bed, 256) || 256;
const app = document.getElementById('app');
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const set = (patch) => { Object.assign(P, patch); saveCurrent(P); };
const styleName = (id) => (STYLES.find(s => s.id === id) || STYLES[0]).name;
const projTitle = (p) => p.mode === 'image' ? 'Свой рисунок' : ((p.text || '').trim() || '—');

/* ───────── тема ───────── */
function applyTheme() {
  const t = ls.get(LS.theme, 'dark');
  const dark = t === 'auto' ? !matchMedia('(prefers-color-scheme: light)').matches : t !== 'light';
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.querySelector('meta[name=theme-color]')?.setAttribute('content', dark ? '#10140F' : '#F4EFE6');
  return dark;
}
const isDark = () => document.documentElement.dataset.theme !== 'light';
applyTheme();
matchMedia('(prefers-color-scheme: light)').addEventListener?.('change', () => { if (ls.get(LS.theme) === 'auto') applyTheme(); });

/* ───────── роутер ───────── */
let route = null, leaveHook = null;
const BACK = { step1: 'home', step2: 'step1', step3: 'step2', result: 'step3', export: 'result' };
function go(name, opts = {}) {
  if (leaveHook) { leaveHook(); leaveHook = null; }
  closeModal(true);
  route = name;
  const el = document.createElement('div'); el.className = 'screen';
  app.replaceChildren(el);
  ({ onboarding, home, step1, step2, step3, result, export: exportScreen })[name](el, opts);
}
function back() {
  if (closeModal()) return true;
  if (route === 'onboarding' || route === 'home') return false;
  go(BACK[route] || 'home'); return true;
}
function topbar(title, step, right = '') {
  return `<div class="topbar"><button class="ib" data-back aria-label="Назад">${I('back')}</button>
    <div class="ttl">${title}</div>${right || '<span style="width:44px"></span>'}</div>
    ${step ? `<div class="progress-line">${[1, 2, 3, 4].map(i => `<i class="${i <= step ? 'on' : ''}"></i>`).join('')}</div>` : ''}`;
}
function wireBack(el) { $$('[data-back]', el).forEach(b => b.onclick = back); }
function rng(input) { const f = () => { const p = (input.value - input.min) / (input.max - input.min) * 100; input.style.setProperty('--p', p + '%'); }; input.addEventListener('input', f); f(); return input; }

/* ───────── онбординг ───────── */
function onboarding(el) {
  let i = 0;
  const pages = [
    () => `<div class="pager">1 из 3</div>
      <div class="art"><video src="./img/hero.mp4" poster="./img/hero_poster.jpg" autoplay muted loop playsinline></video></div>
      <h2>Днём — обычный объект</h2>${divider()}<p>Вечером включаете свет — и&nbsp;появляется слово</p>`,
    () => `<div class="pager">2 / 3</div>
      <h2 class="copper" style="margin-top:9vh">Три шага</h2>${divider()}
      <p>Напишите слово, выберите форму, поставьте лампу. Приложение само построит модель</p>
      <div class="art" style="flex:1;align-items:flex-start;margin-top:4vh"><div class="steps3">
        <div class="s"><div class="box">${I('pen')}</div><span>СЛОВО</span></div><div class="arr">${I('back').replace('class="i"', 'class="i" style="transform:scaleX(-1)"')}</div>
        <div class="s"><div class="box">${I('treeL')}</div><span>ОБЪЕКТ</span></div><div class="arr">${I('back').replace('class="i"', 'class="i" style="transform:scaleX(-1)"')}</div>
        <div class="s"><div class="box">${I('lantern')}</div><span>СВЕТ</span></div></div></div>`,
    () => `<div class="pager">3 / 3</div>
      <div class="art"><img src="./img/onb3.jpg" alt=""></div>
      <h2>Подарок со смыслом</h2>${divider()}<p>Имя ребёнка, слово из Корана или свой рисунок — появляется, только когда зажигается свет</p>`,
  ];
  const draw = () => {
    el.innerHTML = `<div class="corner tl">${CORNER}</div><div class="onb">${pages[i]()}
      <div class="dots">${[0, 1, 2].map(k => `<i class="${k === i ? 'on' : ''}"></i>`).join('')}</div>
      <button class="btn serif" id="next">${i === 2 ? 'Начать' : 'Далее'}</button></div>
      ${i < 2 ? '<button class="skip" id="skip">Пропустить</button>' : ''}`;
    $('#next', el).onclick = () => { if (i < 2) { i++; draw(); } else finish(); };
    $('#skip', el)?.addEventListener('click', finish);
  };
  const finish = () => { ls.set(LS.onb, '1'); go('home'); };
  // свайп
  let x0 = null;
  el.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, { passive: true });
  el.addEventListener('touchend', e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; x0 = null; if (dx < -50 && i < 2) { i++; draw(); } else if (dx > 50 && i > 0) { i--; draw(); } });
  draw();
}

/* ───────── главная: проекты ───────── */
function home(el) {
  const list = listProjects();
  el.innerHTML = `
    <div class="home-head"><div class="logo">${KNOT}</div><button class="ib more" id="menu" aria-label="Меню">${I('more')}</button>
      <h1>Тень Имени</h1>${divider()}<div class="sub">Скульптура, которая пишет словом</div></div>
    <div class="scroll" style="padding-top:18px">
      ${list.length ? `<div class="label"><span class="label-u">Проекты</span><span>${list.length} из 10</span></div>` + list.map(p => `
        <div class="proj" data-id="${p.id}"><img class="th" src="${p.thumb || './img/hero_poster.jpg'}" alt="">
          <div class="pt"><b dir="auto">${esc(projTitle(p.params))}</b>
          <div class="meta">${new Date(p.date).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })}<i></i>${styleName(p.params.style)}${p.stats ? `<i></i><span class="pc">${Math.round(p.stats.iou * 100)}%</span>` : ''}</div></div>
          <button class="ib del" data-del="${p.id}" aria-label="Удалить">${I('trash')}</button></div>`).join('')
      : `<div class="empty"><img src="./img/onb1.jpg" alt=""><p>Здесь появятся ваши проекты.<br>Последние 10 сохраняются автоматически.</p></div>`}
    </div>
    <div class="bottom"><button class="btn ghost serif" id="new">${I('plus')} Новый проект</button></div>`;
  $('#new', el).onclick = () => { P = { ...DEFAULTS, seed: 1 + Math.floor(Math.random() * 9000) }; saveCurrent(P); go('step1'); };
  $('#menu', el).onclick = openMenu;
  $$('.proj', el).forEach(row => row.onclick = (e) => {
    const del = e.target.closest('[data-del]');
    if (del) { if (confirm('Удалить проект?')) { deleteProject(del.dataset.del); go('home'); } return; }
    const p = list.find(x => x.id === row.dataset.id); if (!p) return;
    P = { ...DEFAULTS, ...p.params }; saveCurrent(P); go('result');
  });
}

/* ───────── шаг 1: тень ───────── */
function step1(el) {
  el.innerHTML = `${topbar('Шаг 1 · Тень', 1)}
  <div class="scroll">
    <input class="field" id="text" dir="auto" placeholder="Введите слово или имя" value="${esc(P.mode === 'text' ? P.text : '')}">
    <div class="label"><span class="label-u">Предустановки</span></div>
    <div class="chips">${PRESETS.map((p, i) => `<button class="chip" data-i="${i}">${p.label}</button>`).join('')}</div>
    <div id="fontBox"><div class="label"><span class="label-u">Шрифт</span></div>
    <div class="fonts">${FONTS.map(f => `<button data-f="${f.id}"><span class="smp" style="font-family:'${f.id}';font-weight:${f.weight}"></span><span>${f.name}</span></button>`).join('')}</div>
    <p class="hint" id="fontHint"></p></div>
    <button class="btn ghost upload" id="pick">${I('image')} Загрузить картинку</button>
    <input type="file" id="file" accept="image/*" hidden>
    <div id="imgBox" class="card" style="margin-top:12px;display:none">
      <div class="imgrow"><img id="thumb" alt=""><div style="flex:1"><b>Своя картинка</b><div class="hint" style="margin:2px 0 0">Тень = тёмные места</div></div>
        <button class="ib" id="rmImg" aria-label="Убрать">${I('close')}</button></div>
      <div class="sl"><div class="row"><span>Порог чёрного</span><b id="thrV"></b></div><input type="range" id="thr" min="20" max="235" step="1" value="${P.imgThreshold}"></div>
      <label class="hint" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="inv" ${P.imgInvert ? 'checked' : ''}> Тень — светлые места</label>
    </div>
    <label class="hint" style="display:flex;gap:8px;align-items:center;margin-top:14px"><input type="checkbox" id="marks" ${P.marks !== 'remove' ? 'checked' : ''}> Точки и огласовки держать на тонких ножках (снимите — уберём их)</label>
    <canvas class="wallprev" id="prev"></canvas>
    <p class="hint" id="prevHint">…</p>
  </div>
  <div class="bottom"><button class="btn serif" id="next">Далее</button></div>`;
  wireBack(el);
  const sync = () => {
    const sample = P.mode === 'text' ? ((P.text || '').trim() || 'الله') : 'الله';
    $$('.chip', el).forEach(c => c.classList.toggle('on', P.mode === 'text' && PRESETS[c.dataset.i].text === P.text));
    $$('.fonts button', el).forEach(b => { b.classList.toggle('on', b.dataset.f === P.font); $('.smp', b).textContent = sample.length > 6 ? sample.slice(0, 6) : sample; });
    const ar = isArabic(sample);
    $('#fontHint', el).textContent = ar && P.font === 'Montserrat' ? 'В Montserrat нет арабских букв — будет Amiri.' : !ar && P.font !== 'Montserrat' && /[А-Яа-яЁё]/.test(sample) ? 'В арабских шрифтах нет кириллицы — будет Montserrat.' : '';
    $('#fontBox', el).style.opacity = P.mode === 'image' ? .4 : 1;
    $('#imgBox', el).style.display = P.mode === 'image' && P.image ? '' : 'none';
    $('#pick', el).style.display = P.mode === 'image' && P.image ? 'none' : '';
    if (P.image) $('#thumb', el).src = P.image;
    $('#thrV', el).textContent = P.imgThreshold;
  };
  $('#text', el).oninput = (e) => { set({ text: e.target.value, mode: 'text' }); sync(); refresh(); };
  $$('.chip', el).forEach(c => c.onclick = () => { const t = PRESETS[c.dataset.i].text; set({ text: t, mode: 'text', font: P.font === 'Montserrat' ? 'Amiri' : P.font }); $('#text', el).value = t; sync(); refresh(); });
  $$('.fonts button', el).forEach(b => b.onclick = () => { set({ font: b.dataset.f, mode: 'text' }); sync(); refresh(); });
  $('#pick', el).onclick = () => $('#file', el).click();
  $('#file', el).onchange = async (e) => { const f = e.target.files[0]; if (!f) return; set({ image: await shrinkImage(f), mode: 'image' }); sync(); refresh(); };
  $('#rmImg', el).onclick = () => { set({ mode: 'text', image: null }); sync(); refresh(); };
  rng($('#thr', el)).addEventListener('input', (e) => { set({ imgThreshold: +e.target.value }); sync(); refresh(); });
  $('#inv', el).onchange = (e) => { set({ imgInvert: e.target.checked }); refresh(); };
  $('#marks', el).onchange = (e) => { set({ marks: e.target.checked ? 'rods' : 'remove' }); };
  $('#next', el).onclick = () => { if (P.mode === 'text' && !(P.text || '').trim()) { toast('Введите слово или выберите предустановку'); return; } go('step2'); };
  let t = null, ver = 0;
  const refresh = () => {
    clearTimeout(t);
    t = setTimeout(async () => {
      const v = ++ver;
      try {
        const m = await previewMask(P); if (v !== ver || route !== 'step1') return;
        drawMaskPreview($('#prev', el), m);
        $('#prevHint', el).innerHTML = `Так тень ляжет на стену: высота ≈ <b>${Math.round(m.geom.wordH / 10)} см</b>. Штрих утолщён на ${m.dilMM.toFixed(0)} мм, чтобы мягкий край (≈ ${m.geom.penumbra.toFixed(0)} мм) не съел буквы.`;
      } catch (err) { if (v === ver) $('#prevHint', el).textContent = err.message; }
    }, 120);
  };
  sync(); refresh();
  document.fonts.ready.then(() => { if (route === 'step1') { sync(); refresh(); } });
}
async function shrinkImage(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = url; });
    const k = Math.min(1, 700 / Math.max(img.width, img.height));
    const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
    const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/png');
  } finally { URL.revokeObjectURL(url); }
}

/* ───────── шаг 2: объект ───────── */
function step2(el) {
  el.innerHTML = `${topbar('Шаг 2 · Объект', 2)}
  <div class="scroll">
    <div class="chips" id="groups" style="margin-bottom:10px">${GROUPS.map(g => `<button class="chip" data-g="${g.id}">${g.name}</button>`).join('')}</div>
    <p class="hint" id="gnote" style="margin:0 0 12px"></p>
    <div class="objs" id="objs"></div>
    <div class="sl" id="lushBox"><div class="row"><span>Пышность</span><b id="lushV"></b></div><input type="range" id="lush" min="0" max="1" step="0.05" value="${P.lush}"></div>
    <div class="sl"><div class="row"><span>Размер</span><b id="sizeV"></b></div><input type="range" id="size" min="10" max="30" step="1" value="${P.sizeCm}">
      <div class="ends"><span>10 см</span><span>30 см</span></div></div>
    <p class="hint">Размер — наибольшая сторона объекта без подставки.</p>
    <button class="btn ghost" id="reseed" style="width:100%;margin-top:16px">Другой вариант <span id="seedV" class="muted" style="font-size:13px"></span></button>
  </div>
  <div class="bottom"><button class="btn serif" id="next">Далее</button></div>`;
  wireBack(el);
  let grp = (STYLES.find(x => x.id === P.style) || STYLES[0]).g;
  const drawObjs = () => {
    $('#objs', el).innerHTML = STYLES.filter(x => x.g === grp).map(x => `<button class="obj" data-s="${x.id}"><img src="${x.img}" alt=""><span>${x.name}</span><i class="ck">${I('check')}</i></button>`).join('');
    $$('.obj', el).forEach(p => p.onclick = () => { set({ style: p.dataset.s }); sync(); });
    $$('#groups .chip', el).forEach(c => c.classList.toggle('on', c.dataset.g === grp));
    $('#gnote', el).textContent = GROUPS.find(g => g.id === grp).note;
  };
  $$('#groups .chip', el).forEach(c => c.onclick = () => {
    grp = c.dataset.g; drawObjs();
    if (!STYLES.find(x => x.id === P.style && x.g === grp)) set({ style: STYLES.find(x => x.g === grp).id });
    sync();
  });
  drawObjs();
  const sync = () => {
    $('#lushBox', el).querySelector('.row span').textContent = isCarve(P.style) ? 'Узор (прячет слово на предмете)' : 'Пышность';
    $$('.obj', el).forEach(p => p.classList.toggle('on', p.dataset.s === P.style));
    $('#lushV', el).textContent = Math.round(P.lush * 100) + '%';
    $('#sizeV', el).textContent = P.sizeCm + ' см';
    $('#seedV', el).textContent = '№ ' + P.seed;
  };
  rng($('#lush', el)).addEventListener('input', (e) => { set({ lush: +e.target.value }); sync(); });
  rng($('#size', el)).addEventListener('input', (e) => { set({ sizeCm: +e.target.value }); sync(); });
  $('#reseed', el).onclick = () => { set({ seed: (P.seed * 7 + 3) % 9973 }); sync(); toast('Новая геометрия — та же тень'); };
  $('#next', el).onclick = () => go('step3');
  sync();
}

/* ───────── шаг 3: свет ───────── */
function step3(el) {
  el.innerHTML = `${topbar('Шаг 3 · Свет', 3)}
  <div class="scroll">
    <div class="scene3">
      <svg class="side" id="side" viewBox="0 -40 340 205"></svg>
      <div class="cap">вид сбоку · тяните лампу вверх-вниз</div>
      <svg class="top" id="top" viewBox="0 0 340 215"></svg>
      <div class="cap">вид сверху · тяните лампу и объект</div>
    </div>
    <div class="prow">${I('angle')}<span>Угол света</span><input type="range" id="alpha" min="-60" max="60" step="1" value="${P.alpha}"><b id="aV"></b></div>
    <div class="prow">${I('height')}<span>Высота лампы</span><input type="range" id="beta" min="0" max="25" step="1" value="${P.beta}"><b id="bV"></b></div>
    <div class="prow">${I('width')}<span>Расстояние до стены</span><input type="range" id="D" min="50" max="200" step="5" value="${P.Dcm}"><b id="dV"></b></div>
    <div class="prow">${I('pos')}<span>Объект от стены</span><input type="range" id="pos" min="0" max="1" step="0.05" value="${1 - P.pos}"><b id="pV"></b></div>
    <div class="lampsw">${I('lamp')}<span id="lp">Точечная</span><button class="switch" id="sw" aria-label="Тип лампы"></button><span id="ls">Обычная</span></div>
    <p class="hint" id="penHint"></p>
  </div>
  <div class="bottom"><button class="btn serif" id="next">Построить объект</button></div>`;
  wireBack(el);
  const sync = () => {
    const g = geometry(P, 3);
    $('#aV', el).textContent = P.alpha + '°';
    $('#bV', el).textContent = P.beta + '°';
    $('#dV', el).textContent = P.Dcm + ' см';
    $('#pV', el).textContent = Math.round(g.objToWall / 10) + ' см';
    $('#sw', el).classList.toggle('r', P.lamp === 'soft');
    $('#lp', el).classList.toggle('on', P.lamp === 'point'); $('#ls', el).classList.toggle('on', P.lamp === 'soft');
    $('#penHint', el).innerHTML = P.lamp === 'point'
      ? `Точечная лампа — самая чёткая тень (край ≈ ${g.penumbra.toFixed(0)} мм). Нитки от листьев будут заметнее.`
      : `Обычная лампа — мягкий край ≈ <b>${g.penumbra.toFixed(0)} мм</b>: листья почти не видны, буквы не тоньше ${(3 * g.penumbra).toFixed(0)} мм.`;
    for (const id of ['alpha', 'beta', 'D', 'pos']) { const r = $('#' + id, el); r.value = id === 'alpha' ? P.alpha : id === 'beta' ? P.beta : id === 'D' ? P.Dcm : 1 - P.pos; r.dispatchEvent(new Event('fill')); }
    drawSide($('#side', el), g); drawTop($('#top', el), g);
  };
  const bind = (id, fn) => { const r = rng($('#' + id, el)); r.addEventListener('fill', () => r.style.setProperty('--p', (r.value - r.min) / (r.max - r.min) * 100 + '%')); r.addEventListener('input', () => { fn(+r.value); sync(); }); };
  bind('alpha', v => set({ alpha: v })); bind('beta', v => set({ beta: v })); bind('D', v => set({ Dcm: v })); bind('pos', v => set({ pos: Math.round((1 - v) * 20) / 20 }));
  $('#sw', el).onclick = () => { set({ lamp: P.lamp === 'soft' ? 'point' : 'soft' }); sync(); };
  $('#lp', el).onclick = () => { set({ lamp: 'point' }); sync(); }; $('#ls', el).onclick = () => { set({ lamp: 'soft' }); sync(); };
  // перетаскивание
  drag($('#side', el), (p) => { const b = Math.atan2(138 - p.y, 300 - 40) * 180 / Math.PI; set({ beta: Math.max(0, Math.min(25, Math.round(b))) }); sync(); });
  let target = null;
  drag($('#top', el), (p, first) => {
    const cx = 170, cy = 22, R = 175, a = P.alpha * Math.PI / 180, lx = cx + R * Math.sin(a), ly = cy + R * Math.cos(a), s0 = geometry(P, 3).s0;
    const ox = lx + s0 * (cx - lx), oy = ly + s0 * (cy - ly);
    if (first) target = Math.hypot(p.x - ox, p.y - oy) < Math.hypot(p.x - lx, p.y - ly) && Math.hypot(p.x - ox, p.y - oy) < 40 ? 'obj' : 'lamp';
    if (target === 'lamp') { let d = Math.atan2(p.x - cx, p.y - cy) * 180 / Math.PI; set({ alpha: Math.max(-60, Math.min(60, Math.round(d))) }); }
    else { const vx = cx - lx, vy = cy - ly, s = ((p.x - lx) * vx + (p.y - ly) * vy) / (vx * vx + vy * vy); const sc = Math.max(0.3, Math.min(0.6, s)); set({ pos: Math.round((0.6 - sc) / 0.3 * 20) / 20 }); }
    sync();
  });
  $('#next', el).onclick = () => go('result');
  sync();
}
function svgPoint(svg, ev) {
  const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
  return { x: vb.x + (ev.clientX - r.left) / r.width * vb.width, y: vb.y + (ev.clientY - r.top) / r.height * vb.height };
}
function drag(svg, fn) {
  let on = false;
  svg.addEventListener('pointerdown', (e) => { on = true; svg.setPointerCapture(e.pointerId); fn(svgPoint(svg, e), true); });
  svg.addEventListener('pointermove', (e) => { if (on) fn(svgPoint(svg, e), false); });
  const off = () => { on = false; }; svg.addEventListener('pointerup', off); svg.addEventListener('pointercancel', off);
}
function drawSide(svg, g) {
  const wx = 40, ty = 150, lx = 300, ly = 138, b = P.beta * Math.PI / 180;
  const yb = ly - (lx - wx) * Math.tan(b), yt = yb - 46;
  const s0 = g.s0, ox = lx + s0 * (wx - lx), oyb = ly + s0 * (yb - ly), oyt = ly + s0 * (yt - ly);
  svg.innerHTML = `<defs><linearGradient id="cone" x1="1" x2="0"><stop offset="0" stop-color="#ffe7b0" stop-opacity=".55"/><stop offset="1" stop-color="#ffe7b0" stop-opacity=".04"/></linearGradient></defs>
    <path d="M${wx} -40 V${ty}" style="stroke:var(--line2)" stroke-width="2"/><path d="M${wx - 10} ${ty} H335" style="stroke:var(--line2)" stroke-width="2"/>
    <path d="M${lx} ${ly} L${wx} ${yt - 8} L${wx} ${Math.max(yb + 8, ty - 1)} Z" fill="url(#cone)"/>
    <rect x="${wx - 4}" y="${yt}" width="4" height="${yb - yt}" style="fill:var(--ink)" opacity=".85"/>
    <path d="M${lx} ${ly} L${wx} ${yb}" style="stroke:var(--copper)" stroke-dasharray="3 4"/>
    <rect x="${ox - 14}" y="${oyb}" width="28" height="${ty - oyb}" style="fill:var(--card2);stroke:var(--line2)"/>
    <path d="M${ox} ${oyb} C${ox - 9} ${oyb - 8} ${ox - 7} ${(oyb + oyt) / 2} ${ox - 3} ${oyt} M${ox} ${oyb} C${ox + 8} ${(oyb + oyt) / 2} ${ox + 4} ${oyt + 6} ${ox + 6} ${oyt}" style="stroke:var(--copper)" stroke-width="2.4" fill="none"/>
    <circle cx="${ox - 3}" cy="${oyt}" r="7" style="fill:var(--moss)" opacity=".9"/>
    <path d="M${lx} ${ly + 6} V${ty}" style="stroke:var(--copper)" stroke-width="1.5"/><path d="M${lx - 8} ${ty} H${lx + 8}" style="stroke:var(--copper)" stroke-width="1.5"/>
    <circle cx="${lx}" cy="${ly}" r="7" fill="#ffe7a8" style="stroke:var(--copper)" stroke-width="2"/>
    <text x="${(lx + wx) / 2 + 30}" y="${ly + (yb - ly) * 0.38 - 8}" font-size="12" style="fill:var(--copper)">${P.beta}°</text>`;
}
function drawTop(svg, g) {
  const cx = 170, cy = 22, R = 175, a = P.alpha * Math.PI / 180;
  const lx = cx + R * Math.sin(a), ly = cy + R * Math.cos(a);
  const s0 = g.s0, ox = lx + s0 * (cx - lx), oy = ly + s0 * (cy - ly);
  const arc = (deg) => [cx + R * Math.sin(deg * Math.PI / 180), cy + R * Math.cos(deg * Math.PI / 180)];
  const [x0, y0] = arc(-60), [x1, y1] = arc(60);
  svg.innerHTML = `<rect x="0" y="10" width="340" height="10" style="fill:var(--line2)"/><rect x="128" y="18" width="84" height="5" style="fill:var(--ink)"/>
    <text x="8" y="36" font-size="10" letter-spacing="2" style="fill:var(--quiet)">СТЕНА</text>
    <path d="M${x0} ${y0} A${R} ${R} 0 0 0 ${x1} ${y1}" style="stroke:var(--line)" stroke-width="9" fill="none" stroke-linecap="round"/>
    <path d="M${cx} 22 V${cy + R}" style="stroke:var(--dim)" stroke-dasharray="2 4"/>
    <path d="M${lx} ${ly} L128 21 M${lx} ${ly} L212 21" style="stroke:var(--copper)" stroke-width="1.2" stroke-dasharray="5 4"/>
    <circle cx="${ox}" cy="${oy}" r="11" style="fill:var(--moss);stroke:var(--copper)" stroke-width="2"/>
    <circle cx="${lx}" cy="${ly}" r="13" fill="#ffe7a8" style="stroke:var(--copper)" stroke-width="2.5"/>
    <text x="${lx + (a >= 0 ? -20 : 20)}" y="${ly + 4}" text-anchor="${a >= 0 ? 'end' : 'start'}" font-size="13" style="fill:var(--copper)">${P.alpha}°</text>`;
}

/* ───────── расчёт ───────── */
let genWorker = null, shWorker = null, jobId = 0, last = null, lastKey = null;
const keyOf = () => JSON.stringify(P);
async function compute(prog) {
  const key = keyOf();
  const m = await buildInk(P);
  const g = m.geom;
  if (!genWorker) genWorker = new Worker(new URL('./engine/generator.worker.js', import.meta.url), { type: 'module' });
  const id = ++jobId;
  const params = { style: P.style, marks: P.marks || 'rods', lush: P.lush, seed: P.seed, s0: g.s0, D: g.D, lampX: g.lampX, lampY: g.lampY, Wb: g.Wb, lampDiam: g.lampDiam, wordX: 0, dilMM: m.dilMM };
  return new Promise((resolve, reject) => {
    genWorker.onmessage = (e) => {
      const d = e.data; if (d.id !== jobId) return;
      if (d.type === 'progress') prog(0.05 + d.p * 0.95, d.label);
      else if (d.type === 'error') { console.error(d.stack); reject(new Error(d.error)); }
      else if (d.type === 'done') { last = { d, g, P: { ...P } }; lastKey = key; resolve(last); }
    };
    genWorker.postMessage({ id, params, R: m.R, C: m.C, cell: m.cell, ink: m.ink }, [m.ink.buffer]);
  });
}
function sizeInfo(d, bedMM = bed) {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const A of [d.pos, d.twigs, d.leaves, d.ped]) for (let j = 0; j < A.length; j += 3) {
    const x = A[j], y = A[j + 1], z = A[j + 2];
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  const x = x1 - x0, y = y1 - Math.min(0, y0), z = z1 - z0;
  const k = Math.min(1, (bedMM - 8) / Math.max(x, z), (bedMM - 8) / y);
  return { x, y, z, k };
}
function grams(d, k) {   // 3 стенки 1,2 мм + 15 % заполнения, PETG 1,27 г/см³
  const m = d.metrics, k2 = k * k, k3 = k2 * k;
  const shellOf = (V, A) => { const sh = Math.min(V, A * 0.12); return sh + 0.15 * (V - sh); };
  const trunk = shellOf(m.vol * k3, m.area * k2) + shellOf(m.pedVol * k3, soupArea(d.ped) / 100 * k2) + m.twigVol * k3;
  const leaves = m.leafVol * k3;
  return { trunk: Math.round(trunk * 1.27), leaves: Math.round(leaves * 1.27), all: Math.round((trunk + leaves) * 1.27) };
}
const cm = (mm) => Math.round(mm / 10);
const sizeStr = (si) => `${cm(si.x * si.k)}×${cm(si.z * si.k)}×${cm(si.y * si.k)} см`;
function baseName() {
  const t = new Date(), p = (n) => String(n).padStart(2, '0');
  return `TenImeni_${P.style}_${p(t.getDate())}${p(t.getMonth() + 1)}_${p(t.getHours())}${p(t.getMinutes())}`;
}

/* ───────── результат ───────── */
function result(el) {
  el.innerHTML = `${topbar('Результат', 4, `<button class="ib" id="toExp" aria-label="К экспорту">${I('checkHex')}</button>`)}
  <div class="scroll">
    <div class="res-hero"><span class="tag">Так выглядит объект</span><canvas id="c3d"></canvas>
      <div class="calc" id="calc"><div class="tree">${I('treeL')}</div><div class="pl" id="calcL">Подготовка…</div><div class="barw"><div class="barf" id="calcF"></div></div></div></div>
    <div class="wallbox"><span class="tag">Так выглядит тень</span><button class="errb" id="errB">лишняя тень</button><canvas id="cwall"></canvas></div>
    <div class="legend" id="legend" style="display:none"><span><i style="background:#eb3a2d"></i>лишняя тень</span><span><i style="background:#3c96e6"></i>не хватает тени</span></div>
    <div class="match"><small>Совпадение тени:</small><div class="pc" id="pc">—</div></div>
    <div class="sl"><div class="row"><span>Повернуть объект</span><b id="rotV">0°</b></div>
      <input type="range" id="rot" min="-90" max="90" step="1" value="0"><div class="ticks">${'<i></i>'.repeat(9)}</div></div>
    <div class="facts">
      <div class="fact">${I('cube')}<div><small>Размеры</small><b id="fSize">—</b></div></div>
      <div class="fact">${I('leaf')}<div><small>Материал</small><b id="fG">—</b></div></div>
    </div>
    <div class="schemecard" id="sch"><div class="t"><b>Схема установки</b><small id="schS">—</small></div><svg class="mini" viewBox="0 0 110 70" id="schMini"></svg></div>
    <p class="hint" id="note"></p>
    <div class="acts">
      <button class="btn moss" id="save">Сохранить STL ${I('download')}</button>
      <button class="btn line" id="two">Два цвета ${I('palette')}</button>
      <button class="btn line" id="share">Поделиться ${I('share')}</button>
    </div>
  </div>`;
  wireBack(el);
  const viewer = new Viewer3D($('#c3d', el)); viewer.setTheme(isDark());
  let showErr = false, curAng = 0, alive = true, anim = null;
  leaveHook = () => { alive = false; cancelAnimationFrame(anim); if (last) { try { last.snap = viewer.snapshot(); } catch (e) { /* */ } } viewer.dispose(); };
  const setPc = (iou) => {
    const v = iou * 100, e = $('#pc', el);
    e.innerHTML = `${v >= 99.95 ? 100 : Math.round(v)}%${iou >= 0.97 ? I('leaf') : ''}`;
    e.className = 'pc ' + (iou >= 0.97 ? '' : iou >= 0.9 ? 'wn' : 'bd');
  };
  const drawShadow = (img, iou) => {
    if (!last || !alive) return;
    const d = last.d;
    drawWall($('#cwall', el), { img, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, err: d.err, errVC: d.errVC, errSub: d.sub, showErr: showErr && curAng === 0 });
    setPc(iou);
  };
  $('#errB', el).onclick = () => { showErr = !showErr; $('#errB', el).classList.toggle('on', showErr); $('#legend', el).style.display = showErr ? '' : 'none'; if (last && curAng === 0) drawShadow(last.d.shadow, last.d.metrics.iou); };
  // поворот: тень в отдельном потоке тем же растеризатором
  let busy = false, pending = null;
  const req = (deg) => {
    if (!last) return;
    if (deg === 0) { pending = null; drawShadow(last.d.shadow, last.d.metrics.iou); return; }
    if (busy) { pending = deg; return; }
    busy = true; shWorker.postMessage({ type: 'angle', ang: deg * Math.PI / 180 });
  };
  if (!shWorker) shWorker = new Worker(new URL('./engine/shadow.worker.js', import.meta.url), { type: 'module' });
  shWorker.onmessage = (e) => {
    busy = false;
    if (alive && curAng !== 0) drawShadow(e.data.img, e.data.iou);
    if (pending !== null) { const a = pending; pending = null; req(a); }
  };
  const setAng = (a) => {
    curAng = a; const r = $('#rot', el); r.value = a; r.style.setProperty('--p', (a + 90) / 180 * 100 + '%');
    $('#rotV', el).textContent = a + '°'; viewer.setRotation(a * Math.PI / 180); req(a);
  };
  rng($('#rot', el)).addEventListener('input', (e) => { cancelAnimationFrame(anim); let a = +e.target.value; if (Math.abs(a) <= 3) a = 0; setAng(a); });
  $('#save', el).onclick = () => go('export', { mode: 'one' });
  $('#two', el).onclick = () => go('export', { mode: 'two' });
  $('#toExp', el).onclick = () => go('export', { mode: 'one' });
  $('#share', el).onclick = () => doShare('one');
  $('#sch', el).onclick = openScheme;

  const show = (res, animate) => {
    const d = res.d;
    viewer.setModel(d);
    setAng(0);
    const si = sizeInfo(d), gr = grams(d, si.k), m = d.metrics;
    $('#fSize', el).textContent = sizeStr(si);
    $('#fG', el).innerHTML = `≈${gr.all} г <em>PETG</em>`;
    const sp = schemeSvg(res.g, d.pedInfo, res.P, si.k);
    $('#schS', el).textContent = `Лампа ${cm(res.g.D * si.k)} см от стены · объект ${cm(d.pedInfo.cz * si.k)} см · угол ${Math.abs(res.P.alpha)}°`;
    $('#schMini', el).innerHTML = miniScheme(res.P);
    const notes = [];
    if (d.carve) notes.push('Ажур: слово появится светом внутри тени предмета. Тонкие перемычки держат «островки» внутри букв.');
    if (si.k < 1) notes.push(`Для стола ${bed}×${bed} мм модель уменьшится до ${Math.round(si.k * 100)}% — схема уже пересчитана.`);
    if (m.iou < 0.97 && res.P.lamp === 'point' && m.nEdge) notes.push('С точечной лампой видны нитки от листьев — выберите обычную лампу или уменьшите пышность.');
    else if (m.iou < 0.97) notes.push('Нажмите «лишняя тень», чтобы увидеть, где тень выходит за буквы.');
    notes.push(`Расчёт ${m.ms} мс · ${Math.round(m.tris / 1000)} тыс. треугольников · листьев ${m.nLeaves}.`);
    $('#note', el).textContent = notes.join(' ');
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx.slice() }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mode: d.carve ? 'carve' : 'mask', mask: d.mask.slice(), region: d.region ? d.region.slice() : null, rowLimit: d.rowLimit, R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    setTimeout(() => {
      try {
        const c = $('#cwall', el); if (!c) return;
        const t = document.createElement('canvas'); t.width = 240; t.height = Math.round(240 * c.height / c.width); t.getContext('2d').drawImage(c, 0, 0, t.width, t.height);
        res.shadowPng = c.toDataURL('image/png');
        saveProject({ ...res.P }, t.toDataURL('image/jpeg', 0.72), { iou: m.iou });
        res.snap = viewer.snapshot();
      } catch (e) { /* */ }
    }, 80);
    if (animate) {   // «вау»: тень рассыпана и собирается в слово
      const A = 80, dur = 2800, hold = 700; setAng(A); const t0 = performance.now() + hold;
      const step = (now) => { if (!alive) return; const t = Math.max(0, Math.min(1, (now - t0) / dur)), e = 1 - Math.pow(1 - t, 3); setAng(Math.round(A * (1 - e))); if (t < 1) anim = requestAnimationFrame(step); };
      setTimeout(() => { if (alive) anim = requestAnimationFrame(step); }, 150);
    }
  };
  const prog = (p, label) => { if (!alive) return; $('#calc', el).style.display = ''; $('#calcF', el).style.width = Math.round(p * 100) + '%'; $('#calcL', el).textContent = label + ' · ' + Math.round(p * 100) + '%'; };
  if (last && lastKey === keyOf()) { $('#calc', el).style.display = 'none'; show(last, false); return; }
  prog(0.01, 'Готовлю маску');
  compute(prog).then(res => { if (!alive) return; $('#calc', el).style.display = 'none'; show(res, true); })
    .catch(err => { if (!alive) return; $('#calc', el).innerHTML = `<div class="errbox">Не получилось: ${esc(err.message || err)}<br><br><button class="btn ghost" id="retry">К шагу 1</button></div>`; $('#retry', el).onclick = () => go('step1'); });
}
function miniScheme(p) {
  const a = p.alpha * Math.PI / 180, lx = 55 + 50 * Math.sin(a), ly = 8 + 55 * Math.cos(a);
  return `<path d="M5 6H105" style="stroke:var(--line2)" stroke-width="3"/><path d="M40 8H70" style="stroke:var(--ink)" stroke-width="2"/>
    <path d="M${lx} ${ly} L40 8 M${lx} ${ly} L70 8" style="stroke:var(--copper)" stroke-dasharray="2 2"/>
    <circle cx="${lx + (55 - lx) * 0.5}" cy="${ly + (8 - ly) * 0.5}" r="5" style="fill:var(--moss)"/><circle cx="${lx}" cy="${ly}" r="5" fill="#ffe7a8" style="stroke:var(--copper)"/>`;
}

/* ───────── экспорт ───────── */
function exportScreen(el, opts) {
  if (!last) { go('home'); return; }
  let mode = last.d.carve ? 'one' : (opts.mode || 'one');
  const draw = () => {
    const d = last.d, si = sizeInfo(d), gr = grams(d, si.k), nm = baseName();
    const pic = last.snap || './img/obj_' + last.P.style + '.jpg';
    el.innerHTML = `${topbar('<span class="serif">Тень Имени</span><small>Экспорт модели</small>', 0, `<span class="ib">${I('checkHex')}</span>`)}
    <div class="scroll">
      <div class="exp-h"><h2>Готово к печати</h2>${divider()}<p>Модель готова к экспорту для 3D-печати.<br>Выберите вариант сохранения.</p></div>
      <button class="opt ${mode === 'one' ? 'on' : ''}" data-m="one"><div class="pic"><img src="${pic}" alt=""></div><div>
        <span class="pill">одним файлом</span><h3>Одним файлом</h3><div class="sub">Единый STL-файл</div>
        <div class="file">${I('file')}<div>${nm}.stl<small>≈ ${gr.all} г PETG</small></div></div></div></button>
      ${d.carve ? '' : `<button class="opt ${mode === 'two' ? 'on' : ''}" data-m="two"><div class="pic"><img src="${pic}" alt="" style="filter:saturate(1.4) hue-rotate(-8deg)"></div><div>
        <span class="pill c">двумя цветами</span><h3>Двумя цветами</h3><div class="sub">Ствол и листья отдельно</div>
        <div class="file">${I('file')}<div>${nm}_stvol.stl<small>≈ ${gr.trunk} г PETG</small></div></div>
        ${d.leaves.length ? `<div class="file">${I('fileLines')}<div>${nm}_listya.stl<small>≈ ${Math.max(1, gr.leaves)} г PETG</small></div></div>` : '<div class="file muted">У этой формы нет листьев</div>'}</div></button>`}
      <div class="inforow">
        <div>${I('ruler')}<div><small>Размер</small><b>${sizeStr(si).replace(' см', '')}<br>см</b></div></div>
        <div>${I('scale')}<div><small>Вес</small><b>≈ ${gr.all} г<br>PETG</b></div></div>
        <div>${I('bed')}<div><small>Стол</small><b>${bed} × ${bed}<br>мм</b></div></div>
      </div>
      <div class="label">Стол принтера${si.k < 1 ? `<b>масштаб ${Math.round(si.k * 100)}%</b>` : '<b>1:1</b>'}</div>
      <div class="beds">${BEDS.map(b => `<button data-b="${b}" class="${b === bed ? 'on' : ''}">${b} мм</button>`).join('')}</div>
      <p class="hint">Модель автоматически подгоняется под стол, расстояния в схеме установки пересчитываются.</p>
    </div>
    <div class="bottom"><button class="btn moss" id="save">${I('download')} Сохранить в Загрузки</button><button class="btn line" id="share" style="flex:.7;justify-content:center">${I('share')} Поделиться</button></div>`;
    wireBack(el);
    $$('.opt', el).forEach(b => b.onclick = () => { mode = b.dataset.m; draw(); });
    $$('.beds button', el).forEach(b => b.onclick = () => { bed = +b.dataset.b; ls.set(LS.bed, bed); draw(); });
    $('#save', el).onclick = () => doSave(mode);
    $('#share', el).onclick = () => doShare(mode);
  };
  draw();
}
function filesFor(mode) {
  const k = sizeInfo(last.d).k, all = buildStlFiles(last.d, k, baseName());
  return mode === 'two' ? all.slice(1) : all.slice(0, 1);
}
async function doSave(mode) {
  if (!last) return;
  try {
    const files = filesFor(mode);
    toast('Сохраняю…');
    const r = await saveToDownloads(files);
    toast(`Сохранено в ${r.where}: ${files.map(f => f.name).join(', ')}`, 4500);
  } catch (e) { toast('Не удалось сохранить: ' + (e.message || e), 5000); }
}
async function doShare(mode) {
  if (!last) return;
  try {
    const png = last.shadowPng ? dataUrlToBytes(last.shadowPng) : null;
    const files = [...(png ? [{ name: baseName() + '_ten.png', data: png, mime: 'image/png' }] : []), ...filesFor(mode)];
    await shareFiles(files, `Тень Имени: «${projTitle(last.P)}» — тень совпадает на ${Math.round(last.d.metrics.iou * 100)}%`);
  } catch (e) { if (!/cancel/i.test(String(e.message || e))) toast('Не удалось поделиться: ' + (e.message || e), 4000); }
}

/* ───────── окна ───────── */
let modalClose = null;
function modal(html) {
  closeModal(true);
  const m = document.createElement('div'); m.className = 'modal'; m.innerHTML = `<div class="sheet"><div class="grab"></div>${html}</div>`;
  m.onclick = (e) => { if (e.target === m) closeModal(); };
  document.body.appendChild(m);
  modalClose = () => m.remove();
  return m;
}
function closeModal() { if (modalClose) { modalClose(); modalClose = null; return true; } return false; }
function openScheme() {
  if (!last) return;
  const k = sizeInfo(last.d).k;
  const { svg, notes } = schemeSvg(last.g, last.d.pedInfo, last.P, k);
  const m = modal(`<h2>Схема установки</h2>${divider()}${svg}<ol>${notes.map(n => `<li>${n}</li>`).join('')}</ol><button class="btn" id="mc" style="width:100%">Понятно</button>`);
  $('#mc', m).onclick = () => closeModal();
}
function openMenu() {
  const t = ls.get(LS.theme, 'dark');
  const m = modal(`<h2>Тень Имени</h2>${divider()}<div class="menu">
    <div class="label" style="margin-top:4px">Тема</div>
    <div class="seg">${[['dark', 'Тёмная'], ['light', 'Светлая'], ['auto', 'Как в системе']].map(([v, n]) => `<button data-t="${v}" class="${t === v ? 'on' : ''}">${n}</button>`).join('')}</div>
    <button id="mOnb">${I('sun')} Показать вступление</button>
    <button id="mHow">${I('book')} Как поставить лампу и напечатать</button>
    <button id="mAbout">${I('leaf')} О приложении</button></div>`);
  $$('[data-t]', m).forEach(b => b.onclick = () => { ls.set(LS.theme, b.dataset.t); applyTheme(); openMenu(); });
  $('#mOnb', m).onclick = () => go('onboarding');
  $('#mHow', m).onclick = () => modal(`<h2>Как это работает</h2>${divider()}<ol>
    <li>Объект и лампа стоят на одном столе, стена ровная и светлая.</li>
    <li>Поставьте лампу и объект по «Схеме установки» (экран результата) — там все расстояния в сантиметрах и угол в градусах.</li>
    <li>Выключите верхний свет. Поворачивайте объект, пока тень не соберётся в слово.</li>
    <li>Лампа: для чёткой тени — маленький светодиод без рассеивателя; «обычная» лампа даёт мягкий край, в котором тонкие листья почти не видны.</li>
    <li>Печать: PETG, слой 0,16–0,2 мм, 3 стенки, поддержки «дерево». Листья 1,2 мм — печатать медленнее.</li>
    <li>Два цвета: загрузите «ствол» и «листья» вместе как одну деталь и назначьте разные филаменты.</li></ol>
    <button class="btn" id="mc" style="width:100%">Понятно</button>`).querySelector('#mc').onclick = () => closeModal();
  $('#mAbout', m).onclick = () => modal(`<h2>О приложении</h2>${divider()}<p class="hint" style="text-align:center">Версия ${VERSION}. Работает без интернета.<br>Шрифты: Amiri, Reem Kufi, Noto Naskh Arabic, Montserrat, Cormorant Garamond (SIL OFL).<br>3D: three.js. Расчёт тени — луч за лучом, на телефоне.</p>
    <button class="btn" id="mc" style="width:100%;margin-top:14px">Закрыть</button>`).querySelector('#mc').onclick = () => closeModal();
}
let toastT = null;
function toast(text, ms = 2600) {
  let t = $('.toast'); if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = text; t.style.opacity = 1; clearTimeout(toastT); toastT = setTimeout(() => { t.style.opacity = 0; }, ms);
}

if (isNative()) App.addListener('backButton', () => { if (!back()) App.exitApp(); });
go(ls.get(LS.onb) ? 'home' : 'onboarding');
window.__tenimeni = { get P() { return P; }, get last() { return last; }, go };
