"""Слипон из TPU по ролику (зимние слипоны Anta), своя форма. X поперёк (+ наружу стопы), Y к носку, Z вверх; мм для стопы 25,5 см, деталь = форма × K. Правый; левый — зеркало.
Печать подошвой вниз, без опор: свод над пальцами уходит назад не положе 0,4 мм вверх на 1 мм, каждый слой сдвинут не дальше 0,4 мм от предыдущего.
Подошва — резной узор, верх — вязка, низ верха — тканьё «ёлочкой», ворот — резинка, пояс и кант — коса. Стопа: STOPA=215 NOSOK=100 перед командой — 21,5 см в длину и 10 см в пальцах."""
import math, os, numpy as np, shapely
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter1d as G1, gaussian_filter as GF, map_coordinates
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
STOPA = float(os.environ.get('STOPA', 255)); K = STOPA / 255.
NOSOK = float(os.environ.get('NOSOK', 100 * K)); SH = NOSOK / (100 * K)          # ширина стопы в пальцах, мм; во сколько раз она шире обычной для своей длины
T0 = 1.05 / K                                               # толщина верха без рисунка: ровно две нити
DZ = 1.5                                                    # низ подошвы срезан на столько: легче; высоты формы считаются от прежнего низа
SOLE, BASE, WHT, ACC = 1, 2, 3, 4                           # цвета: подошва, верх, белое (коса, шнур), яркое (молнии, бусина)
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def shk(y): return 1 + (SH - 1) * (1 + .35 * ss((10 - np.asarray(y, float)) / 60.))      # форма шире: у пальцев в SH раз, к пятке чуть больше
SHM = float(max(shk(-60.), SH, 1.))
def rid(d, w, h): return h * np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1))          # валик шириной 2w, высотой h
def rmax(a, b, r):                                          # пересечение двух поверхностей со скруглением r
    return np.where((a > -r) & (b > -r), np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r, np.maximum(a, b))
# ---------- след ----------
LAT = [(0, -129), (15, -127.2), (27, -119.8), (34, -107.5), (37, -92), (38, -72), (39.5, -48), (43, -22), (47.8, 5), (52, 30), (54, 52), (53, 72), (48.6, 91), (40.5, 108.5), (28.8, 123), (13, 133.8), (-5, 138)]
MED = [(-5, 138), (-21, 134.8), (-35.5, 124.5), (-45.5, 109), (-51, 91), (-53, 72), (-52, 52), (-47.8, 30), (-41, 5), (-35.8, -22), (-34.6, -48), (-36, -72), (-36.6, -92), (-34, -107.5), (-27, -119.8), (-15, -127.2)]
def closed(P, sig=5., n=2400):
    Q = np.array(P + P[:1], float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; u = np.linspace(0, L[-1], n, endpoint=False)
    C = np.c_[np.interp(u, L, Q[:, 0]), np.interp(u, L, Q[:, 1])]; C = np.c_[G1(C[:, 0], sig / (L[-1] / n), mode='wrap'), G1(C[:, 1], sig / (L[-1] / n), mode='wrap')]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[C, C[:1]], axis=0).T))]; u = np.linspace(0, L[-1], n, endpoint=False); C = np.r_[C, C[:1]]; return np.c_[np.interp(u, L, C[:, 0]), np.interp(u, L, C[:, 1])], L[-1]
class SD:
    """Расстояние до контура (внутри +) и длина вдоль контура от пятки (сначала наружная сторона)."""
    def __init__(s, C, L): s.C, s.L, s.n, s.t, s.P = C, L, len(C), cKDTree(C), Polygon(C)
    def __call__(s, x, y):
        q = np.c_[np.ravel(x), np.ravel(y)]; _, i = s.t.query(q); best = np.full(len(q), 1e9); u = np.zeros(len(q))
        for a in (-1, 0):
            A = s.C[(i + a) % s.n]; B = s.C[(i + a + 1) % s.n]; v = B - A; w = np.clip(((q - A) * v).sum(1) / (v * v).sum(1), 0, 1); d = np.hypot(*(q - A - v * w[:, None]).T); m = d < best; best = np.where(m, d, best); u = np.where(m, ((i + a) % s.n + w) * s.L / s.n, u)
        ins = shapely.contains_xy(s.P, q[:, 0], q[:, 1]); return np.where(ins, best, -best).reshape(np.shape(x)), u.reshape(np.shape(x))
