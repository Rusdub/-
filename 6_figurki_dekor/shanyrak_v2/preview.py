import sys; sys.argv = ['x']
MV = {}; exec(open('model_v2.py').read().split("def half(")[0], MV)
from PIL import Image, ImageDraw
S = 4; R = 118; im = Image.new('RGB', (2 * R * S * 2 + 20, 2 * R * S), (245, 245, 245)); d = ImageDraw.Draw(im)
def poly(g, col, ox):
    mk = Image.new('L', im.size, 0); dm = ImageDraw.Draw(mk)
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.is_empty: continue
        dm.polygon([(ox + (x + R) * S, (R - y) * S) for x, y in p.exterior.coords], fill=255)
        for h in p.interiors: dm.polygon([(ox + (x + R) * S, (R - y) * S) for x, y in h.coords], fill=0)
    im.paste(Image.new('RGB', im.size, col), (0, 0), mk)
for k, m in enumerate((False, True)):
    ox = k * (2 * R * S + 20)
    glow, pad, gold, white, gh = MV['decor'](m)
    poly(MV['OUT'], (25, 25, 28), ox); poly(white, (235, 232, 220), ox); poly(gold, (205, 160, 50), ox); poly(glow, (120, 220, 255), ox)
im.save('shanyrak_vid.png'); print(im.size)
