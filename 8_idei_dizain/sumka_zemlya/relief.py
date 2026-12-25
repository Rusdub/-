"""Метки цвета и рельеф по всей поверхности: массивы [слой, точка контура]. F — отход белого каркаса наружу, O — отход наружной нити (по серединам нитей).
Каркас идёт сразу за цветом и повторяет рельеф; H — дырка между лентами: там за синим нет белого, и она тёмная."""
import os, math, numpy as np
from scipy.ndimage import distance_transform_edt as edt, minimum_filter1d as mn, maximum_filter1d as mx, map_coordinates as mc
import forma as f, uzor_z as u
from uzor_z import NET, GOL, SVE, ZOK, BER, ZEM, BEL, SHN, ZAM, TEA, SER, SNE, CHE, NM, RX, RZ, DR, smotr
KANT, SVK, BERW, SHW = 6.2, 2.1, 3.8, 6.4                      # ширина канта и светлого шнура на его краю, берега (два шнура), шнура на боку
ZTR = 127.                                                    # верх боковины: прямой шнур, выше — тень под крышкой
FR, OKW, ZW, BW = .46, .5, .46, .5                            # ширина нитей: каркас, океан, суша, берег
HP, REB = 2.2, .85                                            # выпуклость лент, глубина бороздок между жгутиками
def gladko(A, X, Z): return mc(A, [np.clip(Z / DR, 0, len(RZ) - 1), np.clip((X + 100) / DR, 0, len(RX) - 1)], order=1, mode='nearest')
def soberi():
    C, N, X, Xs, De, R = f.vse(); NL, Z = f.NL, f.ZM; L = np.full((NL, f.M), GOL, np.int8); F = np.zeros((NL, f.M), np.float32); O = np.zeros_like(F); KR = np.zeros((NL, f.M), bool); H = np.zeros((NL, f.M), bool)
    Zr, Xr = np.meshgrid(RZ, RX, indexing='ij'); xs = np.interp(RZ, Z, Xs); pan = np.abs(Xr) <= xs[:, None]; kr = pan & (Zr >= f.kraj(Xr / xs[:, None]))
    dk = edt(np.pad(kr, 1))[1:-1, 1:-1] * DR                         # от края крышки внутрь
    # от края панели внутрь: настоящим расстоянием, внизу край идёт дугой
    ot = edt(np.pad(pan, ((1, 0), (1, 1))))[1:, 1:-1] * DR
    for zad in (0, 1):
        idx = np.r_[f.I2, f.IB, f.I3] if zad else np.r_[f.I4, f.IF, f.I1]; S, B = u.karta(zad); s, b = u.rastr(S), u.rastr(B); dkr = ot if zad else np.where(kr, np.minimum(ot, dk), ot); kant = pan & (dkr < KANT)
        s &= ~kant; b &= ~kant; ds = edt(~s) * DR; vn = edt(s) * DR; vb = edt(b) * DR; ber = (ds > 0) & (ds < BERW) & ~kant; oc = ~s & ~ber & ~kant; o2 = edt(oc) * DR > 1.1; oc &= edt(~o2) * DR < 1.5; ber = ~s & ~kant & ~oc      # узкая вода — сплошь светлая
        o3 = edt(~(edt(oc) * DR > 4.2)) * DR < 4.6; uz = oc & ~o3                        # узкие моря — шнурами вдоль берега, как на картинке
        l0 = np.where(s, np.where(b, BEL, ZEM), np.where(ber, BER, np.where(kant, np.where(dkr < SVK, BER, GOL), NET))).astype(np.int8)
        x, z = X[:, idx], np.repeat(Z[:, None], len(idx), 1); vp = np.abs(x) <= Xs[:, None]; xc = np.clip(x, -Xs[:, None] + .05, Xs[:, None] - .05); G = lambda A: gladko(A.astype(np.float32), xc, z)
        ab, t, q, dy = u.pletenie(x, z, *u.FAZ['b' if zad else 'f']); g = u.cvet_kletok(ab, x, z, 'b' if zad else 'f'); l = smotr(l0, xc, z); mor = l == NET; uzk = smotr(uz, xc, z) & mor; l = np.where(mor, np.where(uzk | dy, GOL, g), l); h = u.vys(t, q, dy, HP, u.AL, REB); hr = np.maximum(0, u.vys(t, q, dy, HP, u.AL, 0) - REB)      # каркас гладкий, жгутики — наружной нитью
        dS, vN, dK, vB = G(ds), G(vn), G(dkr), G(vb); m1 = l == SVE; ff = np.where(m1, np.maximum(0, h) + .3, hr); oo = np.where(m1, ff + .5, np.maximum(0, h) + .98); ze = l == ZOK; ff = np.where(ze, np.maximum(0, hr - .2), ff); oo = np.where(ze, np.maximum(oo, ff + 1.36), oo)
        kon = .55 + .75 * u.zhgut(dS - BERW + .1, 1.75); ff = np.where(uzk, kon, ff); oo = np.where(uzk, kon + .98, oo)
        be = l == BER; ka = smotr(kant, xc, z); fb = 1.05 + .95 * u.zhgut(np.clip(dS, .01, BERW - .01), BERW / 2); fb = np.where(dS >= BERW, .9, fb); ff = np.where(be, fb, ff); oo = np.where(be, fb + .5, oo)
        fk = np.where(dK < SVK, .55 + 1.15 * u.zhgut(np.clip(dK, .01, SVK - .01), SVK), .3 + .75 * u.zhgut(np.clip(dK - SVK, .01, KANT - SVK - .01), (KANT - SVK) / 2)); ff = np.where(ka, fk, ff); oo = np.where(ka, fk + np.where(l == BER, .5, .98), oo)
        # суша: у берега шнур вдоль него, дальше мелкое плетение в 4 жгутика
        ab2, t2, q2, d2 = u.pletenie(x, z, *u.FAZ['b' if zad else 'f'], .7); pl = u.vys(t2, q2, d2, 2.0, u.AL * .7, .5, ya=u.AL * .7 / 4); w = np.clip((vN - 1.7) / .5, 0, 1); suh = .1 + (1 - w) * (.3 + .75 * u.zhgut(vN, 1.6)) + w * pl; rz = np.minimum(1, .35 + vN / 1.6)
        ff = np.where(l == ZEM, 1.15, ff); oo = np.where(l == ZEM, 1.15 + .9 + suh * rz, oo)
        # белое: Сахара и юг Африки — крупное плетение, горы — строчки вдоль края
        sah = (x > 26) & (z > 20) if not zad else np.zeros_like(vp); ab3, t3, q3, d3 = u.pletenie(x, z, *u.FAZ['b' if zad else 'f'], .8); ps = u.vys(t3, q3, d3, 1.6, u.AL * .8, .6, ya=u.AL * .8 / 5); my = u._shum(x, z, 9., 3 + zad); gr = .1 + 1.0 * u.zhgut(vB + .7 * my, 1.75)
        ff = np.where(l == BEL, 1.1, ff); oo = np.where(l == BEL, 1.1 + .92 + np.where(sah, ps, gr) * np.minimum(1, .35 + vN / 1.6), oo)
        tch = (l == BEL) & sah & d3 & (vN > 2.); l = np.where(tch, GOL, l); ff = np.where(tch, .5, ff); oo = np.where(tch, 1.5, oo)      # дырки в белом плетении — тёмные точки
        tz = (l == ZEM) & d2 & (vN > 2.6); ff = np.where(tz, .45, ff); oo = np.where(tz, 1.4, oo)      # и в зелёном тоже
        for D, A in ((L, l), (F, ff), (O, oo), (H, mor & dy & ~uzk | tch | tz)): D[:, idx] = np.where(vp, A, D[:, idx])
        if not zad: KR[:, idx] = vp & (z >= f.kraj(x / Xs[:, None]))
    for sg, ic in ((1, (f.I1, f.IR, f.I2)), (-1, (f.I3, f.IL, f.I4))):      # бока: плетение, по краям и поверху зелёные шнуры, выше — тень
        idx = np.r_[ic]
        for k in range(NL):
            P = C[k, idx]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; dl = R[k] * math.pi / 2 * f.SK; Y = s - s[-1] / 2; e = np.minimum(s - dl, s[-1] - dl - s); z = Z[k]; m = e >= 0; ab, t, q, dy = u.pletenie(sg * Y, np.full(len(s), z), *u.FAZ['s']); g = np.where(dy, GOL, u.cvet_kletok(ab, Y, z, 's')); ev = ZTR - z; ten = m & (ev <= 0) & (e > 1.2); vr = (ev > 0) & (ev < SHW) & (e >= SHW * .8); sh = (e < SHW) | vr
            ud = np.clip((np.minimum(e, ev) - SHW) / 1., 0, 1); hh = np.maximum(0, u.vys(t, q, dy, HP * .85, u.AL, REB)) * ud; hg = np.maximum(0, u.vys(t, q, dy, HP * .85, u.AL, 0) - REB) * ud; d = np.where(vr, ev, e); c = np.clip(2 * d / SHW - 1, -1, 1); xd = np.where(vr, np.abs(Y), z); tw = np.abs(np.sin(math.pi * (xd / 6.4 + np.abs(c) * .5))) ** .55; bo = np.sqrt(np.clip(1 - (2 * np.abs(c) - 1) ** 2, 0, 1))      # две пряди, каждая витая: косичка «ёлочкой»
            l = np.where(sh, SHN, g); s1 = g == SVE; ff = np.where(s1, hh + .3, hg); oo = hh + np.where(s1, .8, .98); ze = g == ZOK; ff = np.where(ze, np.maximum(0, hg - .2), ff); oo = np.where(ze, np.maximum(oo, ff + 1.36), oo); f2 = np.full(len(s), .55); o2 = f2 + 1.28 + 1.25 * bo * (.35 + .65 * tw); ff, oo = np.where(sh, f2, ff), np.where(sh, o2, oo)
            tn = min(2.6, max(0., -ev) * 1.4); l = np.where(ten, CHE, l); ff = np.where(ten, -np.minimum(tn, np.maximum(0, e - 1.2)), ff); oo = np.where(ten, ff + .5, oo)
            L[k, idx] = np.where(m, l, L[k, idx]); O[k, idx] = np.where(m, oo, O[k, idx]); F[k, idx] = np.where(m, ff, F[k, idx]); H[k, idx] = np.where(m, dy & ~sh & ~ten, H[k, idx])
    return dict(C=C, N=N, X=X, Xs=Xs, De=De, R=R, L=L, F=F, O=O, KR=KR, H=H)
