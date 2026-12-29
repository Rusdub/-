"""Лампа «Кобыз» 38 см по картинке владельца (лист №2): размеры сняты с пикселей листа × M. python3 model.py — вес частей.
korpus — восьмёрка, печатается ЛИЦОМ ВНИЗ: окна, струны и нижняя пластина без опор; концы — винты со срезанными боками (RS 23, полутолщина 19).
osnova — подставка, печатается верхом вниз, снизу крышка на резьбе; abazhur — звёздное плетение со спицами и втулкой на резьбе."""
import math, sys, os, numpy as np
from scipy.interpolate import PchipInterpolator as PI
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
M, YB, YV = 1.795, 218., 88.; PI2 = 2 * math.pi; W = .45; LH = .3       # мм в пикселе; строки листа: верх подставки, плечико под абажуром
D = 38.4; PD = D / 2; RS, VR = 23., 11.7; HK = (YB - YV) * M              # толщина корпуса, резьба, высота корпуса между плечиками
_y = [88, 89.2, 90.5, 93, 96, 99, 102, 105, 108, 111, 114, 117, 120, 123, 126, 129, 132, 135, 138, 141, 144, 147, 150, 153, 156, 159, 162, 165, 168, 171, 174, 177, 180, 183, 186, 189, 192, 195, 198, 201, 204, 207, 210, 213, 216, 218]
_w = [13.7, 13.5, 11.8, 10.2, 10.4, 12.4, 15.8, 20.2, 24.2, 27, 29, 30.6, 31.5, 32, 32, 31.6, 30.7, 29.4, 28, 26.4, 25, 24.3, 24.2, 24.7, 25.9, 27.7, 30, 32.4, 34.7, 36.7, 38.3, 39.6, 40.5, 41, 41.2, 41.1, 40.7, 40.1, 39.1, 37.7, 35.9, 33.6, 30.9, 28, 25.4, 24.4]
SH = PI((YB - np.array(_y[::-1], float)) * M, np.array(_w[::-1]) * M)      # полуширина снаружи по высоте a (0 — подставка)
KI = PI([0, 12, 32, 178, 205, 217, HK], [0, .25, 1, 1, .5, 0, 0])
def oval(y0, a0, a1, r, n=160): t = np.linspace(0, PI2, n, endpoint=False); return Polygon(np.c_[r * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .96, (a0 + a1) / 2 + (a1 - a0) / 2 * np.sin(t)])
OK1 = oval(0, (YB - 146.6) * M, (YB - 109) * M, 20. * M); _c = (YB - 184) * M
OK2 = Polygon([(x, a if a > _c else _c + (a - _c) * 1.13) for x, a in np.array(oval(0, _c - 25.6 * M, _c + 26.5 * M, 24. * M).exterior.coords)])      # нижнее окно чуть каплей
OKNA = unary_union([OK1, OK2])
A_ = np.linspace(0, HK, 420)
def siluet(z):
    u = min(1., abs(z - PD) / PD); w = SH(A_) - 15. * KI(A_) * u ** 1.45; return Polygon(np.vstack([np.c_[w, A_], np.c_[-w[::-1], A_[::-1]]])).buffer(0)
def vint(z, vniz):
    """контур винта со срезанными боками в слое z: снаружи волна резьбы, высота a от плечика."""
    h = z - PD; a = np.arange(0, VR + .01, .15); X = []
    for zn in (1, -1):
        x = np.full(len(a), math.sqrt(max(RS * RS - h * h, 1.)))
        for _ in range(8): fi = np.arctan2(h * (1 if vniz else -1), x * zn); r = RS + .6 * np.sin(PI2 * a / 4. - 3 * fi) - .75 * np.maximum(0, a - VR + 1.6); x = np.sqrt(np.maximum(r * r - h * h, .5))
        X.append(x * zn)
    p = Polygon(np.vstack([np.c_[X[0], a], np.c_[X[1][::-1], a[::-1]]])).buffer(0); from shapely import affinity as af
    return af.translate(af.scale(p, 1, -1, origin=(0, 0)), 0, .02) if vniz else af.translate(p, 0, HK - .02)
