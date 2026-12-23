"""Корпус сумочки «Щелкунчик» одной деталью: лицо вверх, борт стоит на столе задним краем, внутри опора (вынимается через спину).
python3 gen_korpus.py → Sumka_1_korpus.gcode (19 см); SUMKA=255 python3 gen_korpus.py → razmer_255/Sumka255_1_korpus.gcode (25,5 см)"""
import sys, time
from obsh import *
from shapely.ops import substring, linemerge
from shapely.geometry import MultiLineString
t_start = time.time(); OUT = 'razmer_255/Sumka255_1_korpus.gcode' if BIG else 'Sumka_1_korpus.gcode'
# ---------- высоты ----------
H = .3; Z1 = NR * H                                    # борт: 104 слоя по 0,3 = 31,2 (большая — 108, 32,4)
HB = .3; NB = 4; Z2 = Z1 + NB * HB                     # полотно лица 1,2 мм
ZC = Z2 + DC; ZTOP = Z1 - H                           # середина бусин лица; верх опоры (зазор в слой)
YE = XY(0, 1.52)[1]                                    # верхний торец ушей: выше — вход и крышка
FRONT = pattern('pered')
# ---------- бусины борта ----------
def runs():
    P = []; p = 0
    for i, n in enumerate(STEP):
        a, b = np.array(RC[i], float), np.array(RC[i + 1], float); m = 1 if n < 0 else n
        P += [(a + (b - a) * k / m, (p + k) % 2) for k in range(m)]; p = (p + (0 if n < 0 else n)) % 2
    P.append((np.array(RC[-1], float), p)); right = [(c, r, p) for (c, r), p in P]
    return right + [(0., 32., 1)] + [(-c, r, p) for c, r, p in right[::-1]]
def side_col(c, r, d):
    if r < 1.5: return None                            # этот ряд — на крышке
    if r < 4.4 and abs(c) > 13.9 and (2 <= d <= 5 if BIG else 3 <= d <= 7): return G_          # золотая накладка с ушком
    return W_ if r < 13.2 else G_ if r < 16.5 else R_ if r < 25.5 else G_ if r < 28.6 else W_ if r < 32.6 else K_
BEADS = []                                             # x, y, z, цвет
for c, r, p in runs():
    for d in range(1, 7 if BIG else 9):
        if d % 2 != p: continue
        q = side_col(c, r, d)
        if q is not None: BEADS.append((*XY(c, r), ZC - U * d, q))
EDGE = [(c, r) for c, r in FRONT if A0.exterior.distance(Point(*XY(c, r))) < .1]
E0 = [(*XY(c, r), ZC, FRONT[c, r]) for c, r in EDGE]
E_ring = [b for b, (c, r) in zip(E0, EDGE) if r > 1.5]
CONT = A0.exterior; CP = np.array(CONT.coords)
CL = CONT.length; CS = np.r_[0, np.cumsum(np.hypot(*np.diff(CP, axis=0).T))]
if CONT.project(Point(*XY(14, 5))) > CONT.project(Point(*XY(14, 7))): raise SystemExit('обход контура')
S_A = CONT.project(Point(*XY(14, 1.52))); S_B = CONT.project(Point(*XY(-14, 1.52)))
def feats(z):
    """Выступы внутрь на высоте z (середина слоя)."""
    F = []
    if z < 1.5: q = min(1., .1 + z * .8); F += [strip(a, b, T - .1, T + q) for a, b in SNAP] + [strip(a, b, T - .1, T + min(1.1, .3 + z * .8)) for a, b in LIP]
    if 2.7 < z < 4.5: F += [strip(a, b, T - .1, T + min(1.2, .3 + (z - 2.85) * .85)) for a, b in LEDGE]
    if 4.5 < z < 26:
        k = min(1., z - 4.5)
        F += [r if k >= 1 else r.intersection(A0.buffer(-T).difference(A0.buffer(-T - k)).buffer(.02)) for r in RIB]
    return F
