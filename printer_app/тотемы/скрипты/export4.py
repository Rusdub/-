"""Печать на месте: каждый тотем = подставка (пробка №9 + упор + полка) + фигурка с пойманной осью, одним заданием."""
import pickle, os, numpy as np, trimesh
from export3 import tri_colored, NAMES
D = 'dist4'; os.makedirs(f'{D}/печать', exist_ok=True); os.makedirs('out4v', exist_ok=True)
plate = trimesh.Scene(); u = np.array([1.0, -1.0]) / np.sqrt(2); STEP = 21.0
for k, n in enumerate(NAMES):
    d = pickle.load(open(f'out4/{n}.pkl', 'rb')); V, F, C = d['fig']; Vb, Fb = d['base']; Zb = d['info']['Zb']
    # цвет подставки = цвет боковины подиума (по площади)
    T = V[F]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1); nz = np.abs(N[:, 2]) / np.maximum(A, 1e-12)
    zc = T[:, :, 2].mean(1); side = (nz < 0.5) & (zc > Zb) & (zc < Zb + 1.2)
    bc = 0 if n == 'снеговик' else int(np.bincount(C[side], weights=A[side], minlength=4).argmax())
    C = C.copy(); C[zc < Zb] = bc                      # ось внутри подставки — тем же соплом
    Cb = np.full(len(Fb), bc)
    sc = trimesh.Scene(); sc.add_geometry(tri_colored(Vb, Fb, Cb, 0), f'{n}_подставка'); sc.add_geometry(tri_colored(V, F, C, 0), n)
    sc.export(f'{D}/печать/тотем_{n}.glb')
    t = (k - 3.5) * STEP; off = np.array([u[0] * t, u[1] * t, 0])
    plate.add_geometry(tri_colored(Vb, Fb, Cb, off), f'{n}_подставка'); plate.add_geometry(tri_colored(V, F, C, off), n)
    pickle.dump(dict(fig=(np.r_[V, Vb], np.r_[F, Fb + len(V)], np.r_[C, Cb]), info=d['info']), open(f'out4v/{n}.pkl', 'wb'))
    print(n, 'подставка', bc, 'Zb', Zb)
plate.export(f'{D}/печать/стол_8_тотемов_сразу_в_сборе.glb')
for f in sorted(os.listdir(f'{D}/печать')): print(f, os.path.getsize(f'{D}/печать/{f}') // 1024, 'КБ')
