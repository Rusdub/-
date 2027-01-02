"""Проверка G-code перед отправкой: NaN, рамка стола (как в приложении), висящие места (aircheck),
дыры в заливке первого слоя (картинка красным). Запуск: python3 -I proverka.py файл.gcode [слой=0]"""
import re, sys, subprocess
from shapely.geometry import LineString
from shapely.ops import unary_union
from PIL import Image, ImageDraw
F = sys.argv[1]; LL = int(sys.argv[2]) if len(sys.argv) > 2 else 0
txt = open(F).read(); bad = []
if 'nan' in txt.lower(): bad.append('NaN в координатах')
st = False; purge = 0; b = [1e9, 1e9, -1e9, -1e9]; L = -1; x = y = 0; segs = []; zt = 0.; sh = []; otn = 'M83' in txt      # sh — ширина каждой нити по подаче, если она относительная; иначе 0,46
for l in txt.split('\n'):
    if 'start_gcode end' in l: st = True
    if l.startswith(';LAYER:'): L = int(l[7:])
    if L == LL == 0 and ' Z' in l and l[:2] in ('G0', 'G1'): mz = re.search(r' Z([\d.]+)', l); zt = float(mz[1]) if mz else zt
    m = re.match(r'G([01]) (?:F\d+ )?X([\d.]+) Y([\d.]+)(.*)', l)
    if m:
        nx, ny = float(m[2]), float(m[3]); ext = m[1] == '1' and ' E' in m[4]
        if st and ext:
            b = [min(b[0], nx), min(b[1], ny), max(b[2], nx), max(b[3], ny)]
            if nx > 206 and ny < 14: purge += 1          # зона линии прочистки — по точкам, не по габариту
        if L == LL and ext and (nx, ny) != (x, y):
            segs.append(LineString([(x, y), (nx, ny)])); me = re.search(r' E([\d.]+)', m[4]); w = float(me[1]) * 2.405 / segs[-1].length / zt if otn and me and .1 < zt < .5 else .46; sh.append(w if .3 < w < 1.1 else .46)
        x, y = nx, ny
tools = set(re.findall(r'^T([0-3])\s*$', txt, re.M)); mg = 0.4   # стол берёт 0,5–255,5 (линейки слотами 3 и 4); башня в G-code проверяется так же, по точкам
if not (b[0] >= mg and b[1] >= mg and b[2] <= 256 - mg and b[3] <= 256 - mg) or purge: bad.append('рамка стола %s (край %.1f мм)%s' % ([round(v, 1) for v in b], mg, ', в зоне прочистки точек %d' % purge if purge else ''))
cov = unary_union([s.buffer(max(.23, w / 2), cap_style=2) for s, w in zip(segs, sh)])
outer = cov.buffer(0.5).buffer(-0.5)   # контур слоя
holes = [p for p in getattr(outer.difference(cov), 'geoms', []) if p.geom_type == 'Polygon' and p.area > 0.5 and not p.buffer(-0.25).is_empty]   # дыра шире 0,5 мм
S = 4; im = Image.new('RGB', (256 * S, 256 * S), 'white'); d = ImageDraw.Draw(im)
for s in segs: d.line([(a * S, (256 - c) * S) for a, c in s.coords], fill=(60, 60, 60), width=1)
for p in holes:   # красным только сами широкие места: щель, что тянется кольцом, раньше закрашивала всё внутри себя
    w = p.buffer(-0.25).buffer(0.25)
    for q in getattr(w, 'geoms', [w]): d.polygon([(a * S, (256 - c) * S) for a, c in q.exterior.coords], fill=(220, 0, 0))
png = F.rsplit('.', 1)[0] + '_proverka.png'; im.save(png)
if holes: bad.append('дыр в слое %d шире 0,5 мм: %d (см. %s)' % (LL, len(holes), png))
air = subprocess.run([sys.executable, '-I', '/home/user/-/2_svetilniki/jaryq/aircheck.py', F], capture_output=True, text=True).stdout.strip().split('\n')[-1]
if not air.endswith(': 0'): bad.append('висит: ' + air)
print('OK' if not bad else 'ОШИБКИ:\n- ' + '\n- '.join(bad))
