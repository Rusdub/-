"""Спинка и верх сумочки «Щелкунчик»: спинка вставная (бусины вверх), золотая крышка-лента на защёлках (стоит на заднем крае), бант из бусин на двух грибках.
python3 gen_verh.py → Sumka_2_spinka_verh.gcode (19 см); SUMKA=255 python3 gen_verh.py → razmer_255/Sumka255_2_spinka_verh.gcode (25,5 см)"""
import sys, time
from obsh import *
t_start = time.time(); OUT = 'razmer_255/Sumka255_2_spinka_verh.gcode' if BIG else 'Sumka_2_spinka_verh.gcode'
ORD = [K_, R_, W_, G_]; ZAD = pattern('zad'); YH = XY(0, 1.46)[1]; ALL = box(-300, -300, 600, 600); HAT = box(-300, YH, 600, 600)
# ---------- раскладка на столе ----------
# места деталей на столе — в obsh.py: PX (спинка), KRY (крышка), BX, BY_ (бант), TW (башня)
# ---------- высоты ----------
ZB = [.3, .6, .9, 1.2]; HBS = ZB[-1]; ZC = HBS + DC          # полотно спинки 1,2 мм (в пазу корпуса запас 0,17 мм); середина бусин
ZL = ZB + [round(HBS + .3 * (i + 1), 3) for i in range(NR - 16)]; HL = ZL[-1]          # слои крышки: 27,6 мм (большая — 28,8): на 0,4 мм ниже полотна лица
ZW = [.3, .6, .9, 1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3., 3.3, 3.6, 3.9, 4.1, 4.3, 4.42, 4.54, 4.65, 4.95, 5.25, 5.5, 5.7, 5.9, 6.05, 6.2, 6.32, 6.43, 6.54, 6.65]          # слои банта: у верхушек бусин тоньше
if BIG: ZW = ZW[:15] + [4.6, 4.9, 5.2, 5.45, 5.65, 5.83, 5.98, 6.08, 6.18, 6.275, 6.5, 6.7, 6.9, 7.05, 7.19, 7.32, 7.45, 7.575]
# ---------- спинка: контур ----------
PR = A0.buffer(-1.32, join_style=2).buffer(-1.).buffer(1.).intersection(box(0, 0, 256, YH + .01))
EDGE = [q for q in ZAD if A0.exterior.distance(Point(*XY(*q))) < .1]; EH = [q for q in EDGE if q[1] < 1.5]
def disc(q, dz, rr=R): return Point(*XY(*q)).buffer(math.sqrt(max(0, rr * rr - dz * dz)), 24)
def base(zm):
    hat = unary_union([A0.buffer(.3, join_style=1)] + [disc(q, zm - ZC) for q in EH]).intersection(HAT).buffer(.12).buffer(-.12)
    return hat, (PR.buffer(-.15) if zm < .3 else PR)
def bead_lim(zb):
    """Где можно быть бусинам на высоте корпуса zb: не задеть борт, защёлки и губки; выше края борта (zb < −0,3) — свободно."""
    if zb < -.3: return ALL
    a = T + min(1., .1 + max(0, zb + .15) * .8) + .3; b = T + min(1.1, .3 + max(0, zb + .15) * .8) + .3
    return unary_union([A0.buffer(-1.35, join_style=2).difference(unary_union([strip(*q, -1, a).buffer(.3) for q in SNAP] + [strip(*q, -1, b).buffer(.3) for q in LIP])), HAT])
