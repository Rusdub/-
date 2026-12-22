"""Детская обувь 20 см под щиток из звеньев. Всё чёрный TPU, печать плоско, без поддержек, на одну обувь — один файл (левая = правая).
Техника: подошва — борт косым плетением, внутри решётка-волна крест-накрест; верх — плетёная сетка с петлями под защёлки щитка; ремешок — плетёный.
Верх входит язычками в прорези борта и защёлкивается в закрытых карманах подошвы. Слот 2 = чёрный TPU."""
import math, os, sys, numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from shapely import affinity, prepared
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/..'); sys.path.insert(0, D + '/../../../3_vazy/vaza_kally')
from gen3 import HEAD, TAIL
import forma as f
K = f.KD; W, H = .45, .3; A = math.pi * (1.75 / 2) ** 2; SLOT = 2; TT = 2.1; DZ = 10.0       # TT — толщина верха
C29, S29 = f.AX[1], -f.AX[2]
# ---------- поверхность верха: дуга s, вдоль v (детские мм) ----------
_g = np.linspace(0, 130, 2601); _n = f.normal(_g); _a = np.r_[0, np.cumsum(np.arccos(np.clip((_n[1:] * _n[:-1]).sum(1), -1, 1)))]
ang = lambda s: np.interp(np.abs(s) / K, _g, _a)
flat = lambda s: np.sign(s) * (np.abs(s) - ang(s) * TT / 2)                       # середина толщины листа -> выкройка
vof = lambda s, y: (f.surf(np.asarray(s, float) / K, np.asarray(y, float) / K) @ f.AX) * K
def s_at(y, z):                                             # где поверхность на высоте z; DZ — верх опущен к ноге
    za = (z + DZ) / K - f.ZR - f.HWALL + (np.asarray(y, float) / K - f.Y0) * f.TA; return np.interp(-za, -f.az_, f.sl) * K
opn = lambda s: (f.surf(np.asarray(s, float) / K, f.yopen(np.asarray(s, float) / K)) @ f.AX) * K
fold = lambda s: (f.surf(np.asarray(s, float) / K, f.yfold(np.asarray(s, float) / K)) @ f.AX) * K
# ---------- подошва ----------
ZS, ZR_ = 8.1, 20.1; HWO = 48.7                             # верх стельки, верх борта, полуширина снаружи
P = np.array([(0, -105), (14, -103.5), (26, -96), (33, -84), (35.2, -72), (36.8, -60), (42, -47), (47.2, -36), (HWO, -25), (HWO, 0), (HWO, 30), (HWO, 64), (46.6, 78), (40, 92), (28, 102.5), (14, 107.4), (0, 108.5)], float)
_t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; _u = np.linspace(0, _t[-1], 420); R_ = np.c_[PchipInterpolator(_t, P[:, 0])(_u), PchipInterpolator(_t, P[:, 1])(_u)]
for _ in range(60): R_[1:-1] = .5 * R_[1:-1] + .25 * (R_[2:] + R_[:-2])
BASE = np.r_[R_, (R_ * (-1, 1))[::-1][1:-1]]; BASEP = Polygon(BASE)
TY = (-26., -5.5, 15., 35.5, 56.); XT0, XT1 = 45.9 - TT - .3, 46.2                # язычки верха; прорезь
_yy = np.array([-200, -56, -40, -33, 62, 65.7, 70.4, 77.2, 84.5, 91, 96, 200.]); _rt = np.array([15.0, 15.0, 19.2, ZR_, ZR_, 20.5, 21.8, 21.9, 21.3, 20.8, 20.4, 20.4]); rimtop = PchipInterpolator(_yy, _rt)
_xi = np.array([(-200, 60), (-52, 60), (-37, 42.0), (66, 42.0), (80, 60), (200, 60)], float)
INN = BASEP.buffer(-2.7).intersection(Polygon([(x, y) for y, x in _xi] + [(-x, y) for y, x in _xi[::-1]]))
tri = lambda u: np.abs(((u) % 1.0) * 2 - 1)
_L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[BASE, BASE[:1]], axis=0).T))]; _q = np.linspace(0, _L[-1], 2400, endpoint=False); BQ = np.c_[np.interp(_q, _L, np.r_[BASE[:, 0], 0]), np.interp(_q, _L, np.r_[BASE[:, 1], BASE[0, 1]])]
_d = np.roll(BQ, -1, 0) - np.roll(BQ, 1, 0); _d /= np.hypot(*_d.T)[:, None]; NQ = np.c_[_d[:, 1], -_d[:, 0]]; NP = round(_L[-1] / 6.0)
def outline(z):                                             # косое плетение: ромбы 6 мм, рельеф 1,1 мм
    u = _q / _L[-1] * NP; a = 1.1 * np.clip((z - 1.2) / 1.5, 0, 1); d = a * np.maximum(tri(u + z / 6.5), tri(u - z / 6.5)); return Polygon(BQ + NQ * d[:, None]).buffer(0)
