"""Объём четырёх ламп нитями по слоям (пока вид, не печать): python3 obem.py папка [какие=0,1,2,3] [путей=20]
Низ 250 мм: круглое основание, фигура, золотой стаканчик под патрон. Абажур Ø250×180 отдельно, надевается на стаканчик."""
import sys, os, math, numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y']; EL = HERE + '/../../6_figurki_dekor/elka_niti'; sys.path[:0] = [HERE, EL + '/podstavki', EL]
import risunki as r, podstavki as p
PI2 = 2 * math.pi; LH = .4; ZO, ZF, ZN = 25., 230., 250.; M = (ZF - ZO) / 700.                      # верх основания, фигуры, стаканчика; мм в единице картинки
YV, YN = 95., 795.; RSH, HSH, ZSH = 124.4, 180., 245.                                             # абажур: радиус, высота, низ
XC = [222, 263, 277, 266]; N_ = [2.5, 2.7, 2.5, 4.5]                                               # середина; угловатость сечения
GL = [[56, 60, 72, 82, 86, 84, 78, 70, 62, 50, 40], [60, 66, 74, 80, 88, 84, 78, 72, 66, 60, 44], [54, 70, 78, 74, 68, 66, 70, 74, 70, 50, 42], [54, 62, 66, 68, 68, 66, 64, 62, 60, 50, 46]]     # толщина по высоте, мм (по файлу владельца)
CV = {k: 'l4_' + k for k in 'grbwkz'}
for k, c in dict(g=(.50, .30, .07), r=(.42, .022, .018), b=(.022, .075, .33), w=(.80, .76, .66), k=(.025, .024, .027), z=(.012, .17, .09), s=(.27, .33, .30), n=(.030, .055, .17)).items(): p.MAT['l4_' + k] = (*c, .0, .28, .45) if len(next(iter(p.MAT.values()))) == 6 else p.MAT[next(iter(p.MAT))][:0]
def mat(): return {k: i for i, k in enumerate(p.MAT)}
def kontur(xa, xb, D, n, sh=.9):
    """Сечение: сплюснутый овал, точки через sh мм."""
    a = (xb - xa) / 2; t = np.linspace(0, PI2, 1600); c, s = np.cos(t), np.sin(t); P = np.c_[(xa + xb) / 2 + a * np.sign(c) * np.abs(c) ** (2 / n), D / 2 * np.sign(s) * np.abs(s) ** (2 / n)]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], max(24, int(L[-1] / sh)) + 1); return np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]
def figura(i):
    m, R, C, lab = r.karta(i); K = r.K; IDX = mat(); lut = np.full(128, IDX['l4_w']); [lut.__setitem__(ord(k), IDX['l4_' + k]) for k in 'grbwkz']; Cn = lut[np.array(C).view(np.uint32).reshape(C.shape).clip(0, 127)]
    ds = nd.distance_transform_edt(R) / K * M; vs = np.minimum(1.35, np.sqrt(np.maximum(0, 1.8 * ds))) * R                       # шнур валиком, выпуклый на 1,3 мм
    dc = nd.distance_transform_edt(~R & m) / K * M; ug = (lab * 2.399) % math.pi; Y, X = np.mgrid[:m.shape[0], :m.shape[1]] / K * M; gl = .32 * np.sin(PI2 / 1.9 * (X * np.cos(ug) + Y * np.sin(ug))) * (~R) * np.clip(dc / 1.2, 0, 1) + np.minimum(dc, 6) * .13 * (~R); rel = nd.gaussian_filter(vs + gl, 1.1); o = []
    for z in np.arange(ZO + LH / 2, ZF, LH):
        u = (z - ZO) / (ZF - ZO); y = YN - u * (YV - YN) * -1; row = int(min(m.shape[0] - 1, y * K)); w = m[row]
        if not w.any(): continue
        e = np.flatnonzero(np.diff(np.r_[0, w.astype(int), 0])); D = np.interp(u, np.linspace(0, 1, 11), GL[i])
        for a, b in zip(e[::2], e[1::2]):
            xa, xb = (a / K - XC[i]) * M, (b / K - XC[i]) * M
            if xb - xa < 1.5: continue
            P = kontur(xa, xb, min(D, 1.0 * (xb - xa) + 6), N_[i]); T = np.roll(P[:-1], -1, 0) - P[:-1]; n = np.c_[T[:, 1], -T[:, 0]]; n /= np.maximum(1e-6, np.hypot(*n.T))[:, None]; q = P[:-1]; ix = np.clip(((q[:, 0] - (xa + xb) / 2) * .985 + (xa + xb) / 2) / M + XC[i], 0, r.W - 1); px = np.clip((ix * K).astype(int), a + 1, b - 2); q = q + n * rel[row, px][:, None]; o.append(p.nit(q, np.roll(q, -1, 0), z, Cn[row, px], .27, LH * .56))
            up = m[int(max(0, (y - LH / M) * K))]                                 # полки там, где следующий слой уже
            for k in range(1, 5):
                q2 = P[:-1] - n * .45 * k; o.append(p.nit(q2, np.roll(q2, -1, 0), z, Cn[row, px], .27, LH * .56)) if u > .985 or not up[min(b + 2, up.size - 1) if False else a:b].all() else None
    return np.vstack(o)
