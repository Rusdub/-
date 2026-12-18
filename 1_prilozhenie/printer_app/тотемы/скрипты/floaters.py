import pickle, numpy as np, manifold3d as mf, sys
from totem2 import man
OFF = 0.02
def floaters(f, dz=0.1):
    """Для каждой детали, начинающейся в воздухе: сколько мм она висит отдельно, пока не срастётся с остальным."""
    bb = f.bounding_box(); grounded = None; out = []; live = []   # live: [z0, area, lineage CrossSection]
    for z in np.arange(0.05, bb[5], dz):
        cs = f.slice(float(z)); comps = cs.decompose()
        if grounded is None: grounded = cs; continue
        gx = grounded.offset(OFF, mf.JoinType.Round)
        newg, new_live = [], []
        for c in comps:
            if (c ^ gx).area() > 1e-3: newg.append(c)
        gr = mf.CrossSection.batch_boolean(newg, mf.OpType.Add) if newg else mf.CrossSection()
        for z0, a0, lin in live:
            lx = lin.offset(OFF, mf.JoinType.Round); mine = [c for c in comps if (c ^ lx).area() > 1e-3]
            if any((c ^ gr).area() > 1e-3 for c in mine) or not mine: out.append((round(z0, 1), round(float(z - z0), 1), a0, lin.bounds())); continue
            new_live.append((z0, a0, mf.CrossSection.batch_boolean(mine, mf.OpType.Add)))
        for c in comps:
            if (c ^ gx).area() <= 1e-3 and not any((c ^ l.offset(OFF, mf.JoinType.Round)).area() > 1e-3 for _, _, l in live) and c.area() > 0.01:
                new_live.append((float(z), round(c.area(), 2), c))
        live = new_live; grounded = cs
    return out
if __name__ == '__main__':
    for n in sys.argv[1:]:
        V, F, C = pickle.load(open(f'out3/{n}.pkl', 'rb'))['fig']
        r = floaters(man(V, F)); print(n, [(z, h, a, tuple(round(x, 1) for x in b)) for z, h, a, b in r if h >= 0.3])
