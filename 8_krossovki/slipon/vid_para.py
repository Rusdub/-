"""Пара слипонов по нитям из файла, в любой расцветке: python3 vid_para.py файл.gcode слои.pkl выход.jpg [палитра=4] [подпись]; STOPA и NOSOK — как у файла. Цвета — по головкам файла; разрезы показывают ячейки в подошве."""
import sys, os, pickle, numpy as np, shapely
S = os.environ.setdefault('VID', '/tmp/claude-0/s/129253375569/scratchpad/slip/g/'); fn, pk, out = sys.argv[1:4]; pal = sys.argv[4] if len(sys.argv) > 4 else '4'; pod = sys.argv[5] if len(sys.argv) > 5 else 'Подошва чёрная, верх красный, остальное синее'; sys.argv = ['vid.py', 'x', '0']
import vid, vid_gcode as vg, forma as f
from PIL import Image, ImageDraw, ImageFont
Z, H, L = pickle.load(open(pk, 'rb')); A = vg.niti(fn); t = np.array([0, 0, 1, 2, 3])[A[:, 7].astype(int)]              # цвет — по головке: подошва, верх, косы и шнур
g = np.hypot(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]) * A[:, 5] * A[:, 6] * 1.02 * 1.22 / 1000; print('один слипон, г: чёрный %.0f, красный %.0f, синий %.0f, вместе %.0f' % (*[g[t == c].sum() for c in (1, 2, 3)], g.sum()))
A[:, 7] = t; vg_niti = vg.niti; vg.niti = lambda _: A; _, n = vg.obem(fn, .25); nx, ny, nz = n; s, x0, y0 = [float(a) for a in open(S + 'dim').read().split()[3:]]
F, C = np.fromfile(S + 'f.bin', np.int8).reshape(nz, ny, nx), np.fromfile(S + 'c.bin', np.uint8).reshape(nz, ny, nx); W, HH = 900, 640; vid.S = S; VI = dict(vid.VI); VI['z'] = (-116, 20, 900, 2900, 0, -20, 42); VI['k'] = (70, 42, 400, 2100, 0, 60, 62)
VI['n'] = (90, 40, 900, 2700, 0, 20, 40); K = f.K; kd = lambda v, *a: vid.kadr((v[0], v[1], v[2] * K, v[3]) + tuple(q * K for q in v[4:]), *a)          # маленький размер снимать ближе
P = {c: kd(VI[c], W, HH, pal, 2) for c in 'sk'}; F2 = F.copy(); F2[:, :, int((-4 * K - x0) / s):] = -127; F2.tofile(S + 'f.bin'); P['r'] = kd((14, 20, 900, 2700, 0, 0, 40), W, HH, pal, 2); P['q'] = kd((8, 12, 420, 2700, 0, -92, 18), W, HH, pal, 2)
F2 = F.copy(); F2[int(7.2 * K / s):] = -127; F2.tofile(S + 'f.bin'); P['v'] = kd((28, 52, 900, 2700, 0, 0, 4), W, HH, pal, 2); F.tofile(S + 'f.bin'); del F2
R = S + 'para/'; os.makedirs(R, exist_ok=True); os.path.exists(R + 'svet') or os.symlink(os.path.realpath(S + 'svet'), R + 'svet'); gap = int(16 / s); e = np.full((nz, ny, gap), -127, np.int8); np.concatenate([F[:, :, ::-1], e, F], 2).tofile(R + 'f.bin'); np.concatenate([C[:, :, ::-1], np.zeros_like(e, np.uint8), C], 2).tofile(R + 'c.bin'); open(R + 'dim', 'w').write('%d %d %d %g %g %g' % (2 * nx + gap, ny, nz, s, -(nx + gap / 2) * s, y0)); vid.S = R
B = kd((66, 31, 1100, 4350 / f.SHM ** .8, 0, 6, 34), 2 * W + 8, 1060, pal, 2); fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); o = Image.new('RGB', (2 * W + 8, 1060 + 2 * (HH + 8)), 'white')
def nad(im, txt): h = im.height; d = ImageDraw.Draw(im); b = d.textbbox((22, h - 54), txt, font=fb); d.rounded_rectangle((b[0] - 12, b[1] - 9, b[2] + 12, b[3] + 9), 8, fill=(255, 255, 255)); d.text((22, h - 54), txt, font=fb, fill=(25, 25, 28)); return im
o.paste(nad(B, pod), (0, 0))
for i, (c, txt) in enumerate((('r', 'Разрез вдоль: борт внутри пустой'), ('q', 'Пятка в разрезе: ячейки-пружинки'), ('v', 'Подошва без стельки, вид сверху'), ('s', 'Сбоку'))): o.paste(nad(P[c], txt), ((i % 2) * (W + 8), 1068 + (i // 2) * (HH + 8)))
o.save(out, quality=90)
