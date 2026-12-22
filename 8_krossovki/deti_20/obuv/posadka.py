"""Входит ли нога: 20 см, у пальцев 8 см, дальше сужается. Запас до верха изнутри, мм (минус — тесно)."""
import numpy as np, gen_obuv as g, forma as f
s = np.linspace(0, 95, 1901); K = g.K; T = [(2, 14, 13.3), (6, 24, 18), (16, 34, 20), (31, 40, 24), (47, 40, 31), (59, 38, 38), (71, 35, 44.7), (82, 33, 51)]
for DZ in (g.DZ,):
    r = []
    for d, w, h in T:
        y = 98.5 - d; p = f.surf(s / K, np.full(len(s), y / K)) * K; x = p[:, 0]; z = p[:, 2] - DZ - g.TT - g.ZS; best = 99
        for a in np.linspace(0, np.pi / 2, 40):
            fx, fz = w * np.cos(a) ** .8, h * np.sin(a) ** .8
            if fz < 12.5 and fx > 0: continue               # ниже — борт подошвы
            m = np.argmin(np.hypot(x - fx, z - fz)); D = np.hypot(x[m] - fx, z[m] - fz); best = min(best, D if np.interp(fx, x[:1500], z[:1500]) >= fz else -D)
        r.append((d, round(float(best), 1)))
    print('верх опущен на', DZ, r)
