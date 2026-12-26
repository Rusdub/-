"""Где слой свисает: python3 naves3.py папка F|S. По объёму: точки слоя дальше 1,15 слоя (49°) от предыдущего, без зон под опорой (opora.npy, если есть)."""
import sys, os, numpy as np
from scipy import ndimage as nd
V = sys.argv[1]; F = np.load(V + '/' + sys.argv[2] + '.npy') > 0; o = dict(np.load(V + '/os.npz')); st = o['z'][1] - o['z'][0]; k0 = np.nonzero(F.any((0, 1)))[0][0]; Op = np.load(V + '/opora.npy') if sys.argv[2] == 'F' and os.path.exists(V + '/opora.npy') else None; R = []
for k in range(k0 + 1, F.shape[2]):
    a = F[:, :, k]
    if not a.any(): continue
    b = F[:, :, k - 1]
    if Op is not None: b = b | Op[:, :, max(k - 2, 0)] | Op[:, :, k - 1]
    d = nd.distance_transform_edt(~b) * st; h = a & (d > 1.15 * st + .02)
    if h.sum() * st * st > 1.: l, n = nd.label(h); m = nd.sum(h, l, range(1, n + 1)); j = 1 + int(np.argmax(m)); q = np.argwhere(l == j).mean(0); R.append((round(float(o['z'][k]), 1), round(float(d[a].max()), 1), round(h.sum() * st * st / 100, 2), round(float(m.max()) * st * st), round(float(o['x'][int(q[0])])), round(float(o['y'][int(q[1])]))))
print(sys.argv[2], 'слоёв со свесом', len(R), 'всего см² %.1f' % sum(r[2] for r in R)); print('(z, выступ мм, см², крупнейшее мм², x, y):')
for r in sorted(R, key=lambda r: -r[2])[:14]: print('  ', r)
