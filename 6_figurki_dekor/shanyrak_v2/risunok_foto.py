"""Рисунок мандалы прямо с фото (foto_labels.npy из trace_foto.py) → полигоны в мм, уровни по цвету.
Белые полосы по контурам — свет. Надпись — «Бисмилля» шрифтом Amiri (tekst.py), 4 раза по кругу."""
import numpy as np, pickle
from scipy import ndimage as nd
from skimage import measure
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
L = np.load('foto_labels.npy'); H, W_ = L.shape; c = (H - 1) / 2.0; RPX = 306.0 * 4
yy, xx = np.mgrid[0:H, 0:W_]; rr = np.hypot(xx - c, yy - c) / RPX
# попиксельно как на фото: белые полосы по контурам — белые (свет). Край диска — чёрный (там блик).
L = L.copy()
# --- выравнивание по симметрии фото: убирает обрывы нитей (голосование по повторам узора)
TH = np.arctan2(-(yy - c), xx - c)
def vote(n, mirror, band):
    cnt = np.zeros((4,) + L.shape, np.uint8); r_ = rr[band] * RPX; t_ = TH[band]
    for k in range(n):
        for s in ((1, -1) if mirror else (1,)):
            a = s * t_ + 2 * np.pi * k / n
            v = nd.map_coordinates(L, [c - r_ * np.sin(a), c + r_ * np.cos(a)], order=0)
            for q in range(4): cnt[q][band] += (v == q)
    return cnt.argmax(0)[band]
def rings(band):                                     # кольца: по радиусу один цвет по всему кругу
    rb = np.round(rr[band] * RPX).astype(int); out = np.zeros(rb.size, np.int8)
    tab = np.zeros((rb.max() + 1, 4), int); np.add.at(tab, (rb, L[band]), 1)
    return tab.argmax(1)[rb]
B12 = (rr >= 0.665) & (rr <= 0.975); B44 = (rr >= 0.578) & (rr < 0.665)
R1 = (rr >= 0.30) & (rr < 0.357); R2 = (rr >= 0.535) & (rr < 0.578)
L[B12] = vote(12, True, B12); L[B44] = vote(44, False, B44); L[R1] = rings(R1); L[R2] = rings(R2)
OTH = (rr < 0.30) | ((rr >= 0.357) & (rr < 0.535))     # центр и каллиграфия — как на фото, только сгладить
oh = np.stack([nd.uniform_filter((L == q).astype(float), 5) for q in range(4)]); L[OTH] = oh.argmax(0)[OTH]
L[(rr > 0.975) & (rr <= 1)] = 0
edge = (rr > 0.92) & ((L == 3) | (L == 2)); keep = nd.binary_opening(edge, np.ones((11, 11)))
L[edge & ~keep & (rr > 0.95)] = 0                                    # тонкие блики по самому краю — в чёрный
W2 = nd.binary_dilation(L == 2, iterations=2) & (rr <= 0.975); L[W2] = 2   # тонкие белые полосы толще (~+0,4 мм), чтобы печатались
L[(rr > 0.348) & (rr < 0.558) & (L == 2)] = 0                      # надпись с фото (нечитаемая) убрана — ставится шрифтом ниже
MM = 115.0 / RPX
def poly(mask, minarea=0.5):
    m = np.pad(mask, 2).astype(float)
    m = nd.gaussian_filter(m, 1.2)
    G = Polygon()
    for cc in measure.find_contours(m, 0.5):
        if len(cc) < 8: continue
        p = Polygon(np.c_[(cc[:, 1] - 2 - c) * MM, -(cc[:, 0] - 2 - c) * MM]).buffer(0)
        G = G.symmetric_difference(p)
    G = G.buffer(0).simplify(0.04)
    return unary_union([p for p in getattr(G, 'geoms', [G]) if p.area >= minarea])
DISC = Point(0, 0).buffer(115.0, 720)
green = poly(L == 1).intersection(DISC); white = poly(L == 2).intersection(DISC); gold = poly(L == 3).intersection(DISC)
import tekst
TXT, _s = tekst.krug2(n=3); white = white.union(TXT.buffer(0.15, join_style=1))   # надпись с картинки владельца ×3, штрихи ≥0,5 мм
from shapely import affinity
R_MOON = 35.0                                           # внутри золотого кольца: луна со звездой (лучи вокруг одинаковые)
def stand(g):                                           # луну со звездой ставим стоя: открыта вправо (было — лёжа, открыта вверх)
    c = Point(0, 0).buffer(R_MOON, 720)
    return g.difference(c).union(affinity.rotate(g.intersection(c), -90, origin=(0, 0))).buffer(0)
green, white, gold = stand(green), stand(white), stand(gold)
gold_out = gold.difference(Point(0, 0).buffer(0.60 * 115))
LAY = [('frame', DISC, 1.2, 'K'), ('black_cal', Polygon(), 1.2, 'K'),
       ('green', green, 2.2, 'W'), ('gold_lo', gold.difference(gold_out), 3.6, 'Y'), ('orn', gold_out, 4.0, 'Y'),
       ('glow', white, 2.8, 'G')]
if __name__ == '__main__':
    for n_, g, h, cc in LAY: print(n_, round(g.area), h, cc)
    pickle.dump(LAY, open('risunok_mandala.pkl', 'wb'))
    import shapely
    from PIL import Image
    Sx = 4; Rr = 118; Np = 2 * Rr * Sx
    xs = (np.arange(Np) + 0.5) / Sx - Rr; X, Y = np.meshgrid(xs, -xs)
    img = np.full((Np, Np, 3), 245, np.uint8)
    cols = dict(W=(40, 125, 75), G=(225, 240, 235), K=(28, 28, 30), Y=(212, 170, 60))
    taken = np.zeros(X.shape, bool)
    for n_, g, h, cc in reversed(LAY):
        m = shapely.contains_xy(g, X, Y) & ~taken; taken |= m; sh = 0.7 + 0.3 * h / 4.0
        img[m] = [int(v * sh) for v in cols[cc]]
    Image.fromarray(img).save('mandala_risunok.png')
