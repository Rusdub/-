import '@fontsource/cormorant-garamond/500.css';
import '@fontsource/cormorant-garamond/600.css';
import './style.css';
import { previewMask, buildInk, FONTS, isArabic, geometry } from './mask.js';
import { drawWall } from './wall.js';
import { STYLES, I, KNOT, CORNER, divider } from './icons.js';
import { evolve } from './engine/evolve.js';
import { FAMILY } from './engine/family.js';
import { Stage3D } from './stage3d.js';
import { soupArea } from './stl.js';
import { buildExport, soupOf, nozzleChanges } from './export3d.js';
import { SPOOLS, cleanSlots, spoolName, spoolHex, choose, paintParts } from './colors.js';
import { soupVolume } from './engine/parts.js';
import { schemeSvg } from './scheme.js';
import { saveToDownloads, shareFiles, dataUrlToBytes, isNative } from './native.js';
import { listProjects, saveProject, deleteProject, loadCurrent, saveCurrent } from './storage.js';
import { App } from '@capacitor/app';
import { orderEnabled, openOrder } from './order.js';
import { meaning, about, COMMON } from './meaning.js';
import { FRAMES, speciesOf, tale, topicAt } from './engine/plots.js';
import { SHAPES, shapeOf, outlineOf } from './engine/plate.js';
import { lowGrid, shadeOf } from './engine/around.js';
import { feetOf } from './engine/feet.js';
import { BATTERY } from './engine/battery.js';
import { dress, wish, boxOf, boardSlots } from './dio.js';

const VERSION = '4.0.0';
/* Дерево, фигуры и фонарь — одна вещь на одном столе: расстояние от света до стены задаёт сам стол принтера */
const DEFAULTS = {
  v: 5, mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  kind: 'auto', style: 'sakura', lush: 0.65, sizeCm: 18, seed: 7,
  alpha: 0, pos: 0.4, lamp: 'soft', marks: 'rods', wordX: 0, bright: 1, trunkCm: 9.2, lampH: 8.8, dio: null, lseed: 1, shape: 'auto', plate: 'oval', about: '',
};
/** проекты до 4.0: лампа стояла отдельно, за 70 см. Слово и вид остаются, расстановка — новая */
const adopt = (p, saved) => {
  const q = { ...DEFAULTS, ...(p || {}) }; if (p && (p.v || 0) < 5) Object.assign(q, { v: 5, alpha: 0, pos: 0.4, trunkCm: 9.2, lampH: 8.8, sizeCm: 18, wordX: 0, dio: null, kind: saved || p.style !== 'tree' ? p.style : 'auto' });
  if (!STYLES.some(s => s.id === q.kind)) { q.kind = 'auto'; q.genes = null; } if (q.kind !== 'auto') q.style = q.kind; return q;
};
const PRESETS = [
  { label: 'Аллах', text: 'الله' }, { label: 'Бисмиллях', text: 'بسم الله' },
  { label: 'Мухаммад', text: 'محمد' }, { label: 'Марьям', text: 'مريم' },
];
const BEDS = [180, 220, 256, 300];
const LS = { onb: 'tenimeni.onboarded', theme: 'tenimeni.theme', bed: 'tenimeni.bed', spools: 'tenimeni.spools' };
const ls = { get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* */ } } };

let P = adopt(loadCurrent());
let bed = +ls.get(LS.bed, 256) || 256;
let spools = cleanSlots((() => { try { return JSON.parse(ls.get(LS.spools, 'null')); } catch (e) { return null; } })());   // катушки в четырёх соплах принтера
const app = document.getElementById('app');
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const set = (patch) => { Object.assign(P, patch); saveCurrent(P); };
const styleName = (id) => (STYLES.find(s => s.id === id) || { name: 'Дерево' }).name;
const cmOf = (mm) => Math.round(mm / 10), sm = (v) => (+v).toFixed(1).replace('.', ',') + ' см', lim = (v, a, b) => Math.max(a, Math.min(b, v));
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
function go(name, opts = {}) {
  if (leaveHook) { leaveHook(); leaveHook = null; }
  closeModal(true);
  route = name;
  const el = document.createElement('div'); el.className = 'screen';
  app.replaceChildren(el);
  ({ onboarding, home, studio })[name](el, opts);
}
function back() {
  if (closeModal()) return true;
  if (route === 'onboarding' || route === 'home') return false;
  if (app.firstElementChild?.__closePanel?.()) return true;                 // открытая панель закрывается первой
  go('home'); return true;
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
      <p>Напишите слово — из искр вырастут дерево, фигуры по его смыслу и фонарь. Это одна вещь: она печатается за один раз</p>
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
          <div class="meta">${p.params.pinned ? I('pinOn') : ''}${new Date(p.date).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })}<i></i>${styleName(p.params.style)}${p.stats ? `<i></i><span class="pc">${Math.round(p.stats.iou * 100)}%</span>` : ''}</div></div>
          <button class="ib del" data-del="${p.id}" aria-label="Удалить">${I('trash')}</button></div>`).join('')
      : `<div class="empty"><img src="./img/onb1.jpg" alt=""><p>Здесь появятся ваши проекты.<br>Последние 10 сохраняются автоматически.</p></div>`}
    </div>
    <div class="bottom"><button class="btn ghost serif" id="new">${I('plus')} Новый проект</button></div>`;
  $('#new', el).onclick = () => { P = { ...DEFAULTS, genes: null, pinned: false }; saveCurrent(P); go('studio'); };
  $('#menu', el).onclick = openMenu;
  $$('.proj', el).forEach(row => row.onclick = (e) => {
    const del = e.target.closest('[data-del]');
    if (del) { if (confirm('Удалить проект?')) { deleteProject(del.dataset.del); go('home'); } return; }
    const p = list.find(x => x.id === row.dataset.id); if (!p) return;
    P = adopt(p.params, true); saveCurrent(P); go('studio', { keep: true });
  });
}

/* ───────── Студия: ВСЁ В ОДНОМ ОКНЕ ─────────
   3D-сцена во весь экран, поверх — стеклянные панели. Устроено как «Стол» в приложении принтера:
   коснулись модели или лампы — появились ручки (кольцо — поворот, стрелка — высота, сам предмет — по полу);
   пустое место — свободное вращение камеры; два пальца — приблизить, сдвинуть, повернуть вид.
   Слева инструменты (Слово, Форма, Свет, Модель), справа куб видов, внизу Схема / Тень / STL/OBJ/3MF.
   Пока палец ведёт — тень и луч меняются «по физике» от той же геометрии; отпустили — модель пересчитывается. */
