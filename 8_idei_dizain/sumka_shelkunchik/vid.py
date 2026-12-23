"""Эскиз панелей лёжа (бусины вверх, слой 0,2) по узору с видео, 4 цвета: телесный, синий и розовый -> золото.
Бусина 5,3 мм, шаг сетки 7,5 мм: соседние касаются, как в оригинале. python3 vid.py uzor_video.json kadr.png out.png"""
import json, sys, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
G = json.load(open(sys.argv[1])); S = 6; P = 3.75; D = 5.3; W, H, Y0 = 122, 208, 19
COL = {'R': (205, 22, 32), 'W': (238, 238, 234), 'K': (26, 27, 30), 'G': (205, 160, 60)}; IX = 'RWKG'; C4 = np.array([COL[q] for q in IX], float)
def panel(rows, bant):
    h = np.zeros((H * S, W * S)); c = np.full(h.shape, 2); yy, xx = np.mgrid[:H * S, :W * S] / S; base = np.zeros(h.shape, bool); pts = []
    for i, row in enumerate(rows):
        for j, q in enumerate(row):
            if q != '.': pts.append((W / 2 + (j - 14) * P, Y0 + i * P, IX.index(q if q in IX else 'G'), 1., 0.))
    if bant:                                       # бант: три петли и узел, лежит поверх шапки на золотом пятне
        cx, cy = W / 2 - 6 * P, Y0 + 4.5 * P
        for a in (-128, -62, 176):
            a = np.radians(a)
            for t in np.linspace(0, 2 * np.pi, 13)[:-1]:
                u, v = 1.5 + 8 * (1 - np.cos(t)), 5 * np.sin(t); pts.append((cx + u * np.cos(a) - v * np.sin(a), cy + u * np.sin(a) + v * np.cos(a), 3, .7, 2.4))
        pts.append((cx, cy, 3, .95, 2.6))
    for x, y, q, k, up in pts:
        a, b = int(y * S), int(x * S); s = np.s_[max(0, a - 26):a + 26, max(0, b - 26):b + 26]; rr = np.hypot(xx[s] - x, yy[s] - y) / (D / 2 * k)
        base[s] |= rr < 1.18; z = 1.2 + up + np.ceil(3.1 * k * np.sqrt(np.clip(1 - rr ** 2, 0, 1)) / .2) * .2
        m = (rr < 1) & (z > h[s]); h[s] = np.where(m, z, h[s]); c[s] = np.where(m, q, c[s])
    base = ndimage.binary_closing(base, iterations=7); h = np.where(base, np.maximum(h, 1.2), 0)
    gy, gx = np.gradient(ndimage.gaussian_filter(h, .8) * S); n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-.45, -.6, .75]); L /= np.linalg.norm(L); hv = L + [0, 0, 1]; hv /= np.linalg.norm(hv)
    im = C4[c] * (.3 + .8 * np.clip(n @ L, 0, 1))[..., None] + 120 * (np.clip(n @ hv, 0, 1) ** 40)[..., None]; im[~base] = (96, 104, 118)
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))
A, B = panel(G['pered'], True), panel(G['zad'], False); K = Image.open(sys.argv[2]).convert('RGB'); K = K.resize((round(K.width * A.height / K.height), A.height), Image.LANCZOS)
o = Image.new('RGB', (K.width + A.width + B.width, A.height)); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26); x = 0
for im, t in ((K, 'видео (оригинал)'), (A, 'наш перед, 4 цвета'), (B, 'наша спинка, 4 цвета')):
    o.paste(im, (x, 0)); d.text((x + 12, 8), t, font=f, fill='white', stroke_width=3, stroke_fill='black'); x += im.width
o.save(sys.argv[3]); print(o.size, 'панель %.0f x %.0f мм' % (28 * P + D, 49 * P + D))
