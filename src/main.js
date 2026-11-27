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
import { orderEnabled, openOrder } from './order.js';

const VERSION = '1.5.0';
const DEFAULTS = {
  mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  style: 'tree', lush: 0.65, sizeCm: 18, seed: 7,
  alpha: 50, beta: 0, Dcm: 90, pos: 0.4, lamp: 'soft', marks: 'rods',   // 50°: свет далеко от взгляда зрителя — буквы спереди не читаются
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
const BACK = { studio: 'home', export: 'studio' };
function go(name, opts = {}) {
  if (leaveHook) { leaveHook(); leaveHook = null; }
  closeModal(true);
  route = name;
  const el = document.createElement('div'); el.className = 'screen';
  app.replaceChildren(el);
  ({ onboarding, home, studio, export: exportScreen })[name](el, opts);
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
      <p>Напишите слово — дерево вырастет само. Двигайте лампу пальцем, модель пересчитывается сразу</p>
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
  $('#new', el).onclick = () => { P = { ...DEFAULTS, seed: 1 + Math.floor(Math.random() * 9000) }; saveCurrent(P); go('studio'); };
  $('#menu', el).onclick = openMenu;
  $$('.proj', el).forEach(row => row.onclick = (e) => {
    const del = e.target.closest('[data-del]');
    if (del) { if (confirm('Удалить проект?')) { deleteProject(del.dataset.del); go('home'); } return; }
    const p = list.find(x => x.id === row.dataset.id); if (!p) return;
    P = { ...DEFAULTS, ...p.params }; saveCurrent(P); go('studio');
  });
}

/* ───────── Студия: один экран, живой пересчёт ───────── */
const FONT_SHORT = { 'Amiri': 'Amiri', 'Reem Kufi': 'Reem Kufi', 'Noto Naskh Arabic': 'Noto Naskh', 'Montserrat': 'Montserrat' };
function studio(el) {
  el.innerHTML = `
  <div class="topbar"><button class="ib" data-back aria-label="Проекты">${I('back')}</button>
    <div class="ttl">Тень Имени</div><button class="ib" id="gear" aria-label="Настройки">${I('more')}</button></div>
  <div class="st-top">
    <input class="field sm" id="text" dir="auto" placeholder="Слово или имя" value="${esc(P.mode === 'text' ? P.text : '')}">
    <div class="hscroll" id="presets">
      ${PRESETS.map((p, i) => `<button class="chip" data-i="${i}">${p.label}</button>`).join('')}
      <button class="chip" id="fontChip"></button>
      <button class="chip" id="imgChip">${I('image')} Картинка</button>
    </div>
    <div class="hscroll" id="styles">${STYLES.map(s => `<button class="chip st" data-s="${s.id}">${s.name}</button>`).join('')}</div>
    <input type="file" id="file" accept="image/*" hidden>
  </div>
  <div class="stage">
    <canvas id="c3d"></canvas>
    <div class="pcbadge" id="pc"><b>—</b><span>тень совпадает</span></div>
    <div class="busy" id="busy"><i></i><span id="busyL">растёт…</span></div>
    <button class="miniwall" id="wallBox" aria-label="Тень на стене"><canvas id="cwall"></canvas><span>тень</span></button>
    <div class="ov">
      <div class="ovr">${I('angle')}<span>Угол</span><input type="range" id="alpha" min="-60" max="60" step="1" value="${P.alpha}"><b id="aV"></b></div>
      <div class="ovr">${I('height')}<span>Высота</span><input type="range" id="beta" min="0" max="25" step="1" value="${P.beta}"><b id="bV"></b></div>
      <div class="ovr">${I('rotate')}<span>Поворот</span><input type="range" id="rot" min="-90" max="90" step="1" value="0"><b id="rV">0°</b></div>
      <div class="ovr">${I('leaf')}<span id="lushL">Пышность</span><input type="range" id="lush" min="0" max="1" step="0.05" value="${P.lush}"><b id="lV"></b></div>
    </div>
  </div>
  <div class="bottom st-bot">
    <button class="btn line" id="sch">${I('scheme')} Схема</button>
    <button class="btn line" id="png">${I('image')} Тень</button>
    <button class="btn" id="stl">${I('download')} STL</button>
  </div>`;
  wireBack(el);
  const viewer = new Viewer3D($('#c3d', el)); viewer.setTheme(isDark()); viewer.offsetY = 0.17; viewer.distK = 2.7; viewer.resize();
  let alive = true, running = false, queued = false, tmr = null, curAng = 0, growRaf = 0, growing = false, shownKey = null, bigWall = false;
  leaveHook = () => { alive = false; clearTimeout(tmr); cancelAnimationFrame(growRaf); if (last) { try { last.snap = viewer.snapshot(); } catch (e) { /* */ } } viewer.dispose(); };
  const shapeKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.style, P.seed, P.marks]);

  // ── подписи и состояние кнопок
  const sync = () => {
    $$('#presets .chip[data-i]', el).forEach(c => c.classList.toggle('on', P.mode === 'text' && PRESETS[c.dataset.i].text === P.text));
    $$('#styles .chip', el).forEach(c => c.classList.toggle('on', c.dataset.s === P.style));
    $('#fontChip', el).innerHTML = `Шрифт: <b style="font-family:'${P.font}'">${FONT_SHORT[P.font] || P.font}</b>`;
    $('#imgChip', el).classList.toggle('on', P.mode === 'image');
    $('#aV', el).textContent = P.alpha + '°'; $('#bV', el).textContent = P.beta + '°';
    $('#lV', el).textContent = Math.round(P.lush * 100) + '%';
    $('#lushL', el).textContent = isCarve(P.style) ? 'Узор' : 'Пышность';
  };
  // ── пересчёт: дебаунс + очередь (считается всегда последнее состояние)
  const schedule = (ms = 250) => { clearTimeout(tmr); tmr = setTimeout(run, ms); };
  const run = async () => {
    if (!alive) return;
    if (running) { queued = true; return; }
    if (P.mode === 'text' && !(P.text || '').trim()) return;
    running = true; $('#busy', el).classList.add('on');
    const key = shapeKey(), animate = key !== shownKey;
    try {
      const res = await compute((p, l) => { if (alive) $('#busyL', el).textContent = l; });
      if (!alive) return;
      show(res, animate); shownKey = key;
    } catch (err) { if (alive) toast('Не получилось: ' + (err.message || err), 3500); }
    running = false; if (alive) $('#busy', el).classList.remove('on');
    if (queued && alive) { queued = false; run(); }
  };
  // ── тень на стене (тот же растеризатор, что и проверка)
  const drawShadow = (img, iou) => {
    if (!last || !alive) return;
    const d = last.d;
    drawWall($('#cwall', el), { img, dark: curAng === 0 ? d.dark : null, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, err: d.err, errVC: d.errVC, errSub: d.sub, showErr: bigWall && curAng === 0 });
    const v = Math.round(iou * 100), b = $('#pc b', el);
    b.textContent = v + '%'; $('#pc', el).className = 'pcbadge ' + (iou >= 0.9 ? 'ok' : iou >= 0.75 ? 'wn' : 'bd');
  };
  let shBusy = false, shPending = null;
  if (!shWorker) shWorker = new Worker(new URL('./engine/shadow.worker.js', import.meta.url), { type: 'module' });
  const reqShadow = (deg) => {
    if (!last) return;
    if (deg === 0) { shPending = null; drawShadow(last.d.shadow, last.d.metrics.iou); return; }
    if (shBusy) { shPending = deg; return; }
    shBusy = true; shWorker.postMessage({ type: 'angle', ang: deg * Math.PI / 180 });
  };
  shWorker.onmessage = (e) => { shBusy = false; if (alive && curAng !== 0) drawShadow(e.data.img, e.data.iou); if (shPending !== null) { const a = shPending; shPending = null; reqShadow(a); } };
  const show = (res, animate) => {
    const d = res.d;
    cancelAnimationFrame(growRaf);
    if (animate && curAng !== 0) { curAng = 0; const r = $('#rot', el); r.value = 0; r.dispatchEvent(new Event('fill')); r.style.setProperty('--p', '50%'); $('#rV', el).textContent = '0°'; }
    viewer.setModel(d, !animate && !!shownKey);
    viewer.setRotation(curAng * Math.PI / 180);
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx ? d.idx.slice() : null }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mode: d.carve ? 'carve' : 'mask', mask: d.mask.slice(), region: d.region ? d.region.slice() : null, rowLimit: d.rowLimit, R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    const wallBox = $('#wallBox', el);
    if (animate && d.birth) {
      // рост: ствол → ветки к буквам → крона → лепестки; тень проявляется в конце
      growing = true; viewer.setGrow(0); wallBox.style.opacity = 0.25;
      const t0 = performance.now(), dur = 2600;
      const stepA = (now) => {
        if (!alive) return; const t = Math.min(1, (now - t0) / dur);
        viewer.setGrow(t < 1 ? t * t * (3 - 2 * t) * 1.001 : 1.01);
        if (t < 1) growRaf = requestAnimationFrame(stepA); else { growing = false; wallBox.style.opacity = 1; }
      };
      growRaf = requestAnimationFrame(stepA);
    } else { viewer.setGrow(1.01); wallBox.style.opacity = 1; }
    reqShadow(curAng);
    setTimeout(() => {
      if (!alive) return;
      try {
        const c = $('#cwall', el), t = document.createElement('canvas'); t.width = 240; t.height = Math.round(240 * c.height / c.width); t.getContext('2d').drawImage(c, 0, 0, t.width, t.height);
        res.shadowPng = c.toDataURL('image/png');
        saveProject({ ...res.P }, t.toDataURL('image/jpeg', 0.72), { iou: d.metrics.iou });
      } catch (e) { /* */ }
    }, 120);
  };
  // ── ввод
  $('#text', el).oninput = (e) => { set({ text: e.target.value, mode: 'text' }); sync(); schedule(450); };
  $$('#presets .chip[data-i]', el).forEach(c => c.onclick = () => { const t = PRESETS[c.dataset.i].text; set({ text: t, mode: 'text', font: P.font === 'Montserrat' ? 'Amiri' : P.font }); $('#text', el).value = t; sync(); schedule(0); });
  $('#fontChip', el).onclick = () => { const i = FONTS.findIndex(f => f.id === P.font); set({ font: FONTS[(i + 1) % FONTS.length].id, mode: 'text' }); sync(); schedule(150); };
  $('#imgChip', el).onclick = () => $('#file', el).click();
  $('#file', el).onchange = async (e) => { const f = e.target.files[0]; if (!f) return; set({ image: await shrinkImage(f), mode: 'image' }); $('#text', el).value = ''; sync(); schedule(0); };
  $$('#styles .chip', el).forEach(c => c.onclick = () => { set({ style: c.dataset.s }); sync(); schedule(0); });
  const live = (id, key, conv = (v) => v) => rng($('#' + id, el)).addEventListener('input', (e) => { set({ [key]: conv(+e.target.value) }); sync(); schedule(280); });
  live('alpha', 'alpha'); live('beta', 'beta'); live('lush', 'lush');
  rng($('#rot', el)).addEventListener('input', (e) => {
    let a = +e.target.value; if (Math.abs(a) <= 3) a = 0;
    curAng = a; $('#rV', el).textContent = a + '°'; viewer.setRotation(a * Math.PI / 180); reqShadow(a);
  });
  $('#wallBox', el).onclick = () => { bigWall = !bigWall; $('#wallBox', el).classList.toggle('big', bigWall); setTimeout(() => reqShadow(curAng), 30); };
  $('#gear', el).onclick = () => openSettings(() => { sync(); schedule(0); });
  $('#sch', el).onclick = openScheme;
  $('#png', el).onclick = async () => {
    if (!last) return;
    try { const png = dataUrlToBytes($('#cwall', el).toDataURL('image/png')); await shareFiles([{ name: baseName() + '_ten.png', data: png, mime: 'image/png' }], `Тень Имени: «${projTitle(P)}»`); }
    catch (e) { if (!/cancel/i.test(String(e.message || e))) toast('Не удалось: ' + (e.message || e)); }
  };
  $('#stl', el).onclick = () => { if (last) go('export', { mode: 'one' }); };
  sync();
  if (last && lastKey === keyOf()) { shownKey = shapeKey(); show(last, false); } else schedule(0);
  document.fonts.ready.then(() => { if (alive && !last) schedule(0); });
}