INW = A0.buffer(-T, join_style=2)
def inner(z):
    p = max(0., min(1.5, z - (Z1 - 1.5))); I = A0.buffer(-T - p, join_style=2) if p > 0 else INW; F = [f for f in feats(z) if not f.is_empty]
    if z < H: I = I.buffer(.12)                       # первый слой распирает — вход для спинки чуть шире
    return I.difference(unary_union(F)) if F else I
# ---------- ушки для ремешка ----------
def lug2d(s):
    cx, cy = X0 + s * (14 * U + 6.2), XY(0, 1.52 + 1.61 * QL)[1]; c = Point(cx, cy).buffer(4.9, 32); b = [Point(X0 + s * (14 * U - .5), XY(0, 1.52 + r * QL)[1]) for r in (.3, 2.88)]
    return unary_union([c] + b).convex_hull.difference(Point(cx, cy).buffer(2.6, 24))
LUGS = [lug2d(1), lug2d(-1)]
def lug(z):
    if not 4.8 < z < 22.8: return []
    x = 14 * U + .3 + (z - 4.8) * 1.0          # откос 45° прямо от стенки
    return [l.intersection(box(X0 - x, 0, X0 + x, 256)) for l in LUGS]
LUGX = unary_union(LUGS).buffer(1.)
# ---------- наружный контур по слоям (сверху вниз: под каждым выступом — откос) ----------
LV = [((k + 1) * H, H) for k in range(NR)] + [(Z1 + (k + 1) * HB, HB) for k in range(NB)]
def discs(B, z): return [Point(x, y).buffer(math.sqrt(R * R - (z - zb) ** 2), 20) for x, y, zb, _ in B if abs(z - zb) < R - .02]
HP = box(0, 0, 256, YE); FULL = A0.buffer(.3, join_style=1)
OUTL = [None] * len(LV)
for k in range(len(LV) - 1, -1, -1):
    z, h = LV[k]; zm = z - h / 2
    if k >= NR: OUTL[k] = unary_union([FULL] + discs(E0 + BEADS, zm)).buffer(.12).buffer(-.12); continue
    g = [A0.intersection(HP)] + discs(BEADS + E_ring, zm)
    if z < .8: g.append(A0.buffer(.9))
    g.append(OUTL[k + 1].buffer(-.31))
    OUTL[k] = unary_union(g).buffer(.12).buffer(-.12).intersection(HP)
def full(k):                                            # вместе с ушками
    L = lug(LV[k][0] - LV[k][1] / 2) if k < NR else []
    return unary_union([OUTL[k]] + L) if L else OUTL[k]
FU = [full(k) for k in range(len(LV))]
HOL = [None] * len(LV)                                  # где бусина борта внутри пустая
A05 = A0.buffer(-W)
for k in range(NR):
    J = [FU[j] for j in range(k + 1, min(k + 4, len(LV)))]; g = FU[k]
    for j in J: g = g.intersection(j)
    if k < 2: HOL[k] = Polygon(); continue             # задний край борта сплошной
    HOL[k] = g.buffer(-.45).difference(unary_union([A05, LUGX]) if 4.5 < LV[k][0] < 23.5 else A05)
    if BIG and 4.5 < LV[k][0] < 23.5: HOL[k] = unary_union([HOL[k], g.buffer(-.45 - (LV[k][0] - 4.5)).difference(A05).intersection(LUGX)])          # под ушком пустота бусины сходится откосом, без мостов