C0, LC = closed([(x * float(shk(y)), y) for x, y in LAT + MED]); LC0 = closed(LAT + MED)[1]; KU = LC / LC0; SDC = SD(C0, LC); UT = float(C0[:, 1].argmax()) * LC / len(C0)          # длина контура и место носка на нём
def ut_(u): return np.where(u <= UT, (UT - u) * (LC / 2) / UT, (u - UT) * (LC / 2) / (LC - UT))       # от носка назад по каждой стороне, до пятки LC/2
# ---------- высоты ----------
zin = PC([-160, -129, -90, -40, 10, 50, 100, 138, 160], [17, 17, 16.6, 14.6, 12, 10.7, 10.4, 11.4, 11.8])                       # стелька
_zr = PC([-160, -135, -100, -60, -20, 20, 40], [41.5, 41.5, 40, 37, 33.8, 31, 29.8]); _zf = PC([-160, 30, 60, 100, 138, 160], [35.2, 34.6, 33.4, 31.0, 29.2, 29.0])
def zst(x, y): return _zr(np.clip(y, -160, 40)) + (_zf(y) - _zr(np.clip(y, -160, 40))) * ss((y - 33.) / 8.) + 2.3 * ss((21 - np.abs(x)) / 5.) * ss((-108 - y) / 6.)     # верх подошвы: спереди бампер выше, сзади «языком» пятка
zc = PC([-60, -30, -12, 0, 10, 23, 38, 53, 68, 88, 108, 120, 128, 138, 160], [132, 113, 102, 95.2, 89.8, 83, 75.9, 69.6, 63.5, 55.5, 47.4, 42.4, 38.8, 33.4, 21])         # свод внутри, по гребню
rcy = PC([-60, 0, 23, 53, 88, 120, 160], [42, 44, 54, 70, 84, 94, 96]); xcr = PC([-60, 0, 60, 138, 160], [-3.5, -3.5, -2.5, -5, -5]); rsh = PC([-60, 0, 50, 100, 138, 160], [17, 16, 15, 13, 11, 11])
zt = PC([-160, -131, -112, -90, -66, -45, -28, -14, -4, 3, 8, 12, 20], [79.5, 79.5, 77.4, 73.8, 71.4, 71.8, 74.0, 77.6, 81.8, 86.6, 91.6, 97, 109])                      # край входа, вид сбоку
_t = np.array([0, 20, 35, 50, 62, 75, 95, 130.]); _sb, _sk, _sf = PC(_t, [0, 0, 1.4, 4.0, 6.4, 9.5, 14, 22]), PC(_t, [0, 0, .6, 2.4, 4.2, 6.5, 10, 16]), PC(_t, [0, 0, 1.0, 3.6, 7.2, 12.5, 24, 46])
def lean(t, y):                                             # насколько стенка на высоте t над стелькой уходит внутрь: бока, задник, перед
    b = ss((-y - 96) / 26.); f = ss((y + 25) / 35.); return (_sb(t) * (1 - f) + _sf(t) * f) * (1 - b) + _sk(t) * b + (shk(y) - 1) * 22. * ss((t - 8) / 50.) * (1 - f) * (1 - b)          # широкая форма к щиколотке сужается обратно
def inner(x, y, z, D=None):
    """Расстояние наружу от полости для стопы (внутри −)."""
    D = SDC(x, y)[0] if D is None else D; t = np.clip(z - zin(np.clip(y, -160, 160)), 0, 130); l = lean(t, y); dl = (lean(t + .5, y) - l) / .5; a = -(D - l) / np.sqrt(1 + dl * dl)
    Y = np.clip(y, -60, 160); R = rcy(Y); sx = shk(Y); dx = np.clip(x / sx - xcr(Y), -.95 * R, .95 * R); w = np.sqrt(R * R - dx * dx); zr = zc(Y) - R + w; s = zc.derivative()(Y); return rmax(a, (z - zr) / np.sqrt(1 + s * s + (dx / w / sx) ** 2), rsh(Y))
# ---------- край входа ----------
_ey = np.arange(-160, 20.01, .1); _ez = zt(_ey); _et = cKDTree(np.c_[_ey, _ez])
def qedge(y, z):                                            # расстояние от края входа вниз по верху (вид сбоку), выше края −
    y = np.asarray(y, float); z = np.broadcast_to(z, y.shape); d = _et.query(np.c_[np.ravel(y), np.ravel(z)])[0].reshape(y.shape); return np.where((y > 20) | (z < zt(np.clip(y, -160, 20))), d, -d)
def luchi(c, zf, lev, n=1440, r0=5., r1=170.):
    """Кривая на поверхности inner = lev, где z = zf(y): по лучам из точки c."""
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); a, b = np.full(n, r0), np.full(n, r1); cs, sn = np.cos(th), np.sin(th)
    for _ in range(34): m = (a + b) / 2; y = c[1] + m * sn; o = inner(c[0] + m * cs, y, zf(y)) > lev; b = np.where(o, m, b); a = np.where(o, a, m)
    m = (a + b) / 2; y = c[1] + m * sn; return np.c_[c[0] + m * cs, y, zf(y)]
