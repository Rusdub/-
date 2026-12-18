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
def make(ax, ay):
    """ax, ay — вершина рамки (лица); полумесяц врастает в борт на 3 мм"""
    R = 20.0; cy = ay + R - 3.0
    moon = Point(ax, cy).buffer(R, 128).difference(Point(ax, cy + 8.5).buffer(17.0, 128))
    sc = cy + 13.0
    st = star(ax, sc, 11.0, 4.8)
    hole = Point(ax, sc).buffer(2.2, 64)
    bridge = box(ax - 1.6, cy - R + 2, ax + 1.6, sc - 4)                       # ножка звезды
    return moon.union(bridge).difference(st.buffer(0.01)), st.difference(hole), hole
