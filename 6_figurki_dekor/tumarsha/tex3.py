import numpy as np
exec(open('tex2.py').read().split('def r(a)')[0].replace("out.save", "#"))
LID = ndimage.binary_fill_holes((ID >= 2) | INNER)
c = np.zeros((H, W, 3)); c[ID == 1] = BLACK; c[ID == 2] = GREEN; c[ID == 3] = GOLD; c[INNER] = BLACK; c[corner] = GOLD; c[letters] = GLOW
hl = base + np.where(INNER & ~letters & ~corner, scales(3.0) * 0.8, 0)
gl = np.where(INNER & ~letters & ~corner, 0.7, 0.35)
lid = shade(hl, c, gl); lid[~LID] = (236, 234, 228)
hb = base + np.where((ID == 1) & ~INNER, weave() * 0.9, 0) + np.where(INNER & ~letters & ~corner, scales(3.0) * 0.8, 0)
full = shade(hb, c, gl)
glow = letters.astype(float); g = ndimage.gaussian_filter(glow, 6) * 1.6 + glow
N1 = (full * 0.1).astype(float); N1[ID == 0] = (14, 14, 18); N1 += np.dstack([g * 120, g * 255, g * 200])
r = lambda a: np.ascontiguousarray(a[::-1, ::-1])
ims = [r(lid), r(full), r(np.clip(N1, 0, 255).astype(np.uint8))]
names = ['крышка отдельно', 'крышка на коробке', 'ночью']
S = 0.5; tw, th = int(W * S), int(H * S)
out = Image.new('RGB', (tw * 3 + 40, th + 50), (245, 244, 240)); dr = ImageDraw.Draw(out)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
for i, (im, nm) in enumerate(zip(ims, names)):
    x = 10 + i * (tw + 10)
    out.paste(Image.fromarray(im).resize((tw, th), Image.LANCZOS), (x, 40)); dr.text((x, 10), nm, fill=(30, 30, 30), font=F)
out.save('tumarsha_kryshka_final.png')
