import numpy as np, manifold3d as mf
from PIL import Image, ImageDraw
def sec(M, p0, p1, name, S=5, W=600, H=560, extra=()):
    p0 = np.array(p0, float); p1 = np.array(p1, float); u = (p1 - p0) / np.linalg.norm(p1 - p0); ang = np.degrees(np.arctan2(u[1], u[0]))
    im = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(im)
    for m, col in [(M, (200, 120, 90))] + list(extra):
        mm = m.translate((-p0[0], -p0[1], 0)).rotate((0, 0, -ang)).rotate((90, 0, 0))
        for p in mm.slice(0.0).to_polygons():
            p = np.asarray(p); a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
            zz = p[:, 1] if p[:, 1].mean() > 0 else -p[:, 1]
            dr.polygon([(W / 2 + x * S, H - 10 - y * S) for x, y in zip(p[:, 0], zz)], fill=col if a > 0 else 'white', outline='black')
    im.save(name)
if __name__ == '__main__':
    d = np.load('clean.npz'); V, F = d['V'].copy(), d['F']; V[:, 2] -= V[:, 2].min()
    M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
    sec(M, [10.5, 15.3], [19.9, -5.2], 'sec_legs.png'); sec(M, [-19, -10], [15, 5], 'sec_axis.png')
    from PIL import Image
    a = Image.open('sec_legs.png'); b = Image.open('sec_axis.png'); o = Image.new('RGB', (1200, 560), 'white'); o.paste(a, (0, 0)); o.paste(b, (600, 0)); o.save('secs.png')
