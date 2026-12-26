/* Последние 10 проектов (настройки + миниатюра) */
const KEY = 'tenimeni.projects.v1', CUR = 'tenimeni.current.v1', MAX = 10;

export function listProjects() {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { return []; }
}
export function saveProject(params, thumb, stats) {
  const list = listProjects().filter(p => p.key !== keyOf(params));
  list.unshift({ id: Date.now().toString(36), key: keyOf(params), date: Date.now(), params, thumb, stats });
  const drop = () => { let i = list.length - 1; while (i > 0 && list[i].params.pinned) i--; list.splice(i > 0 ? i : list.length - 1, 1); };   // закреплённые уходят последними
  while (list.length > MAX) drop();
  for (let tries = 0; tries < 4; tries++) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); return; } catch (e) { drop(); }   // переполнение — убираем старые
  }
}
export function deleteProject(id) {
  try { localStorage.setItem(KEY, JSON.stringify(listProjects().filter(p => p.id !== id))); } catch (e) { /* */ }
}
export function loadCurrent() { try { return JSON.parse(localStorage.getItem(CUR) || 'null'); } catch (e) { return null; } }
export function saveCurrent(P) { try { localStorage.setItem(CUR, JSON.stringify(P)); } catch (e) { /* */ } }
const keyOf = (P) => JSON.stringify({ ...P, pinned: undefined, pal: undefined, tone: undefined, image: P.image ? P.image.length + ':' + P.image.slice(-64) : null });
