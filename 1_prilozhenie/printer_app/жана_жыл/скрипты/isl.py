import numpy as np, manifold3d as mf, sys
for k in range(5):
    d = np.load(f'w{k}.npz'); M = mf.Manifold(mf.Mesh(vert_properties=np.array(d['V'], np.float32), tri_verts=np.array(d['F'], np.uint32)))
    prev = None; isl = []; ovh = []
    for z in np.arange(0.25, M.bounding_box()[5], 0.2):
        cs = M.slice(float(z))
        if prev is not None:
            for c in cs.decompose():
                if c.area() < 0.05: continue
                if (c ^ prev.offset(0.2, mf.JoinType.Round)).area() < 0.02: isl.append((round(float(z), 2), round(c.area(), 2), np.round(c.bounds(), 1).tolist()))
            un = cs - prev.offset(0.6, mf.JoinType.Round)       # навес > 0,6 мм за слой (~70°)
            for c in un.decompose():
                if c.area() > 0.5: ovh.append((round(float(z), 1), round(c.area(), 1)))
        prev = cs
    print(str(d['name']), 'островов', len(isl), isl[:6], '| навесов>0.6мм/слой', len(ovh), 'площадь', round(sum(a for _, a in ovh), 1), ovh[:8])