const FONT_SHORT = { 'Amiri': 'Amiri', 'Reem Kufi': 'Reem Kufi', 'Noto Naskh Arabic': 'Noto Naskh', 'Montserrat': 'Montserrat' };
const RING = 2 * Math.PI * 27;
let expFmt = '3mf', expSplit = true;
function studio(el, opts = {}) {
  el.classList.add('studio');
  el.innerHTML = `
  <div class="view3d" id="cw"><canvas id="c3d"></canvas></div>
  <div class="vign"></div><div class="labels3" id="labels"></div>
  <div class="s-top"><button class="gb" data-back aria-label="Проекты">${I('back')}</button>
    <button class="s-word" id="wordBtn"><span dir="auto" id="wordT"></span><small id="subT"></small></button>
    <button class="gb" id="gear" aria-label="Меню">${I('more')}</button></div>
  <div class="gauge" id="pc"><svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="27"/><circle class="v" cx="32" cy="32" r="27" stroke-dasharray="0 ${RING}"/></svg><b>—</b><span>тень</span></div>
  <div class="busy" id="busy"><i></i><span id="busyL">растёт…</span></div>
  <div class="rail" id="rail">
    ${[['word', 'pen', 'Слово'], ['dio', 'mini', 'Сюжет'], ['shape', 'treeL', 'Форма'], ['color', 'palette', 'Цвет'], ['light', 'sun', 'Свет'], ['model', 'cube', 'Размер']].map(([t, i, n]) => `<button data-t="${t}">${I(i)}<span>${n}</span></button>`).join('')}
  </div>
  <div class="views" id="views">
    <div class="vcube" aria-label="Куб видов"><div class="vc" id="vc">${[['front', 'Тень'], ['back', 'Сзади'], ['right', 'Справа'], ['left', 'Слева'], ['top', 'Сверху']].map(([v, n]) => `<button class="f-${v}" data-v="${v}">${n}</button>`).join('')}</div></div>
    <button class="gb" id="vHome" aria-label="Вся сцена">${I('home')}</button>
    <button class="gb" id="fp" aria-label="Глазами человека">${I('eye')}</button>
    <button class="gb" id="vLamp" aria-label="Глазами лампы">${I('lantern')}</button>
    <button class="gb" id="pin" aria-label="Закрепить модель"></button>
    <button class="gb" id="dice" aria-label="Вырастить новую">${I('rotate')}</button>
    <button class="gb cu" id="show" aria-label="Показ">${I('play')}</button>
  </div>
  <div class="layers" id="layers"><b id="lyT"></b><div class="lyw"><input type="range" id="ly" min="1" max="100" value="100"></div><small id="lyS"></small></div>
  <div class="ghud" id="hud"></div>
  <div class="gro" id="gro"><b></b><i><u></u></i><small></small></div>
  <div class="dock"><div class="panel" id="panel"></div>
    <div class="s-bot">
      <button class="btn line" data-t="scheme">${I('scheme')} Схема</button>
      <button class="btn line" data-t="shadow">${I('image')} Тень</button>
      <button class="btn" data-t="print" id="stl">${I('download')} STL/OBJ/3MF</button>
    </div></div>
  <input type="file" id="file" accept="image/*" hidden>
  <div class="gtip" id="tip">
    <div><b>Пустое место</b> — вращать сцену · <b>два пальца</b> — ближе, дальше, сдвинуть</div>
    <div><b>Пока растёт</b> — коснитесь, чтобы не ждать</div>
    <div><b>Коснитесь дерева или фонаря</b> — появятся ручки: стрелка — выше или ниже, сам предмет — двигать</div>
    <div><b>Удержать фонарь</b> и вести — яркость</div>
    <div><b>Куб справа</b> — виды: тень, сверху, сбоку, сзади</div>
    <small>коснитесь, чтобы начать</small>
  </div>`;
  wireBack(el);
  const stage = new Stage3D($('#c3d', el)), cw = $('#cw', el), panel = $('#panel', el);
  window.__stage = stage; window.__comp = () => dio;   // для автотестов
  stage.setBright(P.bright || 1);
  let alive = true, running = false, queued = false, tmr = null, shownKey = null, hudT = null, tool = null, showErr = false, cine = 0, si = null;
  const pose = { ang: 0, dx: 0, dz: 0, scale: 1 };
  let lampOverride = null, curImg = null, curDark = null;
  leaveHook = () => { alive = false; dioW?.terminate(); cine++; growNo++; clearTimeout(tmr); stage.dispose(); };
  const shapeKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.style, P.seed, P.genes, P.marks]);
  const bornKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.kind === 'auto' ? 'auto' : P.style, P.marks]);
  let bred = P.pinned || opts.keep && (P.genes || !evolves(P.style)) ? bornKey() : null, gone = null;    // каждый запуск — новая модель; закреплённая и открытая из проектов остаются
  const pinUi = () => { const b = $('#pin', el); b.classList.toggle('on', !!P.pinned); b.innerHTML = I(P.pinned ? 'pinOn' : 'pin'); };
  const hud = (text, ms = 1100) => { const h = $('#hud', el); h.textContent = text; h.classList.add('on'); clearTimeout(hudT); hudT = setTimeout(() => h.classList.remove('on'), ms); };
  if (ls.get('tenimeni.tip2')) $('#tip', el).remove(); else $('#tip', el).onclick = (e) => { ls.set('tenimeni.tip2', '1'); e.currentTarget.remove(); };

  const sync = () => {
    $('#wordT', el).textContent = P.mode === 'image' ? 'Свой рисунок' : (P.text || '').trim() || 'Слово';
    $('#wordT', el).style.fontFamily = `'${P.font}', var(--serif)`; $('#subT', el).textContent = styleName(P.style);
  };
  stage.setLampType(P.lamp);

  // ── кадр сцены: куб видов поворачивается вместе с камерой, подписи размеров стоят на своих местах
  const vc = $('#vc', el), labels = $('#labels', el);
  stage.onFrame = () => {
    const c = stage.cam; vc.style.transform = stage.fp ? '' : `rotateX(${(c.pol * 180 / Math.PI - 90).toFixed(1)}deg) rotateY(${(-c.az * 180 / Math.PI).toFixed(1)}deg)`;
    if (!stage.dimsOn) { if (labels.childElementCount) labels.replaceChildren(); return; }
    const d = stage.updateDims(); while (labels.childElementCount < d.length) labels.appendChild(document.createElement('span'));
    d.forEach((q, i) => { const s = stage.toScreen(q.p), n = labels.children[i]; if (n.textContent !== q.t) n.textContent = q.t; n.style.transform = `translate(${s.x.toFixed(1)}px,${s.y.toFixed(1)}px) translate(-50%,-50%)`; n.style.opacity = s.on ? 1 : 0; });
  };

  // ── пересчёт модели (дебаунс + очередь: считается последнее состояние)
  const schedule = (ms = 220) => { clearTimeout(tmr); tmr = setTimeout(run, ms); };
  const run = async () => {
    if (!alive) return;
    if (running) { queued = true; if (bornKey() !== breeding) evoRun++; return; }
    if (P.mode === 'text' && !(P.text || '').trim()) return;
    if (dragging()) { schedule(200); return; }     // не выдёргиваем модель из-под пальца
    running = true; $('#busy', el).classList.add('on');
    const say = (l) => { if (alive) $('#busyL', el).textContent = l; };
    if (bred !== bornKey()) {                    // новое слово, форма или запуск — рождается новое поколение
      const bk = breeding = bornKey(), my = ++evoRun; if (P.pinned) { set({ pinned: false }); pinUi(); }
      freshDio(); set({ tone: Math.floor(Math.random() * 1e6) });      // среди одинаково подходящих раскрасок выбирает случай
      if (P.kind === 'auto') { const L = speciesOf(topicsOf()).filter((s, i, a) => a.length < 2 || s !== P.style); set({ style: L[Math.floor(Math.random() * L.length)] || P.style }); sync(); }
      let ink = null; try { ink = await buildInk(P, bed); } catch (e) { /* ниже скажет сам расчёт */ } if (!alive) return; if (ink) seedWord(ink);
      if (!evolves(P.style)) { set({ seed: 1 + Math.floor(Math.random() * 99990), genes: null }); bred = bk; }
      else try {
        let first = true;
        await breed(my, () => alive && my === evoRun, say, async (best, res, gen) => {
          await calm(); if (!alive || my !== evoRun) return;
          set({ genes: best.genes, seed: best.seed }); res.P = { ...P }; last = res; lastKey = keyOf(); bred = bk; show(res, first ? 'born' : 'better'); shownKey = shapeKey(); first = false; growAround(); if (tool === 'shape') drawPanel();
        });
      } catch (err) { if (alive) toast('Не получилось: ' + (err.message || err), 3500); }
      breeding = null; if (alive && my === evoRun) saveShot(last);
      if (evolves(P.style) || my !== evoRun) { running = false; if (!alive) return; $('#busy', el).classList.remove('on'); if (queued) { queued = false; run(); } return; }
    }
    const key = shapeKey(), animate = key !== shownKey;
    try {
      const res = await compute(say);
      if (!alive) return;
      while (dragging()) { await rest(80); if (!alive) return; }
      show(res, animate ? 'born' : ''); shownKey = key; growAround();
    } catch (err) { if (alive) toast('Не получилось: ' + (err.message || err), 3500); }
    running = false; if (alive) $('#busy', el).classList.remove('on');
    if (queued && alive) { queued = false; run(); }
  };
  // ── закрепить / ещё одну / вернуть прошлую
  const another = () => { gone = last ? { genes: P.genes, seed: P.seed, tone: P.tone, pinned: P.pinned, plate: P.plate, lseed: P.lseed, dio: P.dio } : null; set({ pinned: false, lseed: rnd() }); newPlate(); pinUi(); bred = null; schedule(0); };
  $('#pin', el).onclick = () => { if (!last) return; set({ pinned: !P.pinned }); if (P.pinned) { evoRun++; saveShot(last); } pinUi(); toast(P.pinned ? 'Модель закреплена — она не изменится при перезапуске' : 'Откреплено: при следующем запуске вырастет новая', 2600); if (tool === 'shape') drawPanel(); };
  $('#dice', el).onclick = () => { if (P.pinned && !confirm('Модель закреплена. Вырастить новую? Закреплённая останется в проектах.')) return; another(); };
  pinUi();

  // ── тень: при «родной» позе — готовая двухслойная тень из расчёта, иначе — растр в потоке теней
  const home = () => !pose.ang && !pose.dx && !pose.dz && !lampOverride;
  const paint = (img, dark, iou) => {
    if (!last || !alive) return;
    curImg = img; curDark = dark; const d = last.d;
    stage.setShadow(img, dark, d.blurPx, showErr && home() ? { err: d.err, VC: d.errVC, sub: d.sub } : null);
    const v = Math.round(iou * 100), g = $('#pc', el);
    $('b', g).textContent = v + '%'; g.className = 'gauge ' + (iou >= 0.9 ? 'ok' : iou >= 0.75 ? 'wn' : 'bd');
    $('.v', g).setAttribute('stroke-dasharray', `${iou * RING} ${RING}`);
    if (tool === 'shadow') { const b = $('#swPc', panel); if (b) b.textContent = v + '%'; }
  };
  const repaint = () => { if (curImg && last) paint(curImg, curDark, home() ? last.d.metrics.iou : lastIou); };
  let shBusy = false, shPending = false, lastIou = 0;
  if (!shWorker) shWorker = new Worker(new URL('./engine/shadow.worker.js', import.meta.url), { type: 'module' });
  const reqShadow = () => {
    if (!last) return;
    reqShade(); if (home()) { shPending = false; paint(last.d.shadow, last.d.dark || null, last.d.metrics.iou); return; }
    if (shBusy) { shPending = true; return; }
    shBusy = true;
    shWorker.postMessage({ type: 'pose', ang: pose.ang, dx: pose.dx, dz: pose.dz, lamp: lampOverride });
  };
  shWorker.onmessage = (e) => { shBusy = false; if (alive && !home()) { lastIou = e.data.iou; paint(e.data.img, null, e.data.iou); } if (shPending) { shPending = false; reqShadow(); } };
  // ── одна композиция: растение, земля, фигуры по смыслу слова и фонарь на камне с батарейкой. Растёт своим потоком, как только готово растение
  let dioW = null, dio = null, cards = [], treeNo = 0, said = null, shT = 0; const grown = new Map(), rnd = (n = 99990) => 1 + Math.floor(Math.random() * n);
  const D = () => ({ on: true, seed: 1, turn: 0, topic: null, ...(P.dio || {}) }), sense = () => P.mode === 'text' ? meaning(P.text) : { text: 'У картинки сюжет выберите сами', topics: [], known: false };
  const aboutNow = () => P.aboutFor === wordId() ? P.about || '' : '';         // смысл, который человек написал сам, относится только к этому слову
  const topicsOf = () => { const q = D(), own = about(aboutNow()), t = q.topic ? [q.topic] : own.length ? own : sense().topics; return t.length ? t : COMMON; };
  const wordId = () => JSON.stringify([P.mode, P.text, P.image && P.image.length]), landNow = () => FRAMES[topicAt(topicsOf(), D().turn)].land; let dioWord = (P.pinned || opts.keep) && P.dio?.seed ? wordId() : null;
  const freshDio = () => { if (dioWord === wordId()) return; dioWord = wordId(); set({ dio: { ...D(), seed: rnd(), turn: rnd(12), topic: null }, lseed: rnd() }); newPlate(); cards = []; };
  const newPlate = () => { if (P.shape === 'auto') set({ plate: shapeOf('auto', rnd()) }); };      // форму платформы выбирает случай, пока её не выбрал человек
  const keyDio = (q, on = true) => JSON.stringify([treeNo, on ? topicsOf() : 0, on ? q.seed : 0, on ? q.turn : 0, P.lseed]), three = (q) => [0, 1, 2].map(i => ({ seed: q.seed + i, turn: q.turn + i })), isOn = (c) => { const q = D(); return q.on && c.seed === q.seed && c.turn === q.turn; };
  const dressDio = () => { if (!dio) return; dio.look = { parts: dress(dio.parts, spools, dio.info.land, lookOf(last).pal.slot.tip) }; stage.setDio(dio.look.parts, !!last.d.sc); };
  /** платформа стоит с первой секунды — ещё до растения и сюжета */
  const board = (g) => { const b = boardSlots(spools, landNow()); stage.setBoard(outlineOf(P.plate, g), spoolHex(spools[b.top]), spoolHex(spools[b.base])); };
  const place = () => {
    const q = D(), g = grown.get(keyDio(q, q.on)); if (!g || g === dio) return;
    if (g.fail) { toast('Сюжет не сложился — нажмите «Другие»', 4000); return; }
    const had = !!dio && dio.shown; dio = g; dressDio(); si = whole().si; stage.growDio(had ? 1500 : 2600); reqShade(); g.shown = true;
    if (q.on && said !== dioWord && sense().known) { said = dioWord; if (tool !== 'dio') toast(`${sense().text}: ${tale(g.info).join(', ')}. Другие — кнопка «Сюжет»`, 4600); }
  };
  const figsOf = () => dio.parts.filter(p => p.fig >= 0).map(p => p.soup);
  const reqShade = () => { if (!dio) return; clearTimeout(shT); const L = stage.lampPos; if (!lampOverride) { if (stage.shade !== dio.shade) stage.setDioShade(dio.shade); return; } shT = setTimeout(() => { if (alive && dio) stage.setDioShade(shadeOf(figsOf(), { x: L.x, y: L.y, z: L.z }, 0, 0, 3)); }, 120); };
  const growAround = (all = tool === 'dio') => {
    if (!alive || !last) return; const q = D(), d = last.d, pi = d.pedInfo, L = d.lamp, g = last.g, jobs = [], pure = !q.topic && !aboutNow() && !!sense().pure, holy = ['mercy', 'faith', 'kaaba', 'quran', 'moon'].includes(topicsOf()[0]), lamp = { seed: P.lseed || 1, finial: holy ? P.lseed % 2 ? 'moon' : 'star' : 'ball' };
    if (!cards.length) cards = three(q);
    const add = (c, on = true) => { const key = keyDio(c, on); if (!grown.has(key) && !jobs.some(j => j.key === key)) jobs.push({ key, topics: on ? topicsOf() : [], seed: c.seed, turn: c.turn, pure, lamp }); }; add(q, q.on);
    if (all) cards.forEach(c => add(c)); place(); if (!jobs.length) return;
    if (!last.ctx) {
      const S = lookOf(last).parts.map(soupOf), b = boxOf(S);
      last.ctx = { g, side: L.Lx >= pi.cx ? 1 : -1, shape: last.P.plate, soil: pi.soil || feetOf([d.ped], g.lift + 8), L: { x: L.Lx, y: L.Ly, z: L.D }, Wb: L.Wb, Hw: g.wordH, bed, low: lowGrid(S, b.cx - 150, b.cx + 150, 0, bed) };
    }
    dioW?.terminate(); const w = dioW = new Worker(new URL('./engine/diorama.worker.js', import.meta.url), { type: 'module' });
    w.onmessage = ({ data: m }) => {
      if (!alive || w !== dioW) return;
      if (m.type === 'end' || m.type === 'error') { w.terminate(); dioW = null; if (m.error) toast('Композиция не выросла: ' + m.error, 4000); return; }
      grown.set(m.key, m.type === 'fail' ? { fail: true } : m); place(); if (tool === 'dio' || tool === 'print') drawPanel();
    };
    w.postMessage({ c: last.ctx, jobs });
  };
  /** вся вещь целиком — её и печатаем: растение, земля, фигуры и фонарь */
  const whole = () => {
    const a = lookOf(last), b = dio?.look; if (whole.a !== a || whole.b !== b) { const parts = [...a.parts.filter(p => !(b && last.d.sc && p.role === 'base')), ...(b ? b.parts : [])], box = boxOf(parts.map(soupOf)); Object.assign(whole, { a, b, v: { look: { parts }, box, si: { x: box.x, y: box.y, z: box.z, k: Math.min(1, (bed - 1) / Math.max(box.x, box.z), (bed - 1) / box.y) } } }); }
    return whole.v;
  };
  const cur = () => { const w = whole(), t = last.d.metrics; return { ...w, k: w.si.k, d: { pedInfo: w.box }, m: { ...t, air: (t.air || 0) + (dio?.info.air || 0), over: (t.steep ?? t.over ?? 0) + (dio?.info.over || 0) }, name: baseName(), title: `Тень Имени: ${projTitle(last.P)}` }; };

  // ── рост в реальном времени: слово из искр → стебли → листья → цветы → свет и тень
  let growNo = 0, growing = false, skip = null;
  const gro = (text, k = 0, small = '') => { const g = $('#gro', el); g.classList.toggle('on', !!text); if (!text) return; $('b', g).textContent = text; $('u', g).style.width = Math.round(k * 100) + '%'; $('small', g).textContent = small; };
  const rest = (ms) => new Promise(r => setTimeout(r, ms)), calm = async () => { while (alive && (dragging() || growing)) await rest(80); };
  const seedWord = (m) => {                    // слово видно сразу, пока рождаются первые растения
    const g = m.geom, my = ++growNo, pad = g.wordW * 0.2, px = (g.wordW + 2 * pad) / 100, s = g.s0; growing = false; stage.petals.stop(); stage.light(0.1, 500); stage.wallMat.opacity = 0; stage.fx.u.uShade.value = 0;
    const fresh = !last, t0 = performance.now(), wilt = (now) => { if (!alive || my !== growNo) return; const k = Math.min(1, (now - t0) / 650); stage.setGrow(1 - k); stage.growD.value = 1 - k; if (k < 1) requestAnimationFrame(wilt); else { stage.setDio(null); dio = null; } }; if (!fresh) requestAnimationFrame(wilt);
    stage.setScene({ Lx: g.lampX, Ly: g.lampY, D: g.D, Wb: g.Wb }, { u0: g.wordX - g.wordW / 2 - pad, v1: g.wordH + pad, W: 100, H: Math.ceil((g.wordH + 2 * pad) / px), px }, { cx: g.lampX + (g.wordX - g.lampX) * s, cz: g.D * (1 - s), rx: 40, rz: 40 });
    board(g); if (!tool || tool === 'word' || tool === 'shape') stage.setView('scene', fresh ? 0 : 900); stage.showWord(m); gro('слово ищет свою форму', 0.03);
  };
  const bloom = (res, fast) => {
    const my = ++growNo, q = res.d.metrics, F = q.nBlooms || 0, N = q.nLeaves || 0, dur = fast ? 2000 : 6000; let t0 = performance.now(); growing = true; skip = () => { t0 = -1e9; };
    stage.petals.stop(); stage.light(fast ? 0.3 : 0.1, 400); stage.wallMat.opacity = 0; stage.fx.u.uShade.value = 0; stage.setGrow(0); stage.growPlant(fast);
    const part = (k, a, b) => Math.max(0, Math.min(1, (k - a) / (b - a)));
    const step = (now) => {
      if (!alive || my !== growNo) return; const k = Math.min(1, (now - t0) / dur); stage.sparks.k = k; stage.setGrow(k < 1 ? part(k, 0.2, 1) : 1.01);
      gro(fast ? 'нашлась форма лучше' : k < 0.45 ? 'растут стебли' : k < 0.72 || !F ? 'распускаются листья' : 'раскрываются цветы', k, `${Math.round(k * 100)} %${N ? ` · листьев ${Math.round(N * part(k, 0.3, 0.85))}` : ''}${F ? ` · цветов ${Math.round(F * part(k, 0.68, 1))}` : ''}`);
      if (k < 1) { requestAnimationFrame(step); return; }
      growing = false; skip = null; stage.sparks.out(); gro('загорается свет', 1); reqShadow(); stage.reveal(); stage.light(1, 1100).then(() => { if (my === growNo) { gro(''); if (tool !== 'print') stage.fall(); } });
    };
    requestAnimationFrame(step);
  };
  /** модель на сцену; how: born — рост с нуля, better — отбор нашёл лучше, '' — та же модель с другими настройками */
  const show = (res, how) => {
    const d = res.d, first = !shownKey; pose.dx = 0; pose.dz = 0; pose.scale = 1; lampOverride = null; treeNo++; grown.clear(); if (dio && (how === 'born' || dio.info.shape !== res.P.plate)) { dio = null; stage.setDio(null); }
    stage.setSpools(spools); stage.setModel(d, lookOf(res).parts); stage.setPose(0, 0, 0, 1); board(res.g); si = whole().si;
    if (first && !tool) stage.setView('scene', 600); if (tool === 'print') printView(); else if (tool === 'scheme' && stage.view3) stage.setView('top', 500);
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx ? d.idx.slice() : null }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.sc ? new Float32Array(0) : d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mode: d.carve ? 'carve' : 'mask', mask: d.mask.slice(), region: d.region ? d.region.slice() : null, rowLimit: d.rowLimit, R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    if (how) { bloom(res, how === 'better'); const v = Math.round(d.metrics.iou * 100); $('#pc b', el).textContent = v + '%'; } else { growNo++; growing = false; gro(''); stage.sparks.out(1); stage.light(1, 0); stage.setGrow(1.01); reqShadow(); stage.wallMat.opacity = 1; stage.fx.u.uShade.value = 1; if (tool !== 'print') stage.fall(); }
    if (['scheme', 'print', 'model', 'light', 'color'].includes(tool)) drawPanel();
    setTimeout(() => {
      if (!alive) return;
      try {
        const c = document.createElement('canvas'); drawWall(c, { img: d.shadow, dark: d.dark, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, cssW: 480, cssH: 320 });
        res.shadowPng = c.toDataURL('image/png');
        const t = document.createElement('canvas'); t.width = 240; t.height = 160; t.getContext('2d').drawImage(c, 0, 0, 240, 160);
        res.thumb = t.toDataURL('image/jpeg', 0.72); saveShot(res);
      } catch (e) { /* */ }
    }, 200);
  };

  const saveShot = (res) => { if (res && res.thumb && !breeding) saveProject({ ...res.P, pinned: P.pinned }, res.thumb, { iou: res.d.metrics.iou }); };

  // ── панели инструментов: открываются в этом же окне, сцена остаётся живой
  const sld = (id, name, min, max, step, val, txt) => `<div class="ps"><span>${name}</span><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${val}"><b id="${id}_">${txt}</b></div>`;
  const chk = (id, on, t) => `<label class="pk"><input type="checkbox" id="${id}" ${on ? 'checked' : ''}><span>${t}</span></label>`;
  const bind = (id, fmt, live, done) => { const r = $('#' + id, panel); if (!r) return; rng(r); r.addEventListener('input', () => { $(`#${id}_`, panel).textContent = fmt(+r.value); live(+r.value); }); r.addEventListener('change', () => done?.(+r.value)); };
  const angOfLamp = () => Math.round(Math.atan((stage.lampPos.x - (P.wordX || 0)) / stage.lampPos.z) * 180 / Math.PI);
  const liveLamp = (o) => {            // лампа едет сразу за ползунком, модель перестроится после отпускания
    if (!last) return; const L = stage.lampPos, z = L.z, a = (o.a ?? angOfLamp()) * Math.PI / 180, x = (P.wordX || 0) + Math.tan(a) * z, y = o.y ?? L.y;
    stage.setLamp(x, y, z); stage.setBright(stage.bright); lampOverride = { Lx: x, Ly: y, D: z, Wb: last.d.lamp.Wb }; stage.wake(); reqShadow();
  };
  const PANELS = {
    word: () => `<input class="field sm" id="text" dir="auto" placeholder="Слово или имя" value="${esc(P.mode === 'text' ? P.text : '')}">
      <div class="hscroll" id="presets">${PRESETS.map((p, i) => `<button class="chip ${P.mode === 'text' && p.text === P.text ? 'on' : ''}" data-i="${i}">${p.label}</button>`).join('')}<button class="chip ${P.mode === 'image' ? 'on' : ''}" id="imgChip">${I('image')} Картинка</button></div>
      <div class="hscroll" id="fonts">${FONTS.map(f => `<button class="chip ${f.id === P.font ? 'on' : ''}" data-f="${f.id}" style="font-family:'${f.id}'">${FONT_SHORT[f.id] || f.id}</button>`).join('')}</div>
      ${chk('mk', P.marks !== 'remove', 'Точки и огласовки — на тонких ножках')}
      ${P.mode === 'image' ? sld('thr', 'Порог', 20, 235, 1, P.imgThreshold, P.imgThreshold) + chk('inv', P.imgInvert, 'Тень — светлые места картинки') : ''}`,
    dio: () => {
      const q = D(), m = sense(), miss = dio ? wish(dio.parts, spools) : [], pet = last ? lookOf(last).pal.slot.tip : null;
      return `<p class="hint c mean">${esc(q.topic ? `${m.word ? m.word + ' · с' : 'С'}мысл «${FRAMES[q.topic].title}»` : m.text)}</p>
      <input class="field sm" id="about" placeholder="Смысл своими словами: добрый, любит лошадей" value="${esc(aboutNow())}">
      <div class="minis">${cards.map((c, i) => { const g = grown.get(keyDio(c)); if (g && !g.fail && g.pal !== spools.join()) { g.pic = stage.thumb(dress(g.parts, spools, g.info.land, pet), spools); g.pal = spools.join(); } return `<button data-m="${i}" class="${isOn(c) ? 'on' : ''}">${g ? g.fail ? '<i>не вышел</i>' : `<img src="${g.pic}" alt="">` : '<i class="wait"></i>'}<span>${g && !g.fail ? esc(tale(g.info)[0] || g.info.title) : '…'}</span></button>`; }).join('')}</div>
      <div class="pr d3"><button class="btn moss sm" id="dNew">${I('rotate')} Другие</button><button class="btn ghost sm" id="dOff">${q.on ? 'Без сюжета' : 'С сюжетом'}</button><button class="btn ghost sm" id="lNew">${I('lantern')} Фонарь</button></div>
      <div class="seg3 plates" id="plates">${[['auto', 'Любая'], ...Object.entries(SHAPES)].map(([k, n]) => `<button data-h="${k}" class="${P.shape === k ? 'on' : ''}"><svg viewBox="0 0 20 20" aria-hidden="true">${{ auto: '<path d="M10 3v14M3 10h14"/>', oval: '<ellipse cx="10" cy="10" rx="5.6" ry="8"/>', square: '<rect x="4" y="2.6" width="12" height="14.8" rx="2.4"/>', tri: '<path d="M3.4 3.6h13.2L10 17.2Z" stroke-linejoin="round"/>' }[k]}</svg>${n}</button>`).join('')}</div>
      <div class="hscroll" id="topics"><button class="chip ${q.topic ? '' : 'on'}" data-p="">По смыслу</button>${Object.entries(FRAMES).map(([k, v]) => `<button class="chip ${q.topic === k ? 'on' : ''}" data-p="${k}">${v.title}</button>`).join('')}</div>
      ${miss.length && q.on ? `<p class="hint c">Ещё красивее с катушками: ${miss.join(', ')}</p>` : ''}`;
    },
    shape: () => `<div class="hscroll shapes" id="styles">${STYLES.map(s => `<button class="shp ${s.id === P.kind ? 'on' : ''}" data-s="${s.id}">${s.img ? `<img src="${s.img}" alt="">` : `<i>${I('rotate')}</i>`}<span>${s.name}</span></button>`).join('')}</div>
      ${sld('lu', 'Пышность', 0, 1, 0.05, P.lush, Math.round(P.lush * 100) + ' %')}
      ${last && last.d.metrics.holdN !== undefined ? `<p class="hint c">Выбрано отбором · держит наклон ${last.d.metrics.tip}° · ${last.d.metrics.trunks > 1 ? 'стволов ' + last.d.metrics.trunks : 'один ствол'}${last.d.metrics.nBlooms ? ' · цветов ' + last.d.metrics.nBlooms : ''} · листьев ${last.d.metrics.nLeaves}</p>` : ''}
      <div class="pr"><button class="btn ghost sm" id="seed">${I('rotate')} Вырастить новую</button>${gone ? `<button class="btn ghost sm" id="undo">${I('back')} Вернуть прошлую</button>` : ''}</div>`,
    color: () => slotPick !== null ? pickerHtml() : `<p class="hint c">Какие катушки стоят в принтере? Модель раскрасится сама.</p>
      ${slotsHtml()}${last && lookOf(last).list.length > 1 ? `<div class="hscroll" id="pals">${palsHtml()}</div>` : ''}`,
    light: () => `<div class="seg3" id="lampTypes">${[['point', 'pos', 'Точечный'], ['soft', 'sun', 'Мягкий'], ['spot', 'lamp', 'Направленный']].map(([v, i, n]) => `<button data-l="${v}" class="${P.lamp === v ? 'on' : ''}">${I(i)}${n}</button>`).join('')}</div>
      ${sld('br', 'Яркость', 0.3, 1.8, 0.05, P.bright || 1, Math.round((P.bright || 1) * 100) + ' %')}
      ${sld('lh', 'Высота', 7.2, 13, 0.2, P.lampH, sm(P.lampH))}
      ${sld('al', 'Сбоку', -10, 10, 1, P.alpha, P.alpha + '°')}
      <p class="hint c">До стены ${cmOf(geometry(P, 3, bed).D)} см: фонарь стоит на той же платформе, у другого края.</p>`,
    model: () => `${sld('sz', 'Крона', 10, 24, 0.5, P.sizeCm, Math.round(P.sizeCm / 18 * 100) + ' %')}
      ${sld('tr', 'Низ кроны', 7.4, 15, 0.2, P.trunkCm, sm(P.trunkCm))}
      ${sld('pp', 'К стене', 0, 1, 0.05, P.pos, cmOf(geometry(P, 3, bed).objToWall) + ' см')}
      <div class="pr"><button class="btn ghost sm" id="mNear">${I('eye')} Рассмотреть</button><button class="btn ghost sm" id="mReset">${I('home')} Как было</button></div>`,
    scheme: () => `<p class="hint c">Вид сверху. Платформа ставится краем, где дерево, вплотную к стене, больше ничего мерить не нужно.</p>
      <button class="btn ghost sm" id="sFull">${I('ruler')} Как поставить и куда батарейка</button>`,
    shadow: () => `<div class="sw"><b id="swPc">${$('#pc b', el).textContent}</b><div><span>совпадение тени со словом</span><div class="legend"><span><i style="background:#eb3a2d"></i>лишняя</span><span><i style="background:#3c96e6"></i>не хватает</span></div></div></div>
      <div class="pr"><button class="btn ghost sm ${showErr ? 'on' : ''}" id="svErr">${showErr ? 'Скрыть ошибки' : 'Показать ошибки'}</button><button class="btn sm" id="svShare">${I('share')} Поделиться</button></div>`,
    print: () => {
      if (!last || !si) return '<p class="hint c">Модель ещё считается…</p>';
      if (slotPick !== null) return pickerHtml();
      if (!dio) return '<p class="hint c">Сюжет и фонарь ещё растут…</p>';
      const it = cur(), look = it.look, multi = expSplit && new Set(look.parts.flatMap(p => p.tri ? [p.slot, p.trim] : [p.slot])).size > 1;
      return `<div class="seg3 fmt">${['3mf', 'obj', 'stl'].map(f => `<button data-f="${f}" class="${f === expFmt ? 'on' : ''}">${f.toUpperCase()}</button>`).join('')}</div>
        ${expSplit ? slotsHtml(true) : ''}
        <p class="hint c">Одна вещь целиком: ${sizeStr(it.si)}${it.k < 0.995 ? ` (${Math.round(it.k * 100)} %)` : ''} · <span id="wt">считаю вес…</span>${multi ? ` + башня · смен сопла ≈ ${Math.round(nozzleChanges(look.parts, it.k) / 10) * 10}` : ''}</p>
        ${multi && expFmt === 'stl' && look.parts.some(p => p.tri) ? `<p class="hint c">В STL у тела один цвет: ${last.d.bird ? 'птица' : 'отделка'} останется цвета основы. Для двух цветов — 3MF.</p>` : ''}
        ${multi && expFmt === 'obj' ? '<p class="hint c">Для печати лучше 3MF: у OBJ окрашена только поверхность, и печать идёт примерно вдвое дольше.</p>' : ''}
        <p class="prt ${it.m.air || it.m.over > 3 ? 'wn' : 'ok'}">${printNote(it.m)}</p>
        <p class="hint c">Свет: светодиод 5 мм, белый, 3 В, угол 120°. Гнездо внутри платформы ${BATTERY.w}×${BATTERY.d}×${Math.round(BATTERY.h)} мм — под держатель CR2032 или 2×AAA, к 2×AAA нужен резистор 10–22 Ом.</p>
        <div class="beds">${BEDS.map(b => `<button data-b="${b}" class="${b === bed ? 'on' : ''}">${b} мм</button>`).join('')}</div>
        ${chk('split', expSplit, 'Разделить по цветам')}
        <div class="pr save"><button class="btn moss sm" id="save">${I('download')} Сохранить ${expFmt.toUpperCase()}</button><button class="btn ghost sm" id="share">${I('share')} Поделиться</button></div>
        ${orderEnabled() ? '<button class="btn ghost sm" id="order">Заказать готовую скульптуру</button>' : ''}`;
    },
  };
  // ── катушки в соплах: раскраска подбирается сама, форма и тень от неё не меняются
  let slotPick = null;
  const roleOf = (p, i) => p.tri && p.trim === i ? (last.d.bird ? 'птица' : 'отделка') : p.role === 'sup' ? 'опоры' : p.name.toLowerCase();
  const whoOn = (i) => { if (!last) return ''; const a = [...new Set(whole().look.parts.filter(p => p.slot === i || p.tri && p.trim === i).map(p => p.role === 'sup' ? 'опоры' : roleOf(p, i)))]; return a.length ? a.slice(0, 3).join(', ') + (a.length > 3 ? '…' : '') : 'не нужна'; };
  const slotsHtml = (g) => `<div class="slots">${spools.map((id, i) => `<button data-s="${i}"><i ${id ? `style="background:${spoolHex(id)}"` : 'class="no"'}>${i + 1}</i><span><b><span>${id ? spoolName(id) : 'пусто'}</span>${g ? `<em data-g="${i}"></em>` : ''}</b><small>${id ? whoOn(i) : 'выбрать катушку'}</small></span></button>`).join('')}</div>`;
  const pickerHtml = () => `<p class="hint c">Сопло ${slotPick + 1}: какая катушка стоит?</p>
    <div class="spools">${Object.keys(SPOOLS).map(id => `<button data-c="${id}" class="${spools[slotPick] === id ? 'on' : ''}"><i style="background:${spoolHex(id)}"></i>${spoolName(id)}</button>`).join('')}<button data-c="" class="${spools[slotPick] ? '' : 'on'}"><i class="no"></i>пусто</button></div>`;
  const palsHtml = () => {
    const { list, auto, pal } = lookOf(last), dots = (p) => [...new Set([p.slot.wood, p.slot.leaf, p.slot.tip])].map(k => `<i style="background:${spoolHex(spools[k])}"></i>`).join('');
    return `<button class="chip ${P.pal === pal.id ? '' : 'on'}" data-p="">Авто · ${auto.name}</button>${list.map(p => `<button class="chip ${P.pal === p.id ? 'on' : ''}" data-p="${p.id}">${dots(p)}${p.name}</button>`).join('')}`;
  };
  const recolor = () => { if (!last) return; stage.setSpools(spools); stage.setParts(lookOf(last).parts); stage.setGrow(1.01); dressDio(); stage.growDio(0); if (tool !== 'print') stage.fall(); };
  const wireSlots = () => {
    $$('.slots [data-s]', panel).forEach(b => b.onclick = () => { slotPick = +b.dataset.s; drawPanel(); panel.scrollTop = 0; });
    $$('.spools [data-c]', panel).forEach(b => b.onclick = () => {
      const v = spools.map((id, i) => i === slotPick ? b.dataset.c || null : id); if (!v.some(Boolean)) { toast('Нужна хотя бы одна катушка'); return; }
      spools = v; ls.set(LS.spools, JSON.stringify(v)); slotPick = null; recolor(); drawPanel();
    });
    $$('#pals [data-p]', panel).forEach(b => b.onclick = () => {
      const same = lastKey === keyOf(), x = $('#pals', panel).scrollLeft; set({ pal: b.dataset.p || null });
      if (last) { last.P = { ...last.P, pal: P.pal }; recolor(); saveShot(last); } if (same) lastKey = keyOf();
      drawPanel(); $('#pals', panel).scrollLeft = x;
    });
  };
  const WIRE = {
    color: () => wireSlots(),
    word: () => {
      $('#text', panel).oninput = (e) => { set({ text: e.target.value, mode: 'text' }); sync(); schedule(450); };
      $$('[data-i]', panel).forEach(c => c.onclick = () => { set({ text: PRESETS[c.dataset.i].text, mode: 'text', font: P.font === 'Montserrat' ? 'Amiri' : P.font }); sync(); drawPanel(); schedule(0); });
      $$('[data-f]', panel).forEach(c => c.onclick = () => { set({ font: c.dataset.f }); sync(); drawPanel(); schedule(100); });
      $('#imgChip', panel).onclick = () => $('#file', el).click();
      $('#mk', panel).onchange = (e) => { set({ marks: e.target.checked ? 'rods' : 'remove' }); schedule(0); };
      bind('thr', v => v, v => set({ imgThreshold: v }), () => schedule(0));
      $('#inv', panel)?.addEventListener('change', (e) => { set({ imgInvert: e.target.checked }); schedule(0); });
    },
    shape: () => {
      $$('[data-s]', panel).forEach(c => c.onclick = () => { const k = c.dataset.s; if (k === 'auto') bred = null; set(k === 'auto' ? { kind: k } : { kind: k, style: k }); sync(); drawPanel(); schedule(0); });
      $('.shp.on', panel)?.scrollIntoView({ inline: 'center', block: 'nearest' });
      bind('lu', v => Math.round(v * 100) + ' %', v => set({ lush: v }), () => schedule(0));
      $('#seed', panel).onclick = () => $('#dice', el).click();
      $('#undo', panel)?.addEventListener('click', () => { const g = gone; gone = null; evoRun++; set(g); pinUi(); bred = bornKey(); drawPanel(); schedule(0); });
    },
    light: () => {
      $$('[data-l]', panel).forEach(b => b.onclick = () => { set({ lamp: b.dataset.l }); stage.setLampType(P.lamp); $$('[data-l]', panel).forEach(x => x.classList.toggle('on', x === b)); schedule(0); });
      bind('br', v => Math.round(v * 100) + ' %', v => { set({ bright: v }); stage.setBright(v); repaint(); });
      bind('lh', sm, v => liveLamp({ y: v * 10 }), v => { set({ lampH: v }); schedule(0); });
      bind('al', v => v + '°', v => liveLamp({ a: v }), v => { set({ alpha: v }); schedule(0); });
    },
    model: () => {
      bind('sz', v => Math.round(v / 18 * 100) + ' %', v => { pose.scale = v / P.sizeCm; stage.setPose(0, pose.dx, pose.dz, pose.scale); }, v => { set({ sizeCm: v }); pose.scale = 1; schedule(0); });
      bind('tr', sm, v => stage.setStretch(1 + (v - P.trunkCm) * 10 / 150), v => { set({ trunkCm: v }); schedule(0); });
      bind('pp', v => cmOf(geometry({ ...P, pos: v }, 3, bed).objToWall) + ' см', v => set({ pos: v }), () => schedule(0));
      $('#mNear', panel).onclick = () => stage.setView('model');
      $('#mReset', panel).onclick = () => { const { alpha, pos, trunkCm, lampH, sizeCm, wordX } = DEFAULTS; set({ alpha, pos, trunkCm, lampH, sizeCm, wordX }); drawPanel(); schedule(0); hud('Как было'); };
    },
    scheme: () => { $('#sFull', panel).onclick = () => openScheme(dio); },
    dio: () => {
      const go2 = (v, fresh) => { set({ dio: { ...D(), ...v } }); if (fresh) cards = three(D()); growAround(true); drawPanel(); };
      $$('[data-m]', panel).forEach(b => b.onclick = () => go2({ ...cards[+b.dataset.m], on: true }));
      $('#dNew', panel).onclick = () => go2({ seed: rnd(), turn: D().turn + 3, on: true }, true);
      $('#dOff', panel).onclick = () => go2({ on: !D().on });
      let at = 0; const mean = () => { const v = $('#about', panel)?.value.trim() ?? ''; if (v === aboutNow()) return; set({ about: v, aboutFor: wordId() }); go2({ topic: null, seed: rnd(), turn: 0, on: true }, true); hud(v && !about(v).length ? 'Не понял смысл — попробуйте другими словами' : 'Складываю сюжет', 1800); };
      $('#about', panel).onchange = () => { clearTimeout(at); mean(); }; $('#about', panel).oninput = () => { clearTimeout(at); at = setTimeout(mean, 1100); };
      $$('[data-h]', panel).forEach(b => b.onclick = () => { const h = b.dataset.h; set({ shape: h, plate: h === 'auto' ? shapeOf('auto', rnd()) : h }); drawPanel(); if (last && P.plate !== last.P.plate) { hud('Растение пересаживается на новую платформу', 2200); schedule(0); } });
      $('#lNew', panel).onclick = () => { set({ lseed: rnd() }); growAround(true); drawPanel(); hud('Растёт другой фонарь'); };
      $$('[data-p]', panel).forEach(b => b.onclick = () => { const x = $('#topics', panel).scrollLeft; go2({ topic: b.dataset.p || null, seed: rnd(), on: true }, true); $('#topics', panel).scrollLeft = x; });
    },
    shadow: () => {
      $('#svErr', panel).onclick = () => { showErr = !showErr; repaint(); drawPanel(); if (showErr && !home()) hud('Ошибки видны, когда модель и лампа на своих местах', 2200); };
      $('#svShare', panel).onclick = async () => {
        if (!last?.shadowPng) return;
        try { await shareFiles([{ name: baseName() + '_ten.png', data: dataUrlToBytes(last.shadowPng), mime: 'image/png' }], `Тень Имени: «${projTitle(last.P)}»`); }
        catch (e) { if (!/cancel/i.test(String(e.message || e))) toast('Не удалось: ' + (e.message || e)); }
      };
    },
    print: () => {
      if (!last || !si) return;
      wireSlots(); if (slotPick !== null || !dio) return;
      const it = cur(), look = it.look, k = it.k;      // сращиваем заранее: к нажатию «Сохранить» обычно готово, и вес считается уже без двойных стыков
      const fill = (parts) => {
        if (tool !== 'print' || !$('#wt', panel) || !last || whole().look !== look) return;
        const g = slotGrams(parts, k); $('#wt', panel).textContent = `≈ ${Math.round(g.reduce((a, b) => a + b, 0))} г`;
        $$('[data-g]', panel).forEach(e => { const v = g[+e.dataset.g]; e.textContent = v > 0 ? `${Math.max(1, Math.round(v))} г` : ''; });
      };
      solidOf(look, '3mf').then(fill, () => fill(look.parts)); if (expSplit && expFmt !== '3mf') solidOf(look, expFmt).catch(() => {});
      $$('[data-f]', panel).forEach(b => b.onclick = () => { expFmt = b.dataset.f; drawPanel(); });
      $$('[data-b]', panel).forEach(b => b.onclick = () => { bed = +b.dataset.b; ls.set(LS.bed, bed); lastKey = null; drawPanel(); schedule(0); });   // вся расстановка считается под этот стол
      $('#split', panel).onchange = (e) => { expSplit = e.target.checked; drawPanel(); };
      $('#save', panel).onclick = () => doSave(cur()); $('#share', panel).onclick = () => doShare(cur());
      $('#order', panel)?.addEventListener('click', () => openOrder({
        word: projTitle(last.P), shapeName: styleName(last.P.style), angle: last.P.alpha, elevation: 0,
        match: Math.round(last.d.metrics.iou * 100) + '%', getStl: () => { const c = cur(); return buildExport(c.d, c.look.parts, spools, c.k, c.name, 'stl', { split: false })[0].data; },
      }, { modal, closeModal, toast }));
      layers();
    },
  };
  // послойный просмотр, как в нарезке принтера: слой 0,2 мм, срез виден прямо на модели
  const ly = $('#ly', el), nLay = () => { const c = cur(); return Math.max(1, Math.round(c.si.y * c.k / 0.2)); };
  const layers = () => { ly.max = nLay(); if (!layers.on || +ly.value > nLay()) { ly.value = nLay(); layers.on = true; } drawLayer(); };
  const drawLayer = () => { const n = nLay(), v = +ly.value; $('#lyT', el).textContent = v; $('#lyS', el).textContent = `из ${n}\n${(v * 0.2).toFixed(1).replace('.', ',')} мм`; ly.style.setProperty('--p', v / n * 100 + '%'); stage.setSlice(v >= n ? null : v * 0.2 / si.k); };
  ly.addEventListener('input', () => { if (si) drawLayer(); });
  const printView = () => { const c = cur(); stage.setPrint(c.box); stage.setPlate(bed / c.k); layers.on = false; layers(); stage.setView('model', 500); };
  const pads = () => { const y0 = el.getBoundingClientRect().top, low = (q) => $(q, el).getBoundingClientRect().bottom - y0; stage.pad = { top: 110, bottom: el.clientHeight - $('.dock', el).getBoundingClientRect().top + y0 + 12, rail: Math.max(low('.rail'), low('.views')) + 6 }; };
  const drawPanel = () => { panel.innerHTML = tool ? `<button class="grab" aria-label="Свернуть"></button>${PANELS[tool]()}` : ''; if (tool) { $('.grab', panel).onclick = () => open(null); WIRE[tool]?.(); } };
  const VIEW = { scheme: 'top', shadow: 'front', print: 'model' };
  const open = (t) => {
    const was = tool; slotPick = null; tool = t === tool ? null : t; cine++; el.classList.remove('cine');
    el.dataset.tool = tool || ''; $$('[data-t]', el).forEach(b => b.classList.toggle('on', b.dataset.t === tool));
    panel.classList.toggle('on', !!tool); drawPanel(); pads();
    stage.setDims(tool === 'scheme');
    if (was === 'print') { stage.setPrint(null); stage.setPlate(null); stage.setSlice(null); stage.setSup(false); layers.on = false; }
    if (tool === 'dio') growAround(true);
    if (was === 'shadow' && showErr) { showErr = false; repaint(); }
    if (tool === 'print' && si) { skip?.(); stage.setSup(true); printView(); }
    stage.select(tool === 'model' ? 'model' : tool === 'light' ? 'lamp' : tool === 'scheme' ? stage.sel : null);
    fpOff(); if (VIEW[tool]) stage.setView(VIEW[tool]); else if (VIEW[was]) stage.setView('scene'); else if (stage.view3) stage.setView(stage.view3, 500);
  };
  $$('[data-t]', el).forEach(b => b.onclick = () => open(b.dataset.t));
  $('#wordBtn', el).onclick = () => open('word');
  el.__closePanel = () => { if (!tool) return false; open(null); return true; };

  // ── виды
  const fpOff = () => { stage.setFirstPerson(false); $$('#fp,#vLamp', el).forEach(b => b.classList.remove('on')); };
  const eyes = (id, kind, text) => { $(id, el).onclick = (e) => { const on = !e.currentTarget.classList.contains('on'); cine++; fpOff(); if (on) { stage.setFirstPerson(kind); e.currentTarget.classList.add('on'); hud(text, 2200); } else stage.setView('scene'); }; };
  eyes('#fp', true, 'Глазами человека: палец — осмотреться, щипок — ближе'); eyes('#vLamp', 'lamp', 'Глазами лампы: отсюда крона складывается в слово');
  $$('[data-v]', el).forEach(b => b.onclick = () => { cine++; fpOff(); stage.setView(b.dataset.v); });
  $('#vHome', el).onclick = () => { cine++; fpOff(); stage.setView('scene'); };
  // «Показ»: свет гаснет и загорается, камера облетает дерево и приходит к слову
  $('#show', el).onclick = async () => {
    if (!last) return; if (tool) open(null); fpOff(); const id = ++cine, ok = () => alive && id === cine, B = P.bright || 1; el.classList.add('cine'); stage.select(null);
    const fade = (a, b, ms) => new Promise(r => { const t0 = performance.now(), f = (n) => { const k = Math.min(1, (n - t0) / ms); if (alive) stage.setBright(a + (b - a) * k * k); if (k < 1 && ok()) requestAnimationFrame(f); else r(); }; requestAnimationFrame(f); });
    await Promise.all([stage.setView('model', 1500), fade(B, 0.03, 1000)]);
    if (ok()) { stage.wallMat.opacity = 0; stage.reveal(); await Promise.all([fade(0.03, B * 1.15, 1800), stage.setView('back', 3200)]); }
    if (ok()) await stage.setView('left', 3000); if (ok()) await stage.setView('front', 3200);
    if (ok()) { stage.fx.pulse = 0.6; await new Promise(r => setTimeout(r, 1400)); } if (ok()) await stage.setView('scene', 2200);
    if (alive) { stage.setBright(B); if (id === cine) el.classList.remove('cine'); }
  };

  // ── жесты
  const pts = new Map();
  let mode = null, st = null, st0 = null, lpTimer = 0, tapT = 0;
  const dragging = () => pts.size > 0 && mode && mode !== 'orbit' && mode !== 'cam' && mode !== 'look';
  const angOf = (a, b) => Math.atan2(b.y - a.y, b.x - a.x), distOf = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
  const uOf = (x, z) => { const L = last.d.lamp; return L.Lx + (x - L.Lx) * L.D / (L.D - z); }, sideOf = (x, u) => lim(Math.round(Math.atan((x - u) / last.d.lamp.D) * 180 / Math.PI), -10, 10);
  const trunkTo = (tr) => { pose.trunk = lim(Math.round(tr * 5) / 5, 7.4, 15); stage.setStretch(1 + (pose.trunk - P.trunkCm) * 10 / 150); hud(`Низ кроны ${sm(pose.trunk)}`); };
  const trunkEnd = () => { stage.setStretch(1); if (pose.trunk !== undefined && pose.trunk !== P.trunkCm) { set({ trunkCm: pose.trunk }); schedule(0); } pose.trunk = undefined; };
  const end2 = () => {                // конец жеста двумя пальцами: размер или высота кроны → пересчёт
    if (st && st.kind === 'lift') { trunkEnd(); return; }
    if (pose.scale !== 1) {
      const sz = lim(Math.round(P.sizeCm * pose.scale * 2) / 2, 10, 24);
      pose.scale = 1; stage.setPose(0, pose.dx, pose.dz, 1);
      if (sz !== P.sizeCm) { set({ sizeCm: sz }); schedule(0); }
    }
    if (tool === 'model') drawPanel();
  };
  cw.addEventListener('pointerdown', (e) => {
    if (el.classList.contains('cine')) { cine++; el.classList.remove('cine'); }
    if (growing && pts.size === 0) st0 = { x: e.clientX, y: e.clientY };      // касание во время роста — сразу к готовому
    if (document.activeElement?.blur) document.activeElement.blur();
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); stage.pts = true;
    try { cw.setPointerCapture(e.pointerId); } catch (err) { /* */ }
    if (pts.size === 2) {
      clearTimeout(lpTimer);
      const [a, b] = [...pts.values()], m = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      // два пальца на ВЫБРАННОЙ модели — её размер и поворот; иначе — камера: ближе, сдвинуть, повернуть
      const onModel = last && stage.sel === 'model' && !stage.fp && (mode === 'model' || stage.pick(m.x, m.y) === 'model');
      if (!onModel) { mode = 'cam'; st = { dist: distOf(a, b), ang: angOf(a, b), ...m }; return; }
      mode = 'two'; st = { dist: distOf(a, b), cy: m.y, trunk: P.trunkCm, kind: null };
      return;
    }
    if (pts.size > 2) return;
    const hit = last && !stage.fp ? stage.pick(e.clientX, e.clientY) : null;
    st = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, hit, moved: false };
    const locked = tool === 'print' || tool === 'shadow' && hit !== 'wall';                  // в печати и «Тени» палец крутит вид
    if (stage.fp) { mode = 'look'; return; }
    if (!hit || locked || hit === 'model' && stage.sel !== 'model' || hit === 'wall' && tool !== 'shadow' && tool !== 'word' && stage.view3 !== 'scene') { mode = 'orbit'; return; }
    mode = hit === 'lift' ? 'lamp' : hit; if (hit === 'lamp' || hit === 'base') stage.select('lamp');
    Object.assign(st, { tp: stage.tablePoint(e.clientX, e.clientY), dx: pose.dx, dz: pose.dz, lamp: { ...stage.lampPos }, bright: P.bright || 1, trunk: P.trunkCm });
    if (hit === 'wall') st.wp = stage.wallPoint(e.clientX, e.clientY);
    if (hit === 'lamp') lpTimer = setTimeout(() => { if (st && !st.moved && mode === 'lamp') { mode = 'bright'; hud('Яркость: ведите вверх-вниз'); navigator.vibrate?.(12); } }, 450);
  });
  cw.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (mode === 'cam' && pts.size >= 2) {
      const [a, b] = [...pts.values()], dd = distOf(a, b), an = angOf(a, b), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2; let da = an - st.ang; if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI;
      stage.zoom(dd / Math.max(1, st.dist)); stage.pan(mx - st.x, my - st.y); stage.twist(da);
      st = { dist: dd, ang: an, x: mx, y: my }; return;
    }
    if (mode === 'two' && pts.size >= 2) {
      const [a, b] = [...pts.values()];
      const dCy = (a.y + b.y) / 2 - st.cy, dDist = distOf(a, b) - st.dist;
      if (!st.kind && Math.max(Math.abs(dCy), Math.abs(dDist)) > 18) st.kind = Math.abs(dCy) > 2 * Math.abs(dDist) ? 'lift' : 'size';
      if (st.kind === 'lift') { trunkTo(st.trunk - dCy / 26); return; }
      if (!st.kind) return;
      pose.scale = lim(distOf(a, b) / st.dist, 10 / P.sizeCm, 24 / P.sizeCm); stage.setPose(0, pose.dx, pose.dz, pose.scale);
      hud(`Крона ${Math.round(P.sizeCm * pose.scale / 18 * 100)} %`); reqShadow(); return;
    }
    if (!st) return;
    if (Math.hypot(e.clientX - st.x, e.clientY - st.y) > 6) { st.moved = true; if (mode === 'lamp') clearTimeout(lpTimer); }
    const dx = e.clientX - st.lx, dy = e.clientY - st.ly; st.lx = e.clientX; st.ly = e.clientY;
    if (mode === 'look') { stage.look(dx, dy); return; }
    if (mode === 'orbit') { if (st.moved) stage.orbit(dx, dy); return; }
    if (!st.moved || !mode || mode === 'done') return;
    if (mode === 'bright') {
      const b = Math.max(0.3, Math.min(1.8, st.bright + (st.y - e.clientY) / 220));
      P.bright = b; stage.setBright(b); repaint(); hud(`Яркость ${Math.round(b * 100)} %`); return;
    }
    if (mode === 'rise') {               // стрелка над моделью — ствол длиннее или короче
      const c = stage.pivot.position, a = stage.verticalPoint(e.clientX, e.clientY, c.z), b = stage.verticalPoint(st.x, st.y, c.z); if (a && b) trunkTo(st.trunk + (a.y - b.y) / 10); return;
    }
    if (mode === 'lamp') {              // лампу вверх-вниз — стойка основания растёт, свет поднимается
      const hp = stage.verticalPoint(e.clientX, e.clientY, st.lamp.z), h0 = stage.verticalPoint(st.x, st.y, st.lamp.z);
      if (!hp || !h0) return;
      const y = lim(Math.round((st.lamp.y + hp.y - h0.y) / 2) * 2, 72, 130);
      stage.setLamp(st.lamp.x, y, st.lamp.z); stage.setBright(stage.bright);
      lampOverride = { Lx: st.lamp.x, Ly: y, D: st.lamp.z, Wb: last.d.lamp.Wb };
      hud(`Свет на высоте ${sm(y / 10)}`); reqShadow(); return;
    }
    if (mode === 'wall') {              // слово по стене: вбок и вверх-вниз (вверх — модель выше на стволе)
      const wp = stage.wallPoint(e.clientX, e.clientY); if (!wp || !st.wp) return;
      st.wdx = wp.x - st.wp.x; st.wdy = wp.y - st.wp.y; stage.moveShadow(st.wdx, st.wdy);
      hud(`Слово: ${st.wdx > 0 ? '→' : '←'} ${Math.abs(Math.round(st.wdx / 10))} см · ${st.wdy >= 0 ? '↑' : '↓'} ${Math.abs(Math.round(st.wdy / 10))} см`); return;
    }
    const tp = stage.tablePoint(e.clientX, e.clientY); if (!tp || !st.tp) return;
    if (mode === 'model') {
      const c = stage.center; pose.dx = lim(st.dx + tp.x - st.tp.x, -70, 70); pose.dz = lim(st.dz + tp.z - st.tp.z, -16, 16);
      stage.setPose(0, pose.dx, pose.dz, pose.scale); hud(`Растение: ${sm((c.z + pose.dz) / 10)} от стены`); reqShadow();
    } else if (mode === 'base') {        // фонарь едет вдоль края стола; тень и свет сразу
      const L = st.lamp, wx = P.wordX || 0, x = lim(L.x + tp.x - st.tp.x, wx - Math.tan(0.1745) * L.z, wx + Math.tan(0.1745) * L.z);
      stage.setLamp(x, L.y, L.z); stage.setBright(stage.bright); lampOverride = { Lx: x, Ly: L.y, D: L.z, Wb: last.d.lamp.Wb };
      hud(`Свет сбоку: ${Math.round(Math.atan((x - wx) / L.z) * 180 / Math.PI)}°`); reqShadow();
    }
  });
  const up = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId); clearTimeout(lpTimer); if (!pts.size) { stage.pts = false; stage.wake(); }
    if (st0) { const tap = Math.hypot(e.clientX - st0.x, e.clientY - st0.y) < 8; st0 = null; if (tap && growing) { skip?.(); mode = null; st = null; return; } }
    if (mode === 'two') { if (pts.size < 2) { end2(); mode = pts.size ? 'done' : null; } return; }
    if (mode === 'cam') { if (pts.size < 2) mode = pts.size ? 'done' : null; return; }
    if (mode === 'done') { if (!pts.size) mode = null; return; }
    if (st && !st.moved && mode !== 'look' && mode !== 'bright') {          // касание: выбрать модель, лампу или снять выбор; двойное по пустому — вся сцена
      const h = st.hit, now = Date.now(), dbl = now - tapT < 350; tapT = now;
      if (tool !== 'print' && tool !== 'shadow') {
        if (h === 'model') { stage.select('model'); if (dbl) stage.setView('model'); else hud('Стрелка — выше или ниже · само растение — двигать', 1800); }
        else if (h === 'lamp' || h === 'base' || h === 'lift') hud('Стрелка — высота · столб — вбок · удержать — яркость', 1800);
        else if (h !== 'rise') { stage.select(null); if (dbl) stage.setView('scene'); }
      } else if (dbl) stage.setView(VIEW[tool]);
    } else if (mode === 'model' && st) { // растение сдвинули относительно фонаря → меняются угол и расстояние до стены
      const D = last.d.lamp.D, c = stage.center, u = uOf(c.x + pose.dx, c.z + pose.dz);
      set({ pos: lim(P.pos - pose.dz / D / 0.12, 0, 1), alpha: sideOf(last.d.lamp.Lx, u - uOf(c.x, c.z) + (P.wordX || 0)) }); schedule(0);
    } else if (mode === 'rise') trunkEnd();
    else if (mode === 'lamp' && st && lampOverride) { set({ lampH: Math.round(lampOverride.Ly) / 10 }); schedule(0); }   // новая высота света → растение перестраивается под неё
    else if (mode === 'base' && st && lampOverride) { set({ alpha: sideOf(lampOverride.Lx, P.wordX || 0) }); schedule(0); }
    else if (mode === 'wall' && st && st.wdx !== undefined) {
      set({ alpha: sideOf(last.d.lamp.Lx, (P.wordX || 0) + st.wdx), trunkCm: lim(Math.round((P.trunkCm + st.wdy * last.g.s0 / 10) * 5) / 5, 7.4, 15) }); schedule(0);
    } else if (mode === 'bright') { set({ bright: P.bright }); if (tool === 'light') drawPanel(); }
    if (!pts.size) { mode = null; st = null; }
  };
  cw.addEventListener('pointerup', up); cw.addEventListener('pointercancel', up);
  cw.addEventListener('wheel', (e) => { e.preventDefault(); stage.zoom(Math.exp(-e.deltaY * 0.0012)); }, { passive: false });

  $('#file', el).onchange = async (e) => { const f = e.target.files[0]; if (!f) return; set({ image: await shrinkImage(f), mode: 'image' }); sync(); if (tool === 'word') drawPanel(); schedule(0); };
  $('#gear', el).onclick = () => openMenu();
  sync(); pads();
  if (last && lastKey === keyOf()) { show(last, ''); shownKey = shapeKey(); growAround(); } else schedule(0);
  document.fonts.ready.then(() => { if (alive && !last) schedule(0); });
  if (opts.tool) open(opts.tool);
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
let genWorker = null, evoRun = 0, breeding = null, shWorker = null, jobId = 0, last = null, lastKey = null;
const keyOf = () => JSON.stringify({ ...P, dio: 0, lseed: 0, shape: 0, about: 0 });      // сюжет и фонарь на дерево не влияют, форма платформы — да: стволы стоят на ней
const evolves = (style) => FAMILY[style] === 'sc';
const paramsOf = (m) => { const g = m.geom; return { style: P.style, marks: P.marks || 'rods', lush: P.lush, seed: P.seed, one: g.one, s0: g.s0, D: g.D, lampX: g.lampX, lampY: g.lampY, Wb: g.Wb, lampDiam: g.lampDiam, wordX: g.wordX, dilMM: m.dilMM, bed, lift: g.lift, plate: outlineOf(P.plate, g) }; };
/* Отбор идёт сразу в нескольких потоках; первая удачная особь появляется в сцене, следующие её сменяют, если лучше. */
async function breed(my, alive, say, onBest) {
  const m = await buildInk(P, bed), base = paramsOf(m), lanes = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1));
  const idle = Array.from({ length: lanes }, () => new Worker(new URL('./engine/generator.worker.js', import.meta.url), { type: 'module' })), all = [...idle]; let err = null, best = null;
  const stop = setInterval(() => { if (!alive()) { clearInterval(stop); all.forEach(w => { w.terminate(); w.quit?.(); }); } }, 150);
  const evaluate = ({ genes, seed }) => new Promise((resolve) => {
    const w = idle.pop(), ink = m.ink.slice(); w.quit = () => resolve(null);
    const end = (r) => { w.quit = null; idle.push(w); resolve(r); };
    w.onmessage = (e) => { const d = e.data; if (d.type === 'done') end({ metrics: d.metrics, d }); else if (d.type === 'error') { err = d.error; console.error(d.stack); end({ metrics: { iou: 0, air: 9 }, d: null }); } };
    w.postMessage({ id: my, params: { ...base, genes, seed }, R: m.R, C: m.C, cell: m.cell, ink }, [ink.buffer]);
  });
  say('рождаются первые…');
  try {
    let tail = Promise.resolve();
    await evolve({ style: P.style, seed: 1 + Math.floor(Math.random() * 1e6), evaluate, lanes, alive,
      onStep: (n, total, gen) => say(gen ? `отбор ${n}/${total}` : `рост ${n}/${total}`),
      onBest: (b, gen) => { if (b.out && b.out.d && b !== best) { best = b; tail = tail.then(() => onBest(b, { d: b.out.d, g: m.geom, P: { ...P } }, gen)); } } });
    await tail; if (!best && err && alive()) throw new Error(err);
  } finally { clearInterval(stop); all.forEach(w => w.terminate()); }
}
async function compute(prog) {
  const key = keyOf();
  const m = await buildInk(P, bed);
  const g = m.geom;
  if (!genWorker) genWorker = new Worker(new URL('./engine/generator.worker.js', import.meta.url), { type: 'module' });
  const id = ++jobId;
  const params = { ...paramsOf(m), genes: evolves(P.style) ? P.genes : null };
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
function printNote(m) {   // честная сводка самопроверки: есть ли места, которым не на что лечь
  if (!m.air && !(m.over > 3)) return (m.snaps ? '✓ Поддержки слайсера не нужны · голубые опоры снять после печати' : '✓ Печатается без поддержек') + (m.over ? ` · мелких нависаний ${m.over}` : '');
  return `Нужны поддержки: ${m.air ? `в воздухе ${m.air}` : ''}${m.air && m.over ? ', ' : ''}${m.over ? `крутых нависаний ${m.over}` : ''}`;
}
const cm = (mm) => Math.round(mm / 10);
const sizeStr = (si) => `${cm(si.x * si.k)}×${cm(si.z * si.k)}×${cm(si.y * si.k)} см`;
function baseName(what = P.style) {
  const t = new Date(), p = (n) => String(n).padStart(2, '0');
  return `TenImeni_${what}_${p(t.getDate())}${p(t.getMonth() + 1)}_${p(t.getHours())}${p(t.getMinutes())}`;
}

/* ───────── экспорт ───────── */
/** раскраска модели: катушки в соплах + выбранная тема → части по соплам */
function lookOf(res) {      // настройки берём у самой модели: пока растёт новая, на экране и в файле остаётся прежняя раскраска
  const Q = res.P, key = JSON.stringify([spools, Q.pal, Q.tone, Q.seed]); if (res.look && res.look.key === key) return res.look;
  const c = choose(res.d.styleId, spools, Q.pal, Q.tone || 0);
  res.look = { key, ...c, parts: paintParts(res.d, c.pal, Q.seed || 1) }; return res.look;
}
/** граммы по соплам: 2 стенки 0,8 мм + 15 % заполнения, PETG 1,27 г/см³, без башни прочистки; второй цвет цельной вещи — слой 1,2 мм по поверхности. Считать по сращённым частям, иначе стыки
    посчитаются дважды. Сверено с настоящей нарезкой «Печати C5»: каждый цвет сходится до 8 % */
function slotGrams(parts, k) {
  const g = [0, 0, 0, 0];
  for (const p of parts) {
    const S = soupOf(p), V = Math.abs(soupVolume(S)) / 1000 * k ** 3, A = soupArea(S) / 100 * k * k, sh = Math.min(V, A * 0.08); let w = (sh + 0.15 * (V - sh)) * 1.27;
    if (p.tri) { let a = 0, t = 0; for (let i = 0; i < p.tri.length; i++) { const q = soupArea(S.subarray(9 * i, 9 * i + 9)); a += q; if (p.tri[i] !== p.slot) t += q; } const c = Math.min(w * t / a, t / 100 * k * k * 0.12 * 1.27); g[p.trim] += c; w -= c; }
    g[p.slot] += w;
  }
  return g;
}
/** каждый цвет — одно цельное тело (engine/solid.js): без этого при двух и больше цветах слайсер рвёт стыки веток.
    Считается отдельным потоком, готовое хранится вместе с раскраской */
function solidOf(look, fmt) {
  const key = 'solid_' + fmt;
  if (!look[key]) (look[key] = new Promise((ok, no) => {
    const w = new Worker(new URL('./engine/solid.worker.js', import.meta.url), { type: 'module' }), end = (f, v) => { w.terminate(); f(v); };
    w.onmessage = (e) => e.data.ok ? end(ok, e.data.parts) : end(no, new Error(e.data.error));
    w.onerror = (e) => end(no, new Error(e.message || 'поток не запустился'));
    w.postMessage({ fmt, parts: look.parts.map(({ role, name, slot, trim, tri, soup, idx, mesh }) => ({ role, name, slot, trim, tri, soup, idx, mesh })) });
  })).catch(() => { look[key] = null; });                            // не вышло — в следующий раз попробуем снова
  return look[key];
}
async function filesFor({ d, look, k, name, title }) {
  const fmt = expFmt, slots = [...spools], opt = { split: expSplit, title, bed }; let parts = look.parts, raw = false;
  if (opt.split) {
    const slow = setTimeout(() => toast('Сращиваю ветки каждого цвета…', 20000), 350);
    try { parts = await solidOf(look, fmt); } catch (e) { raw = true; } finally { clearTimeout(slow); }
  }
  return { raw, files: buildExport(d, parts, slots, k, name, fmt, opt) };
}
async function doSave(it) {
  if (!last) return;
  try {
    const { files, raw } = await filesFor(it);
    toast('Сохраняю…');
    const r = await saveToDownloads(files);
    toast(raw ? `Сохранено в ${r.where}, но срастить ветки не вышло: печатайте одним цветом, без «Разделить по цветам»` : `Сохранено в ${r.where}: ${files.length > 2 ? `файлов ${files.length}, по одному на цвет` : files[0].name}`, raw ? 9000 : 3600);
  } catch (e) { toast('Не удалось сохранить: ' + (e.message || e), 5000); }
}
async function doShare(it) {
  if (!last) return;
  try {
    const png = it.kind === 'tree' && last.shadowPng ? dataUrlToBytes(last.shadowPng) : null;
    const files = [...(png ? [{ name: baseName() + '_ten.png', data: png, mime: 'image/png' }] : []), ...(await filesFor(it)).files];
    await shareFiles(files, it.kind === 'tree' ? `Тень Имени: «${projTitle(last.P)}» — тень совпадает на ${Math.round(last.d.metrics.iou * 100)}%` : it.title);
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
function openScheme(mini) {
  if (!last) return;
  const { svg, notes } = schemeSvg(last.g, last.d.pedInfo, mini, last.P.plate);
  const m = modal(`<h2>Как поставить</h2>${divider()}${svg}<ol>${notes.map(n => `<li>${n}</li>`).join('')}</ol><button class="btn" id="mc" style="width:100%">Понятно</button>`);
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
    <li>Дерево, сюжет и фонарь стоят на одной платформе и печатаются за один раз. Приставьте платформу тем краем, где дерево, вплотную к светлой стене.</li>
    <li>Светодиод 5 мм, белый, 3 В, с широким углом (120°) вставляется в фонарь: отверстие уже наклонено на слово. Батарейка — в гнезде внутри платформы, провод идёт внутри столба.</li>
    <li>Выключите верхний свет — на стене появится слово.</li>
    <li>Каждый запуск растит новую вещь с тем же смыслом. Понравилась — закрепите булавкой.</li>
    <li>Цвета: в панели «Цвет» укажите, какие катушки стоят в соплах 1–4, — всё раскрасится само. Все катушки одного вида: PETG с PLA не сцепляется.</li>
    <li>Печать: 3MF, слой 0,2 мм. «Печать C5» сама разложит цвета по соплам. Поддержки слайсера не нужны, голубые на экране опоры снимите после печати.</li></ol>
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
