/* Отдельный поток: сращивает части перед сохранением (см. solid.js) */
import Module from 'manifold-3d';
import wasm from 'manifold-3d/manifold.wasm?url';
import { fuse } from './solid.js';

self.onmessage = async (e) => {
  try {
    const M = await Module({ locateFile: () => new URL(wasm, self.location.href).href }); M.setup();
    const parts = fuse(M, e.data.parts, e.data.fmt);
    self.postMessage({ ok: true, parts }, parts.flatMap(p => p.tri ? [p.soup.buffer, p.tri.buffer] : [p.soup.buffer]));
  } catch (err) { self.postMessage({ ok: false, error: String(err?.message || err) }); }
};