GRV = unary_union([LineString([(-70, y0 + 9), (-52, y0), (-35, y0 + 9), (-17.5, y0), (0, y0 + 9), (17.5, y0), (35, y0 + 9), (52, y0), (70, y0 + 9)]).buffer(1.0, join_style=2) for y0 in np.arange(-118, 120, 8.5)])
def slots(z):
    if z < 2.1: return Polygon()
    h = 7.9 if z < 9.0 else 5.9; return unary_union([box(*((XT0, y - h, XT1, y + h) if s > 0 else (-XT1, y - h, -XT0, y + h))) for y in TY for s in (-1, 1)])
YB = np.linspace(-110, 112, 1111)
def ybands(m): r = []; e = np.r_[0, np.nonzero(np.diff(m.astype(int)))[0] + 1, len(m)]; return unary_union([box(-70, YB[a], 70, YB[b - 1]) for a, b in zip(e, e[1:]) if m[a] and b - a > 1]) if m.any() else Polygon()
def sole(z):                                                # -> (область, где сплошь, решётка)
    O = outline(z)
    if z < 1.5: return O.difference(GRV), O.difference(GRV)
    if z < 2.1: return O, O
    if z < ZS - .9: Q = O.difference(slots(z)); return Q, Polygon()
    if z < ZS: Q = O.difference(slots(z)); return Q, Q
    m = rimtop(YB) > z
    if not m.any(): return Polygon(), Polygon()
    Q = O.difference(INN.difference(ledge(z))).difference(slots(z)).intersection(ybands(m)); return Q, Q.intersection(ybands(rimtop(YB) < z + 1.0))
# ---------- верх: выкройка ----------
ys = np.linspace(-33, 65, 120); zb = ZR_ + .4; sb = s_at(ys, zb); vb = vof(sb, ys)
s0 = np.linspace(0, sb[0], 160); e_in = opn(s0) - 2.5; e_in = e_in + (vb[0] - e_in[-1]) * np.clip((s0 - s0[-1] + 16) / 16, 0, 1) ** 2      # край подъёма
sf = np.linspace(0, sb[-1], 160); kn = 36.0; e_fr = np.where(sf < kn, fold(sf) + 3.0, 0); vk = fold(kn) + 3.0; dk = (fold(kn) - fold(kn - .5)) / .5; tt = np.clip((sf - kn) / (sf[-1] - kn), 0, 1); hh = sf[-1] - kn
e_fr = np.where(sf < kn, e_fr, (2 * tt ** 3 - 3 * tt ** 2 + 1) * vk + (tt ** 3 - 2 * tt ** 2 + tt) * hh * dk + (-2 * tt ** 3 + 3 * tt ** 2) * vb[-1] + (tt ** 3 - tt ** 2) * hh * (-.1))
half = [(flat(a), b) for a, b in zip(s0, e_in)] + [(flat(a), b) for a, b in zip(sb, vb)] + [(flat(a), b) for a, b in zip(sf[::-1], e_fr[::-1])]
def tr(y0, z0, pts):                                        # (вдоль подошвы, вниз) -> выкройка
    s = float(s_at(y0, z0)); v = float(vof(s, y0)); return [(flat(s) + C29 * b - S29 * a, v + S29 * b + C29 * a) for a, b in pts]
