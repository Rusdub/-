"""№3: белая торба со шнурком. Восемь отверстий под шнурок, по бокам отверстия под ручку, карман спереди."""
import math, numpy as np
import uzor as uy
NAME = '3 bucket'; HD = (0, 1, 2, 3); IM = 'slot 1 WHITE TPU (bag), slot 2 blue TPU, slot 4 green TPU'; BEL = True
SH = False; H = 168.; BX, BY = 108., 110.; DW, DH = 26., 62.; KARM = 1; N = 120; KN = 26; NZ = 30; ARK = ((9.3, 15., 1.7, 1), (100.5, 106.2, 1.7, 1)); RAP = 10
def pts(z):
    w = max(0., 1 - z / 26.) ** 2; t = max(0., (z - 60) / 108.); f = .5 * t + .5 * t * t; a, b, n = 74. - 4 * w - 14 * f, 58. - 4 * w - 11 * f, 2.35; t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
def d(C, z): return np.full(len(C), 166.4 - z)
DYR = [(x, s, 150., 4.6) for x in (-38, -13, 13, 38) for s in (-1, 1)] + [(x, 0, 134., 3.8) for x in (-1, 1)]
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int); T = P / RAP; s = (U * RAP + .5) % 1 * T - T / 2
    for a, b in ((24., 27.4), (92., 95.4), (110., 113.4)):
        if a <= z < b: L = np.where((U * 40 + (z - a) / 6) % 1 < .74, 3, 0)                  # наклонные стежки: сплошное кольцо другого цвета держалось бы хуже
    if 32 < z < 88: v = uy.romb(s, z - 60, 17.5, 24.); L = np.where(v > 0, np.where(v < 3.2, 3, np.where((v > 5.6), 1, 0)), 0); w = uy.romb(np.abs(s) - T / 2, z - 60, 5., 8.); w = np.maximum(w, uy.romb(np.abs(s) - T / 2, np.abs(z - 60) - 21, 7., 7.)); L = np.where(w > 0, 1, L)
    return L
_t = np.linspace(0, math.pi, 140); _q = np.linspace(0, 1, 60)
RUCH = [(np.c_[-68 * np.cos(_t), np.zeros(140), 134 + 105 * np.sin(_t) ** .75], 3)]
