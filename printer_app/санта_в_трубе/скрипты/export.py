"""GLB для приложения: дом (4 цвета) + пробка, в позе печати (z=0 — стол)."""
import numpy as np, trimesh, os
PAL = np.array([[242, 240, 234], [178, 82, 50], [200, 32, 40], [30, 30, 30]])
d = np.load('out.npz')
def tri(V, F, C):
    vv = V[F].reshape(-1, 3); vv = np.c_[vv[:, 0], vv[:, 2], -vv[:, 1]]          # glTF: Y вверх
    col = PAL[np.repeat(C, 3)]
    return trimesh.Trimesh(vv, np.arange(len(vv)).reshape(-1, 3), vertex_colors=np.c_[col, np.full(len(vv), 255)].astype(np.uint8), process=False)
os.makedirs('dist', exist_ok=True)
sc = trimesh.Scene(); sc.add_geometry(tri(d['Vb'], d['Fb'], d['Cb']), 'санта_в_трубе'); sc.add_geometry(tri(d['Vp'], d['Fp'], d['Cp']), 'пробка_9_замок')
sc.export('dist/санта_в_трубе.glb'); print(os.path.getsize('dist/санта_в_трубе.glb') // 1024, 'КБ', np.bincount(d['Cb'], minlength=4))