function openSettings(onChange) {
  const g = geometry(P, 3);
  const m = modal(`<h2>Настройки</h2>${divider()}
    <div class="sl"><div class="row"><span>Размер объекта</span><b id="sV">${P.sizeCm} см</b></div><input type="range" id="sz" min="10" max="30" step="1" value="${P.sizeCm}"></div>
    <div class="sl"><div class="row"><span>Лампа — стена</span><b id="dV">${P.Dcm} см</b></div><input type="range" id="dd" min="50" max="200" step="5" value="${P.Dcm}"></div>
    <div class="sl"><div class="row"><span>Объект от стены</span><b id="pV">${Math.round(g.objToWall / 10)} см</b></div><input type="range" id="pp" min="0" max="1" step="0.05" value="${1 - P.pos}"></div>
    <div class="label">Лампа</div>
    <div class="menu"><div class="seg"><button data-l="point" class="${P.lamp === 'point' ? 'on' : ''}">Точечная — чёткая</button><button data-l="soft" class="${P.lamp === 'soft' ? 'on' : ''}">Обычная — мягкая</button></div></div>
    <label class="hint" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="mk" ${P.marks !== 'remove' ? 'checked' : ''}> Точки и огласовки — на тонких ножках</label>
    ${P.mode === 'image' ? `<div class="sl"><div class="row"><span>Порог чёрного</span><b id="tV">${P.imgThreshold}</b></div><input type="range" id="thr" min="20" max="235" step="1" value="${P.imgThreshold}"></div>
    <label class="hint" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="inv" ${P.imgInvert ? 'checked' : ''}> Тень — светлые места картинки</label>` : ''}
    <button class="btn ghost" id="seed" style="width:100%;margin-top:14px">Другой вариант формы (№ ${P.seed})</button>
    <button class="btn" id="mc" style="width:100%;margin-top:10px">Готово</button>`);
  let dirty = false;
  const upd = (patch) => { set(patch); dirty = true; };
  const bind = (id, fn) => { const r = $('#' + id, m); if (!r) return; rng(r).addEventListener('input', () => fn(+r.value)); };
  bind('sz', v => { upd({ sizeCm: v }); $('#sV', m).textContent = v + ' см'; });
  bind('dd', v => { upd({ Dcm: v }); $('#dV', m).textContent = v + ' см'; $('#pV', m).textContent = Math.round(geometry(P, 3).objToWall / 10) + ' см'; });
  bind('pp', v => { upd({ pos: Math.round((1 - v) * 20) / 20 }); $('#pV', m).textContent = Math.round(geometry(P, 3).objToWall / 10) + ' см'; });
  bind('thr', v => { upd({ imgThreshold: v }); $('#tV', m).textContent = v; });
  $$('[data-l]', m).forEach(b => b.onclick = () => { upd({ lamp: b.dataset.l }); $$('[data-l]', m).forEach(x => x.classList.toggle('on', x === b)); });
  $('#mk', m).onchange = (e) => upd({ marks: e.target.checked ? 'rods' : 'remove' });
  $('#inv', m)?.addEventListener('change', (e) => upd({ imgInvert: e.target.checked }));
  $('#seed', m).onclick = () => { upd({ seed: (P.seed * 7 + 3) % 9973 }); $('#seed', m).textContent = `Другой вариант формы (№ ${P.seed})`; };
  $('#mc', m).onclick = () => { closeModal(); if (dirty) onChange(); };
  m.addEventListener('click', (e) => { if (e.target === m && dirty) onChange(); });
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
    <div class="bottom"><button class="btn moss" id="save">${I('download')} Сохранить в Загрузки</button><button class="btn line" id="share" style="flex:.7;justify-content:center">${I('share')} Поделиться</button></div>
    ${orderEnabled() ? `<div class="bottom" style="padding-top:0"><button class="btn ghost serif" id="order">Заказать готовую скульптуру</button></div>` : ''}`;
    wireBack(el);
    $$('.opt', el).forEach(b => b.onclick = () => { mode = b.dataset.m; draw(); });
    $$('.beds button', el).forEach(b => b.onclick = () => { bed = +b.dataset.b; ls.set(LS.bed, bed); draw(); });
    $('#save', el).onclick = () => doSave(mode);
    $('#share', el).onclick = () => doShare(mode);
    $('#order', el)?.addEventListener('click', () => openOrder({
      word: projTitle(last.P), shapeName: styleName(last.P.style), angle: last.P.alpha, elevation: last.P.beta,
      match: Math.round(last.d.metrics.iou * 100) + '%', getStl: () => filesFor('one')[0].data,
    }, { modal, closeModal, toast }));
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
