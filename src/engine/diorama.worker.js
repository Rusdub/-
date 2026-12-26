/* Отдельный поток мини-макетов и фонаря: сцена не замирает, пока они растут */
import Module from 'manifold-3d';
import wasm from 'manifold-3d/manifold.wasm?url';
import { diorama, lantern } from './diorama.js';
import { shadeOf } from './around.js';

self.onmessage = async (e) => {
  const { c, jobs } = e.data; let M;
  try { M = await Module({ locateFile: () => new URL(wasm, self.location.href).href }); M.setup(); } catch (err) { self.postMessage({ type: 'error', error: String(err?.message || err) }); return; }
  for (const j of jobs) {
    try {
      if (j.type === 'lamp') { const L = lantern(M, j), post = L.post(1000); self.postMessage({ type: 'lamp', key: j.key, h: L.h, baseTop: L.baseTop, headDy: L.headDy, base: L.base, post, head: L.head, print: L.print() }); }
      else { const d = diorama(M, c, j.topics, j.seed, j.turn, j.pure); self.postMessage({ type: 'dio', key: j.key, seed: j.seed, turn: j.turn, info: d.info, parts: d.parts, shade: shadeOf(d.parts.map(p => p.soup), c.L) }, d.parts.flatMap(p => [p.soup.buffer, p.mesh.P.buffer, p.mesh.tri.buffer])); }
    } catch (err) { console.error(err); self.postMessage({ type: 'fail', key: j.key, error: String(err?.message || err) }); }
    await new Promise(r => setTimeout(r, 0));
  }
  self.postMessage({ type: 'end' });
};
