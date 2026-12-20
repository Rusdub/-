"""Рисунок мандалы прямо с фото (foto_labels.npy из trace_foto.py) → полигоны в мм, уровни по цвету.
Белый оставлен только у каллиграфии (буквы и 2 кольца); белые блики-кромки у золота и лепестков → золото."""
import numpy as np, pickle
from scipy import ndimage as nd
from skimage import measure
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
L = np.load('foto_labels.npy'); H, W_ = L.shape; c = (H - 1) / 2.0; RPX = 306.0 * 4
yy, xx = np.mgrid[0:H, 0:W_]; rr = np.hypot(xx - c, yy - c) / RPX
# внешняя зона: узор на фото 12-кратный и зеркальный (ростки через 30°). Фото нарисовано не идеально ровно,
# поэтому берём один самый чистый полусектор (0..15°, правый росток) и повторяем его по кругу.
from scipy.ndimage import map_coordinates
Lw = L.copy(); Lw[L == 2] = 3                      # блики на золоте — золото
X0, Y0 = xx - c, c - yy; th = np.degrees(np.arctan2(Y0, X0))
phi = th % 30; phi = np.where(phi > 15, 30 - phi, phi); t = np.radians(phi); r_ = np.hypot(X0, Y0)
Ls = map_coordinates(Lw, [c - r_ * np.sin(t), c + r_ * np.cos(t)], order=0)
L = np.where((rr > 0.685) & (rr <= 1), Ls, L)
gz = (L == 3) & (rr > 0.685) & (rr < 0.975); L[nd.binary_dilation(gz, iterations=3) & (rr > 0.685) & (rr < 0.975)] = 3   # тонкие каймы толще
wh = (L == 2) & ((rr < 0.30) | (rr > 0.60))
# белое вне каллиграфии: в золото (рядом золото) иначе в соседний цвет
L2 = L.copy(); L2[wh] = 3
L2[(rr > 0.975) & (rr <= 1)] = 0
edge = (rr > 0.92) & (L2 == 3); keep = nd.binary_opening(edge, np.ones((15, 15)))   # блик по краю (тонкая дуга) — в чёрный
L2[edge & ~keep] = 0
L = L2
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
gold_out = gold.difference(Point(0, 0).buffer(0.60 * 115))
LAY = [('frame', DISC, 1.2, 'K'), ('black_cal', Polygon(), 1.2, 'K'),
       ('green', green, 2.2, 'W'), ('glow', white, 2.8, 'G'),
       ('gold_lo', gold.difference(gold_out), 3.6, 'Y'), ('orn', gold_out, 4.0, 'Y')]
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
