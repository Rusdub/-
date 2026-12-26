import '@fontsource/cormorant-garamond/500.css';
import '@fontsource/cormorant-garamond/600.css';
import './style.css';
import { previewMask, buildInk, FONTS, isArabic, geometry, isCarve } from './mask.js';
import { drawWall } from './wall.js';
import { STYLES, GROUPS, I, KNOT, CORNER, divider } from './icons.js';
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
import { meaning, COMMON } from './meaning.js';
import { PLOTS, NAMES } from './engine/plots.js';
import { lowGrid, shadeOf } from './engine/around.js';
import { dress, wish, boxOf } from './dio.js';

const VERSION = '3.2.0';
const DEFAULTS = {
  mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  style: 'tree', lush: 0.65, sizeCm: 18, seed: 7,
  alpha: 50, beta: 0, Dcm: 70, pos: 0.4, lamp: 'soft', marks: 'rods', wordX: 0, bright: 1, trunkCm: 6, lampH: 8, dio: null, lseed: 1,   // 50°: свет далеко от взгляда зрителя — буквы спереди не читаются
};
const PRESETS = [
  { label: 'Аллах', text: 'الله' }, { label: 'Бисмиллях', text: 'بسم الله' },
  { label: 'Мухаммад', text: 'محمد' }, { label: 'Марьям', text: 'مريم' },
];
const BEDS = [180, 220, 256, 300];
const LS = { onb: 'tenimeni.onboarded', theme: 'tenimeni.theme', bed: 'tenimeni.bed', spools: 'tenimeni.spools' };
const ls = { get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* */ } } };

