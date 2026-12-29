"""Абажур из файла печати на фото корпуса владельца: python3 na_foto.py фото абажур.gcode выход.jpg cx y_посадки пикс_на_мм r,g,b [поля слева, сверху]"""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v, numpy as np
from PIL import Image, ImageOps, ImageFilter
p = v.p; f = ImageOps.exif_transpose(Image.open(A[1])).convert('RGB'); cx, y0, k = map(float, A[4:7]); c = tuple(map(float, A[7].split(','))); L, T = map(int, A[8].split(','))
p.MAT['sh'] = (*c, .03, .45, .3); p.MAT['bel'] = (.9, .9, .9, 0, .1, .1); p.IDX.update({q: i for i, q in enumerate(p.MAT)})
o = v.seg(A[2], 128., 128.); W, H = int(250 * k), int(185 * k); D = 620.; q = v.sob(o, np.full(len(o), p.IDX['sh']))
im = lambda fon, spp: np.asarray(p.snimok(q, (0, -D, 45), (0, 0, 80), D * k, W, H, spp, (), .95, 5.0, fon, fon, gl=45000).convert('RGB')).astype(float)
R = im((.02, .02, .02), 24); G = im((.0, 1.6, .0), 8)
a = 1 - np.clip((G[..., 1] - G[..., 0] * .8 - 60) / 100, 0, 1); a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8))) / 255.
ys = np.where(a[:, W // 2 - 20:W // 2 + 20].mean(1) > .5)[0]; print('маска', a.mean(), 'строки', ys.min(), ys.max(), W, H)
Image.fromarray(R.astype(np.uint8)).save(A[3] + '_r.png'); Image.fromarray((a * 255).astype(np.uint8)).save(A[3] + '_a.png')
# поле слева и сверху — продолжение фона, размытое
F = np.asarray(f); hh = len(F); kol = np.median(F[:, :14], 1); y1, y2 = map(int, A[9].split(',')) if len(A) > 9 else (0, 0)      # y1,y2 — где корпус касается левого края: фон берём выше и ниже
if y2: kol[y1:y2] = kol[y1 - 60:y1].mean(0) + (kol[y2:y2 + 60].mean(0) - kol[y1 - 60:y1].mean(0)) * np.clip((np.arange(y1, y2) - (y1 + (y2 - y1) * .93)) / 40, 0, 1)[:, None]
P = np.pad(F, ((T, 0), (0, 0), (0, 0)), 'symmetric'); kol = np.r_[kol[:T][::-1], kol]; P = np.concatenate([np.repeat(kol[:, None].astype(np.uint8), L, 1), P], 1); B = Image.fromarray(P); bl = B.filter(ImageFilter.GaussianBlur(26)); m = np.zeros(P.shape[:2], np.uint8); m[:T] = 255; m[:, :L] = 255; B.paste(bl, (0, 0), Image.fromarray(m))
O = np.asarray(B).astype(float); X = int(L + cx - W / 2); Y = int(T + y0 - ys.max())
u = np.linspace(-1, 1, W); sv = np.interp(u, [-1, -.75, 0, .7, .93, 1], [.42, .55, .82, 1.02, 1.25, 1.35]); R = np.clip(R * sv[None, :, None], 0, 255)      # окно справа
ya, xa = max(0, -Y), max(0, -X); yb, xb = min(H, O.shape[0] - Y), min(W, O.shape[1] - X); aa = a[ya:yb, xa:xb, None]; S = O[Y + ya:Y + yb, X + xa:X + xb]; S[:] = S * (1 - aa) + R[ya:yb, xa:xb] * aa
Image.fromarray(O.astype(np.uint8)).save(A[3], quality=93); print(O.shape, X, Y)
