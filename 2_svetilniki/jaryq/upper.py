"""Всё, что стоит на плите (кроме дерева): коврик, фигура бисером, фонарь, тюбетейка, чётки.
Мини-нарезка по слоям: стенка 2 нити, редкая сетка 4 мм, верх/низ 0,8 мм; бусины — только на фигуре."""
import math, pickle, numpy as np, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
W = 0.45
SKIP = ('pin', 'pedestal', 'shoulder bead', 'Jade', 'rosette')
FIG = ('Sculpt', 'Neck', 'cuff', 'Skullcap', 'skullcap', 'Figure | no-support')
class Upper:
    def __init__(s, pkl, CX, CY, Z0):
        P = pickle.load(open(pkl, 'rb')); s.Z0 = Z0
        s.g = {}                                          # (tool, beads) -> [mesh]
        for k, (n, e, V, T) in P.items():
            if any(x in n for x in SKIP): continue
            m = trimesh.Trimesh(V + [CX, CY, 0], T, process=True)
            key = (e - 1, any(x in n for x in FIG))
            s.g.setdefault(key, []).append(m)
        s.Z1 = max(m.bounds[1][2] for ms in s.g.values() for m in ms)
        s.cache = {}; s.order = sorted(s.g); s.prev = None
    def sec(s, key, z):
        ck = (key, round(z, 3))
        if ck in s.cache: return s.cache[ck]
        res = []
        for m in s.g[key]:
            if not (m.bounds[0][2] < z < m.bounds[1][2]): continue
            se = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            if se is None: continue
            acc = Polygon()
            for d in se.discrete:
                if len(d) >= 4 and np.allclose(d[0], d[-1], atol=0.05):
                    p = Polygon(d[:, :2]).buffer(0)
                    if p.area > 0.03: acc = acc.symmetric_difference(p)     # чётно-нечётно: каналы и отверстия остаются
            res.append(acc)
        r = unary_union(res).buffer(0.03).buffer(-0.03) if res else Polygon()
        s.cache[ck] = r; return r
    def layer(s, o, z, h, j, tool, path, lines, geoms, K):
        zm = z - h / 2; k = K(W, h); f = 1500
        keys = [kk for kk in s.order if not s.sec(kk, zm).is_empty]
        keys.sort(key=lambda kk: (kk[0] != o.tool, kk))                   # сначала текущий цвет — меньше смен
        t0 = o.t; here = []
        for key in keys:
            a = s.sec(key, zm)
            if s.prev is not None and zm > s.Z0 + 0.4:
                a = a.intersection(s.prev.buffer(0.3, join_style=1))      # нависание не круче ~55°: нить всегда на нити
            here.append(a)
            up = a
            for q in range(1, 5): up = up.intersection(s.sec(key, zm + 0.2 * q))
            dn = a
            for q in range(1, 5):
                zz = zm - 0.2 * q
                if zz > s.Z0: dn = dn.intersection(s.sec(key, zz))          # ниже плиты — опора есть
            tool(key[0], z)
            bead_row = key[1] and j >= 14 and j % 8 == 0
            for p in geoms(a):
                for q in geoms(p.buffer(-W / 2, join_style=1)):
                    path(list(q.exterior.coords), z, f, k)
                    if bead_row and q.exterior.length > 6:
                        Lr = q.exterior; n = int(Lr.length // 2.2); sh = 0.5 * ((j // 8) % 2); ccw = Lr.is_ccw
                        for m_ in range(n):
                            d = (m_ + sh) * Lr.length / n; pt = Lr.interpolate(d); p2 = Lr.interpolate(min(Lr.length, d + 0.3))
                            tx, ty = p2.x - pt.x, p2.y - pt.y; nn = math.hypot(tx, ty) or 1
                            nx, ny = (ty / nn, -tx / nn) if ccw else (-ty / nn, tx / nn)
                            o.mv(pt.x + nx * 0.35, pt.y + ny * 0.35, z, f=6000, lift=False)
                            o.b.append("G1 E0.38 F240"); o.e += 0.38; o.t += 0.6
                            o.b.append("G0 Z%.3f F1200" % (z + 0.3)); o.b.append("G0 Z%.3f F1200" % z)
                    for hh in q.interiors: path(list(hh.coords), z, f, k)
                for q in geoms(p.buffer(-W * 1.45, join_style=1)):
                    path(list(q.exterior.coords), z, f, k)
                    for hh in q.interiors: path(list(hh.coords), z, f, k)
                Rg = p.buffer(-W * 1.9, join_style=1)
                if Rg.is_empty: continue
                solid = Rg.difference(up.buffer(-0.6)).union(Rg.difference(dn.buffer(-0.6))).buffer(0.3).intersection(Rg)
                sparse = Rg.difference(solid)
                if solid.area > 0.2: lines(solid, z, math.pi / 4 * (1 if j % 2 else -1), 2400, k, W)
                if sparse.area > 1: lines(sparse, z, (j % 2) * math.pi / 2, 3600, K(0.5, h), 4.0)
        s.prev = unary_union(here) if here else Polygon()
        if o.t - t0 < 8:
            o.mv(o.x + 12, o.y, z + 2); o.b.append("G4 P%d" % int((8 - (o.t - t0)) * 1000)); o.t += 8 - (o.t - t0)
