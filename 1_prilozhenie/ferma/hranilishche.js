/* Память платформы. На claude.ai — база страницы: её видят все твои устройства и мастерская (чат Claude Code).
   В приложении или обычном браузере — память этого устройства. */
'use strict';
const Hran = (() => {
  const SPISKI = ['ochered', 'zakazy', 'istoriya', 'plastik', 'uhod', 'zadachi'], LISTY = ['sostoyanie/printer', 'nastroyki/cena', 'chat/tekushchii'], KL = 'ferma-1';
  const dan = {}; SPISKI.forEach(s => dan[s] = new Map()); LISTY.forEach(l => dan[l] = null);
  let baza = null, rezhim = 'zhdu'; const slush = new Set(), ochered = new Map(), skazat = chto => slush.forEach(f => f(chto));
  const polozhit = (put, d) => { if (LISTY.includes(put)) { dan[put] = d; return put; } const [s, id] = put.split('/'); d ? dan[s].set(id, d) : dan[s].delete(id); return s; };
  const mestno = put => { try { localStorage.setItem(KL, JSON.stringify({ s: SPISKI.map(s => [s, [...dan[s]]]), l: LISTY.map(l => [l, dan[l]]) })); } catch { rezhim = 'nigde'; } skazat(put); };
  const izUstroistva = () => { rezhim = 'zdes'; try { const q = JSON.parse(localStorage.getItem(KL) || 'null'); if (q) { q.s.forEach(([s, L]) => dan[s] && (dan[s] = new Map(L))); q.l.forEach(([l, d]) => l in dan && (dan[l] = d)); } } catch { rezhim = 'nigde'; } skazat('vse'); };
  // одна запись за раз на каждый документ
  const poOcheredi = (put, delo) => { const p = (ochered.get(put) || Promise.resolve()).then(delo); ochered.set(put, p.catch(() => {})); return p; };
  const beda = e => { const k = e && e.code; vest(k === 'quota_exceeded' ? 'Память страницы заполнена: удали старые записи.' : k === 'invalid_argument' ? 'Не сохранилось: у этой страницы нет права записи.' : 'Не сохранилось, связь с памятью прервалась. Повтори через минуту.'); throw e; };
  async function start() {
    baza = window.claude && window.claude.use ? await window.claude.use('db').catch(() => null) : null;
    if (!baza) return izUstroistva();
    rezhim = 'baza'; const zhdu = new Set([...SPISKI, ...LISTY]); const t = setTimeout(() => { if (zhdu.size) { rezhim = 'molchit'; skazat('vse'); } }, 1e4);
    const prishlo = (s, izServera) => { if (izServera) { zhdu.delete(s); if (!zhdu.size) { clearTimeout(t); rezhim = 'baza'; } } skazat(s); }, oborvalos = s => () => { zhdu.delete(s); rezhim = 'molchit'; skazat('vse'); };
    SPISKI.forEach(s => baza.collection(s).limit(1000).onSnapshot(q => { dan[s] = new Map(q.docs.map(d => [d.id, d.data()])); prishlo(s, !q.metadata.fromCache); }, oborvalos(s)));
    LISTY.forEach(l => baza.doc(l).onSnapshot(q => { dan[l] = q.exists ? q.data() : null; prishlo(l, !q.metadata.fromCache); }, oborvalos(l)));
  }
  return {
    start, slushat: f => slush.add(f), get rezhim() { return rezhim; },
    spisok: s => [...dan[s]].map(([id, d]) => ({ id, ...d })), odin: (s, id) => dan[s].get(id), list: l => dan[l],
    pisat(put, d) { return baza ? poOcheredi(put, () => baza.doc(put).set(d)).catch(beda) : Promise.resolve(mestno(polozhit(put, d))); },
    dobavit(s, d) { const id = novyiId(); return this.pisat(s + '/' + id, d).then(() => id); },
    pravit(put, d) { const [s, id] = put.split('/'), byl = LISTY.includes(put) ? dan[put] : dan[s].get(id); return byl ? baza ? poOcheredi(put, () => baza.doc(put).update(d)).catch(beda) : Promise.resolve(mestno(polozhit(put, { ...byl, ...d }))) : this.pisat(put, d); },
    ubrat(put) { return baza ? poOcheredi(put, () => baza.doc(put).delete()).catch(beda) : Promise.resolve(mestno(polozhit(put, null))); }
  };
})();
