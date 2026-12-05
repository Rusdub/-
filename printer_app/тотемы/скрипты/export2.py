import pickle, os, numpy as np, trimesh
from totem2 import plug, PAL
NAMES = 'котёнок олень пингвин пряник санта барашек снеговик ёлка'.split()
def tri_colored(V, F, C, off):
    W = V + off; vv = W[F].reshape(-1, 3); vv = np.c_[vv[:, 0], vv[:, 2], -vv[:, 1]]        # glTF: Y вверх
    col = PAL[np.repeat(C, 3)]
    return trimesh.Trimesh(vv, np.arange(len(vv)).reshape(-1, 3), vertex_colors=np.c_[col, np.full(len(vv), 255)].astype(np.uint8), process=False)
D = 'dist2'; os.makedirs(f'{D}/печать', exist_ok=True); os.makedirs(f'{D}/вид', exist_ok=True)
plate = trimesh.Scene()
for k, n in enumerate(NAMES):
    d = pickle.load(open(f'out2/{n}.pkl', 'rb')); (V, F, C), (Va, Fa, ca) = d['fig'], d['axle']
    sc = trimesh.Scene()
    sc.add_geometry(tri_colored(V, F, C, 0), f'{n}'); sc.add_geometry(tri_colored(Va, Fa, np.full(len(Fa), ca), 0), f'{n}_ось')
    sc.export(f'{D}/печать/тотем_{n}_спиннер.glb')
    off = np.array([(k % 4) * 30.0, -(k // 4) * 30.0, 0])
    plate.add_geometry(tri_colored(V, F, C, off), n); plate.add_geometry(tri_colored(Va, Fa, np.full(len(Fa), ca), off), f'{n}_ось')
plate.export(f'{D}/печать/тотемы_8_спиннеров_на_одном_столе.glb')
Vp, Fp = plug(); ps = trimesh.Scene()
for k in range(8):
    ps.add_geometry(tri_colored(Vp, Fp, np.full(len(Fp), 2), np.array([(k % 4) * 16.0, (k // 4) * 12.0, 0])), f'пробка{k + 1}')
ps.export(f'{D}/печать/пробки_9_для_тотемов_8шт.glb')
for f in sorted(os.listdir(f'{D}/печать')): print(f, os.path.getsize(f'{D}/печать/{f}') // 1024, 'КБ')
