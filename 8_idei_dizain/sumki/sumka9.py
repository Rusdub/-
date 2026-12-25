"""№9: рюкзачок как на фото. Низ — техника юрты №1 (красная ткань, чёрные рога), верх — мелкая косая клетка, гладкий бок с кантом, три окошка, щель вместо молнии."""
import math, numpy as np
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import uzor as uy
NAME = '9 backpack'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A, slot 2 blue TPU, slot 3 red TPU 85A, slot 4 green TPU'
SH = True; XL, YB, Z1, H, ZM = 82., 38., 100., 204., 146.; PW = 2.45; BX, BY = 106., 100.; DW, DH = 31., 76.; KARM = 2; NIZ = 108.; RAPN = 5; ZREB = 109.
N = 122; KN = 41; KZ = 5.; KA = 1.15; NZ = 32; ARK = (); KARK = ((6.3, 12.), (88.2, 98.6))
def GLUB(t): return .22 * t + .78 * t ** 2.6
def relief(z, C, r):
    """Выше синего аркана клетка только на лице и спинке; бок гладкий, по границе — кант."""
    if z < 97: return r
    w = min(1., (z - 97) / 4); d = np.roll(C, -9, 0) - np.roll(C, 9, 0); ny = np.abs(d[:, 0]) / (np.hypot(*d.T) + 1e-9); f = np.clip((ny - .80) / .08, 0, 1); k = np.exp(-((ny - .74) / .06) ** 2); return r * (1 - w + w * f) + 1.1 * w * k * min(1., max(0., (200 - z) / 10))
def _tr(w, h): return Polygon([(-w, 0), (w, 0), (0, h)]).buffer(-.6).buffer(.6)
DYR = [(x, 1, 132., 3.8) for x in (-40, -13, 13, 40)] + [(0, -1, 172., _tr(8.5, 9.)), (-13, -1, 158., _tr(6.5, 8.)), (13, -1, 158., _tr(6.5, 8.))]
USHKI_DNA = unary_union([unary_union([box(-7, -14, 7, 6), Point(0, 6).buffer(7)]).difference(Point(0, 5.5).buffer(3.9)).buffer(0) for _ in (0,)])
from shapely import affinity
USHKI_DNA = unary_union([affinity.translate(affinity.rotate(USHKI_DNA, -s * 38, origin=(0, 0)), s * 63., 32.) for s in (-1, 1)])
def uzor(z, C, n, P, U): return np.zeros(len(U), int)
# ---------- лямки: решётка из ромбов, как на фото ----------
def lyamka(s, w, L, lat=(20., 300.), hw=11., b=2.7):
    """Есть ли материал: s — вдоль, w — поперёк."""
    s, w = np.broadcast_arrays(np.asarray(s, float), np.asarray(w, float)); a, e = lat; h = np.interp(s, [0, a - 14, a, e, e + 14, L], [4.2, 4.2, hw, hw, 4.6, 4.6]); inn = (s > a + 3) & (s < e - 3) & (np.abs(w) < h - b); p = 2 * (hw - b) * 1.05; q = np.minimum(np.abs((s + w * 1.05) % p - p / 2), np.abs((s - w * 1.05) % p - p / 2)); return (np.abs(w) < h) & (~inn | (q < 1.9))
def _krivaya(T, n=400):
    from scipy.interpolate import CubicSpline
    T = np.array(T, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; return CubicSpline(t, T)(np.linspace(0, t[-1], n))
def _l(sg): P = _krivaya([(sg * 40, 38, 134), (sg * 41, 46, 172), (sg * 46, 62, 214), (sg * 56, 84, 214), (sg * 66, 98, 170), (sg * 73, 100, 110), (sg * 76, 90, 50), (sg * 75, 66, 10), (sg * 68, 42, 2)]); return P, np.tile([1., 0, 0], (len(P), 1)) + np.c_[np.zeros(len(P)), np.full(len(P), -.35 * sg), np.zeros(len(P))], lambda s, w: lyamka(s, w, 400., (30., 215.)), 1
def _rk(): P = _krivaya([(-13, 38, 134), (-14, 40, 185), (-12, 38, 214), (0, 36, 223), (12, 38, 214), (14, 40, 185), (13, 38, 134)]); return P, np.tile([0., 1, 0], (len(P), 1)), lambda s, w: np.broadcast_to(np.abs(w) < 4.5, np.broadcast(s, w).shape), 1
def _karta(): t = np.linspace(5, 88, 80); P = np.c_[0 * t, 0 * t - 40., t]; return P, np.tile([1., 0, 0], (80, 1)), lambda s, w: np.broadcast_to(True, np.broadcast(s, w).shape), 3, .9
RUCH = [_l(-1), _l(1), _rk(), _karta()]; VID = {'g': (-113, 12, 1000, 3900, -4, 0, 112)}
