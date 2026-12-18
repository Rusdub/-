import pickle, numpy as np, view, mech, manifold3d as mf
from totem2 import mesh, man
from PIL import Image, ImageDraw, ImageFont
NAMES = 'котёнок олень пингвин пряник санта барашек снеговик ёлка'.split()
fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
Vi, Fi = mesh(mech.insert()); Z = mech.ZSEAT
o = Image.new('RGB', (1600, 860), 'white'); dr = ImageDraw.Draw(o)
for k, n in enumerate(NAMES):
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']; bc = d['info']['base_color']
    W = V + [0, 0, Z]
    tr = [(W, F[C == c], c) for c in range(4) if (C == c).any()] + [(Vi, Fi, bc)]
    im = view.render(tr, 400, 8, 250, 30)
    o.paste(im, ((k % 4) * 400, (k // 4) * 430)); dr.text(((k % 4) * 400 + 150, (k // 4) * 430 + 400), n, fill='black', font=fnt)
o.save('out3/сборка.png')
