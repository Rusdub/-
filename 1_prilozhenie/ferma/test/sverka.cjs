// Проверка на странице даёт то же, что наши программы на Python: node test/sverka.cjs файл.gcode … (пути от корня хранилища)
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
global.chislo = (n, d = 0) => Number(n).toFixed(d); const Proverka = require('../proverka.js'), R = path.resolve(__dirname, '../../..'); let ploho = 0;
const py = `
import sys, json; sys.path.insert(0, sys.argv[1]); from konec import konec; from spusk import spusk; from bystro import bystro; from kuski_cveta import kuski_cveta
f = sys.argv[2]; q = spusk(f); m = max(q, key=lambda t: t[2] - t[1]) if q else None
print(json.dumps(dict(konec=konec(f), spuskov=len(q), spusk=m, bystro=bystro(f), kuski=kuski_cveta(f))))`;
for (const f of process.argv.slice(2)) {
  const p = JSON.parse(execFileSync('python3', ['-I', '-c', py, R + '/0_proverka', f], { maxBuffer: 1 << 28 })), t0 = Date.now(), P = Proverka(), s = fs.readFileSync(f, 'utf8').split('\n'); s.forEach(P.stroka); P.itog(); const ms = Date.now() - t0;
  const J = a => JSON.stringify(a, (k, v) => typeof v === 'number' ? +v.toFixed(3) : v), par = [['втягивание', [P.vtyag, P.vtyagStroka], p.konec], ['спусков', P.spuskov, p.spuskov], ['спуск', P.spusk, p.spusk], ['быстрых', P.bystryh, p.bystro], ['кусочки', P.kuski, p.kuski.map(k => [k[0], k[1], k[2], k[3], k[4]])]];
  const ne = par.filter(([, a, b]) => J(a) !== J(b)); ploho += ne.length;
  console.log(ne.length ? 'НЕ СОШЛОСЬ' : 'сошлось', path.basename(f), (fs.statSync(f).size / 1e6).toFixed(1) + ' МБ', ms + ' мс', '| г', P.grVsego, 'с', P.sek, 'слоёв', P.sloev, 'рамка', P.ramka.map(a => a.toFixed(1)).join(' '), 'слоты', P.slotyPechati.map(a => a + 1).join(), '|', Proverka.slova(P).map(a => a.u + ': ' + a.t.slice(0, 70)).join(' · '));
  ne.forEach(([n, a, b]) => console.log('   ', n, 'страница', J(a).slice(0, 200), '| программа', J(b).slice(0, 200)));
}
console.log(ploho ? 'НЕ СОШЛОСЬ: ' + ploho : 'всё сошлось'); process.exit(ploho ? 1 : 0);
