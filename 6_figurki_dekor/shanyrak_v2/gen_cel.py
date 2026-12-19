"""Шанырак V2 цельный Ø230 × 21,4 мм. Слоты: 1 свет (T0), 2 золото (T1), 3 прозрачный (T2), 4 коричневый (T3), всё PETG.
0–1,2  дно-лицо (плоское, рисунок зеркально): коричневый фон «чешуёй», золото/свет/окна — плотной заливкой;
1,2–16,8  обод — звёздное плетение (коричневый) + гладкая стенка изнутри; внутри пусто; полка и козырёк под LED-ленту
          (лента до 10 мм) по стенке r104; стойки r81 и r37 держат потолок; щель 12×10 мм внизу — ввод ленты и провод;
16,8–17,4  потолок — паутинка от стенок, 2 редких креста (прозрачный — свет проходит; над ободом коричневый);
17,4–21,4  верхнее лицо уровнями (как превью): коричневый верх «чешуёй», решётка над-под, золото выше."""
import math, sys, pickle, numpy as np, shapely
from shapely.geometry import Polygon, LineString, box, Point, MultiLineString
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
GLOW, GOLD, CLEAR, BROWN = 0, 1, 2, 3
TEMP = {GLOW: 245, GOLD: 240, CLEAR: 240, BROWN: 240}; IDLE = 200
W = 0.45; TPU = -1
def K(w, h): return w * h / (0.75 * 0.3)
D, HGT, COL = pickle.load(open('risunok.pkl', 'rb'))
CX, CY = 128.0, 134.0
def tb(g, mirror=False):
    if mirror: g = affinity.scale(g, -1, 1, origin=(0, 0))
    return affinity.translate(g, CX, CY).buffer(0)
def circ(r): return Point(CX, CY).buffer(r, 720)
# --- буквы: без крошек (крошки уходят в фон), чуть жирнее
gl = D['glow'].buffer(0.2, join_style=1)
gl = unary_union([p for p in getattr(gl, 'geoms', [gl]) if p.area > 1.2])
D = dict(D); D['black_cal'] = D['black_cal'].union(D['glow']).difference(gl); D['glow'] = gl   # крошки букв — в фон, без пустот
# --- решётка над-под (верх)
bA = [affinity.rotate(box(-40, off - 2.5, 40, off + 2.5), 45, origin=(0, 0)) for off in (-8.6, 0.0, 8.6)]
bB = [affinity.rotate(box(-40, off - 2.5, 40, off + 2.5), -45, origin=(0, 0)) for off in (-8.6, 0.0, 8.6)]
bars = D['bars']; OHl, OMl, UNl = [], [], []
for i, a in enumerate(bA):
    for j, b in enumerate(bB):
        c = a.intersection(b); ta, tb_ = (a, b) if (i + j) % 2 == 0 else (b, a)
        OHl.append(c); nr = c.buffer(3.0); OMl.append(ta.intersection(nr).difference(c)); UNl.append(tb_.intersection(nr).difference(c))
OH = unary_union(OHl).intersection(bars); OM = unary_union(OMl).intersection(bars).difference(OH); UN = unary_union(UNl).intersection(bars).difference(OH).difference(OM)
TL = dict(white=CLEAR, glow=GLOW, black_cal=BROWN, gold_lo=GOLD, black_mid=BROWN, bars_lo=BROWN, bars=BROWN, bars_mid=BROWN, bars_hi=BROWN, knot=GOLD, frame=BROWN, orn=GOLD)
COLS = [('white', D['white'], 1.2), ('glow', D['glow'], 1.2), ('black_cal', D['black_cal'], 1.2), ('gold_lo', D['gold_lo'], 2.4), ('black_mid', D['black_mid'], 2.4),
        ('bars_lo', UN, 2.6), ('bars', bars.difference(OH).difference(OM).difference(UN), 3.0), ('bars_mid', OM, 3.3), ('bars_hi', OH, 3.6),
        ('knot', D['knot'], 3.4), ('frame', D['frame'], 3.6), ('orn', D['orn'], 4.0)]
def exclusive(mirror):
    ex = []; taken = Polygon()
    for name, g, h in reversed(COLS):
        e = g.difference(taken).buffer(0); taken = taken.union(g); ex.append((name, tb(e, mirror), h))
    return ex
