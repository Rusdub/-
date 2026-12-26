"""Слипон с опорой PLA в носке: python3 vid_opora.py файл.gcode выход.jpg; STOPA, NOSOK, LEV — как у файла. Зелёное — PLA, вынимается."""
import os, sys, numpy as np; S = os.environ.setdefault('VID', '/tmp/claude-0/s/129253375569/scratchpad/slip/p/vid/'); fn, out = sys.argv[1:3]; sys.argv = ['vid.py', 'x', '0']
import vid, vid_gcode as vg, forma as f
from PIL import Image, ImageDraw, ImageFont
P4 = vid.PAL['4']; vid.PAL['6'] = ((.25, .62, .20, .08), P4[0], P4[1], P4[2]); vid.S = S; os.path.exists(S + 'svet') or os.symlink(os.path.dirname(S.rstrip('/')) + '/svet', S + 'svet')
A0 = vg.niti(fn); K = f.K; W, H = 900, 640; VI = dict(vid.VI); VI['k'] = (70, 42, 400, 2100, 0, 60, 62)
kd = lambda v, w=W, h=H: vid.kadr((v[0], v[1], v[2] * K, v[3]) + tuple(q * K for q in v[4:]), w, h, '6', 2)
def ob(A): vg.niti = lambda _: A.copy(); vg.obem(fn, .3); q = open(S + 'dim').read().split(); n = [int(a) for a in q[:3]]; return np.fromfile(S + 'f.bin', np.int8).reshape(n[2], n[1], n[0]), [float(a) for a in q[3:]]
F, _ = ob(A0[A0[:, 7] != 1]); R = [(kd((62, 27, 900, 2550, 12, -4, 38)), 'Готовый, опора вынута'), (kd((-116, 20, 900, 2900, 0, -20, 42)), 'Пятка и петля')]
F, (s, x0, y0) = ob(A0); R.append((kd((-90, 38, 900, 2600, 0, -10, 40)), 'Со стола: опора внутри носка')); G = F.copy(); G[:, :, int((-6 * K - x0) / s):] = -127; G.tofile(S + 'f.bin'); R.append((kd((8, 16, 900, 2700, 0, 0, 40)), 'Разрез вдоль, зелёное - опора PLA')); R.append((kd((8, 10, 420, 2500, 0, 60, 12)), 'Стелька на расширенных ячейках'))
F, _ = ob(A0[A0[:, 7] == 1]); R.append((kd((-60, 25, 900, 2600, 0, 40, 40)), 'Опора отдельно, две половинки'))
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); o = Image.new('RGB', (2 * W + 8, 3 * (H + 8)), 'white')
for i, (im, t) in enumerate(R): o.paste(im, ((i % 2) * (W + 8), (i // 2) * (H + 8))); ImageDraw.Draw(o).text(((i % 2) * (W + 8) + 20, (i // 2) * (H + 8) + H - 50), t, font=fb, fill=(20, 20, 24))
o.save(out, quality=90)