BE = {c: [q for q in ZAD if ZAD[q] == c and not (q in EDGE and q[1] > 1.5)] for c in ORD}
# ---------- крышка: контур по слоям ----------
TL = 1.5; HC = [(14, 1), (3, -10), (-3, -10), (-14, 1)]; seg = LineString([XY(*q) for q in HC]); NS = 36; NRW = 5 if BIG else 7
ROWS = [R + .25 + (HL - 2 * R - .5) / (NRW - 1) * j for j in range(NRW)]
LBE = [(*seg.interpolate(seg.length * i / NS).coords[0], z) for j, z in enumerate(ROWS) for i in range(NS + 1) if i % 2 == j % 2]
TON = []
for s in (1, -1):
    x = lambda v: X0 + s * (14 * U - v); y = lambda q: XY(0, RL + q * QL)[1]          # v — мм внутрь от середин бусин, q — от зацепа, в шагах малой сумки
    TON.append(unary_union([Polygon([(x(4.3), y(-5.75)), (x(2.3), y(-5.75)), (x(2.3), y(1.15)), (x(3.9), y(1.35)), (x(4.3), y(1.35))]), Polygon([(x(2.4), y(0)), (x(1.4), y(.265)), (x(1.4), y(.48)), (x(2.4), y(1.2))])]).intersection(A0.buffer(-.4)))
A0H = A0.intersection(HAT); INL = A0.buffer(-TL, join_style=2)
LO = [None] * len(ZL)
for k in range(len(ZL) - 1, -1, -1):
    h = ZL[k] - (ZL[k - 1] if k else 0); zm = ZL[k] - h / 2; g = [A0H] + [Point(a, b).buffer(math.sqrt(R * R - (zm - z) ** 2), 20) for a, b, z in LBE if abs(zm - z) < R - .02]
    if zm < .9 or zm > HL - .9: g.append(A0.buffer(.9))
    if k + 1 < len(ZL): g.append(LO[k + 1].buffer(-.31))
    LO[k] = unary_union(g).buffer(.12).buffer(-.12).intersection(HAT)
LREG = [unary_union([LO[k].difference(INL)] + ([t for t in TON] if ZL[k] <= 21.05 else [])) for k in range(len(ZL))]
LHOL = [None] * len(ZL); A05 = A0.buffer(-W)
for k in range(len(ZL)):
    g = LO[k]
    for j in range(k + 1, min(k + 4, len(ZL))): g = g.intersection(LO[j])
    if k + 3 >= len(ZL) or k < 2: g = Polygon()
    LHOL[k] = g.buffer(-.45).difference(A05)
if BIG: LHOL = svod(LHOL)
# ---------- бант: свои координаты, (0,0) — середина между грибками ----------
S1, S2 = (-1.5 * U, -1.5 * U), (1.5 * U, 1.5 * U); SLOT = HBS; ZCAV = 3.3; ZROOF = 4.3; ZBB = 4.0; ZLP = 2.7 if BIG else 2.0
def rect(x0, y0, x1, y1, r=.0): return box(x0, y0, x1, y1) if not r else box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, 8)
slot = []; cav = []; hull = []
for sx, sy in (S1, S2):
    sl = unary_union([box(sx - 1.8, sy - 5, sx + 1.8, sy), Point(sx, sy).buffer(1.8, 16), Point(sx, sy - 5).buffer(2.8, 24)])
    bump = Polygon([(sx + 1.9, sy - 1.5), (sx + .9, sy - 1.95), (sx + .9, sy - 2.35), (sx + 1.9, sy - 3.2)])          # пружинный язычок не пускает грибок назад
    slit = box(sx + 2.85, sy - 5, sx + 3.55, sy + 1.6)
    slot.append(unary_union([sl.difference(bump), slit])); cav.append(unary_union([rect(sx - 2.8, sy - 7.8, sx + 2.8, sy + 2.8, .6), box(sx + 1, sy - 5.2, sx + 3.8, sy + 1.9)])); hull.append(rect(sx - 4.2, sy - 9.2, sx + 5.2, sy + 4.2, 1.5))
SLOTS, CAV, HULL = unary_union(slot), unary_union(cav), unary_union(hull).convex_hull
LAT = [(S1[0] + a * U, S1[1] + b * U) for a in range(-6, 12) for b in range(-6, 12) if (a + b) % 2 == 0]
KN = [p for p in LAT if HULL.buffer(1.9 if BIG else .9).contains(Point(*p))]
BLK = unary_union([HULL.buffer(-.6)] + [Point(*p).buffer(R - .05, 24) for p in KN]).buffer(.15).buffer(-.15)
def loop(ang, L, wd, u0=0.):
    a = math.radians(ang); t = np.linspace(0, 2 * np.pi, 400); u = u0 + L * (1 - np.cos(t)) / 2; v = wd / 2 * np.sin(t) * (1 - .18 * np.cos(t)); P = np.c_[u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)]
    ls = LineString(P); n = int(round(ls.length / (6.81 if BIG else 5.05))); Q = [ls.interpolate(ls.length * i / n).coords[0] for i in range(n)]
    return ls, [q for q in Q if BLK.distance(Point(*q)) > 1.2]
