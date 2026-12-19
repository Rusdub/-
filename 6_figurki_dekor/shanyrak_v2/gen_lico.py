"""Шанырак V2 — лицо Ø230, лицом ВВЕРХ (рельеф растёт от стола). Слоты: 1 свет (T0), 2 золото (T1), 3 прозрачный (T2), 4 коричневый (T3).
Свет и прозрачное — внизу (0–1,2 мм); выше: волна 2,4, решётка над-под 2,7–3,6, узел 3,4, рама 3,6, орнаменты 4,0.
Коричневый верх (последние 0,4 мм) — «чешуя»; золото — плотная заливка; свет и окна — тонкая плотная заливка.
Снизу у обода паз под кольцо-корпус (шип кольца входит в паз)."""
import math, sys, pickle, numpy as np
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
GLOW, GOLD, CLEAR, BROWN = 0, 1, 2, 3
TEMP = {GLOW: 245, GOLD: 240, CLEAR: 240, BROWN: 240}; IDLE = 200
W = 0.45; TPU = -1
def K(w, h): return w * h / (0.75 * 0.3)
MIRROR = len(sys.argv) > 1 and sys.argv[1] == 'zad'
D, HGT, COL = pickle.load(open('risunok.pkl', 'rb'))
CX, CY = 128.0, 134.0
def tb(g):
    if MIRROR: g = affinity.scale(g, -1, 1, origin=(0, 0))
    return affinity.translate(g, CX, CY).buffer(0)
TOOL = dict(W=CLEAR, G=GLOW, K=BROWN, Y=GOLD)
# --- решётка над-под: пучки, клетки пересечений

bA = [affinity.rotate(box(-40, off - 2.5, 40, off + 2.5), 45, origin=(0, 0)) for off in (-8.6, 0.0, 8.6)]
bB = [affinity.rotate(box(-40, off - 2.5, 40, off + 2.5), -45, origin=(0, 0)) for off in (-8.6, 0.0, 8.6)]
bars = D['bars']; over_hi, over_mid, under = [], [], []
for i, a in enumerate(bA):
    for j, b in enumerate(bB):
        c = a.intersection(b)
        ta, tb_ = (a, b) if (i + j) % 2 == 0 else (b, a)              # шахматка: кто сверху
        over_hi.append(c); near = c.buffer(3.0)
        over_mid.append(ta.intersection(near).difference(c)); under.append(tb_.intersection(near).difference(c))
OH = unary_union(over_hi).intersection(bars); OM = unary_union(over_mid).intersection(bars).difference(OH); UN = unary_union(under).intersection(bars).difference(OH).difference(OM)
COLS = [('white', D['white'], 1.2), ('glow', D['glow'], 1.2), ('black_cal', D['black_cal'], 1.2), ('gold_lo', D['gold_lo'], 2.4), ('black_mid', D['black_mid'], 2.4),
        ('bars_lo', UN, 2.6), ('bars', bars.difference(OH).difference(OM).difference(UN), 3.0), ('bars_mid', OM, 3.3), ('bars_hi', OH, 3.6),
        ('knot', D['knot'], 3.4), ('frame', D['frame'], 3.6), ('orn', D['orn'], 4.0)]
TL = dict(white=CLEAR, glow=GLOW, black_cal=BROWN, gold_lo=GOLD, black_mid=BROWN, bars_lo=BROWN, bars=BROWN, bars_mid=BROWN, bars_hi=BROWN, knot=GOLD, frame=BROWN, orn=GOLD)
# исключающие области: позже в списке — главнее (как в превью)
EX = []; taken = Polygon()
for name, g, h in reversed(COLS):
    e = g.difference(taken).buffer(0); taken = taken.union(g); EX.append((name, tb(e), h))
FOOT = tb(Point(0, 0).buffer(115, 512))
GROOVE = tb(Point(0, 0).buffer(111.6, 512).difference(Point(0, 0).buffer(108.4, 512)))   # паз 3,2 × 1,2 под шип кольца (шип 2,8)
ZG = 1.2
def regions(zc):
    r = {t: [] for t in range(4)}
    for name, g, h in EX:
        if zc < h and not g.is_empty: r[TL[name]].append(g)
    r = {t: unary_union(v).buffer(0) if v else Polygon() for t, v in r.items()}
    if zc < ZG: r[BROWN] = r[BROWN].difference(GROOVE)
    return r