RP = 15.6; GP = 42.                                                        # гнездо патрона E14 и его глубина от верха
def gnezdo(z):
    """полуширина каплевидного гнезда в слое z: крыша 38 град., срез наверху — мостик 6 мм."""
    h = z - PD; b = math.radians(38)
    if h < -RP or h > 17.: return 0.
    return math.sqrt(max(0, RP * RP - h * h)) if h < RP * math.cos(b) else max(0., (RP / math.cos(b) - h) / math.tan(b))
STR = [(-3.9 * M, -4.9 * M), (-1.1 * M, -1.6 * M), (1.4 * M, 1.6 * M), (3.9 * M, 4.9 * M)]; LAD0, LAD1 = (YB - 216) * M, (YB - 177) * M; HL = 4.5
LAD = Polygon([(-6.2 * M, LAD0), (6.2 * M, LAD0), (8.6 * M, (YB - 200) * M), (10.2 * M, LAD1 - 2), (9.6 * M, LAD1), (-9.6 * M, LAD1), (-10.2 * M, LAD1 - 2), (-8.6 * M, (YB - 200) * M)]).buffer(1.2).buffer(-.6)
S0, S1 = (YB - 206) * M, (YB - 93) * M; STRUNY = [LineString([(b, S0 + 8), (a, S1)]) for a, b in STR]
def geoms(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .3]
def kolca(g, w=W): return [(np.array(r.coords), w) for q in geoms(g) for r in (q.exterior, *q.interiors) if r.length > 1.5]
def shtrih(g, a, w=W):
    c, s = math.cos(a), math.sin(a); O = []
    for i, d in enumerate(np.arange(-300, 300, w)):
        l = LineString([(-s * d - c * 400, c * d - s * 400), (-s * d + c * 400, c * d + s * 400)][::1 if i % 2 else -1]).intersection(g)
        O += [(np.array(q.coords), w) for q in getattr(l, 'geoms', [l]) if q.geom_type == 'LineString' and q.length > .4]
    return O
def zub(ring, z, GL, sh=5.):
    """стенка плетением: зубцы от наружного края внутрь, полосы 1,8 мм со сдвигом на ползубца."""
    L = ring.length; n = max(4, int(round(L / sh))); f = np.arange(8 * n + 1) / 8; q = np.array([ring.interpolate(min(u / n, .99999) * L).coords[0] for u in f]); q[-1] = q[0]
    e = np.array([ring.interpolate((u / n * L + .4) % L).coords[0] for u in f]) - np.array([ring.interpolate((u / n * L - .4) % L).coords[0] for u in f]); e /= np.hypot(*e.T)[:, None] + 1e-9; nrm = np.c_[-e[:, 1], e[:, 0]]
    if ring.is_ccw is False: nrm = -nrm
    v = .5 + .5 * np.clip(1.35 * np.cos(PI2 * (f + .5 * (int(z / 1.8) % 2))), -1, 1); return q + nrm * (.25 + (GL - .25) * v)[:, None]
