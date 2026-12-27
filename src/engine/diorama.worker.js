/* Отдельный поток композиции: платформа, сюжет по смыслу слова и фонарь. Сцена не замирает, пока они растут */
import Module from 'manifold-3d';
import wasm from 'manifold-3d/manifold.wasm?url';
import { compose } from './diorama.js';
import { shadeOf } from './around.js';

self.onmessage = async (e) => {
  const { c, jobs } = e.data; let M;
  try { M = await Module({ locateFile: () => new URL(wasm, self.location.href).href }); M.setup(); } catch (err) { self.postMessage({ type: 'error', error: String(err?.message || err) }); return; }
  for (const j of jobs) {
    try {
      const d = compose(M, { ...c, lamp: j.lamp }, j.topics, j.seed, j.turn, j.pure);
      self.postMessage({ type: 'dio', key: j.key, seed: j.seed, turn: j.turn, info: d.info, parts: d.parts, shade: shadeOf(d.parts.filter(p => p.fig >= 0).map(p => p.soup), c.L) }, d.parts.flatMap(p => [p.soup.buffer, p.mesh.P.buffer, p.mesh.tri.buffer]));
    } catch (err) { console.error(err); self.postMessage({ type: 'fail', key: j.key, error: String(err?.message || err) }); }
    await new Promise(r => setTimeout(r, 0));
  }
  self.postMessage({ type: 'end' });
};
