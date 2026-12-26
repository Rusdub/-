"""Входит ли стопа владельца (25,5 см с большим пальцем, ширина 10 см, с носком) в полость: python3 posadka.py папка_полей. Зазор до стенок и потолка, мм."""
import sys, numpy as np
from scipy import ndimage as nd
F = np.maximum(np.load(sys.argv[1] + '/F.npy'), np.load(sys.argv[1] + '/S.npy')); o = dict(np.load(sys.argv[1] + '/os.npz')); x, y, z = o['x'], o['y'], o['z']; st = x[1] - x[0]; b = F > 0; s = 2; bb = b[::s, ::s, ::s]; O = nd.distance_transform_edt(~bb) * st * s; I = nd.distance_transform_edt(bb) * st * s; D = np.where(bb, -I, O); xs, ys, zs = x[::s], y[::s], z[::s]
# от кончика пальцев: полуширина и высота над стелькой; дальше 115 мм стопа открыта сверху
T = np.array([(2, 14, 15), (8, 25, 22), (20, 38, 27), (40, 46, 33), (60, 49.5, 42), (75, 50, 49), (90, 48, 57), (105, 44, 65), (114, 42, 69), (150, 36, 80), (200, 32, 80), (235, 30, 80), (248, 22, 80), (253, 12, 80)], float)
def pol(yy, xx=0.):
    i, j = np.argmin(abs(x - xx)), np.argmin(abs(y - yy)); c = np.nonzero(b[i, j] & (z < 56))[0]; return z[c[-1]] + st / 2 if len(c) else 0
def cen(yy, zz):
    j, k = np.argmin(abs(y - yy)), np.argmin(abs(z - zz)); e = ~b[:, j, k]; i = np.argmin(abs(x)); a = c = i
    while a > 0 and e[a]: a -= 1
    while c < len(x) - 1 and e[c]: c += 1
    return (x[a] + x[c]) / 2, x[c] - x[a]
for yt in (126., 124.):
    R = []; C = []; N = []
    for d in range(2, 115, 4):
        yy = yt - d; w, h = np.interp(d, T[:, 0], T[:, 1]), np.interp(d, T[:, 0], T[:, 2]); f = pol(yy); c, W = cen(yy, f + 14); a = np.linspace(-np.pi / 2, np.pi / 2, 81); px = w * np.sin(a); nn = np.interp(d, [40, 80, 114], [2.3, 2.1, 1.75]); hm = np.interp(d, [20, 60, 114], [.5, .38, .3]) * h; pz = hm + (h - hm) * (1 - np.abs(px / w) ** nn) ** (1 / nn)      # шире всего стопа внизу, к подъёму сужается
        pz = np.where(px < 0, pz, pz * (1 - .22 * np.clip(px / w, 0, 1) ** 2))                    # снаружи (мизинец) стопа ниже; x > 0 — наружная сторона
        P = np.c_[(px + c - xs[0]) / (st * s), np.full(81, (yy - ys[0]) / (st * s)), (pz + f - zs[0]) / (st * s)].T; g = nd.map_coordinates(D, P, order=1, mode='nearest'); i = int(g.argmin()); R.append((d, round(float(g[i]), 1), round(float(px[i])), round(float(pz[i])), round(W))); C.append('%d:%.0f' % (d, g[40])); N.append('%d:%.0f/%.0f' % (d, g[:30].min(), g[51:].min()))
    B = []
    for d in range(118, 254, 12):
        yy = yt - d; w = np.interp(d, T[:, 0], T[:, 1]); f = pol(yy); c, W = cen(yy, f + 15); B.append('%d:%.0f' % (d, W / 2 - w))
    print('кончик пальцев y %.0f, до пятки %.0f мм; теснее всего %s (отступ от пальцев, зазор, вбок, высота, ширина внутри)' % (yt, yt - 255 + 130.5, min(R, key=lambda r: r[1]))); print('   сверху посередине', ' '.join(C)); print('   бока внутр/наруж', ' '.join(N)); print('   сзади по бокам', ' '.join(B))
