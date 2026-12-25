"""Сумка-полумесяц со звездой по картинке владельца (25.12.2026): размеры сняты с картинки, 240 × 214 × 82 мм без ручек.
x — вдоль сумки, y — толщина (перёд y < 0), z — высота. Перёд — как на правом виде картинки, зад — как на левом."""
import math, functools, numpy as np
from scipy.interpolate import PchipInterpolator as PI
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
H, HL = 213.9, .3; M = 6400
HH = np.r_[.3, np.full(150, .2), np.full(612, .3)]; NU = len(HH); ZZ = np.round(np.cumsum(HH), 3); ZM = ZZ - HH / 2      # до 30,3 мм слои тонкие: там бок круто расходится, на слоях 0,3 нить повисла бы
_a = PI([0, .3, .8, 1.5, 2.5, 4, 6, 8, 10, 12, 14, 16, 18, 21, 24, 27, 30, 34.5, 40, 51, 62, 73, 84, 98, 112, 128, 150, 172, 195, 214], [70.0, 70.26, 70.7, 71.3, 72.1, 73.4, 75.1, 76.8, 78.5, 80.2, 81.9, 83.6, 85.3, 88.0, 90.8, 93.7, 96.6, 100.4, 104.4, 110.5, 114.8, 117.8, 119.5, 120., 119.6, 117.9, 114.6, 110.6, 105.6, 102.])      # низ не положе 45°: при 57° мягкий TPU на торцах провис петлями (печать 25.12)
_b = PI([0, 15, 35, 60, 85, 110, 135, 155, 175, 195, 214], [31., 35., 39., 41., 40.5, 37., 30.5, 25., 22., 20.8, 20.])
def ugol(z):
    """Сколько от угла сумки до линии канта на лице (внизу кант срезает угол по дуге)."""
    return float(kant_xy(np.array([ab(z)[0] - 1.5]), z)[0][0])
naklon = _a.derivative()                                       # насколько бок уходит наружу на 1 мм высоты
def ab(z): return float(_a(z)), float(_b(z))
def ru(z): return 5.5 - 1. * min(1., max(0., (z - 150) / 50.))                        # скругление угла между лицом и боком
PZ, PR = 244.4, 89.                                            # верхняя дуга
UGX, UGZ, UGR = 91., 203.6, 4.2                                # отверстия под кольца ручек на рогах: x, z, радиус
BKZ, BKR = 190., 4.4                                           # отверстие под карабин ремня на боку
# ---- карман: наружный край — эллипс снизу, прямые бока, верх
OA, OB, OZ, OT = 69.5, 61.3, 98., 134.6
RIM, SHCH = 4.0, .7                                            # ободок кармана и щель вокруг крышки
ZVZ, ZVR, ZVI, ZVH = 92.5, 41.3, .45, 10.                      # звезда: высота середины, луч, впадина, выпуклость
ZOT = 108.                                                     # верх передней стенки кармана: вход под крышкой
_h = PI([28, 41, 60, 85, 100, 111, 120, 126, 128.4, 131, OT], [5.4, 5.6, 9.2, 12.6, 12.6, 11.2, 6.2, 2.5, 1.7, 1.25, .95])
def hf(z): return float(_h(min(max(z, 28), OT)))               # середина полотна крышки от середины стенки
def krai(o): return OA - o, OB - o
def xo(z, o=0.):
    """Полуширина контура кармана, уменьшенного на o, на высоте z; −1 — нет."""
    a, b = krai(o)
    if z > OT: return -1.
    if z >= OZ: return a - max(0., 5. - math.sqrt(max(0., 25 - max(0., z - OT + 5) ** 2)))
    q = 1 - ((OZ - z) / b) ** 2; return a * math.sqrt(q) if q > 0 else -1.
def zo(x, o=0.):
    """Нижний край контура над точкой x."""
    a, b = krai(o); q = 1 - (np.asarray(x, float) / a) ** 2; return np.where(q > 0, OZ - b * np.sqrt(np.maximum(q, 0)), 1e3)
# ---- контур сумки в слое
@functools.lru_cache(8)
def krug0(z):
    """M точек по контуру через равную длину, u=0 — середина переда, против часовой; нормали наружу; длина."""
    z = float(z); a, b = ab(z); r = ru(z); q = np.linspace(-math.pi / 2, 0, 41); K = []
    for cx, cy, t0 in ((a - r, -b + r, 0), (a - r, b - r, 1), (-a + r, b - r, 2), (-a + r, -b + r, 3)): t = q + t0 * math.pi / 2; K.append(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)])
    P = np.vstack([[0, -b]] + K + [[0, -b]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, L[-1], 7201); P = np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]
    lico = np.abs(P[:, 1]) > b - 1e-6; P[:, 1] += np.sign(P[:, 1]) * 2.4 * np.clip(1 - (P[:, 0] / (a - r)) ** 2, 0, 1) * min(1., max(0., (150 - z) / 90.)) * lico
    bok = np.abs(P[:, 0]) > a - 1e-6; P[:, 0] += np.sign(P[:, 0]) * 1.2 * np.clip(1 - (P[:, 1] / max(1., b - r)) ** 2, 0, 1) * bok
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, L[-1], M + 1)[:-1]; C = np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]; d = np.roll(C, -6, 0) - np.roll(C, 6, 0); d /= np.hypot(*d.T)[:, None] + 1e-12
    return C, np.c_[d[:, 1], -d[:, 0]], float(L[-1])
