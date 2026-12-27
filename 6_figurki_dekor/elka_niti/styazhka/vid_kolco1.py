"""Вид простого кольца по нитям из файла: python3 vid_kolco1.py det|razrez выход.png [путей]"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); chast, out = sys.argv[1:3]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 12; sys.argv = ['x', 'y', 'pla']
sys.path[:0] = [HERE + '/../podstavki', HERE + '/../zvezda', HERE + '/..', HERE]
import podstavki as p, vid, svet
E = HERE + '/../'; ST = 120.; F = HERE + '/Kolco_zamok_prostoe_slot1_PETG_zelenyi.gcode'
def T(f, dz, lo, hi): q = svet.dob(vid.niti(E + f), 'elka'); q[:, 2] += dz; return q[(q[:, 2] > lo) & (q[:, 2] < hi)]
def rez(q): return q[~(q[:, 1] + q[:, 4] < 0)]
k = svet.dob(vid.niti(F), 'med')
if chast == 'det': im = p.snimok(k, (0, -420, 230), (0, 0, 22), 1500, 800, 800, spp)
else: k[:, 2] += ST - 42; im = p.snimok(np.vstack([rez(T('Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode', ST - 249, ST - 75, 999)), rez(T('Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode', ST, 0, ST + 45)), k]), (0, -420, 165), (0, 0, ST - 10), 1800, 1000, 800, spp)
im.save(out)
