import numpy as np, manifold3d as mf, json
from scipy.spatial import cKDTree
from peg import socket, peg, Z_SHELF
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32, order='C'), tri_verts=np.array(F, np.uint32, order='C')))
out = {}
for k in range(5):
    d = np.load(f'g{k}.npz'); V, F, C = d['V'], d['F'], d['C']; nm = str(d['name'])
    M = man(V, F)
    zs = np.arange(0.02, 1.5, 0.02); A = np.array([M.slice(float(z)).area() for z in zs]); zf = float(zs[np.argmax(A > 0.97 * A.max())])
    M = M.trim_by_plane((0, 0, 1), zf).translate((0, 0, -zf)); V = V - [0, 0, zf]
    up = mf.Manifold.cube((60, 60, 60), True).translate((0, 0, 30.05)); cs = M.slice(0.2); P = np.vstack([np.asarray(p) for p in cs.to_polygons()])
    cen = (P.max(0) + P.min(0)) / 2; R = float(np.hypot(*(P - cen).T).max())
    s = socket().translate((cen[0], cen[1], 0))
    roof = ((s.translate((0, 0, 0.8)) ^ up) - M).volume()        # над гнездом ≥1 мм тела
    B = M - s
    q = B.to_mesh(); Vb = np.asarray(q.vert_properties)[:, :3].astype(float); Fb = np.asarray(q.tri_verts).astype(np.int64)
    dd, nn = cKDTree(V[F].mean(1)).query(Vb[Fb].mean(1)); Cb = C[nn]
    bot = np.bincount(C[V[F].mean(1)[:, 2] < 0.3], minlength=4).argmax(); Cb[dd > 0.05] = bot      # гнездо — цвет дна
    out[nm] = dict(trim=round(zf, 2), base_d=round(2 * R, 1), size=np.ptp(Vb, 0).round(1).tolist(), roof_hole_mm3=round(roof, 2), parts=len(B.decompose()))
    np.savez_compressed(f'h{k}.npz', V=Vb - [cen[0], cen[1], 0], F=Fb, C=Cb, name=nm)
print(json.dumps(out, ensure_ascii=False, indent=0))