EXT = exclusive(False); EXB = exclusive(True)
FOOT = circ(115.0)
# --- высоты
ZB = 1.2; ZT = 17.4; ZC = ZT - 0.6
RIN = 104.0                                      # стенка под ленту
WALL_IN = circ(RIN + 0.9).difference(circ(RIN))  # 2 линии
SHELF = circ(RIN).difference(circ(RIN - 1.5))    # полка под ленту, z < 5.0
def visor(zc):                                   # козырёк 45° над лентой: 15.8 → 16.8
    w = max(0.0, min(1.5, zc - 15.15))
    return circ(RIN).difference(circ(RIN - w)) if w > 0.05 else Polygon()
POSTS = []
for r_, n_ in ((81.3, 24), (37.0, 12)):
    for k_ in range(n_):
        a = 2 * math.pi * (k_ + 0.5) / n_
        POSTS.append(Point(CX + r_ * math.cos(a), CY + r_ * math.sin(a)).buffer(1.6, 24))
POSTS = unary_union(POSTS)
SLOTZ = (5.0, 15.6)
def slot_hw(zc):                                 # щель внизу обода: 6 мм шириной, сверху «домиком» 45° — без мостов
    if not (SLOTZ[0] <= zc < SLOTZ[1]): return 0.0
    hw = 3.0 if zc < 12.8 else 3.0 - (zc - 12.8)
    return hw if hw > 0.3 else 0.0
GAP = circ(115.0 - 3.0).difference(circ(RIN + 0.9))   # пустота внутри обода
PITCH, DEPTH = 3.9, 2.2
def star_loop(r, band):
    L = 2 * math.pi * r; N = max(8, round(L / PITCH)); n = N * 16; ph = 0.5 * (band % 2)
    u = np.arange(n) / n * N + ph; q = u - np.floor(u); d = DEPTH * (1 - np.abs(2 * q - 1)) + W / 2
    th = 2 * math.pi * np.arange(n) / n; rr = r - d
    P = np.c_[CX + rr * np.cos(th), CY + rr * np.sin(th)]; return np.vstack([P, P[:1]])
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
TX, TY, TS = 228.0, 226.0, 12.0
PURGE = box(222, 26, 252, 40)
assert FOOT.distance(box(TX, TY, TX + TS, TY + TS)) > 5 and FOOT.distance(PURGE) > 4, 'башня/сброс задевают деталь'
assert box(TX, TY, TX + TS, TY + TS).distance(box(210, 0, 256, 15)) > 10 and PURGE.distance(box(210, 0, 256, 15)) > 10, 'у линии прочистки'
assert FOOT.bounds[1] >= 14 and FOOT.bounds[3] <= 254 and FOOT.bounds[0] >= 2 and FOOT.bounds[2] <= 254, 'за край стола'
CLEAR_ALL = unary_union([g for n, g, h in EXT + EXB if TL[n] == CLEAR] + [circ(RIN)])
assert CLEAR_ALL.bounds[0] >= 20 and PURGE.bounds[0] >= 20 and TX >= 20, 'головка 3 (прозрачный) левее X20 не достаёт'
o = Out(); o.tool = BROWN; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
TOW = [0]; TOWER_ON = [False, 0.2]
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
_T = open('/home/user/-/6_figurki_dekor/tumarsha/gen_lico.py').read()
exec(_T[_T.index("from scipy.spatial import cKDTree"):_T.index("def tool(")])
exec(_T[_T.index("def scales("):_T.index("_glow0 = glow_fill")])
exec(_T[_T.index("_glow0 = glow_fill"):_T.index("RIMB = ")])
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 224 + (n % 5) * 5.5; py = 28 + (n // 5 % 3) * 5.0
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, IDLE, o.tool, t, TEMP[t], t))
    e1, e2 = (6.0, 4.3) if t in (GLOW, CLEAR) else (3.5, 2.5)
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E%.1f F1200\nG1 E%.1f F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, e1, e2, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
    if TOWER_ON[0]: tower(z, 4)
REC = [None]; LB = [0]
_ex0 = o.ex
def _ex(x, y, z, f, k=1.0):
    if REC[0] is not None: REC[0].append(((o.x, o.y), (x, y)))
    _ex0(x, y, z, f, k)
