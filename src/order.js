/* Заказ готовой скульптуры и легенда-паспорт от ИИ — через ваш Cloudflare Worker (server/worker.js).
   Включается только если при сборке задан адрес: VITE_ORDER_URL=https://<имя>.workers.dev npm run build
   Без него приложение полностью офлайн и кнопки «Заказать» нет. Токены живут только в воркере. */
export const ORDER_URL = (import.meta.env.VITE_ORDER_URL || '').replace(/\/$/, '');
export const ORDER_PRICE = import.meta.env.VITE_ORDER_PRICE || '24 900 ₸';
export const orderEnabled = () => !!ORDER_URL;

const MATERIALS = [
  ['Матовый белый гипс', '#F2EFE9', 'Белый гипс'], ['Слоновая кость', '#E6D7B9', 'Слоновая кость'],
  ['Чёрный графит', '#2C2C2A', 'Графит'], ['Бронза (патина)', '#8C6D46', 'Бронза'],
];
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/** state: { word, shapeName, angle, elevation, match, getStl: () => Uint8Array } */
export function openOrder(state, { modal, closeModal, toast }) {
  let material = MATERIALS[0][0], story = '';
  const m = modal(`<div style="font-size:10px;font-weight:700;letter-spacing:.12em;color:var(--copper);text-align:center">ПОДАРОЧНЫЙ КОМПЛЕКТ</div>
    <h2>Заказать скульптуру</h2>
    <p class="hint" style="text-align:center;margin:0 0 10px">Печать на 3D-принтере, подставка с точечным LED-светом и открытка с легендой</p>
    <div class="card" style="margin-bottom:10px"><div class="row"><span class="muted">Слово в тени</span><b dir="auto">${esc(state.word)}</b></div>
      <div class="row" style="margin-top:6px"><span class="muted">Форма и свет</span><b>${esc(state.shapeName)} · ${state.angle}° / ${state.elevation}°</b></div></div>
    <div class="card" style="border-left:2px solid var(--copper);font-family:var(--serif);font-style:italic;font-size:17px" id="oStory">Составляем легенду…</div>
    <button class="btn ghost" id="oRegen" style="width:100%;margin:8px 0 4px;padding:9px">↻ Другая легенда</button>
    <div class="label">Материал</div>
    <div class="grid2" id="oMat">${MATERIALS.map(([v, c, n], i) => `<button class="chip ${i ? '' : 'on'}" data-v="${esc(v)}" style="display:flex;align-items:center;gap:8px;font-family:system-ui"><i style="width:13px;height:13px;border-radius:50%;background:${c};border:1px solid #fff5"></i>${n}</button>`).join('')}</div>
    <input class="field" id="oCity" placeholder="Город доставки" style="font-size:16px;margin-top:12px;padding:12px;text-align:left">
    <input class="field" id="oPhone" type="tel" placeholder="WhatsApp или Telegram (+7…)" style="font-size:16px;margin-top:8px;padding:12px;text-align:left">
    <button class="btn" id="oSend" style="width:100%;margin-top:12px;justify-content:space-between"><span>Оформить заказ</span><span>${esc(ORDER_PRICE)}</span></button>
    <p class="hint" id="oStatus" style="text-align:center"></p>
    <p class="hint" style="text-align:center;font-size:11px">Отправляя заказ, вы передаёте модель, город и контакт мастерской для связи.</p>`);
  const $ = (s) => m.querySelector(s);
  const loadStory = async () => {
    $('#oStory').textContent = 'Составляем легенду…';
    try {
      const r = await fetch(`${ORDER_URL}/story`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ word: state.word, shapeName: state.shapeName, lang: 'ru' }) });
      story = (await r.json()).story || '';
    } catch (e) { story = `Скульптура «${state.shapeName}», в тени которой рождается «${state.word}».`; }
    $('#oStory').textContent = `«${story}»`;
  };
  m.querySelectorAll('#oMat .chip').forEach(b => b.onclick = () => { material = b.dataset.v; m.querySelectorAll('#oMat .chip').forEach(x => x.classList.toggle('on', x === b)); });
  $('#oRegen').onclick = loadStory;
  $('#oSend').onclick = async () => {
    const phone = $('#oPhone').value.trim(), city = $('#oCity').value.trim();
    if (phone.replace(/\D/g, '').length < 7) { $('#oStatus').textContent = 'Укажите номер WhatsApp или Telegram'; return; }
    $('#oSend').disabled = true; $('#oStatus').textContent = 'Готовим STL и отправляем…';
    try {
      const fd = new FormData();
      fd.append('stlFile', new Blob([state.getStl()], { type: 'model/stl' }), `TenImeni_${Date.now()}.stl`);
      for (const [k, v] of Object.entries({ word: state.word, shapeName: state.shapeName, angle: state.angle, elevation: state.elevation, match: state.match, materialColor: material, deliveryCity: city || 'не указан', customerPhone: phone, story })) fd.append(k, String(v));
      const r = await fetch(`${ORDER_URL}/order`, { method: 'POST', body: fd });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || 'ошибка сервера');
      $('#oStatus').textContent = 'Заказ принят! Мастерская напишет вам для подтверждения.';
      setTimeout(() => closeModal(), 2500);
    } catch (e) {
      $('#oStatus').textContent = navigator.onLine === false ? 'Нет интернета — заказ можно отправить позже.' : 'Не удалось отправить: ' + (e.message || e);
      $('#oSend').disabled = false;
    }
  };
  loadStory();
}
