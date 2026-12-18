"""Навершие вместо ушка: полумесяц (рога вверх) и звезда с отверстием для подвеса."""
import math, pickle
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
def star(cx, cy, R, r, n=5, rot=90):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180 / n); rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)
def make2(ax, ay, motif=None):
    """навершие: стоящий полумесяц (рога вправо) на вершине рамки, звезда внутри полумесяца
    (светится, срастается с ним лучом, в центре отверстие для крепления на стену)."""
    R = 24.0; cy = ay + R - 3.0
    moon = Point(ax, cy).buffer(R, 160).difference(Point(ax + 8.0, cy).buffer(19.5, 160))
    SR, sr = 11.5, 5.0; sx = ax - 2.0          # левый луч врастает в луну на 2 мм — держит подвес
    st = star(sx, cy, SR, sr, rot=180)
    hole = Point(sx, cy).buffer(2.4, 64)
    band = moon.buffer(-2.8).difference(moon.buffer(-4.4))
    return dict(green=band.difference(st), hole=hole, all=unary_union([moon, st]).difference(hole), moon=moon, star=st)
def make(ax, ay):
    d = make2(ax, ay); return d['moon'], d['star'], d['hole']
