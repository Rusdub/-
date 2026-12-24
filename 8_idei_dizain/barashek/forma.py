"""Набор «Барашек»: форма. Общие координаты: x вправо, y вверх, z вперёд (к зрителю); все плоские детали печатаются спиной на столе, лицом вверх.
Ободок: 0 по z — спина, Z — перёд. Рога и ушки вдвигаются в пазы сзади вперёд до упора и щёлкают.
Размер головы: GOLOVA=57 (см, взрослая) перед командой; детская, например, GOLOVA=51."""
import math, os, numpy as np
from scipy.interpolate import CubicSpline
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from puti import parts
GOLOVA = float(os.environ.get('GOLOVA', 57)); KG = GOLOVA / 57.
USHI = float(os.environ.get('USHI', .67))                   # размер ушка: 1 — первый вариант, 81 мм; .67 — 54 мм (владелец 23.12 просил меньше). Замок и ширина корня не меняются
SERGI = os.environ.get('SERGI', '0') == '1'                 # бубенчики и петли под них: 23.12 владелец просил убрать. Первый вариант: USHI=1 SERGI=1
F1 = os.environ.get('OBODOK') or ('Barashek_1_obodok_malye_ushki_PETG.gcode' if USHI < 1 else 'Barashek_1z_obodok_ushki_zvezda_PETG.gcode')
F2 = os.environ.get('ROGA') or 'Barashek_2_roga_zoloto_PETG_v2.gcode' if SERGI or os.environ.get('ROGA') else 'Barashek_2_roga_bez_seryog_PETG.gcode'
SLOT3 = int(os.environ.get('SLOT3', 2))                    # слот белого TPU: у владельца с 24.12.2026 во втором
F3 = 'Barashek_3_maska_belyi_TPU_slot%d.gcode' % SLOT3
DV = os.environ.get('DUGA', '1')                           # 2 — дуга шире и тоньше (24.12.2026, владелец: первая маленькая и жёсткая), её печатает duga2.py; замки те же
HB = 2.6 if DV == '2' else 4.4                                                    # толщина дуги: две нити + зигзаг + две нити
def dense(P, d=.5, closed=False):
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(2, int(math.ceil(L[-1] / d)) + 1); u = np.linspace(0, L[-1], n); Q = np.c_[np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])]; return Q[:-1] if closed else Q
def spl(P, d=.5, closed=False):
    """Гладкая кривая через точки с шагом d."""
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T) ** .5)]; c = CubicSpline(t, P, bc_type='periodic' if closed else 'natural'); return dense(c(np.linspace(0, t[-1], 60 * len(P)))[:-1] if closed else c(np.linspace(0, t[-1], 60 * len(P))), d, closed)
class Kriv:
    """Кривая с длиной s, точкой и нормалью (влево по ходу)."""
    def __init__(s, P):
        s.P = np.asarray(P, float); s.s = np.r_[0, np.cumsum(np.hypot(*np.diff(s.P, axis=0).T))]; s.L = s.s[-1]; T = np.gradient(s.P, s.s, axis=0); T /= np.hypot(*T.T)[:, None]; s.N = np.c_[-T[:, 1], T[:, 0]]; s.T = T
    def at(s, q):
        f = lambda A: np.c_[np.interp(q, s.s, A[:, 0]), np.interp(q, s.s, A[:, 1])]; n = f(s.N); n /= np.hypot(*n.T)[:, None]; return f(s.P), n
    def __call__(s, q, r): p, n = s.at(np.atleast_1d(q)); return p + n * np.reshape(r, (-1, 1)) if np.ndim(r) else p + n * r
# ---------- дуга: внутренняя линия (голова) от левого кончика через макушку к правому ----------
_H = [(0, 72), (25, 68.3), (45, 59.5), (59, 45), (68, 26), (71.6, 4), (69.2, -16), (62.8, -36), (53.8, -54), (43.5, -71)]          # голова 15 см шириной; концы сведены до 9 см — ободок пружинит и держит рога
if DV == '2': _H = [(0, 74), (26, 70.2), (47, 61.2), (62, 46.5), (71.8, 27), (76, 4), (75, -17), (71, -37), (65.5, -52), (60, -64)]          # внутри 152 мм, между концами 120: на голову 15 см садится почти без натяга
_h = np.array(_H, float) * KG; IN = Kriv(spl(np.r_[(_h * (-1, 1))[::-1], _h[1:]], .5))      # нормаль наружу
_o = IN.P + IN.N * HB
def _tip(end):
    i = -1 if end else 0; c = IN.P[i] + IN.N[i] * HB / 2; t = IN.T[i] * (1 if end else -1); a = np.linspace(-90, 90, 14)[1:-1] * (-1 if end else 1); n = IN.N[i]
    return np.array([c + HB / 2 * (n * math.sin(math.radians(q)) + t * math.cos(math.radians(q))) for q in a])
OUT = Kriv(dense(np.vstack([IN.P[:1], _tip(0), _o, _tip(1), IN.P[-1:]]), .4))                  # наружная линия дуги вместе с кончиками
DUGA = Polygon(np.vstack([OUT.P, IN.P[::-1][1:-1]])).buffer(0)
def gde(ug):
    """Место на наружной линии, где нормаль отклонена от вертикали на ug градусов вправо."""
    a = np.degrees(np.arctan2(OUT.N[:, 0], OUT.N[:, 1])); m = (OUT.s > 12) & (OUT.s < OUT.L - 12); i = np.where(m)[0]; return float(np.interp(ug, a[i], OUT.s[i]))
