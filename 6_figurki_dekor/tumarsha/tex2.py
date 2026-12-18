import numpy as np
exec(open('tex.py').read().split('# В1:')[0])
# внутренний треугольник: компонента фона (ID 1/4) не касающаяся внешнего края
lab, n = ndimage.label(np.isin(ID, [1, 4]))
outer = set(np.unique(lab[ID == 1][:1])) 
edge = ndimage.binary_dilation(ID == 0, iterations=3)
bad = set(np.unique(lab[edge & (lab > 0)]))
INNER = np.isin(lab, [k for k in range(1, n + 1) if k not in bad])
INNER = ndimage.binary_fill_holes(INNER)          # с углами-орнаментами внутри
corner = INNER & (ID == 3); letters = ID == 4
BLACK, GREEN, GOLD, COP, GREY, GLOW = (28, 28, 32), (30, 135, 70), (205, 160, 45), (190, 112, 62), (160, 163, 168), (215, 232, 205)
def make(band, orn, tri, tric):
    c = np.zeros((H, W, 3)); c[ID == 1] = BLACK; c[ID == 2] = band; c[ID == 3] = orn
    c[INNER] = tri; c[corner] = tric; c[letters] = GLOW
    h = base + np.where((ID == 1) & ~INNER, weave() * 0.9, 0) + np.where(INNER & ~letters & ~corner, scales(3.0) * 0.8, 0)
    gl = np.where(INNER & ~letters, 0.9, 0.35)
    return shade(h, c, gl)
def r(a): return np.ascontiguousarray(a[::-1, ::-1])
A = make(GREEN, GOLD, COP, COP); B = make(GREEN, GOLD, GREY, COP); C = make(GOLD, GREEN, GREY, COP)
glow = letters.astype(float); g = ndimage.gaussian_filter(glow, 6) * 1.6 + glow
N1 = (A * 0.1).astype(float); N1[ID == 0] = (14, 14, 18); N1 += np.dstack([g * 120, g * 255, g * 200])
ims = [r(A), r(B), r(C), r(np.clip(N1, 0, 255).astype(np.uint8))]
names = ['А · треугольник медь, полоса зелёная', 'Б · треугольник серый шёлк, углы медь', 'В · полоса золото, треугольник серый', 'ночью — светится надпись']
S = 0.55; tw, th = int(W * S), int(H * S)
out = Image.new('RGB', (tw * 2 + 30, (th + 40) * 2 + 10), (245, 244, 240)); dr = ImageDraw.Draw(out)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
for i, (im, nm) in enumerate(zip(ims, names)):
    x = 10 + (i % 2) * (tw + 10); y = 10 + (i // 2) * (th + 40)
    out.paste(Image.fromarray(im).resize((tw, th), Image.LANCZOS), (x, y + 32)); dr.text((x, y + 4), nm, fill=(30, 30, 30), font=F)
out.save('tumarsha_moi_plastiki.png'); print(INNER.sum(), corner.sum())
