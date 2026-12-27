"""Посадка простого кольца: python3 posadka1.py"""
import gen_styazhka as K, gen_kolco1 as Q, numpy as np
A = K.sloi(Q.kolco, Q.HK); ha = lambda i: Q.H0 + (i + .5) * .3
def nar(g):
    r = np.zeros(720)
    for p in K.chasti(g): e = p.exterior; q = np.array([e.interpolate(d).coords[0] for d in np.arange(0, e.length, .25)]); np.maximum.at(r, (np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 * 2).astype(int) % 720, np.hypot(*q.T))
    return r
N = [nar(g) for g in A]; P = {(k, round((h - .15) / .3)): v for (k, h), v in K.PR.items()}
def hud(k, dh=0., f=lambda h: 1):
    w = (99, 0, 0)
    for i, r in enumerate(N):
        s = P.get((k, round((ha(i) + dh - .15) / .3)))
        if s is None or not f(ha(i)): continue
        d = s - r; d[r == 0] = 99; j = int(d.argmin()); w = min(w, (round(float(d[j]), 2), round(ha(i) + dh, 1), j / 2))
    return w
print('на месте: низ', hud('niz'), 'верх', hud('ver')); print('обод идёт вверх через низ', [hud('niz', d, lambda h: h < -33) for d in (-3, -6, -9, -12)]); print('лапки вдоль низа', min(hud('niz', d, lambda h: h > -33) for d in np.arange(-15, 0, .6)))
print('лапку отжать в верх на', -min(hud('ver', d) for d in np.arange(-9, 0, .6))[0])
for d in (.3, 1.5): print('выше на', d, hud('niz', d))
for b in (-33.15, -36.15, -39.15):
    i = min(range(len(A)), key=lambda q: abs(ha(q) - b)); s = P['niz', round((b + .15) / .3)]; o = N[i] - s; print('ярус', b, 'под ступенькой: среднее %.2f, наиб %.2f, по кругу %.0f %%' % (np.clip(o, 0, 9).mean(), o.max(), 100 * (o > .1).mean()))
print('кусков в слое', sorted({len(K.chasti(g)) for g in A}), 'сдвиг лапки наружу за слой', max(round(float((N[i + 1] - N[i])[N[i] > 0].max()), 2) for i in range(len(N) - 1) if ha(i) > -30))
E, w, t, L, d = 2000., 11.5, Q.TR, 32., 2.3; F = 3 * E * w * t ** 3 / 12 / L ** 3 * d; print('лапка %.1f Н; надеть %.1f кг, сорвать %.1f кг; изгиб %.2f %%' % (F, .6 * F * np.tan(np.arctan(.75) + .29), .6 * F * np.tan(np.arctan(1.03) + .29), 150 * t * d / L ** 2))
