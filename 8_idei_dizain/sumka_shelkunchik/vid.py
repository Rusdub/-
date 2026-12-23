"""Вид панелей сумки «Щелкунчик» лёжа (бусины вверх, слой 0,2). Узор снят с 3mf владельца, случайные бусины убраны.
Цвета: 0 красный, 1 белый, 2 чёрный, 3 золото. python3 vid.py uzor.json out.png"""
import json, sys, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
G = json.load(open(sys.argv[1])); S = 6; COL = np.array([(205, 22, 32), (238, 238, 234), (26, 27, 30), (205, 160, 60)], float)
PX, PZ = 3.752, 3.4375
def panel(P, bant=False):
    W, H = 124, 188; h = np.zeros((H * S, W * S)); c = np.full(h.shape, 2)
    yy, xx = np.mgrid[:H * S, :W * S] / S; pts = []
    for r, row in enumerate(P):
        for i, q in enumerate(row):
            if q != '.': pts.append((W / 2 + (i - 16) * PX, 9 + r * PZ, int(q), 1.))
    if bant:                                   # бант: 5 петель из мелких бусин 3,2 мм, лежит на шапке
        cx, cy = 36, 27
        for a in (-150, -95, -40, 25, 165):
            a = np.radians(a); n = 15
            for t in np.linspace(0, 2 * np.pi, n, endpoint=False):
                u, v = 8.5 * (1 - np.cos(t)), 4.6 * np.sin(t); pts.append((cx + u * np.cos(a) - v * np.sin(a), cy + u * np.sin(a) + v * np.cos(a), 3, .66))
        pts.append((cx, cy, 3, 1.2))
    base = np.zeros(h.shape, bool)
    for x, y, q, k in pts:
        a, b = int(y * S), int(x * S); s = np.s_[max(0, a - 26):a + 26, max(0, b - 26):b + 26]
        d = ((xx[s] - x) / 2.5 / k) ** 2 + ((yy[s] - y) / 2.4 / k) ** 2
        base[s] |= (np.abs(xx[s] - x) < 3 * k) & (np.abs(yy[s] - y) < 2.9 * k)
        z = 1.2 + (1.6 if k != 1 else 0) + np.ceil(2.9 * k * np.sqrt(np.clip(1 - d, 0, 1)) / .2) * .2
        m = (d < 1) & (z > h[s]); h[s] = np.where(m, z, h[s]); c[s] = np.where(m, q, c[s])
    base = ndimage.binary_closing(base, iterations=6); h = np.where(base, np.maximum(h, 1.2), 0)
    hs = ndimage.gaussian_filter(h, .7); gy, gx = np.gradient(hs * S)
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-.45, -.6, .75]); L /= np.linalg.norm(L); d = np.clip(n @ L, 0, 1); hv = L + [0, 0, 1]; hv /= np.linalg.norm(hv); sp = np.clip(n @ hv, 0, 1) ** 40
    im = COL[c] * (.3 + .8 * d)[..., None] + 120 * sp[..., None]; im[~base] = (96, 104, 118); return im.clip(0, 255).astype(np.uint8), len(pts)
A, na = panel(G['pered'], True); B, nb = panel(G['zad']); print('бусин', na, nb)
im = Image.fromarray(np.hstack([A, B])); d = ImageDraw.Draw(im)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
d.text((10, 6), 'перед', font=f, fill='white'); d.text((A.shape[1] + 10, 6), 'спинка', font=f, fill='white'); im.save(sys.argv[2])