# ---------- замок «ласточкин хвост» с щелчком: местные оси t (вдоль дуги), n (наружу), 0 — лицо площадки ----------
ZN, ZW, ZD, CL = 5.0, 7.5, 5.0, .2                          # полуширина шейки, полуширина хвоста, глубина, зазор на сторону
PLH, PLW = 6.6, 9.5 if DV == '2' else 11.5                                        # площадка: высота над дугой, полуширина
BUG = .5                                                    # бугорок защёлки
class Rama:
    """Местные оси замка на ободке: c — середина лица площадки, n — наружу, t — вправо по ходу дуги."""
    def __init__(s, ug): s.q = gde(ug); p, n = OUT.at(np.array([s.q])); s.n = n[0]; s.t = np.array([n[0][1], -n[0][0]]); s.c = p[0] + s.n * PLH
    def xy(s, P): P = np.asarray(P, float); return s.c + P[:, :1] * s.t + P[:, 1:] * s.n
    def poly(s, P): return Polygon(s.xy(P)).buffer(0)
    def loc(s, P): d = np.asarray(P, float) - s.c; return np.c_[d @ s.t, d @ s.n]
def hvost(d, c=0.):
    """Сечение хвоста на глубину d от лица (c — раздвинуть на зазор)."""
    k = (ZW - ZN) / ZD; e = d + (c if c else 0.); e = min(e, ZD + c); w = c * math.hypot(1, k)
    return [(-ZN - w + k * 0, 1.), (-ZN - w, 0), (-ZN - w - k * e, -e), (ZN + w + k * e, -e), (ZN + w, 0), (ZN + w, 1.)]
def yazyk(z, H, z_bug):
    """Язычок рога/ушка на высоте z от его спины: полная глубина до H − ZD, дальше скос 45°. -> (наружный контур, прорезь пружинки) в местных осях"""
    d = min(ZD, H - z)
    if d <= .25: return None, None
    P = Polygon(hvost(d)); P = P.buffer(0)
    if z < .7: P = P.difference(LineString([(-30, -ZD), (30, -ZD)]).buffer(.35 - .5 * z, cap_style=2)) if z < .7 else P
    if d >= ZD - 1e-6:
        b = max(0., BUG - abs(z - z_bug)) if abs(z - z_bug) < BUG else 0.
        if b > .02: P = unary_union([P, Polygon([(-2.2 - b, -ZD + .01), (-2.2, -ZD - b), (2.2, -ZD - b), (2.2 + b, -ZD + .01)])])
        return P, Polygon([(-5.6, -ZD + .9), (5.6, -ZD + .9), (5.15, -ZD + 1.9), (-5.15, -ZD + 1.9)])
    return P, None
def paz(z, z0, H, z_bug):
    """Паз в площадке на высоте z ободка; z0 — где стоит спина детали. Открыт сзади (снизу при печати), спереди закрыт скосом 45°."""
    d = min(ZD, z0 + H - z + .15)
    if d <= .1: return None
    P = Polygon(hvost(d, CL)).buffer(0)
    if z < .7: P = P.buffer(.4 - .55 * z, join_style=2)
    if d >= ZD - 1e-6:
        b = max(0., BUG + .15 - abs(z - z0 - z_bug))
        if b > .02: P = unary_union([P, Polygon([(-2.6 - b, -ZD - CL + .01), (-2.6, -ZD - CL - b), (2.6, -ZD - CL - b), (2.6 + b, -ZD - CL + .01)])])
    return P
# ---------- рог: средняя линия и толщина сняты с картинки (точки колец), мм ----------
KR = .36
_R = np.array([(225.7, 150, 108), (207.3, 116.7, 101), (180.7, 85.7, 96), (145.7, 68, 90), (100, 66.7, 83), (67.7, 83.3, 76), (50, 115, 67), (44, 145.7, 61), (50.7, 175, 54), (66.7, 198.3, 48), (81.7, 205, 43), (96.7, 204, 37), (111.7, 197.3, 30), (121.7, 181, 25), (120.5, 159.7, 20), (110, 137, 7)], float)
def rog(side):
    """side −1 левый (зрителю), +1 правый. -> рама замка, Kriv средней линии (общие координаты, начало на 9 мм глубже лица), радиус по s, места колец по s"""
    from scipy.ndimage import gaussian_filter1d as G
    f = Rama(34 * side); a = _R[0, :2]; ax = np.array([-.52, .854]); P = (_R[:, :2] - a) * (1, -1) * KR          # вверх — y
    w = np.array([ax[1], -ax[0]]); u, v = P @ ax, (P @ w) * (-1 if side > 0 else 1); u, v = np.r_[-9., u], np.r_[0., v]
    Q = f.c + u[:, None] * f.n + v[:, None] * f.t; K = Kriv(spl(Q, .25)); sk = np.array([K.s[np.argmin(((K.P - q) ** 2).sum(1))] for q in Q])
    r = G(np.interp(K.s, sk, np.r_[_R[0, 2], _R[:, 2]] / 2 * KR), 14, mode='nearest'); return f, K, r, sk[1:]
UGU, HUA, E0 = 78., 10.5, 0.                                 # ушко: угол площадки, высота язычка, где стоит спина ушка по z ободка
HRO, Z0R = 13.2, 0.                                        # рог: высота язычка, спина рога по z ободка
ZBR, ZBU = 5., 3.                                           # высота бугорка защёлки: рог, ушко (от спины детали)
