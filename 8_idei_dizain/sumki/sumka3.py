"""№3: белая торба со шнурком, как на фото: бирюзовые пояса с ромбами, между ними крупные ромбы, белый карман, восемь отверстий под шнурок."""
import math, numpy as np
import uzor as uy, vidrem as vr
NAME = '3 bucket'; HD = (0, 1, 2, 3); IM = 'slot 1 WHITE TPU (bag), slot 2 blue TPU, slot 4 green TPU'; BEL = True
SH = False; H = 168.; BX, BY = 108., 110.; DW, DH = 26., 62.; KARM = 1; N = 130; KN = 40; KZ = 5.; KA = .3; RB = 3.; NZ = 30; ARK = (); VITR = (4.2, 126., 1); KARMY = [(1, lambda x, z: 9. + 0 * x * z)]
def pts(z):
    """Груша: книзу полная, кверху сужается и собрана в мягкие складки, как стянутая шнурком. Отверстия — на гребнях."""
    z = max(z, .9); w = max(0., 1 - z / 30.) ** 1.8; t = max(0., (z - 45) / 123.); f = t * t * (1.9 - .9 * t); a, b, n = 74. - 8 * w - 26 * f, 58. - 7 * w - 19 * f, 2.35 - .25 * t
    t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); q = np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
    k = min(1., max(0., (z - 126.) / 38.)); return q * (1 + .062 * k * k * (3 - 2 * k) * np.cos(8 * (t - math.pi / 8)))[:, None]
def d(C, z): return np.full(len(C), 166.4 - z)
DYR = [(u, 'u', 150., 4.6) for u in (.0721, .1914, .3086, .4279, .5721, .6914, .8086, .9279)] + [(x, 0, 139., 3.8) for x in (-1, 1)]
LIN = (6.6, 31.8, 99.9, 122.4)
def fon(z): return 3 if min(abs(z - a - 1.05) for a in LIN) < 2.4 else 1
def uzor(z, C, n, P, U):
    f = lambda k: ((U * k + .5) % 1 - .5) * P / k
    for a in LIN:
        if a <= z <= a + 2.1: return vr.shov(U, P, z, a, 3, 8.4, 3.)
    for c in (20.25, 112.2):
        if abs(z - c) < 8.4: s = f(16); v = uy.romb(s, z - c, 9.6, 7.4); q = P / 32 - np.abs(s); return np.where(v > 2.7, 3, np.where((v > 0) | (np.minimum(q, np.abs(s)) < 1.9) & (abs(z - c) > 4.4), 0, 1))
    y = z - 66.9
    if abs(y) < 29: s = f(10); T = P / 10; v = uy.romb(s, y, T / 2 - .4, 23.); L = np.where((v > 0) & (v < 3.2) | (v > 5.9), 1, np.where((v < -3.) & (v > -6.) & (abs(y) < 28), 3, 0)); return np.where((v > 5.9) & (uy.romb(s, y, 3.6, 5.) > 0), 0, L)
    return np.zeros(len(U), int)
RUCH = [vr.polosa([(-59, 0, 139), (-64, 0, 158), (-52, 0, 212), (0, 0, 244), (52, 0, 212), (64, 0, 158), (59, 0, 139)], (0., 1, 0), 6., 1, 5.)]
VID = {'g': (-116, 11, 1000, 3700, 0, 0, 112)}
