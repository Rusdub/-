"""Где стенка сползает так полого, что нить не ложится на нить: python3 shchel_sloev.py файл.gcode [карта.png]
Для каждой точки нити — расстояние по столу до ближайшей нити слоя ниже, приведённое к нити 0,45 (широкая нить уменьшает его). Больше 0,30 — слабо, больше 0,40 — щель, как на фото низа."""
import sys, re, numpy as np
from scipy.spatial import cKDTree
F = sys.argv[1]; x = y = z = 0.; e = 0.; rel = True; L = {}; zs = []; cur = None
for l in open(F):
    if l.startswith('M82'): rel = False
    elif l.startswith('M83'): rel = True
    elif l.startswith('G92') and 'E' in l: e = 0.
    if not l.startswith(('G1 ', 'G0 ')): continue
    l = l.split(';')[0]; d = {w[0]: float(w[1:]) for w in l.split()[1:] if len(w) > 1 and w[0] in 'XYZE'}; nx, ny, z = d.get('X', x), d.get('Y', y), d.get('Z', z); de = 0.
    if 'E' in d: de = d['E'] if rel else d['E'] - e; e = d['E']
    if de > 0 and (nx != x or ny != y): L.setdefault(round(z, 3), []).append((x, y, nx, ny, de))
    x, y = nx, ny
Z = sorted(q for q in L if len(L[q]) > 20); R = []; pr = None; zp = 0.
for zt in Z:
    a = np.array(L[zt]); n = np.maximum(1, np.ceil(np.hypot(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]) / .5)).astype(int); i = np.repeat(np.arange(len(a)), n); k = np.concatenate([np.arange(q) for q in n]); t = (k + .5) / n[i]; P = a[i, :2] + (a[i, 2:4] - a[i, :2]) * t[:, None]
    ln = np.hypot(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]); w = np.clip((a[:, 4] * 2.405 / np.maximum(ln, .05) / max(.05, zt - zp))[i], .25, .8); zp = zt; g = (P[:, 0] > 5) & (P[:, 1] > 5); P, w = P[g], w[g]
    if pr is not None: d, jj = cKDTree(pr).query(P, workers=2); d = np.minimum(d, 6); d = np.sqrt(np.maximum(d * d - .0625 * .33, 0)); R.append(np.c_[P, np.full(len(P), zt), .45 + d - (w + pw[jj]) / 2])
    pr, pw = P, w
R = np.vstack(R); c = np.median(R[R[:, 2] > Z[len(Z) // 2], :2], 0); mx = (R[:, :2].max(0) + R[:, :2].min(0)) / 2; r = np.hypot(R[:, 0] - mx[0], R[:, 1] - mx[1]); f = np.degrees(np.arctan2(R[:, 1] - mx[1], R[:, 0] - mx[0]))
print(F.split('/')[-1], 'слоёв', len(Z)); d = R[:, 3]
for a in range(0, int(Z[-1]) + 1, 10):
    m = (R[:, 2] >= a) & (R[:, 2] < a + 10)
    if m.any(): print('  %3d-%3d мм: слабо >0,30 %5.1f %%  щель >0,40 %5.1f %%  99-й %.2f' % (a, a + 10, 100 * (d[m] > .30).mean(), 100 * (d[m] > .40).mean(), np.percentile(d[m], 99)))
print('  всего щель %.2f %%, слабо %.2f %%' % (100 * (d > .4).mean(), 100 * (d > .3).mean()))
if len(sys.argv) > 2:
    from PIL import Image
    k = np.abs(f) < 60; X = ((f[k] + 60) / 120 * 1199).astype(int); Y = ((Z[-1] - R[k, 2]) / Z[-1] * 699).astype(int); im = np.zeros((700, 1200)); np.maximum.at(im, (Y, X), d[k]); c = np.zeros((700, 1200, 3), np.uint8) + 25
    for a, b, q in ((1e-9, .25, (70, 110, 70)), (.25, .32, (150, 150, 60)), (.32, .4, (240, 150, 30)), (.4, .6, (255, 40, 30)), (.6, 9, (255, 120, 255))): c[(im > a) & (im <= b)] = q
    Image.fromarray(c).save(sys.argv[2])
