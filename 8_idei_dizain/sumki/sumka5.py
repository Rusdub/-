"""№5 с картинки владельца: сумка-тоут, основа синяя, проём открытый, ручки продеваются в четыре отверстия под краем."""
import math, numpy as np
import uzor as uy, uzor_k as uk
NAME = '5 tote'; HD = (1, 0, 2, 3); IM = 'slot 1 black TPU 95A (lines), slot 2 blue TPU (bag), slot 3 red TPU 85A (fill)'      # 1 чёрный, 2 красный
SH = False; H = 151.5; BX, BY = 108., 100.; DW, DH = 30., 70.; KARM = 1; N = 130; KN = 28; NZ = 34; ARK = ((9.3, 15., 1.7, 2), (77.7, 83.4, 1.7, 2)); uk.ZB = 21.4; uk.K = .92
def pts(z):
    w = max(0., 1 - z / 26.) ** 2; a, b, n = 91. - 6 * w, 33. - 3.5 * w, 2.5; t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
def kray(x): return 150. - 34. * (np.abs(x) / 91.) ** 2.2
def d(C, z): x = np.abs(C[:, 0]); k = 34 * 2.2 / 91 * (x / 91) ** 1.2; return (kray(x) - z) / np.sqrt(1 + k * k)
DYR = [(x, s, 130., 3.8) for x in (-36, 36) for s in (-1, 1)]
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int)
    if uk.ZB <= z < uk.ZB + uy.HB * uk.K: L = np.array([0, 1, 2])[uk.poyas(U, z)]
    if 88 <= z < 96: L = np.where(uy.tumar(U, z - 88) > 0, 1, L)
    return L
def _r(sg): t = np.linspace(0, 1, 120); f = math.pi * t; return np.c_[-36 * np.cos(f), sg * (33 + 3 * np.minimum(1, 8 * np.minimum(t, 1 - t))), 131 + 66 * np.sin(f) ** .8]
RUCH = [(_r(-1), 1), (_r(1), 1)]
