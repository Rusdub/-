import './style.css';
import { buildInk, previewMask, FONTS, isArabic, geometry } from './mask.js';
import { drawWall, drawMaskPreview } from './wall.js';
import { STYLES, LAMP_ICONS } from './icons.js';
import { Viewer3D } from './viewer3d.js';
import { buildStlFiles, soupArea } from './stl.js';
import { schemeSvg } from './scheme.js';
import { saveToDownloads, shareFiles, dataUrlToBytes, isNative } from './native.js';
import { listProjects, saveProject, deleteProject, loadCurrent, saveCurrent } from './storage.js';
import { App } from '@capacitor/app';

const DEFAULTS = {
  mode: 'text', text: 'الله', font: 'Amiri', image: null, imgThreshold: 128, imgInvert: false,
  style: 'tree', lush: 0.6, sizeCm: 20, seed: 7,
  alpha: 20, beta: 0, Dcm: 90, pos: 0.4, lamp: 'soft',
};
const PRESETS = [
  { label: 'Аллах', text: 'الله' }, { label: 'Бисмиллях', text: 'بسم الله' }, { label: 'Мухаммад', text: 'محمد' },
  { label: 'Марьям', text: 'مريم' }, { label: 'Имя', text: '' },
];
const STEPS = ['Тень', 'Объект', 'Свет', 'Результат'];
const BED = 256;

let P = { ...DEFAULTS, ...(loadCurrent() || {}) };
let step = 0;
const app = document.getElementById('app');
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function set(patch) { Object.assign(P, patch); saveCurrent(P); }

app.innerHTML = `
<header class="top"><h1>ТЕНЬ ИМЕНИ<small>свет → объект → тень</small></h1><button class="iconbtn" id="projBtn">Проекты</button></header>
<nav class="steps">${STEPS.map((s, i) => `<button data-i="${i}"><b>${i + 1}</b>${s}</button>`).join('')}</nav>
<main id="screen"></main>
<footer class="bar"><button class="btn ghost" id="back">Назад</button><button class="btn" id="next">Далее</button></footer>`;
$$('nav.steps button').forEach(b => b.onclick = () => go(+b.dataset.i));
$('#back').onclick = () => go(step - 1);
$('#next').onclick = () => go(step + 1);
$('#projBtn').onclick = openProjects;

let leaveHook = null;
function go(i) {
  if (i < 0 || i > 3) return;
  if (leaveHook) { leaveHook(); leaveHook = null; }
  step = i;
  $$('nav.steps button').forEach((b, k) => { b.classList.toggle('on', k === i); b.classList.toggle('done', k < i); });
  $('#back').style.visibility = i === 0 ? 'hidden' : 'visible';
  $('#next').style.display = i === 3 ? 'none' : '';
  $('#next').textContent = i === 2 ? 'Построить объект →' : 'Далее →';
  const scr = $('#screen'); scr.scrollTop = 0;
  [screenShadow, screenObject, screenLight, screenResult][i](scr);
}

