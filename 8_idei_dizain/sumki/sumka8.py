"""№8: сумка-бочонок, печатается стоя на торце. Щель вдоль верха, на торце шаңырақ, второй торец — отдельная крышка на шести застёжках. Карман и окошко — рисунком: стоя их не напечатать так, чтобы открывались вверх."""
import math, numpy as np, shapely
from shapely.ops import unary_union
from shapely.geometry import Point, LineString
from shapely import affinity
import uzor as uy, vidrem as vr
from uzor_k import _sp, _krivaya
NAME = '8 barrel'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = False; H = 177.; BX, BY = 108., 100.; DW, DH = 30., 0.; KARM = 1; N = 106; KN = 34; KZ = 5.; KA = .3; RB = 3.; NZ = 26; ARK = (); RR = 56.; RAP = 12; VITR = (4.2, 161.1, 1)
_q = [Point(0, 0).buffer(54.4, 64).difference(Point(0, 0).buffer(47.6, 64))]
for i in (0, 90):
    for d_ in (-1, 0, 1): t_ = np.linspace(-1, 1, 41); _q.append(affinity.rotate(LineString(np.c_[t_ * 50, d_ * (7.4 + 4.2 * t_ ** 2)]).buffer(1.8), i + 45, origin=(0, 0)))
ZNAK = unary_union(_q)
def pts(z): t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; return RR * np.c_[np.cos(t), np.sin(t)]
def d(C, z): return np.full(len(C), 175.4 - z)
DYR = [(0., 'u', 38., 1.9, 0, 92.), (0., 'u', 13., 3.8), (0., 'u', 166., 3.8)] + [((i + .5) / 6, 'u', 166., 3.8) for i in range(6)]
ZAV = _sp((0., 12.), 9.8, 5.2, -90, 230)
def fon(z): return 1 if z < 11.7 or 38.3 < z < 126.7 or z > 153.2 else 2
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int); T = P / RAP
    for a, b in ((6., 10.5), (39.6, 44.1), (121., 125.5), (154.5, 159.)):
        if a <= z <= b: return vr.shov(U, P, z, a, 1)
    for a, sg in ((13., 1), (128., -1)):
        if a <= z <= a + 24:
            y = (z - a) if sg > 0 else (a + 24 - z); s = (U * RAP) % 1 * T - T / 2; e = 2.5 - uy._do(ZAV, s, y); e = np.maximum(e, 1.9 - np.abs(y - 2.2 - 0 * s) if y < 4.2 else -9.); w = np.abs(s) - T / 2; e = np.maximum(e, uy.romb(w, y - 14.5, 4., 8.)); L = np.where(e > 0, 2, 0); return np.where((y < 4.4) & (vr.shov(U, P, y, 0, 2) == 0), 0, L)
    if 44.1 < z < 121:                                          # середина: «карман» с рогами и треугольник — лежат на боку, на готовой сумке смотрят прямо
        s = U * P; h_ = uy.DW, uy.DH; uy.DW, uy.DH = 31., 76.; v = uy.dver(z - 82.55, 76. - (s - 43.)); uy.DW, uy.DH = h_; m = (s > 43.) & (s < 119.) & (abs(z - 82.55) < 30.6); L = np.where(m & (v < 0), 2, 0); y = s - 16.; L = np.where((y > 0) & (y < 17.) & (abs(z - 82.55) < y * 1.15), 1, L); L = np.where((s > 35.6) & (s < 40.) & (abs(z - 82.55) < 21.), 1, L)
    return L
RUCH = [vr.polosa([(0, -57, 13), (0, -76, 17), (0, -118, 50), (0, -130, 89), (0, -118, 128), (0, -76, 161), (0, -57, 166)], (1., 0, 0), 6., 1, 6.)]
VID = {'g': (-22, 6, 1000, 4000, 0, -20, 88)}
