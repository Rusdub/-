"""№5: синяя сумка-тоут, как на фото. Синяя основа от дна до верха, рога красные, край дугой, две ручки."""
import math, numpy as np
import uzor as uy, vidrem as vr
NAME = '5 tote'; HD = (1, 0, 2, 3); IM = 'slot 2 blue TPU (bag), slot 3 red TPU 85A (horns), slot 4 green TPU (triangles)'
SH = False; H = 157.5; BX, BY = 107., 100.; DW, DH = 31., 76.; KARM = 2; N = 134; KN = 45; KZ = 5.; KA = .92; NZ = 34; ARK = (); KARK = ((6.3, 12.), (88.2, 98.6)); NIZ = 108.; RAPN = 5; GY = {'CH': 1, 'SIN': 2, 'KR': 2, 'ZEL': 3}
def pts(z):
    w = max(0., 1 - z / 26.) ** 2; t = max(0., (z - 100) / 58.); a, b, n = 92. - 6 * w - 3 * t * t, 36. - 3.5 * w - 5 * t * t, 2.5; t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
def d(C, z): x = np.abs(C[:, 0]); k = 42.5 * 2.1 / 91 * (x / 91) ** 1.1; return (156. - 42.5 * (x / 91.) ** 2.1 - z) / np.sqrt(1 + k * k)
DYR = [(x, s, 132., 3.8) for x in (-36, 36) for s in (-1, 1)]
def uzor(z, C, n, P, U): return np.zeros(len(U), int)
RUCH = [vr.polosa([(-36, s * 37, 131), (-38, s * 39, 152), (-31, s * 36, 194), (0, s * 32, 220), (31, s * 36, 194), (38, s * 39, 152), (36, s * 37, 131)], (1., 0, .01), 5.2, 4, 8.) for s in (-1, 1)] + [(np.c_[np.zeros(80), np.full(80, -38.), np.linspace(5, 88, 80)], np.tile([1., 0, 0], (80, 1)), lambda s, w: np.broadcast_to(True, np.broadcast(s, w).shape), 3, .9)]
VID = {'g': (-109, 12, 1000, 3800, 0, 0, 106)}
