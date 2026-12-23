"""Слой поверх прошлого слоя: серое — прошлый, синее — этот, красное — без опоры снизу. python3 nalozh.py файл out.png x0 y0 x1 y1 масштаб слой слой …"""
import sys, math, numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from scena import niti
fn, out = sys.argv[1:3]; x0, y0, x1, y1, S = [float(v) for v in sys.argv[3:8]]; Ls = [int(v) for v in sys.argv[8:]]; A = niti(fn); W, H = int((x1 - x0) * S), int((y1 - y0) * S); ims = []
def pts(a, st=.2):
    n = np.maximum(1, np.ceil(np.hypot(a[:, 3] - a[:, 1], a[:, 4] - a[:, 2]) / st)).astype(int); r = np.repeat(np.arange(len(a)), n + 1); t = np.concatenate([np.linspace(0, 1, m + 1) for m in n]); return np.c_[a[r, 1] + (a[r, 3] - a[r, 1]) * t, a[r, 2] + (a[r, 4] - a[r, 2]) * t]
for l in Ls:
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im); f = lambda x, y: ((x - x0) * S, (y1 - y) * S); w_ = max(1, int(.4 * S)); p = A[A[:, 0] == l - 1]; a = A[A[:, 0] == l]; near = lambda a: a[(np.maximum(a[:, 1], a[:, 3]) > x0) & (np.minimum(a[:, 1], a[:, 3]) < x1) & (np.maximum(a[:, 2], a[:, 4]) > y0) & (np.minimum(a[:, 2], a[:, 4]) < y1)]; p, a = near(p), near(a)
    for q in p: d.line([f(q[1], q[2]), f(q[3], q[4])], fill=(205, 205, 205), width=w_)
    for q in a: d.line([f(q[1], q[2]), f(q[3], q[4])], fill=(60, 110, 220), width=max(1, w_ // 3))
    if len(p) and len(a):
        P = pts(a); e, _ = cKDTree(pts(p)).query(P)
        for q in P[e > .5]: x, y = f(*q); d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(230, 30, 30))
    d.text((5, 5), 'sloi %d' % l, fill='black'); ims.append(im)
n = min(3, len(ims)); m = math.ceil(len(ims) / n); o = Image.new('RGB', (n * (W + 4), m * (H + 4)), (90, 90, 90)); [o.paste(i, ((j % n) * (W + 4), (j // n) * (H + 4))) for j, i in enumerate(ims)]; o.save(out); print(o.size)
