"""С какой силой плоская маска из PETG согнётся по голове: толщина берётся из самого G-code. python3 gibkost.py [файл]"""
import sys, math, numpy as np
from PIL import Image, ImageDraw
from scena import niti
import maska_petg as P
F = sys.argv[1] if len(sys.argv) > 1 else P.FP; E = 2000.; k = 10; A = niti(F, 1.03); A = A[(A[:, 2] + A[:, 4]) / 2 < 140]; A = A[(A[:, 2] + A[:, 4]) / 2 > 5]; x0, y0, x1, y1 = P.kon.bounds; D = np.array([128. - (x0 + x1) / 2, 16.2 - y0]); W, H = int(256 * k), int(140 * k); L = []
for q in np.unique(A[:, 0]):
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); a = A[A[:, 0] == q]
    for r in a: d.line([(r[1] * k, r[2] * k), (r[3] * k, r[4] * k)], fill=1, width=max(1, round(2 * r[6] * k))); 
    L.append((a[0, 5], np.array(im, bool)))
import shapely
X, Y = np.meshgrid((np.arange(W) + .5) / k, (np.arange(H) + .5) / k); m = shapely.contains_xy(shapely.affinity.translate(P.kon.buffer(-.3), *D), X, Y)
print('пустоты в листе: слой 1 — %.2f %%, слой 2 — %.2f %%, в обоих сразу — %.3f %%' % tuple(100 * (m & c).sum() / m.sum() for c in (~L[0][1], ~L[1][1], ~L[0][1] & ~L[1][1])))
h = np.diff([0.] + [z for z, _ in L]); zc = np.array([z for z, _ in L]) - h / 2; n = np.array([(q & m).sum(0) for _, q in L]) / k * h[:, None]; S = n.sum(0); z0 = (n * zc[:, None]).sum(0) / np.maximum(S, 1e-6); I = (n * ((zc[:, None] - z0) ** 2 + h[:, None] ** 2 / 12)).sum(0); xs = (np.arange(W) + .5) / k - 128.
q = (xs >= 0) & (xs <= P.XB + P.DL); x = xs[q]; I = (I[q] + I[::-1][q]) / 2; z0 = z0[q]; top = np.array([max((z for (z, c) in L if (c & m)[:, i].any()), default=0) for i in np.where(q)[0]])
def zhgut(T, fi):
    """Полмаски, зажатой посередине; резинка тянет за прорезь назад под углом fi к оси взгляда. → глубина, полуширина, изгиб по длине"""
    ka = np.zeros_like(x); ds = x[1] - x[0]
    for _ in range(400):
        th = np.cumsum(ka) * ds; px = np.cumsum(np.cos(th)) * ds; pz = np.cumsum(np.sin(th)) * ds; f = np.array([-math.sin(fi), math.cos(fi)]); M = (px[-1] - px) * f[1] - (pz[-1] - pz) * f[0]; ka = .8 * ka + .2 * np.abs(T * M / (E * I))
    return pz[-1], px[-1], ka
print('сила резинки → маска уходит назад у виска, полуширина, самый крутой изгиб, растяжение листа')
for T in (.5, 1., 1.5, 2., 3.):
    g, b, ka = zhgut(T, math.radians(20)); print('  %.1f Н (%3.0f г): назад %4.1f мм, полуширина %4.1f мм, радиус %3.0f мм, растяжение %.2f %%' % (T, T * 102, g, b, 1 / ka.max(), 100 * (ka * np.maximum(.5 - z0, z0))[top < .6].max()))
A_, rh, w, hh = P.Zmeika.A, P.Zmeika.LM / 4, P.Zmeika.WP, P.Zmeika.HP; J = hh * w ** 3 / 12; c = A_ - rh; y2 = 4 / 3 * c ** 3 + 2 * rh * (math.pi * c * c + 4 * c * rh + math.pi * rh * rh / 2); z = P.Zmeika(); L0 = z.L - 2 * z.KON; Lk = z.L - 2 * z.KN
for ob in (520, 550, 570, 600): d = ob - 2 * (P.XB + P.DL) - Lk; T = max(0, d) / L0 * P.Zmeika.LM * E * J / y2; print('  голова %d мм: змейка тянется на %.0f мм, сила %.1f Н (%.0f г), напряжение %.0f МПа (предел PETG около 45–50)' % (ob, d, T, T * 102, T * A_ * w / 2 / J))
