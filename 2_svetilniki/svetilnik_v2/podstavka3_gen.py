"""Светильник V2 — подставка. Техника: снаружи звёздное плетение (зубчатая стенка в одну нить 0,75 мм, зубцы 3,9 мм,
полосы через 3 мм со сдвигом на пол-зубца), за ней гладкое кольцо; внутри ног — решётка 7 мм; верх/низ, воротник с замком,
гнездо патрона и канал провода — сплошные. Один цвет, слот SLOT."""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, Point, LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
SLOT = int(sys.argv[1]) if len(sys.argv) > 1 else 0
W = 0.45; TPU = -1; BAND = 3.0; H = 0.3; WS = 0.75; DEP = 2.2; PITCH = 3.9; GRIDS = 7.0
def K(w, h): return w * h / (0.75 * 0.3)
P = trimesh.load('podstavka3.stl'); HT = P.bounds[1][2]
ZS, PL_T, RC, RG = np.load('lock3.npy')
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
_cache = {}
def sec(z):
    z = round(z, 3)
    if z in _cache: return _cache[z]
    q = P.section([0, 0, 1], [0, 0, z]); g = Polygon()
    if q is not None:
        pl, M = q.to_planar(); polys = []
        for p in pl.polygons_full:
            T3 = lambda c: (np.c_[np.array(c), np.zeros(len(c)), np.ones(len(c))] @ M.T)[:, :2]
            polys.append(Polygon(T3(p.exterior.coords), [T3(h.coords) for h in p.interiors]))
        g = unary_union(polys).buffer(0)
    _cache[z] = g; return g
o = Out(); o.tool = SLOT; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
from scipy.spatial import cKDTree
COLLECT = [None]
_path0 = path
def path(coords, z, f, k):
    if COLLECT[0] is not None and len(coords) >= 2 and not (len(coords) > 3 and math.hypot(coords[0][0] - coords[-1][0], coords[0][1] - coords[-1][1]) < 0.05):
        COLLECT[0].append((list(coords), z, f, k)); return
    _path0(coords, z, f, k)
def flush():
    fr = COLLECT[0]; COLLECT[0] = None
    if not fr: return
    S_ = np.array([q[0][0] for q in fr]); E_ = np.array([q[0][-1] for q in fr])
    tree = cKDTree(np.vstack([S_, E_])); n = len(fr); used = np.zeros(n, bool); cur = np.array([o.x, o.y])
    for _ in range(n):
        kq = 8; j = None
        while j is None:
            d, ix = tree.query(cur, k=min(kq, 2 * n))
            for ii in np.atleast_1d(ix):
                if not used[ii % n]: j = ii; break
            if j is None:
                if kq >= 2 * n:
                    j = int(np.flatnonzero(~used)[0]); break
                kq *= 4
        jj = j % n; used[jj] = True; c, z, f, k = fr[jj]
        if j >= n: c = c[::-1]
        _path0(c, z, f, k); cur = np.array([o.x, o.y])
def star_ring(ext, z, ph):
    ring = Polygon(ext); ring = orient(ring, 1.0); c = np.array(ring.exterior.coords)
    seglen = np.hypot(*np.diff(c, axis=0).T); L = seglen.sum()
    n = max(24, int(round(L / PITCH))); step = L / (n * 10)
    ls = LineString(c); pts = []
    for i in range(n * 10 + 1):
        s_ = i * step; p = ls.interpolate(s_ % L); p2 = ls.interpolate((s_ + 0.3) % L); p0 = ls.interpolate((s_ - 0.3) % L)
        tx, ty = p2.x - p0.x, p2.y - p0.y; tl = math.hypot(tx, ty) or 1; nx, ny = -ty / tl, tx / tl   # внутрь (против часовой)
        qq = i / 10 + ph; f = qq - math.floor(qq); d = WS / 2 + DEP * (1 - abs(2 * f - 1))
        pts.append((p.x + nx * d, p.y + ny * d))
    path(pts, z, 600 if z < 0.4 else 1440, K(WS, H))
def fill_dir(reg, z, ang, f, k, step):
    lines(reg, z, ang, f, k, step=step)
zs = [round(H * (i + 1), 3) for i in range(int((HT - 0.1) / H))]
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S120")
    zc = z - H / 2; S = sec(zc)
    band = int((z - 1e-6) / BAND); ph = 0.5 * (band & 1)
    up = sec(min(HT - 0.05, zc + 0.9)); dn = sec(max(0.05, zc - 0.9)) if zc > 1.0 else Polygon()
    for p in geoms(S):
        if p.geom_type != 'Polygon' or p.area < 2: continue
        star_ring(p.exterior.coords, z, ph)
        holes = unary_union([Polygon(h) for h in p.interiors])
        inner = Polygon(p.exterior).buffer(-(DEP + WS * 0.9), join_style=1).difference(holes)
        if inner.is_empty: continue
        rest = concentric(inner, z, 2400, K(W, H), n=1).buffer(-W * 0.3)
        if rest.is_empty: continue
        solid = rest.difference(up.buffer(-0.3)).union(rest.difference(dn.buffer(-0.3)) if zc > 1.0 else rest)
        if zc > ZS - 20: solid = solid.union(rest.difference(rest.buffer(-2.0)).intersection(Point(128, 128).buffer(RC + 4)))   # воротник: сплошные стенки 2 мм, внутри решётка
        solid = solid.union(rest.difference(rest.buffer(-1.4)).intersection(Point(128, 128).buffer(21.5)))   # стойка: стенка 1,4 + решётка
        solid = solid.intersection(rest)
        ang = 0 if i % 2 == 0 else math.pi / 2
        COLLECT[0] = []
        if not solid.is_empty: fill_dir(solid, z, ang, 3600, K(W, H), W)
        sparse = rest.difference(solid.buffer(0.2))
        if not sparse.is_empty: fill_dir(sparse, z, ang, 3600, K(W, H), GRIDS)
        flush()
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Svetilnik V2 stand")
out = "Svetilnik_V2_podstavka_pod_236.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(SLOT + 1), t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g))
print("%s: %d ч %d мин, %.1f г, слоёв %d" % (out, tt // 3600, tt % 3600 // 60, g, o.L))
