"""Метки цвета и рельеф по всей поверхности: массивы [слой, точка контура]. F — отход белого каркаса наружу, O — отход наружной нити (по серединам нитей)."""
import os, math, numpy as np
from scipy.ndimage import distance_transform_edt as edt, minimum_filter1d as mn, maximum_filter1d as mx, gaussian_filter, median_filter
import forma as f, uzor_z as u
from uzor_z import NET, GOL, SVE, ZOK, BER, ZEM, BEL, SHN, RX, RZ, DR, smotr
KANT, BERW, SHW = 4.6, 2.7, 5.6                               # ширина канта, берегового шнура, шнура на боку
FR, OKW, ZW, BW = .46, .5, .46, .5                            # ширина нитей: каркас, океан, суша, берег
HP = 2.0                                                      # выпуклость лент
def soberi():
    C, N, X, Xs, De, R = f.vse(); NL, Z = f.NL, f.ZM; L = np.full((NL, f.M), GOL, np.int8); F = np.zeros((NL, f.M), np.float32); O = np.zeros_like(F); KR = np.zeros((NL, f.M), bool)
    Zr, Xr = np.meshgrid(RZ, RX, indexing='ij'); xs = np.interp(RZ, Z, Xs); pan = np.abs(Xr) <= xs[:, None]; kr = pan & (Zr >= f.kraj(Xr / xs[:, None]))
    dk = edt(np.pad(kr, 1))[1:-1, 1:-1] * DR                         # от края крышки внутрь
    ot = xs[:, None] - np.abs(Xr)                                 # от края панели
    for zad in (0, 1):
        idx = np.r_[f.I4, f.IF, f.I1] if not zad else np.r_[f.I3, f.IB[::1], f.I2]
        if zad: idx = np.r_[f.I2, f.IB, f.I3]
        S, B = u.karta(zad); s, b = u.rastr(S), u.rastr(B); kant = pan & ((ot < KANT) | (Zr < KANT - .3)) if zad else pan & ((ot < KANT) | (Zr < KANT - .3) | (kr & (dk < KANT)))
        s &= ~kant; b &= ~kant; ds = edt(~s) * DR; vn = edt(s) * DR; ber = (ds > 0) & (ds < BERW) & ~kant; oc = ~s & ~ber & ~kant; o2 = edt(oc) * DR > 1.25; oc &= edt(~o2) * DR < 1.6; ber = ~s & ~kant & ~oc      # узкая вода — сплошь светлая
        do = edt(~oc) * DR                                         # от берегового шнура до океана
        x0, z0 = u.FAZ['b' if zad else 'f']; ab, t, q, dy = u.pletenie(Xr, Zr, x0, z0); G = u.cvet_kletok(ab, Xr, Zr, 'b' if zad else 'f')
        l = np.where(s, np.where(b, BEL, ZEM), np.where(ber | kant, BER, G)).astype(np.int8)
        h = u.vys(t, q, dy, HP, u.AL)
        FF = np.zeros_like(h); OO = .98 + h; OO = np.where(l == SVE, .55 + 1.12 * h, OO)
        qb = np.clip(ds, 0, BERW); Fb = 1.75 * np.sqrt(np.clip(1 - ((qb - .9) / 1.78) ** 2, .03, 1)); Fb = np.where(ber & (ds >= BERW), .42, Fb)
        FF = np.where(ber, Fb, FF); OO = np.where(ber, Fb + .5, OO)
        dkk = np.where(kr & ~(ot < dk) if not zad else np.zeros_like(kr), np.minimum(dk, ot), np.minimum(ot, np.where(Zr < KANT, 99, 99))); dkk = np.minimum(np.where(kr, dk, 99) if not zad else 99, ot); r = np.clip(dkk / KANT, 0, 1); Fk = np.where(kant, 1.25 * np.clip(1 - (2 * r - 1) ** 4, 0, 1) ** .5 + .12, 0)
        FF = np.where(kant, Fk, FF); OO = np.where(kant, Fk + .5, OO)
        ab2, t2, q2, dy2 = u.pletenie(Xr, Zr, x0, z0, .5); ab3, t3, q3, dy3 = u.pletenie(Xr, Zr, x0, z0, .72); rz = np.minimum(1, vn / 1.6)
        OO = np.where(l == ZEM, 1.15 + 3 * ZW - .1 + (.62 * u.vys(t2, q2, dy2, 1., u.AL * .5, 0) - .12) * rz, OO); FF = np.where(l == ZEM, 1.15, FF)
        myat = u._shum(Xr, Zr, 7., 3 + zad); sah = ((Xr > 30) & (Zr > 78)) if not zad else np.zeros_like(s); OO = np.where(l == BEL, 1.6 + 2 * ZW + np.where(sah, .5 * u.vys(t3, q3, dy3, 1., u.AL * .72, 0), .42 * np.abs(myat)) * rz, OO); FF = np.where(l == BEL, 1.6, FF)
        for k in range(NL):
            z = np.full(len(idx), Z[k]); xi = X[k, idx]; vp = np.abs(xi) <= Xs[k]
            for D, A in ((L, l), (F, FF), (O, OO)): D[k, idx] = np.where(vp, smotr(A, np.clip(xi, -Xs[k] + .05, Xs[k] - .05), z), D[k, idx])
            if not zad: KR[k, idx] = vp & (Z[k] >= f.kraj(xi / Xs[k]))
    for sg, ic in ((1, (f.I1, f.IR, f.I2)), (-1, (f.I3, f.IL, f.I4))):      # бока: плетение, по краям зелёные шнуры
        idx = np.r_[ic]; Y = np.zeros((NL, len(idx)))
        for k in range(NL):
            P = C[k, idx]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; dl = R[k] * math.pi / 2 * f.SK; Y[k] = s - s[-1] / 2; e = np.minimum(s - dl, s[-1] - dl - s); z = Z[k]; m = e >= 0; ab, t, q, dy = u.pletenie(sg * Y[k], np.full(len(s), z), *u.FAZ['s']); g = u.cvet_kletok(ab, Y[k], z, 's'); h = u.vys(t, q, dy, HP * .8, u.AL) * np.clip((e - SHW) / 1., 0, 1); sh = e < SHW
            c = np.clip(2 * e / SHW - 1, -1, 1); tw = np.abs(np.sin(math.pi * (z / 6.2 + c * .42 * np.where(s < s[-1] / 2, 1, -1)))) ** .6
            l = np.where(sh, SHN, g); oo = np.where(sh, .3 + 3 * ZW - .1 + 1.15 * np.sqrt(np.clip(1 - c * c, 0, 1)) * (.45 + .55 * tw), .98 + h); ff = np.where(sh, .3, 0.)
            L[k, idx] = np.where(m, l, L[k, idx]); O[k, idx] = np.where(m, oo, O[k, idx]); F[k, idx] = np.where(m, ff, F[k, idx])
    return dict(C=C, N=N, X=X, Xs=Xs, De=De, R=R, L=L, F=F, O=O, KR=KR)
