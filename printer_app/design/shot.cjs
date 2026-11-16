const { chromium } = require('playwright');
(async () => {
const fs = require('fs');
const dir = process.argv[2];
const list = fs.readFileSync(dir + '/list.txt', 'utf8').trim().split('\n');
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
for (const l of list) {
  const k = l.split('|')[0];
  await p.goto('file://' + dir + '/' + k + '.html');
  await p.waitForTimeout(300);
  await p.screenshot({ path: dir + '/' + k + '.png' });
}
await b.close();
})();