LOOPS = [loop(a, L * (1.348 if BIG else 1), w * (1.348 if BIG else 1)) for a, L, w in ((128, 33, 16), (66, 31, 15.5), (190, 31, 15.5), (250, 24, 11))]
STR = unary_union([l.buffer(1.2) for l, _ in LOOPS]); LPB = [q for _, b in LOOPS for q in b]
def bow(z, h):
    """Бант в слое: (область, отдельные бусины [(x, y, радиус)])."""
    zm = z - h / 2; g = []; B = []; top = z > ZROOF + 1e-6
    if not top: g.append(BLK.difference(SLOTS) if z <= SLOT + 1e-6 else BLK.difference(CAV) if z <= ZCAV + 1e-6 else BLK)
    elif zm - ZBB < R: B += [(*p, math.sqrt(R * R - (zm - ZBB) ** 2)) for p in KN]
    if z <= 1.65: g.append(STR.difference(BLK.buffer(-.5)))
    if abs(zm - ZLP) < R:
        rr = math.sqrt(R * R - (zm - ZLP) ** 2)
        for p in LPB:
            if zm - ZLP > (1.2 if BIG else .9) and (top or BLK.distance(Point(*p)) > rr + .05): B.append((*p, rr))
            else: g.append(Point(*p).buffer(rr, 24))
    if not g: return None, B
    g = unary_union(g)
    if z <= SLOT + 1e-6: g = g.difference(SLOTS)
    elif z <= ZCAV + 1e-6: g = g.difference(CAV)
    if z < .31: g = g.buffer(-.12)
    return g.buffer(.06).buffer(-.12).buffer(.06), B
# ---------- печать ----------
o = Out(G_); tw = Tower(*TW, line=TWL); IN55 = A0.buffer(-.55)
def emit(paths, tmin):
    if not paths: return
    t = sum(float((np.hypot(*np.diff(p[0], axis=0).T) / np.broadcast_to(p[2], (len(p[0]) - 1,))).sum()) + .12 for p in paths); k = max(.4, min(1., t / tmin))
    for p in order(paths, o.x, o.y): o.ext(p[0], p[1], np.asarray(p[2]) * k, wipe=p[3])
def contour(reg, hol, h, hide=None, first=False, vo=50., vi=68., vf=52., we=1.6, minr=1.2):
    """Область: замкнутые нити по краю (начало там, где не видно), потом заполнение не пустого. hide: функция точка → чем больше, тем незаметнее."""
    P = []
    for q in parts(reg):
        in1 = parts(q.buffer(-W / 2))
        if not in1: P += [(L, W * h, 24., .8, None) for L in thin(q, W)]; continue
        for a in in1:
            for r in [a.exterior] + list(a.interiors):
                C = ring_pts(r)
                if len(C) < 3 or r.length < minr: continue
                d = np.array([hide(c) for c in C]) if hide else np.zeros(len(C)); i = int(d.argmax()); L = loop_from(C, C[i])
                v = np.full(len(L) - 1, vo)
                if hide: v = np.where(np.array([hide((L[j] + L[j + 1]) / 2) > .55 for j in range(len(L) - 1)]), vi, vo)
                P.append((L, W * h, np.full(len(v), 22.) if first else v, we, 'fix'))
        core = q.buffer(-W + .015)
        if hol is not None and not hol.is_empty: core = core.difference(hol)
        for L, w in fill_conc(core.buffer(-.02).buffer(.02)): P.append((L, w * h, 22. if first else vf, .6, None))
    return P
