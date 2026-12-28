"""Лампа 1.7 с открытым абажуром: python3 vid_abazhur.py корпус основание абажур крышка|- выход.png den|vecher [w h путей z_глаза]. Пластик считается глухим, кроме крышки (прозрачный PETG)."""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v; import numpy as np
p = v.p; PT = v.PETG; p.MAT['kr'] = (.80, .80, .78, .55, .1, .3); p.IDX.update({k: i for i, k in enumerate(p.MAT)}); W, H, spp, ze = [int(q) for q in A[7:11]] or (520, 760, 20, 330)
b = v.seg(A[1], 106., 100., True); m = np.array([p.IDX['t_' + c] for c in ('sin', 'kor', 'ser', 'zol')])[b[:, 6].astype(int)]; b[:, 2] += 24.9; Q = [v.sob(b, m)]
o = v.seg(A[2], 128., 128.); o[:, 2] = 25.2 - o[:, 2]; o[:, [1, 4]] *= -1; Q.append(v.sob(o, np.full(len(o), p.IDX['t_ser'])))
z0 = 24.9 + 213.3; o = v.seg(A[3], 128., 128.); top = o[:, 2].max(); o[:, 2] += z0; Q.append(v.sob(o, np.full(len(o), p.IDX['t_zol'])))
if A[4] != '-': o = v.seg(A[4], 128., 128.); o[:, 2] = z0 + top + .9 - o[:, 2]; o[:, [1, 4]] *= -1; Q.append(v.sob(o, np.full(len(o), p.IDX['kr'])))
den = A[6] == 'den'; L = () if den else ((0., 0., z0 + 65., 25.),)
p.snimok(np.vstack(Q), (0, -1500, ze), (0, 0, 190), 3.4 * H, W, H, spp, L, *((.95, 5.0, (.80, .79, .76), (.74, .73, .70)) if den else (.10, .5, (.10, .09, .085), (.40, .37, .34))), gl=45000).save(A[5])
