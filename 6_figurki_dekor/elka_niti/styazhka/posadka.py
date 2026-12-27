"""Посадка стяжки: наезд и зазор частей с ёлкой по снятому с G-code краю. python3 posadka.py"""
import gen_styazhka as K, numpy as np, math
from shapely import affinity
from shapely.geometry import Point
A, B, C = [K.sloi(f, H) for f, c, H in K.D]; ha = lambda i: K.HA + (i + .5) * .3; hb = lambda i: K.HB + (i + .5) * .3
def nar(g):
    "наружный край по углу"
    r = np.zeros(720)
    for p in K.chasti(g):
        e = p.exterior; q = np.array([e.interpolate(d).coords[0] for d in np.arange(0, e.length, .25)]); np.maximum.at(r, (np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 * 2).astype(int) % 720, np.hypot(*q.T))
    return r
NA, NB = [nar(g) for g in A], [nar(g) for g in B]
def hud(N, h0, k, dh=0., da=0):
    w = (99, 0, 0)
    for i, r in enumerate(N):
        h = h0(i) + dh; L = [x for x in K.PR if x[0] == k and abs(x[1] - h) < .16]
        if not L: continue
        d = K.PR[L[0]] - np.roll(r, da); d[r == 0] = 99; j = int(d.argmin()); w = min(w, (round(float(d[j]), 2), round(h, 1), j / 2))
    return w
print('корона на месте: верх', hud(NA, ha, 'ver'), 'низ', hud(NA, ha, 'niz'))
print('корона опускается в низ (без верха), хуже всего', min(hud(NA, ha, 'niz', d) for d in np.arange(0, 32, .6)))
print('корона входит в верх, отжать лепесток на', -min(hud(NA, ha, 'ver', d) for d in np.arange(-9, 0, .6))[0])
print('опора на месте', hud(NB, hb, 'niz')); print('опора идёт вверх', min(hud(NB, hb, 'niz', d) for d in np.arange(-8, 0, .6)))
for d in (.3, .6, .9, 3.3, 3.6): print('  опора выше на %.1f: наезд на ступеньку' % d, hud(NB, hb, 'niz', d))
r = NB[23]; s = K.PR[('niz', min((x[1] for x in K.PR if x[0] == 'niz'), key=lambda q: abs(q + 32.85)))]; print('полка под ступенькой: перекрытие среднее %.2f, наибольшее %.2f мм, по кругу занято %.0f %%' % (np.clip(r - s, 0, 9).mean(), (r - s).max(), 100 * (r > s).mean()))
n = [K.kryuk(h)[1] for h in (3.0, 5.7)]; print('крюк над поясом: заход', round(n[1] - 57.9, 2))
P = {round(hb(i), 2): g for i, g in enumerate(B)}
for d in (0, 3): print('корона/опора сдвиг', d, 'наезд по слоям', sorted(((round(g.intersection(P[min(P, key=lambda t: abs(t + d - ha(i)))]).area, 2), round(ha(i), 1)) for i, g in enumerate(A) if ha(i) < 5 + d), reverse=True)[:4])
print('винт/гайка наименьший зазор', min(round(C[i + 27].distance(A[j].boundary), 2) if A[j].intersection(C[i + 27]).area < .01 else -1 for j, i in ((j, None) for j in range(0)) ) if 0 else [round(max(K.rezba(z, 0).difference(K.rezba(z, K.ZV)).area for z in (1, 2, 3, 4)), 3)])
print('кусков в слое', max(len(K.chasti(g)) for g in A), max(len(K.chasti(g)) for g in B), 'низ короны', len(K.chasti(A[2])), 'низ опоры', len(K.chasti(B[2])))
