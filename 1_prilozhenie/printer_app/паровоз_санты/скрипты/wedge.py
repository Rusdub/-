import numpy as np, manifold3d as mf, json
from scipy.spatial import cKDTree
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(F, np.uint32)))
d = np.load('body1c.npz'); V, F, C = d['V'], d['F'], d['C']; M = man(V, F); M0 = M
v = np.load('voidsc.npz'); VO = man(v['V'], v['F'])
W = []
for pss in range(3):
    Wp = []; prev = None
    for z in np.arange(0.25, M.bounding_box()[5], 0.2):
        cs = M.slice(float(z))
        if prev is not None and z > 0.4:
            for c in (cs - prev.offset(0.5, mf.JoinType.Round)).decompose():
                if c.area() < 0.2: continue
                bx = c.bounds()
                if z < 3.4 and abs((bx[0] + bx[2]) / 2) < 7 and abs((bx[1] + bx[3]) / 2 - 9.2) < 9: continue     # потолок гнезда — мост, так задумано
                for zl in np.arange(float(z) - 0.4, -0.01, -0.2):
                    reach = float(z) - zl
                    sup = M.slice(float(max(zl, 0.1))) ^ c.offset(reach * 0.95, mf.JoinType.Round)
                    if sup.area() > 0.05:
                        Wp.append(mf.Manifold.batch_hull([c.extrude(0.2).translate((0, 0, float(z) - 0.15)), sup.extrude(0.2).translate((0, 0, max(zl, 0.0)))])); break
        prev = cs
    if not Wp: break
    W += Wp; M = (M + mf.Manifold.batch_boolean(Wp, mf.OpType.Add)) - VO
M = sorted(M.decompose(), key=lambda p: -p.volume())[0]
q = M.to_mesh(); Vb = np.asarray(q.vert_properties)[:, :3].astype(float); Fb = np.asarray(q.tri_verts).astype(np.int64)
dd, nn = cKDTree(V[F].mean(1)).query(Vb[Fb].mean(1)); Cb = C[nn]
# стенки шахты
xf = json.load(open('xfc.json')); fc = np.array(xf['flue_c']); opn = []
for z in np.arange(0.3, 21.0, 0.4):
    ps = VO.slice(float(z)); ring = ps.offset(0.8, mf.JoinType.Round) - ps
    if (ring - M.slice(float(z))).area() > 0.05: opn.append(round(float(z), 1))
np.savez('body2c.npz', V=Vb, F=Fb, C=Cb)
print(json.dumps(dict(wedges=len(W), add=round(M.volume() - M0.volume(), 1), open_z=opn, vol=round(M.volume(), 1))))
