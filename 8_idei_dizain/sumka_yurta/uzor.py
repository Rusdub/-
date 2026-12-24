"""Узоры сумки-юрты. Значение больше 0 — снаружи цветная нить, меньше 0 — нить стены (мм до границы, примерно)."""
import math, numpy as np
RAP = 6                                                     # повторов «қошқар мүйіз» по кругу
T, HB, H0, R = 78., 60., 4.6, 18.6                          # повтор, высота пояса, полоска по краю, радиус завитка
WIT, Q = math.radians(455), 1.0                             # сколько закручен рог
def romb(x, y, a, b): return (1 - np.abs(x) / a - np.abs(y) / b) * a * b / math.hypot(a, b)
def poyas(u, z):
    """Пояс «қошқар мүйіз»: узор и фон — одна и та же фигура, вставленная навстречу; u — доля круга, z — от низа пояса."""
    s = np.abs((RAP * np.asarray(u, float) + .5) % 1 - .5) * T; dx, dz = s - T / 4, np.asarray(z, float) - HB / 2; r = np.hypot(dx, dz); th = np.arctan2(dz, dx)
    v = np.where(r < R, np.cos(th - math.pi + WIT * (1 - np.minimum(1, r / R) ** Q)) * r, -dx)
    v = np.where(r < 3.1, np.sign(-dx) * 0 + np.cos(th - math.pi + WIT * (1 - (3.1 / R) ** Q)) * r, v)
    v = np.minimum(np.maximum(v, H0 - z), HB - H0 - z)
    v = np.minimum(v, -romb(s, z - (HB - H0 - 7.6), 5.2, 6.)); return np.maximum(v, romb(s - T / 2, z - (H0 + 7.6), 5.2, 6.))
def _spir(c, r0, r1, a0, a1, n=90): t = np.linspace(0, 1, n); a = a0 + (a1 - a0) * t; r = r0 + (r1 - r0) * t; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def _do(P, x, y):
    """Расстояние до ломаной."""
    d = np.full(np.broadcast(x, y).shape, 1e9)
    for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
        ux, uy = bx - ax, by - ay; t = np.clip(((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy + 1e-12), 0, 1); d = np.minimum(d, np.hypot(ax + t * ux - x, ay + t * uy - y))
    return d
DW, DH = 31., 76.                                          # полширины и высота двери
def _rog(k=1.): return [np.array([[0, 0], [0, 12.]]), np.vstack([[0, 12.], _spir((10., 13.2), 10., 3., math.pi, -math.pi * .62)])]
ROG = _rog()
def dver(x, z):
    """Дверь (карман): цветное полотно, на нём рама и «төрт құлақ» — четыре рога крестом нитью стены."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); ax = np.abs(x); m = DH / 2 - .5; dz = np.abs(z - m); w = 1.75
    d = np.minimum(_do(ROG[0], ax, dz - 4.5), _do(ROG[1], ax, dz - 4.5)) - w; d = np.minimum(d, -np.maximum(romb(ax, dz, 7.4, 9.), -99)); d = np.maximum(d, romb(ax, dz, 3.4, 4.4))
    fr = np.abs(np.maximum(ax - (DW - 5.4), dz - (DH / 2 - 5.6))) - 1.6; d = np.minimum(d, fr)
    ug = -romb(ax - (DW - 11.4), dz - (DH / 2 - 12.2), 2.8, 3.4); return np.minimum(d, ug)
TR = 28                                                     # треугольников-тұмар по краю крыши
def tumar(u, z, h=8.):
    """Прозрачные треугольники на чёрном; внизу между ними 4 мм чёрного, чтобы петли TPU не были мелкими."""
    a = np.abs((TR * np.asarray(u, float) + .5) % 1 - .5) * 2 * 8.35; return 6.35 * (1 - z / h) - a
if __name__ == '__main__':
    import sys
    from PIL import Image
    k = 6; u = np.arange(0, 470 * k) / (470. * k) + .25; z = np.arange(0, 60 * k)[::-1] / k; A = poyas(u[None], z[:, None]) > 0; B = tumar(u[None], z[-int(9 * k):, None]) > 0
    x = np.arange(-DW * k, DW * k) / k; zd = np.arange(0, DH * k)[::-1] / k; D = dver(x[None], zd[:, None]) > 0; C = np.where(A[..., None], (190, 25, 25), (28, 28, 32)).astype(np.uint8); o = np.full((C.shape[0] + D.shape[0] + 90, C.shape[1], 3), 255, np.uint8); o[60:60 + C.shape[0]] = C; o[:B.shape[0]] = np.where(B[..., None], (190, 25, 25), (28, 28, 32)); o[-D.shape[0]:, :D.shape[1]] = np.where(D[..., None], (190, 25, 25), (28, 28, 32)); Image.fromarray(o).save(sys.argv[1])