let P = { ...DEFAULTS, ...(loadCurrent() || {}) };
let bed = +ls.get(LS.bed, 256) || 256;
let spools = cleanSlots((() => { try { return JSON.parse(ls.get(LS.spools, 'null')); } catch (e) { return null; } })());   // катушки в четырёх соплах принтера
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
    P = { ...DEFAULTS, ...p.params }; saveCurrent(P); go('studio', { keep: true });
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
    ${[['word', 'pen', 'Слово'], ['dio', 'mini', 'Макет'], ['shape', 'treeL', 'Форма'], ['color', 'palette', 'Цвет'], ['light', 'sun', 'Свет'], ['model', 'cube', 'Модель']].map(([t, i, n]) => `<button data-t="${t}">${I(i)}<span>${n}</span></button>`).join('')}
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
  <div class="dock"><div class="panel" id="panel"></div>
    <div class="s-bot">
      <button class="btn line" data-t="scheme">${I('scheme')} Схема</button>
      <button class="btn line" data-t="shadow">${I('image')} Тень</button>
      <button class="btn" data-t="print" id="stl">${I('download')} STL/OBJ/3MF</button>
    </div></div>
  <input type="file" id="file" accept="image/*" hidden>
  <div class="gtip" id="tip">
    <div><b>Пустое место</b> — вращать сцену · <b>два пальца</b> — ближе, дальше, сдвинуть</div>
    <div><b>Коснитесь дерева или лампы</b> — появятся ручки</div>
    <div><b>Кольцо</b> — повернуть · <b>стрелка</b> — выше или ниже · <b>сам предмет</b> — двигать по полу</div>
    <div><b>Удержать лампу</b> и вести — яркость · <b>слово на стене</b> — двигать пальцем</div>
    <div><b>Куб справа</b> — виды: тень, сверху, сбоку, сзади</div>
    <small>коснитесь, чтобы начать</small>
  </div>`;
  wireBack(el);
  const stage = new Stage3D($('#c3d', el)), cw = $('#cw', el), panel = $('#panel', el);
  window.__stage = stage;   // для автотестов
  stage.setBright(P.bright || 1);
  let alive = true, running = false, queued = false, tmr = null, growRaf = 0, shownKey = null, hudT = null, tool = null, showErr = false, cine = 0, si = null;
  const pose = { ang: 0, dx: 0, dz: 0, scale: 1 };
  let lampOverride = null, curImg = null, curDark = null;
  leaveHook = () => { alive = false; dioW?.terminate(); cine++; clearTimeout(tmr); cancelAnimationFrame(growRaf); stage.dispose(); };
  const shapeKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.style, P.seed, P.genes, P.marks]);
  const bornKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.style, P.marks]);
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
      if (!evolves(P.style)) { set({ seed: 1 + Math.floor(Math.random() * 99990), genes: null }); bred = bk; }
      else try {
        let first = true;
        await breed(my, () => alive && my === evoRun, say, async (best, res, gen) => {
          while (dragging()) { await new Promise(r => setTimeout(r, 80)); if (!alive) return; }
          if (!alive || my !== evoRun) return;
          set({ genes: best.genes, seed: best.seed }); res.P = { ...P }; last = res; lastKey = keyOf(); bred = bk; show(res, first); shownKey = shapeKey(); first = false; if (tool === 'shape') drawPanel();
        });
      } catch (err) { if (alive) toast('Не получилось: ' + (err.message || err), 3500); }
      breeding = null; if (alive && my === evoRun) { saveShot(last); if (evolves(P.style) && last) growAround(); }
      if (evolves(P.style) || my !== evoRun) { running = false; if (!alive) return; $('#busy', el).classList.remove('on'); if (queued) { queued = false; run(); } return; }
    }
    const key = shapeKey(), animate = key !== shownKey;
    try {
      const res = await compute(say);
      if (!alive) return;
      while (dragging()) { await new Promise(r => setTimeout(r, 80)); if (!alive) return; }
      show(res, animate); shownKey = key; growAround();
    } catch (err) { if (alive) toast('Не получилось: ' + (err.message || err), 3500); }
    running = false; if (alive) $('#busy', el).classList.remove('on');
    if (queued && alive) { queued = false; run(); }
  };
  // ── закрепить / ещё одну / вернуть прошлую
  const another = () => { gone = last ? { genes: P.genes, seed: P.seed, tone: P.tone, pinned: P.pinned } : null; set({ pinned: false }); pinUi(); bred = null; schedule(0); };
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
  // ── мини-макет по смыслу слова и фонарь под светодиод: растут своим потоком, когда дерево готово. Дерево, макет и фонарь обновляются каждый своей кнопкой
  let dioW = null, dio = null, lan = null, item = 'tree', cards = [], treeNo = 0, said = null, shT = 0; const grown = new Map(), rnd = (n = 99990) => 1 + Math.floor(Math.random() * n);
  const D = () => ({ on: true, seed: 1, turn: 0, topic: null, ...(P.dio || {}) }), sense = () => P.mode === 'text' ? meaning(P.text) : { text: 'У картинки сюжет выберите сами', topics: [], known: false };
  const topicsOf = () => { const q = D(), t = q.topic ? [q.topic] : sense().topics; return t.length ? t : COMMON; };
  const wordId = () => JSON.stringify([P.mode, P.text, P.image && P.image.length]); let dioWord = (P.pinned || opts.keep) && P.dio?.seed ? wordId() : null;
  const freshDio = () => { if (dioWord === wordId()) return; dioWord = wordId(); set({ dio: { ...D(), seed: rnd(), turn: rnd(12), topic: null } }); cards = []; };
  const keyDio = (q) => JSON.stringify([treeNo, topicsOf(), q.seed, q.turn]), three = (q) => [0, 1, 2].map(i => ({ seed: q.seed + i, turn: q.turn + i })), isOn = (c) => { const q = D(); return q.on && c.seed === q.seed && c.turn === q.turn; };
  const dressDio = () => { if (!dio) return; dio.look = { parts: dress(dio.parts, spools, PLOTS[dio.info.topic][3]) }; dio.box ||= boxOf(dio.parts.map(p => p.soup)); stage.setDio(dio.look.parts); };
  const dressLamp = () => { if (!lan || !si) return; lan.look = { parts: dress(lan.print, spools) }; lan.box ||= boxOf(lan.print.map(p => p.soup)); const h = (c) => spoolHex(spools[lan.look.parts[lan.print.findIndex(p => p.c === c)].slot]); stage.setLantern(lan, 1 / si.k, { case: h('case'), trim: h('trim') }); };
  const place = () => {
    const q = D(), g = q.on ? grown.get(keyDio(q)) : null; if (g === dio && g) return;
    if (!g || g.fail) { if (dio) { dio = null; stage.setDio(null); } return; }
    dio = g; dressDio(); stage.growDio(); reqShade();
    if (said !== dioWord && sense().known) { said = dioWord; if (tool !== 'dio') toast(`${sense().text}: макет «${PLOTS[g.info.topic][0]}». Другие — кнопка «Макет»`, 4200); }
  };
  const reqShade = () => { if (!dio) return; clearTimeout(shT); const L = stage.lampPos; if (!pose.dx && !pose.dz && !lampOverride) { if (stage.shade !== dio.shade) stage.setDioShade(dio.shade); return; } shT = setTimeout(() => { if (alive && dio) stage.setDioShade(shadeOf(dio.parts.map(p => p.soup), { x: L.x, y: L.y, z: L.z }, pose.dx, pose.dz, 4)); }, 120); };
  const growAround = (all = tool === 'dio') => {
    if (!alive || !last || breeding) return; const q = D(), d = last.d, pi = d.pedInfo, L = d.lamp, t = stage.spot.target.position, jobs = [], top = topicsOf(), pure = !q.topic && !!sense().pure;
    if (!cards.length) cards = three(q);
    const add = (c) => { const key = keyDio(c); if (!grown.has(key) && !jobs.some(j => j.key === key)) jobs.push({ type: 'dio', key, topics: top, seed: c.seed, turn: c.turn, pure }); }; if (q.on) add(q);
    const ls = { h: L.Ly * si.k, tilt: Math.atan2(t.y - L.Ly, Math.hypot(L.Lx - t.x, L.D)) * 180 / Math.PI, seed: P.lseed || 1, moonTop: ['faith', 'kaaba', 'quran'].includes(sense().topics[0]) }, lk = JSON.stringify(ls); if (!lan || lan.key !== lk) jobs.push({ type: 'lamp', key: lk, ...ls });
    if (all) cards.forEach(add); place(); if (!jobs.length) return;
    last.low ||= lowGrid(lookOf(last).parts.filter(p => p.role !== 'sup').map(soupOf), pi.cx, pi.cz);
    dioW?.terminate(); const w = dioW = new Worker(new URL('./engine/diorama.worker.js', import.meta.url), { type: 'module' });
    w.onmessage = ({ data: m }) => {
      if (!alive || w !== dioW) return;
      if (m.type === 'end' || m.type === 'error') { w.terminate(); dioW = null; if (m.error) toast('Макет не вырос: ' + m.error, 4000); return; }
      if (m.type === 'lamp') { lan = m; dressLamp(); } else { grown.set(m.key, m.type === 'fail' ? { fail: true } : m); place(); }
      if (tool === 'dio' || tool === 'print' && item === 'tree') drawPanel();
    };
    w.postMessage({ c: { cx: pi.cx, cz: pi.cz, rH: Math.max(8, last.low.foot), hP: pi.hMax, L: { x: L.Lx, y: L.Ly, z: L.D }, Wb: L.Wb, k: si.k, bed, low: last.low }, jobs });
  };
  /** что сейчас печатаем: дерево, макет или фонарь */
  const cur = () => item === 'dio' && dio ? { kind: 'dio', look: dio.look, k: si.k, si: { ...dio.box, k: si.k }, box: dio.box, d: { pedInfo: dio.box }, m: dio.info, name: baseName('maket'), title: `Макет: ${PLOTS[dio.info.topic][0]}` }
    : item === 'lamp' && lan ? { kind: 'lamp', look: lan.look, k: 1, si: { ...lan.box, k: 1 }, box: { ...lan.box, s: 1 / si.k }, d: { pedInfo: lan.box }, m: { air: 0, over: 0 }, name: baseName('fonar'), title: 'Фонарь' }
      : { kind: 'tree', look: lookOf(last), k: si.k, si, d: last.d, m: last.d.metrics, name: baseName(), title: `Тень Имени: ${projTitle(last.P)}` };
  const pickItem = (k) => { item = k; const c = cur(); item = c.kind; stage.setSlice(null); stage.setItem(c.kind, c.look.parts, c.box || null); stage.setPlate(bed / si.k); layers.on = false; stage.setView('model', 500); };
  const show = (res, animate) => {
    const d = res.d, first = !shownKey;
    cancelAnimationFrame(growRaf);
    pose.dx = 0; pose.dz = 0; pose.scale = 1; lampOverride = null;
    if (animate) pose.ang = 0;
    si = sizeInfo(d);
    treeNo++; grown.clear(); dio = null; stage.setDio(null); if (tool === 'print') { item = 'tree'; stage.setItem('tree'); }
    stage.setSpools(spools); stage.setModel(d, lookOf(res).parts); stage.setPose(pose.ang, 0, 0, 1);
    if (first || (animate && stage.view3)) { if (!tool || tool === 'word' || tool === 'shape') stage.setView(first ? 'scene' : stage.view3, first ? 0 : 700); }
    if (tool === 'print') { stage.setPlate(bed / si.k); stage.setView('model', 500); } else if (tool === 'scheme' && stage.view3) stage.setView('top', 500);
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx ? d.idx.slice() : null }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mode: d.carve ? 'carve' : 'mask', mask: d.mask.slice(), region: d.region ? d.region.slice() : null, rowLimit: d.rowLimit, R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    if (animate && d.birth) {         // рост: ствол → ветки к буквам → крона → листья; затем тень проступает на стене и в луче
      stage.setGrow(0); paint(new Uint8Array(d.view.W * d.view.H), null, 0);
      const t0 = performance.now(), dur = 2600;
      const step = (now) => {
        if (!alive) return; const t = Math.min(1, (now - t0) / dur);
        stage.setGrow(t < 1 ? t * t * (3 - 2 * t) : 1.01);
        if (t < 1) growRaf = requestAnimationFrame(step); else { reqShadow(); stage.reveal(); }
      };
      growRaf = requestAnimationFrame(step);
    } else { stage.setGrow(1.01); reqShadow(); if (animate) stage.reveal(); }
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
    if (!last) return; const L = stage.lampPos, z = o.z ?? L.z, a = (o.a ?? angOfLamp()) * Math.PI / 180, x = (P.wordX || 0) + Math.tan(a) * z, y = o.y ?? L.y;
    stage.setLamp(x, y, z); stage.setBright(stage.bright); lampOverride = { Lx: x, Ly: y, D: z, Wb: last.d.lamp.Wb }; stage.wake(); reqShadow();
  };
  const PANELS = {
    word: () => `<input class="field sm" id="text" dir="auto" placeholder="Слово или имя" value="${esc(P.mode === 'text' ? P.text : '')}">
      <div class="hscroll" id="presets">${PRESETS.map((p, i) => `<button class="chip ${P.mode === 'text' && p.text === P.text ? 'on' : ''}" data-i="${i}">${p.label}</button>`).join('')}<button class="chip ${P.mode === 'image' ? 'on' : ''}" id="imgChip">${I('image')} Картинка</button></div>
      <div class="hscroll" id="fonts">${FONTS.map(f => `<button class="chip ${f.id === P.font ? 'on' : ''}" data-f="${f.id}" style="font-family:'${f.id}'">${FONT_SHORT[f.id] || f.id}</button>`).join('')}</div>
      ${chk('mk', P.marks !== 'remove', 'Точки и огласовки — на тонких ножках')}
      ${P.mode === 'image' ? sld('thr', 'Порог', 20, 235, 1, P.imgThreshold, P.imgThreshold) + chk('inv', P.imgInvert, 'Тень — светлые места картинки') : ''}`,
    dio: () => {
      const q = D(), m = sense(), miss = dio ? wish(dio.parts, spools) : [];
      return `<p class="hint c mean">${esc(q.topic ? `${m.word ? m.word + ' · с' : 'С'}южет «${PLOTS[q.topic][0]}»` : m.text)}</p>
      <div class="minis">${cards.map((c, i) => { const g = grown.get(keyDio(c)); if (g && !g.fail && g.pal !== spools.join()) { g.pic = stage.thumb(dress(g.parts, spools, PLOTS[g.info.topic][3]), spools); g.pal = spools.join(); } return `<button data-m="${i}" class="${isOn(c) ? 'on' : ''}">${g ? g.fail ? '<i>не вышел</i>' : `<img src="${g.pic}" alt="">` : '<i class="wait"></i>'}<span>${g && !g.fail ? [...new Set([g.info.main, ...g.info.mates.slice(0, 1)].map(f => NAMES[f]))].join(' · ') : '…'}</span></button>`; }).join('')}</div>
      <div class="pr d3"><button class="btn moss sm" id="dNew">${I('rotate')} Другие</button><button class="btn ghost sm" id="dOff">${q.on ? 'Без макета' : 'С макетом'}</button><button class="btn ghost sm" id="lNew">${I('lantern')} Фонарь</button></div>
      <div class="hscroll" id="topics"><button class="chip ${q.topic ? '' : 'on'}" data-p="">По смыслу</button>${Object.entries(PLOTS).map(([k, v]) => `<button class="chip ${q.topic === k ? 'on' : ''}" data-p="${k}">${v[0]}</button>`).join('')}</div>
      ${miss.length && q.on ? `<p class="hint c">Ещё красивее с катушками: ${miss.join(', ')}</p>` : ''}`;
    },
    shape: () => `<div class="hscroll shapes" id="styles">${STYLES.map(s => `<button class="shp ${s.id === P.style ? 'on' : ''}" data-s="${s.id}"><img src="${s.img}" alt=""><span>${s.name}</span></button>`).join('')}</div>
      ${sld('lu', isCarve(P.style) ? 'Узор' : 'Пышность', 0, 1, 0.05, P.lush, Math.round(P.lush * 100) + ' %')}
      ${last && last.d.metrics.holdN !== undefined ? `<p class="hint c">Выбрано отбором · держит наклон ${last.d.metrics.tip}° · ${last.d.metrics.trunks > 1 ? 'стволов ' + last.d.metrics.trunks : 'один ствол'} · листьев ${last.d.metrics.nLeaves}</p>` : ''}
      <div class="pr"><button class="btn ghost sm" id="seed">${I('rotate')} Вырастить новую</button>${gone ? `<button class="btn ghost sm" id="undo">${I('back')} Вернуть прошлую</button>` : ''}</div>`,
    color: () => slotPick !== null ? pickerHtml() : `<p class="hint c">Какие катушки стоят в принтере? Модель раскрасится сама.</p>
      ${slotsHtml()}${last && lookOf(last).list.length > 1 ? `<div class="hscroll" id="pals">${palsHtml()}</div>` : ''}`,
    light: () => `<div class="seg3" id="lampTypes">${[['point', 'pos', 'Точечный'], ['soft', 'sun', 'Мягкий'], ['spot', 'lamp', 'Направленный']].map(([v, i, n]) => `<button data-l="${v}" class="${P.lamp === v ? 'on' : ''}">${I(i)}${n}</button>`).join('')}</div>
      ${sld('br', 'Яркость', 0.3, 1.8, 0.05, P.bright || 1, Math.round((P.bright || 1) * 100) + ' %')}
      ${sld('lh', 'Высота', 4, 30, 1, P.lampH ?? 8, (P.lampH ?? 8) + ' см')}
      ${sld('dd', 'До стены', 50, 200, 5, P.Dcm, P.Dcm + ' см')}
      ${sld('al', 'Угол', -60, 60, 1, P.alpha, P.alpha + '°')}
      ${sld('be', 'Наклон луча', 0, 25, 1, P.beta, P.beta + '°')}`,
    model: () => `${sld('sz', 'Размер', 10, 30, 1, P.sizeCm, P.sizeCm + ' см')}
      ${sld('tr', 'Ствол', 0, 20, 0.5, P.trunkCm || 0, (P.trunkCm || 0) + ' см')}
      ${sld('ro', 'Поворот', -180, 180, 1, Math.round(pose.ang * 180 / Math.PI), Math.round(pose.ang * 180 / Math.PI) + '°')}
      ${sld('pp', 'К стене', 0, 1, 0.05, P.pos, Math.round(geometry(P, 3).objToWall / 10) + ' см')}
      <div class="pr"><button class="btn ghost sm" id="mNear">${I('eye')} Рассмотреть</button><button class="btn ghost sm" id="mReset">${I('home')} На место</button></div>`,
    scheme: () => `<p class="hint c">Вид сверху: тяните лампу и дерево прямо по полу.<br>Расстояния меняются сразу, модель — когда отпустите.</p>
      <button class="btn ghost sm" id="sFull">${I('ruler')} Подробная схема установки</button>`,
    shadow: () => `<div class="sw"><b id="swPc">${$('#pc b', el).textContent}</b><div><span>совпадение тени со словом</span><div class="legend"><span><i style="background:#eb3a2d"></i>лишняя</span><span><i style="background:#3c96e6"></i>не хватает</span></div></div></div>
      <div class="pr"><button class="btn ghost sm ${showErr ? 'on' : ''}" id="svErr">${showErr ? 'Скрыть ошибки' : 'Показать ошибки'}</button><button class="btn sm" id="svShare">${I('share')} Поделиться</button></div>`,
    print: () => {
      if (!last || !si) return '<p class="hint c">Модель ещё считается…</p>';
      if (slotPick !== null) return pickerHtml();
      const it = cur(), look = it.look, multi = expSplit && new Set(look.parts.flatMap(p => p.tri ? [p.slot, p.trim] : [p.slot])).size > 1;
      return `<div class="seg3 itm">${[['tree', styleName(last.P.style), true], ['dio', 'Макет', !!dio], ['lamp', 'Фонарь', !!lan]].map(([k, n, ok]) => `<button data-it="${k}" class="${it.kind === k ? 'on' : ''}" ${ok ? '' : 'disabled'}>${n}</button>`).join('')}</div><div class="seg3 fmt">${['3mf', 'obj', 'stl'].map(f => `<button data-f="${f}" class="${f === expFmt ? 'on' : ''}">${f.toUpperCase()}</button>`).join('')}</div>
        ${expSplit ? slotsHtml(true) : ''}
        <p class="hint c">${sizeStr(it.si)}${it.k < 0.995 ? ` (${Math.round(it.k * 100)} %)` : ''} · <span id="wt">считаю вес…</span>${multi ? ` + башня · смен сопла ≈ ${Math.round(nozzleChanges(look.parts, it.k) / 10) * 10}` : ''}</p>
        ${multi && expFmt === 'stl' && look.parts.some(p => p.tri) ? `<p class="hint c">В STL у тела один цвет: ${last.d.bird ? 'птица' : 'отделка'} останется цвета основы. Для двух цветов — 3MF.</p>` : ''}
        ${multi && expFmt === 'obj' ? '<p class="hint c">Для печати лучше 3MF: у OBJ окрашена только поверхность, и печать идёт примерно вдвое дольше.</p>' : ''}
        <p class="prt ${it.m.air || it.m.over > 2 ? 'wn' : 'ok'}">${printNote(it.m)}</p>
        ${it.kind === 'dio' ? '<p class="hint c">Печатать вместе с этим же деревом: гнездо сделано по его подставке.</p>' : it.kind === 'lamp' ? `${last.d.lamp.Ly * si.k < 31 ? '<p class="prt wn">Фонарь не бывает ниже 3,1 см — поднимите лампу</p>' : ''}<p class="hint c">Светодиод 5 мм, белый, 3 В, широкий угол (120°). В коробочку входит держатель CR2032 или 2×AAA (до 52×25×14 мм), провод идёт внутри стойки. К 2×AAA добавьте резистор 10–22 Ом.</p>` : ''}
        <div class="beds">${BEDS.map(b => `<button data-b="${b}" class="${b === bed ? 'on' : ''}">${b} мм</button>`).join('')}</div>
        ${chk('split', expSplit, 'Разделить по цветам')}
        <div class="pr save"><button class="btn moss sm" id="save">${I('download')} Сохранить ${expFmt.toUpperCase()}</button><button class="btn ghost sm" id="share">${I('share')} Поделиться</button></div>
        ${orderEnabled() ? '<button class="btn ghost sm" id="order">Заказать готовую скульптуру</button>' : ''}`;
    },
  };
  // ── катушки в соплах: раскраска подбирается сама, форма и тень от неё не меняются
  let slotPick = null;
  const roleOf = (p, i) => p.tri && p.trim === i ? (last.d.bird ? 'птица' : 'отделка') : p.role === 'sup' ? 'опоры' : p.name.toLowerCase();
  const whoOn = (i) => last ? [...new Set(cur().look.parts.filter(p => p.slot === i || p.tri && p.trim === i).map(p => roleOf(p, i)))].join(', ') || 'не нужна' : '';
  const slotsHtml = (g) => `<div class="slots">${spools.map((id, i) => `<button data-s="${i}"><i ${id ? `style="background:${spoolHex(id)}"` : 'class="no"'}>${i + 1}</i><span><b><span>${id ? spoolName(id) : 'пусто'}</span>${g ? `<em data-g="${i}"></em>` : ''}</b><small>${id ? whoOn(i) : 'выбрать катушку'}</small></span></button>`).join('')}</div>`;
  const pickerHtml = () => `<p class="hint c">Сопло ${slotPick + 1}: какая катушка стоит?</p>
    <div class="spools">${Object.keys(SPOOLS).map(id => `<button data-c="${id}" class="${spools[slotPick] === id ? 'on' : ''}"><i style="background:${spoolHex(id)}"></i>${spoolName(id)}</button>`).join('')}<button data-c="" class="${spools[slotPick] ? '' : 'on'}"><i class="no"></i>пусто</button></div>`;
  const palsHtml = () => {
    const { list, auto, pal } = lookOf(last), dots = (p) => [...new Set([p.slot.wood, p.slot.leaf, p.slot.tip])].map(k => `<i style="background:${spoolHex(spools[k])}"></i>`).join('');
    return `<button class="chip ${P.pal === pal.id ? '' : 'on'}" data-p="">Авто · ${auto.name}</button>${list.map(p => `<button class="chip ${P.pal === p.id ? 'on' : ''}" data-p="${p.id}">${dots(p)}${p.name}</button>`).join('')}`;
  };
  const recolor = () => { if (!last) return; stage.setSpools(spools); stage.setParts(lookOf(last).parts); dressDio(); dressLamp(); if (item !== 'tree') pickItem(item); };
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
      $$('[data-s]', panel).forEach(c => c.onclick = () => { set({ style: c.dataset.s }); sync(); drawPanel(); schedule(0); });
      $('.shp.on', panel)?.scrollIntoView({ inline: 'center', block: 'nearest' });
      bind('lu', v => Math.round(v * 100) + ' %', v => set({ lush: v }), () => schedule(0));
      $('#seed', panel).onclick = () => $('#dice', el).click();
      $('#undo', panel)?.addEventListener('click', () => { const g = gone; gone = null; evoRun++; set(g); pinUi(); bred = bornKey(); drawPanel(); schedule(0); });
    },
    light: () => {
      $$('[data-l]', panel).forEach(b => b.onclick = () => { set({ lamp: b.dataset.l }); stage.setLampType(P.lamp); $$('[data-l]', panel).forEach(x => x.classList.toggle('on', x === b)); schedule(0); });
      bind('br', v => Math.round(v * 100) + ' %', v => { set({ bright: v }); stage.setBright(v); repaint(); });
      bind('lh', v => v + ' см', v => liveLamp({ y: v * 10 }), v => { set({ lampH: v }); schedule(0); });
      bind('dd', v => v + ' см', v => liveLamp({ z: v * 10, a: P.alpha }), v => { set({ Dcm: v }); schedule(0); });
      bind('al', v => v + '°', v => liveLamp({ a: v }), v => { set({ alpha: v }); schedule(0); });
      bind('be', v => v + '°', v => set({ beta: v }), () => schedule(0));
    },
    model: () => {
      bind('sz', v => v + ' см', v => { pose.scale = v / P.sizeCm; stage.setPose(pose.ang, pose.dx, pose.dz, pose.scale); }, v => { set({ sizeCm: v }); pose.scale = 1; schedule(0); });
      bind('tr', v => v + ' см', v => stage.setStretch(1 + (v - (P.trunkCm || 0)) * 10 / 200), v => { set({ trunkCm: v }); schedule(0); });
      bind('ro', v => v + '°', v => { pose.ang = v * Math.PI / 180; stage.setPose(pose.ang, pose.dx, pose.dz, 1); reqShadow(); });
      bind('pp', v => Math.round(geometry({ ...P, pos: v }, 3).objToWall / 10) + ' см', v => set({ pos: v }), () => schedule(0));
      $('#mNear', panel).onclick = () => stage.setView('model');
      $('#mReset', panel).onclick = () => { pose.ang = 0; stage.setPose(0, pose.dx, pose.dz, 1); set({ wordX: 0 }); reqShadow(); drawPanel(); schedule(0); hud('На месте'); };
    },
    scheme: () => { $('#sFull', panel).onclick = () => openScheme(!!dio); },
    dio: () => {
      const go2 = (v, fresh) => { set({ dio: { ...D(), ...v } }); if (fresh) cards = three(D()); growAround(true); drawPanel(); };
      $$('[data-m]', panel).forEach(b => b.onclick = () => go2({ ...cards[+b.dataset.m], on: true }));
      $('#dNew', panel).onclick = () => go2({ seed: rnd(), turn: D().turn + 3, on: true }, true);
      $('#dOff', panel).onclick = () => go2({ on: !D().on });
      $('#lNew', panel).onclick = () => { set({ lseed: rnd() }); growAround(true); hud('Растёт другой фонарь'); };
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
      wireSlots(); if (slotPick !== null) return; $$('[data-it]', panel).forEach(b => b.onclick = () => { pickItem(b.dataset.it); drawPanel(); });
      const it = cur(), look = it.look, k = it.k;      // сращиваем заранее: к нажатию «Сохранить» обычно готово, и вес считается уже без двойных стыков
      const fill = (parts) => {
        if (tool !== 'print' || !$('#wt', panel) || !last || cur().look !== look) return;
        const g = slotGrams(parts, k); $('#wt', panel).textContent = `≈ ${Math.round(g.reduce((a, b) => a + b, 0))} г`;
        $$('[data-g]', panel).forEach(e => { const v = g[+e.dataset.g]; e.textContent = v > 0 ? `${Math.max(1, Math.round(v))} г` : ''; });
      };
      solidOf(look, '3mf').then(fill, () => fill(look.parts)); if (expSplit && expFmt !== '3mf') solidOf(look, expFmt).catch(() => {});
      $$('[data-f]', panel).forEach(b => b.onclick = () => { expFmt = b.dataset.f; drawPanel(); });
      $$('[data-b]', panel).forEach(b => b.onclick = () => { bed = +b.dataset.b; ls.set(LS.bed, bed); si = sizeInfo(last.d); stage.setPlate(bed / si.k); drawPanel(); lastKey = null; schedule(0); });   // толщина ветвей считается под этот стол
      $('#split', panel).onchange = (e) => { expSplit = e.target.checked; drawPanel(); };
      $('#save', panel).onclick = () => doSave(cur()); $('#share', panel).onclick = () => doShare(cur());
      $('#order', panel)?.addEventListener('click', () => openOrder({
        word: projTitle(last.P), shapeName: styleName(last.P.style), angle: last.P.alpha, elevation: last.P.beta,
        match: Math.round(last.d.metrics.iou * 100) + '%', getStl: () => buildExport(last.d, lookOf(last).parts, spools, sizeInfo(last.d).k, baseName(), 'stl', { split: false })[0].data,
      }, { modal, closeModal, toast }));
      layers();
    },
  };
  // послойный просмотр, как в нарезке принтера: слой 0,2 мм, срез виден прямо на модели
  const ly = $('#ly', el), nLay = () => { const c = cur(); return Math.max(1, Math.round(c.si.y * c.k / 0.2)); };
  const layers = () => { ly.max = nLay(); if (!layers.on || +ly.value > nLay()) { ly.value = nLay(); layers.on = true; } drawLayer(); };
  const drawLayer = () => { const n = nLay(), v = +ly.value; $('#lyT', el).textContent = v; $('#lyS', el).textContent = `из ${n}\n${(v * 0.2).toFixed(1).replace('.', ',')} мм`; ly.style.setProperty('--p', v / n * 100 + '%'); stage.setSlice(v >= n ? null : v * 0.2 / si.k); };
  ly.addEventListener('input', () => { if (si) drawLayer(); });
  const pads = () => { stage.pad = { top: 110, bottom: (el.clientHeight - $('.dock', el).getBoundingClientRect().top + el.getBoundingClientRect().top) + 14 }; };
  const drawPanel = () => { panel.innerHTML = tool ? `<button class="grab" aria-label="Свернуть"></button>${PANELS[tool]()}` : ''; if (tool) { $('.grab', panel).onclick = () => open(null); WIRE[tool]?.(); } };
  const VIEW = { scheme: 'top', shadow: 'front', print: 'model' };
  const open = (t) => {
    const was = tool; slotPick = null; tool = t === tool ? null : t; cine++; el.classList.remove('cine');
    el.dataset.tool = tool || ''; $$('[data-t]', el).forEach(b => b.classList.toggle('on', b.dataset.t === tool));
    if (tool === 'print') item = was === 'dio' && dio ? 'dio' : 'tree'; panel.classList.toggle('on', !!tool); drawPanel(); pads();
    stage.setDims(tool === 'scheme');
    if (was === 'print') { item = 'tree'; stage.setItem(null); stage.setPlate(null); stage.setSlice(null); stage.setSup(false); layers.on = false; }
    if (tool === 'dio') growAround(true);
    if (was === 'shadow' && showErr) { showErr = false; repaint(); }
    if (tool === 'print' && si) { stage.setSup(true); pickItem(item); layers(); }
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
  let mode = null, st = null, lpTimer = 0, tapT = 0;
  const dragging = () => pts.size > 0 && mode && mode !== 'orbit' && mode !== 'cam' && mode !== 'look';
  const angOf = (a, b) => Math.atan2(b.y - a.y, b.x - a.x), distOf = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
  const snap = (ang) => { const deg = Math.round(((ang * 180 / Math.PI) % 360 + 540) % 360 - 180); return Math.abs(deg) <= 3 ? 0 : deg * Math.PI / 180; };
  const trunkTo = (tr) => { pose.trunk = Math.max(0, Math.min(20, Math.round(tr * 2) / 2)); stage.setStretch(1 + (pose.trunk - (P.trunkCm || 0)) * 10 / 200); hud(`Ствол ${pose.trunk} см`); };
  const trunkEnd = () => { stage.setStretch(1); if (pose.trunk !== undefined && pose.trunk !== P.trunkCm) { set({ trunkCm: pose.trunk }); schedule(0); } pose.trunk = undefined; };
  const end2 = () => {                // конец жеста двумя пальцами: размер/ствол → пересчёт; поворот остаётся «физическим»
    if (st && st.kind === 'lift') { trunkEnd(); return; }
    if (pose.scale !== 1) {
      const sz = Math.max(10, Math.min(30, Math.round(P.sizeCm * pose.scale)));
      pose.scale = 1; stage.setPose(pose.ang, pose.dx, pose.dz, 1);
      if (sz !== P.sizeCm) { set({ sizeCm: sz }); schedule(0); }
    }
    if (tool === 'model') drawPanel();
  };
  cw.addEventListener('pointerdown', (e) => {
    if (el.classList.contains('cine')) { cine++; el.classList.remove('cine'); }
    if (document.activeElement?.blur) document.activeElement.blur();
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); stage.pts = true;
    try { cw.setPointerCapture(e.pointerId); } catch (err) { /* */ }
    if (pts.size === 2) {
      clearTimeout(lpTimer);
      const [a, b] = [...pts.values()], m = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      // два пальца на ВЫБРАННОЙ модели — её размер и поворот; иначе — камера: ближе, сдвинуть, повернуть
      const onModel = last && stage.sel === 'model' && !stage.fp && (mode === 'model' || stage.pick(m.x, m.y) === 'model');
      if (!onModel) { mode = 'cam'; st = { dist: distOf(a, b), ang: angOf(a, b), ...m }; return; }
      mode = 'two'; st = { ang: angOf(a, b), dist: distOf(a, b), pAng: pose.ang, cy: m.y, trunk: P.trunkCm || 0, kind: null };
      return;
    }
    if (pts.size > 2) return;
    const hit = last && !stage.fp ? stage.pick(e.clientX, e.clientY) : null;
    st = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, hit, moved: false };
    const locked = tool === 'print' || tool === 'shadow' && hit !== 'wall';                  // в печати и «Тени» палец крутит вид
    if (stage.fp) { mode = 'look'; return; }
    if (!hit || locked || hit === 'model' && stage.sel !== 'model' || hit === 'wall' && tool !== 'shadow' && tool !== 'word' && stage.view3 !== 'scene') { mode = 'orbit'; return; }
    mode = hit === 'lift' ? 'lamp' : hit; if (hit === 'lamp' || hit === 'base') stage.select('lamp');
    Object.assign(st, { tp: stage.tablePoint(e.clientX, e.clientY), dx: pose.dx, dz: pose.dz, lamp: { ...stage.lampPos }, bright: P.bright || 1, pAng: pose.ang, trunk: P.trunkCm || 0 });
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
      const dCy = (a.y + b.y) / 2 - st.cy, dDist = distOf(a, b) - st.dist, dAng = Math.abs(angOf(a, b) - st.ang);
      if (!st.kind && Math.max(Math.abs(dCy), Math.abs(dDist), dAng * 80) > 18) st.kind = Math.abs(dCy) > 2 * Math.abs(dDist) && dAng < 0.25 ? 'lift' : 'turn';
      if (st.kind === 'lift') { trunkTo(st.trunk - dCy / 14); return; }
      if (!st.kind) return;
      pose.ang = snap(st.pAng + (angOf(a, b) - st.ang)); pose.scale = Math.max(10 / P.sizeCm, Math.min(30 / P.sizeCm, distOf(a, b) / st.dist));
      stage.setPose(pose.ang, pose.dx, pose.dz, pose.scale);
      hud(`Поворот ${Math.round(pose.ang * 180 / Math.PI)}° · размер ${Math.round(P.sizeCm * pose.scale)} см`);
      reqShadow(); return;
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
    if (mode === 'rot') {                // кольцо у подставки — поворот одним пальцем
      const tp = stage.tablePoint(e.clientX, e.clientY), c = stage.pivot.position; if (!tp || !st.tp) return;
      pose.ang = snap(st.pAng + Math.atan2(tp.z - c.z, tp.x - c.x) - Math.atan2(st.tp.z - c.z, st.tp.x - c.x));
      stage.setPose(pose.ang, pose.dx, pose.dz, pose.scale); hud(`Поворот ${Math.round(pose.ang * 180 / Math.PI)}°`); reqShadow(); return;
    }
    if (mode === 'rise') {               // стрелка над моделью — ствол длиннее или короче
      const c = stage.pivot.position, a = stage.verticalPoint(e.clientX, e.clientY, c.z), b = stage.verticalPoint(st.x, st.y, c.z); if (a && b) trunkTo(st.trunk + (a.y - b.y) / 10); return;
    }
    if (mode === 'lamp') {              // лампу вверх-вниз — стойка основания растёт, свет поднимается
      const hp = stage.verticalPoint(e.clientX, e.clientY, st.lamp.z), h0 = stage.verticalPoint(st.x, st.y, st.lamp.z);
      if (!hp || !h0) return;
      const y = Math.max(40, Math.min(300, Math.round((st.lamp.y + hp.y - h0.y) / 5) * 5));
      stage.setLamp(st.lamp.x, y, st.lamp.z); stage.setBright(stage.bright);
      lampOverride = { Lx: st.lamp.x, Ly: y, D: st.lamp.z, Wb: last.d.lamp.Wb };
      hud(`Лампа на высоте ${Math.round(y / 10)} см`); reqShadow(); return;
    }
    if (mode === 'wall') {              // слово по стене: вбок и вверх-вниз (вверх — модель выше на стволе)
      const wp = stage.wallPoint(e.clientX, e.clientY); if (!wp || !st.wp) return;
      st.wdx = wp.x - st.wp.x; st.wdy = Math.max(-((P.trunkCm || 0) * 10 / last.g.s0), wp.y - st.wp.y);
      stage.moveShadow(st.wdx, st.wdy);
      hud(`Слово: ${st.wdx > 0 ? '→' : '←'} ${Math.abs(Math.round(st.wdx / 10))} см · ${st.wdy >= 0 ? '↑' : '↓'} ${Math.abs(Math.round(st.wdy / 10))} см`); return;
    }
    const tp = stage.tablePoint(e.clientX, e.clientY); if (!tp || !st.tp) return;
    if (mode === 'model') {
      const c = stage.center, Lz = stage.lampPos.z;
      pose.dx = st.dx + tp.x - st.tp.x;
      pose.dz = Math.max(60 - c.z, Math.min(Lz - 120 - c.z, st.dz + tp.z - st.tp.z));   // между стеной и лампой
      stage.setPose(pose.ang, pose.dx, pose.dz, pose.scale);
      hud(`Объект: ${Math.round((c.z + pose.dz) / 10)} см от стены`); reqShadow();
    } else if (mode === 'base') {        // основание лампы — по полу; тень и свет сразу
      const c = stage.center, mz = c.z + pose.dz;
      const z = Math.max(Math.max(500, mz + 150), Math.min(2000, st.lamp.z + tp.z - st.tp.z));
      const wx = P.wordX || 0, maxX = Math.tan(60 * Math.PI / 180) * z;
      const x = Math.max(wx - maxX, Math.min(wx + maxX, st.lamp.x + tp.x - st.tp.x));
      stage.setLamp(x, st.lamp.y, z); stage.setBright(stage.bright);
      lampOverride = { Lx: x, Ly: st.lamp.y, D: z, Wb: last.d.lamp.Wb };
      hud(`Лампа: ${Math.round(z / 10)} см от стены · ${Math.round(Math.atan((x - wx) / z) * 180 / Math.PI)}°`); reqShadow();
    }
  });
  const up = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId); clearTimeout(lpTimer); if (!pts.size) { stage.pts = false; stage.wake(); }
    if (mode === 'two') { if (pts.size < 2) { end2(); mode = pts.size ? 'done' : null; } return; }
    if (mode === 'cam') { if (pts.size < 2) mode = pts.size ? 'done' : null; return; }
    if (mode === 'done') { if (!pts.size) mode = null; return; }
    if (st && !st.moved && mode !== 'look' && mode !== 'bright') {          // касание: выбрать модель, лампу или снять выбор; двойное по пустому — вся сцена
      const h = st.hit, now = Date.now(), dbl = now - tapT < 350; tapT = now;
      if (tool !== 'print' && tool !== 'shadow') {
        if (h === 'model') { stage.select('model'); if (dbl) stage.setView('model'); else hud('Кольцо — поворот · стрелка — ствол · предмет — по полу', 1800); }
        else if (h === 'lamp' || h === 'base' || h === 'lift') hud('Стрелка — высота · основание — по полу · удержать — яркость', 1800);
        else if (h !== 'rot' && h !== 'rise') { stage.select(null); if (dbl) stage.setView('scene'); }
      } else if (dbl) stage.setView(VIEW[tool]);
    } else if (mode === 'model' && st) { // новое место на полу → слово сдвигается по стене, модель пересчитывается
      const g = last.g, c = stage.center, D = g.D, Lx = g.lampX;
      const uOf = (x, z) => Lx + (x - Lx) * D / (D - z);
      const s0old = 1 - c.z / D, s0new = 1 - (c.z + pose.dz) / D;
      const wordX = Math.round((P.wordX || 0) + uOf(c.x + pose.dx, c.z + pose.dz) - uOf(c.x, c.z));
      const pos = Math.max(0, Math.min(1, P.pos + (s0old - s0new) / 0.3));
      // лампа стоит на месте: пересчитываем угол к новому центру слова
      const alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((Lx - wordX) / D) * 180 / Math.PI)));
      set({ wordX, pos, alpha }); schedule(0);
    } else if (mode === 'rise') trunkEnd();
    else if (mode === 'rot') { if (tool === 'model') drawPanel(); }
    else if (mode === 'lamp' && st && lampOverride) {
      set({ lampH: lampOverride.Ly / 10 }); schedule(0);   // новая высота света → модель перестраивается (ствол под неё)
    } else if (mode === 'base' && st && lampOverride) {
      const wx = P.wordX || 0, z = lampOverride.D;
      set({ Dcm: Math.max(50, Math.min(200, Math.round(z / 10))), alpha: Math.max(-60, Math.min(60, Math.round(Math.atan((lampOverride.Lx - wx) / z) * 180 / Math.PI))) });
      schedule(0);
    } else if (mode === 'wall' && st && st.wdx !== undefined) {
      const g = last.g, wordX = Math.round((P.wordX || 0) + st.wdx);
      const trunkCm = Math.max(0, Math.min(20, Math.round(((P.trunkCm || 0) + st.wdy * g.s0 / 10) * 2) / 2));
      // лампа стоит на месте — свет поворачивается к слову
      const alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((g.lampX - wordX) / g.D) * 180 / Math.PI)));
      set({ wordX, trunkCm, alpha }); schedule(0);
    } else if (mode === 'bright') { set({ bright: P.bright }); if (tool === 'light') drawPanel(); }
    if (!pts.size) { mode = null; st = null; }
  };
  cw.addEventListener('pointerup', up); cw.addEventListener('pointercancel', up);
  cw.addEventListener('wheel', (e) => { e.preventDefault(); stage.zoom(Math.exp(-e.deltaY * 0.0012)); }, { passive: false });

  $('#file', el).onchange = async (e) => { const f = e.target.files[0]; if (!f) return; set({ image: await shrinkImage(f), mode: 'image' }); sync(); if (tool === 'word') drawPanel(); schedule(0); };
  $('#gear', el).onclick = () => openMenu();
  sync(); pads();
  if (last && lastKey === keyOf()) { show(last, false); shownKey = shapeKey(); growAround(); } else schedule(0);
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
const keyOf = () => JSON.stringify({ ...P, dio: 0, lseed: 0 });      // макет и фонарь на дерево не влияют
const evolves = (style) => FAMILY[style] === 'sc';
const paramsOf = (m) => { const g = m.geom; return { style: P.style, marks: P.marks || 'rods', lush: P.lush, seed: P.seed, s0: g.s0, D: g.D, lampX: g.lampX, lampY: g.lampY, Wb: g.Wb, lampDiam: g.lampDiam, wordX: g.wordX, dilMM: m.dilMM, bed }; };
/* Отбор идёт сразу в нескольких потоках; первая удачная особь появляется в сцене, следующие её сменяют, если лучше. */
async function breed(my, alive, say, onBest) {
  const m = await buildInk(P), base = paramsOf(m), lanes = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1));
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
      onStep: (n, total, gen) => say(gen ? `отбор ${gen} из 2 · ${n}/${total}` : `рост ${n}/${total}`),
      onBest: (b, gen) => { if (b.out && b.out.d && b !== best) { best = b; tail = tail.then(() => onBest(b, { d: b.out.d, g: m.geom, P: { ...P } }, gen)); } } });
    await tail; if (!best && err && alive()) throw new Error(err);
  } finally { clearInterval(stop); all.forEach(w => w.terminate()); }
}
async function compute(prog) {
  const key = keyOf();
  const m = await buildInk(P);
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
function sizeInfo(d, bedMM = bed) {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const A of [d.pos, d.twigs, d.leaves, d.ped, d.sup || []]) for (let j = 0; j < A.length; j += 3) {
    const x = A[j], y = A[j + 1], z = A[j + 2];
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  const x = x1 - x0, y = y1 - Math.min(0, y0), z = z1 - z0;
  const k = Math.min(1, (bedMM - 8) / Math.max(x, z), (bedMM - 8) / y);
  return { x, y, z, k };
}
function printNote(m) {   // честная сводка самопроверки: есть ли места, которым не на что лечь
  if (!m.air && !(m.over > 2)) return (m.snaps ? '✓ Поддержки слайсера не нужны · голубые опоры снять после печати' : '✓ Печатается без поддержек') + (m.over ? ` · мелких нависаний ${m.over}` : '');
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
  const k = sizeInfo(last.d).k;
  const { svg, notes } = schemeSvg(last.g, last.d.pedInfo, last.P, k);
  if (mini) notes.push('Макет поставьте ровным краем вдоль стены: треугольный вырез на краю смотрит на фонарь. Дерево вставьте в круглое гнездо сверху.');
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
    <li>Цвета: в панели «Цвет» укажите, какие катушки стоят в соплах 1–4, — модель раскрасится сама. Все катушки одного вида: PETG с PLA не сцепляется.</li>
    <li>Печать: 3MF — одна модель, у каждой части свой цвет; «Печать C5» сама разложит цвета по соплам. Слой 0,2 мм. Дереву, кусту, бонсаю и ветке поддержки не нужны, голубые на экране опоры снимите после печати.</li></ol>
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