def top_brown(zc):
    return unary_union([g for name, g, h in EX if TL[name] == BROWN and h - 0.4 <= zc < h]) if True else None
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
print('габарит на столе', [round(v, 1) for v in FOOT.bounds])
TX, TY, TS = 228.0, 226.0, 12.0
PURGE = box(222, 26, 252, 40)
assert FOOT.distance(box(TX, TY, TX + TS, TY + TS)) > 5 and FOOT.distance(PURGE) > 4, 'башня/сброс задевают деталь'
assert box(TX, TY, TX + TS, TY + TS).distance(box(210, 0, 256, 15)) > 10 and PURGE.distance(box(210, 0, 256, 15)) > 10, 'у линии прочистки'
assert FOOT.bounds[1] >= 14 and FOOT.bounds[3] <= 254 and FOOT.bounds[0] >= 2 and FOOT.bounds[2] <= 254, 'за край стола'
_clear_all = unary_union([g for n, g, h in EX if TL[n] == CLEAR])
assert _clear_all.bounds[0] >= 20 and PURGE.bounds[0] >= 20 and TX >= 20, 'головка 3 (прозрачный) левее X20 не достаёт'
o = Out(); o.tool = BROWN; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
TOW = [0]; TOWER_ON = [False, 0.2]
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
_T = open('/home/user/-/6_figurki_dekor/tumarsha/gen_lico.py').read()
exec(_T[_T.index("from scipy.spatial import cKDTree"):_T.index("def scales(")])
exec(_T[_T.index("def scales("):_T.index("_glow0 = glow_fill")].replace("n = o.ch; px = 203 + (n % 8) * 5.5; py = 31 + (n // 8 % 4) * 5.5", "n = o.ch; px = 224 + (n % 5) * 5.5; py = 28 + (n // 5 % 3) * 5.0"))
exec(_T[_T.index("_glow0 = glow_fill"):_T.index("RIMB = ")])
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 224 + (n % 5) * 5.5; py = 28 + (n // 5 % 3) * 5.0
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, IDLE, o.tool, t, TEMP[t], t))
    e1, e2 = (6.0, 4.3) if t in (GLOW, CLEAR) else (3.5, 2.5)          # на свет и прозрачный — промывка ×1,7
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E%.1f F1200\nG1 E%.1f F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, e1, e2, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
    if TOWER_ON[0]: tower(z, 4)
def fill(reg, z, f, k, ang):
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.3), z, ang, f, k); gaps(reg, z, f, k)
zs = [round(0.2 * (i + 1), 3) for i in range(20)]
LAST_CH = max(i for i, z in enumerate(zs) if not regions(z - 0.1)[CLEAR].is_empty)
print('слоёв', len(zs), 'последний слой с прозрачным/светом', LAST_CH)
TOWER_ON[0] = True
for i, z in enumerate(zs):
    zc = z - 0.1; h = 0.2; k = K(W, h); ang = math.radians(45 + 60 * i)
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S90")
    reg = regions(zc); topb = top_brown(zc)
    order = [BROWN, GOLD, CLEAR, GLOW] if i % 2 == 0 else [GLOW, CLEAR, GOLD, BROWN]
    TOW[0] = 0; done_tower = False
    for t in order:
        R = reg[t]
        if R.is_empty or R.area < 0.3: continue
        tool(t, z)
        if not done_tower: tower(z, 13); done_tower = True
        f1 = 1500 if i == 0 else None
        COLLECT[0] = []
        if t == GLOW: glow_fill(R, z, k, ang)
        elif t == BROWN:
            tp = R.intersection(topb) if not topb.is_empty else Polygon()
            if not tp.is_empty and i > 0: scales(tp, z, 4200, k)
            fill(R.difference(tp) if not tp.is_empty else R, z, f1 or 4800, k, ang)
        elif t == CLEAR: fill(R, z, f1 or 2400, k * 1.04, ang)
        else: fill(R, z, f1 or 3000, k, ang)
        if t == GLOW: o.b.append("M106 S64")
        flush()
        if t == GLOW: o.b.append("M106 S90")
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Shanyrak face up")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S%d T0\nM104 S%d T1\nM104 S%d T2" % (IDLE, IDLE, IDLE))
out = "Shanyrak_lico_zad.gcode" if MIRROR else "Shanyrak_lico.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,3,4", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (свет/зол/прозр/корич %s), слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, gs, o.L, o.ch))
