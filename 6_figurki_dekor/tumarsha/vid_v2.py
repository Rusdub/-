import numpy as np, trimesh, math
from PIL import Image, ImageDraw, ImageFont
sc = trimesh.load('tumarsha_v2_sobrano.glb')
def view(sel, rotz, tilt, S, Wd=640, Hd=700, rotx=0, lift=None, yaw=0):
    P, N, C = [], [], []
    for g in sc.dump(concatenate=False):
        NM = ['lico'] * 4 + ['spinka'] * 4 + ['podstavka']; n = NM[int((g.metadata.get('name') or 'g_0').split('_')[-1])]
        if not sel(n): continue
        m = g.copy()
        if lift and lift(n): m.apply_translation(lift(n))
        pts, fi = trimesh.sample.sample_surface(m, 1200000)
        P.append(pts); N.append(m.face_normals[fi]); C.append(m.visual.face_colors[fi, :3])
    P = np.vstack(P); N = np.vstack(N); C = np.vstack(C).astype(float)
    P = P - (P.min(0) + P.max(0)) / 2
    def R(ax, a):
        c, s = math.cos(a), math.sin(a)
        return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])}[ax]
    M = R('x', math.radians(-tilt)) @ R('y', math.radians(yaw)) @ R('z', math.radians(rotz)) @ R('x', math.radians(rotx))
    q = P @ M.T; n = N @ M.T
    px = (Wd / 2 + q[:, 0] * S).astype(int); py = (Hd / 2 - q[:, 1] * S).astype(int)
    ok = (px >= 0) & (px < Wd - 1) & (py >= 0) & (py < Hd - 1)
    o = np.argsort(q[:, 2]); o = o[ok[o]]
    L = np.array([-0.4, 0.5, 0.75]); L /= np.linalg.norm(L)
    col = C[o] * (0.35 + 0.75 * np.clip(n[o] @ L, 0, 1))[:, None]
    img = np.full((Hd, Wd, 3), 245.0)
    for dx in (0, 1):
        for dy in (0, 1): img[py[o] + dy, px[o] + dx] = col
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
# стоит на подставке: лицо смотрит на нас (поворот вокруг X на -90: z(толщина) -> к зрителю)
a = view(lambda n: True, rotz=0, tilt=-15, S=2.2, yaw=-30)
b = view(lambda n: n.startswith('spinka') or n.startswith('lico'), rotz=0, tilt=30, S=1.5,
         lift=lambda n: [0, 0, 40] if n.startswith('lico') else None)
out = Image.new('RGB', (1280, 740), (245, 245, 245)); out.paste(a, (0, 40)); out.paste(b, (640, 40))
d = ImageDraw.Draw(out); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
d.text((10, 8), 'на подставке', fill=(20, 20, 20), font=F); d.text((650, 8), 'половинки раскрыты', fill=(20, 20, 20), font=F)
out.save('tumarsha_v2_vid.png')
