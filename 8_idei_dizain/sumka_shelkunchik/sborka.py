"""Сборка по двум G-code (объёмные сетки имитации): проверка посадки спинки, крышки и банта и общая картинка.
19 см:   imitaciya Sumka_1_korpus.gcode k.bin 60 28 0 680 1000 200 .2 31.2 ; imitaciya Sumka_2_spinka_verh.gcode v.bin 18 28 0 1190 980 142 .2
25,5 см: imitaciya razmer_255/Sumka255_1_korpus.gcode k.bin 0 0 0 840 1280 210 .2 32.4 ; imitaciya razmer_255/Sumka255_2_spinka_verh.gcode v.bin 0 0 0 1280 1280 150 .2
[SUMKA=255] python3 sborka.py k.bin v.bin выход.bin"""
import sys
from scipy import ndimage as nd
from obsh import *
s = .2; Z0 = -4.; NZ = 250
if BIG: KG = (0, 0, 840, 1280, 210); VG = (0, 0, 1280, 1280, 150); ZONE = {'спинка': (0, 152, 0, 257), 'крышка': (152.5, 250, 100, 256), 'бант': (143, 223, 10, 98)}
else: KG = (60, 28, 680, 1000, 200); VG = (18, 28, 1190, 980, 142); ZONE = {'спинка': (18, 134, 30, 226), 'крышка': (136, 256, 150, 226), 'бант': (136, 214, 66, 150)}
NX, NY = KG[2], KG[3] + (100 if BIG else 60)          # место сверху под бант
def biggest(a):
    lab, n = nd.label(a > 0); c = np.bincount(lab.ravel()); c[0] = 0; return np.where(lab == c.argmax(), a, 0).astype(np.uint8)
if __name__ == '__main__':
    k = np.fromfile(sys.argv[1], np.uint8).reshape(KG[4], KG[3], KG[2]); v = np.fromfile(sys.argv[2], np.uint8).reshape(VG[4], VG[3], VG[2])
    A = np.zeros((NZ, NY, NX), np.uint8); A[20:20 + KG[4], :KG[3]] = biggest(k); del k
    X, Y = np.meshgrid(KG[0] + (np.arange(NX) + .5) * s, KG[1] + (np.arange(NY) + .5) * s); Z = Z0 + (np.arange(NZ) + .5) * s
    o = np.array(V_SUMKU('с', 0., 0.)); BED = {'спинка': (lambda x, y: (o[0] - x, y), lambda z: ZIN - z), 'крышка': ((lambda x, y: (KX + y - XY(0, 1.46)[1], KY - x + X0)) if BIG else (lambda x, y: (x - V_SUMKU('к', 0., 0.)[0], y)), lambda z: z - ZKR), 'бант': (lambda x, y: (x - V_SUMKU('б', 0., 0.)[0], y - V_SUMKU('б', 0., 0.)[1]), lambda z: z - ZBA)}
    tot = A.copy(); A.tofile(sys.argv[3] + '.body')
    for nm, (f, fz) in BED.items():
        x, y = f(X, Y); b = ZONE[nm]; ok = (x > b[0]) & (x < b[1]) & (y > b[2]) & (y < b[3]); ix = np.floor((x - VG[0]) / s + 1e-6).astype(int); iy = np.floor((y - VG[1]) / s + 1e-6).astype(int); ok &= (ix >= 0) & (ix < VG[2]) & (iy >= 0) & (iy < VG[3]); P = np.zeros_like(A); iz = np.floor(fz(Z) / s + 1e-6).astype(int)
        for q in np.where((iz >= 0) & (iz < VG[4]))[0]: P[q][ok] = v[iz[q]][iy[ok], ix[ok]]
        P = biggest(P); m = P > 0; ov = m & (tot > 0); print('%s: %.2f см³, пересечений с остальным: %d клеток (%.3f см³)' % (nm, m.sum() * .008 / 1000, ov.sum(), ov.sum() * .008 / 1000))
        if ov.sum():
            l, q = nd.label(ov, np.ones((3, 3, 3))); cc = np.bincount(l.ravel()); sl = nd.find_objects(l)
            for i in np.argsort(-cc[1:])[:10] + 1: t = sl[i - 1]; print('   %5d клеток  x %.1f–%.1f  y %.1f–%.1f  z %.1f–%.1f' % (cc[i], X[0, t[2].start], X[0, t[2].stop - 1], Y[t[1].start, 0], Y[t[1].stop - 1, 0], Z[t[0].start], Z[t[0].stop - 1]))
        tot = np.where(tot > 0, tot, P); P.tofile(sys.argv[3] + '.' + {'спинка': 'sp', 'крышка': 'kr', 'бант': 'ba'}[nm])
    tot.tofile(sys.argv[3]); print('сетка', NX, NY, NZ, 'от', KG[0], KG[1], Z0)
