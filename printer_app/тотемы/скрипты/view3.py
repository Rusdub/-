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
# разрез: пингвин и олень пополам через ось
o2 = Image.new('RGB', (1200, 600), 'white'); dr = ImageDraw.Draw(o2)
for k, n in enumerate(['пингвин', 'пряник']):
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']
    f = man(V + [0, 0, Z], F); half = mf.Manifold.cube((60, 30, 60), True).translate((0, 15, 30))
    Vh, Fh = mesh(f ^ half); Vj, Fj = mesh(mech.insert() ^ half)
    im = view.render([(Vh, Fh, 0), (Vj, Fj, 2)], 600, 5, 180, 30)
    o2.paste(im, (k * 600, 0))
dr.text((20, 560), 'разрез: красное — вставка (пробка №9 + ось с защёлкой), белое — фигурка', fill='black', font=fnt)
o2.save('out3/разрез.png')
