import { printCheck } from './printcheck.js';
import { generate } from './generator.js';

self.onmessage = (e) => {
  const id = e.data.id;
  try {
    const out = generate(e.data, (p, label) => self.postMessage({ id, type: 'progress', p, label }));
    const m = out.msg.metrics; if (m.air === undefined) { const q = printCheck([out.msg.idx ? unindex(out.msg.pos, out.msg.idx) : out.msg.pos, out.msg.leaves, out.msg.twigs, out.msg.ped]); m.air = q.islands; m.over = q.over; }
    out.msg.id = id; out.msg.type = 'done';
    self.postMessage(out.msg, out.transfer);
  } catch (err) {
    self.postMessage({ id, type: 'error', error: String((err && err.message) || err), stack: String(err && err.stack) });
  }
};

function unindex(P, T) { const o = new Float32Array(T.length * 3); for (let i = 0; i < T.length; i++) for (let k = 0; k < 3; k++) o[i * 3 + k] = P[T[i] * 3 + k]; return o; }