TAB = [(-5.5, -4), (-5.5, 11.8), (-7.5, 11.8), (-4.6, 17.4), (-1.8, 17.4), (-1.8, 3), (1.8, 3), (1.8, 17.4), (4.6, 17.4), (7.5, 11.8), (5.5, 11.8), (5.5, -4)]
mir = lambda g: affinity.scale(g, -1, 1, origin=(0, 0)); both = lambda g: unary_union([g, mir(g)])
SHEET = Polygon(half).buffer(0); SHEET = both(SHEET.union(box(-.5, e_in[0], .5, e_fr[0]))); SHEET = SHEET.buffer(-2).buffer(2)
TABS = both(unary_union([Polygon(tr(y, zb, TAB)) for y in TY])); FOOTS = both(unary_union([Polygon(tr(y, zb, [(-9, -5), (9, -5), (9, 1), (-9, 1)])) for y in TY]))
YS, ZSL = -13.0, 34.0                                       # ремешок: прорезь в верхе
SLT = both(Polygon(tr(YS, ZSL, [(-1.4, -6.5), (1.4, -6.5), (1.4, 6.5), (-1.4, 6.5)]))); SLP = SLT.buffer(4.2)
sg = np.linspace(0, 60, 2401); ax5 = 4.5 * 7.843; s5 = float(np.interp(ax5, sg + 2.6 * ang(sg), sg)); SB = s5 + (47.7 - ax5)                 # где окажется край планки щитка
VT = (-12.0, 17.0); T0, T1 = SB + 1.0, SB + 9.4; tun = lambda a, b: both(unary_union([box(float(flat(T0)), v + p, float(flat(T1)), v + q) for v in VT for p, q in ((a, b), (-b, -a))]))
PAD = both(unary_union([box(float(flat(T0)) - 2.5, v - 7.5, float(flat(T1)) + 2.5, v + 7.5) for v in VT])); RIB_W = tun(3.25, 5.3); ROOF = tun(0, 5.3)
SHEET = SHEET.union(SLP.buffer(.6)).buffer(3).buffer(-3)      # ушко вокруг прорези ремешка
UP = unary_union([SHEET, TABS]).difference(SLT); UPS = unary_union([TABS, FOOTS, SLP, PAD]).intersection(UP); NU = 7
def edge_xy():                                              # передний край верха в плане
    r = []
    for a_, v_ in zip(sf, e_fr):
        a = np.array([a_ / K]); p = f.surf(a, f.yfold(a))[0]; p = (p - f.AX * (p @ f.AX)) * K + v_ * f.AX
        if p[1] > 64: r.append((p[0], p[1]))
    return r
_e = edge_xy(); LID = Polygon(_e + [(60, _e[-1][1]), (60, -60), (-60, -60), (-60, _e[-1][1])] + [(-a, b) for a, b in _e[::-1]][:-1]).buffer(0)
def ledge(z):                                               # полочка под край верха: растёт внутрь плавно, 0,24 мм на слой
    d = -1.8 + max(0., 19.2 - z) * .8; return Polygon() if d > 6 else box(-60, 64, 60, 125).difference(LID.buffer(d))
def upper(j):
    if j < NU: return UP, UPS.union(UP.difference(UP.buffer(-2.0)))
    if j < NU + 7: return RIB_W, RIB_W
    if j < NU + 10: return ROOF, ROOF
    return Polygon(), Polygon()
# ---------- ремешок ----------
LS = 246.0; prof = [(0, 3.6), (6.5, 8.1), (6.6, 6), (9, 6), (15.5, 8.1), (15.6, 6), (18, 6), (24.5, 8.1), (24.6, 6)]; prof = [(-LS / 2 + a, b) for a, b in prof]; prof += [(-a, b) for a, b in prof[::-1]]
STR = Polygon([(b, a) for a, b in prof] + [(-b, a) for a, b in prof[::-1]]).difference(unary_union([box(-1.8, -LS / 2 - 1, 1.8, -LS / 2 + 26), box(-1.8, LS / 2 - 26, 1.8, LS / 2 + 1)])); STS = STR.difference(box(-20, -LS / 2 + 30, 20, LS / 2 - 30)); NS = 6
# ---------- печать ----------
class O: x = y = z = 0.; t = 0.; e = 0.; b = []; L = 0
o = O()
def go(x, y, z):
    d = math.hypot(x - o.x, y - o.y)
    if d < .02: return
    if d > 1.2: o.b.append('G1 E-1.0 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E1.0 F1800' % (z + .4, x, y, z)); o.t += d / 200 + .55
    else: o.b.append('G0 X%.3f Y%.3f F6000' % (x, y)); o.t += .03
    o.x, o.y = x, y
def ex(x, y, F, k=1.):
    d = math.hypot(x - o.x, y - o.y)
    if d < .01: return
    e = d * W * H / A * k; o.b.append('G1 X%.3f Y%.3f E%.5f F%d' % (x, y, e, F)); o.e += e; o.t += d / (F / 60); o.x, o.y = x, y
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'LineString')]
def rings(R, n, z, F, k):
    for i in range(n):
        for p in geoms(R.buffer(-W * (i + .5), join_style=2, mitre_limit=2)):
            for r in [p.exterior] + list(p.interiors):
                c = np.array(r.simplify(.015).coords)[:-1]
                if len(c) < 3: continue
                j = int(np.argmin(np.hypot(c[:, 0] - o.x, c[:, 1] - o.y))); c = np.roll(c, -j, 0); go(c[0][0], c[0][1], z)
                for x, y in np.r_[c[1:], c[:1]]: ex(x, y, F, k)
