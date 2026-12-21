"""Шанырак-мандала как на фото: ровная основа 6 мм, высота по цвету, лепестки ступенями; внутри пусто. Цельный Ø255 × 9 мм (рисунок с фото: risunok_foto.py). Слоты: 1 зелёный (T0), 2 золото (T1), 3 свет (T2), 4 чёрный (T3), все PETG.
Низ — плоское лицо (зеркально), обод — звёздное плетение, потолок — паутинка, верх — уровни."""
import os
PART = os.environ['PART']                       # kryshka | dno
import math, sys, pickle, numpy as np, shapely
from shapely.geometry import Polygon, LineString, box, Point, MultiLineString
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
S = 127.5 / 115.0; RO = 115.0 * S          # Ø255 (голова 3 достаёт весь стол — проверено)
GLOW, GOLD, CLEAR, BROWN = 2, 3, 0, 1          # как заправлено: 1 зелёный, 2 чёрный, 3 свет, 4 золото          # CLEAR = зелёный
TEMP = {GLOW: 245, GOLD: 240, CLEAR: 240, BROWN: 240}; IDLE = 200
W = 0.45; TPU = -1
def K(w, h): return w * h / (0.75 * 0.3)
LAY = pickle.load(open('risunok_mandala.pkl', 'rb')); D = {n_: g_ for n_, g_, h_, c_ in LAY}
CX, CY = 128.0, 128.0          # белые полосы у края: головка 3 (свет) не левее X20
def tb(g, mirror=False):
    if mirror: g = affinity.scale(g, -1, 1, origin=(0, 0))
    g = affinity.scale(g, S, S, origin=(0, 0))
    return affinity.translate(g, CX, CY).buffer(0)
def circ(r): return Point(CX, CY).buffer(r, 720)
# --- буквы: без крошек (крошки уходят в фон), чуть жирнее
gl = D['glow'].buffer(0.2, join_style=1)
gl = unary_union([p for p in getattr(gl, 'geoms', [gl]) if p.area > 1.2])
D = dict(D); D['black_cal'] = D['black_cal'].union(D['glow']).difference(gl); D['glow'] = gl   # крошки букв — в фон, без пустот
_TC = dict(K=BROWN, Y=GOLD, W=CLEAR, G=GLOW)
TL = {n_: _TC[c_] for n_, g_, h_, c_ in LAY}
COLS = [(n_, D[n_], h_) for n_, g_, h_, c_ in LAY]
def exclusive(mirror):
    ex = []; taken = Polygon()
    for name, g, h in reversed(COLS):
        e = g.difference(taken).buffer(0); taken = taken.union(g); ex.append((name, tb(e, mirror), h))
    return ex
EXT = exclusive(False); EXB = exclusive(True)
FOOT = circ(RO)
# --- высоты
ZB = 0.0 if PART == 'kryshka' else 1.2; ZT = 17.4; ZC = ZT - 0.6
RIN = 104.0 * S                                      # стенка под ленту
WALL_IN = circ(RIN + 0.9).difference(circ(RIN))  # 2 линии
SHELF = circ(RIN).difference(circ(RIN - 1.5))    # полка под ленту, z < 5.0
def visor(zc):                                   # козырёк 45° над лентой: 15.8 → 16.8
    w = max(0.0, min(1.5, zc - 15.15))
    return circ(RIN).difference(circ(RIN - w)) if w > 0.05 else Polygon()
POSTS = []
for r_, n_ in ((81.3 * S, 24), (37.0 * S, 12)):
    for k_ in range(n_):
        a = 2 * math.pi * (k_ + 0.5) / n_
        POSTS.append(Point(CX + r_ * math.cos(a), CY + r_ * math.sin(a)).buffer(1.6, 24))
POSTS = unary_union(POSTS)
SLOTZ = (5.0, 15.6)
def slot_hw(zc):                                 # щель внизу обода: 6 мм шириной, сверху «домиком» 45° — без мостов
    if not (SLOTZ[0] <= zc < SLOTZ[1]): return 0.0
    hw = 3.0 if zc < 12.8 else 3.0 - (zc - 12.8)
    return hw if hw > 0.3 else 0.0