def sh(P, dx, dy): return [(np.asarray(p[0]) + (dx, dy),) + tuple(p[1:]) for p in P]
def put_lid(P): return [(KRY(np.asarray(p[0])),) + tuple(p[1:]) for p in P]
hid_lid = lambda c: A0.exterior.distance(Point(*c)) if A0.contains(Point(*c)) else -1.
def lid_paths(k): z = ZL[k]; h = z - (ZL[k - 1] if k else 0); return put_lid(contour(LREG[k], LHOL[k], h, hid_lid, k == 0))
def bow_paths(k):
    z = ZW[k]; h = z - (ZW[k - 1] if k else 0); g, B = bow(z, h); P = []
    if g is not None and not g.is_empty:
        if abs(z - (ZCAV + .3)) < .01: P = contour(g, g.buffer(1), h, None, False, 30., 30., 30.) + [(L, W * h, 26., .8, None) for L in infill(g.buffer(-W + .05), W, 0)]          # потолок над пазами: край и прямые мосты поперёк
        else: P = [(p[0], p[1], np.minimum(p[2], 36.), p[3], p[4]) for p in contour(g, None, h, lambda c: -BLK.distance(Point(*c)) - .01 * math.hypot(*c), k == 0)]
    for i, (x, y, rr) in enumerate(B):
        Q, A, V = bead_path(rr, h, math.pi / 4 + math.pi / 2 * ((k + i) % 4), last=rr < .8 and (abs(z - ZLP - R) < .01 or k + 1 == len(ZW))); P.append((Q + (x, y), A, np.where(V > 0, 46., 34.), .9, 'fix'))
    return sh(P, BX, BY_)
from multiprocessing import get_context
with get_context('fork').Pool(4) as pool: LID = pool.map(lid_paths, range(len(ZL)), chunksize=4); BOW = pool.map(bow_paths, range(len(ZW)), chunksize=2)
print('крышка и бант посчитаны', round(time.time() - t_start), 'с; рядов бусин на крышке', len(ROWS), 'бусин', len(LBE), '; бант: бусин', len(KN), '+', len(LPB), flush=True)
kl = kw = 0
def gold_to(z, tmin=7.):
    """Крышка и бант до высоты z (золотой головкой), по порядку высот."""
    global kl, kw
    while True:
        a = ZL[kl] if kl < len(ZL) else 1e9; b = ZW[kw] if kw < len(ZW) else 1e9
        if min(a, b) > z + .02: break
        if a <= b: o.layer(a, a - (ZL[kl - 1] if kl else 0)); emit(LID[kl], tmin); kl += 1
        else:
            br = abs(b - (ZCAV + .3)) < .01; o.layer(b, b - (ZW[kw - 1] if kw else 0))
            if br: o.w('M106 S255')
            emit(BOW[kw], tmin); kw += 1
            if br: o.w('M106 S130')
o.w('M106 S0'); tw.pad(o)
def tour(P):
    P = list(P); out = [min(P, key=lambda p: p[0] + p[1])]; P.remove(out[0])
    while P: q = min(P, key=lambda p: (p[0] - out[-1][0]) ** 2 + (p[1] - out[-1][1]) ** 2); out.append(q); P.remove(q)
    best = True
    while best:
        best = False
        for a in range(1, len(out) - 2):
            for b in range(a + 1, len(out) - 1):
                d = lambda i, j: math.dist(out[i], out[j])
                if d(a - 1, b) + d(a, b + 1) + 1e-6 < d(a - 1, a) + d(b, b + 1): out[a:b + 1] = out[a:b + 1][::-1]; best = True
    return out
