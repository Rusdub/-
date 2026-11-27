/* Cloudflare Worker для «Тень Имени»: легенда-паспорт (Gemini) и приём заказов (Telegram).
   Секреты задаются в Cloudflare, а не в приложении:
     wrangler secret put GEMINI_API_KEY
     wrangler secret put TELEGRAM_BOT_TOKEN
     wrangler secret put TELEGRAM_CHAT_ID
   Необязательно: GEMINI_MODEL (по умолчанию gemini-2.5-flash), ALLOWED_ORIGIN (по умолчанию *). */

const MAX_STL = 45 * 1024 * 1024;   // Telegram-бот принимает документы до 50 МБ

const esc = (s) => String(s ?? '').replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c])).slice(0, 300);

export default {
  async fetch(request, env) {
    const cors = {
      'Access-Control-Allow-Origin': env.ALLOWED_ORIGIN || '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { ...cors, 'Content-Type': 'application/json' } });
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });
    const url = new URL(request.url);

    // 1. Легенда-паспорт арт-объекта
    if (url.pathname === '/story' && request.method === 'POST') {
      let word = '', shapeName = '';
      try {
        const body = await request.json();
        word = String(body.word || '').slice(0, 60); shapeName = String(body.shapeName || '').slice(0, 40);
        const lang = body.lang === 'kk' ? 'казахский' : body.lang === 'en' ? 'английский' : 'русский';
        const prompt = `Ты — куратор галереи современного искусства. Напиши короткую поэтичную легенду-паспорт (3 предложения, до 280 символов) для теневой 3D-скульптуры в форме «${shapeName}»: днём это цельный арт-объект, а в луче света её тень складывается в слово «${word}». Язык: ${lang}. Без заголовков и кавычек.`;
        const model = env.GEMINI_MODEL || 'gemini-2.5-flash';
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY },
          body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.75, maxOutputTokens: 250 } }),
        });
        const data = await r.json();
        const story = data?.candidates?.[0]?.content?.parts?.[0]?.text?.trim();
        if (story) return json({ story });
      } catch (e) { /* ниже — запасной текст */ }
      return json({ story: `Скульптура «${shapeName}» хранит в своих линиях тайный свет. Под правильным углом тени складываются в «${word}» — знак гармонии формы и смысла.`, fallback: true });
    }

    // 2. Заказ: STL + параметры → документ в Telegram
    if (url.pathname === '/order' && request.method === 'POST') {
      try {
        const fd = await request.formData();
        const stl = fd.get('stlFile');
        const phone = String(fd.get('customerPhone') || '').trim();
        if (!stl || typeof stl === 'string') return json({ error: 'Нет STL-файла' }, 400);
        if (stl.size > MAX_STL) return json({ error: 'Файл слишком большой' }, 413);
        if (phone.replace(/\D/g, '').length < 7) return json({ error: 'Нужен телефон' }, 400);
        const caption = [
          '<b>Новый заказ: Тень Имени</b>',
          `Слово: <code>${esc(fd.get('word'))}</code>`,
          `Форма: ${esc(fd.get('shapeName'))}`,
          `Свет (угол / высота): ${esc(fd.get('angle'))}° / ${esc(fd.get('elevation'))}°`,
          `Совпадение тени: ${esc(fd.get('match'))}`,
          `Материал: ${esc(fd.get('materialColor'))}`,
          `Город: ${esc(fd.get('deliveryCity'))}`,
          `Контакт: ${esc(phone)}`,
          fd.get('story') ? `<i>${esc(fd.get('story'))}</i>` : '',
        ].filter(Boolean).join('\n').slice(0, 1000);   // подпись в Telegram — до 1024 символов
        const tg = new FormData();
        tg.append('chat_id', env.TELEGRAM_CHAT_ID);
        tg.append('document', stl, stl.name || 'TenImeni.stl');
        tg.append('caption', caption);
        tg.append('parse_mode', 'HTML');
        const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendDocument`, { method: 'POST', body: tg });
        if (!r.ok) return json({ error: 'Telegram не принял заказ' }, 502);
        return json({ ok: true });
      } catch (e) {
        return json({ error: 'Ошибка сервера' }, 500);
      }
    }
    return new Response('Not Found', { status: 404, headers: cors });
  },
};
