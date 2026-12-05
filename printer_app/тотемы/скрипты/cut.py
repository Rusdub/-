import pickle, numpy as np, mech
from PIL import Image, ImageDraw, ImageChops, ImageFont
from totem2 import man
SC, W, Hh = 34, 640, 600            # 40 px на мм
fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20); fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
def px(p, x0, z0): return [(x0 + x * SC, z0 + z * SC) for x, z in p]
def mask(cs, x0, z0):
    m = Image.new('1', (W, Hh), 0)
    for p in cs.to_polygons():
        t = Image.new('1', (W, Hh), 0); ImageDraw.Draw(t).polygon(px(np.asarray(p), x0, z0), fill=1); m = ImageChops.logical_xor(m, t)
    return m
def panel(n, rot, title):
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']; f = man(V + [0, 0, mech.ZSEAT], F)
    im = Image.new('RGB', (W, Hh), 'white'); dr = ImageDraw.Draw(im); x0, z0 = W / 2, Hh - 40
    for z in range(0, 15): dr.line([(0, z0 - z * SC), (W, z0 - z * SC)], fill=(235, 235, 235))
    for x in range(-9, 10): dr.line([(x0 + x * SC, 0), (x0 + x * SC, Hh)], fill=(235, 235, 235))
    for m, c in ((f, (225, 220, 205)), (mech.insert(), (200, 32, 40))):
        im.paste(Image.new('RGB', (W, Hh), c), (0, 0), mask(m.rotate((0, 0, rot)).rotate((90, 0, 0)).slice(0.0), x0, z0))
    dr.text((10, 8), title, fill='black', font=fnt)
    dr.text((10, Hh - 30), 'сетка 1 мм; красное — вставка, светлое — фигурка', fill='black', font=fs)
    return im
ims = [panel('пингвин', 0, 'пингвин — разрез через ось и прорезь штыря'), panel('пряник', 0, 'пряник — разрез через ось'),
       panel('пингвин', 90, 'пингвин поперёк (плоскость прорези 0,7)')]
o = Image.new('RGB', (W * 3, Hh), 'white'); [o.paste(m, (k * W, 0)) for k, m in enumerate(ims)]; o.save('out3/разрез.png')
