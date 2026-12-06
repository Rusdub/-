import numpy as np, manifold3d as mf, json
from scipy.spatial import cKDTree
def mesh(m):
    q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(np.int64)
rep = {}
for k in range(5):
    d = np.load(f'h{k}.npz'); V, F, C = d['V'], d['F'], d['C']
    M = mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(F, np.uint32)))
    W = []
    for pss in range(3):
     Wp = []; prev = None
     for z in np.arange(0.25, M.bounding_box()[5], 0.2):
         cs = M.slice(float(z))
         if prev is not None and z > 2.4:
             for c in (cs - prev.offset(0.5, mf.JoinType.Round)).decompose():
                 if c.area() < 0.25: continue
                 for zl in np.arange(float(z) - 0.4, -0.01, -0.2):
                     reach = float(z) - zl
                     sup = M.slice(float(max(zl, 0.1))) ^ c.offset(reach * 0.95, mf.JoinType.Round)
                     if sup.area() > 0.05:
                         Wp.append(mf.Manifold.batch_hull([c.extrude(0.2).translate((0, 0, float(z) - 0.15)), sup.extrude(0.2).translate((0, 0, max(zl, 0.0)))])); break
         prev = cs
     if not Wp: break
     W += Wp; M = M + mf.Manifold.batch_boolean(Wp, mf.OpType.Add)
    B = M; M0 = mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(F, np.uint32)))
    # гнездо снова пустое
    import peg; B = B - peg.socket(); B = sorted(B.decompose(), key=lambda p: -p.volume())[0]
    Vb, Fb = mesh(B); dd, nn = cKDTree(V[F].mean(1)).query(Vb[Fb].mean(1)); Cb = C[nn]
    rep[str(d['name'])] = dict(wedges=len(W), add_mm3=round(B.volume() - M0.volume(), 1), parts=len(B.decompose()))
    np.savez_compressed(f'w{k}.npz', V=Vb, F=Fb, C=Cb, name=d['name'])
print(json.dumps(rep, ensure_ascii=False))
