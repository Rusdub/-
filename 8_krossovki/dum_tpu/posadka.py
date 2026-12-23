"""Входит ли стопа: зазор от стопы с носком (EU40, 25,5 см) до стенок и потолка. python3 posadka.py"""
import numpy as np, forma as f
# расстояние от кончика пальцев, полуширина, высота над стелькой (с носком)
T = np.array([(2, 18, 17), (8, 30, 24), (20, 41, 27), (40, 48, 33), (60, 50, 42), (75, 50, 49), (90, 48, 57), (105, 44, 65), (112, 42, 68)], float)
def surf(d, n=2.4):
    w, h = np.interp(d, T[:, 0], T[:, 1]), np.interp(d, T[:, 0], T[:, 2]); x = w * np.sin(np.linspace(0, np.pi / 2, 40)); return x, h / 2 * (1 + (1 - (x / w) ** n) ** (1 / n)), w, h
def zazor(ytip):
    R = []
    for d in range(2, 113, 2):
        x, z, w, h = surf(d); y = np.full_like(x, ytip - d); D = f.SDC(x, y)[0]; zi = float(f.zin(ytip - d)); zz = z + zi; g = -f.prof(D, zz - f.zsh(y)); cap = f.zsh(y) + (np.maximum(f.SDC(np.zeros_like(y), y)[0], f.FL + 1) - f.FL) * f.CT; g = np.minimum(g, cap - zz); op = (y > f.yop(zz)); g = np.where(op, g, 99); i = int(g.argmin())
        if g[i] < 90: R.append((d, float(g[i]), x[i], z[i], w, h))
    return R
if __name__ == '__main__':
    for yt in (133.5, 131.5, 129.5, 127.5):
        R = zazor(yt); print('пальцы не достают до носка %.0f мм, пятка до бортика %.0f мм; зазор мин %.1f мм на %d мм от кончика (x %.0f, высота %.0f)' % ((139.5 - yt, 131 + yt - 255) + min(R, key=lambda r: r[1])[1::-1] + min(R, key=lambda r: r[1])[2:4]), '|', ' '.join('%d:%.1f' % r[:2] for r in R[::5]))
