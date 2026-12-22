"""Глаз как на шлёпках-образце: разрез-веко + глаз под ним. Верх: гладкая линза (смола/стекло, n=1,5) на плоском рисунке.
Низ: открытая ямка (только печать). Расчёт лучей, не фото."""
import math, os, numpy as np
from multiprocessing import Pool
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely import affinity, contains_xy
from PIL import Image, ImageDraw, ImageFont
R, HD, n = 11.0, 6.5, 1.5; RS = (R * R + HD * HD) / (2 * HD); ZC = HD - RS
def tomoe():
    P = [Point(7.3, 0).buffer(1.95, 32)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = 8.2 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 12))
    return unary_union(P)
PAT = affinity.scale(unary_union([Point(0, 0).buffer(3.1), Point(0, 0).buffer(7.6).difference(Point(0, 0).buffer(7.0))] + [affinity.rotate(tomoe(), 120 * i + 90, origin=(0, 0)) for i in range(3)]), .86, .86, origin=(0, 0))
g = np.arange(-13, 13, .025); GX, GY = np.meshgrid(g, g); PM = contains_xy(PAT, GX, GY) | (np.hypot(GX, GY) > 10.6)
tex = lambda x, y: PM[np.clip(((y + 13) / .025).astype(int), 0, len(g) - 1), np.clip(((x + 13) / .025).astype(int), 0, len(g) - 1)]
W, T, B = 9.6, 5.6, 4.6                                             # разрез: полудлина, вверх, вниз; уголки острые, чуть наклонён
def slit(x, y):
    a = math.radians(-14); X = x * math.cos(a) - y * math.sin(a); Y = x * math.sin(a) + y * math.cos(a); t = np.clip(1 - (np.abs(X) / W) ** 1.7, 0, 1); return (np.abs(X) < W) & (Y < T * t) & (Y > -B * t)
def sph(O, D, r):
    oc = O - np.array([0, 0, ZC]); b = oc @ D; q = b * b - (oc ** 2).sum(-1) + r * r; return O + (-b - np.sqrt(np.maximum(q, 0)))[..., None] * D, q > 0
def env(D):
    """блики: окно и мягкий свет сверху"""
    x, y, z = D[..., 0], D[..., 1], D[..., 2]; w = (z > .2) & (np.abs(x / np.maximum(z, .2) + .75) < .22) & (np.abs(y / np.maximum(z, .2) - .85) < .32); return 26 * np.clip(y + .3, 0, 1) + 215 * w
def look(a_):
    kind, ang, M = a_; m2 = M * 2; a = math.radians(ang); V = np.array([math.sin(a), 0, math.cos(a)]); D = -V; u = np.array([math.cos(a), 0, -math.sin(a)]); q = np.linspace(-14, 14, m2); X, Y = np.meshgrid(q, -q); O = X[..., None] * u + Y[..., None] * np.array([0, 1., 0]) + V * 40 + np.array([0, 0, 4.])
    lo = RS + 1.6; P, ok = sph(O, D, lo); Lt = np.array([-.35, .6, .72]); N = (P - np.array([0, 0, ZC])) / lo; flat = ~ok | (P[..., 2] < 1.2); Pf = O + ((1.2 - O[..., 2]) / D[2])[..., None] * D; P = np.where(flat[..., None], Pf, P); N = np.where(flat[..., None], np.array([0, 0, 1.]), N)
    rng = np.random.default_rng(4); gr = rng.normal(0, 1.2, (m2, m2)); img = (34 + 40 * np.clip(N @ Lt, 0, 1) ** 2 + gr)[..., None] * np.array([.95, 1., 1.06]); hole = slit(P[..., 0], P[..., 1]) & ~flat
    Q, ok2 = sph(O, D, RS + .15); inn = hole & ok2 & slit(Q[..., 0], Q[..., 1]); img[hole] = (15, 15, 17)
    if kind == 0:
        S, _ = sph(O, D, RS); Nn = (S - np.array([0, 0, ZC])) / RS; ci = -(Nn @ D); r = 1 / n; Tt = r * D + (r * ci - np.sqrt(np.maximum(1 - r * r * (1 - ci ** 2), 0)))[..., None] * Nn; s = -S[..., 2] / Tt[..., 2]; H = S + s[..., None] * Tt
        m = tex(H[..., 0], H[..., 1]); c = np.where(m[..., None], (16, 13, 15), (214, 14, 24)).astype(float); c *= (.72 + .28 * np.clip(1 - np.hypot(H[..., 0] - 3, H[..., 1] + 3) / 12, 0, 1))[..., None]; F = .04 + .96 * (1 - ci) ** 5; Rf = D + 2 * ci[..., None] * Nn; c = c * (1 - F[..., None]) + (env(Rf) * np.where(env(Rf) > 100, 1, .5))[..., None]; img[inn] = c[inn]
    else:
        p = Q.copy(); live = inn.copy(); off = 1.0
        for k in range(500):
            p = p + D * .05; r = np.hypot(p[..., 0], p[..., 1]); wall = -off + HD * 0 - 7.0 * np.clip((10.6 - r) / 7.9, 0, 1) + 1.0; h = live & (p[..., 2] < wall)
            if h.any(): m = tex(p[h][:, 0], p[h][:, 1]); rr = np.maximum(r[h], .01); sl = np.where(rr > 2.7, .886, 0); nn = np.stack([-sl * p[h][:, 0] / rr, -sl * p[h][:, 1] / rr, np.ones(len(rr))], -1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); sh = (.34 + .06 * p[h][:, 2] + .42 * np.clip(nn @ Lt, 0, 1)) * (.93 + .07 * np.cos(2 * np.pi * p[h][:, 2] / .2)); img[h] = np.where(m[:, None], (24, 24, 27), (205, 20, 30)) * np.clip(sh, .1, 1.1)[:, None]; live &= ~h
    return img.reshape(M, 2, M, 2, 3).mean((1, 3)).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    A = [-45, -22, 0, 22, 45]; fr = [round(45 * math.sin(2 * math.pi * k / 48), 1) for k in range(48)]; uq = sorted(set(fr)); J = [(k, a, 300) for k in (0, 1) for a in A] + [(k, a, 360) for k in (0, 1) for a in uq]
    with Pool(4) as p: I = p.map(look, J, 2)
    im = Image.fromarray(np.vstack([np.hstack(I[:5]), np.hstack(I[5:10])])); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    for r, t in enumerate(('1. Гладкая линза поверх рисунка (как на фото)', '2. Ямка, только печать')): d.text((8, r * 300 + 6), t, font=f, fill='white')
    for k, t in enumerate(('слева 45°', 'слева 22°', 'прямо', 'справа 22°', 'справа 45°')): d.text((k * 300 + 200, 578), t, font=f, fill='white')
    im.save('vid.png'); FR = {(k, a): I[10 + i] for i, (k, a) in enumerate((k, a) for k in (0, 1) for a in uq)}; dd = '/tmp/claude-0/s/129253375569/scratchpad/veko'; os.makedirs(dd, exist_ok=True)
    for i, a in enumerate(fr): Image.fromarray(np.hstack([FR[(0, a)], FR[(1, a)]])).save(dd + '/%03d.png' % i)
    os.system("ffmpeg -v error -y -framerate 18 -stream_loop 2 -i " + dd + "/%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 povorot.mp4")
