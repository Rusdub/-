"""Разрез щитка по нитям файла: плоско на столе и согнутый в петлях."""
import numpy as np, math
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
V = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/V.npy'); q, n = ndimage.label(V); s = ndimage.sum(V, q, range(1, n + 1)); ids = [i + 1 for i in np.argsort(-s)[:11]]; ids.sort(key=lambda i: np.nonzero((q == i).any((0, 1)))[0].mean())
c = [122 - 55 - (5 - k) * 7.843 for k in range(11)]; ax = [(c[k] + c[k + 1]) / 2 for k in range(10)]
sec = []
for i in ids: m = q[:, 990:1010] == i; sec.append(np.stack([ndimage.binary_closing(z, iterations=2) for z in m])[:, 9 if 1 else 0])
im = Image.new('RGB', (1500, 800), (238, 238, 234)); D = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); K = 14
def draw(ang, oy):
    a = [0] * 11; J = {5: (0, 0, c[5])}
    for k in range(6, 11): a[k] = a[k - 1] + ang[k - 1]
    for k in range(4, -1, -1): a[k] = a[k + 1] - ang[k]
    def T(k, x, z): X0, Z0, cx = J[k]; return X0 + (x - cx) * math.cos(a[k]) + z * math.sin(a[k]), Z0 - (x - cx) * math.sin(a[k]) + z * math.cos(a[k])
    for k in range(6, 11): X, Z = T(k - 1, ax[k - 1], 0); J[k] = (X, Z, ax[k - 1])
    for k in range(4, -1, -1): X, Z = T(k + 1, ax[k], 0); J[k] = (X, Z, ax[k])
    for k in range(11):
        zz, xx = np.nonzero(sec[k]); col = (196, 24, 28) if k % 2 else (90, 90, 96)
        for z, x in zip(zz, xx): X, Z = T(k, (x + .5) / 10, z * .2 + .1 - 2.6); D.rectangle((750 + X * K - 1, oy - Z * K - 1.7, 750 + X * K + 1, oy - Z * K + 1.7), fill=col)
draw([0] * 10, 150); draw([math.radians(v) for v in (15, 12, 10, 7, 3, 3, 7, 10, 12, 15)], 370)
D.text((30, 20), 'На столе: плоский', font=f, fill=(30, 30, 30)); D.text((30, 250), 'На ноге: согнулся в петлях', font=f, fill=(30, 30, 30)); D.text((30, 745), 'Разрез поперёк щитка, по ниткам из файла', font=f, fill=(90, 90, 90)); im.save('vid_petli.png')
