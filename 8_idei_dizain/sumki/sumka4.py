"""№4: поясная сумка. Щель сверху вместо молнии, пояс с ромбами между двумя арканами, по торцам ушки под ремень."""
import math, numpy as np
import uzor as uy
NAME = '4 belt bag'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = True; XL, YB, Z1, H, ZM = 90.4, 30., 56., 104., 82.; USH = 69.; BX, BY = 108., 100.; DW, DH = 30., 0.; KARM = 1; N = 126; KN = 28; NZ = 32; ARK = ((9.3, 15., 1.7, 1), (47.4, 53.1, 1.7, 2)); DYR = []; RAP = 14
def uzor(z, C, n, P, U):
    if not 18.4 <= z <= 44: return np.zeros(len(U), int)
    T = P / RAP; s = (U * RAP + .5) % 1 * T - T / 2; v = uy.romb(s, z - 31.2, T / 2 + .6, 12.6); w = uy.romb(np.abs(s) - T / 2, np.abs(z - 31.2) - 12.6, 5.4, 5.); return np.where((v > 0) & (v < 3.), 2, np.where((v > 5.2) | (w > 0), 1, 0))
_t = np.linspace(0, 1, 260); _f = math.pi * _t; RUCH = [(np.c_[-96 * np.cos(_f) * (1 + .25 * np.sin(_f)), 150 * np.sin(_f) ** .9, 69 + 10 * np.sin(_f)], 1)]
