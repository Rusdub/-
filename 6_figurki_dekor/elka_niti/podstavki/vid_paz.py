"""Вид для владельца по нитям из файлов: ёлка на подставке, как ставится, разрез паза. python3 vid_paz.py подставка.gcode выход.jpg [путей=24] [цвет=med]"""
import sys, os, math, numpy as np
import podstavki as p, vid, gen_podstavka as g
from PIL import Image, ImageDraw, ImageFont
fn, out = sys.argv[1:3]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24; col = sys.argv[4] if len(sys.argv) > 4 else 'med'; HF = g.HF; HERE = os.path.dirname(os.path.abspath(__file__))
q = vid.niti(fn); S = np.c_[q, np.full(len(q), p.IDX[col])].astype(np.float32); E = p.elka(HF); v = vid.niti(HERE + '/../Elka_kak_na_video_1_VERH_slot1_PLA_shelk.gcode', vid.STYK + HF); V = np.c_[v, np.full(len(v), p.IDX['elka'])].astype(np.float32)
def razrez(Q, f):
    """Оставить половину за плоскостью через ось и угол f, нити на плоскости обрезать."""
    n = np.array([-math.sin(f), math.cos(f)], np.float32); a = Q[:, 0] * n[0] + Q[:, 1] * n[1]; b = Q[:, 3] * n[0] + Q[:, 4] * n[1]; k = (a < 0) | (b < 0); Q, a, b = Q[k].copy(), a[k], b[k]
    m = a > 0; t = a[m] / (a[m] - b[m]); Q[m, 0] += t * (Q[m, 3] - Q[m, 0]); Q[m, 1] += t * (Q[m, 4] - Q[m, 1]); m = b > 0; t = b[m] / (b[m] - a[m]); Q[m, 3] += t * (Q[m, 0] - Q[m, 3]); Q[m, 4] += t * (Q[m, 1] - Q[m, 4]); return Q
f = g.OS[4]; u, n = np.array([math.cos(f), math.sin(f)]), np.array([-math.sin(f), math.cos(f)]); c = u * 107; e = c + n * 190 + u * 18; L = E.copy(); L[:, 2] += 42
K = [(np.vstack([S, E, V]), (0, -1500, 420), (0, 0, 272), 3.35, 640, 1010, 'Ёлка на подставке'),
     (np.vstack([S, L]), (0, -560, 330), (0, 0, 52), 1.72, 960, 500, 'Ставится сверху, прямо'),
     (np.vstack([razrez(S, f), razrez(E, f)]), (e[0], e[1], 82), (c[0], c[1], 52), 2.9, 960, 500, 'Разрез паза: борт снаружи, язычок изнутри')]
I = []
for Q, eye, look, fo, W, H, t in K:
    im = p.snimok(Q, eye, look, fo * W, W, H, spp); d = ImageDraw.Draw(im); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26); b = d.textbbox((18, 14), t, font=F); d.rectangle((b[0] - 8, b[1] - 6, b[2] + 8, b[3] + 6), fill='white'); d.text((18, 14), t, font=F, fill='black'); I.append(im); print(t, len(Q), flush=True)
o = Image.new('RGB', (1610, 1010), 'white'); o.paste(I[0], (0, 0)); o.paste(I[1], (650, 0)); o.paste(I[2], (650, 510)); o.save(out, quality=92); print(o.size)
