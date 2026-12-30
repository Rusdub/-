"""Вид (эскиз формы) лампы с витым корпусом по картинке владельца: python3 vid.py выход.jpg картинка.jpg
Абажур — настоящими нитями из готового файла, корпус — по форме (ещё не файл печати)."""
import sys, os, math, numpy as np
A = sys.argv; sys.argv = ['x', 'y']; T = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [T + '/../lampy_10', T + '/../lampy_4']
import vid_g as V; p = V.p
from scipy.interpolate import PchipInterpolator as PCH
from PIL import Image, ImageDraw, ImageFont
H, NR, AMP = 215., 34, 3.8                                  # корпус до начала крыши, рёбер, глубина рёбер
R = PCH([0, 10, 32, 65, 108, 134, 152, 174, 195, 215], [55, 58, 61, 53, 33, 28.5, 36, 51, 58, 56.5])
TOP = 20.; ZT = H + 3.                        # крыша под 36° от стола до горлышка
def faza(z): q = np.clip((z - 40.) / 150., 0, 1); return math.radians(150.) * q * q * (3 - 2 * q)
for k, c in (('x_b', (.012, .07, .36)), ('x_g', (.86, .62, .012)), ('x_br', (.30, .17, .05)), ('x_gr', (.34, .34, .36))): p.MAT[k] = (*c, .0, .28, .45)
p.IDX.update({k: i for i, k in enumerate(p.MAT)})
Q = []; DZ = .6; n = 900; t = np.linspace(0, 2 * math.pi, n + 1); area = 0.
for k in range(int((ZT + 22) / DZ)):
    z = (k + .5) * DZ
    r0 = float(R(z)) if z <= H else (56.5 if z <= H + 3. else 9.); a = AMP * min(1., r0 / 45.) * (1. if z <= H else 0.)
    c = np.cos(NR * (t - faza(z))); wz = (k // 5) % 2
    zub = .55 * np.abs((((t * r0 / 3.4) + .5 * wz) % 1) * 2 - 1) - .27
    if z > ZT + 14: r0, a = TOP, 0.                        # резьба горлышка
    r = r0 + a * (np.abs((c + 1) / 2) ** .6 * 2 - 1) + zub
    w = min(1., max(0., (z - 45.) / 30.)) * min(1., max(0., (188. - z) / 30.)); yel = c < -1 + 1.35 * w
    x, y = r * np.cos(t), r * np.sin(t); m = np.where(yel[:-1] & (z <= H), p.IDX['x_g'], p.IDX['x_b' if z <= H + 3 else 'x_br'])
    Q.append(np.c_[x[:-1], y[:-1], np.full(n, z + 4.), x[1:], y[1:], np.full(n, .44), np.full(n, .4), m])
    area += np.hypot(np.diff(r0 * np.cos(t) + a * np.c_[c][:, 0] * np.cos(t)), np.diff(r0 * np.sin(t) + a * c * np.sin(t))).sum() * DZ
Q = np.vstack(Q).astype(np.float32)
base = []                                                   # общая подставка Ø138
for k in range(14):
    q = 62 * np.c_[np.cos(t), np.sin(t)]; base.append(np.c_[q[:-1], np.full(n, -22 + k * 2.), q[1:], np.full(n, 1.3), np.full(n, 1.2), np.full(n, p.IDX['x_br'])])
lid = []
for k in range(8):
    for rr in np.arange(10., 57.5, .9): q = rr * np.c_[np.cos(t), np.sin(t)]; lid.append(np.c_[q[:-1], np.full(n, H + 4 + k * .4), q[1:], np.full(n, .46), np.full(n, .3), np.full(n, p.IDX['x_gr'])])
sh = V.niti(T + '/../lampy_10/Lampy_abazhur_otkrytyi_D200_slot4_zoloto_PETG.gcode', {0: 'x_g', 1: 'x_g', 2: 'x_g', 3: 'x_g'}, 128., 128.); sh[:, 2] += ZT + 24.
Q = np.vstack([Q, np.vstack(base).astype(np.float32), np.vstack(lid).astype(np.float32), sh.astype(np.float32)])
top = ZT + 24 + 140; im = p.snimok(Q, (0, -1500, 420), (0, 0, (top - 22) / 2), 3.6 * 860, 860, 1140, 40, (), .95, 5.0, (.012, .012, .014), (.02, .018, .016)).convert('RGB')
ref = Image.open(A[2]).convert('RGB'); ref = ref.resize((int(ref.width * 1140 / ref.height), 1140))
o = Image.new('RGB', (ref.width + 870, 1200), 'white'); o.paste(ref, (0, 60)); o.paste(im, (ref.width + 10, 60)); d = ImageDraw.Draw(o)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 36); d.text((20, 10), 'твоя картинка', font=f, fill=(20, 20, 20)); d.text((ref.width + 30, 10), 'что получится', font=f, fill=(20, 20, 20))
o.save(A[1], quality=92)
print('корпус %.0f мм, шире всего Ø%.0f, талия Ø%.0f; площадь стенки %.0f см²; всего лампа %.0f мм' % (H, 2 * 61 + 2 * AMP, 2 * 28.5, area / 100, top + 22))
