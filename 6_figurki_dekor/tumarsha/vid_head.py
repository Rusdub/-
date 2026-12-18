import numpy as np, trimesh, math, pickle
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon
import sys; sys.path.insert(0, '.'); import head
P = pickle.load(open('/tmp/claude-0/s/129253375569/scratchpad/tum/proj.pkl', 'rb'))
FR = P['02'].union(P['03']); LIDO = Polygon(max(FR.geoms, key=lambda p: p.area).exterior)
ap = max(LIDO.exterior.coords, key=lambda c: c[1]); moon, st, hole = head.make(ap[0], ap[1] + 2.0)
COL = {'korobka': (40, 40, 46), 'kryshka_cherny': (40, 40, 46), 'kryshka_zelenyi': (30, 135, 70), 'kryshka_zoloto': (215, 170, 50), 'kryshka_svet': (215, 232, 205)}
S = 3.0; Wd, Hd = int(260 * S), int(285 * S)
img = np.full((Hd, Wd, 3), 245.0); zb = np.full((Hd, Wd), -1e9)
for n, c in COL.items():
    m = trimesh.load(n + '.stl')
    if n != 'korobka': m.apply_translation([0, 0, 9.4 - 2.0])
    pts, fi = trimesh.sample.sample_surface(m, 2500000); nz = m.face_normals[fi][:, 2]
    k = (pts[:, 1] < ap[1] + 3.5) & (nz > 0.3); pts = pts[k]
    px = ((pts[:, 0] + 8) * S).astype(int); py = (Hd - (pts[:, 1] + 8) * S).astype(int)
    o = np.argsort(pts[:, 2]); px, py, z = px[o], py[o], pts[o, 2]
    ok = (px >= 0) & (px < Wd) & (py >= 0) & (py < Hd)
    img[py[ok], px[ok]] = np.array(c) * (0.85 + 0.15 * (z[ok] / 10))[:, None]
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
def poly(g, col):
    for p in getattr(g, 'geoms', [g]):
        d.polygon([((x + 8) * S, Hd - (y + 8) * S) for x, y in p.exterior.coords], fill=col)
        for h in p.interiors: d.polygon([((x + 8) * S, Hd - (y + 8) * S) for x, y in h.coords], fill=(245, 245, 245))
poly(moon.buffer(0.8), (40, 40, 46)); poly(st.buffer(0.8), (40, 40, 46))
poly(moon, (215, 170, 50)); poly(st, (215, 232, 205)); poly(hole, (245, 245, 245))
im.save('tumarsha_mesyac_zvezda.png'); print(im.size)
