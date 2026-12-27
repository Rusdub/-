"""Простой замок верха и низа ёлки, одна деталь: python3 gen_kolco1.py выход.gcode [слот=1]. PETG 240/80, без опор.
Обод входит снизу в низ ёлки и садится под три ступеньки, шесть лапок идут вдоль стенки вверх и щёлкают крюками над сплошным поясом верха. Середина пустая."""
import sys, math, numpy as np
import gen_styazhka as K
from shapely.geometry import Polygon
from shapely.ops import unary_union
K.W = .55                                                          # лапка 2,2 мм = ровно четыре нити
CL, AP, H0, TR = .25, 22., -42., 2.2                                 # зазор обода, угол лапок, низ, толщина лапки
def yarus(h):
    k = K.krai('niz', h); return Polygon([((k(q) - CL) * math.cos(q), (k(q) - CL) * math.sin(q)) for q in np.radians(np.arange(360))]).buffer(0)
Y = {b: yarus(b - .15) for b in (-33., -36., -39.)}                  # верх яруса: под ступенькой, которая здесь начинается
def nar(h):
    if h < 2.4: return 57.4 + .27 * max(0., -h)
    if h < 4.8: return 57.65 + (h - 2.4) * 1.03
    return max(56.6, 60.1 - (h - 4.8) * .75)
def kolco(z):
    h = z + H0; U = []
    if h < -33: b = max(-39., -33. - 3 * math.floor((-33 - h) / 3)); g = Y[b]; U.append(g.difference(Y[-33.].buffer(-4.2)))
    if 1:
        t = nar(h); n = min(t - 1.2, (57.4 + .27 * max(0., -h)) - TR - max(0., (-24 - h) * .15)); w = 5.4 + max(0., (-27 - h) * .5); lim = K.krai('ver', h) if h > 3 else K.krai('niz', h) if h < -.3 else None
        U += K.six(K.sek(AP, w, n, (lambda q: min(t, lim(q) - .3)) if lim else t))
    return unary_union(U)
HK = 48.9
if __name__ == '__main__':
    K.D = [(kolco, (128, 128), HK)]; K.main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
