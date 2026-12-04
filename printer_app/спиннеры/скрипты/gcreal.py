"""G-code → «как будет после печати»: всё, что выдавят сопла, перевёрнуто лицом вверх (лицо печатается на столе),
бусины 0,4×0,2 мм, свет, блик PETG, тень на столе. python3 gcreal.py in.gcode out.png cols [elev] [px_mm] [crop x0,y0,x1,y1]"""
import sys, re, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
path, out = sys.argv[1], sys.argv[2]
cols = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in sys.argv[3].split(',')], float)
ELEV = float(sys.argv[4]) if len(sys.argv) > 4 else 58.0
PX = float(sys.argv[5]) if len(sys.argv) > 5 else 0.06
CROP = [float(v) for v in sys.argv[6].split(',')] if len(sys.argv) > 6 else None

segs = []; t = 0; x = y = z = e = 0.0; typ = ''; rel = False
for ln in open(path, encoding='utf-8', errors='ignore'):
    if ln.startswith(';TYPE:'): typ = ln[6:].strip(); continue
    if ln[:1] == 'T' and ln[1:2].isdigit(): t = int(ln[1:].split()[0]); continue
    if ln.startswith('M83'): rel = True
    if ln.startswith('M82'): rel = False
    if ln.startswith('G92'):
        m = re.search(r'E([-\d.]+)', ln); e = float(m.group(1)) if m else e; continue
    if not ln.startswith('G1'): continue
    d = dict((k, float(v)) for k, v in re.findall(r'([XYZE])([-\d.]+)', ln.split(';')[0]))
    nx, ny, nz = d.get('X', x), d.get('Y', y), d.get('Z', z)
    ext = False; de = 0
    if 'E' in d:
        de = d['E'] if rel else d['E'] - e; ext = de > 0; e = e + d['E'] if rel else d['E']
    ll = ((nx - x) ** 2 + (ny - y) ** 2) ** 0.5
    if ext and de / max(ll, 1e-6) > 0.012 and typ and typ not in ('SUPPORT', 'SUPPORT-INTERFACE', 'SKIRT', 'PRIME-TOWER') and (nx != x or ny != y):
        segs.append((x, y, nx, ny, nz, t))
    x, y, z = nx, ny, nz
