"""Форма сумки «Земля» (картинка владельца 25.12.2026): седельная сумка, крышка печатается закрытой.
Контур слоя C(z) — по нему идёт белый каркас; X — развёртка панели от её середины, мм. Перёд — Y минус."""
import math, numpy as np
from scipy.interpolate import PchipInterpolator as Pch
HL = .3                                                       # слой; внизу и вверху слои тоньше: там стенка круглится положе 45°, а нить всё равно ложится на прошлую
HS = np.r_[HL, np.full(100, .15), np.full(41, .2), np.full(393, HL), np.full(41, .2), np.full(40, .15)]; ZB = np.cumsum(HS); ZM = ZB - HS / 2; NL = len(ZB)      # толщина, верх и середина каждого слоя
R_, SK = 6., .55                                              # радиус угла между панелью и боком; где на углу проходит край крышки
NF, NC, NG = 720, 40, 230; M = 2 * NF + 4 * NC + 2 * NG
# порядок точек: перёд, угол, правый бок, угол, зад, угол, левый бок, угол — против часовой
IF = np.arange(0, NF); I1 = IF[-1] + 1 + np.arange(NC); IR = I1[-1] + 1 + np.arange(NG); I2 = IR[-1] + 1 + np.arange(NC); IB = I2[-1] + 1 + np.arange(NF); I3 = IB[-1] + 1 + np.arange(NC); IL = I3[-1] + 1 + np.arange(NG); I4 = IL[-1] + 1 + np.arange(NC)
ZV, HM, SN, TG = 153.5, 3.2, .86603, 1.7321                       # здесь посередине кончается арка (наклон 60°, сдвиг слоя 0,26) и начинается сплошное ребро, полширины там
RD = (31. - HM) / (1 - math.sqrt(1 - SN * SN)); ZD = ZV - RD * SN  # радиус арки, отсюда бока сходятся
# полуширина снята с картинки владельца (вид спереди): дно узкое, углы большой дугой, шире всего на высоте 62 мм
_wt = Pch([.72, 5, 10, 15, 20, 31, 45, 62, 72, 90, 105, 120, 135, 147.5, 160], [44.8, 52.2, 60.9, 69.1, 75.5, 84.2, 90., 93., 92.3, 88.8, 85., 81., 77.6, 75., 72.5])
ZO = .72                                                       # до ZO дно ровное
def shir(z): return float(_wt(max(z, ZO)))                     # полуширина спереди; наклон не больше 1,75 мм на 1 мм высоты — без опор
SKR = 5.                                                       # на столько верх у углов ниже, чем посередине
_dn = Pch([0, .72, 15, 35, 55, 64], [28.6, 28.6, 29.6, 30.6, 31., 31.])
def glub(z):
    """Полуглубина у углов: арка до 55°, дальше ребро с короткими мостиками."""
    z = np.asarray(z, float); a = np.clip(z - ZD, 0, RD * SN); v = np.where(z < ZD, _dn(np.clip(z, 0, 64.)), 31. - RD + np.sqrt(RD ** 2 - a ** 2)); return v - TG * np.maximum(0, z - ZV)
def kontur(z, polno=False):
    """Контур слоя на высоте z -> точки (M,2), наружные нормали (M,2)"""
    w = shir(z); t = np.linspace(-1, 1, NF); up = np.clip((z - 85) / 45, 0, 1); zz = z + SKR * np.abs(t) ** 3 * up; u2 = np.clip((z - 92) / 40, 0, 1); D = glub(zz) * (1 + .12 * (1 - t ** 2) * (1 - u2 * u2 * (3 - 2 * u2))); De = max(.02, float(D[0])); D = np.maximum(D, .02); R = min(R_, .62 * De); a = (np.arange(NC) + .5) / NC * math.pi / 2; e = (np.arange(NG) + .5) / NG * 2 - 1; g = 1.2 * min(1., De / 31.)
    f = np.c_[t * (w - R), -D]; c = np.c_[w - R + R * np.sin(a), -De + R - R * np.cos(a)]; s = np.c_[w + g * (1 - e ** 2), e * (De - R)]
    C = np.vstack([f, c, s, np.c_[c[::-1, 0], -c[::-1, 1]], -f, -c, -s, np.c_[-c[::-1, 0], c[::-1, 1]]])
    T = np.roll(C, -2, 0) - np.roll(C, 2, 0); T /= np.maximum(1e-9, np.hypot(*T.T))[:, None]; n = np.c_[T[:, 1], -T[:, 0]]
    for _ in range(3): n = (np.roll(n, 2, 0) + n * 2 + np.roll(n, -2, 0)); n /= np.hypot(*n.T)[:, None]
    return C, n
def razv(z):
    """Развёртка: X для панелей (перёд и зад, с углами), Y для боков; край панели Xs."""
    w = shir(z); up = np.clip((z - 85) / 45, 0, 1); De = max(.02, float(glub(z + SKR * up))); R = min(R_, .62 * De); a = (np.arange(NC) + .5) / NC * math.pi / 2 * R; x = np.linspace(-1, 1, NF) * (w - R); X = np.zeros(M); X[IF] = x; X[I1] = w - R + a; X[I4] = -(w - R + a)[::-1]; X[IB] = x; X[I3] = w - R + a; X[I2] = -(w - R + a)[::-1]
    e = (np.arange(NG) + .5) / NG * 2 - 1; X[IR] = e * (De - R); X[IL] = e * (De - R); return X, w - R + SK * R * math.pi / 2, De, R
# на заду X идёт слева направо, если смотреть на сумку сзади
_kr = Pch([0, .2, .4, .55, .7, .8, .88, .94, .98, 1.], [63., 63.6, 66.5, 70., 75.2, 80., 86., 92.5, 100., 110.])
def kraj(q): return _kr(np.clip(np.abs(q), 0, 1))           # высота нижнего края крышки; q = X / Xs
def vse():
    """Все слои сразу: C (NL,M,2), N (NL,M,2), X (NL,M), Xs (NL,), De, R"""
    r = [kontur(z) for z in ZM]; q = [razv(z) for z in ZM]; return np.array([a for a, _ in r]), np.array([b for _, b in r]), np.array([a[0] for a in q]), np.array([a[1] for a in q]), np.array([a[2] for a in q]), np.array([a[3] for a in q])
if __name__ == '__main__':
    C, N, X, Xs, De, R = vse(); print('слоёв', NL, 'точек', M); d = np.diff(C, axis=0); s = (d * N[1:]).sum(2); print('сдвиг слоя наружу до %.3f, внутрь до %.3f мм' % (s.max(), s.min()))
    for z in (.15, 5, 10, 20, 30, 54, 80, 100, 114, 125, 135, 140, 144, 147): k = int(np.searchsorted(ZB, z)); print('z %5.1f  ширина %5.1f  глубина %4.1f…%4.1f  край панели %.1f' % (z, 2 * C[k, :, 0].max(), 2 * De[k], np.ptp(C[k, :, 1]), Xs[k]))