def krug(R, z, m, n=0, a=0., f=0., N=720): t = np.arange(N) * PI2 / N; q = R + (a * np.sin(n * t + f) if n else 0); P = np.c_[q * np.cos(t), q * np.sin(t)]; return p.nit(P, np.roll(P, -1, 0), z, m, .27, LH * .56)
def osnovanie(m):
    o = []; Rm = 60.
    for j, z in enumerate(np.arange(LH / 2, ZO, LH)): kr = max(0., 2.2 - z, z - ZO + 2.2); R = Rm - .5 * kr; o.append(krug(R, z, m, 150, .75 * (kr < .5), math.pi * (j // 6 % 2), 1500))
    return np.vstack(o + [krug(q, ZO - LH / 2, m) for q in np.arange(16, Rm - .9, .44)])
def stakan(m='l4_g'): return np.vstack([krug(18.3 + (.8 if z > ZN - 2.4 or z < ZF + 2 else 0), z, m) for z in np.arange(ZF, ZN, LH)] + [krug(q, ZN - LH / 2, m) for q in (15.6, 16., 16.5, 17., 17.5, 18.)])
def abazhur(m):
    """Полотно: нити то снаружи, то внутри, через ряд меняются местами, как в ткани; сверху и снизу кромка."""
    o = []; n = 260; z0 = ZSH
    for j, z in enumerate(np.arange(LH / 2, HSH, LH)):
        if z < 3.2 or z > HSH - 3.2: o.append(krug(RSH + .35, z + z0, m, N=1600)); continue
        o.append(krug(RSH, z + z0, m, n, .42, math.pi * (j // 4 % 2), 2600)); o.append(krug(RSH - .5, z + z0, m, n, .42, math.pi * (j // 4 % 2 + 1), 2600))
    o += [krug(q, HSH + z0 - LH / 2, m, N=1600) for q in np.arange(RSH - 1.8, RSH + .4, .44)]; return np.vstack(o)
p.MAT['l4_f'] = (.13, .035, .30, .05, .30, .45); p.MAT['l4_p'] = (.62, .17, .30, .05, .30, .45); p.MAT['l4_s'] = (.27, .30, .30, .03, .4, .35)
OS = ['l4_w', 'l4_w', 'l4_w', 'l4_g']; AB = ['l4_n', 'l4_w', 'l4_k', 'l4_s']
if __name__ == '__main__':
    from multiprocessing import Pool
    D = A[1]; NN = [int(q) for q in A[2].split(',')] if len(A) > 2 else [0, 1, 2, 3]; spp = int(A[3]) if len(A) > 3 else 20; B = []
    p.IDX.update(mat())
    for i in NN:
        f = D + '/fig%d.npy' % i; F = figura(i); np.save(f, F); d = (i - 1.5) * 285.; q = np.vstack([F, osnovanie(OS[i]), stakan(), abazhur(AB[i])]); q[:, 0] += d; q[:, 3] += d; B.append(q); print(r.IMYA[i], 'нитей', len(q), 'габарит фигуры %.0f × %.0f' % (np.ptp(F[:, 0]), np.ptp(F[:, 1])), flush=True)
    np.save(D + '/vse.npy', np.vstack(B))
