"""Ремешок плоско, лицом на стол: python3 remen_pech.py папка. Низ (лицо, 0,8 мм) цветной: красные концы, синие вставки; сверху зелёная полоса на всю длину — держит. На концах заклёпки-грибки."""
import sys, math, numpy as np, trimesh, klog as k, shapely, manifold3d as mf
from shapely.geometry import box, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import translate, scale
K = k.K; L = k.LEN; ODIN = '1' in sys.argv[2:]      # весь зелёный
HF, HB = .8, 1.6                               # лицо цветное, зелёная основа
def ex(p, z0, z1): return mf.Manifold.batch_boolean([mf.Manifold.extrude(mf.CrossSection([np.array(o.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in o.interiors]), z1 - z0).translate([0, 0, z0]) for o in map(orient, [q for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon' and q.area > .05])], mf.OpType.Add)
def plan():
    hw = lambda l: 15.5 - .12 * l if l < 27 else 12. if l < 66 else 13.2; t = np.r_[np.linspace(0, 27, 20), 27.01, 66, 72, L / 2]; w = [hw(v) for v in t]; w[-2] = w[-1] = 13.2; a = np.c_[t, w]; a = np.r_[a, np.c_[L - t[::-1], w[::-1]]]; B = shapely.Polygon(np.r_[a, a[::-1] * (1, -1)]).union(Point(0, 0).buffer(15.5, 48)).union(Point(L, 0).buffer(15.5, 48)).buffer(1.5).buffer(-3).buffer(1.5)
    H = [translate(q, 70, 0) for q in k._rm]
    for s in (0, 1):
        for q in [box(33, -6.2, 43, 6.2), box(47.5, -6.2, 60.5, 6.2), box(17.5, 2., 24.5, 8.), box(17.5, -8., 24.5, -2.)]: q = q.buffer(-1.5).buffer(1.5); H.append(scale(q, -1, 1, origin=(L / 2, 0)) if s else q)
    return B, B.difference(unary_union(H))
B, P = plan(); r, b = unary_union([box(-30, -30, 27, 30), box(L - 27, -30, L + 30, 30)]), unary_union([box(27, -30, 66, 30), box(L - 66, -30, L - 27, 30)]); sc = lambda p: scale(p, K, K, origin=(0, 0))
kol = unary_union([Point(x, 0).buffer(10.6, 48).difference(Point(x, 0).buffer(9.2, 48)) for x in (0, L)])          # кольцевая канавка вокруг кнопки
RED, BLU, GRN = ex(sc(P.intersection(r).difference(kol)), 0, HF), ex(sc(P.intersection(b)), 0, HF), [ex(sc(P.difference(r.union(b))), 0, HF + .01), ex(sc(P), HF, HF + HB)]
z = HF + HB; prof = [(0, z - .3), (3.3, z - .3), (3.3, z + 3.1), (5.3, z + 4.9), (5.3, z + 5.4), (4.2, z + 6.2), (0, z + 6.2)]        # ножка Ø6,6 длиной 3,1 (стенка 2,6), шляпка Ø10,6 с откосом 48°
GR_ = [mf.Manifold.revolve(mf.CrossSection([np.array(prof)]), 64).translate([x * K, 0, 0]) for x in (0, L)]; GRN = mf.Manifold.batch_boolean(GRN + GR_ + ([RED, BLU] if ODIN else []), mf.OpType.Add)
for n, m in (('r1', GRN), ('r3', BLU), ('r4', RED))[:1 if ODIN else 3]: g = m.to_mesh(); M = trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts); M.export(sys.argv[1] + '/%s.stl' % n); print(n, M.is_watertight, M.bounds.round(1).tolist(), '%.1f см³' % (M.volume / 1000))
