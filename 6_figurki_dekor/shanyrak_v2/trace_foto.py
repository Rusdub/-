"""Контуры мандалы — прямо с фото владельца (mandala_foto.jpg, левый диск): классы цвета → полигоны в мм."""
import numpy as np, colorsys
from PIL import Image, ImageFilter
from scipy import ndimage as nd
CXp, CYp, RP = 341.0, 380.3, 306.0
UP = 4
im = Image.open('mandala_foto.jpg').convert('RGB')
box_ = (int(CXp - RP - 2), int(CYp - RP - 2), int(CXp + RP + 2), int(CYp + RP + 2))
c = im.crop(box_).resize(((box_[2] - box_[0]) * UP, (box_[3] - box_[1]) * UP), Image.BICUBIC).filter(ImageFilter.MedianFilter(5))
a = np.asarray(c).astype(float) / 255
mx = a.max(2); mn = a.min(2); v = mx; s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
hue = np.zeros_like(v)
d = np.maximum(mx - mn, 1e-6)
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
L = np.zeros(v.shape, np.uint8)                        # 0 чёрный, 1 зелёный, 2 белый, 3 золото
green = (hue > 90) & (hue < 200) & (s > 0.20) & (v > 0.10)          # тёмная зелень в тени — тоже зелёный
gold = (hue > 25) & (hue < 75) & (s > 0.17) & (v > 0.30)
white = (s < 0.17) & (v > 0.62)            # бледное золото (блики) — золото, белое — только белые полосы
L[green] = 1; L[white] = 2; L[gold] = 3
# чистка: мода в окне
out = np.zeros_like(L); best = np.zeros(L.shape)
for k in range(4):
    cnt = nd.uniform_filter((L == k).astype(float), 3)
    sel = cnt > best; out[sel] = k; best[sel] = cnt[sel]
L = out
H, W_ = L.shape; yy, xx = np.mgrid[0:H, 0:W_]
cx, cy = (CXp - box_[0]) * UP, (CYp - box_[1]) * UP
rr = np.hypot(xx - cx, yy - cy) / (RP * UP)
L[rr > 1] = 255
np.save('foto_labels.npy', L)
pal = np.array([(28, 28, 30), (40, 125, 75), (230, 240, 235), (212, 170, 60)], np.uint8)
img = np.full(L.shape + (3,), 245, np.uint8); m = L < 4; img[m] = pal[L[m]]
Image.fromarray(img).resize((W_ // 2, H // 2)).save('foto_labels.png')
print(L.shape, [(k, round((L == k).mean(), 3)) for k in range(4)])