# --- полотно спинки: чёрное, у шапки золотая кромка
for j, z in enumerate(ZB):
    h = z - (ZB[j - 1] if j else 0); hat, ring = base(z - h / 2); tb = 1.0 if j % 2 == 0 else 1.5; AIN = A0.buffer(-tb, join_style=2).intersection(HAT); first = j == 0; o.mark(z)
    if j == 1: o.w('M106 S130')
    for c in ([G_, K_] if o.T == G_ else [K_, G_]):
        if c != o.T: change(o, tw, c, z, 1); o.w('M106 S%d' % (0 if first else 130))
        o.layer(z, h)
        if c == G_: gold_to(z); o.layer(z, h); emit(sh(contour(hat.difference(AIN), None, h, hid_lid, first), PX, 0), 6.)
        else:
            BP = unary_union([AIN.buffer(.01), ring]).buffer(.05).buffer(-.05 - W / 2)
            for p in parts(BP): L = loop_from(ring_pts(p.exterior), (X0, 60)); o.ext(L + (PX, 0), W * h, 26. if first else 52., wipe=1.5)
            wi = W if first else .6
            for L in order([(L, None) for L in infill(BP.buffer(-W / 2 + .06), wi, 0 if j % 2 == 0 else 90)], o.x - PX, o.y): o.ext(L[0] + (PX, 0), wi * h, 32. if first else 52., wipe=1.)
print('полотно спинки готово; смен', len(o.chg), 'время', round(o.t / 3600, 2), 'ч', flush=True)
# --- бусины спинки
TO = {c: tour([XY(*q) for q in BE[c]]) for c in ORD if BE[c]}; nn = 0; od = [o.T] + [c for c in ORD if c != o.T]; ncut = 0
def cut_paths(p, h):
    r = []
    for P in contour(p, None, h, lambda c: 0, False, 30., 30., 38., .8, .9): r.append((P[0], P[1], P[2], P[3], P[4]))
    return r
for gi, g in enumerate(GR):
    Ht = ZC + g[-1][0]; o.mark(Ht); left = 3; o.hopd = HOPG if len(g) > 1 else HOP1; seq = od if gi % 2 == 0 else od[::-1]
    if seq[0] != o.T: seq = [o.T] + [c for c in seq if c != o.T]
    if gi == len(GR) - 1: seq = [c for c in seq if c != G_] + [G_]
    for c in seq:
        if c != o.T: change(o, tw, c, Ht, max(1, left)); left -= 1; o.w('M106 S130')
        if c == G_: gold_to(Ht)
        for dz, h in g:
            zt = ZC + dz; o.layer(zt, h); dm = dz - h / 2; rho = math.sqrt(max(0, R * R - dm * dm)); L = TO[c] if nn % 2 == 0 else TO[c][::-1]; nn += 1; LM = bead_lim(ZIN - (zt - h / 2)); LMi = LM.buffer(-rho) if LM is not ALL else None; hi = h > .22
            for bi, (x, y) in enumerate(L):
                if LMi is None or LMi.contains(Point(x, y)):
                    P, A, V = bead_path(rho, h, math.pi / 4 + math.pi / 2 * ((nn + bi) % 4), last=dz > R - .05 and rho < .8, sparse=dz < SPARSE); o.ext(P + (x + PX, y), A, np.where(V > 0, VI[0] if hi else VI[1], VO[0] if hi else VO[1]), wipe=.9 if rho > .8 else 1.1)
                else:
                    ncut += 1; p = Point(x, y).buffer(rho, 24).intersection(LM).buffer(-.2).buffer(.2)
                    for q in sh(cut_paths(p, h), PX, 0): o.ext(q[0], q[1], q[2], wipe=q[3])
print('бусины спинки готовы; смен', len(o.chg), 'подрезанных слоёв бусин', ncut, 'время', round(o.t / 3600, 2), 'ч', flush=True)
while kl < len(ZL): o.mark(ZL[kl]); gold_to(ZL[kl], 7.)
o.retract(1.2); o.zto(o.top + 5)
SLOT_ = '1 black, 2 red, 3 white, 4 GOLD - all PETG'
import subprocess
finish(o, OUT, SLOT_, int(o.t))
r = subprocess.run([sys.executable, '-I', HERE + '/vremya.py', OUT], capture_output=True, text=True).stdout; print(r.strip()); sec = int(float(r.split('=')[-1])) if '=' in r else int(o.t)
g = finish(o, OUT, SLOT_, sec)
print('ГОТОВО %s: %d ч %d мин, граммы ч/к/б/з %s = %.0f г, смен %d, строк %d, %.0f с' % (OUT, sec // 3600, sec % 3600 // 60, [round(v, 1) for v in g], sum(g), len(o.chg), len(o.ev), time.time() - t_start))