/* ───────────── 1. ТЕНЬ ───────────── */
function screenShadow(el) {
  el.innerHTML = `
  <section class="card">
    <div class="seg"><button data-m="text">Слово</button><button data-m="image">Картинка</button></div>
    <div id="textBox">
      <input type="text" id="text" dir="auto" placeholder="Введите слово или имя" value="${esc(P.text)}">
      <div class="chips">${PRESETS.map((p, i) => `<span class="chip" data-i="${i}">${p.label}${p.text ? `<span class="ar">${p.text}</span>` : ''}</span>`).join('')}</div>
    </div>
    <div id="imgBox">
      <div class="filebtn"><img id="imgThumb" alt=""><button class="btn ghost" id="pickImg">Выбрать картинку…</button></div>
      <input type="file" id="file" accept="image/*" hidden>
      <label class="f">Порог чёрного <span class="v" id="thrV"></span></label>
      <input type="range" id="thr" min="20" max="235" step="1" value="${P.imgThreshold}">
      <label class="toggle"><input type="checkbox" id="inv" ${P.imgInvert ? 'checked' : ''}> Тень — светлые места</label>
      <p class="hint">Подойдёт чёрный рисунок или надпись на белом фоне. Тень = тёмные места.</p>
    </div>
  </section>
  <section class="card" id="fontCard"><h3>Шрифт</h3>
    <div class="grid2">${FONTS.map(f => `<div class="pick" data-f="${f.id}"><div class="sample" style="font-family:'${f.id}';font-weight:${f.weight}"></div><div class="nm">${f.name}</div><div class="sub">${f.note}</div></div>`).join('')}</div>
    <p class="hint" id="fontHint"></p>
  </section>
  <section class="card"><h3>Так будет на стене</h3>
    <canvas class="wallprev" id="prev"></canvas>
    <p class="hint" id="prevHint">…</p>
  </section>`;
  const sync = () => {
    $$('.seg button', el).forEach(b => b.classList.toggle('on', b.dataset.m === P.mode));
    $('#textBox', el).style.display = P.mode === 'text' ? '' : 'none';
    $('#imgBox', el).style.display = P.mode === 'image' ? '' : 'none';
    $('#fontCard', el).style.display = P.mode === 'text' ? '' : 'none';
    $$('.chip', el).forEach(c => c.classList.toggle('on', PRESETS[c.dataset.i].text && PRESETS[c.dataset.i].text === P.text));
    const sample = (P.text || '').trim() || 'الله';
    $$('.pick', el).forEach(p => { p.classList.toggle('on', p.dataset.f === P.font); $('.sample', p).textContent = sample.length > 9 ? sample.slice(0, 9) + '…' : sample; });
    const ar = isArabic(sample), arFont = P.font !== 'Montserrat';
    $('#fontHint', el).textContent = ar && !arFont ? 'В Montserrat нет арабских букв — будет использован Amiri.' : !ar && arFont && /[А-Яа-яЁё]/.test(sample) ? 'В арабских шрифтах нет кириллицы — будет использован Montserrat.' : '';
    $('#thrV', el).textContent = P.imgThreshold;
    if (P.image) $('#imgThumb', el).src = P.image;
    $('#imgThumb', el).style.display = P.image ? '' : 'none';
  };
  $$('.seg button', el).forEach(b => b.onclick = () => { set({ mode: b.dataset.m }); sync(); refresh(); if (P.mode === 'image' && !P.image) $('#file', el).click(); });
  $('#text', el).oninput = (e) => { set({ text: e.target.value }); sync(); refresh(); };
  $$('.chip', el).forEach(c => c.onclick = () => {
    const pr = PRESETS[c.dataset.i];
    if (!pr.text) { const t = $('#text', el); t.value = ''; set({ text: '' }); t.focus(); sync(); return; }
    set({ text: pr.text, font: isArabic(pr.text) && P.font === 'Montserrat' ? 'Amiri' : P.font }); $('#text', el).value = pr.text; sync(); refresh();
  });
  $$('.pick', el).forEach(p => p.onclick = () => { set({ font: p.dataset.f }); sync(); refresh(); });
  $('#pickImg', el).onclick = () => $('#file', el).click();
  $('#file', el).onchange = async (e) => {
    const f = e.target.files[0]; if (!f) return;
    set({ image: await shrinkImage(f), mode: 'image' }); sync(); refresh();
  };
  $('#thr', el).oninput = (e) => { set({ imgThreshold: +e.target.value }); sync(); refresh(); };
  $('#inv', el).onchange = (e) => { set({ imgInvert: e.target.checked }); refresh(); };
  let t = null, ver = 0;
  const refresh = () => {
    clearTimeout(t);
    t = setTimeout(async () => {
      const v = ++ver;
      try {
        const m = await previewMask(P); if (v !== ver || step !== 0) return;
        drawMaskPreview($('#prev', el), m);
        $('#prevHint', el).innerHTML = `Высота тени ≈ <b>${Math.round(m.geom.wordH / 10)} см</b>. Штрих утолщён на <b>${m.dilMM.toFixed(0)} мм</b>, чтобы мягкий край тени (≈ ${m.geom.penumbra.toFixed(0)} мм) не съел буквы.`;
      } catch (err) { if (v === ver) { $('#prevHint', el).textContent = err.message; const c = $('#prev', el); c.getContext('2d').clearRect(0, 0, c.width, c.height); } }
    }, 120);
  };
  sync(); refresh();
  document.fonts.ready.then(() => step === 0 && refresh());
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

/* ───────────── 2. ОБЪЕКТ ───────────── */
function screenObject(el) {
  el.innerHTML = `
  <section class="card"><h3>Что отбрасывает тень</h3>
    <div class="grid3">${STYLES.map(s => `<div class="pick" data-s="${s.id}">${s.svg}<div class="nm">${s.name}</div></div>`).join('')}</div>
  </section>
  <section class="card">
    <label class="f">Пышность <span class="v" id="lushV"></span></label>
    <input type="range" id="lush" min="0" max="1" step="0.05" value="${P.lush}">
    <div class="ends"><span>строже</span><span>пышнее</span></div>
    <label class="f">Размер объекта <span class="v" id="sizeV"></span></label>
    <input type="range" id="size" min="10" max="30" step="1" value="${P.sizeCm}">
    <div class="ends"><span>10 см</span><span>30 см</span></div>
    <p class="hint">Размер — наибольшая сторона объекта (без подставки). Больше 24 см — при экспорте модель будет уменьшена под стол 256×256 мм.</p>
    <button class="btn ghost" id="reseed" style="width:100%;margin-top:12px">🎲 Другой вариант <span id="seedV" style="opacity:.6"></span></button>
  </section>`;
  const sync = () => {
    $$('.pick', el).forEach(p => p.classList.toggle('on', p.dataset.s === P.style));
    $('#lushV', el).textContent = Math.round(P.lush * 100) + '%';
    $('#sizeV', el).textContent = P.sizeCm + ' см';
    $('#seedV', el).textContent = '№' + P.seed;
  };
  $$('.pick', el).forEach(p => p.onclick = () => { set({ style: p.dataset.s }); sync(); });
  $('#lush', el).oninput = (e) => { set({ lush: +e.target.value }); sync(); };
  $('#size', el).oninput = (e) => { set({ sizeCm: +e.target.value }); sync(); };
  $('#reseed', el).onclick = () => { set({ seed: (P.seed * 7 + 3) % 9973 }); sync(); toast('Новый вариант — увидите его на шаге «Результат»'); };
  sync();
}

/* ───────────── 3. СВЕТ ───────────── */
function screenLight(el) {
  el.innerHTML = `
  <section class="card"><h3>Угол света к стене</h3>
    <svg class="dial" id="dialA" viewBox="0 0 300 200"></svg>
    <div class="dialval"><span id="aV"></span><small>0° — прямо на стену · тяните лампу</small></div>
    <div class="steppers"><button data-d="-5">−</button><button data-d="5">+</button></div>
  </section>
  <section class="card"><h3>Высота лампы</h3>
    <svg class="dial" id="dialB" viewBox="0 0 300 160"></svg>
    <div class="dialval"><span id="bV"></span><small>0° — лампа на уровне низа надписи · тяните лампу</small></div>
    <div class="steppers"><button data-b="-1">−</button><button data-b="1">+</button></div>
  </section>
  <section class="card">
    <label class="f">Расстояние лампа — стена <span class="v" id="dV"></span></label>
    <input type="range" id="D" min="50" max="200" step="5" value="${P.Dcm}">
    <label class="f">Где стоит объект <span class="v" id="posV"></span></label>
    <input type="range" id="pos" min="0" max="1" step="0.05" value="${P.pos}">
    <div class="ends"><span>ближе к лампе</span><span>ближе к стене</span></div>
  </section>
  <section class="card"><h3>Лампа</h3>
    <div class="grid2">
      <div class="pick" data-l="point">${LAMP_ICONS.point}<div class="nm">Точечная</div><div class="sub">чёткая тень</div></div>
      <div class="pick" data-l="soft">${LAMP_ICONS.soft}<div class="nm">Обычная</div><div class="sub">мягкая тень, листья почти не видны</div></div>
    </div>
    <p class="hint" id="penHint"></p>
  </section>`;
  const sync = () => {
    const g = geometry(P, 3);
    $('#aV', el).textContent = (P.alpha > 0 ? '+' : '') + P.alpha + '°';
    $('#bV', el).textContent = P.beta + '°';
    $('#dV', el).textContent = P.Dcm + ' см';
    $('#posV', el).textContent = 'до стены ' + Math.round(g.objToWall / 10) + ' см';
    $$('.pick', el).forEach(p => p.classList.toggle('on', p.dataset.l === P.lamp));
    $('#penHint', el).innerHTML = `Мягкий край тени ≈ <b>${g.penumbra.toFixed(0)} мм</b> → штрихи букв будут не тоньше <b>${(3 * g.penumbra).toFixed(0)} мм</b>.`;
    drawDialA($('#dialA', el), g); drawDialB($('#dialB', el), g);
  };
  const dragA = (ev) => { const p = svgPoint($('#dialA', el), ev); let a = Math.atan2(p.x - 150, p.y - 22) * 180 / Math.PI; a = Math.max(-60, Math.min(60, Math.round(a))); set({ alpha: a }); sync(); };
  const dragB = (ev) => { const p = svgPoint($('#dialB', el), ev); let b = Math.atan2(p.y - 40, p.x - 22) * 180 / Math.PI; b = Math.max(0, Math.min(25, Math.round(b))); set({ beta: b }); sync(); };
  dragHandler($('#dialA', el), dragA); dragHandler($('#dialB', el), dragB);
  $$('[data-d]', el).forEach(b => b.onclick = () => { set({ alpha: Math.max(-60, Math.min(60, P.alpha + +b.dataset.d)) }); sync(); });
  $$('[data-b]', el).forEach(b => b.onclick = () => { set({ beta: Math.max(0, Math.min(25, P.beta + +b.dataset.b)) }); sync(); });
  $('#D', el).oninput = (e) => { set({ Dcm: +e.target.value }); sync(); };
  $('#pos', el).oninput = (e) => { set({ pos: +e.target.value }); sync(); };
  $$('.pick', el).forEach(p => p.onclick = () => { set({ lamp: p.dataset.l }); sync(); });
  sync();
}
function svgPoint(svg, ev) {
  const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
  return { x: (ev.clientX - r.left) / r.width * vb.width, y: (ev.clientY - r.top) / r.height * vb.height };
}
function dragHandler(svg, fn) {
  let on = false;
  svg.addEventListener('pointerdown', (e) => { on = true; svg.setPointerCapture(e.pointerId); fn(e); });
  svg.addEventListener('pointermove', (e) => { if (on) fn(e); });
  svg.addEventListener('pointerup', () => { on = false; });
  svg.addEventListener('pointercancel', () => { on = false; });
}
function drawDialA(svg, g) {
  const cx = 150, cy = 22, R = 160, a = P.alpha * Math.PI / 180;
  const lx = cx + R * Math.sin(a), ly = cy + R * Math.cos(a);
  const s0 = g.s0, ox = lx + s0 * (cx - lx), oy = ly + s0 * (cy - ly);
  const arc = (deg) => [cx + R * Math.sin(deg * Math.PI / 180), cy + R * Math.cos(deg * Math.PI / 180)];
  const [x0, y0] = arc(-60), [x1, y1] = arc(60);
  svg.innerHTML = `
    <rect x="0" y="6" width="300" height="12" fill="#cbbfa9"/><rect x="112" y="16" width="76" height="5" fill="#2c241e"/>
    <text x="150" y="13" font-size="9" text-anchor="middle" fill="#5d5042">СТЕНА</text>
    <path d="M${x0} ${y0} A${R} ${R} 0 0 0 ${x1} ${y1}" stroke="#3a3128" stroke-width="10" fill="none" stroke-linecap="round"/>
    <path d="M150 22 L150 ${cy + R}" stroke="#5d5042" stroke-dasharray="3 4"/>
    <path d="M${lx} ${ly} L112 20 M${lx} ${ly} L188 20" stroke="#e8c26a" stroke-width="1.5" stroke-dasharray="5 4"/>
    <circle cx="${ox}" cy="${oy}" r="9" fill="#7fa84a" stroke="#7a5034" stroke-width="3"/>
    <circle cx="${lx}" cy="${ly}" r="13" fill="#ffe7a8" stroke="#1d1915" stroke-width="3"/>
    <text x="10" y="195" font-size="11" fill="#a89a84">вид сверху</text>`;
}
function drawDialB(svg, g) {
  const wx = 22, wy = 40, R = 250, b = P.beta * Math.PI / 180;
  const lx = wx + R * Math.cos(b), ly = wy + R * Math.sin(b);
  const s0 = g.s0, ox = lx + s0 * (wx - lx), oy = ly + s0 * (wy - ly);
  const [ex, ey] = [wx + R * Math.cos(25 * Math.PI / 180), wy + R * Math.sin(25 * Math.PI / 180)];
  svg.innerHTML = `
    <rect x="6" y="0" width="12" height="160" fill="#cbbfa9"/><rect x="16" y="${wy - 34}" width="5" height="34" fill="#2c241e"/>
    <path d="M${wx + R} ${wy} A${R} ${R} 0 0 1 ${ex} ${ey}" stroke="#3a3128" stroke-width="10" fill="none" stroke-linecap="round"/>
    <path d="M${lx} ${ly} L${wx} ${wy} M${lx} ${ly} L${wx} ${wy - 34}" stroke="#e8c26a" stroke-width="1.5" stroke-dasharray="5 4"/>
    <path d="M${ox - 4} ${oy} L${ox - 4} ${oy - 18 * (1 - s0)} " stroke="#7a5034" stroke-width="4"/>
    <circle cx="${ox}" cy="${oy - 20 * (1 - s0)}" r="7" fill="#7fa84a"/>
    <rect x="${ox - 22}" y="${Math.max(oy, ly) + 10}" width="${lx - ox + 40}" height="4" fill="#5d4a3a" transform="rotate(0)"/>
    <circle cx="${lx}" cy="${ly}" r="11" fill="#ffe7a8" stroke="#1d1915" stroke-width="3"/>
    <text x="200" y="20" font-size="11" fill="#a89a84">вид сбоку</text>`;
}

/* ───────────── 4. РЕЗУЛЬТАТ ───────────── */
let genWorker = null, shWorker = null, jobId = 0, last = null, lastKey = null;
const keyOf = () => JSON.stringify(P);

function screenResult(el) {
  el.innerHTML = `
  <div class="result">
    <div class="pane"><div class="lbl">Так выглядит объект</div><canvas id="c3d"></canvas>
      <div class="progress" id="prog"><div class="pl" id="progL">Подготовка…</div><div class="barw"><div class="barf" id="progF"></div></div></div></div>
    <div class="pane"><div class="lbl">Так выглядит тень</div><div class="tools"><button id="errBtn">лишняя тень</button></div><canvas id="cwall"></canvas></div>
    <div class="legend" id="legend" style="display:none"><span><i style="background:#eb3a2d"></i>лишняя тень</span><span><i style="background:#3c96e6"></i>не хватает тени</span></div>
    <div class="rot"><label class="f">Повернуть объект <span class="v" id="rotV">0°</span></label>
      <input type="range" id="rot" min="-180" max="180" step="1" value="0"></div>
    <div class="stats">
      <div><b id="sIou">—</b><span>Тень совпадает</span></div>
      <div><b id="sSize">—</b><span>Размер</span></div>
      <div><b id="sG">—</b><span>PETG</span></div>
    </div>
    <div class="actions">
      <button class="btn" id="saveStl">Сохранить STL</button>
      <button class="btn ghost" id="scheme">Схема установки</button>
      <button class="btn ghost" id="share">Поделиться</button>
    </div>
    <p class="hint" id="resHint"></p>
  </div>`;
  const viewer = new Viewer3D($('#c3d', el));
  let showErr = false, curAng = 0, alive = true;
  leaveHook = () => { alive = false; viewer.dispose(); };
  const drawShadow = (img, iou) => {
    if (!last || !alive) return;
    const d = last.d;
    drawWall($('#cwall', el), { img, W: d.view.W, H: d.view.H, px: d.view.px, top: d.lamp.Wb + d.view.v1, blurPx: d.blurPx, err: d.err, errVC: d.errVC, errSub: d.sub, showErr: showErr && curAng === 0 });
    setIou(iou);
  };
  const setIou = (iou) => { const v = Math.round(iou * 1000) / 10; const e = $('#sIou', el); e.textContent = (v >= 99.95 ? 100 : v.toFixed(v >= 10 ? 0 : 1)) + '%'; e.className = iou >= 0.97 ? 'ok' : iou >= 0.9 ? 'wn' : 'bd'; };
  $('#errBtn', el).onclick = () => { showErr = !showErr; $('#errBtn', el).classList.toggle('on', showErr); $('#legend', el).style.display = showErr ? '' : 'none'; if (last && curAng === 0) drawShadow(last.d.shadow, last.d.metrics.iou); };
  // поворот: тень считается в отдельном потоке тем же растеризатором
  let shBusy = false, shPending = null;
  const reqShadow = (ang) => {
    if (!last) return;
    if (ang === 0) { shPending = null; drawShadow(last.d.shadow, last.d.metrics.iou); return; }
    if (shBusy) { shPending = ang; return; }
    shBusy = true; shWorker.postMessage({ type: 'angle', ang });
  };
  if (!shWorker) shWorker = new Worker(new URL('./engine/shadow.worker.js', import.meta.url), { type: 'module' });
  shWorker.onmessage = (e) => {
    shBusy = false;
    if (e.data.ang === curAng * Math.PI / 180 && curAng !== 0) drawShadow(e.data.img, e.data.iou);
    if (shPending !== null) { const a = shPending; shPending = null; reqShadow(a); }
  };
  $('#rot', el).oninput = (e) => {
    let a = +e.target.value; if (Math.abs(a) <= 3) a = 0;
    curAng = a; $('#rotV', el).textContent = a + '°';
    viewer.setRotation(a * Math.PI / 180); reqShadow(a * Math.PI / 180);
  };
  $('#rot', el).onchange = (e) => { if (Math.abs(+e.target.value) <= 3) e.target.value = 0; };
  $('#saveStl', el).onclick = () => doSave();
  $('#scheme', el).onclick = () => openScheme();
  $('#share', el).onclick = () => doShare();

  const show = (res) => {
    last = res;
    const d = res.d;
    viewer.setModel(d);
    curAng = 0; $('#rot', el).value = 0; $('#rotV', el).textContent = '0°';
    drawShadow(d.shadow, d.metrics.iou);
    const si = sizeInfo(d), k = si.k;
    $('#sSize', el).textContent = `${cm1(si.x * k)}×${cm1(si.z * k)}×${cm1(si.y * k)}`;
    $('#sSize', el).nextElementSibling.textContent = 'Ш×Г×В, см';
    $('#sG', el).textContent = '≈ ' + grams(d, k) + ' г';
    const m = d.metrics;
    const notes = [];
    if (k < 1) notes.push(`Для печати модель будет уменьшена до ${Math.round(k * 100)}% (стол 256×256 мм) — схема установки уже пересчитана.`);
    if (m.iou < 0.97 && P.lamp === 'point' && m.nEdge) notes.push('С точечной лампой видны нитки от листьев. Выберите «обычную» лампу или уменьшите пышность.');
    else if (m.iou < 0.97) notes.push('Нажмите «лишняя тень», чтобы увидеть, где тень выходит за буквы.');
    notes.push(`Расчёт ${m.ms} мс · сетка ${m.grid} · ${Math.round(m.tris / 1000)} тыс. треугольников · листьев ${m.nLeaves}`);
    $('#resHint', el).textContent = notes.join(' ');
    shWorker.postMessage({ type: 'model', parts: [{ pos: d.pos.slice(), idx: d.idx.slice() }, { pos: d.twigs.slice(), idx: null }, { pos: d.leaves.slice(), idx: null }, { pos: d.ped.slice(), idx: null }], lamp: d.lamp, view: d.view, center: { cx: d.pedInfo.cx, cz: d.pedInfo.cz }, cmp: { mask: d.mask.slice(), R: d.R, C: d.C, mC: d.mC, mR: d.mR, sub: d.sub, baseRow: d.baseRow, blurPx: d.blurPx } });
    // миниатюра для «Проектов»
    setTimeout(() => {
      try {
        const c = $('#cwall', el); if (!c) return;
        const t = document.createElement('canvas'); t.width = 240; t.height = Math.round(240 * c.height / c.width); t.getContext('2d').drawImage(c, 0, 0, t.width, t.height);
        saveProject({ ...P }, t.toDataURL('image/jpeg', 0.7), { iou: m.iou });
      } catch (e) { /* */ }
    }, 60);
  };
  const prog = (p, label) => { if (!alive) return; $('#prog', el).style.display = ''; $('#progF', el).style.width = Math.round(p * 100) + '%'; $('#progL', el).textContent = label + ' · ' + Math.round(p * 100) + '%'; };
  if (last && lastKey === keyOf()) { $('#prog', el).style.display = 'none'; show(last); return; }
  prog(0.01, 'Подготовка маски');
  compute(prog).then(res => { if (!alive) return; $('#prog', el).style.display = 'none'; show(res); })
    .catch(err => { if (!alive) return; $('#prog', el).innerHTML = `<div class="errbox">Не получилось: ${esc(err.message || err)}<br><br><button class="btn ghost" id="retry">Назад к шагу 1</button></div>`; $('#retry', el).onclick = () => go(0); });
}

async function compute(prog) {
  const key = keyOf();
  const m = await buildInk(P);
  const g = m.geom;
  if (!genWorker) genWorker = new Worker(new URL('./engine/generator.worker.js', import.meta.url), { type: 'module' });
  const id = ++jobId;
  const params = { style: P.style, lush: P.lush, seed: P.seed, s0: g.s0, D: g.D, lampX: g.lampX, lampY: g.lampY, Wb: g.Wb, lampDiam: g.lampDiam, wordX: 0, dilMM: m.dilMM };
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

const cm1 = (mm) => Math.round(mm / 10);
function sizeInfo(d) {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const A of [d.pos, d.twigs, d.leaves, d.ped]) for (let j = 0; j < A.length; j += 3) {
    const x = A[j], y = A[j + 1], z = A[j + 2];
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  const x = x1 - x0, y = y1 - Math.min(0, y0), z = z1 - z0;
  const k = Math.min(1, (BED - 8) / Math.max(x, z), (BED - 8) / y);
  return { x, y, z, k };
}
function grams(d, k) {   // 3 стенки 1,2 мм + 15 % заполнения, PETG 1,27 г/см³
  const m = d.metrics, k2 = k * k, k3 = k2 * k;
  const shellOf = (V, A) => { const sh = Math.min(V, A * 0.12); return sh + 0.15 * (V - sh); };
  const body = shellOf(m.vol * k3, m.area * k2);
  const ped = shellOf(m.pedVol * k3, soupArea(d.ped) / 100 * k2);
  return Math.round((body + ped + (m.leafVol + m.twigVol) * k3) * 1.27);
}
function baseName() {
  const t = new Date(), p = (n) => String(n).padStart(2, '0');
  return `TenImeni_${STYLES.find(s => s.id === P.style)?.id || 'obj'}_${t.getFullYear()}${p(t.getMonth() + 1)}${p(t.getDate())}_${p(t.getHours())}${p(t.getMinutes())}`;
}

async function doSave() {
  if (!last) return;
  try {
    const k = sizeInfo(last.d).k;
    const files = buildStlFiles(last.d, k, baseName());
    toast('Сохраняю…');
    const r = await saveToDownloads(files);
    toast(`Сохранено в ${r.where}: ${files.length} файла STL (всё, ствол, листья)`, 4500);
  } catch (e) { toast('Не удалось сохранить: ' + (e.message || e), 5000); }
}
async function doShare() {
  if (!last) return;
  try {
    const c = $('#cwall');
    const png = dataUrlToBytes(c.toDataURL('image/png'));
    const k = sizeInfo(last.d).k, name = baseName();
    const files = [{ name: name + '_ten.png', data: png, mime: 'image/png' }, buildStlFiles(last.d, k, name)[0]];
    await shareFiles(files, `Тень Имени: «${P.mode === 'text' ? P.text : 'картинка'}» — тень совпадает на ${Math.round(last.d.metrics.iou * 100)}%`);
  } catch (e) { if (!/cancel/i.test(String(e.message || e))) toast('Не удалось поделиться: ' + (e.message || e), 4000); }
}

/* ───────────── Модальные окна ───────────── */
let modalClose = null;
function modal(html) {
  closeModal();
  const m = document.createElement('div'); m.className = 'modal'; m.innerHTML = `<div class="sheet">${html}</div>`;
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
  const m = modal(`<h2>Схема установки</h2>${svg}<ol>${notes.map(n => `<li>${n}</li>`).join('')}</ol><button class="btn" id="mclose" style="width:100%">Понятно</button>`);
  $('#mclose', m).onclick = closeModal;
}

function openProjects() {
  const list = listProjects();
  const names = Object.fromEntries(STYLES.map(s => [s.id, s.name]));
  const m = modal(`<h2>Последние проекты</h2>${list.length ? '' : '<p class="hint">Пока пусто — проект сохраняется после расчёта.</p>'}
    ${list.map(p => `<div class="proj" data-id="${p.id}"><img src="${p.thumb || ''}" alt=""><div class="pt"><b dir="auto">${esc(p.params.mode === 'image' ? 'Картинка' : p.params.text || '—')}</b>
    <span>${names[p.params.style] || ''} · ${new Date(p.date).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}${p.stats ? ' · ' + Math.round(p.stats.iou * 100) + '%' : ''}</span></div>
    <button class="del" data-del="${p.id}" aria-label="Удалить">×</button></div>`).join('')}
    <button class="btn ghost" id="mclose" style="width:100%;margin-top:8px">Закрыть</button>`);
  $('#mclose', m).onclick = closeModal;
  $$('.proj', m).forEach(row => row.onclick = (e) => {
    if (e.target.dataset.del) { deleteProject(e.target.dataset.del); openProjects(); return; }
    const p = list.find(x => x.id === row.dataset.id); if (!p) return;
    P = { ...DEFAULTS, ...p.params }; saveCurrent(P); closeModal(); go(3);
  });
}

let toastT = null;
function toast(text, ms = 2500) {
  let t = $('.toast'); if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = text; t.style.opacity = 1; clearTimeout(toastT); toastT = setTimeout(() => { t.style.opacity = 0; }, ms);
}

// Кнопка «Назад» на Android: закрыть окно → предыдущий шаг → выход
if (isNative()) {
  App.addListener('backButton', () => { if (closeModal()) return; if (step > 0) go(step - 1); else App.exitApp(); });
}

go(0);
window.__tenimeni = { get P() { return P; }, get last() { return last; }, go };