class Kriv:
    """Замкнутая линия на верхе: ближайшая точка -> расстояние и длина вдоль линии."""
    def __init__(s, P, st=.2):
        Q = np.r_[P, P[:1]]; L = np.r_[0, np.cumsum(np.sqrt((np.diff(Q, axis=0) ** 2).sum(1)))]; n = int(L[-1] / st); u = np.linspace(0, L[-1], n, endpoint=False); s.P = np.stack([np.interp(u, L, Q[:, i]) for i in range(3)], 1); s.L, s.st, s.t = L[-1], L[-1] / n, cKDTree(s.P)
    def __call__(s, P, r=1e9): d, i = s.t.query(P, distance_upper_bound=r); return d, np.minimum(i, len(s.P) - 1) * s.st
ztc = lambda y: zt(np.clip(y, -160, 20)); KRAI = Kriv(luchi((0., -58.), ztc, T0 * .6))
zch = PC([-160, -131, -88, -54, -22, 4, 28, 48, 66, 95, 119, 160], [47.5, 47.5, 45.6, 45.0, 49.0, 53.6, 54.2, 51.6, 48.2, 44.2, 42.4, 41.8])                             # пояс-коса, вид сбоку
POYAS = Kriv(luchi((0., 6.), zch, T0))
# ---------- развёртка верха: g — вбок от гребня по поверхности (+ наружу), r — вдоль от y = 0 ----------
def razvertka(y0=-14., y1=127., sy=1.5, sg=.8, gm=86. * SHM):
    from skimage.measure import find_contours
    yy = np.arange(y0, y1 + .1, sy); x = np.arange(-64 * SHM, 64 * SHM + .01, .8); z = np.arange(20, 112, .8); XX, ZZ = np.meshgrid(x, z); gg = np.arange(-gm, gm + .1, sg); P = np.full((len(yy), len(gg), 3), np.nan)
    for i, y in enumerate(yy):
        c = max(find_contours(inner(XX, np.full_like(XX, y), ZZ) - T0, 0.), key=len); X = np.interp(c[:, 1], np.arange(len(x)), x); Z = np.interp(c[:, 0], np.arange(len(z)), z); j = int(np.argmin(np.abs(X - float(xcr(y) * shk(y))) + 5 * (Z < Z.max() - 6))); L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; L -= L[j]
        if X[-1] < X[0]: L, X, Z = -L[::-1], X[::-1], Z[::-1]
        ok = (gg >= L[0]) & (gg <= L[-1]); P[i, ok] = np.c_[np.interp(gg[ok], L, X), np.full(ok.sum(), y), np.interp(gg[ok], L, Z)]
    d = np.sqrt((np.diff(P, axis=0) ** 2).sum(2)); d = np.where(np.isfinite(d), d, sy); r = np.vstack([np.zeros(len(gg)), np.cumsum(d, 0)]); i0 = int(np.argmin(np.abs(yy))); r -= r[i0]; return yy, gg, P, r
_yy, _gg, _P, _r = razvertka(); _tg = np.gradient(_P, axis=1); _tr = np.gradient(_P, axis=0); _tg /= np.linalg.norm(_tg, axis=2, keepdims=True) + 1e-9; _tr -= (_tr * _tg).sum(2, keepdims=True) * _tg; _tr /= np.linalg.norm(_tr, axis=2, keepdims=True) + 1e-9
_ok = np.isfinite(_P).all(2) & np.isfinite(_tg).all(2) & np.isfinite(_tr).all(2); _T = cKDTree(_P[_ok]); _A = np.c_[np.broadcast_to(_gg, _r.shape)[_ok], _r[_ok]]; _PG, _TG, _TR = _P[_ok], _tg[_ok], _tr[_ok]
_i0 = int(np.argmin(np.abs(_yy))); _row = _P[_i0]; _half = {s: (np.isfinite(_row[:, 0]) & (np.sign(_gg) == s) & (np.abs(_gg) > 12)) for s in (1, -1)}; _gz = {s: (_row[m, 2][::1 if s < 0 else -1], np.abs(_gg)[m][::1 if s < 0 else -1]) for s, m in _half.items()}
_u0 = {1: float(SDC(np.array([48. * float(shk(0.))]), np.array([0.]))[1][0]), -1: float(SDC(np.array([-42. * float(shk(0.))]), np.array([0.]))[1][0])}
def razv(x, y, z, u):
    """Точка у поверхности -> (g со знаком, r)."""
    P = np.c_[x, y, np.broadcast_to(z, np.shape(x))]; g = np.zeros(len(P)); r = np.zeros(len(P)); f = y > 0
    if f.any(): _, i = _T.query(P[f]); d = P[f] - _PG[i]; g[f] = _A[i, 0] + (d * _TG[i]).sum(1); r[f] = _A[i, 1] + (d * _TR[i]).sum(1)
    for s in (1, -1):
        m = ~f & ((u < UT) if s > 0 else (u >= UT))
        if m.any(): Z, G = _gz[s]; o = np.argsort(Z); g[m] = s * np.interp(z[m] if np.ndim(z) else np.full(m.sum(), z), Z[o], G[o]); r[m] = -np.abs(u[m] - _u0[s])
    return g, r