if BIG: HOL[:NR] = svod([q if q is not None else Polygon() for q in HOL[:NR]])
# ---------- цвета борта: граница посередине между бусинами разных цветов ----------
def zone_cuts(zm, B, s0, s1, cyc=False):
    S = np.arange(s0, s1, .12); k = np.minimum(np.searchsorted(CS, S, side='right') - 1, len(CS) - 2); PP = CP[k] + (CP[k + 1] - CP[k]) * ((S - CS[k]) / (CS[k + 1] - CS[k]))[:, None]
    t = cKDTree([(x, y, z) for x, y, z, _ in B]); _, i = t.query(np.c_[PP, np.full(len(PP), zm)]); C = np.array([B[j][3] for j in i]); Z = []
    for s, c in zip(S, C):
        if Z and Z[-1][2] == c: Z[-1][1] = s
        else: Z.append([s, s, c])
    ch = True
    while ch and len(Z) > 1:                            # крошечные зоны отдаём соседу
        ch = False
        for i, a in enumerate(Z):
            if a[1] - a[0] < 2.2 and not (cyc and i in (0, len(Z) - 1)):
                j = i - 1 if i else 1; Z[j][0] = min(Z[j][0], a[0]); Z[j][1] = max(Z[j][1], a[1]); del Z[i]; ch = True; break
        M = []
        for a in Z:
            if M and M[-1][2] == a[2]: M[-1][1] = a[1]
            else: M.append(a)
        Z = M
    for i in range(len(Z) - 1): m = (Z[i][1] + Z[i + 1][0]) / 2; Z[i][1] = Z[i + 1][0] = m
    Z[0][0], Z[-1][1] = s0, s1
    return Z
def cut_line(s, a=9., b=5.):
    p = np.array(CONT.interpolate(s % CL).coords[0]); q = np.array(CONT.interpolate((s + .3) % CL).coords[0]); o = np.array(CONT.interpolate((s - .3) % CL).coords[0]); t = (q - o) / np.hypot(*(q - o)); n = np.array([-t[1], t[0]])
    if A0.contains(Point(*(p + n * .4))): n = -n
    return LineString([p + n * a, p - n * b])
def split_at(reg, cuts):
    g = unary_union([p.boundary for p in parts(reg)] + cuts); return [p for p in polygonize(g) if p.area > .02 and reg.contains(p.representative_point())]
BAND = A0.difference(A0.buffer(-T)).buffer(.01)
def s_of(p):
    q = p.intersection(BAND); q = q if not q.is_empty and q.area > .05 else p; return CONT.project(q.representative_point())
def band_at(s, half, p0, p1):
    """Кусок внутренней накладки вдоль контура вокруг места s (на углах повторяет угол)."""
    return A0.buffer(-p0, join_style=2).difference(A0.buffer(-p1, join_style=2)).intersection(CONT.interpolate(s % CL).buffer(math.hypot(half, (p0 + p1) / 2)))
