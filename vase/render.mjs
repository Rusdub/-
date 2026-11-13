// Скриншоты превью модели: node vase/render.mjs [имя_префикса]
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(import.meta.url);
let pw; try { pw = require('playwright'); } catch { pw = require(execSync('npm root -g').toString().trim() + '/playwright'); }
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const outDir = process.argv[3] || path.join(root, 'vase', 'preview');
fs.mkdirSync(outDir, { recursive: true });
const prefix = process.argv[2] || 'view';
const types = { '.js': 'text/javascript', '.html': 'text/html' };
const browser = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 700, height: 860 } });
page.on('pageerror', (e) => console.error('pageerror:', e.message));
page.on('console', (m) => m.type() === 'error' && console.error('console:', m.text()));
await page.route('**/*', (route) => {
  const url = new URL(route.request().url());
  const file = url.hostname === 'cdn.jsdelivr.net'
    ? path.join(root, 'node_modules', url.pathname.replace(/^\/npm\/three@[^/]+/, 'three'))
    : path.join(root, url.pathname);
  if (!fs.existsSync(file)) return route.fulfill({ status: 404 });
  route.fulfill({ body: fs.readFileSync(file), contentType: types[path.extname(file)] || 'application/octet-stream' });
});
await page.goto('http://local.test/' + (process.env.VIEWER || 'vase/viewer.html'));
await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });
await page.addStyleTag({ content: '#ui,#hint{display:none}' });
const shots = [
  ['front', 0.25, 0.12, 400, false, false],
  ['frontleft', -0.75, 0.18, 400, false, false],
  ['backright', 2.3, 0.15, 400, false, false],

  ['left', -1.45, 0.15, 400, false, false],

  ['top', 0.2, 1.1, 340, false, false],
  ['cut', 0.0, 0.1, 400, true, false],

];
const only = (process.env.SHOTS || '').split(',').filter(Boolean);
for (const [name, az, el, d, cut, ex] of shots.filter((s) => !only.length || only.includes(s[0]))) {
  const ds = Number(process.env.DSCALE || 1);
  await page.evaluate(([az, el, d, cut, ex]) => { window.__view(az, el, d); window.__cut(cut); window.__explode(ex); }, [az, el, d * ds, cut, ex]);
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(outDir, `${prefix}-${name}.png`), timeout: 240000 });
}
await browser.close();
console.log('ok', outDir);
