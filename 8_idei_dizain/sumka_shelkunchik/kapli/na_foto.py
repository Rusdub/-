"""Опора из файла печати поверх фото владельца (23.12.2026) и то же место без опоры. Сначала SUMKA=255 vhod_vid.py (даёт v1.bin, v2.bin), luch собрать из luch.c.
python3 na_foto.py фото.jpg выход.jpg"""
import numpy as np, subprocess, sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from PIL import Image, ImageDraw, ImageFont
u = 5.055; x0, y0, W, H = 400, 1080, 600, 880; C = np.array([601.5, 1288.]); O = np.array([41., 224., 16.])
# точки на фото: бусины края шапки, желобки чёрной стенки у стола и под бусинами
B = [(563,1240),(582,1278),(603,1320),(622,1363),(643,1405),(663,1448),(685,1494),(708,1540),(732,1590),(755,1635),(778,1686),(805,1738)]
N = [(490,1363),(505,1402),(522,1440),(540,1480),(555,1520),(574,1562),(593,1603),(611,1645),(630,1690),(650,1738),(674,1780)]
V = [(555,1265),(577,1303),(597,1343),(617,1385),(637,1428),(660,1470),(678,1517),(702,1562),(725,1608),(748,1655),(770,1703)]
G = [(68.8 - u * (i + .5) - .2, 251.8 - u * (i + .5) + .2) for i in range(11)]
X = np.array([(68.8 - u * i, 251.8 - u * i, 34.2) for i in range(12)] + [(*g, 0) for g in G] + [(*g, 32.3) for g in G] + [(78.9, 251.8, 34.2), (89., 251.8, 34.2)]); p = np.array(B + N + V + [(582,1190),(603,1147)], float)
def proj(q, X): Y = Ro.from_rotvec(q[:3]).apply(X - O) + [0, 0, np.exp(q[5])]; return Y[:, :2] / Y[:, 2:] * np.exp(q[6]) + C + q[3:5]
q = min((least_squares(lambda q: (proj(q, X) - p).ravel(), np.r_[a * 1.8, 0, 200, np.log(400.), np.log(2400.)], loss='soft_l1', f_scale=4, max_nfev=300) for a in np.random.default_rng(1).normal(size=(40, 3))), key=lambda r: r.cost).x
e = np.hypot(*(proj(q, X) - p).T); print('файл лёг на фото с ошибкой: средняя %.1f, наибольшая %.1f точки' % (e.mean(), e.max()))
R = Ro.from_rotvec(q[:3]).as_matrix(); eye = O - R.T @ np.array([0, 0, np.exp(q[5])])
def snim(sc, out, sp): subprocess.run(['./luch', sc, out, str(W), str(H), str(sp), 'P'] + ['%.6f' % a for a in [*eye, *R.ravel(), np.exp(q[6]), *(C + q[3:5]), x0, y0, 1.]], check=True)
S = np.fromfile('v2.bin', np.float32).reshape(-1, 11); S = S[S[:, 0] > 1.5]; T = np.zeros((2, 11), np.float32); T[:, 0] = 1; T[:, 1] = 5; T[0, 2:] = [-60, -60, -2.6, 300, -60, -2.6, 300, 320, -2.6]; T[1, 2:] = [-60, -60, -2.6, 300, 320, -2.6, -60, 320, -2.6]; np.vstack([S, T]).tofile('v5.bin')          # без телефона, на столе
snim('v1.bin', 'm.ppm', 0); m = np.array(Image.open('m.ppm'))[:, :, 0] == 7
# остаток ошибки (дисторсия телефона) убрать: плоскость стенки по проекции → по фото
E = np.array([(10.8, 194.8, 32.1), (10.8, 194.8, 0)]); a = np.vstack([proj(q, X[12:34]), proj(q, E)]) - (x0, y0); b = np.vstack([p[12:34], [(798, 1770), (716, 1828)]]) - (x0, y0)
h = least_squares(lambda h: ((np.c_[b, np.ones(len(b))] @ np.r_[h, 1].reshape(3, 3).T)[:, :2] / (np.c_[b, np.ones(len(b))] @ np.r_[h, 1].reshape(3, 3).T)[:, 2:] - a).ravel(), [1, 0, 0, 0, 1, 0, 0, 0], x_scale=[1, 1, 100, 1, 1, 100, 1e-3, 1e-3]); print('после выравнивания: средняя %.1f точки' % np.hypot(*h.fun.reshape(-1, 2).T).mean())
m = np.array(Image.fromarray((m * 255).astype(np.uint8)).transform((W, H), Image.PERSPECTIVE, list(h.x), Image.BILINEAR)) / 255.
f = np.array(Image.open(sys.argv[1]).convert('RGB')).astype(float)[y0:y0 + H, x0:x0 + W]; m = (.55 * m)[:, :, None]; Image.fromarray((f * (1 - m) + np.array([40, 170, 235]) * m).astype(np.uint8)).save('nalozh.png')
snim('v5.bin', 'p5.ppm', 3)
D = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; f1 = ImageFont.truetype(D, 30); f2 = ImageFont.truetype(D, 20); TOP = 100; o = Image.new('RGB', (W * 2 + 14, TOP + H), (34, 36, 42)); d = ImageDraw.Draw(o)
for i, (a, b, c, g) in enumerate([('ТВОЁ ФОТО', 'голубое — опора, её вынимаешь', (120, 200, 255), 'nalozh.png'), ('БЕЗ ОПОРЫ, СО СПИНКОЙ', 'верх открыт; чёрное в глубине — спинка', (150, 235, 150), 'p5.ppm')]):
    x = i * (W + 14); d.text((x + 14, 12), a, font=f1, fill='white'); d.text((x + 14, 58), b, font=f2, fill=c); o.paste(Image.open(g), (x, TOP))
x = W + 14; d.line([(x + 96, TOP + 668), (x + 196, TOP + 478)], fill=(20, 120, 40), width=13); d.polygon([(x + 214, TOP + 443), (x + 214, TOP + 500), (x + 166, TOP + 474)], fill=(20, 120, 40))
d.text((x + 16, TOP + 676), 'ВХОД', font=ImageFont.truetype(D, 34), fill=(20, 120, 40)); d.text((x + 16, TOP + 718), 'сюда идёт\nтелефон', font=f2, fill=(20, 120, 40)); o.save(sys.argv[2], quality=91)
