import { generate } from './generator.js';

self.onmessage = (e) => {
  const id = e.data.id;
  try {
    const out = generate(e.data, (p, label) => self.postMessage({ id, type: 'progress', p, label }));
    out.msg.id = id; out.msg.type = 'done';
    self.postMessage(out.msg, out.transfer);
  } catch (err) {
    self.postMessage({ id, type: 'error', error: String((err && err.message) || err), stack: String(err && err.stack) });
  }
};
