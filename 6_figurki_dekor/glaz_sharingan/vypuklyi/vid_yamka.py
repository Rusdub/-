"""Ямка-пирамида (зрачок на дне), залитая прозрачным вровень или куполом: виден ли «поворот глаза». Лучи с преломлением, n=1,57.
Форма, рисунок — как zhivoy/vid.py (картинка владельца)."""
import math, sys, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = 20; H = .2; X, Y = np.meshgrid(np.arange(-22, 22, 1 / S), np.arange(-15, 15, 1 / S)); r = np.hypot(X, Y); RP = 2.6; sk = Y - .1 * X
t = np.clip(np.abs(X) / 14, 0, 1); hu, hd = 7 * (1 - t ** 1.9) ** .95, 5.6 * (1 - t ** 2.1) ** .95; IN = (np.abs(X) < 14) & (sk < hu) & (sk > -hd); dist = ndimage.distance_transform_edt(IN) / S; do = ndimage.distance_transform_edt(~IN) / S
w = dist / (dist + np.maximum(r - RP, 0) + 1e-6); u = np.zeros(X.shape); u4 = None
def poisson():
    v = np.zeros((X.shape[0] // 4, X.shape[1] // 4)); m = IN[::4, ::4]
    for _ in range(6000): v = np.where(m, (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1) + .01) / 4, 0)
    return np.clip(ndimage.zoom(v / v.max(), 4, order=1), 0, 1)
C = np.where(IN, 0, 1); C[(r < RP) | ((r > 5.55) & (r < 6.15)) | (r > 10.6)] = 1
for i in range(3):
    a = math.radians(120 * i + 90); C[np.hypot(X - 5.85 * math.cos(a), Y - 5.85 * math.sin(a)) < 1.5] = 1
    for q in np.linspace(0, 1, 50):
        b = a + math.radians(6 + 46 * q); R = 5.85 + (.7 + 1.3 * math.sin(q * 1.5)) * q ** .5; C[np.hypot(X - R * math.cos(b), Y - R * math.sin(b)) < 1.45 * (1 - q) ** .8 + .22] = 1
C[~IN] = 1; C[(((X + 2.5) / 1.35) ** 2 + ((Y - 2.35) / .85) ** 2 < 1) & IN] = 2; C[(np.hypot(X - 1.7, Y + 1.7) < .55) & IN] = 2
COL = np.array([(222, 22, 28), (20, 20, 23), (246, 246, 242)], float); L = np.array([-.35, .6, .72]); L /= np.linalg.norm(L)
U = poisson()
def norm(Z): gy, gx = np.gradient(Z, 1 / S); N = np.stack([-gx, -gy, np.ones_like(Z)], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)
MAP = None
def look(J, W=460, HH=290, sc=13., M=2):
    D_, cap, ax = J; ZF = 1.2; C = MAP[1].astype(int) if MAP is not None else globals()['C']; ZE = ZF + D_; IN = globals()['IN'];
    if MAP is not None: IN = MAP[2] > 0; ZE = MAP[3][0, 0]
    zin = np.ceil((ZF + D_ * (1 - w) ** 1.15) / H - 1e-6) * H
    Z = np.where(IN, zin, np.maximum(0, ndimage.gaussian_filter(np.where(do < 1.2, ZE + .2, ZE + .2 - .1 * np.maximum(do - 1.2, 0) ** 1.6), 2)))
    if MAP is not None: Z = MAP[0]
    T = np.where(IN & (cap >= 0), ZE + max(cap, 0) * U, -9); NT = norm(np.where(IN, ZE + max(cap, 0) * ndimage.gaussian_filter(U, 3), ZE)); N = norm(ndimage.gaussian_filter(Z, 1.5))
    a = math.radians(ax); V = np.array([math.sin(a), 0, math.cos(a)]); uu = np.array([math.cos(a), 0, -math.sin(a)]); h = L + V; h /= np.linalg.norm(h)
    s, q = np.meshgrid((np.arange(W * M) - W * M / 2) / sc / M, (HH * M / 2 - np.arange(HH * M)) / sc / M); P = (s[..., None] * uu + q[..., None] * np.array([0, 1., 0]) + np.array([0, 0, ZE])); P = (P + V * ((ZE + 2 - P[..., 2]) / V[2])[..., None]).reshape(-1, 3); D = np.tile(-V, (len(P), 1)); img = np.tile(np.array([92., 98, 108]), (len(P), 1)); add = np.zeros(len(P)); ins = np.zeros(len(P), bool); live = np.arange(len(P))
    for _ in range(700):
        p = P[live]; i = np.clip(np.round((p[:, 0] + 22) * S).astype(int), 0, X.shape[1] - 1); j = np.clip(np.round((p[:, 1] + 15) * S).astype(int), 0, X.shape[0] - 1)
        e = ~ins[live] & (p[:, 2] < T[j, i]) & (p[:, 2] > T[j, i] - .3)
        if e.any():
            k = live[e]; n = NT[j[e], i[e]]; d = D[k]; ci = -(n * d).sum(1); m = 1 / 1.57; D[k] = m * d + (m * ci - np.sqrt(1 - m * m * (1 - ci * ci)))[:, None] * n; ins[k] = True; add[k] = 200 * np.clip(n @ h, 0, 1) ** 120 + 50 * (1 - np.clip(ci, 0, 1)) ** 3
        hit = p[:, 2] <= Z[j, i]
        if hit.any():
            k = live[hit]; J_, I_ = j[hit], i[hit]; ok = Z[J_, I_] > .05; n = N[J_, I_]; c = COL[C[J_, I_]] * ((.5 + .5 * np.clip(n @ L, 0, 1)) * np.where(ins[k], .9, 1))[:, None] + (add[k] + 25 * np.clip(n @ h, 0, 1) ** 25)[:, None]; img[k[ok]] = c[ok]
        live = live[~hit & (p[:, 2] > 0)]
        if not len(live): break
        P[live] += D[live] * .025
    return img.reshape(HH, M, W, M, 3).mean((1, 3)).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    if len(sys.argv) > 2: MAP = np.load(sys.argv[2])
    R_ = [('по G-code, до заливки', 5., -1), ('по G-code, залито', 5., 0)] if MAP is not None else [('без заливки, глубина 3,6', 3.6, -1), ('залит вровень, 3,6', 3.6, 0), ('залит куполом, 3,6', 3.6, 1.5), ('залит вровень, 5', 5., 0)]
    with Pool(4) as p: I = p.map(look, [(d, c, a) for _, d, c in R_ for a in (-45, 0, 45)], 1)
    o = Image.fromarray(np.vstack([np.hstack(I[k:k + 3]) for k in range(0, len(I), 3)])); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
    for k, s in enumerate(R_): d.text((8, 290 * k + 6), s[0] + ': слева 45° / прямо / справа 45°', font=f, fill='white')
    o.save(sys.argv[1])
