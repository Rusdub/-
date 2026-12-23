"""Верх сумки по её же файлам печати: с опорой (как на столе), без опоры (вход), с крышкой из второго файла. SUMKA=255 python3 vhod_vid.py → v1.bin v2.bin v3.bin для luch"""
import sys, math, numpy as np, shapely
sys.path.insert(0, '/home/user/-/8_idei_dizain/sumka_shelkunchik')
from obsh import *
FA = math.pi * .875 ** 2; YE = XY(0, 1.52)[1]
def niti(fn):
    P = []; x = y = z = 0.; T = 3; lay = -1
    for l in open(HERE + '/razmer_255/' + fn, errors='ignore'):
        c0 = l[0]
        if c0 == 'T' and l[1:2].isdigit(): T = int(l[1]); continue
        if l.startswith(';LAYER:'): lay = int(l[7:]); continue
        if l[:2] not in ('G0', 'G1'): continue
        nx, ny, e = x, y, 0.
        for w in l.split(';')[0].split()[1:]:
            c = w[0]
            if c == 'X': nx = float(w[1:])
            elif c == 'Y': ny = float(w[1:])
            elif c == 'Z': z = float(w[1:])
            elif c == 'E': e = float(w[1:])
        if lay >= 0 and e > 0:
            d = math.hypot(nx - x, ny - y)
            if d > .02: P.append((x, y, nx, ny, z, e * FA / d, T))
        x, y = nx, ny
    return np.array(P)
def scena(P, c, z, hz):
    S = np.zeros((len(P), 11), np.float32); S[:, 0] = 2; S[:, 1] = c; S[:, 2:6] = P[:, :4]; S[:, 6] = z - hz / 2; S[:, 7] = np.clip(P[:, 5] / hz + .08, .3, .8) / 2; S[:, 8] = hz * .56; return S
from multiprocessing import Pool
with Pool(2) as pool: P, L2 = pool.map(niti, ('Sumka255_1_korpus.gcode', 'Sumka255_2_spinka_verh.gcode'))
X, Y = (P[:, 0] + P[:, 2]) / 2, (P[:, 1] + P[:, 3]) / 2; m = shapely.points(X, Y); BG = unary_union([A0] + [Point(X0 + s * (14 * U + 6.2), XY(0, 1.52 + 1.61 * QL)[1]).buffer(6) for s in (1, -1)]).buffer(6.); ok = shapely.contains(BG, m) & (Y > 60); P, X, Y, m = P[ok], X[ok], Y[ok], m[ok]
sup = (P[:, 6] == 0) & (P[:, 4] < 32.2) & ((Y > YE - .31) | shapely.contains(A0.buffer(-1.6), m)); vh = (Y > YE + .5) & (P[:, 4] < 32.2)
print('у входа ниже лица: нитей', vh.sum(), 'из них опора', (vh & sup).sum(), '| головки там', np.unique(P[vh, 6]).astype(int), '| опоры, г %.0f' % ((np.hypot(P[sup, 2] - P[sup, 0], P[sup, 3] - P[sup, 1]) * P[sup, 5]).sum() * 1.27e-3))
from scipy.spatial import cKDTree
pt = lambda q: np.c_[(q[:, 0] + q[:, 2]) / 2, (q[:, 1] + q[:, 3]) / 2, q[:, 4]]; a, b = P[vh & sup], P[~sup & (P[:, 4] < 32.2) & (Y > YE - 25)]; d, _ = cKDTree(pt(b)).query(pt(a), distance_upper_bound=12, workers=4); print('от стенки опоры у входа до борта сумки по осям нитей: %.2f мм' % d.min())
q = P[vh & sup & (P[:, 4] < 25)]; print('толщина стенки у входа, мм: %.2f' % np.median(q[:, 5] / .3))
hz = np.where(P[:, 4] < 35.5, .3, .2); hz = np.where(P[:, 4] > 36.6, .14, hz); c = P[:, 6].astype(int); c = np.where(c == 3, 6, c)
A = scena(P, np.where(sup, 7, c), P[:, 4], hz); A.tofile('v1.bin'); x, y = (L2[:, 0] + L2[:, 2]) / 2, (L2[:, 1] + L2[:, 3]) / 2; o = V_SUMKU('с', 0., 0.)
S_ = L2[(x > 0) & (x < 152) & (y > 0) & (y < 257)].copy(); S_[:, [0, 2]] = o[0] - S_[:, [0, 2]]; S_ = S_[shapely.contains(A0.buffer(6.), shapely.points((S_[:, 0] + S_[:, 2]) / 2, (S_[:, 1] + S_[:, 3]) / 2))]; c = S_[:, 6].astype(int); h_ = np.where(S_[:, 4] < 1.3, .3, .2)          # спинка: со стола на место, бусинами наружу
B = np.vstack([A[~sup], scena(S_, np.where(c == 3, 6, c), ZIN - S_[:, 4] + h_, h_)]); 
def plita(x0, y0, z0, x1, y1, z1, c):                    # телефон в чехле — просто брусок
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]); T = np.zeros((12, 11), np.float32); T[:, 0] = 1; T[:, 1] = c
    for i, (a, b, d) in enumerate([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]): T[i, 2:] = np.r_[v[a], v[b], v[d]]
    return T
yt = A0.bounds[3] + 58; TEL = np.vstack([plita(X0 - 37.9, yt - 166.8, 10., X0 + 37.9, yt, 21.6, 5), plita(X0 - 35., yt - 160, 21.6, X0 + 35., yt - 4, 21.75, 0)]); np.vstack([B, TEL]).tofile('v2.bin'); print('спинка: нитей', len(S_), 'z %.1f…%.1f' % ((ZIN - S_[:, 4]).min(), (ZIN - S_[:, 4]).max()))
L = L2[(x > 152.5) & (x < 250) & (y > 100) & (y < 256) & (L2[:, 6] == 3)]; Q = L.copy()          # крышка: со стола на место
for i in (0, 2): Q[:, i] = KY + X0 - L[:, i + 1]; Q[:, i + 1] = L[:, i] - KX + XY(0, 1.46)[1]
Q = Q[(np.abs(Q[:, 0] - X0) < 90) & (Q[:, 1] > YE - 40)]; np.vstack([B, scena(Q, 6, Q[:, 4] + ZKR, np.full(len(Q), .3))]).tofile('v3.bin'); print('крышка: нитей', len(Q), 'x %.0f…%.0f y %.0f…%.0f z %.1f…%.1f' % (Q[:, 0].min(), Q[:, 0].max(), Q[:, 1].min(), Q[:, 1].max(), Q[:, 4].min() + ZKR, Q[:, 4].max() + ZKR), '| шапка y до %.0f' % A0.bounds[3])
