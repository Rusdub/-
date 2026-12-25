"""Крупный вид куска сумки по нитям: python3 krupno.py файл.gcode выход.png x0,x1,z0,z1 [шаг=.13] [путей=12] [азимут=-78] [высота=12] [ширина=1200]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vid_zemlya as vz
v = vz.v; fn, out, b = sys.argv[1:4]; g = sys.argv[4:]; st = float(g[0]) if g else .13; spp = int(g[1]) if len(g) > 1 else 12; az = float(g[2]) if len(g) > 2 else -78.; el = float(g[3]) if len(g) > 3 else 12.; W = int(g[4]) if len(g) > 4 else 1200
x0, x1, z0, z1 = [float(q) for q in b.split(',')]; v.S = out + '_tmp%d/' % os.getpid(); os.makedirs(v.S); vz.belyi(); v.bins(); A = vz.niti(fn); xm, ym = (A[:, 0] + A[:, 2]) / 2, (A[:, 1] + A[:, 3]) / 2
bok = abs(((az + 180) % 360) - 180) < 45; u = ym if bok else xm; g_ = xm > 40 if bok else ym < 0 if az < 0 else ym > 0
A = A[(u > x0 - 2) & (u < x1 + 2) & (A[:, 4] > z0 - 2) & (A[:, 4] < z1 + 2) & g_]; A[:, 4] -= max(0, z0 - 2); H = int(W * (z1 - z0) / (x1 - x0)); n, lo = v.obem(A, st); c = A[:, :4].reshape(-1, 2).mean(0)
v.kadr((az, el, 1000, W / (x1 - x0) * 1000, c[0] if bok else (x0 + x1) / 2, (x0 + x1) / 2 if bok else c[1], (z1 - z0) / 2 + min(2, z0)), W, H, 'k', n, lo, st, spp).save(out)
[os.remove(v.S + q) for q in os.listdir(v.S)]; os.rmdir(v.S); print(n, len(A))