def hatch(R, sp, a, z, F, k, off=0.):
    ca, sa = math.cos(a), math.sin(a)
    for g in geoms(R):
        if g.area < .15: continue
        q = affinity.rotate(g, -a, origin=(0, 0), use_radians=True); x0, y0, x1, y1 = q.bounds; pr = prepared.prep(q.buffer(.25)); rows = []
        for y in np.arange(math.ceil((y0 - off) / sp) * sp + off, y1, sp):
            rows += [(y, [c.coords[0], c.coords[-1]]) for c in geoms(q.intersection(LineString([(x0 - 1, y), (x1 + 1, y)]))) if c.length > .2]
        left = list(range(len(rows))); cur = np.array([o.x * ca + o.y * sa, -o.x * sa + o.y * ca]); 
        E = np.array([[r[1][0], r[1][1]] for r in rows], float).reshape(-1, 2, 2)
        used = np.zeros(len(rows), bool)
        for _ in range(len(rows)):
            d = np.hypot(E[..., 0] - cur[0], E[..., 1] - cur[1]); d[used] = 1e9; i, s = np.unravel_index(np.argmin(d), d.shape); used[i] = True; p, r = E[i, s], E[i, 1 - s]
            w = lambda c: (c[0] * ca - c[1] * sa, c[0] * sa + c[1] * ca)
            if .02 < d[i, s] < sp * 2.2 and pr.contains(LineString([cur, p])): ex(*w(p), F, k)
            else: go(*w(p), z)
            ex(*w(r), F, k); cur = r
def part(R, S, j, z, n, sp, T, F):
    if R.is_empty: return
    M = lambda g: affinity.affine_transform(g, T); k = 1.05 if j == 0 else 1.0; F1 = 900 if j == 0 else F; a = math.pi / 4 * (1 if j % 2 else -1)
    R = M(R).buffer(0); S = M(S).buffer(0) if not S.is_empty else S
    for g in sorted(geoms(R), key=lambda g: math.hypot(g.centroid.x - o.x, g.centroid.y - o.y)):
        rings(g, n, z, min(F1, 1500), k); I = g.buffer(-W * (n + .12)); 
        if not S.is_empty: hatch(I.intersection(S), W, a, z, F1, k)
        J = I.difference(S.buffer(.05)) if not S.is_empty else I
        if not J.is_empty and sp: hatch(J, sp, a, z, F1, 1.0, off=(sp / 2 if (j // 2) % 2 and n else 0))
TSO = [1, 0, 0, 1, 54.0, 126.0]; TUP = [0, 1, 1, 0, 147.0, 128.0]; TST = [1, 0, 0, 1, 243.5, 128.5]
if __name__ == '__main__':
    NL = 73; only = os.environ.get('ONLY', 'psr')
    print('выкройка верха', [round(q, 1) for q in UP.bounds], 'край планки щитка на дуге %.1f, петля %.1f..%.1f' % (SB, T0, T1)); print('на столе: подошва X', [round(v, 1) for v in affinity.affine_transform(outline(5.), TSO).bounds], 'верх', [round(v, 1) for v in affinity.affine_transform(UP, TUP).bounds], 'ремешок', [round(v, 1) for v in affinity.affine_transform(STR, TST).bounds])
    for j in range(NL):
        z = round((j + 1) * H, 3); o.L += 1; o.b.append(';LAYER:%d\n;TIME_ELAPSED:%.1f\nG0 Z%.3f F1200\nM106 S%d' % (j, o.t, z, 0 if j == 0 else 130)); zm = z - H / 2
        if 'p' in only: R, S = sole(zm); part(R, S, j, z, 2, 3.4, TSO, 1800)
        if 's' in only: R, S = upper(j); part(R, S, j, z, 1 if j >= NU else 2, 2.9, TUP, 1800)
        if 'r' in only and j < NS: part(STR, STS, j, z, 2, 2.9, TST, 1800)
    t = int(o.t * 1.06 + 300); g = o.e * A / 1000 * 1.21; gg = ['0.00'] * 4; gg[SLOT - 1] = '%.2f' % g; tl = SLOT - 1; name = D + '/Obuv_v2_nosok_zakryt_TPU_slot2.gcode' if only == 'psr' else D + '/_%s.gcode' % only
    hd = HEAD.replace('S236', 'S225').replace('M140 S85', 'M140 S50').replace('M190 S85', 'M190 S50').replace(';C5MODE:slow', ';C5MODE:normal').replace('star weave (vaza kally)', 'kids shoe TPU weave')
    with open(name, 'w') as fh: fh.write(hd.format(hms='%dh %dm %ds' % (t // 3600, t % 3600 // 60, t % 60), slot=str(SLOT), t=tl)); fh.write('\n'.join(o.b) + '\n'); fh.write(TAIL.format(t=tl, g=','.join(gg), gt=g).replace('PETG;PETG;PETG;PETG', 'PETG;TPU;PETG;PETG'))
    print('%s: %d ч %d мин, %.1f г' % (os.path.basename(name), t // 3600, t % 3600 // 60, g))
