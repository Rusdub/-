"""G-code → картинка того, что выдавят сопла (поддержки серым полупрозрачно не рисуем — только фигурка).
python3 gcview.py file.gcode out.png "rgb0,rgb1,rgb2,rgb3" """
import sys, re, numpy as np
from PIL import Image
path, out = sys.argv[1], sys.argv[2]
cols = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in sys.argv[3].split(',')]
segs = []; t = 0; x = y = z = e = 0.0; typ = ''; rel = False
for ln in open(path, encoding='utf-8', errors='ignore'):
    if ln.startswith(';TYPE:'): typ = ln[6:].strip(); continue
    if ln[0] == 'T' and ln[1:2].isdigit(): t = int(ln[1:].split()[0]); continue
    if ln.startswith('M83'): rel = True
    if ln.startswith('M82'): rel = False
    if not (ln.startswith('G1') or ln.startswith('G0')):
        if ln.startswith('G92'):
            m = re.search(r'E([-\d.]+)', ln); e = float(m.group(1)) if m else e
        continue
    d = dict((k, float(v)) for k, v in re.findall(r'([XYZE])([-\d.]+)', ln.split(';')[0]))
    nx, ny, nz = d.get('X', x), d.get('Y', y), d.get('Z', z)
    ext = False
    if 'E' in d:
        de = d['E'] if rel else d['E'] - e
        ext = de > 0; e = e + d['E'] if rel else d['E']
    if ext and typ not in ('SUPPORT', 'SUPPORT-INTERFACE', 'SKIRT', 'PRIME-TOWER') and ln.startswith('G1'):
        segs.append((x, y, nx, ny, nz, t))
    x, y, z = nx, ny, nz
S = np.array(segs)
L = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]); n = np.maximum(1, (L / 0.08).astype(int))
idx = np.repeat(np.arange(len(S)), n); k = np.concatenate([np.arange(m) / m for m in n])
P = np.c_[S[idx, 0] + (S[idx, 2] - S[idx, 0]) * k, S[idx, 1] + (S[idx, 3] - S[idx, 1]) * k, S[idx, 4]]; T = S[idx, 5].astype(int)
c = P.mean(0)
imgs = []
for az in (0, 90, 180, 270):
    a = np.radians(az); dvec = np.array([np.sin(a), -np.cos(a)]); uvec = np.array([np.cos(a), np.sin(a)])
    q = P[:, :2] - c[:2]; dep = q @ dvec; u = q @ uvec; v = P[:, 2]
    px = 0.05; W = 440; H = 560
    iu = (u / px + W / 2).astype(int); iv = (H - 20 - v / px).astype(int)
    ok = (iu >= 0) & (iu < W) & (iv >= 0) & (iv < H)
    zb = np.full((H, W), -1e9); col = np.zeros((H, W, 3));
    o = np.argsort(dep[ok]); I, J, D, TT = iv[ok][o], iu[ok][o], dep[ok][o], T[ok][o]
    for di in range(-2, 2):                              # высота слоя ≈ 0,2 мм
        for dj in (-1, 0, 1):
            ii, jj = np.clip(I + di, 0, H - 1), np.clip(J + dj, 0, W - 1)
            upd = D >= zb[ii, jj]; zb[ii[upd], jj[upd]] = D[upd]; col[ii[upd], jj[upd]] = np.array(cols)[TT[upd]]
    sh = np.ones((H, W))
    m = zb > -1e8
    gy, gx = np.gradient(np.where(m, zb, np.nan))       # освещение по глубине
    sh = np.clip(0.75 - 0.25 * np.nan_to_num(gx) / px * 0.05 + 0.25 * np.nan_to_num(-gy) / px * 0.05 + 0.25, 0.45, 1.15)
    img = np.where(m[..., None], np.clip(col * sh[..., None], 0, 255), 150).astype(np.uint8)
    imgs.append(Image.fromarray(img))
o = Image.new('RGB', (W * 4, H)); [o.paste(im, (W * i, 0)) for i, im in enumerate(imgs)]
o.save(out); print(out, len(S), 'отрезков')
