"""Зажим для футболки, версия 2 (первая — model.py — вышла слишком тугой в узком месте, владелец 25.12.2026).
Стенки тоньше, просвет больше, вход расширен, зубцы косые: надевается легко, ткань назад не пускают. python3 model2.py 1|4 выход.stl"""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
SHIR, T, TV, TK, ZEV, ZUB, VERH, NIZ, UZ = 22., 3.2, 3.0, 2.3, 25.4, 1.0, 26., 15., 11.   # ширина, спинка, губа, её конец, просвет, зубец, длина губ, узкое место от края
def profil():
    u = np.linspace(-.2, VERH, 200); v = 1. + ZEV + ZUB + np.where(u < UZ, (UZ - u) / UZ * 1.6, (np.maximum(u - UZ, 0) / (VERH - UZ)) ** 1.4 * 2.2); f = lambda a: np.interp(a, u, v)
    tol = np.interp(u, [-.2, UZ, VERH], [T, TV, TK]); verh = Polygon(np.r_[np.c_[u, v], np.c_[u, v + tol][::-1]])
    un = np.linspace(-.2, NIZ, 80); a = np.where(un < 9, un / 9, 1. - np.clip((un - 9) / (NIZ - 9), 0, 1) ** 1.4 * 2.); nizh = Polygon(np.r_[np.c_[un, a], np.c_[un, a - np.interp(un, [-.2, 9, NIZ], [T, T + .4, 2.4])][::-1]])
    sp = box(-T - .8, a[0] - T, -.1, v[0] + T).difference(box(-.8, a[0], 9, v[0])); p = unary_union([verh, nizh, sp])
    p = p.buffer(1.5).buffer(-1.5).buffer(-1.1).buffer(1.1)
    zub = [Polygon([(q - .15, f(q) + .4), (q - .15, f(q) - ZUB), (q + .35, f(q) - ZUB), (q + 1.9, f(q + 1.9) + .4)]) for q in np.arange(3.2, 17., 2.5)]    # крутая сторона к краю стола, пологая внутрь
    return unary_union([p] + zub).buffer(.05).buffer(-.05), v[0]
P, _ = profil()
if __name__ == '__main__':
    assert P.geom_type == 'Polygon' and not P.interiors
    n = int(sys.argv[1]); m = trimesh.creation.extrude_polygon(P, SHIR); x0, y0, x1, y1 = P.bounds; w, h = x1 - x0, y1 - y0; L = []
    for i in range(n):
        q = m.copy(); q.apply_translation([-x0, -y0, 0]); q.apply_translation([128 - w / 2, 128 - h / 2, 0] if n == 1 else [128 - w - 5 + (i % 2) * (w + 10), 128 - h - 5 + (i // 2) * (h + 10), 0]); L.append(q)
    trimesh.util.concatenate(L).export(sys.argv[2]); print('один: %.1f × %.1f мм, %.1f г, замкнут %s, над столом %.1f мм' % (w, h, m.volume * 1.27e-3, m.is_watertight, y1 - (1. + ZEV)))
def sila(s, T, ZEV, L, H, TV):                        # балка: спинка и две губы, ткань сверху и снизу
    E = 1900.; I = lambda t: SHIR * t ** 3 / 12; k = L * L * H / (E * I(T)) + 2 * L ** 3 / (3 * E * I(TV)); d = s + 1. - ZEV; F = d / k; return d, F, F * L / (SHIR * T * T / 6)
if __name__ == '__main__':
    for s in (26, 27, 28): print('стол %d мм: был %.0f Н, стал: раскрытие %.1f мм, сила %.0f Н, напряжение %.0f МПа' % (s, sila(s, 4., 24.6, 14.8, 34, 4.)[1], *sila(s, T, ZEV, UZ + 2.4, 32, TV)))
