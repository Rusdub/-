"""Входит ли стопа 25,5 см в носке: зазор до стенок и свода, проём входа, уклон свода. python3 posadka.py"""
import numpy as np, forma as f
from shapely.geometry import LineString
# от кончика пальцев: полуширина и высота над стелькой (мм, с носком); дальше 112 мм — середина стопы и пятка до края входа
T = np.array([(2, 18, 17), (8, 30, 24), (20, 41, 27), (40, 48, 33), (60, 50, 42), (75, 50, 49), (90, 48, 57), (105, 44, 65), (112, 42, 68)], float)
P2 = np.array([(130, 38, 29.5, 26.5), (150, 36, 30.5, 28.5), (175, 34, 32, 32), (200, 34, 33, 33), (225, 33.5, 31.5, 30), (240, 28, 26, 25), (250, 17, 17, 16)], float)      # полуширина у пола, на высоте 45 и 54 мм (средние пропорции)
T[:, 1] *= f.SH; P2[:, 1] *= f.shk(127.5 - P2[:, 0]); P2[:, 2:] *= (1 + (f.SH - 1) * .5)          # широкая стопа (NOSOK): размеры здесь — в мм формы, настоящие = × K
def sech(d, w, h):
    """Сечение стопы: у пальцев почти прямоугольное, к подъёму сводится к гребню (обхват подъёма получается около 245 мм)."""
    b = np.clip((d - 40) / 55., 0, 1); zw = h / 2 * (1 - b) + 16 * b; a, c = 2.4 * (1 - b) + 1.6 * b, (1 - b) / 2.4 + .8 * b; t = np.linspace(0, 1, 40); X = w * (1 - t ** a) ** c; Z = zw + (h - zw) * t; return np.r_[-X, X[::-1]], np.r_[Z, Z[::-1]]
def obhvat(d): w, h = np.interp(d, T[:, 0], T[:, 1]), np.interp(d, T[:, 0], T[:, 2]); x, z = sech(d, w, h); q = np.c_[np.r_[x, w * .82, -w * .82, x[0]], np.r_[z, 0, 0, z[0]]]; return float(np.hypot(*np.diff(q, axis=0).T).sum())
def mid(y): g = LineString([(-90, y), (90, y)]).intersection(f.SDC.P).bounds; return (g[0] + g[2]) / 2
def zazor(yt, k=1.):
    R = []
    for d in range(2, 116, 2):
        w, h = np.interp(d, T[:, 0], T[:, 1]) * k, np.interp(d, T[:, 0], T[:, 2]); x, z = sech(d, w, h); y = np.full_like(x, yt - d); zz = z + f.zin(yt - d); on = f.qedge(y, zz) > 0; g = -f.inner(x + mid(yt - d), y, zz)
        if on.any(): g = np.where(on, g, 99); i = int(g.argmin()); R.append((d, float(g[i]), x[i], z[i], float(-f.inner(np.array([mid(yt - d)]), np.array([yt - d]), np.array([h + f.zin(yt - d)]))[0])))
    for d, a, b, e in P2:
        for w, t in ((a, 18), (b, 45), (e, 54)):
            for s in (1, -1): x = mid(yt - d) + s * w; g = float(-f.inner(np.array([x]), np.array([yt - d]), np.array([t + f.zin(yt - d)]))[0]); R.append((d, g, s * w, t, 99))
    return R
if __name__ == '__main__':
    for yt in (129., 127.5, 126.):
        R = zazor(yt); a = min(R, key=lambda r: r[1]); print('до носка %.0f мм, до задника %.0f мм: самое узкое место %.1f мм — %d мм от кончика пальцев (вбок %.0f, высота %.0f); над пальцами %.0f, над подъёмом %.0f' % (138 - yt, 129 + yt - 255, a[1], a[0], a[2], a[3], next(r[4] for r in R if r[0] == 20), next(r[4] for r in R if r[0] == 108)))
    print('обхват модели стопы: у пальцев (60 мм) %.0f, подъём (105 мм) %.0f мм' % (obhvat(60), obhvat(105))); P = f.KRAI.P; print('вход: длина %.0f, ширина %.0f, по краю %.0f мм' % (np.ptp(P[:, 1]), np.ptp(P[:, 0]), f.KRAI.L))
    y = np.arange(-4, 130, 1.); s = -np.gradient(f.zc(y), y); print('уклон свода по гребню: самый пологий %.2f (на 1 мм назад поднимается на %.2f мм) у y=%.0f' % (s.min(), s.min(), y[s.argmin()]))
    # уклон по всей внутренней поверхности свода: нормаль к вертикали
    X, Y = np.meshgrid(np.arange(-55, 55, 1.), np.arange(4, 136, 1.)); D = f.SDC(X, Y)[0]; best = []
    for z in np.arange(30, 92, .5):
        v = f.inner(X, Y, z, D); m = np.abs(v) < .4
        if m.any(): e = .2; gx, gy, gz = [(f.inner(X[m] + a * e, Y[m] + b * e, z + c * e) - f.inner(X[m] - a * e, Y[m] - b * e, z - c * e)) / (2 * e) for a, b, c in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]; k = np.hypot(gx, gy) / np.maximum(gz, 1e-6); i = int(k.argmin()); best.append((float(k[i]), z, X[m][i], Y[m][i]))
    b = min(best); print('самое пологое место свода: %.2f у x=%.0f y=%.0f z=%.0f; сдвиг нити при слое 0,15 — %.2f мм' % (b[0], b[2], b[3], b[1], .15 / b[0])); print('по высотам:', ' '.join('%d:%.2f' % (z, k) for k, z, _, _ in best[::8]))
