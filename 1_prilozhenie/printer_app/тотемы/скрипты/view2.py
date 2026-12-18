import os, sys, pickle, numpy as np, view
from PIL import Image, ImageDraw, ImageFont
D = os.environ.get('D', 'out2')
def parts(n):
    d = pickle.load(open(f'{D}/{n}.pkl', 'rb')); V, F, C = d['fig']; out = []
    for c in range(4):
        if (C == c).any(): out.append((V, F[C == c], c))
    return out
if __name__ == '__main__':
    ns = sys.argv[1:]
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
    for n in ns:
        ims = [view.render(parts(n), 400, 8, a, 26) for a in (250, 340)]
        o = Image.new('RGB', (800, 400), 'white'); [o.paste(im, (400 * k, 0)) for k, im in enumerate(ims)]; o.save(f'{D}/{n}_v.png')
