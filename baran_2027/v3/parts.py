import numpy as np, subprocess
from PIL import Image, ImageDraw, ImageFont
d = np.load('ram3.npz'); L = d['L']; H = d['H']; P = 0.5
z = np.arange(L.shape[2]) * P
legs_only = L.copy(); legs_only[:, :, z > 34] = 0
p1 = legs_only                                                  # база + ноги
low = L.copy(); low[H] = 0; low[:, :, (z <= 34) | (z >= 62)] = 0
p2 = low[:, :, ::-1]                                            # низ тела вверх ногами (срез на столе)
up = L.copy(); up[H] = 0; up[:, :, z < 62] = 0                  # верх с головой
hr = np.where(H, L, 0); yc = L.shape[1] // 2
h1 = np.transpose(hr[:, yc:, :], (0, 2, 1))                     # левый рог: плоской стороной вниз
h2 = np.transpose(hr[:, :yc, :][:, ::-1, :], (0, 2, 1))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
tiles = []
for name, A in (('1. База + ноги', p1), ('2. Низ тела\n(вверх ногами)', p2), ('3. Верх + голова + шарф', up), ('4-5. Рога плашмя', h1)):
    nz = np.argwhere(A > 0); lo, hi = nz.min(0), nz.max(0) + 1
    A = A[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]
    np.savez_compressed('part.npz', L=A)
    subprocess.run(['python3', 'rend.py', '-0.55', 'pt.png', 'part.npz'], check=True)
    im = Image.open('pt.png').resize((500, 500)); dr = ImageDraw.Draw(im); dr.multiline_text((14, 10), name, fill=(240, 240, 240), font=font)
    tiles.append(im)
c = Image.new('RGB', (1000, 1000)); [c.paste(t, ((i % 2) * 500, (i // 2) * 500)) for i, t in enumerate(tiles)]; c.save('parts.png')