@functools.lru_cache(8)
def storony(z):
    """(где лицо, где зад, где бока, расстояние вдоль контура до угла, знак: + на боку)"""
    C, _, P = krug0(z); a, b = ab(z); r = ru(z); i = [int(np.hypot(C[:, 0] - sx * (a - .29 * r), C[:, 1] - sy * (b - .29 * r)).argmin()) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]; x = np.arange(M); d = np.min([np.abs((x - j + M // 2) % M - M // 2) for j in i], 0) * P / M
    bok = ((x > i[0]) & (x < i[1])) | ((x > i[2]) & (x < i[3])); per = (x <= i[0]) | (x >= i[3]); return per, ~per & ~bok, bok, d
def _om():
    """Линия витого канта на лице: по бокам — угол, снизу — на высоте 3,2 мм, нижний угол обходит по дуге; длина вдоль неё от середины низа."""
    z = np.arange(3.2, H + 8, .25); x = _a(np.minimum(z, H)) - 1.5; x0 = np.arange(0, x[0], .25); X, Z = np.r_[x0, x], np.r_[np.full(len(x0), 3.2), z]; t = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
    s = np.arange(0, t[-1], .25); X, Z = np.interp(s, t, X), np.interp(s, t, Z); w = np.clip((58 - np.abs(s - x0[-1])) / 22, 0, 1); X += w * (gaussian_filter1d(X, 36, mode='nearest') - X); Z += w * (gaussian_filter1d(Z, 36, mode='nearest') - Z); return np.c_[X, Z], np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
OM, OMS = _om(); _tom = cKDTree(OM)
def kant_xy(x, z):
    """Расстояние до линии канта и место вдоль неё (для лица)."""
    d, i = _tom.query(np.c_[np.abs(x), np.full(len(x), z)]); return d, OMS[i] * np.where(x < 0, -1, 1)
_n0 = int(np.nonzero(OM[:, 1] > 3.21)[0][0]); KS = PI(OM[_n0:, 1], OMS[_n0:])          # высота -> место вдоль канта на боку
def _ob():
    """Контур крышки на глубине 12,6 мм — середина цветной каймы: место вдоль неё, 0 — внизу посередине."""
    a, b = krai(12.6); t = np.linspace(0, math.pi / 2, 800); X, Z = np.r_[a * np.sin(t), np.full(200, a)], np.r_[OZ - b * np.cos(t), np.linspace(OZ + .1, OT + 8, 200)]; return np.c_[X, Z], np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
OBL, OBS = _ob(); _tob = cKDTree(OBL)
def _og():
    a, b = krai(0.); t = np.linspace(0, math.pi / 2, 3000); return np.r_[np.c_[a * np.sin(t), OZ - b * np.cos(t)], np.c_[np.full(400, a), np.linspace(OZ + .05, OT + 12, 400)]]
_tog = cKDTree(_og())
def karm_xy(x, z):
    """Глубина от наружного края кармана внутрь и место вдоль каймы."""
    Q = np.c_[np.abs(x), np.full(len(x), z)]; d = _tog.query(Q)[0]; inn = (np.abs(x) < xo(z)) if xo(z) > 0 else np.zeros(len(x), bool); return np.where(inn, d, -d), OBS[_tob.query(Q)[1]] * np.where(x < 0, -1, 1)
def zvezda(x, z):
    """Гранёная звезда: (1 в середине, 0 на краю, меньше 0 снаружи; место вдоль луча; поперёк от ребра)."""
    t = np.arctan2(x, z - ZVZ); ro = np.hypot(x, z - ZVZ); f = np.abs((t + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5); A, B = np.array([1., 0]), ZVI * np.array([math.cos(math.pi / 5), math.sin(math.pi / 5)]); m = np.array([B[1] - A[1], A[0] - B[0]]); m /= np.hypot(*m); c = m @ A; return 1 - ro * (np.cos(f) * m[0] + np.sin(f) * m[1]) / (c * ZVR), ro * np.cos(f), ro * np.sin(f)
ZVC = ZVR * ZVI * math.sin(math.pi / 5) / math.hypot(1 - ZVI * math.cos(math.pi / 5), ZVI * math.sin(math.pi / 5))            # от края звезды до середины, мм
def verh(z):
    """Сколько мм до верхнего края стенки (больше 0 — стенка есть)."""
    C, _, _ = krug0(z); per, zad, bok, _ = storony(z); x, y = np.abs(C[:, 0]), C[:, 1]; b = ab(z)[1]; d1 = np.hypot(x, z - PZ) - PR; d2 = np.full(M, H - z); r = 7.; d = np.where((d1 < r) & (d2 < r), r - np.hypot(np.maximum(r - d1, 0), np.maximum(r - d2, 0)), np.minimum(d1, d2)); return np.where(bok, H - 5.5 * np.clip(1 - (y / b) ** 2, 0, 1) - z, d)
