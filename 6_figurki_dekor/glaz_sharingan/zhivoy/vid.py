"""«Живой» глаз только печатью: вогнутая чаша в разрезе-веке, рисунок на чаше, белый блик. Вид расчётом лучей, с настоящими ступеньками слоёв 0,12 мм."""
import math, os, sys, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = 20; X0, Y0 = 23.0, 16.0; g = lambda a: np.arange(-a, a, 1 / S); X, Y = np.meshgrid(g(X0), g(Y0)); H = .12
A_, HU, HD = 14.0, 7.0, 5.6; ZF, ZE, ZL = 1.2, 7.0, 7.8           # разрез; дно, край чаши, верх века
sk = Y - .10 * X                                              # лёгкий злой наклон
def lid(x): t = np.clip(np.abs(x + 0.) / A_, 0, 1); return HU * (1 - t ** 1.9) ** .95, HD * (1 - t ** 2.1) ** .95
hu, hd = lid(X); q = np.where(np.abs(X) < A_, np.where(sk > 0, sk / np.maximum(hu, 1e-3), -sk / np.maximum(hd, 1e-3)), 9.)
IN = q < 1; dist = ndimage.distance_transform_edt(IN) / S; dout = ndimage.distance_transform_edt(~IN) / S
r = np.hypot(X, Y); RP = 2.6
w = dist / (dist + np.maximum(r - RP, 0) + 1e-6)               # 1 — у зрачка, 0 — у края разреза
zin = ZF + (ZE - ZF) * (1 - w) ** 1.15
_k = 1.5 * S; _m = ndimage.gaussian_filter(IN.astype(float), _k) + 1e-6; _s = ndimage.gaussian_filter(np.where(IN, zin, 0), _k) / _m; _b = np.clip(dist / 1.6, 0, 1); zin = _s * _b + zin * (1 - _b)      # чаша без складок
zo = np.where(dout < 1.1, ZL - .25 * (dout - .55) ** 2, ZL - .55 * (dout - 1.1) - .085 * (dout - 1.1) ** 2); zz = np.where(IN, zin, zo); zz = np.where(zz < 0, 0, zz)
Z = ndimage.gaussian_filter(np.ceil(zz / H) * H, 1.6)
# рисунок: 0 красный 1 чёрный 2 белый
C = np.where(IN, 0, 1); C[(r < RP) | ((r > 5.55) & (r < 6.15)) | (r > 10.6)] = 1
for i in range(3):
    a = math.radians(120 * i + 90); 
    for t in np.linspace(0, 1, 50):
        b = a + math.radians(6 + 46 * t); R = 5.85 + (.7 + 1.3 * math.sin(t * 1.5)) * (t > 0) * t ** .5; C[np.hypot(X - R * math.cos(b), Y - R * math.sin(b)) < 1.45 * (1 - t) ** .8 + .22] = 1
    C[np.hypot(X - 5.85 * math.cos(a), Y - 5.85 * math.sin(a)) < 1.5] = 1
C[~IN] = 1; bl = ((X + 2.5) / 1.35) ** 2 + ((Y - 2.35) / .85) ** 2 < 1; C[bl & IN] = 2; C[(np.hypot(X - 1.7, Y + 1.7) < .5) & IN] = 2
COL = np.array([(222, 22, 28), (20, 20, 23), (246, 246, 242)], float); gy, gx = np.gradient(Z, 1 / S); NN = np.stack([-gx, -gy, np.ones_like(Z)], -1); NN /= np.linalg.norm(NN, axis=-1, keepdims=True)
OC = np.clip((ndimage.gaussian_filter(Z, 40) - Z) / 6, 0, .55)
def look(a, W=460, HH=300, sc=11.0, M=2):
    ax, ay = map(math.radians, a); V = np.array([math.sin(ax) * math.cos(ay), math.sin(ay), math.cos(ax) * math.cos(ay)]); u = np.cross([0, 1., 0], V); u /= np.linalg.norm(u); v = np.cross(V, u)
    s, t = np.meshgrid((np.arange(W * M) - W * M / 2) / sc / M, (HH * M / 2 - np.arange(HH * M)) / sc / M); P = s[..., None] * u + t[..., None] * v + V * 30 + np.array([0, 0, 4.])
    img = np.tile(np.array([92., 98, 108]), (HH * M, W * M, 1)); live = np.ones(s.shape, bool); P = P + V * ((8.2 - P[..., 2]) / V[2])[..., None]
    for k in range(300):
        p = P - V * (k * .04); i = np.round((p[..., 0] + X0) * S).astype(int); j = np.round((p[..., 1] + Y0) * S).astype(int); ok = live & (i >= 0) & (j >= 0) & (i < X.shape[1]) & (j < X.shape[0]); hit = np.zeros_like(live); hit[ok] = Z[j[ok], i[ok]] >= p[..., 2][ok]; hit &= p[..., 2] > .05
        if hit.any():
            J, I = j[hit], i[hit]; n = NN[J, I]; L = np.array([-.35, .6, .72]); h = L + V; h /= np.linalg.norm(h); d = .52 + .5 * np.clip(n @ L, 0, 1); d *= 1 - OC[J, I] * .45; img[hit] = COL[C[J, I]] * d[:, None] + 42 * (np.clip(n @ h, 0, 1) ** 30)[:, None]; live &= ~hit
    return img.reshape(HH, M, W, M, 3).mean((1, 3)).clip(0, 255).astype(np.uint8)
def shift(a):                                                # где зрачок между углами разреза, % полуширины
    c = math.cos(math.radians(a)); return (ZE - ZF) * math.sin(math.radians(a)) / (A_ * c) * 100
if __name__ == '__main__':
    A = [(-45, 0), (-22, 0), (0, 0), (22, 0), (45, 0), (0, 28)]; K = 36; fr = [(42 * math.sin(2 * math.pi * k / K), 14 * math.sin(4 * math.pi * k / K)) for k in range(K)]
    with Pool(4) as p: I = p.map(look, A + fr)
    o = Image.fromarray(np.vstack([np.hstack(I[:3]), np.hstack(I[3:6])])); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    for k, s in enumerate(('слева 45°', 'слева 22°', 'прямо', 'справа 22°', 'справа 45°', 'сверху')): d.text((460 * (k % 3) + 10, 300 * (k // 3) + 8), s, font=f, fill='white')
    o.save('vid.png'); D = '/tmp/claude-0/s/129253375569/scratchpad/zhiv'; os.makedirs(D, exist_ok=True)
    for k in range(K): Image.fromarray(np.hstack([I[6 + k], I[6 + k][:, ::1]])).save(D + '/%03d.png' % k)
    os.system('ffmpeg -v error -y -framerate 16 -stream_loop 3 -i %s/%%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 povorot.mp4' % D)
    print('сдвиг зрачка, %% полуширины глаза: 22° %.0f, 45° %.0f; крутизна стенок до %.0f°' % (shift(22), shift(45), math.degrees(math.atan(np.percentile(np.hypot(gx, gy)[IN & (dist > .3)], 98)))))
