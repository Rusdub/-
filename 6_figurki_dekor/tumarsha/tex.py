import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
d = np.load('zb.npz'); Z, ID = d['Z'], d['ID']; P = 4.0
H, W = Z.shape; yy, xx = np.mgrid[0:H, 0:W] / P          # мм
COL = {1: (58, 60, 66), 2: (40, 170, 170), 3: (212, 168, 70), 4: (190, 235, 215)}
def shade(h, col, gloss=0.4, night=None):
    gy, gx = np.gradient(h * P)
    n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.5, -0.6, 0.62]); L /= np.linalg.norm(L)
    df = np.clip((n * L).sum(2), 0, 1); hv = L + [0, 0, 1]; hv /= np.linalg.norm(hv)
    sp = np.clip((n * hv).sum(2), 0, 1) ** 30 * gloss[..., None][..., 0] if np.ndim(gloss) else np.clip((n * hv).sum(2), 0, 1) ** 30 * gloss
    img = col * (0.28 + 0.8 * df[..., None]) + 255 * sp[..., None]
    img[ID == 0] = (236, 234, 228)
    return np.clip(img, 0, 255).astype(np.uint8)
def basecol():
    c = np.zeros((H, W, 3))
    for k, v in COL.items(): c[ID == k] = v
    return c
body = ID == 1
def weave(pitch=3.0):
    # звёздное плетение: три семейства нитей 0/60/120°, с переплетением
    h = np.zeros((H, W)); lab = np.zeros((H, W), int)
    for i, a in enumerate((0, 60, 120)):
        t = np.radians(a); u = xx * np.cos(t) + yy * np.sin(t); w = -xx * np.sin(t) + yy * np.cos(t)
        ph = (u / pitch) % 1; band = np.abs(ph - .5) < .32
        over = 0.35 + 0.35 * np.sin(w / pitch * np.pi + i * 2.1)
        prof = np.cos((ph - .5) / .32 * np.pi / 2).clip(0) * 0.55 + over
        prof[~band] = 0; upd = prof > h; h[upd] = prof[upd]; lab[upd] = i + 1
    return h
def scales(r=4.0):
    h = np.zeros((H, W)); row = np.floor(yy / (r * .8)); off = (row % 2) * r
    cx = (np.floor((xx + off) / (2 * r)) * 2 * r + r - off); cy = row * r * .8
    dd = np.hypot(xx - cx, (yy - cy) * 1.0)
    h = (1 - (dd / (r * 1.05)).clip(0, 1)) * 0.6 + ((yy - cy) / (r * .8)).clip(0, 1) * .5
    return h
def beads(mask_ids, D=3.2, src=None):
    h = np.zeros((H, W)); c = np.zeros((H, W, 3)) + 30
    rs = D * np.sqrt(3) / 2; row = np.floor(yy / rs + .5); off = (row % 2) * D / 2
    cx = np.floor((xx - off) / D + .5) * D + off; cy = row * rs
    dd = np.hypot(xx - cx, yy - cy); px = np.clip((cx * P).astype(int), 0, W - 1); py = np.clip((cy * P).astype(int), 0, H - 1)
    cid = ID[py, px]; inside = dd < D * .47
    sel = inside & np.isin(cid, mask_ids)
    h[sel] = np.sqrt((D * .47) ** 2 - dd[sel] ** 2)
    for k, v in COL.items(): c[sel & (cid == k)] = v
    return h, c, sel
base = Z.copy(); base[ID == 0] = 0
lay = Z.copy()
# В1: плетение + рельеф
h1 = base + np.where(body, weave() * 0.9, 0) + np.where(ID >= 2, np.sin(yy * P / 1.6 * np.pi) * 0.02, 0)
v1 = shade(h1, basecol(), 0.5)
# В2: чешуя + бисер на орнаменте
c2 = basecol(); hb, cb, sb = beads([3], 2.2)
h2 = base + np.where(body, scales(), 0); h2[sb & (ID == 3)] += hb[sb & (ID == 3)]
v2 = shade(h2, c2, 0.6)
# В3: всё бисером
hb, cb, sb = beads([1, 2, 3, 4], 3.2)
h3 = np.where(ID > 0, Z.max() - 1.5, 0) + hb; h3[ID > 0] = np.where(sb, h3, Z.max() - 2.2)[ID > 0]
v3 = shade(h3, np.where(sb[..., None], cb, 20), 0.8)
# ночь (В1): светится только надпись
glow = (ID == 4).astype(float); g = ndimage.gaussian_filter(glow, 6) * 1.6 + glow
n1 = (v1 * 0.12).astype(float); n1[ID == 0] = (14, 14, 18)
n1 += np.dstack([g * 120, g * 255, g * 200]); n1 = np.clip(n1, 0, 255).astype(np.uint8)
ims = [np.ascontiguousarray(a[::-1, ::-1]) for a in (v1, v2, v3, n1)]; names = ['1 · звёздное плетение + рельеф', '2 · чешуя + бисер', '3 · весь бисер 3,2 мм', 'вариант 1 ночью — светится надпись']
S = 0.55; tw, th = int(W * S), int(H * S)
out = Image.new('RGB', (tw * 2 + 30, (th + 40) * 2 + 10), (245, 244, 240)); dr = ImageDraw.Draw(out)
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except: F = None
for i, (im, nm) in enumerate(zip(ims, names)):
    x = 10 + (i % 2) * (tw + 10); y = 10 + (i // 2) * (th + 40)
    out.paste(Image.fromarray(im).resize((tw, th), Image.LANCZOS), (x, y + 32)); dr.text((x, y + 2), nm, fill=(30, 30, 30), font=F)
out.save('/home/user/-/6_figurki_dekor/tumarsha_varianty.png'); print(out.size)
