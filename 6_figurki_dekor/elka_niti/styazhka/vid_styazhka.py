"""Вид стяжки по нитям из файла: python3 vid_styazhka.py razrez|chasti|krupno выход.png [путей]"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); chast, out = sys.argv[1:3]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 12; sys.argv = ['x', 'y', 'pla']
sys.path[:0] = [HERE + '/../podstavki', HERE + '/../zvezda', HERE + '/..', HERE]
import podstavki as p, vid, svet, gen_styazhka as K
E = HERE + '/../'; F = HERE + '/Styazhka_elki_3_detali_slot1_PETG_zelenyi.gcode'; ST = 120.
q0 = vid.niti(F)
def det(i, z0, m):
    c = K.D[i][1]; x, y = q0[:, 0] + (128 if q0[:, 0].min() < -5 else 0), q0[:, 1] + (128 if q0[:, 0].min() < -5 else 0); b = np.hypot(x - c[0], y - c[1]) < (60, 71, 36)[i]; q = q0[b].copy(); s = 0 if x is q0[:, 0] else 128; q[:, [0, 3]] += (x - q0[:, 0]).mean() - c[0]; q[:, [1, 4]] += (y - q0[:, 1]).mean() - c[1]; q[:, 2] += z0 - .3; return svet.dob(q, m)
def T(f, dz, lo, hi): q = svet.dob(vid.niti(E + f), 'elka'); q[:, 2] += dz; return q[(q[:, 2] > lo) & (q[:, 2] < hi)]
def rez(q): return q[~((q[:, 1] + q[:, 4] < 0) & (np.abs(q[:, 0] + q[:, 3]) < 400))]
N_, V_ = 'Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode', 'Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode'
if chast == 'chasti': Q = np.vstack([det(2, 0, 'med'), det(1, 75, 'med'), det(0, 165, 'med')]); im = p.snimok(Q, (0, -620, 330), (0, 0, 105), 1500, 700, 1000, spp)
else:
    Q = np.vstack([rez(T(N_, ST - 249, ST - 75, 999)), rez(T(V_, ST, 0, ST + 45)), det(0, ST + K.HA, 'med'), det(1, ST + K.HB, 'med'), det(2, ST + K.HB - 8, 'med')])
    im = p.snimok(Q, (0, -420, 175), (0, 0, ST - 10), 1500, 900, 900, spp) if chast == 'razrez' else p.snimok(Q, (-10, -150, ST + 22), (22, 40, ST - 8), 1500, 900, 900, spp)
im.save(out); print(im.size)