NN = {GOL: .98, SVE: .5, ZOK: .98, BER: .5, ZEM: 1.36, BEL: .92, SHN: 1.36, NET: .5}   # самое малое от каркаса до наружной нити
def predely(D, up=.30, dn=.34, r=2):
    """Каждый слой лежит на прошлом: сдвиг наружу не больше up, внутрь не больше dn; вбок смотрим на r точек (0,45 мм)."""
    C, N, F, O, L = D['C'], D['N'], D['F'], D['O'], D['L']; mi = np.zeros(9, np.float32); [mi.__setitem__(a, b) for a, b in NN.items()]; nizh = mi[L]
    for k in range(1, f.NL):
        d = ((C[k] - C[k - 1]) * N[k]).sum(1); T = np.c_[-N[k][:, 1], N[k][:, 0]]; ts = ((C[k] - C[k - 1]) * T).sum(1); st = .235; i = np.arange(f.M) + ts / st; g = np.arange(-4, f.M + 4)
        for A, a, b in ((F, .26, .30), (O, up, dn)):
            p = np.interp(i, g, np.r_[A[k - 1][-4:], A[k - 1], A[k - 1][:4]]); hi = mx(p, 2 * r + 1, mode='wrap') + a - d; lo = mn(p, 2 * r + 1, mode='wrap') - b - d; hi = np.maximum(lo, np.minimum(hi, np.maximum(mx(np.interp(i, g, np.r_[O[k - 1][-4:], O[k - 1], O[k - 1][:4]]), 2 * r + 1, mode='wrap') + up - d - nizh[k], np.where(D['KR'][k], 0., -9)))) if A is F else hi; A[k] = np.clip(A[k], lo, hi) if A is F else np.maximum(np.clip(A[k], lo, hi), F[k] + nizh[k])
    return D
if __name__ == '__main__':
    import time, sys; t = time.time(); D = soberi(); print('узор %.1f с' % (time.time() - t)); predely(D); print('пределы %.1f с' % (time.time() - t)); np.savez(sys.argv[1], **D)