ZS = [zone_cuts((2 * i + 1) * H, BEADS + E_ring, S_A, S_B) for i in range(NR // 2)]          # цвета борта на каждую пару слоёв
ORD = [K_, R_, W_, G_]; pos0 = {c: i for i, c in enumerate(ORD)}
def ring_layer(k, sub, rev):
    """Слой борта: {цвет: [области]}. sub 0/1 — нижний/верхний слой пары: у стыка цветов второй цвет в нижнем слое отступает, накладка сзади чередуется."""
    z, h = LV[k]; zm = z - h / 2; Z = [q[:] for q in ZS[k // 2]]
    if lug(zm):                                         # золото — не уже корня ушка
        m = 2.95 * U
        if Z[0][2] != G_: Z.insert(0, [S_A, S_A, G_]); Z.append([S_B, S_B, G_])
        Z[0][1] = Z[1][0] = max(Z[0][1], S_A + m); Z[-1][0] = Z[-2][1] = min(Z[-1][0], S_B - m)
    reg = FU[k].intersection(HP).difference(inner(zm)) if not lug(zm) else unary_union([OUTL[k].intersection(HP)] + lug(zm)).difference(inner(zm))
    cuts = []; IV = []; straps = []
    for i, (a, b, c) in enumerate(Z):
        for side, j in ((0, i - 1), (1, i + 1)):
            if not 0 <= j < len(Z): continue
            q = Z[j][2]; first = (pos0[c] < pos0[q]) != rev; s = a if side == 0 else b
            nearlug = min(abs(s - S_A), abs(s - S_B)) < 24
            if side == 1:
                cuts.append(cut_line(s))
                if zm > 5. and not nearlug and zm < Z1 - 1.9: straps.append((c if (first == (sub == 0)) else q, band_at(s, 2.4, T - .15, T + min(1., zm - 5.))))
        IV.append((a, b, c))
    res = {}
    for p in split_at(reg, cuts):
        s = s_of(p)
        for lo, hi, c in IV:
            if lo - .02 <= s <= hi + .02: res.setdefault(c, []).append(p); break
    for c, sp in straps: res.setdefault(c, []).append(sp)
    return {c: parts(unary_union([q.buffer(.004) for q in v])) for c, v in res.items()}
# ---------- опора: гофрированные листы, кверху расходятся ветками через 7 мм ----------
def ycurve(pts): r = [p[0] for p in pts]; x = [p[1] for p in pts]; return lambda q: np.interp(q, r, x)
RR = np.arange(-10.6, 39.2, .25); YY = XY(0, RR)[1]
WV = np.where(RR < 30, 1.4, 1.0) * np.sin(2 * np.pi * YY / 20.)
if BIG:
    SP = 6.5                                            # шаг верхних линий опоры; у каждого листа кверху пять ветвей: −2…+2 шага
    TIN = ycurve([(-11, 16.25), (31.5, 16.25), (34.5, 25.3), (40, 25.3)])(RR); TOU = np.where(RR < 32.3, 49.2, np.nan)          # в сапогах хватает внутреннего листа
else: TIN = ycurve([(-11, 14.), (31., 14.), (34.5, 18.75), (40, 18.75)])(RR)
if not BIG: TOU = ycurve([(-11, 38.5), (9.5, 38.5), (10.95, 30.7), (13.75, 30.9), (15.1, 38.5), (27.7, 38.5), (28.9, 33.25), (40, 33.25)])(RR)          # подобрано по пролётам: до 7,1 мм
_in = lambda s, y: (lambda g: max((abs(c[0] - X0) for q in g for c in q.coords if (c[0] - X0) * s > 0), default=0.))(lines_of(LineString([(X0 - 88, y), (X0 + 88, y)]).intersection(A0.buffer(-T - 1.5, join_style=2) if y < YE else A0.buffer(-1.3))))
XW = {s: np.array([_in(s, y) for y in YY]) for s in (1, -1)}          # где по каждой строке начинается откос борта
UGOL = .8 * np.exp(-((YY - YE - 1.) / 2.6) ** 2)          # справа у края шапки крайняя ветвь ближе к стенке: пролёт там был 7,6 мм
def sup_lines(zm):
    L = []; q_ = 1.5; b1 = (zm - (ZTOP - 10.5 * q_)) / q_; b2 = (zm - (ZTOP - 3.5 * q_)) / q_; bo = (zm - (ZTOP - 7.6 * q_)) / q_          # ветки: 1 мм вбок на 1,5 мм вверх
    A = 1. - .5 * min(1., max(0., (zm - (ZTOP - 16.5)) / 16.5))          # волна кверху вдвое мельче — пролёты ровнее
    for s in (1, -1):
        if BIG:
            n = math.floor((zm - (ZTOP - 2 * SP * q_)) / H + .501); m = n - math.floor(1.5 * SP * q_ / H + .5); a = min(1.5 * SP, .22 + .2 * (n - 1)); e = min(.5 * SP, .2 * m)          # сперва лист раздваивается и между ветвями растёт середина, потом каждая ветвь делится надвое
            for tr in (TIN, TOU): L += ([s * tr] if n != 1 else []) + [s * (tr + i * a + j * e + (UGOL * min(1., max(0., (zm - ZTOP + 3.) / 2.7)) if tr is TOU and s == i == j == 1 else 0.)) for i in ((1, -1) if n >= 1 else ()) for j in ((1, -1) if m >= 1 else (0,))]
            continue
        if b1 <= 0: L.append(s * TIN)
        elif b2 <= 0: L += [s * (TIN + b1), s * (TIN - b1)]
        else: L += [s * (TIN + q * 7 + e * b2) for q in (1, -1) for e in (1, -1)]
        L.append(s * TOU)
        if bo > 0:
            for tg in (np.where(XW[s] - TOU > 6.8, np.minimum(45.5, (TOU + XW[s]) / 2 - .1), np.nan), 31.5 + 0 * TOU):
                D = tg - TOU; D = np.where(np.abs(D) < .55, np.nan, D)
                L.append(s * (TOU + np.sign(D) * np.minimum(np.abs(D), bo)))
    out = []
    for x in L:
        xx = X0 + x + WV * A; ok = ~np.isnan(xx); run = []
        for i in range(len(xx) + 1):
            if i < len(xx) and ok[i]: run.append((xx[i], YY[i]))
            else:
                if len(run) > 3: out.append(LineString(run).simplify(.02))
                run = []
    return out
PLATE1 = OUTL[NR]                                       # первый слой полотна
KEEP = unary_union([A0.buffer(4.2).difference(A0.buffer(-T - 1.05)).intersection(box(0, 0, 256, YE + .001))]).buffer(.95)       # борт с замками — не подходить
HATZ = box(0, YE - .3, 256, 256)
PWP = PLATE1.buffer(-.35)
FEAT = unary_union([strip(a, b, 0, T + 1.2) for a, b in LEDGE + SNAP + LIP] + RIB + [band_at(z[1], 2.6, 0, T + 1.) for Z in ZS[8:-2] for z in Z[:-1]])
CLR = 1.05 if BIG else .85                              # от опоры до борта и замков
SRING = A0.buffer(-T - (1.3 if BIG else .9), join_style=2).difference(FEAT.buffer(CLR))
def sup_region(k):
    i = k // 2; p = max(0., min(1.5, (2 * i + 1.5) * H - (Z1 - 1.5)))             # свес борта в верхнем слое пары
    s = A0.buffer(-T - p - .58, join_style=2) if i == NR // 2 - 1 else SRING if p < .05 else SRING.intersection(A0.buffer(-T - p - CLR, join_style=2))
    return unary_union([s.intersection(box(0, 0, 256, YE + 1.2)), PWP.buffer(-.28).intersection(HATZ).difference(KEEP)]).buffer(.05)
def sup_layer(k):
    z, h = LV[k]; zm = z - h / 2
    if z > ZTOP + 1e-6: return []
    reg = sup_region(k); L = []
    for l in sup_lines(zm):
        for q in lines_of(l.intersection(reg)):
            if q.length > 3.: L.append(np.array(q.coords))
    pw = PWP.exterior.intersection(HATZ.difference(KEEP)); b = min(.62, zm - (ZTOP - .9)); b3 = min(1.2, zm - (ZTOP - 1.5))          # под краем шапки кверху три кольца: лента и край чёрного лежат на опоре
    G = [pw] + [max(parts(PWP.buffer(-q)), key=lambda p: p.area).exterior.intersection(HATZ.difference(KEEP.buffer(q))) for q in ([b] if b > .1 else []) + ([b3] if b3 - max(b, 0) > .4 else [])]
    from shapely.ops import linemerge
    for g in G:
        g = linemerge(g) if g.geom_type == 'MultiLineString' else g; L += [np.array(q.simplify(.015).coords) for q in lines_of(g) if q.length > 6]
    return L
# ---------- печать ----------
o = Out(G_); tw = Tower(); INNERL = A0.buffer(-.55)
def emit(paths, tmin):
    """paths: [(точки, сечение, скорость, протяжка, 'fix'|None)] одной головкой в одном слое; не быстрее tmin секунд."""
    if not paths: return
    t = sum(float((np.hypot(*np.diff(p[0], axis=0).T) / np.broadcast_to(p[2], (len(p[0]) - 1,))).sum()) + .12 for p in paths); k = max(.4, min(1., t / tmin))
    for p in order(paths, o.x, o.y): o.ext(p[0], p[1], np.asarray(p[2]) * k, wipe=p[3])
def region_paths(reg, hol, h, first=False, mid=None):
    """Область стенки: замкнутая нить по краю (начало внутри сумки), потом заполнение того, что не пустое."""
    P = []
    for q in reg:
        in1 = parts(q.buffer(-W / 2))
        if not in1:
            P += [(L, W * h, 25., 1., None) for L in thin(q, W)]; continue
        for a in in1:
            for r in [a.exterior] + list(a.interiors):
                C = ring_pts(r)
                if len(C) < 3 or r.length < 1.5: continue
                d = np.array([A0.exterior.distance(Point(*c)) if A0.contains(Point(*c)) else -9 for c in C]); i = int(d.argmax()); L = loop_from(C, C[i]); m = (L[1:] + L[:-1]) / 2
                ins = np.array([INNERL.contains(Point(*c)) for c in m]); v = np.where(ins, 70., 52.)
                P.append((L, W * h, np.full(len(v), 22.) if first else v, 1.6, 'fix'))
        core = q.buffer(-W + .015)
        if hol is not None and not hol.is_empty: core = core.difference(hol)
        for L, w in fill_conc(core.buffer(-.02).buffer(.02)): P.append((L, w * h, 22. if first else 55., .6, None))
    return P
o.w('M106 S0'); tw.pad(o)
SV = 0.
nslab = NR // 2
def calc(i):
    ks = (2 * i, 2 * i + 1); RG = [ring_layer(k, s, i % 2 == 0) for s, k in enumerate(ks)]; done = Polygon(); hi = {}
    for c in (ORD if i % 2 else ORD[::-1]):
        if not done.is_empty and c in RG[0]: RG[0][c] = parts(unary_union(RG[0][c]).difference(done.buffer(.62)).buffer(-.16).buffer(.16))
        hi[c] = done.buffer(.75); done = unary_union([done] + RG[1].get(c, []))
    return [{c: region_paths(v, HOL[k], LV[k][1], k == 0) for c, v in rg.items()} for k, rg in zip(ks, RG)], [sup_layer(k) for k in ks], hi
from multiprocessing import get_context
with get_context('fork').Pool(4) as pool: SLAB = pool.map(calc, range(nslab), chunksize=2)
if BIG:                                                 # опора растёт только из того, что под ней: висячие обрывки у стен убрать
    prev = None; cut_ = 0.; EDGH = PWP.exterior.intersection(HATZ).buffer(1.5)
    for i in range(nslab):
        SL = SLAB[i][1]
        for s in (0, 1):
            if not SL[s]: continue
            if prev is not None:
                q = []
                for l in SL[s]:
                    g = LineString(l)
                    if EDGH.contains(g): q.append(l); continue          # кольца под краем шапки не трогаем
                    v = g.intersection(prev); v = v if v.geom_type == 'LineString' else linemerge(v) if v.geom_type == 'MultiLineString' else MultiLineString([a for a in getattr(v, 'geoms', []) if a.geom_type == 'LineString'])
                    keep = [np.array(a.coords) for a in lines_of(v) if a.length > .6]; cut_ += g.length - sum(LineString(a).length for a in keep); q += keep
                SL[s] = q
            prev = unary_union([LineString(l).buffer(.6) for l in SL[s]])
    print('обрывков опоры убрано, мм:', round(cut_))
print('слои посчитаны', round(time.time() - t_start), 'с', flush=True)
for i in range(nslab):
    od = ORD if i % 2 else ORD[::-1]; ks = (2 * i, 2 * i + 1); RG, SL, HI = SLAB[i]; o.mark(LV[ks[1]][0])
    if i == 1: o.w('M106 S130')
    use = [c for c in od if RG[0].get(c) or RG[1].get(c)]; left = sum(1 for c in use if c != o.T)
    if use[0] != o.T and o.T in use: use.remove(o.T); use.insert(0, o.T)
    for c in use:
        if c != o.T:
            change(o, tw, c, LV[ks[1]][0], left); left -= 1
            o.w('M106 S%d' % (0 if i == 0 else 130))
        for s, k in enumerate(ks):
            z, h = LV[k]; o.layer(z, h); first = k == 0; o.high = HI[c] if s == 0 and not HI[c].is_empty else None
            v0 = o.vol[K_]
            if c == K_ and first: emit([(p.exterior.coords, W * h, 24., .8, None) for L in SL[s] for p in parts(LineString(L).buffer(.46, cap_style=2).intersection(sup_region(0).buffer(.02)))], 6)
            if c == K_ and SL[s]: emit([(L, .44 * h, 24. if first else 90. if z < ZTOP - 16.5 else 60., .8, None) for L in SL[s]], 6); SV += o.vol[K_] - v0
            emit(RG[s].get(c, []), 6.)
o.high = None
print('борт готов', round(time.time() - t_start), 'с; смен', len(o.chg), 'время', round(o.t / 3600, 2), 'ч', [round(v / 1000, 1) for v in o.vol], 'опора г', round(SV / 1000 * 1.27, 1), flush=True)
# ---------- полотно лица и цветная кромка ----------
ALLB = E0 + BEADS
for j in range(NB):
    k = NR + j; z, h = LV[k]; zm = z - h / 2; tb = 1.0 if j % 2 == 0 else 1.5; AIN = A0.buffer(-tb, join_style=2); Z = zone_cuts(zm, ALLB, 0., CL, True)
    if Z[0][2] == Z[-1][2]: Z[0][0] = Z[-1][0] - CL; Z.pop()
    reg = OUTL[k].difference(AIN); ps = split_at(reg, [cut_line(a) for a, _, _ in Z]); RG = {}
    for p in ps:
        s = s_of(p)
        for a, b, c in Z:
            if a - .02 <= s <= b + .02 or a - .02 <= s - CL <= b + .02: RG.setdefault(c, []).append(p); break
    od = ORD[::-1] if o.T == G_ else ORD; use = list(od)
    if use[0] != o.T: use.remove(o.T); use.insert(0, o.T)
    left = 3; o.mark(z)
    for c in use:
        if c != o.T: change(o, tw, c, z, left); left -= 1; o.w('M106 S%d' % (255 if j == 0 else 130))
        elif j == 0: o.w('M106 S255')
        o.layer(z, h)
        emit(region_paths(RG.get(c, []), None, h), 8.)
        if c == K_:
            BP = AIN.buffer(-W / 2)
            for p in parts(BP): L = loop_from(ring_pts(p.exterior), (X0, 60)); o.ext(L, W * h, 30. if j == 0 else 50., wipe=1.5)
            wi = W if j == 0 else .6
            for L in order([(L, None) for L in infill(BP.buffer(-W / 2 + .06), wi, 0 if j % 2 == 0 else 90)], o.x, o.y): o.ext(L[0], wi * h, 34. if j == 0 else 58., wipe=1.)
print('полотно готово', round(time.time() - t_start), 'с; смен', len(o.chg), 'время', round(o.t / 3600, 2), 'ч', flush=True)
# ---------- бусины лица ----------
STUD = [(-7, -4), (-4, -7)]                             # сюда надевается бант
BY = {c: [XY(*q) for q in FRONT if FRONT[q] == c] for c in ORD}
def tour(P):
    P = list(P); out = [min(P, key=lambda p: p[0] + p[1])]; P.remove(out[0])
    while P: q = min(P, key=lambda p: (p[0] - out[-1][0]) ** 2 + (p[1] - out[-1][1]) ** 2); out.append(q); P.remove(q)
    best = True                                         # 2-opt
    while best:
        best = False
        for a in range(1, len(out) - 2):
            for b in range(a + 1, len(out) - 1):
                d = lambda i, j: math.dist(out[i], out[j])
                if d(a - 1, b) + d(a, b + 1) + 1e-6 < d(a - 1, a) + d(b, b + 1): out[a:b + 1] = out[a:b + 1][::-1]; best = True
    return out
TO = {c: tour(BY[c]) for c in ORD}; STXY = {XY(*q) for q in STUD}; nn = 0
od = [o.T] + [c for c in ORD if c != o.T]
for gi, g in enumerate(GR):
    Ht = ZC + g[-1][0]; o.mark(Ht); left = 3; o.hopd = HOPG if len(g) > 1 else HOP1
    seq = od if gi % 2 == 0 else od[::-1]
    if seq[0] != o.T: seq = [o.T] + [c for c in seq if c != o.T]
    if gi == len(GR) - 1 and seq[-1] != G_: seq = [c for c in seq if c != G_] + [G_] if seq[0] != G_ else seq + [G_]
    for ci, c in enumerate(seq):
        if ci and c == G_ and seq[0] == G_ and gi == len(GR) - 1: pass
        if c != o.T: change(o, tw, c, Ht, max(1, left)); left -= 1; o.w('M106 S130')
        if gi == len(GR) - 1 and ci == 0 and c == G_ and seq.count(G_) > 1: continue
        for dz, h in g:
            zt = ZC + dz; o.layer(zt, h); dm = dz - h / 2; rho = math.sqrt(max(0, R * R - dm * dm)); L = TO[c] if nn % 2 == 0 else TO[c][::-1]; nn += 1
            for bi, (x, y) in enumerate(L):
                rr = max(rho, 1.5) if (x, y) in STXY else rho
                P, A, V = bead_path(rr, h, math.pi / 4 + math.pi / 2 * ((nn + bi) % 4), last=dz > R - .05 and rr < .8, sparse=dz < SPARSE); hi = h > .22
                o.ext(P + (x, y), A, np.where(V > 0, VI[0] if hi else VI[1], VO[0] if hi else VO[1]), wipe=.9 if rr > .8 else 1.1)
print('бусины готовы', round(time.time() - t_start), 'с; смен', len(o.chg), 'время', round(o.t / 3600, 2), 'ч', flush=True)
# ---------- грибки под бант ----------
if o.T != G_: change(o, tw, G_, ZC + R + .1, 1)
z = ZC + R; prof = []
while z < ZC + R + 2.85 - 1e-6: z += .19; d = z - .095 - ZC - R; prof.append((z, 1.5 if d < 1.35 else 1.5 + (d - 1.35) if d < 2.25 else 2.4 if d < 2.55 else 2.4 - (d - 2.55)))
for z, rr in prof:
    o.layer(z, .19); o.mark(z)
    for x, y in sorted(STXY): P, A, V = bead_path(rr, .19, nn); nn += 1; o.ext(P + (x, y), A, 14., wipe=1.2)
    o.zto(z + 1.); o.w('G4 P2500', 2.5); 
o.retract(1.2); o.zto(o.top + 5)
SLOT = '1 black, 2 red, 3 white, 4 GOLD - all PETG'
import subprocess
finish(o, OUT, SLOT, int(o.t))
r = subprocess.run([sys.executable, '-I', HERE + '/vremya.py', OUT], capture_output=True, text=True).stdout; print(r.strip()); sec = int(float(r.split('=')[-1])) if '=' in r else int(o.t)
g = finish(o, OUT, SLOT, sec)
print('ГОТОВО %s: %d ч %d мин, граммы ч/к/б/з %s = %.0f г, смен %d, строк %d, %.0f с' % (OUT, sec // 3600, sec % 3600 // 60, [round(v, 1) for v in g], sum(g), len(o.chg), len(o.ev), time.time() - t_start))
