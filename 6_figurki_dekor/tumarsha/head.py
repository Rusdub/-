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
    """навершие: на вершине рамки звезда (светится, по центру, с отверстием для крепления на стену),
    над ней стоит полумесяц (рога вправо) — чёрный с золотым кантом и зелёной полосой, как рамка."""
    SR, sr = 15.0, 6.4
    sc = ay + SR * 0.81 - 2.5                                   # нижние лучи звезды врастают в вершину на 2,5 мм
    st = star(ax, sc, SR, sr)
    hole = Point(ax, sc).buffer(2.4, 64)
    R = 21.0; cyM = sc + SR + R - 3.5                           # полумесяц опирается на верхний луч
    moon = Point(ax, cyM).buffer(R, 160).difference(Point(ax + 8.5, cyM + 1.0).buffer(17.5, 160))
    moon = moon.union(Point(ax, sc + SR - 1.0).buffer(2.2, 32))   # шейка между лучом и луной
    rim = moon.difference(moon.buffer(-1.6))
    band = moon.buffer(-2.8).difference(moon.buffer(-4.4))
    st_edge = st.difference(st.buffer(-1.2))
    gold = unary_union([rim, st_edge.difference(hole.buffer(0.6))])
    black = moon.difference(rim).difference(band)
    return dict(black=black, gold=gold.difference(hole), green=band, glow=st.buffer(-1.2).difference(hole.buffer(0.6)), hole=hole,
                all=unary_union([moon, st]).difference(hole), moon=moon, star=st)
def make(ax, ay):
    d = make2(ax, ay); return d['gold'], d['glow'], d['hole']
