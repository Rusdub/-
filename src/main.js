import '@fontsource/cormorant-garamond/500.css';
import '@fontsource/cormorant-garamond/600.css';
import './style.css';
import { previewMask, buildInk, FONTS, isArabic, geometry, isCarve } from './mask.js';
import { drawWall, drawMaskPreview } from './wall.js';
import { STYLES, GROUPS, I, KNOT, CORNER, divider } from './icons.js';
import { Viewer3D } from './viewer3d.js';
import { Stage3D } from './stage3d.js';
import { soupArea } from './stl.js';
import { buildExport, colorParts } from './export3d.js';
import { soupVolume } from './engine/parts.js';
import { schemeSvg } from './scheme.js';
import { saveToDownloads, shareFiles, dataUrlToBytes, isNative } from './native.js';
import { listProjects, saveProject, deleteProject, loadCurrent, saveCurrent } from './storage.js';
import { App } from '@capacitor/app';
import { orderEnabled, openOrder } from './order.js';

const VERSION = '1.9.0';
const DEFAULTS = {
  mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  style: 'tree', lush: 0.65, sizeCm: 18, seed: 7,
  alpha: 50, beta: 0, Dcm: 70, pos: 0.4, lamp: 'soft', marks: 'rods', wordX: 0, bright: 1, trunkCm: 6, lampH: 8, petalMode: 'edge',   // 50°: свет далеко от взгляда зрителя — буквы спереди не читаются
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

/* ───────── Студия: один экран, всё пальцем ─────────
   Палец на модели — двигать по столу. Два пальца — поворот (вращение) и размер (щипок).
   Палец на лампе — двигать лампу; удержать и вести вверх-вниз — яркость. Палец на пустом месте — осмотр сцены.
   Пока палец ведёт — тень меняется «по физике» от той же геометрии; отпустили — модель пересчитывается
   под новое положение (лампа, место, размер), и тень снова собирается в слово. */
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
  <div class="stage" id="stage">
    <canvas id="c3d"></canvas>
    <div class="pcbadge" id="pc"><b>—</b><span>тень совпадает</span></div>
    <div class="busy" id="busy"><i></i><span id="busyL">растёт…</span></div>
    <div class="ghud" id="hud"></div>
    <div class="lamps" id="lampTypes">
      <button data-l="point">${I('pos')}<span>Точечный</span></button>
      <button data-l="soft">${I('sun')}<span>Мягкий</span></button>
      <button data-l="spot">${I('lamp')}<span>Направленный</span></button>
    </div>
    <button class="fpbtn" id="fp" aria-label="Вид от первого лица">${I('eye')}<span>Глазами</span></button>
    <div class="gtip" id="tip">
      <div><b>Палец на модели</b> — двигать по полу</div>
      <div><b>Два пальца на модели</b> — повернуть · щипок — размер · вверх — ствол длиннее</div>
      <div><b>Щипок по пустому месту</b> — приблизить / отдалить · <b>«Глазами»</b> — вид от первого лица</div>
      <div><b>Основание лампы</b> — двигать по полу · <b>лампу</b> вверх-вниз — стойка растёт</div>
      <div><b>Удержать лампу</b> и вести — яркость · <b>палец на слове</b> — двигать слово</div>
      <div><b>Двойное касание модели</b> — вернуть на место</div>
      <small>коснитесь, чтобы начать</small>
    </div>
  </div>
  <div class="bottom st-bot">
    <button class="btn line" id="sch">${I('scheme')} Схема</button>
    <button class="btn line" id="shd">${I('image')} Тень</button>
    <button class="btn" id="stl">${I('download')} STL/OBJ/3MF</button>
  </div>`;
  wireBack(el);
  const stage = new Stage3D($('#c3d', el)), stageEl = $('#stage', el);
  window.__stage = stage;   // для автотестов
  stage.setBright(P.bright || 1);
  let alive = true, running = false, queued = false, tmr = null, growRaf = 0, shownKey = null, hudT = null;
  const pose = { ang: 0, dx: 0, dz: 0, scale: 1 };
  let lampOverride = null, curImg = null, curDark = null;
  leaveHook = () => { alive = false; clearTimeout(tmr); cancelAnimationFrame(growRaf); if (last) { try { last.snap = stage.snapshot(); } catch (e) { /* */ } } stage.dispose(); };
  const shapeKey = () => JSON.stringify([P.mode, P.text, P.font, P.image && P.image.length, P.style, P.seed, P.marks]);
  const hud = (text) => { const h = $('#hud', el); h.textContent = text; h.classList.add('on'); clearTimeout(hudT); hudT = setTimeout(() => h.classList.remove('on'), 1100); };
  if (ls.get('tenimeni.tip')) $('#tip', el).remove(); else $('#tip', el).onclick = (e) => { ls.set('tenimeni.tip', '1'); e.currentTarget.remove(); };

  const sync = () => {
    $$('#presets .chip[data-i]', el).forEach(c => c.classList.toggle('on', P.mode === 'text' && PRESETS[c.dataset.i].text === P.text));
    $$('#styles .chip', el).forEach(c => c.classList.toggle('on', c.dataset.s === P.style));
    $('#fontChip', el).innerHTML = `Шрифт: <b style="font-family:'${P.font}'">${FONT_SHORT[P.font] || P.font}</b>`;
    $('#imgChip', el).classList.toggle('on', P.mode === 'image');
    $$('#lampTypes button', el).forEach(b => b.classList.toggle('on', b.dataset.l === P.lamp));
  };
  $$('#lampTypes button', el).forEach(b => b.onclick = () => { set({ lamp: b.dataset.l }); stage.setLampType(P.lamp); sync(); hud(b.textContent.trim()); schedule(0); });
  stage.setLampType(P.lamp);
  // ── пересчёт модели (дебаунс + очередь: считается последнее состояние)
  const schedule = (ms = 220) => { clearTimeout(tmr); tmr = setTimeout(run, ms); };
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
  // ── тень: при «родной» позе — готовая двухслойная тень из расчёта, иначе — растр в потоке теней
  const paint = (img, dark, iou) => {
    if (!last || !alive) return;
    curImg = img; curDark = dark;
    stage.setShadow(img, dark, last.d.blurPx, last.g.wordX);
    const v = Math.round(iou * 100), b = $('#pc b', el);
    b.textContent = v + '%'; $('#pc', el).className = 'pcbadge ' + (iou >= 0.9 ? 'ok' : iou >= 0.75 ? 'wn' : 'bd');
  };
  const home = () => !pose.ang && !pose.dx && !pose.dz && !lampOverride;
  let shBusy = false, shPending = false;
  if (!shWorker) shWorker = new Worker(new URL('./engine/shadow.worker.js', import.meta.url), { type: 'module' });
  const reqShadow = () => {
    if (!last) return;
    if (home()) { shPending = false; paint(last.d.shadow, last.d.dark || null, last.d.metrics.iou); return; }
    if (shBusy) { shPending = true; return; }
    shBusy = true;
    shWorker.postMessage({ type: 'pose', ang: pose.ang, dx: pose.dx, dz: pose.dz, lamp: lampOverride });
  };
  shWorker.onmessage = (e) => { shBusy = false; if (alive && !home()) paint(e.data.img, null, e.data.iou); if (shPending) { shPending = false; reqShadow(); } };
  const show = (res, animate) => {
    const d = res.d;
    cancelAnimationFrame(growRaf);
    pose.dx = 0; pose.dz = 0; pose.scale = 1; lampOverride = null;
    if (animate) pose.ang = 0;
    stage.setModel(d, !animate && !!shownKey);
    stage.setPose(pose.ang, 0, 0, 1);
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx ? d.idx.slice() : null }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mode: d.carve ? 'carve' : 'mask', mask: d.mask.slice(), region: d.region ? d.region.slice() : null, rowLimit: d.rowLimit, R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    if (animate && d.birth) {         // рост: ствол → ветки к буквам → крона → лепестки; тень проявляется в конце
      stage.setGrow(0); paint(new Uint8Array(d.view.W * d.view.H), null, 0);
      const t0 = performance.now(), dur = 2600;
      const step = (now) => {
        if (!alive) return; const t = Math.min(1, (now - t0) / dur);
        stage.setGrow(t < 1 ? t * t * (3 - 2 * t) : 1.01);
        if (t < 1) growRaf = requestAnimationFrame(step); else reqShadow();
      };
      growRaf = requestAnimationFrame(step);
    } else { stage.setGrow(1.01); reqShadow(); }
    setTimeout(() => {
      if (!alive) return;
      try {
        const c = document.createElement('canvas'); drawWall(c, { img: d.shadow, dark: d.dark, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, cssW: 480, cssH: 320 });
        res.shadowPng = c.toDataURL('image/png');
        const t = document.createElement('canvas'); t.width = 240; t.height = 160; t.getContext('2d').drawImage(c, 0, 0, 240, 160);
        saveProject({ ...res.P }, t.toDataURL('image/jpeg', 0.72), { iou: d.metrics.iou });
      } catch (e) { /* */ }
    }, 200);
  };

  // ── жесты
  const pts = new Map();
  let mode = null, st = null, lpTimer = 0, lastTap = 0;
  const angOf = (a, b) => Math.atan2(b.y - a.y, b.x - a.x), distOf = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
  const end2 = () => {                // конец жеста двумя пальцами: размер/ствол → пересчёт; поворот остаётся «физическим»
    if (st && st.kind === 'lift') { stage.setStretch(1); if (pose.trunk !== undefined && pose.trunk !== P.trunkCm) { set({ trunkCm: pose.trunk }); schedule(0); } pose.trunk = undefined; return; }
    if (pose.scale !== 1) {
      const sz = Math.max(10, Math.min(30, Math.round(P.sizeCm * pose.scale)));
      pose.scale = 1; stage.setPose(pose.ang, pose.dx, pose.dz, 1);
      if (sz !== P.sizeCm) { set({ sizeCm: sz }); schedule(0); }
    }
  };
  stageEl.addEventListener('pointerdown', (e) => {
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 2) {
      clearTimeout(lpTimer); stage.controls.enabled = false;
      const [a, b] = [...pts.values()];
      // щипок по пустому месту — камера (приблизить/отдалить), по модели — жесты модели
      const onModel = mode === 'model' || stage.pick((a.x + b.x) / 2, (a.y + b.y) / 2) === 'model';
      if (!onModel || !last) { mode = 'cam'; st = { dist: distOf(a, b) }; return; }
      mode = 'two'; st = { ang: angOf(a, b), dist: distOf(a, b), pAng: pose.ang, cy: (a.y + b.y) / 2, trunk: P.trunkCm || 0, kind: null };
      return;
    }
    if (pts.size > 2 || !last) return;
    const hit = stage.pick(e.clientX, e.clientY);
    if (!hit) { if (stage.fp) { mode = 'look'; st = { x: e.clientX, y: e.clientY }; stage.controls.enabled = false; return; } mode = 'orbit'; stage.controls.enabled = true; return; }
    stage.controls.enabled = false; mode = hit;
    st = { x: e.clientX, y: e.clientY, tp: stage.tablePoint(e.clientX, e.clientY), dx: pose.dx, dz: pose.dz, lamp: { ...stage.lampPos }, bright: P.bright || 1, moved: false };
    try { stageEl.setPointerCapture(e.pointerId); } catch (err) { /* */ }
    if (hit === 'wall') st.wp = stage.wallPoint(e.clientX, e.clientY);
    if (hit === 'lamp') st.lampY = stage.lamp.position && stage.lampPos.y;
    if (hit === 'lamp') lpTimer = setTimeout(() => { if (st && !st.moved && mode === 'lamp') { mode = 'bright'; hud('Яркость: ведите вверх-вниз'); navigator.vibrate?.(12); } }, 450);
  }, { capture: true });
  stageEl.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (mode === 'cam' && pts.size >= 2) {
      const [a, b] = [...pts.values()], dd = distOf(a, b);
      stage.zoom(dd / Math.max(1, st.dist)); st.dist = dd; return;
    }
    if (mode === 'look' && st) { stage.look(e.clientX - st.x, e.clientY - st.y); st.x = e.clientX; st.y = e.clientY; return; }
    if (mode === 'two' && pts.size >= 2) {
      const [a, b] = [...pts.values()];
      const dCy = (a.y + b.y) / 2 - st.cy, dDist = distOf(a, b) - st.dist, dAng = Math.abs(angOf(a, b) - st.ang);
      if (!st.kind && Math.max(Math.abs(dCy), Math.abs(dDist), dAng * 80) > 18) st.kind = Math.abs(dCy) > 2 * Math.abs(dDist) && dAng < 0.25 ? 'lift' : 'turn';
      if (st.kind === 'lift') {          // два пальца вверх — ствол растёт, модель поднимается
        const tr = Math.max(0, Math.min(20, Math.round((st.trunk - dCy / 14) * 2) / 2));
        pose.trunk = tr; stage.setStretch(1 + (tr - (P.trunkCm || 0)) * 10 / 200);
        hud(`Ствол ${tr} см`); return;
      }
      if (!st.kind) return;
      let ang = st.pAng - (angOf(a, b) - st.ang);
      const deg = Math.round(((ang * 180 / Math.PI) + 540) % 360 - 180);
      ang = Math.abs(deg) <= 3 ? 0 : deg * Math.PI / 180;
      pose.ang = ang; pose.scale = Math.max(10 / P.sizeCm, Math.min(30 / P.sizeCm, distOf(a, b) / st.dist));
      stage.setPose(pose.ang, pose.dx, pose.dz, pose.scale);
      hud(`Поворот ${Math.round(pose.ang * 180 / Math.PI)}° · размер ${Math.round(P.sizeCm * pose.scale)} см`);
      reqShadow(); return;
    }
    if (!st || (mode !== 'model' && mode !== 'lamp' && mode !== 'base' && mode !== 'bright' && mode !== 'wall')) return;
    if (Math.hypot(e.clientX - st.x, e.clientY - st.y) > 6) { st.moved = true; if (mode === 'lamp') clearTimeout(lpTimer); }
    if (!st.moved) return;
    if (mode === 'bright') {
      const b = Math.max(0.3, Math.min(1.8, st.bright + (st.y - e.clientY) / 220));
      P.bright = b; stage.setBright(b); if (curImg) stage.setShadow(curImg, curDark, last.d.blurPx, last.g.wordX);
      hud(`Яркость ${Math.round(b * 100)} %`); return;
    }
    if (mode === 'lamp') {              // лампу вверх-вниз — стойка основания растёт, свет поднимается
      const hp = stage.verticalPoint(e.clientX, e.clientY, st.lamp.z), h0 = stage.verticalPoint(st.x, st.y, st.lamp.z);
      if (!hp || !h0) return;
      const y = Math.max(40, Math.min(300, Math.round((st.lamp.y + 0.5 * (hp.y - h0.y)) / 5) * 5));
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
    pts.delete(e.pointerId); clearTimeout(lpTimer);
    if (mode === 'two') { if (pts.size < 2) { end2(); mode = pts.size ? 'done' : null; } return; }
    if (mode === 'cam') { if (pts.size < 2) mode = pts.size ? 'done' : null; if (!pts.size) stage.controls.enabled = !stage.fp; return; }
    if (mode === 'done') { if (!pts.size) mode = null; return; }
    if (mode === 'model' && st) {
      if (!st.moved) {                    // двойное касание — вернуть на «родное» место и угол
        const now = Date.now();
        if (now - lastTap < 450) { pose.ang = 0; stage.setPose(0, pose.dx, pose.dz, 1); reqShadow(); hud('На месте'); }
        lastTap = now;
      } else {                            // новое место на столе → слово сдвигается по стене, модель пересчитывается
        const g = last.g, c = stage.center, D = g.D, Lx = g.lampX;
        const uOf = (x, z) => Lx + (x - Lx) * D / (D - z);
        const s0old = 1 - c.z / D, s0new = 1 - (c.z + pose.dz) / D;
        const wordX = Math.round((P.wordX || 0) + uOf(c.x + pose.dx, c.z + pose.dz) - uOf(c.x, c.z));
        const pos = Math.max(0, Math.min(1, P.pos + (s0old - s0new) / 0.3));
        // лампа стоит на месте: пересчитываем угол к новому центру слова
        const alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((Lx - wordX) / D) * 180 / Math.PI)));
        set({ wordX, pos, alpha }); schedule(0);
      }
    } else if (mode === 'lamp' && st && st.moved && lampOverride) {
      set({ lampH: lampOverride.Ly / 10 }); schedule(0);   // новая высота света → модель перестраивается (ствол под неё)
    } else if (mode === 'base' && st && st.moved && lampOverride) {
      const wx = P.wordX || 0, z = lampOverride.D;
      set({ Dcm: Math.max(50, Math.min(200, Math.round(z / 10))), alpha: Math.max(-60, Math.min(60, Math.round(Math.atan((lampOverride.Lx - wx) / z) * 180 / Math.PI))) });
      schedule(0);
    } else if (mode === 'wall' && st && st.moved && st.wdx !== undefined) {
      const g = last.g, wordX = Math.round((P.wordX || 0) + st.wdx);
      const trunkCm = Math.max(0, Math.min(20, Math.round(((P.trunkCm || 0) + st.wdy * g.s0 / 10) * 2) / 2));
      // лампа стоит на месте — свет поворачивается к слову
      const alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((g.lampX - wordX) / g.D) * 180 / Math.PI)));
      set({ wordX, trunkCm, alpha }); schedule(0);
    } else if (mode === 'bright') set({ bright: P.bright });
    if (!pts.size) { mode = null; st = null; stage.controls.enabled = !stage.fp; }
  };
  stageEl.addEventListener('pointerup', up); stageEl.addEventListener('pointercancel', up);

  // ── слово, пресеты, шрифт, картинка, форма
  $('#text', el).oninput = (e) => { set({ text: e.target.value, mode: 'text' }); sync(); schedule(450); };
  $$('#presets .chip[data-i]', el).forEach(c => c.onclick = () => { const t = PRESETS[c.dataset.i].text; set({ text: t, mode: 'text', font: P.font === 'Montserrat' ? 'Amiri' : P.font }); $('#text', el).value = t; sync(); schedule(0); });
  $('#fontChip', el).onclick = () => { const i = FONTS.findIndex(f => f.id === P.font); set({ font: FONTS[(i + 1) % FONTS.length].id, mode: 'text' }); sync(); schedule(150); };
  $('#imgChip', el).onclick = () => $('#file', el).click();
  $('#file', el).onchange = async (e) => { const f = e.target.files[0]; if (!f) return; set({ image: await shrinkImage(f), mode: 'image' }); $('#text', el).value = ''; sync(); schedule(0); };
  $$('#styles .chip', el).forEach(c => c.onclick = () => { set({ style: c.dataset.s }); sync(); schedule(0); });
  $('#gear', el).onclick = () => openSettings(() => { sync(); schedule(0); });
  $('#sch', el).onclick = () => openTopView(() => schedule(0));
  $('#shd', el).onclick = () => openShadowView();
  $('#stl', el).onclick = () => { if (last) go('export', { mode: 'colors' }); };
  $('#fp', el).onclick = (e) => { const on = !stage.fp; stage.setFirstPerson(on); e.currentTarget.classList.toggle('on', on); hud(on ? 'Вид от первого лица · палец — осмотреться · щипок — ближе' : 'Обычный вид'); };
  sync();
  if (last && lastKey === keyOf()) { shownKey = shapeKey(); show(last, false); } else schedule(0);
  document.fonts.ready.then(() => { if (alive && !last) schedule(0); });
}

/** «Схема»: вид сверху — лампа и объект перетаскиваются пальцем, положение сразу идёт в генератор */
function openTopView(onChange) {
  if (!last) return;
  const m = modal(`<h2>Схема · вид сверху</h2>${divider()}
    <svg id="tv" viewBox="0 0 360 420" style="width:100%;touch-action:none;border:1px solid var(--line);border-radius:14px;background:var(--card)"></svg>
    <p class="hint" id="tvInfo" style="text-align:center"></p>
    <p class="hint" style="text-align:center">Тяните лампу или объект. Модель пересчитается, как только отпустите.</p>
    <button class="btn ghost" id="tvMore" style="width:100%;margin-top:6px">Подробная схема установки</button>
    <button class="btn" id="mc" style="width:100%;margin-top:8px">Готово</button>`);
  const svg = $('#tv', m);
  const st = { D: P.Dcm * 10, alpha: P.alpha, pos: P.pos, wordX: P.wordX || 0 };
  const geo = () => { const s0 = 0.6 - 0.3 * st.pos, Lx = st.wordX + st.D * Math.tan(st.alpha * Math.PI / 180); return { s0, Lx, ox: Lx + s0 * (st.wordX - Lx), oz: st.D * (1 - s0) }; };
  const k = 0.17, X = (x) => 180 + x * k, Y = (z) => 30 + z * k;     // мм → точки схемы
  const draw = () => {
    const g = geo(), rO = Math.max(8, (last.d.pedInfo.rx || 80) * k);
    svg.innerHTML = `<rect x="0" y="18" width="360" height="10" style="fill:var(--line2)"/>
      <rect x="${X(st.wordX) - 40}" y="26" width="80" height="4" style="fill:var(--ink)"/>
      <text x="8" y="14" font-size="11" style="fill:var(--quiet)">СТЕНА</text>
      <path d="M${X(g.Lx)} ${Y(st.D)} L${X(st.wordX) - 40} 28 M${X(g.Lx)} ${Y(st.D)} L${X(st.wordX) + 40} 28" style="stroke:var(--copper)" stroke-dasharray="5 4"/>
      <circle cx="${X(g.ox)}" cy="${Y(g.oz)}" r="${rO}" style="fill:#7a5034;stroke:var(--copper)" stroke-width="2"/>
      <circle cx="${X(g.Lx)}" cy="${Y(st.D)}" r="14" fill="#ffe7a8" style="stroke:var(--copper)" stroke-width="3"/>
      <text x="${X(g.Lx)}" y="${Y(st.D) + 30}" font-size="12" text-anchor="middle" style="fill:var(--copper)">лампа</text>`;
    $('#tvInfo', m).innerHTML = `Лампа — стена <b>${Math.round(st.D / 10)} см</b> · угол <b>${st.alpha}°</b> · объект в <b>${Math.round(g.oz / 10)} см</b> от стены`;
  };
  let drag = null;
  const pt = (e) => { const r = svg.getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width * 360, y: (e.clientY - r.top) / r.height * 420 }; };
  svg.addEventListener('pointerdown', (e) => {
    const p = pt(e), g = geo();
    drag = Math.hypot(p.x - X(g.Lx), p.y - Y(st.D)) < Math.hypot(p.x - X(g.ox), p.y - Y(g.oz)) ? 'lamp' : 'obj';
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener('pointermove', (e) => {
    if (!drag) return; const p = pt(e), mx = (p.x - 180) / k, mz = (p.y - 30) / k;
    if (drag === 'lamp') { st.D = Math.max(500, Math.min(2000, mz)); st.alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((mx - st.wordX) / st.D) * 180 / Math.PI))); }
    else {           // объект — на луче от лампы к стене: двигаем вдоль луча (расстояние) и вбок (слово сдвигается)
      const g = geo(), s0 = Math.max(0.3, Math.min(0.6, 1 - mz / st.D));
      st.pos = (0.6 - s0) / 0.3;
      const u = g.Lx + (mx - g.Lx) / s0;        // куда луч через новую точку попадает на стене
      st.wordX = Math.round(Math.max(-600, Math.min(600, u)));
      st.alpha = Math.max(-60, Math.min(60, Math.round(Math.atan((g.Lx - st.wordX) / st.D) * 180 / Math.PI)));
    }
    draw();
  });
  const end = () => { if (!drag) return; drag = null; set({ Dcm: Math.round(st.D / 10), alpha: st.alpha, pos: Math.round(st.pos * 100) / 100, wordX: st.wordX }); onChange(); };
  svg.addEventListener('pointerup', end); svg.addEventListener('pointercancel', end);
  $('#tvMore', m).onclick = () => openScheme();
  $('#mc', m).onclick = () => closeModal();
  draw();
}

/** «Тень»: стена спереди крупно, процент, подсветка лишней тени, поделиться картинкой */
function openShadowView() {
  if (!last) return;
  const d = last.d;
  const m = modal(`<h2>Тень на стене</h2>${divider()}
    <canvas id="sv" style="width:100%;height:240px;display:block;border-radius:14px"></canvas>
    <div class="match"><small>Совпадение тени:</small><div class="pc">${Math.round(d.metrics.iou * 100)}%</div></div>
    <div class="legend"><span><i style="background:#eb3a2d"></i>лишняя тень</span><span><i style="background:#3c96e6"></i>не хватает тени</span></div>
    <div class="row" style="display:flex;gap:8px;margin-top:12px"><button class="btn ghost" id="svErr" style="flex:1">Показать ошибки</button><button class="btn" id="svShare" style="flex:1">${I('share')} Поделиться</button></div>`);
  let err = false;
  const draw = () => drawWall($('#sv', m), { img: d.shadow, dark: d.dark, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, err: d.err, errVC: d.errVC, errSub: d.sub, showErr: err });
  setTimeout(draw, 30);
  $('#svErr', m).onclick = () => { err = !err; $('#svErr', m).textContent = err ? 'Скрыть ошибки' : 'Показать ошибки'; draw(); };
  $('#svShare', m).onclick = async () => {
    try { const png = dataUrlToBytes($('#sv', m).toDataURL('image/png')); await shareFiles([{ name: baseName() + '_ten.png', data: png, mime: 'image/png' }], `Тень Имени: «${projTitle(last.P)}»`); }
    catch (e) { if (!/cancel/i.test(String(e.message || e))) toast('Не удалось: ' + (e.message || e)); }
  };
}

function openSettings(onChange) {
  const g = geometry(P, 3);
  const m = modal(`<h2>Настройки</h2>${divider()}
    <div class="sl"><div class="row"><span>Размер объекта</span><b id="sV">${P.sizeCm} см</b></div><input type="range" id="sz" min="10" max="30" step="1" value="${P.sizeCm}"></div>
    <div class="sl"><div class="row"><span>${isCarve(P.style) ? 'Узор (прячет слово)' : 'Пышность'}</span><b id="lV">${Math.round(P.lush * 100)} %</b></div><input type="range" id="lu" min="0" max="1" step="0.05" value="${P.lush}"></div>
    <div class="sl"><div class="row"><span>Высота света (лампа ниже надписи)</span><b id="bV">${P.beta}°</b></div><input type="range" id="be" min="0" max="25" step="1" value="${P.beta}"></div>
    <div class="sl"><div class="row"><span>Лампа — стена</span><b id="dV">${P.Dcm} см</b></div><input type="range" id="dd" min="50" max="200" step="5" value="${P.Dcm}"></div>
    <div class="sl"><div class="row"><span>Объект от стены</span><b id="pV">${Math.round(g.objToWall / 10)} см</b></div><input type="range" id="pp" min="0" max="1" step="0.05" value="${1 - P.pos}"></div>
    <div class="sl"><div class="row"><span>Высота лампы (стойка основания)</span><b id="hV">${P.lampH ?? 8} см</b></div><input type="range" id="lh" min="4" max="30" step="1" value="${P.lampH ?? 8}"></div>
    ${['tree', 'bush', 'bonsai', 'branch'].includes(P.style) ? `<div class="label">Лепестки</div>
    <div class="menu"><div class="seg"><button data-pm="edge" class="${(P.petalMode || 'edge') === 'edge' ? 'on' : ''}">Почти ребром — лёгкие</button><button data-pm="face" class="${P.petalMode === 'face' ? 'on' : ''}">Лицом к свету — тень полнее</button></div></div>` : ''}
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
  bind('lu', v => { upd({ lush: v }); $('#lV', m).textContent = Math.round(v * 100) + ' %'; });
  bind('be', v => { upd({ beta: v }); $('#bV', m).textContent = v + '°'; });
  bind('dd', v => { upd({ Dcm: v }); $('#dV', m).textContent = v + ' см'; $('#pV', m).textContent = Math.round(geometry(P, 3).objToWall / 10) + ' см'; });
  bind('pp', v => { upd({ pos: Math.round((1 - v) * 20) / 20 }); $('#pV', m).textContent = Math.round(geometry(P, 3).objToWall / 10) + ' см'; });
  bind('lh', v => { upd({ lampH: v }); $('#hV', m).textContent = v + ' см'; });
  $$('[data-pm]', m).forEach(b => b.onclick = () => { upd({ petalMode: b.dataset.pm }); $$('[data-pm]', m).forEach(x => x.classList.toggle('on', x === b)); });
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
  const params = { style: P.style, marks: P.marks || 'rods', lush: P.lush, seed: P.seed, s0: g.s0, D: g.D, lampX: g.lampX, lampY: g.lampY, Wb: g.Wb, lampDiam: g.lampDiam, wordX: g.wordX, dilMM: m.dilMM, petalMode: P.petalMode || 'edge' };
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
let expFmt = 'stl', expSplit = true;
function partGrams(soup, k) {   // 3 стенки 1,2 мм + 15 % заполнения, PETG 1,27 г/см³
  const V = Math.abs(soupVolume(soup)) / 1000 * k ** 3, A = soupArea(soup) / 100 * k * k, sh = Math.min(V, A * 0.12);
  return Math.max(1, Math.round((sh + 0.15 * (V - sh)) * 1.27));
}
function exportScreen(el, opts) {
  if (!last) { go('home'); return; }
  if (opts.fmt) expFmt = opts.fmt;
  const draw = () => {
    const d = last.d, si = sizeInfo(d), gr = grams(d, si.k), nm = baseName();
    const parts = colorParts(d), ext = expFmt === '3mf' ? '3mf' : expFmt;
    const pic = last.snap || './img/obj_' + last.P.style + '.jpg';
    const files = expFmt === 'stl'
      ? (expSplit ? parts.map(p => ({ n: `${nm}_${p.key}.stl`, p })) : [{ n: `${nm}.stl` }])
      : expFmt === 'obj' ? [{ n: `${nm}.obj`, sub: expSplit ? 'объекты по цветам + цвета вершин' : 'одна сетка' }, { n: `${nm}.mtl`, sub: 'цвета материалов' }]
      : [{ n: `${nm}.3mf`, sub: expSplit ? `${parts.length} объекта с цветами — слайсер разложит по филаментам` : 'одна сетка' }];
    el.innerHTML = `${topbar('<span class="serif">Тень Имени</span><small>Экспорт модели</small>', 0, `<span class="ib">${I('checkHex')}</span>`)}
    <div class="scroll">
      <div class="exp-h"><h2>Готово к печати</h2>${divider()}<p>Модель сразу разделена по цветам печати.<br>Выберите формат.</p></div>
      <div class="menu"><div class="seg fmt">${['stl', 'obj', '3mf'].map(f => `<button data-f="${f}" class="${f === expFmt ? 'on' : ''}">${f.toUpperCase()}</button>`).join('')}</div></div>
      <div class="opt on" style="cursor:default"><div class="pic"><img src="${pic}" alt=""></div><div>
        <span class="pill c">${expSplit ? 'по цветам' : 'одним телом'}</span><h3>${expSplit ? `${parts.length} цвета` : 'Один цвет'}</h3>
        <div class="swatches">${parts.map(p => `<span title="${p.name}"><i style="background:rgb(${p.color.join(',')})"></i>${p.name} · ≈ ${partGrams(p.soup, si.k)} г</span>`).join('')}</div>
        ${files.map(f => `<div class="file">${I(f.p ? 'fileLines' : 'file')}<div>${f.n}<small>${f.p ? `${f.p.name} · ≈ ${partGrams(f.p.soup, si.k)} г PETG` : f.sub || `≈ ${gr.all} г PETG`}</small></div></div>`).join('')}
      </div></div>
      <label class="hint" style="display:flex;gap:8px;align-items:center;margin:6px 2px 10px"><input type="checkbox" id="split" ${expSplit ? 'checked' : ''}> Разделить по цветам (ствол, ветви, лепестки, подставка)</label>
      <div class="inforow">
        <div>${I('ruler')}<div><small>Размер</small><b>${sizeStr(si).replace(' см', '')}<br>см</b></div></div>
        <div>${I('scale')}<div><small>Вес</small><b>≈ ${gr.all} г<br>PETG</b></div></div>
        <div>${I('bed')}<div><small>Стол</small><b>${bed} × ${bed}<br>мм</b></div></div>
      </div>
      ${d.sc ? `<p class="hint">${d.metrics.form === 'bush' ? `Куст: ${d.metrics.trunks} стеблей (L-система)` : `Дерево: ствол ⌀${(d.metrics.rTrunk * 2 * si.k).toFixed(1)} мм + ${d.metrics.limbs} ветви`} · ${d.metrics.nodes} узлов · ${d.metrics.nLeaves} лепестков · совпадение тени ${Math.round(d.metrics.iou * 100)} %</p>` : ''}
      <div class="label">Стол принтера${si.k < 1 ? `<b>масштаб ${Math.round(si.k * 100)}%</b>` : '<b>1:1</b>'}</div>
      <div class="beds">${BEDS.map(b => `<button data-b="${b}" class="${b === bed ? 'on' : ''}">${b} мм</button>`).join('')}</div>
      <p class="hint">Модель автоматически подгоняется под стол, расстояния в схеме установки пересчитываются.</p>
    </div>
    <div class="bottom"><button class="btn moss" id="save">${I('download')} Сохранить ${ext.toUpperCase()}</button><button class="btn line" id="share" style="flex:.7;justify-content:center">${I('share')} Поделиться</button></div>
    ${orderEnabled() ? `<div class="bottom" style="padding-top:0"><button class="btn ghost serif" id="order">Заказать готовую скульптуру</button></div>` : ''}`;
    wireBack(el);
    $$('[data-f]', el).forEach(b => b.onclick = () => { expFmt = b.dataset.f; draw(); });
    $('#split', el).onchange = (e) => { expSplit = e.target.checked; draw(); };
    $$('.beds button', el).forEach(b => b.onclick = () => { bed = +b.dataset.b; ls.set(LS.bed, bed); draw(); });
    $('#save', el).onclick = () => doSave();
    $('#share', el).onclick = () => doShare();
    $('#order', el)?.addEventListener('click', () => openOrder({
      word: projTitle(last.P), shapeName: styleName(last.P.style), angle: last.P.alpha, elevation: last.P.beta,
      match: Math.round(last.d.metrics.iou * 100) + '%', getStl: () => buildExport(last.d, sizeInfo(last.d).k, baseName(), 'stl', false)[0].data,
    }, { modal, closeModal, toast }));
  };
  draw();
}
function filesFor() { return buildExport(last.d, sizeInfo(last.d).k, baseName(), expFmt, expSplit); }
async function doSave() {
  if (!last) return;
  try {
    const files = filesFor();
    toast('Сохраняю…');
    const r = await saveToDownloads(files);
    toast(`Сохранено в ${r.where}: ${files.map(f => f.name).join(', ')}`, 4500);
  } catch (e) { toast('Не удалось сохранить: ' + (e.message || e), 5000); }
}
async function doShare() {
  if (!last) return;
  try {
    const png = last.shadowPng ? dataUrlToBytes(last.shadowPng) : null;
    const files = [...(png ? [{ name: baseName() + '_ten.png', data: png, mime: 'image/png' }] : []), ...filesFor()];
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