NN = {GOL: .98, SVE: .5, ZOK: 1.36, BER: .5, ZEM: .9, BEL: .92, SHN: 1.28, NET: .5, TEA: .98, SER: .98, SNE: .98, CHE: .5}   # самое малое от каркаса до наружной нити
def predely(D, up=.30, dn=.34, r=2):
    """Каждый слой лежит на прошлом: сдвиг наружу не больше up, внутрь не больше dn; вбок смотрим на r точек (0,45 мм)."""
    C, N, F, O, L = D['C'], D['N'], D['F'], D['O'], D['L']; mi = np.zeros(NM, np.float32); [mi.__setitem__(a, b) for a, b in NN.items()]; nizh = mi[L]
    for k in range(1, f.NL):
        d = ((C[k] - C[k - 1]) * N[k]).sum(1); T = np.c_[-N[k][:, 1], N[k][:, 0]]; ts = ((C[k] - C[k - 1]) * T).sum(1); st = .235; i = np.arange(f.M) + ts / st; g = np.arange(-4, f.M + 4)
        for A, a, b in ((F, .26, .30), (O, up, dn)):
            p = np.interp(i, g, np.r_[A[k - 1][-4:], A[k - 1], A[k - 1][:4]]); hi = mx(p, 2 * r + 1, mode='wrap') + a - d; lo = mn(p, 2 * r + 1, mode='wrap') - b - d; hi = np.maximum(lo, np.minimum(hi, np.maximum(mx(np.interp(i, g, np.r_[O[k - 1][-4:], O[k - 1], O[k - 1][:4]]), 2 * r + 1, mode='wrap') + up - d - nizh[k], np.where(D['KR'][k], 0., -9)))) if A is F else hi; A[k] = np.clip(A[k], lo, hi) if A is F else np.maximum(np.clip(A[k], lo, hi), F[k] + nizh[k])
    return D
if __name__ == '__main__':
    import time, sys; t = time.time(); D = soberi(); print('узор %.1f с' % (time.time() - t)); predely(D); print('пределы %.1f с' % (time.time() - t)); np.savez(sys.argv[1], **D)
