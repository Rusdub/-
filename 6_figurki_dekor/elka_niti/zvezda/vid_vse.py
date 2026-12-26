"""Вид для владельца: ёлка со звездой, макушка крупно, как входит штырь. python3 vid_vse.py верх.gcode звезда.gcode подставка.gcode выход.jpg [путей=20] [цвет=med]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../podstavki', HERE + '/..', HERE]
import podstavki as p, vid, gen_zvezda as g
from vid_zv import stoya
from PIL import Image, ImageDraw, ImageFont
fv, fz, fp, out = sys.argv[1:5]; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 20; col = sys.argv[6] if len(sys.argv) > 6 else 'med'; HF = 54.
def dob(q, m): return np.c_[q, np.full(len(q), p.IDX[m])].astype(np.float32)
V = dob(vid.niti(fv, vid.STYK + HF), 'elka'); S = dob(vid.niti(fp), col); E = p.elka(HF); zt = float(V[:, 2].max()) + .15; Z = lambda h: stoya(fz, g.CX, g.CY, zt - g.YF + h, col)
mak = V[V[:, 2] > zt - 120]
def srez(Q, c):
    """Только то, что дальше плоскости y = c: нити обрезаны ровно."""
    Q = Q[(Q[:, 1] > c) | (Q[:, 4] > c)].copy(); a = Q[:, 1] < c; b = Q[:, 4] < c; t = (c - Q[:, 1]) / np.where(a | b, Q[:, 4] - Q[:, 1], 1.)
    x, y = Q[:, 0] + t * (Q[:, 3] - Q[:, 0]), np.full(len(Q), c, np.float32); Q[a, 0], Q[a, 1] = x[a], y[a]; Q[b, 3], Q[b, 4] = x[b], y[b]; return Q
K = [(np.vstack([S, E, V, Z(0)]), (0, -1650, 470), (0, 0, 305), 3.02, 640, 1010, 'Ёлка, звезда и подставка'),
     (np.vstack([mak, Z(0)]), (-150, -520, zt + 60), (0, 0, zt - 4), 2.75, 480, 500, 'Макушка'),
     (np.vstack([mak, Z(27)]), (-190, -330, zt + 175), (0, 0, zt + 6), 2.55, 470, 500, 'Штырь входит в гнездо'),
     (np.vstack([mak, Z(0)]), (330, 420, zt + 50), (0, 0, zt - 4), 2.75, 480, 500, 'Сзади'),
     (np.vstack([srez(mak, 0.), Z(0)]), (-45, -190, zt + 22), (0, 0, zt - 12), 2.9, 470, 500, 'В разрезе: штырь в гнезде')]
I = []; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24)
TOLKO = os.environ.get('KADR'); K = [K[int(i)] for i in TOLKO] if TOLKO else K
for Q, eye, look, fo, W, H, t in K:
    im = p.snimok(Q, eye, look, fo * W, W, H, spp); d = ImageDraw.Draw(im); b = d.textbbox((16, 12), t, font=F); d.rectangle((b[0] - 8, b[1] - 6, b[2] + 8, b[3] + 6), fill='white'); d.text((16, 12), t, font=F, fill='black'); I.append(im); print(t, len(Q), flush=True)
o = Image.new('RGB', (1610, 1010), 'white') if not TOLKO else Image.new('RGB', (sum(i.width + 10 for i in I) - 10, max(i.height for i in I)), 'white'); M = ((0, 0), (650, 0), (1140, 0), (650, 510), (1140, 510)) if not TOLKO else [(sum(i.width + 10 for i in I[:k]), 0) for k in range(len(I))]
[o.paste(i, q) for i, q in zip(I, M)]; o.save(out, quality=92); print(o.size)