S = np.array(segs)
# только фигурки: всё за пределами внешних стенок (линия прочистки и т. п.) — прочь
mx = np.maximum(S[:, 0], S[:, 2]); mn = np.minimum(S[:, 0], S[:, 2]); my = np.maximum(S[:, 1], S[:, 3]); mny = np.minimum(S[:, 1], S[:, 3])
lo = np.percentile(np.c_[mn, mny], 0.2, axis=0) - 1; hi = np.percentile(np.c_[mx, my], 99.8, axis=0) + 1
ln_ = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1])
sh_ = S[ln_ < 2.5]; occ = set(zip((sh_[:, 0] // 1).astype(int), (sh_[:, 1] // 1).astype(int)))
def inside(xx, yy): return ((int(xx // 1), int(yy // 1)) in occ)
keep = np.array([l < 2.5 or all(inside(a + (c - a) * f, b + (d - b) * f) for f in (0.25, 0.5, 0.75))
                 for (a, b, c, d, _, _), l in zip(S, ln_)])
S = S[keep]
S = S[(mn[keep] >= lo[0]) & (mx[keep] <= hi[0]) & (mny[keep] >= lo[1]) & (my[keep] <= hi[1])]
L = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]); n = np.maximum(1, np.ceil(L / (PX * 0.7)).astype(int))
idx = np.repeat(np.arange(len(S)), n); k = np.concatenate([(np.arange(m) + 0.5) / m for m in n])
X = S[idx, 0] + (S[idx, 2] - S[idx, 0]) * k; Y = S[idx, 1] + (S[idx, 3] - S[idx, 1]) * k; Zl = S[idx, 4]; T = S[idx, 5].astype(int)
if CROP:
    ok = (X >= CROP[0]) & (X <= CROP[2]) & (Y >= CROP[1]) & (Y <= CROP[3]); X, Y, Zl, T = X[ok], Y[ok], Zl[ok], T[ok]
ok_ = Zl >= 0.0; zu0, zc0 = np.unique(np.round(Zl, 3), return_counts=True)
keepz = Zl >= zu0[zc0 > 0.01 * len(Zl)].min() - 0.01; X, Y, Zl, T = X[keepz], Y[keepz], Zl[keepz], T[keepz]
zmax = Zl.max()
# перевернуть лицом вверх (поворот на 180° вокруг Y — как в gcface): x→−x, z→ высота над столом
P = np.c_[-(X - X.mean()), Y - Y.mean(), zmax - Zl + 0.1]           # центр бусины
zu, zc = np.unique(np.round(Zl, 3), return_counts=True); z1 = zu[zc > 0.01 * len(Zl)].min()
face = np.abs(Zl - z1) < 0.02                                                     # слой на столе → гладкое лицо
# камера
e = np.radians(ELEV)
fwd = np.array([0, np.cos(e), -np.sin(e)]); up = np.array([0, np.sin(e), np.cos(e)]); rt = np.array([1.0, 0, 0])
D0 = 600.0                                                            # расстояние камеры, мм (лёгкая перспектива)
cam = -fwd * D0 + np.array([0, 0, P[:, 2].mean()])
def proj(Q):
    r = Q - cam; dep = r @ fwd; f = D0 / dep
    return (r @ rt) * f, (r @ up) * f, dep
u, v, dep = proj(P)
W = int((u.max() - u.min()) / PX) + 120; H = int((v.max() - v.min()) / PX) + 160
u0, v1 = u.min() - 60 * PX, v.max() + 60 * PX
iu = ((u - u0) / PX).astype(int); iv = ((v1 - v) / PX).astype(int)
zb = np.full((H, W), np.inf); cid = np.full((H, W), -1, int); fc = np.zeros((H, W), bool)
o = np.argsort(-dep); iu, iv, dep, T, face = iu[o], iv[o], dep[o], T[o], face[o]
R = 0.30 / PX                                                         # радиус бусины в пикселях
rr = int(np.ceil(R))
for di in range(-rr, rr + 1):
    for dj in range(-rr, rr + 1):
        rho2 = (di * di + dj * dj) / (R * R)
        if rho2 > 1: continue
        bulge = 0.1 * np.sqrt(1 - rho2)                               # бусина выпуклая (кроме лица — оно от стола)
        cd = dep - np.where(face, 0.0, bulge) - di * PX / np.tan(e)      # плоскость наклонена к камере
        if rho2 > (0.23 / 0.30) ** 2: cd = np.where(face, cd, np.inf)    # стенки 0,4, первый слой придавлен шире
        ii = np.clip(iv + di, 0, H - 1); jj = np.clip(iu + dj, 0, W - 1)
        upd = cd < zb[ii, jj]
        zb[ii[upd], jj[upd]] = cd[upd]; cid[ii[upd], jj[upd]] = T[upd]; fc[ii[upd], jj[upd]] = face[upd]
# первый слой придавлен к столу: щели до ~0,35 мм между нитями заплывают
fcl = ndi.binary_closing(fc, structure=np.ones((3, 3)), iterations=int(0.18 / PX)) & ~fc
if fcl.any():
    _, (ai, aj) = ndi.distance_transform_edt(~fc, return_indices=True)
    cid[fcl] = cid[ai[fcl], aj[fcl]]; zb[fcl] = zb[ai[fcl], aj[fcl]]; fc |= fcl
m = np.isfinite(zb)
# нормали по глубине (в координатах камеры)
zf = np.where(m, zb, np.nan)
zfill = ndi.grey_closing(np.where(m, zb, zb[m].max() + 5), size=1)
gy, gx = np.gradient(np.where(m, zb, zfill) / PX)
gx = np.nan_to_num(np.clip(gx, -6, 6)); gy = np.nan_to_num(np.clip(gy, -6, 6))
N = np.dstack([gx, -gy, -np.ones_like(gx)])                           # (вправо, вверх, к камере)
N[..., 2] *= -1; N /= np.linalg.norm(N, axis=2, keepdims=True)
Ldir = np.array([-0.45, 0.55, 0.70]); Ldir /= np.linalg.norm(Ldir)    # свет сверху-слева
Vdir = np.array([0, 0, 1.0]); Hh = Ldir + Vdir; Hh /= np.linalg.norm(Hh)
ndl = np.clip(N @ Ldir, 0, 1); ndh = np.clip(N @ Hh, 0, 1)
# ambient occlusion по глубине
blur = ndi.gaussian_filter(np.where(m, zb, zb[m].max() + 3), 6)
ao = np.clip(1 - np.clip(zb - blur, 0, None) * 1.2, 0.55, 1); ao = np.where(m, ao, 1)
base = np.where(cid[..., None] >= 0, cols[np.clip(cid, 0, len(cols) - 1)], 0) / 255.0
lin = base ** 2.2
diff = lin * (0.28 + 0.85 * ndl[..., None]) * ao[..., None]
spec = (np.where(fc, 0.55, 0.22) * ndh ** np.where(fc, 90, 30))[..., None]   # PETG блестит, лицо от стола — сильнее
# лёгкий рисунок первого слоя на лице (видна текстура PEI/линии)
noise = ndi.gaussian_filter(np.random.default_rng(1).normal(0, 1, (H, W)), 0.8) * 0.025
img = np.clip(diff * (1 + np.where(fc, noise, 0))[..., None] + spec, 0, 1) ** (1 / 2.2)
# стол + тень
yy = np.linspace(0, 1, H)[:, None]
ground = np.dstack([np.full((H, W), c) for c in (0.83, 0.82, 0.80)]) * (0.93 + 0.07 * yy)[..., None]
ground += ndi.gaussian_filter(np.random.default_rng(2).normal(0, 1, (H, W)), 1.2)[..., None] * 0.006
Ls = np.array([-0.30, 0.35, 0.90]); Ls /= np.linalg.norm(Ls)          # к источнику света (мировые оси ≈ камерные)
Pg = P - np.outer(P[:, 2] / Ls[2], Ls); Pg[:, 2] = 0
gu, gv, _ = proj(Pg)
su = np.clip(((gu - u0) / PX).astype(int), 0, W - 1); sv = np.clip(((v1 - gv) / PX).astype(int), 0, H - 1)
sh = np.zeros((H, W)); sh[sv, su] = 1
sh = ndi.binary_closing(sh > 0, iterations=4).astype(float)
sh = np.clip(ndi.gaussian_filter(sh, 10) * 0.28 + ndi.gaussian_filter(sh, 40) * 0.15, 0, 0.4)
ground = ground * (1 - sh[..., None])
outimg = np.where(m[..., None], img, ground)
# мягкий край (сглаживание)
im = Image.fromarray((np.clip(outimg, 0, 1) * 255).astype(np.uint8))
im = im.resize((W // 2, H // 2), Image.LANCZOS)
im.save(out); print(out, im.size, len(P), 'точек')
