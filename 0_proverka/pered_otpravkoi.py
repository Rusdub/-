"""Одна проверка на всё, что уже портило печать. Запускать ПЕРЕД отправкой, все детали вещи сразу, главная (корпус) первой:
python3 -I 0_proverka/pered_otpravkoi.py корпус.gcode подставка.gcode абажур.gcode ...
Известно, сколько отдельных деталей в файле (с башней), — дописать: кольца.gcode=5.
СТОП — файл не отправлять, пока не исправлено или не объяснено владельцу первой строкой."""
import sys, os, re, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from spusk import spusk; from konec import konec; from kuski_cveta import kuski_cveta; from bystro import bystro; from dno import dno
from concurrent.futures import ThreadPoolExecutor as TP
D = os.path.dirname(os.path.abspath(__file__)); VIS = D + '/../2_svetilniki/lampy_oyu/visyat.py'; F = [a.rsplit('=', 1)[0] for a in sys.argv[1:]]; NADO = {a.rsplit('=', 1)[0]: int(a.rsplit('=', 1)[1]) for a in sys.argv[1:] if '=' in a}
def run(a):
    try: r = subprocess.run([sys.executable, '-I', *a], capture_output=True, text=True, timeout=400); return r.stdout + (('\nСБОЙ ' + r.stderr[-200:]) if r.returncode and not r.stdout else '')
    except subprocess.TimeoutExpired: return 'СБОЙ не успела'
def shapka(f):
    t = open(f, errors='ignore').read(); g = re.search(r'total filament used \[g\] = ([\d.]+)', t); v = re.search(r'estimated printing time.*?= (.*)', t); q = v[1] if v else ''
    h = sum(float(a) * k for a, k in zip([(re.search(r'(\d+)' + c, q) or [0, 0])[1] for c in 'dhm'], (24, 1, 1 / 60))); return float(g[1]) if g else 0., h, len(re.findall(r'\bnan\b', t, re.I))
