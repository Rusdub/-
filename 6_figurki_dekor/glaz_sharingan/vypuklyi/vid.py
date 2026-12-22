"""Выпуклый глаз: чёрные веки, белый белок, красная радужка в чашке Ø11, сверху прозрачный PETG куполом. Вид расчётом лучей
с преломлением (n=1,57) и ступеньками слоёв 0,12. Купол: заливка чашки + спираль сопла по форме купола (наклон не круче 30°)."""
import math, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = 20; H = .12; X, Y = np.meshgrid(np.arange(-20, 20, 1 / S), np.arange(-12, 12, 1 / S)); r = np.hypot(X, Y)
R = 5.5; ZF, ZR, CAP = 1.6, 2.8, 1.45; RS = (R * R + CAP * CAP) / 2 / CAP; ZC = ZR + CAP - RS      # чашка: дно, край, купол
A = 14.; t = np.clip(np.abs(X) / A, 0, 1); sk = Y - .1 * X; hu = 6.7 * (1 - t ** 2.0) ** .9; hd = 6.3 * (1 - t ** 2.2) ** .9
IN = (np.abs(X) < A) & (sk < hu) & (sk > -hd); IN |= r < R + .35
do = ndimage.distance_transform_edt(~IN) / S
Z = np.where(IN, np.where(r < R, ZF, ZR - .006 * (r - R) ** 2), np.where(do < 1.4, 3.2, 3.2 - .28 * (do - 1.4) ** 1.5)); Z = np.maximum(Z, 0)
Z = np.where(r < R, Z, ndimage.gaussian_filter(np.ceil(Z / H) * H, 1.4)); Z = np.where((r >= R) & (r < R + .3), ZR, Z)
C = np.where(IN, 2, 1); C[r < R + .05] = 0; C[(r < 1.25) | ((r > 2.95) & (r < 3.3)) | (r > 5.05) & (r < R + .35)] = 1
for i in range(3):
    a = math.radians(120 * i + 90)
    for q in np.linspace(0, 1, 50):
        b = a + math.radians(6 + 50 * q); Q = 3.12 + (.35 + .75 * math.sin(q * 1.5)) * q ** .5; C[np.hypot(X - Q * math.cos(b), Y - Q * math.sin(b)) < .82 * (1 - q) ** .8 + .14] = 1
COL = np.array([(222, 22, 28), (20, 20, 23), (240, 240, 234)], float); gy, gx = np.gradient(Z, 1 / S); N = np.stack([-gx, -gy, np.ones_like(Z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
L = np.array([-.35, .6, .72]); L /= np.linalg.norm(L)
def look(a, W=460, HH=300, sc=13., M=2):
    ax, ay = map(math.radians, a); V = np.array([math.sin(ax) * math.cos(ay), math.sin(ay), math.cos(ax) * math.cos(ay)]); u = np.cross([0, 1., 0], V); u /= np.linalg.norm(u); v = np.cross(V, u); h = L + V; h /= np.linalg.norm(h)
    s, q = np.meshgrid((np.arange(W * M) - W * M / 2) / sc / M, (HH * M / 2 - np.arange(HH * M)) / sc / M); P = s[..., None] * u + q[..., None] * v + np.array([0, 0, 2.]); P = P + V * ((4.6 - P[..., 2]) / V[2])[..., None]
    D = np.tile(-V, s.shape + (1,)); add = np.zeros(s.shape); dim = np.ones(s.shape)
    c = np.array([0, 0, ZC]); O = P - c; b = O @ -V; dd = b * b - ((O ** 2).sum(-1) - RS * RS); T = -b - np.sqrt(np.maximum(dd, 0)); I = P - V * T[..., None]
    dome = (dd > 0) & (I[..., 2] > ZR) & (np.hypot(I[..., 0], I[..., 1]) < R)
    n = (I - c) / RS; ci = n @ V; e = 1 / 1.57; k = 1 - e * e * (1 - ci * ci); Dr = -e * V + (e * ci - np.sqrt(np.maximum(k, 0)))[..., None] * n
    P[dome] = I[dome]; D[dome] = Dr[dome]; add[dome] = (230 * np.clip(n @ h, 0, 1) ** 90 + 60 * (1 - np.clip(ci, 0, 1)) ** 3)[dome]; dim[dome] = .88
    img = np.tile(np.array([92., 98, 108]), s.shape + (1,)); live = np.ones(s.shape, bool)
    for _ in range(330):
        i = np.round((P[..., 0] + 20) * S).astype(int); j = np.round((P[..., 1] + 12) * S).astype(int); ok = live & (i >= 0) & (j >= 0) & (i < X.shape[1]) & (j < X.shape[0]); hit = np.zeros_like(live); hit[ok] = Z[j[ok], i[ok]] >= P[..., 2][ok]; hit &= Z[np.clip(j, 0, 479), np.clip(i, 0, 799)] > .05
        if hit.any():
            J, K = j[hit], i[hit]; m = N[J, K].copy(); m[dome[hit]] = (0, 0, 1); cc = C[J, K]; img[hit] = COL[cc] * ((.5 + .5 * np.clip(m @ L, 0, 1)) * dim[hit])[:, None] + (add[hit] + 30 * np.clip(m @ h, 0, 1) ** 25 * (~dome[hit]))[:, None]; live &= ~hit
        P = P + D * .03
    return img.reshape(HH, M, W, M, 3).mean((1, 3)).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    A_ = [(-45, 0), (0, 0), (45, 0), (0, -50)]
    with Pool(4) as p: I = p.map(look, A_)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20); o = Image.fromarray(np.vstack([np.hstack(I[:2]), np.hstack(I[2:])])); d = ImageDraw.Draw(o)
    for k, s in enumerate(('слева 45°', 'прямо', 'справа 45°', 'снизу 50°')): d.text((460 * (k % 2) + 10, 300 * (k // 2) + 8), s, font=f, fill='white')
    o.save('vid.png'); a = R; print('купол: высота %.2f, крутизна у края %.0f°, объём чашка %.0f + купол %.0f мм3' % (CAP, math.degrees(math.asin(R / RS)), math.pi * a * a * (ZR - ZF), math.pi * CAP / 6 * (3 * a * a + CAP * CAP)))
