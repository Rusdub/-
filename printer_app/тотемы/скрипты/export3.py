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
plate = trimesh.Scene()
for k, n in enumerate(NAMES):
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']; bc = d['info']['base_color']
    sc = trimesh.Scene()
    sc.add_geometry(tri_colored(V, F, C, 0), n); sc.add_geometry(tri_colored(Vi, Fi, np.full(len(Fi), bc), np.array([20.0, 0, 0])), f'{n}_вставка')
    sc.export(f'{D}/печать/тотем_{n}_и_вставка.glb')
    off = np.array([(k % 4) * 30.0, -(k // 4) * 30.0, 0])
    plate.add_geometry(tri_colored(V, F, C, off), n)
    plate.add_geometry(tri_colored(Vi, Fi, np.full(len(Fi), bc), np.array([(k % 4) * 30.0 + (k // 4) * 15.0 - 3, -62.0, 0])), f'{n}_вставка')
plate.export(f'{D}/печать/тотемы_8шт_и_8_вставок_один_стол.glb')
for f in sorted(os.listdir(f'{D}/печать')): print(f, os.path.getsize(f'{D}/печать/{f}') // 1024, 'КБ')