def korpus():
    """[(верх слоя, высота, [(точки, ширина)], цвет)] — цвет 1: лицо, спинка, струны (гладкое), 0: плетёный бок."""
    n = int(round(D / LH)); O = []
    for k in range(n):
        z = (k + .5) * LH; zt = (k + 1) * LH; s = siluet(z); v1, v0 = vint(z, False), vint(z, True); R = s.difference(OKNA); lico = k < 4; spina = k >= n - 4; Q = []; g = gnezdo(z); hv = HK + VR + 5
        G = box(-g, HK - (GP - VR), g, hv) if g > .4 else Polygon(); prov = box(-6, HK - (GP - VR) - 5, 6, HK - (GP - VR) + 3) if abs(z - PD) < 6 else Polygon(); dno = box(-15, -hv, 15, 9) if abs(z - PD) < 11 else Polygon()
        V = unary_union([s, v1, v0]).difference(OKNA).difference(G)
        if lico or spina:
            if lico: V = unary_union([V, LAD] + [l.buffer(.95, cap_style=2) for l in STRUNY])
            if lico and k < 3: V = V.difference(unary_union([l.buffer(1.75, cap_style=2).difference(l.buffer(.95, cap_style=2)).intersection(s.buffer(-1)).difference(LAD.buffer(.5)) for l in STRUNY]))
            Q += kolca(V.buffer(-W / 2)) + kolca(V.buffer(-1.5 * W)); Q += shtrih(V.buffer(-1.9 * W), math.radians(45 + 90 * (k % 2)))
            O.append((zt, LH, Q, 1)); continue
        if z < 2.1: Q += [q for l in STRUNY for q in kolca(l.buffer(.95 - W / 2, cap_style=2))] + [q for l in STRUNY for q in [(np.array(l.coords), W)]]
        if z < HL: Q += [q for j in range(3 if z < HL - 1 else 30) for q in kolca(LAD.buffer(-(j + .5) * W))]
        glad = z < 3. or z > D - 3.
        for p in geoms(R):
            r = p.exterior; r = r if r.is_ccw else type(r)(list(r.coords)[::-1])
            if glad: Q += [q for j in range(3) for q in kolca(Polygon(p.exterior).buffer(-(j + .5) * W))]
            else: Q.append((zub(r, z, 2.6), W)); Q += [(np.array(q.coords), W) for l in kolca(Polygon(p.exterior).buffer(-W / 2)) for q in ugol(l[0])]
            Q += [q for h in p.interiors for j in range(2) for q in kolca(Polygon(h).buffer((j + .5) * W))]
        # концы: винты, плечики, гнездо патрона, пол под ним с проходом для провода
        for v, a, b in ((v1, HK - 1.2, HK + .4), (v0, -.4, 1.2)):
            t = v.difference(G).difference(dno); Q += [q for j in range(3) for q in kolca(t.buffer(-(j + .5) * W))] if v is v0 else [q for j in range(3) for q in kolca(t.buffer(-(j + .5) * W))]
        if not G.is_empty: gg = G.intersection(box(-99, 0, 99, HK)); Q += [q for j in range(3) for q in kolca(gg.buffer((j + .5) * W, join_style=2).difference(prov).intersection(s))]
        # потолок спинки: от стенок внутрь по 0,36 мм на слой, дальше мостик до 6 мм
        dd = z - (D - 1.2); m = 22 + dd / LH * .36
        if m > 0: t = R.difference(G.buffer(.3) if not G.is_empty else G); Q += [q for j in range(3) for q in kolca(t.buffer(-(m - 1.35 + (j + .5) * W)))] if m > 1.35 else []
        O.append((zt, LH, Q, 0))
    return O
def ugol(P):
    """плетение без гладкой стенки: гладкая нить только у шеи и у плечиков."""
    m = (P[:, 1] > 205) | (P[:, 1] < 5); O = []
    for c in np.split(np.arange(len(P)), np.flatnonzero(np.diff(m.astype(int))) + 1):
        if m[c[0]] and len(c) > 2: O.append(LineString(P[c]))
    return O
