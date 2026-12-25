"""№6: полумесяц. Верх вогнутый, проём по дуге, по краю два цветных канта, карман; ремешок и ручка — в отверстия на рогах."""
import math, numpy as np
import uzor as uy
NAME = '6 crescent'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = False; H = 130.5; BX, BY = 108., 100.; DW, DH = 33., 58.; KARM = 2; N = 126; KN = 40; KZ = 5.; KA = .15; RB = 3.; VITR = (4.2, 120.6, 1); NZ = 32; ARK = (); R, ZC = 86., 65.
def DWz(z): return 33. if z > 32 else 16. + 17. * math.sin(math.pi / 2 * max(0., z) / 32.)        # карман снизу круглый
def pts(z):
    z = max(z, .9)                                              # дно: все слои одинаковые, край не висит
    a = math.sqrt(R * R - (z - ZC) ** 2) if z < ZC else R * (1 - .2 * ((z - ZC) / 64.) ** 2); b = 30. - 7 * max(0., 1 - z / 34.) ** 1.8 - 16 * max(0., (z - 40) / 90.) ** 1.5; n = 2.7 - .3 * min(1., z / 130.)
    t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
def d(C, z): return np.minimum(np.hypot(C[:, 0], z - 177.) - 80., 128.9 - z)
DYR = [(x, 0, z, 3.6) for x in (-1, 1) for z in (110., 86.)]
def _r(x, z):
    y = np.where(z < ZC, (z - ZC) * 1.36, z - ZC); f = np.hypot(x, y); return (R - f) * f / np.maximum(1e-6, np.hypot(x, np.where(z < ZC, y * 1.36, y)))
def uzor(z, C, n, P, U):
    if not 5.4 < z < 119.: return np.zeros(len(U), int)
    r = _r(C[:, 0], z); return np.where((r > 5.) & (r < 11.6), 2, np.where((r > 14.4) & (r < 19.4), 1, 0))
def _klap(x, z): x, z = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(z, float)); return (1 - np.hypot(x / 27.5, np.maximum(0, 44 - z) / 18.5)) * 25.
def _kv(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); r = _r(x, z); return np.where(z < 23.2, np.maximum(3.3 - np.abs(r - 8.3), 2.5 - np.abs(r - 16.9)), 2.7 - np.abs(_klap(x, z) - 3.))
KARV = (lambda z: 2 if z < 13.2 or z > 23.2 else 1, _kv); KARMY = [(2, lambda x, z: 9. + 0 * x * z)]
import vidrem as vr
RUCH = [vr.polosa([(-73, 0, 110), (-78, 0, 134), (-46, 0, 152), (0, 0, 159), (46, 0, 152), (78, 0, 134), (73, 0, 110)], (0., 1, 0), 8., 1, 5.), vr.polosa([(-83, 0, 86), (-104, -6, 60), (-108, 10, 20), (-60, 60, 3), (0, 74, 3), (60, 60, 3), (108, 10, 20), (104, -6, 60), (83, 0, 86)], (0., 1, .3), 7., 1, 5.)]
VID = {'g': (-66, 10, 1000, 4300, 0, 0, 78)}
