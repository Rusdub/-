"""Резьба «горлышко лампы — абажур» (владелец, 28.12.2026: «крутив закрыть и открыть»). Правая, трёхзаходная, шаг витка 4 мм, ход 12 мм:
от захода до упора меньше оборота. Волна ±0,6 мм, наклон 43°, печатается без опор. z — от плечика горлышка (оно же стол у абажура)."""
import math, numpy as np
from shapely.geometry import Polygon, Point
RS, AR, SH, ZAH, ZAZ, VYS, W = 18.3, .6, 4., 3, .4, 11.7, .45      # средний радиус, волна, шаг, заходы, зазор на сторону, высота горлышка
_T = np.linspace(0, 2 * math.pi, 360, endpoint=False)
def volna(z, a=0.): return AR * np.sin(2 * math.pi * z / SH - ZAH * (_T + a))
def _p(r): return np.c_[r * np.cos(_T), r * np.sin(_T)]
def narezka(z): return RS + volna(z) - .75 * max(0., z - VYS + 1.6)          # край горлышка снаружи, сверху заходная фаска
def gnezdo(z): return RS + ZAZ + volna(z) + .6 * max(0., 1.2 - z)             # край отверстия втулки, снизу фаска
def vorot(z, r0, kolca):
    """Горлышко: три нити по резьбе, внутри заполнение до r0."""
    r = narezka(z); n = 3; o = [('ring', _p(r - (j + .5) * W), W) for j in range(n)]
    return o + kolca(Polygon(_p(r - n * W)).difference(Point(0, 0).buffer(r0, 64)), 12)
def vtulka(z, n=4, w=.45): r = gnezdo(z); return [('ring', _p(r + (j + .5) * w), w) for j in range(n)]
def otverstie(z): return Polygon(_p(gnezdo(z)))
