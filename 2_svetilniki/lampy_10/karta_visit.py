"""Карта: где концы нитей контура висят больше 0,45 мм, до и после опоры: python3 karta_visit.py номер выход.png [v255 kaima]"""
import sys; A = sys.argv; sys.argv = ['x', 'y'] + [q for q in A if q in ('v255', 'kaima')]; import gen as g, numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw, ImageFont
g.G.na_pla(); F = g.sdelat(int(A[1])); K = 4.; niz = -g.GLB + 2 * g.W + .2; O = Image.new('RGB', (1640, 1130), 'white'); D = ImageDraw.Draw(O); f_ = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', s); CV = dict(w=(205, 207, 212), b=(222, 226, 190), g=(236, 208, 190), r=(200, 212, 232))
for n, (H, im) in enumerate(((F.rel, 'Было (старый способ)'), (F.nar, 'Стало'))):
    pr = None; X0 = 410 + n * 820; bad = []; vs = 0
    for k in sorted(F.rel):
        P, N, c, u, S = F.kont[k]; pol = F.rel[k] > 0; gl = nd.gaussian_filter1d(np.where(F.cv[k] == F.d['melko'], g.GLM, g.GLB), 6, mode='wrap'); tr = 1 - np.abs(2 * ((u / S * F.NZub + .5 * ((k // g.POL) % 2)) % 1) - 1); f = u / S; h = H[k]; est = pol & (h > niz + 1e-9) if n else pol
        top = np.where(pol, h, (-gl + .13) * (1 - tr)) if k >= g.KD else np.zeros(len(P)); y = 1110 - (k + .5) * g.LH * K; pered = P[:, 1] < 0
        for q in np.flatnonzero(pered)[::2]: x = X0 + P[q, 0] * K; D.rectangle([x - 1, y - 1, x + 1, y], fill=(196, 104, 62) if pol[q] and F.cv[k][q] == 'g' else (120, 122, 128) if pol[q] else CV.get(F.cv[k][q], (230, 230, 230)))
        if pr is not None and k > g.KD:
            P0, S0, f0 = pr; q = np.c_[np.interp(f, f0, P0[:, 0], period=1), np.interp(f, f0, P0[:, 1], period=1)]; a = h + ((P - q) * N).sum(1) - nd.maximum_filter1d(np.interp(f, f0, S0, period=1), 3, mode='wrap'); e = np.flatnonzero(est & ~(np.roll(est, 1) & np.roll(est, -1)) & pered); vs += len(e); bad += [(X0 + P[i, 0] * K, y) for i in e if a[i] > .45]
        pr = (P, top, f)
    for x, y in bad: D.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(230, 0, 20))
    D.text((X0 - 390, 12), im, font=f_(30), fill='black'); D.text((X0 - 390, 52), 'висящих концов нитей: %d' % len(bad), font=f_(24), fill=(200, 0, 20)); print(im, len(bad), 'из', vs)
O.save(A[2])
