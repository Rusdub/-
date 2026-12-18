// Рендерит превью и экспортирует модель в robot.glb через headless Chromium.
// Запуск: node scripts/export-glb.mjs
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

// Берём локальный playwright, иначе глобально установленный.
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = require(execSync('npm root -g').toString().trim() + '/playwright'); }
const { chromium } = pw;

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const types = { '.js': 'text/javascript', '.html': 'text/html' };

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1000, height: 1000 } });
page.on('pageerror', (e) => console.error('pageerror:', e.message));
await page.route('**/*', (route) => {
  const url = new URL(route.request().url());
  let file;
  if (url.hostname === 'cdn.jsdelivr.net') file = path.join(root, 'node_modules', url.pathname.replace(/^\/npm\/three@[^/]+/, 'three'));
  else file = path.join(root, url.pathname === '/' ? 'index.html' : url.pathname);
  if (!fs.existsSync(file)) return route.fulfill({ status: 404 });
  route.fulfill({ body: fs.readFileSync(file), contentType: types[path.extname(file)] || 'application/octet-stream' });
});
await page.goto('http://local.test/');
await page.waitForFunction(() => window.__ready);
await page.click('#anim'); // остановить анимацию для чистого кадра
await page.waitForTimeout(800);
await page.screenshot({ path: path.join(root, 'preview.png') });

const glb = await page.evaluate(async () => {
  const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
  const { createRobot } = await import('./src/robot.js');
  const buf = await new GLTFExporter().parseAsync(createRobot(), { binary: true });
  return Array.from(new Uint8Array(buf));
});
fs.writeFileSync(path.join(root, 'robot.glb'), Buffer.from(glb));
console.log('robot.glb', glb.length, 'bytes');
await browser.close();