RO, HO, RD = 37.4 * M, 18.3, 58.; T_ = np.linspace(0, PI2, 361)
def kr(r, w=W): return (np.c_[r * np.cos(T_), r * np.sin(T_)], w)
def osnova():
    """верхом вниз: круг 1,2 мм с отверстием под винт корпуса, внутри гнездо резьбы и рёбрышки, у края резьба крышки."""
    O = []
    for k in range(int(round(HO / LH))):
        z = (k + .5) * LH; R = RO - .9 * max(0., 1 - z / .9) ; a = z; r = RS + .4 + .6 * np.sin(PI2 * (VR - a) / 4. - 3 * -T_) + .6 * max(0., a - VR + 1.2) if a < VR else None; Q = [kr(R - W * (j + .5)) for j in range(3)]
        if z < 1.2:
            g = Point(0, 0).buffer(R - 3 * W, 180).difference(Polygon(np.c_[(r + 2 * W) * np.cos(T_), (r + 2 * W) * np.sin(T_)])); Q += shtrih(g, math.radians(45 + 90 * (k % 2)))
        if r is not None: Q += [(np.c_[(r + (j + .5) * W) * np.cos(T_), (r + (j + .5) * W) * np.sin(T_)], W) for j in range(3)]
        O.append(((k + 1) * LH, LH, Q, 1))
    return O
HA = 121.; RA = PI(np.array([0, 3, 6, 9, 13, 19, 25, 31, 38, 47, 58, 67.4]) * M, np.array([64.6, 64, 62, 59.2, 55.6, 51.6, 48.4, 46, 44.2, 43, 42.6, 43.2]) * M)
def zhgut(z, r, h, z0, n=38):
    """кромка — витой жгут, как на картинке."""
    u = (z - z0) / h; b = 3. * math.sqrt(max(0., 1 - (2 * u - 1) ** 2)); return [(np.c_[q * np.cos(T2), q * np.sin(T2)], W) for j in range(3) for q in [r + b * (.55 + .45 * np.abs(np.sin(n / 2 * T2 + 3.2 * u))) - .42 * j]]
T2 = np.linspace(0, PI2, 1441)
def abazhur():
    O = []; Z = np.arange(LH, HA + .01, LH)
    for zt in Z:
        z = zt - LH / 2; r = float(RA(z)); Q = []; n = 64; f = np.arange(8 * n + 1) / 8; b = int(z / 3.); t = f / n * PI2; GL = min(3.8, 1 + .65 * z, 1 + .65 * (HA - z)); q = r - GL / 2 + GL / 2 * np.clip(1.35 * np.cos(PI2 * (f + .6 * b)), -1, 1)
        Q.append((np.c_[q * np.cos(t), q * np.sin(t)], .5))
        if z < 7.: Q += zhgut(z, r - .6, 7., 0)
        if z > HA - 6.: Q += zhgut(z, r - .6, 6., HA - 6.)
        if z < 11.7:
            g = RS + .4 + .6 * np.sin(PI2 * z / 4. - 3 * T_) + .6 * max(0., 1.2 - z); Q += [(np.c_[(g + (j + .5) * W) * np.cos(T_), (g + (j + .5) * W) * np.sin(T_)], W) for j in range(3)]
            if z < 9.:
                for i in range(6):
                    for d in (-.9, -.45, 0, .45, .9): a = i * math.pi / 3 + .3; c, s = math.cos(a), math.sin(a); Q.append((np.array([(25. * c - d * s, 25. * s + d * c), ((r - GL + .3) * c - d * s, (r - GL + .3) * s + d * c)]), W))
        O.append((zt, LH, Q, 1 if z < 7 or z > HA - 6 else 0))
    return O
def ves(L): return sum(np.hypot(*np.diff(p, axis=0).T).sum() * w * h for _, h, Q, _ in L for p, w in Q) * 1.24e-3
def vse(): return dict(korpus=korpus(), osnova=osnova(), abazhur=abazhur())
if __name__ == '__main__':
    for n, L in vse().items(): print(n, 'слоёв', len(L), 'вес %.0f г (цвет 1: %.0f)' % (ves(L), ves([q for q in L if q[3]])), 'высота печати %.1f' % L[-1][0])
    print('лампа %.0f мм, корпус по диагонали %.0f мм, ширина %.0f, абажур Ø%.0f' % (HO + HK + HA, HK + 2 * VR, 2 * SH(A_).max(), 2 * (RA(0) + 2)))