o.ex = _ex
def patch(reg, z, k):
    """заплатки: места области, куда не легла ни одна нить (крошки у букв и завитков)"""
    import re as _re
    sg = []; px_ = py_ = None
    for ln in '\n'.join(o.b[LB[0]:]).split('\n'):                  # покрытие — по самому G-code слоя
        m_ = _re.match(r'G([01]) X([\d.]+) Y([\d.]+)(.*)', ln)
        if m_:
            nx_, ny_ = float(m_[2]), float(m_[3])
            if m_[1] == '1' and ' E' in m_[4] and px_ is not None and (nx_, ny_) != (px_, py_): sg.append(LineString([(px_, py_), (nx_, ny_)]))
            px_, py_ = nx_, ny_
    if not sg: return
    cov = unary_union([q_.buffer(0.23, cap_style=2) for q_ in sg])
    left = reg.buffer(-0.05).difference(cov)
    for p in geoms(left):
        if p.geom_type != 'Polygon' or p.area < 0.3 or p.buffer(-0.18).is_empty: continue
        q = p.buffer(-0.08, join_style=1); q = max(geoms(q), key=lambda g: g.area) if not q.is_empty else p
        if q.geom_type != 'Polygon' or q.exterior.length < 0.3: continue
        _path0(list(q.exterior.coords), z, 900, k * min(1.2, p.area / (q.exterior.length * W)) * 1.3)
def fill(reg, z, f, k, ang):
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.3), z, ang, f, k); gaps(reg, z, f, k)
def web(N, P, z, k):                              # паутинка: кольца от опор внутрь, каждое ложится на соседнее
    d = 0.05
    while d < 120:
        Gp = P.buffer(d, join_style=1)
        if N.difference(Gp.buffer(0.2)).area < 0.3: break
        f = 600 if d < 4 else (900 if d < 10 else 1200)
        COLLECT[0] = []
        for g in geoms(Gp.boundary.intersection(N)):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.4: path(list(q.coords), z, f, k)
        flush()
        d += 0.42
FCACHE = {}
def face(EX, zc0, zc, i, z, k, ang, levels):
    """слой лица: области по инструментам"""
    reg = {t: [] for t in range(4)}; topb = []
    for name, g, h in EX:
        hh = h if levels else ZB
        if zc0 <= zc < zc0 + hh and not g.is_empty:
            reg[TL[name]].append(g)
            if TL[name] == BROWN and levels and zc0 + hh - 0.4 <= zc: topb.append(g)
    key = (id(EX), tuple(sorted(id(g) for t_ in reg for g in reg[t_])), tuple(sorted(id(g) for g in topb)))
    if key in FCACHE: return FCACHE[key]
    reg = {t: unary_union([g.buffer(0.005) for g in v]) if v else Polygon() for t, v in reg.items()}
    FCACHE[key] = (reg, (unary_union([g.buffer(0.005) for g in topb]) if topb else Polygon()))
    return FCACHE[key]
    return reg, (unary_union(topb) if topb else Polygon())