BYLO = {f for f in F if os.path.exists(f[:-6] + '_proverka.png')}
P = [(f, n, a) for f in F for n, a in (('сдвиг', [D + '/sdvig.py', f]), ('висит', [VIS, f, '3']), ('куски', [D + '/kuski.py', f]), ('общая', [D + '/proverka.py', f]), ('лишнее', [D + '/lishnee.py', f]))]
with TP(4) as e: R = {(f, n): r for (f, n, a), r in zip(P, e.map(lambda q: run(q[2]), P))}
[os.remove(f[:-6] + '_proverka.png') for f in F if f not in BYLO and os.path.exists(f[:-6] + '_proverka.png')]
S = [shapka(f) for f in F]; plohо = 0
for i, f in enumerate(F):
    g, h, nan = S[i]; B = []; n = os.path.basename(f); print('\n%s: %.0f г, %.1f ч' % (n, g, h))
    if nan: B.append('NaN в файле')
    d, k = konec(f)                                     # файлы приложения до 23.1: в конце «втянуть всю нить», принтер отменяет печать
    if d > 30: B.append('втягивает %.0f мм нити разом (строка %d): принтер отменит печать' % (d, k))
    q = [t for t in spusk(f) if t[2] - t[1] > 3.2]      # абажур с полосами 30.12.2026: головка ушла к столу и смяла деталь
    if q: B.append('сопло спускается ниже готового: строка %d, Z%.1f при высоте детали %.1f мм — каретка сомнёт деталь' % max(q, key=lambda t: t[2] - t[1]))
    q = dno(f)                                          # лестница-календарь 02.01.2027: широкое дно 0,48 мм порвалось в руках
    if q and q[1] < .95: B.append('дно %.0f см² толщиной всего %.2f мм — порвётся (надо от 1 мм)' % q)
    q = bystro(f)
    if len(q) > 10: B.append('слоёв быстрее 3 с: %d, z %.1f–%.1f — не остынут и поплывут' % (len(q), min(q), max(q)))
    elif q: print('  слоёв быстрее 3 с: %d, z %.1f–%.1f' % (len(q), min(q), max(q)))
    for t, kol, m, zk, c in kuski_cveta(f):              # абажур «Домбыра» v4 30.12.2026: комки и волоски там, где второй цвет лежал кусочками
        if m > 150: B.append('второй цвет (%s) лежит кусочками короче 3 мм: %d из %d, больше всего на z %d–%d — будут комки и волоски (у «Домбыры» v4 было 310)' % (t, m, kol, zk, zk + 5))
        elif m > 40: print('  кусочки второго цвета (%s) короче 3 мм: %d из %d, больше всего на z %d–%d' % (t, m, kol, zk, zk + 5))
    if i and re.search(r'podstavk|osnov|kryshk', n) and g > .6 * S[0][0]: B.append('тяжёлая: %.0f %% веса главной детали (подставка «Домбыры» 30.12 была 110 %%)' % (100 * g / S[0][0]))
    for k in ('сдвиг', 'висит', 'куски', 'общая', 'лишнее'):
        if 'СБОЙ' in R[f, k] or not R[f, k].strip(): B.append('проверка «%s» не отработала' % k)
    if 'СТОП' in R[f, 'лишнее']: B.append('лишний пластик, нити выдавит наружу (обод «Мукарнаса» v5): ' + R[f, 'лишнее'].split('СТОП', 1)[1].strip()[:120])
    s = R[f, 'сдвиг']; q = [(int(a), b) for b, a in re.findall(r'z ([\d.]+–[\d.]+): дальше 0,34 мм (\d+) %', s)]; m = re.search(r'полос с браком (\d+) из (\d+)', s)
    if q and max(q)[0] >= 13: B.append('нить мимо нижней: до %d %% на z %s, плохих полос %s из %s (брак «Мукарнаса» — 13–44 %%)' % (*max(q), m[1], m[2]))
    elif q: print('  смотреть при печати: z', ', '.join('%s (%d %%)' % (b, a) for a, b in sorted(q, reverse=True)[:4]))
    for l in R[f, 'висит'].splitlines():
        w = re.search(r'СНАРУЖИ (\S+): .*?: ([\d.]+) мм', l)
        if w and (w[1] == 'хвост' or float(w[2]) > 5): B.append('висит снаружи: ' + l.strip()[:110])
    k = re.search(r'отдельных кусков: (\d+)', R[f, 'куски']); k = int(k[1]) if k else 0
    pol = [q for q in re.findall(r'x (\d+)…(\d+)  y (\d+)…(\d+)  z (0\.\d)…(0\.\d)', R[f, 'куски']) if q[4] == q[5] and min(int(q[1]) - int(q[0]), int(q[3]) - int(q[2])) <= 1 and max(int(q[1]) - int(q[0]), int(q[3]) - int(q[2])) >= 25]
    if pol: k -= len(pol); print('  полосок разгона на столе: %d (не детали)' % len(pol))
    bash = [q for q in re.findall(r'x (\d+)…(\d+)  y (\d+)…(\d+)  z 0\.\d', R[f, 'куски']) if int(q[1]) - int(q[0]) < 32 and int(q[3]) - int(q[2]) < 32]
    if f in NADO:
        if k != NADO[f]: B.append('кусков %d, а деталей в файле %d: что-то отвалилось или слиплось' % (k, NADO[f]))
        else: print('  кусков %d, сколько и деталей' % k)
    elif k == 2 and len(bash) == 1 and g > 20: print('  кусков 2: деталь и башня чистки')
    elif k != 1: B.append('кусков %d: объяснить каждый (башня?)' % k)
    for l in R[f, 'общая'].splitlines():
        if l.startswith('- ') : print('  proverka.py:', l[2:140])
    for b in B: print('  СТОП:', b)
    plohо += len(B)
print('\nвсего %.0f г, %.1f ч. %s' % (sum(q[0] for q in S), sum(q[1] for q in S), 'СТОП: %d, не отправлять' % plohо if plohо else 'по файлу замечаний нет; на печати не проверено, вид, резьбы и срезы смотреть отдельно'))
sys.exit(plohо > 0)