GAP = circ(RO - 3.0).difference(circ(RIN + 0.9))   # пустота внутри обода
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
PURGE = box(4, 222, 34, 238)
assert FOOT.distance(box(TX, TY, TX + TS, TY + TS)) > 5 and FOOT.distance(PURGE) > 4, 'башня/сброс задевают деталь'
assert box(TX, TY, TX + TS, TY + TS).distance(box(210, 0, 256, 15)) > 10 and PURGE.distance(box(210, 0, 256, 15)) > 10, 'у линии прочистки'
assert FOOT.distance(box(206, 0, 256, 14)) > 2 and FOOT.bounds[3] <= 255.55 and FOOT.bounds[0] >= 0.45 and FOOT.bounds[1] >= 0.45 and FOOT.bounds[2] <= 255.55, 'за край стола'
CLEAR_ALL = unary_union([g for n, g, h in EXT + EXB if TL[n] == GLOW])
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
    n = o.ch; px = 8 + (n % 5) * 5.0; py = 225 + (n // 5 % 3) * 5.0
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
        f = 900 if d < 1.0 else 1800                  # пролёты теперь короткие (кольца через ≤7 мм) — можно быстрее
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

# --- уступы: (r_in, r_out, высота низа плиты). Плита зоны: чёрный +0,6, зелёный +1,2, свет +1,5, золото +1,8
ZONES = [(a_ * S, b_ * S, h_) for a_, b_, h_ in [(0.0, 39.9, 6.0), (39.9, 66.4, 6.0), (66.4, 80.7, 6.0), (80.7, 115.0, 6.0)]]   # как на фото: основа ровная 6 мм
REL = {BROWN: 0.6, CLEAR: 1.8, GLOW: 2.4, GOLD: 3.0}   # высота по цвету: чёрный < зелёный < белый < золото
R_STAR_IN = RO - DEPTH - W * 1.5
def zone_ring(k):
    a, b, H = ZONES[k]; return circ(b).difference(circ(a)) if a > 0 else circ(b)
def riser(k):                                     # стенка под краем плиты зоны k (кроме внешней — там звёздное плетение)
    a, b, H = ZONES[k]; return circ(b).difference(circ(b - 0.9))
def hollow(k):                                    # пустота под плитой зоны k
    a, b, H = ZONES[k]; ob = R_STAR_IN - 0.2 if k == len(ZONES) - 1 else b - 0.9
    return circ(ob).difference(circ(a)) if a > 0 else circ(ob)
ZREG = {}
for k in range(len(ZONES)):
    Z = zone_ring(k); taken = Polygon(); reg = {t: Polygon() for t in range(4)}
    for name, g, h in EXT:                         # EXT уже взаимоисключающие
        t = TL[name]; reg[t] = reg[t].union(g.intersection(Z))
    ZREG[k] = {t: v.buffer(0) for t, v in reg.items()}
_G = ZREG[len(ZONES) - 1][CLEAR]; PBAND = _G.difference(_G.buffer(-0.9, join_style=2)).buffer(0)   # внешний зелёный кант лепестков
HTOP = max(H + max(REL.values()) for _, _, H in ZONES)
BORE = R_STAR_IN - W / 2                          # внутренний край обода крышки
GAPL = 0.2                                        # зазор замка на сторону
SPIG = [BORE - GAPL - W / 2 - j * W for j in range(3)]   # центры колец буртика
SPH = 4.0                                         # высота буртика над дном
if PART == 'dno': HTOP = 1.2 + SPH
# опорные кольца в пустоте крышки: пролёт паутинки не больше 7 мм (иначе потолок провисает — фото 21.12)
SR = {}
for kk_, (a_, b_, H_) in enumerate(ZONES):
    last = kk_ == len(ZONES) - 1
    lo = a_; hi = (SPIG[-1] - W / 2 - 0.6 - 0.9) if last else b_ - 0.9   # у края — канал под буртик
    n_ = max(1, math.ceil((hi - lo) / 7.0))
    rr = [lo + j * (hi - lo) / n_ for j in range(1, n_)] + ([hi] if last else [])
    SR[kk_] = [r_ for r_ in rr if r_ > 3.0]
SR[0] = [2.0] + SR[0]                             # в центре тоже кольцо: пролёт ≤ 3 мм
def ringband(r): return circ(r + W / 2).difference(circ(r - W / 2))
zs = [round(0.2 * (i + 1), 3) for i in range(6)]
while zs[-1] < HTOP - 0.01: zs.append(round(zs[-1] + 0.3, 3))
HS = [zs[0]] + [round(zs[j] - zs[j - 1], 3) for j in range(1, len(zs))]
TOWER_ON[0] = True; TL_ = []
for i, z in enumerate(zs):
    h = HS[i]; zc = z - h / 2; k = K(W, h); ang = math.radians(45 + 60 * i)
    TL_.append((z, o.t)); o.layer(z); o.L = i + 1; print("слой", i, z, flush=True)
    if i == 1: o.b.append("M106 S90")
    TOW[0] = 0; done_tower = False
    def go(t):
        global done_tower
        tool(t, z)
        if not done_tower: tower(z, 13); done_tower = True
    if zc < ZB:                                                   # плоская сторона (на столе)
        reg, topb = face(EXB, 0.0, zc, i, z, k, ang, False)
        order = [BROWN, GOLD, CLEAR, GLOW] if i % 2 == 0 else [GLOW, CLEAR, GOLD, BROWN]
        REC[0] = None; DONE = []; LB[0] = len(o.b)
        for t in order:
            R = reg[t]
            if R.is_empty or R.area < 0.3: continue
            go(t); REC[0] = [] if i < 2 else None; DONE.append(R); f1 = (2400 if t in (BROWN, GOLD) else 1500) if i == 0 else None; COLLECT[0] = []
            if t == GLOW: o.b.append('M106 S64'); fill(R, z, 1500 if i == 0 else 2400, k * 1.05, ang)
            elif t == BROWN:
                if i < 3: scales(R, z, f1 or 6000, k); gaps(R, z, 1800, k)
                else: fill(R, z, f1 or 7200, k, ang)
            else: fill(R, z, f1 or 4200, k * 1.03, ang)
            flush()
            if REC[0] is not None: patch(R.buffer(0.3).intersection(unary_union(DONE)), z, k)
            if t == GLOW: o.b.append("M106 S90")
        continue
    if PART == 'dno':                                             # буртик-замок, только чёрный
        TOWER_ON[0] = False; tool(BROWN, z)
        sh = max(0.0, (zc - (HTOP - 0.9)) / 0.9) * 0.6             # фаска сверху 0,6 мм внутрь
        for rr_ in SPIG: path(list(circ(rr_ - sh).exterior.coords), z, 1800, k)
        continue
    # --- чёрный: стенки, потолки-паутинки, чёрные части плит
    go(BROWN); nk = len(ZONES) - 1
    if zc < ZONES[nk][2]:                                         # внешний обод — звёздное плетение
        band = int((zc - ZB) // 3.0); P = star_loop(RO, band); path(list(P), z, 1500, k)
        path(list(circ(R_STAR_IN).exterior.coords), z, 1500, k)
    if PART == 'kryshka':
        for kk in range(len(ZONES)):
            if zc < ZONES[kk][2]:
                for rr_ in SR[kk]: path(list(circ(rr_).exterior.coords), z, 3600, k)   # кольца внутри, не видны — быстро
    for kk in range(nk):
        if zc < ZONES[kk][2]:
            b = ZONES[kk][1]
            for rr_ in (b - W / 2, b - 1.5 * W): path(list(circ(rr_).exterior.coords), z, 1800, k)
    plates = {t: [] for t in range(4)}
    for kk, (a, b, H) in enumerate(ZONES):
        sup = unary_union([circ(RO).difference(circ(b - 0.95 if kk < nk else R_STAR_IN - 0.3))] + ([circ(a).difference(circ(a - 0.95))] if a > 0 else []))
        if PART == 'kryshka' and SR[kk]: sup = unary_union([sup] + [ringband(r_) for r_ in SR[kk]])
        if H - 0.6 <= zc < H - 0.3:                               # 1-й слой потолка: паутинка от стенок
            o.b.append("M106 S255"); web(hollow(kk).buffer(-0.01), sup, z, k); o.b.append("M106 S90")
        elif H - 0.3 <= zc < H:                                   # 2-й слой: редкие линии поперёк
            COLLECT[0] = []; lines(hollow(kk).buffer(0.3), z, ang, 3000, K(0.5, h), step=2.5); flush()
        for t in range(4):
            R0 = ZREG[kk][t]
            if R0.is_empty: continue
            if t == CLEAR and kk == nk:                           # лепестки ступенями: середина 1,2, кант 1,8
                if H <= zc < H + 1.2: plates[t].append(R0)
                elif H + 1.2 <= zc < H + REL[t]: plates[t].append(PBAND)
            elif H <= zc < H + REL[t]: plates[t].append(R0)
    for t in [BROWN, CLEAR, GOLD, GLOW]:
        if not plates[t]: continue
        R = unary_union(plates[t])
        if R.area < 0.3: continue
        go(t); COLLECT[0] = []
        if t == GLOW: o.b.append('M106 S64')
        fill(R, z, 2400 if t == GLOW else (4200 if t == CLEAR else 5400), k * (1.03 if t in (CLEAR, GLOW) else 1.0), ang)
        flush()
        if t == GLOW: o.b.append("M106 S90")
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Shanyrak mandala")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\n" + "\n".join("M104 S%d T%d" % (IDLE, t_) for t_ in range(4) if t_ != BROWN))
out = "Shanyrak255_%s.gcode" % PART
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,3,4", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print('BORE %.3f SPIG %s SR %s' % (BORE, SPIG, {k_: [round(r_, 1) for r_ in v_] for k_, v_ in SR.items()})); print("%s: %d ч %d мин, %.1f г (T0 зел/T1 чёрн/T2 свет/T3 зол %s), слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, gs, o.L, o.ch))
TL_.append((99, o.t)); dt = [(TL_[j][0], TL_[j + 1][1] - TL_[j][1]) for j in range(len(TL_) - 1)]
print('по слоям, мин:', ' '.join('%.1f:%d' % (z_, t_ / 60) for z_, t_ in dt))