zs = [round(0.2 * (i + 1), 3) for i in range(6)]
while zs[-1] < ZC - 0.01: zs.append(round(zs[-1] + 0.3, 3))          # корпус слоем 0,3
while zs[-1] < ZT + 4.0 - 0.01: zs.append(round(zs[-1] + 0.2, 3))
HS = [zs[0]] + [round(zs[j] - zs[j - 1], 3) for j in range(1, len(zs))]
TOWER_ON[0] = True; cst = 0; TL_ = []
for i, z in enumerate(zs):
    h = HS[i]; zc = z - h / 2; k = K(W, h); ang = math.radians(45 + 60 * i)
    TL_.append((z, o.t)); o.layer(z); o.L = i + 1; print("слой", i, z, flush=True)
    if i == 1: o.b.append("M106 S90")
    TOW[0] = 0; done_tower = False
    def go(t):
        global done_tower
        tool(t, z)
        if not done_tower: tower(z, 13); done_tower = True
    if zc < ZB or zc >= ZT:                                      # лица
        bottom = zc < ZB
        reg, topb = face(EXB if bottom else EXT, 0.0 if bottom else ZT, zc, i, z, k, ang, not bottom)
        order = [BROWN, GOLD, CLEAR, GLOW] if i % 2 == 0 else [GLOW, CLEAR, GOLD, BROWN]
        REC[0] = None; DONE = []; LB[0] = len(o.b)
        for t in order:
            R = reg[t]
            if R.is_empty or R.area < 0.3: continue
            go(t); REC[0] = (REC[0] if REC[0] is not None else []) if bottom and i < 2 else None; DONE.append(R); f1 = (2400 if t in (BROWN, GOLD) else 1500) if i == 0 else None; COLLECT[0] = []
            if t == GLOW: o.b.append('M106 S64'); fill(R, z, 1500 if i == 0 else 2400, k * 1.05, ang)
            elif t == BROWN:
                tp = R.intersection(topb) if not topb.is_empty else Polygon()
                if bottom and i < 3: scales(R, z, f1 or 6000, k); gaps(R, z, 1800, k)
                else:
                    if not tp.is_empty: scales(tp, z, 6000, k); gaps(tp, z, 1800, k)
                    fill(R.difference(tp) if not tp.is_empty else R, z, f1 or 7200, k, ang)
            elif t == CLEAR: fill(R, z, f1 or 4200, k * 1.04, ang)
            else: fill(R, z, f1 or 5400, k, ang)
            if t == GLOW: o.b.append("M106 S64")
            flush()
            if REC[0] is not None: patch(R.buffer(0.3).intersection(unary_union(DONE)), z, k)
            if t == GLOW: o.b.append("M106 S90")
    elif zc < ZC:                                                 # корпус: всё коричневым
        go(BROWN); band = int((zc - ZB) // 3.0); hw = slot_hw(zc); sl = hw > 0
        SLOT = box(CX - hw, CY - 120, CX + hw, CY - 95)
        P = star_loop(115.0, band); Ls = LineString(P)
        inner = [circ(115.0 - DEPTH - W * 1.5).exterior, WALL_IN.buffer(-W / 2).exterior, circ(RIN + W / 2).exterior]
        segs = [Ls] + inner
        if sl: segs = [s.difference(SLOT) for s in segs]
        for s in segs:
            for q in geoms(s):
                if q.geom_type in ('LineString', 'LinearRing'): path(list(q.coords), z, 1500, k)
        if zc < SLOTZ[0] or sl:                                   # щёки щели (снизу — опора себе)
            for x_ in ((CX - 3 - W / 2, CX + 3 + W / 2) if zc < SLOTZ[0] else (CX - hw - W / 2, CX + hw + W / 2)):
                path([(x_, CY - 115 + 0.6), (x_, CY - RIN + 0.2)], z, 1200, k)
        extra = POSTS
        if zc < 5.0: extra = extra.union(SHELF)
        v = visor(zc)
        if not v.is_empty:                                        # козырёк: кольца с шагом 0,42 от стенки внутрь
            w_ = 1.5 - (circ(RIN - 1.5).area > 0) * 0 if False else max(0.0, min(1.5, zc - 15.15))
            r_ = RIN - w_ + W / 2
            while r_ < RIN - 0.04:
                ring_ = LineString(list(circ(r_).exterior.coords))
                for q in geoms(ring_.difference(SLOT) if sl else ring_):
                    if q.geom_type in ('LineString', 'LinearRing'): path(list(q.coords), z, 1500, k)
                r_ += 0.42
        if sl: extra = extra.difference(SLOT)
        COLLECT[0] = []; fill(extra, z, 2400, k, ang); flush()
    else:                                                         # потолок: паутинка, 2 креста
        walls_in = unary_union([circ(RIN), POSTS]).difference(circ(RIN).difference(circ(RIN - 1.5))) if False else None
        IN = circ(RIN - 1.5)                                      # над козырьком
        sup = unary_union([circ(RIN + 1).difference(IN), POSTS])
        Nin = IN.difference(POSTS).buffer(-0.01)
        Ng = GAP.buffer(-0.01)
        if cst == 0:
            go(CLEAR); o.b.append("M106 S255"); web(Nin, sup, z, k)
            go(BROWN); web(Ng, unary_union([circ(115).difference(GAP), WALL_IN]), z, k); o.b.append("M106 S90")
            go(BROWN); fill(circ(115).difference(circ(115 - 3.0)).union(WALL_IN).union(circ(RIN).difference(IN)), z, 2400, k, ang)
        else:
            go(CLEAR); COLLECT[0] = []; lines(Nin.union(POSTS).buffer(-0.2), z, (cst - 1) * math.pi / 2, 3000, K(0.5, h), step=2.5); flush()
            go(BROWN); COLLECT[0] = []; lines(Ng, z, (cst - 1) * math.pi / 2, 3000, K(0.5, h), step=2.5); flush()
            COLLECT[0] = []; fill(circ(115).difference(circ(115 - 3.0)).union(WALL_IN).union(circ(RIN).difference(IN)), z, 2400, k, ang)
        flush(); cst += 1
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Shanyrak one piece")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S%d T0\nM104 S%d T1\nM104 S%d T2" % (IDLE, IDLE, IDLE))
out = "Shanyrak_celnyi_230.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,3,4", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (свет/зол/прозр/корич %s), слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, gs, o.L, o.ch))
TL_.append((99, o.t)); dt = [(TL_[j][0], TL_[j + 1][1] - TL_[j][1]) for j in range(len(TL_) - 1)]
print('по слоям, мин:', ' '.join('%.1f:%d' % (z_, t_ / 60) for z_, t_ in dt))
