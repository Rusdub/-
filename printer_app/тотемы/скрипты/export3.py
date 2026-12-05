"""Файлы печати: на каждую фигурку — фигурка + вставка (пробка №9 с осью); стол со всеми 8 + 8 вставок."""
import pickle, os, numpy as np, trimesh, mech
from totem2 import PAL, mesh
NAMES = 'котёнок олень пингвин пряник санта барашек снеговик ёлка'.split()
def tri_colored(V, F, C, off):
    W = V + off; vv = W[F].reshape(-1, 3); vv = np.c_[vv[:, 0], vv[:, 2], -vv[:, 1]]
    col = PAL[np.repeat(C, 3)]
    return trimesh.Trimesh(vv, np.arange(len(vv)).reshape(-1, 3), vertex_colors=np.c_[col, np.full(len(vv), 255)].astype(np.uint8), process=False)
D = 'dist3'; os.makedirs(f'{D}/печать', exist_ok=True)
Vi, Fi = mesh(mech.insert())
figs = trimesh.Scene(); ins = trimesh.Scene()
# фигурки — в ряд по диагонали, поперёк пути к башне очистки (она в дальнем правом углу):
# сопло ездит к башне и обратно, не пролетая над соседними фигурками
u = np.array([1.0, -1.0]) / np.sqrt(2); STEP = 21.0
for k, n in enumerate(NAMES):
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']; bc = d['info']['base_color']
    sc = trimesh.Scene()
    sc.add_geometry(tri_colored(V, F, C, 0), n); sc.add_geometry(tri_colored(Vi, Fi, np.full(len(Fi), bc), np.array([20.0, 0, 0])), f'{n}_вставка')
    sc.export(f'{D}/печать/тотем_{n}_и_вставка.glb')
    t = (k - 3.5) * STEP; figs.add_geometry(tri_colored(V, F, C, np.array([u[0] * t, u[1] * t, 0])), n)
    ins.add_geometry(tri_colored(Vi, Fi, np.full(len(Fi), bc), np.array([(k % 4) * 15.0, (k // 4) * 11.0, 0])), f'{n}_вставка')
figs.export(f'{D}/печать/стол1_тотемы_8_фигурок.glb'); ins.export(f'{D}/печать/стол2_вставки_8шт.glb')
for f in sorted(os.listdir(f'{D}/печать')): print(f, os.path.getsize(f'{D}/печать/{f}') // 1024, 'КБ')
