"""Расчёт вида ДО печати: лучи с преломлением через прозрачную оболочку со ступеньками слоёв (n=1,57).
Варианты: 1 идея владельца как напечатается; 2 она же, снаружи покрыта лаком; 3 пирамида без оболочки; 4 оболочка вплотную, без пустоты."""
import math, sys, numpy as np
from multiprocessing import Pool
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely import affinity, contains_xy
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
H = .2; G = .01; NR, NZ = 1520, 1300; n = 1.57
def tomoe():
    rr = 7.3; P = [Point(rr, 0).buffer(1.95, 32)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = rr + 0.9 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 12))
    return unary_union(P)
PAT = unary_union([Point(0, 0).buffer(2.9), Point(0, 0).buffer(7.65).difference(Point(0, 0).buffer(6.95))] + [affinity.rotate(tomoe(), 120 * i + 90, origin=(0, 0)) for i in range(3)])
g_ = np.arange(-15, 15, .05); PX, PY = np.meshgrid(g_, g_); PM = contains_xy(PAT, PX, PY) | (np.hypot(PX, PY) > 12.2)
# наружный профиль: у низа 60°, к верху 40° (круче не надо: каждое кольцо лежит на предыдущем)
rr = np.arange(14, 0, -.01); sl = np.where(rr > 9, 60 - 20 * (14 - rr) / 5, np.where(rr > 3.8, 40, 40 * rr / 3.8)); zz = 1.0 + np.cumsum(np.tan(np.radians(sl)) * .01); ZT = zz[-1]
zo = lambda r: np.interp(r, rr[::-1], zz[::-1]); ro = lambda z: np.interp(z, zz, rr)
ZP = float(zo(3.0)) - .5; TH = .9
def zp(r, tight=False):
    if tight: return np.maximum(1, zo(np.minimum(14, np.maximum(r, 3.0) + TH + .0)) - .1)
    return np.where(r < 3, ZP, 1.2 + (ZP - 1.2) * np.clip((12.2 - r) / 9.2, 0, 1) ** 1.5)
def fields(v):
    r = (np.arange(NR) + .5) * G; z = (np.arange(NZ) + .5) * G; R, Z = np.meshgrid(r, z, indexing='ij'); L = np.floor(Z / H); zc = (L + .5) * H; e = np.sqrt(np.maximum(0, .01 - (Z - zc) ** 2)) - .1
    P = R < np.array([np.interp(q, zp(r, v == 4)[::-1], r[::-1]) if q > 1.2 else 14 for q in ((np.arange(NZ) + .5) * G // H + .5) * H])[None] ; P &= Z < (ZT if v == 4 else ZP); P |= Z < 1.0
    O = R < ro(zc) + e; I = R > ro(zc) - TH - e; S = O & (I | (Z > ZP)) & (Z > 1) & (Z < ZT) & ~P
    if v == 4: S = O & ~P & (Z > 1)
    if v == 3: S[:] = False
    f = S.astype(np.float32)
    if v == 2:                                                 # лак снаружи заливает ступеньки: наружная граница гладкая, внутренняя — как напечатано
        O2 = Z < zo(R) + .12; f = (O2 & (I | (Z > ZP)) & (Z > 1) & ~P).astype(np.float32)
    f = np.maximum(f, P); f = ndimage.gaussian_filter(np.r_[f[::-1], f], 1.6)[NR:]; return P, f, np.gradient(f, axis=0), np.gradient(f, axis=1)
def look(a_):
    v, ang = a_; P, S, SR, SZ = fields(v); M = 520; a = math.radians(ang); V = np.array([math.sin(a), 0, math.cos(a)]); u = np.array([math.cos(a), 0, -math.sin(a)]); w = np.array([0, 1., 0]); q = np.linspace(-15.5, 15.5, M); X, Y = np.meshgrid(q, -q)
    p = (X[..., None] * u + Y[..., None] * w + V * 26 + np.array([0, 0, 4.])).reshape(-1, 3); d = np.tile(-V, (len(p), 1)); col = np.full((len(p), 3), 62.); live = np.arange(len(p)); ins = np.zeros(len(p), bool); lost = 0; st = .02; touched = np.zeros(len(p), bool)
    p = p + d * 8
    for k in range(3000):
        p[live] += d[live] * st; r = np.hypot(p[live, 0], p[live, 1]); i = np.minimum((r / G).astype(int), NR - 1); j = (p[live, 2] / G).astype(int); ok = (r < 15.1) & (j >= 0); out = ~ok | ((j >= NZ) & (d[live, 2] > 0)); jj = np.clip(j, 0, NZ - 1); top = j >= NZ
        hit = P[i, jj] & ok & ~top
        if hit.any():
            h = live[hit]; x, y, z = p[h].T; m = PM[np.clip(((y + 15) / .05).astype(int), 0, 599), np.clip(((x + 15) / .05).astype(int), 0, 599)]; c = np.where(m[:, None], (22, 22, 25), (200, 18, 28)).astype(float); col[h] = c * (.72 + .28 * np.clip(z / ZP, 0, 1))[:, None]
        far = out & ((r > 21) | (j < -50) | (j > 2600) | touched[live]); 
        if far.any(): h = live[far]; t = touched[h]; col[h[t]] = (120, 122, 128)
        now = (S[i, jj] > .5) & ok & ~top; ch = (now != ins[live]) & ~hit & ~far
        if ch.any():
            h = live[ch]; touched[h] = True; ii, jq = i[ch], jj[ch]; rh = np.maximum(np.hypot(p[h, 0], p[h, 1]), 1e-6); gr, gz = SR[ii, jq], SZ[ii, jq]; N = np.stack([gr * p[h, 0] / rh, gr * p[h, 1] / rh, gz], -1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            D = d[h]; N = np.where((np.sum(N * D, 1) > 0)[:, None], -N, N); e = np.where(now[ch], 1 / n, n); ci = -np.sum(N * D, 1); s2 = e * e * (1 - ci * ci); tir = s2 > 1; T = e[:, None] * D + (e * ci - np.sqrt(np.maximum(0, 1 - s2)))[:, None] * N; T[tir] = (D + 2 * ci[:, None] * N)[tir]; d[h] = T / np.linalg.norm(T, axis=1, keepdims=True); ins[h] = np.where(tir, ins[h], now[ch])
        live = live[~(hit | far)]
        if not len(live): break
    return ndimage.zoom(ndimage.gaussian_filter(col.reshape(M, M, 3), (1.0, 1.0, 0)), (.75, .75, 1), order=1)
if __name__ == '__main__':
    print('высота глаза %.1f мм, вершина пирамиды %.1f, пустота у томоэ %.1f мм' % (ZT, ZP, float(zo(7.3 + .0)) - TH * .8 - float(zp(np.array([7.3]))[0])))
    J = [(v, a) for v in (1, 2, 3, 4) for a in (-45, 0, 45)]
    with Pool(4) as pool: I = pool.map(look, J, 1)
    im = Image.fromarray(np.vstack([np.hstack(I[k * 3:k * 3 + 3]) for k in range(4)]).clip(0, 255).astype(np.uint8)); D = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    for k, t in enumerate(('1. Твоя идея, как напечатается', '2. Она же, снаружи покрыта лаком', '3. Пирамида без оболочки', '4. Прозрачный вплотную, без пустоты')): D.text((8, k * 390 + 6), t, font=f, fill='white')
    for c, t in enumerate(('слева 45°', 'прямо', 'справа 45°')): D.text((c * 390 + 290, 366), t, font=f, fill='white')
    im.save('raschet.png')
