import numpy as np, trimesh, sys
from scipy import ndimage as nd
from skimage.measure import marching_cubes
d = np.load('raw.npz'); V, F = d['V'], d['F']; V = np.c_[V[:, 0], V[:, 2], -V[:, 1]]
k = int(sys.argv[1]); h = float(sys.argv[2]) if len(sys.argv) > 2 else 0.06
f = F[np.load('fgrp.npy') == k]; tm = trimesh.Trimesh(V, f, process=False)
pts, _ = trimesh.sample.sample_surface(tm, int(tm.area / (h * h * 0.15)))
lo = pts.min(0) - 3 * h; idx = np.floor((pts - lo) / h).astype(int); shp = idx.max(0) + 4
G = np.zeros(shp, bool); G[tuple(idx.T)] = True
G = nd.binary_dilation(G, iterations=1)
lab, n = nd.label(~G); out = lab == lab[0, 0, 0]
solid = ~out
solid = nd.binary_erosion(solid, iterations=1) | (solid & ~nd.binary_dilation(out, iterations=1)) if False else solid
vs, fs, _, _ = marching_cubes(np.pad(solid, 1).astype(np.float32), 0.5)
vs = (vs - 1) * h + lo + h / 2
m = trimesh.Trimesh(vs, fs[:, ::-1]); print('watertight', m.is_watertight, 'vol', round(m.volume, 1), len(m.faces))
np.savez('vox%d.npz' % k, V=m.vertices, F=m.faces)
