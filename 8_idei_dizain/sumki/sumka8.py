"""№8: сумка-бочонок, печатается стоя на торце. Щель вдоль верха с упругим краем, на торце шаңырақ, второй торец — отдельная крышка на шести застёжках."""
import math, numpy as np, shapely
from shapely.ops import unary_union
import uzor as uy, gen_yurta as g
NAME = '8 barrel'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = False; H = 171.; BX, BY = 108., 100.; DW, DH = 30., 0.; KARM = 1; N = 88; KN = 19; NZ = 22; ARK = ((21., 26.7, 1.7, 1), (138., 143.7, 1.7, 1)); RR = 46.; RAP = 8
ZNAK = shapely.transform(g.znak(), lambda q: q * 1.32)
def pts(z): t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; return RR * np.c_[np.cos(t), np.sin(t)]
def d(C, z): return np.full(len(C), 169.4 - z)
DYR = [(0., 'u', 33., 1.9, 0, 94.), (0., 'u', 11., 3.8), (0., 'u', 154., 3.8)] + [((i + .5) / 6, 'u', 158., 3.8) for i in range(6)]
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int); T = P / RAP; s = np.abs((U * RAP) % 1 - .5) * T
    for a, b, sg in ((31., 58., 1), (107., 134., -1)):
        if a <= z <= b:
            y = (z - a) if sg > 0 else (b - z); k = .88; e = np.minimum(uy._do(uy.ROG[0], s / k, y / k - 1.8), uy._do(uy.ROG[1] * [.92, 1.], s / k, y / k - 1.8)) * k - 1.7; L = np.where(e < 0, 2, 0)
    for a, b in ((62.5, 66.5), (98.5, 102.5)):
        if a <= z <= b: L = np.where((U * 26 + (z - a) / 8) % 1 < .7, 1, 0)
    return L
_t = np.linspace(0, math.pi, 120); RUCH = []
