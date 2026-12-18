import numpy as np, trimesh, math
from PIL import Image, ImageDraw, ImageFont
COL = {'korobka': (40, 40, 46), 'kryshka_cherny': (40, 40, 46), 'kryshka_zelenyi': (30, 135, 70), 'kryshka_zoloto': (215, 170, 50), 'kryshka_svet': (215, 232, 205)}
M = {n: trimesh.load(n + '.stl') for n in COL}
def view(lift, tilt=50, rotz=-20, S=2.2, Wd=640, Hd=620, dx=0):
    P, N, C = [], [], []
    for n, m in M.items():
        m = m.copy()
        if n != 'korobka': m.apply_translation([dx, 0, 12 - 2.4 + lift])
        pts, fi = trimesh.sample.sample_surface(m, 1500000)
        P.append(pts); N.append(m.face_normals[fi]); C.append(np.tile(COL[n], (len(pts), 1)))
    P = np.vstack(P) - [122 + dx / 2, 115, 0]; N = np.vstack(N); C = np.vstack(C).astype(float)
    a, b = math.radians(rotz), math.radians(tilt)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), math.sin(b)], [0, -math.sin(b), math.cos(b)]])
    R = Rx @ Rz; q = P @ R.T; n = N @ R.T
    px = (Wd / 2 + q[:, 0] * S).astype(int); py = (Hd / 2 - q[:, 1] * S - 20).astype(int)
    ok = (px >= 0) & (px < Wd - 1) & (py >= 0) & (py < Hd - 1)
    o = np.argsort(q[:, 2]); o = o[ok[o]]
    L = np.array([-0.4, 0.5, 0.75]); L /= np.linalg.norm(L)
    lam = np.clip(n[o] @ L, 0, 1)
    img = np.full((Hd, Wd, 3), 245.0)
    col = C[o] * (0.35 + 0.75 * lam)[:, None]
    for dx in (0, 1):
        for dy in (0, 1): img[py[o] + dy, px[o] + dx] = col
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
a = view(0); b = view(30, tilt=45, S=1.3, dx=235)
out = Image.new('RGB', (1280, 660), (245, 245, 245)); out.paste(a, (0, 40)); out.paste(b, (640, 40))
d = ImageDraw.Draw(out); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
d.text((10, 8), 'собрано', fill=(20, 20, 20), font=F); d.text((650, 8), 'коробка с карманом и крышка', fill=(20, 20, 20), font=F)
out.save('tumarsha_3d_vid.png')
