"""Абажур «Мукарнас» с просветами на корпусе, по нитям из файлов: python3 vid_svet_kupol.py корпус.gcode абажур.gcode выход.png den|vecher [путей]. Пластик считается глухим: виден только свет через просветы."""
import sys, os; A = sys.argv; sys.argv = ['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../lampy_10'); import vid_sborka as v, numpy as np
p = v.p; p.MAT['z'] = (.03, .26, .15, .0, .28, .45); p.IDX.update({k: i for i, k in enumerate(p.MAT)}); W, H = 720, 860; spp = int(A[5]) if len(A) > 5 else 14
Q = []
for f, dz in ((A[1], 0.), (A[2], 167.8)): b = v.seg(f, 128., 128.); b[:, 2] += dz; Q.append(v.sob(b, np.full(len(b), p.IDX['z'])))
den = A[4] == 'den'; L = () if den else ((0., 0., 167.8 + 50., 25.),)
p.snimok(np.vstack(Q), (0, -1500, 330), (0, 0, 150), 3.6 * H, W, H, spp, L, *((.95, 5.0, (.80, .79, .76), (.74, .73, .70)) if den else (.10, .5, (.10, .09, .085), (.40, .37, .34))), gl=45000).save(A[3])
