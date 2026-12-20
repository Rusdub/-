"""Шанырак-мандала по фото владельца: лепестки в 2 ряда (зелёные с золотой каймой), 16 золотых ростков у края,
волна и каллиграфия как раньше, тонкие светящиеся кольца, в центре 24 луча + золотой полумесяц со звездой."""
import math, pickle, numpy as np
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
import risunok as RS
circ, ring = RS.circ, RS.ring
R_DISC, R_G1, R_CAL, R_W, R_RIM = RS.R_DISC, RS.R_G1, RS.R_CAL, RS.R_W, RS.R_RIM
def petal(a, rb, rt, phi0, n=60):
    t = np.linspace(0, 1, n); r = rb + (rt - rb) * t
    ph = phi0 * np.cos(np.pi * t / 2) ** 0.9 * (1 + 0.35 * np.sin(np.pi * t))
    L = np.c_[r * np.cos(a + ph), r * np.sin(a + ph)]; Rr = np.c_[r * np.cos(a - ph), r * np.sin(a - ph)][::-1]
    return Polygon(np.vstack([L, Rr])).buffer(0)
N = 16; da = 2 * math.pi / N; A0 = math.pi / 2 + da / 2          # росток сверху по центру, как на фото
PO = [petal(A0 + k * da, R_W + 0.6, 113.0, da / 2 * 0.98) for k in range(N)]
PI = [petal(A0 + (k + 0.5) * da, R_W + 0.6, 101.0, da / 2 * 0.78) for k in range(N)]
PO_U, PI_U = unary_union(PO), unary_union(PI)
po_gold = unary_union([p.difference(p.buffer(-1.3)) for p in PO]).difference(PI_U)
po_green = unary_union([p.buffer(-1.3) for p in PO]).difference(PI_U)
pi_gold = unary_union([p.difference(p.buffer(-1.3)) for p in PI])
pi_green = unary_union([p.buffer(-1.3) for p in PI])
# росток у края (уменьшенный старый орнамент), между внешними лепестками
o = RS.orn; b = o.bounds; s = 15.0 / (b[3] - b[1])
o = affinity.scale(o, s, s, origin=(0, 0)); b = o.bounds
o = affinity.translate(o, -(b[0] + b[2]) / 2, -b[1])            # основание в 0, растёт вверх (+y)
ORN = unary_union([affinity.rotate(affinity.translate(o, 0, 100.5), math.degrees(k * da), origin=(0, 0)) for k in range(N)]).intersection(circ(R_RIM - 0.8))
# центр: 24 луча, полумесяц, звезда
RAYS = unary_union([affinity.rotate(box(12, -0.7, R_DISC + 1, 0.7), 7.5 + 15 * k, origin=(0, 0)) for k in range(24)]).intersection(circ(R_DISC))
CRES = Point(0, -2.0).buffer(13.0, 256).difference(Point(0, 2.8).buffer(11.0, 256))
sq = box(-4.2, -4.2, 4.2, 4.2); STAR = unary_union([sq, affinity.rotate(sq, 45, origin=(0, 0))]).difference(Point(0, 0).buffer(1.8, 64))
STAR = affinity.translate(STAR, 0, 5.5)
KNOT = unary_union([CRES, STAR])
GLR = unary_union([ring(R_G1, R_G1 + 1.0), ring(R_CAL - 1.0, R_CAL)])       # светящиеся тонкие кольца
LAY = [  # имя, область, высота над основанием, цвет (K чёрн, Y зол, W зелён, G свет) — по порядку снизу вверх
    ('frame', circ(R_RIM).difference(circ(R_W)), 1.2, 'K'),
    ('glow', RS.CAL.union(GLR), 1.2, 'G'),
    ('black_cal', ring(R_G1, R_CAL).difference(RS.CAL).difference(GLR), 1.2, 'K'),
    ('white', circ(R_DISC), 1.2, 'W'),
    ('bars', RAYS.difference(KNOT.buffer(1.0)), 2.0, 'K'),
    ('po_green', po_green, 2.0, 'W'),
    ('gold_lo', unary_union([ring(R_DISC, R_G1), RS.WAVE, RS.GLINES]), 2.4, 'Y'),
    ('black_mid', ring(R_CAL, R_W).difference(RS.WAVE).difference(RS.GLINES), 2.4, 'K'),
    ('po_gold', po_gold, 2.6, 'Y'),
    ('pi_green', pi_green, 3.0, 'W'),
    ('pi_gold', pi_gold, 3.6, 'Y'),
    ('knot', KNOT, 4.0, 'Y'),
    ('orn', ORN, 4.0, 'Y')]
if __name__ == '__main__':
    for n_, g, h, c in LAY: print(n_, round(g.area), h, c)
    pickle.dump(LAY, open('risunok_mandala.pkl', 'wb'))
    import shapely
    from PIL import Image
    Sx = 4; Rr = 118; Np = 2 * Rr * Sx
    xs = (np.arange(Np) + 0.5) / Sx - Rr; X, Y = np.meshgrid(xs, -xs)
    img = np.full((Np, Np, 3), 245, np.uint8)
    cols = dict(W=(40, 125, 75), G=(225, 240, 235), K=(28, 28, 30), Y=(212, 170, 60))
    taken = np.zeros(X.shape, bool)
    for n_, g, h, c in reversed(LAY):
        m = shapely.contains_xy(g, X, Y) & ~taken; taken |= m; sh = 0.7 + 0.3 * h / 4.0
        img[m] = [int(v * sh) for v in cols[c]]
    Image.fromarray(img).save('mandala_risunok.png')
