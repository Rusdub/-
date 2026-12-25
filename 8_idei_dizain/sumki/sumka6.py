"""№6: полумесяц. Верх вогнутый, проём по дуге, по краю два цветных канта, карман; ремешок и ручка — в отверстия на рогах."""
import math, numpy as np
import uzor as uy
NAME = '6 crescent'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = False; H = 126.; BX, BY = 108., 100.; DW, DH = 28., 56.; KARM = 2; N = 126; KN = 27; NZ = 32; ARK = (); R, ZC = 92., 58.
def pts(z):
    a = math.sqrt(R * R - (z - ZC) ** 2) if z < ZC else R - 9 * ((z - ZC) / 68.) ** 2; b = 31. - 5 * max(0., 1 - z / 24.) ** 2 - 17 * max(0., (z - 40) / 86.) ** 1.6; n = 2.4 - .3 * min(1., z / 126.)
    t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
def d(C, z): return np.minimum(np.hypot(C[:, 0], z - 190.) - 98., 124.4 - z)
DYR = [(x, 0, z, 3.6) for x in (-1, 1) for z in (106., 84.)]
def uzor(z, C, n, P, U):
    r = R - np.hypot(C[:, 0], (z - ZC) * (1.5 if z < ZC else 1.)); L = np.where((r > 11) & (r < 15.6), 2, np.where((r > 20) & (r < 24.6), 1, 0)); return L if 4 < z else L * 0
_t = np.linspace(0, math.pi, 160)
RUCH = [(np.c_[-84 * np.cos(_t), np.zeros(160), 107 + 70 * np.sin(_t) ** .8], 1)]
