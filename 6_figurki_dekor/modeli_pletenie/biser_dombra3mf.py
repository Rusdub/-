# Ваза-кувшин с бисерным медальоном (по картинке): 24 см. Красный корпус, жёлтый бисер и линии, фиолетовые пояса.
# Узор — выпуклый рельеф на стенке (бусины Ø2.8, линии 2.2 мм), низ всех выступов срезан под 45° — без поддержек.
import numpy as np, zipfile, io, sys, os
from scipy.interpolate import PchipInterpolator
from scipy import ndimage
from PIL import Image, ImageDraw
H = 240.0; WALL = 2.4; DZ = 0.3; NT = 1200
k = 240.0 / 890; Y0 = 1035
def zy(y): return (Y0 - y) * k
# силуэт с картинки (пиксели: y, полуширина)
PY = [1035, 1000, 950, 880, 780, 700, 600, 520, 490, 460, 400, 300, 200, 160, 145]
PW = [178, 185, 200, 230, 250, 248, 218, 158, 130, 105, 85, 82, 92, 104, 108]
o = np.argsort([zy(y) for y in PY])
base = PchipInterpolator(np.array([zy(y) for y in PY])[o], (np.array(PW) * k)[o] - np.where(np.array(PY)[o] > 540, 1.0, 0))
Z = np.arange(0, H + 1e-6, DZ); Z[-1] = H; NZ = len(Z)
TH = np.arange(NT) * 2 * np.pi / NT; dth = 2 * np.pi / NT
Rz = base(Z)
# пояса цвета по высоте (0 фиол, 1 красный, 3 жёлтый)
BANDS = [(0, 1), (zy(1007), 3), (zy(997), 1), (zy(993), 0), (zy(985), 1), (zy(948), 0), (zy(935), 1),
         (zy(552), 0), (zy(540), 1), (zy(512), 0), (zy(500), 3), (zy(488), 1)]
BANDS = [(round(z / DZ) * DZ, c) for z, c in BANDS]
# ---------- рельеф узора ----------
OV = np.zeros((NZ, NT))            # высота жёлтого узора над стенкой
def add_bead(zc, tc, BR=1.4, BH=1.3):
    r0 = float(base(zc)); j0 = max(0, int((zc - BR) / DZ)); j1 = min(NZ, int((zc + BR) / DZ) + 2)
    i0 = int((tc - BR / r0) / dth) - 1; i1 = int((tc + BR / r0) / dth) + 2
    jj = np.arange(j0, j1); ii = np.arange(i0, i1) % NT
    dz_ = Z[jj][:, None] - zc; dt = ((TH[ii][None, :] - tc + np.pi) % (2 * np.pi) - np.pi) * r0
    h = BH * np.sqrt(np.clip(1 - (dz_ ** 2 + dt ** 2) / BR ** 2, 0, 1))
    OV[np.ix_(jj, ii)] = np.maximum(OV[np.ix_(jj, ii)], h)
def beads_along(pts, step=3.0):    # pts: [(z, theta)] полилиния; бусины через step мм по поверхности
    pts = np.asarray(pts, float); acc = step
    for a in range(len(pts) - 1):
        z0, t0 = pts[a]; z1, t1 = pts[a + 1]; r = float(base((z0 + z1) / 2))
        L = np.hypot(z1 - z0, (t1 - t0) * r)
        while acc <= L:
            f = acc / L if L else 0; add_bead(z0 + (z1 - z0) * f, t0 + (t1 - t0) * f); acc += step
        acc -= L
# сплошные линии и лилии рисуем на холсте сетки, потом делаем валик по расстоянию до края
SS = 2
cv = Image.new("L", (NT * SS, NZ * SS), 0); dr = ImageDraw.Draw(cv)
def px(z, t): return ((t % (2 * np.pi)) / dth * SS, z / DZ * SS)
def line(pts, w=2.2):
    P = [px(z, t) for z, t in pts]
    for a in range(len(P) - 1):
        if abs(P[a + 1][0] - P[a][0]) > NT * SS / 2: continue
        r = float(base(pts[a][0])); wp = max(2, int(w / (r * dth) * SS))
        dr.line([P[a], P[a + 1]], fill=255, width=wp)
def poly(pts):
    dr.polygon([px(z, t) for z, t in pts], fill=255)
NP = 3                                        # три медальона по кругу
ZC, HB, HT, W = 72.0, 44.0, 58.0, 48.0        # центр, низ (эллипс), верх (луковка), полуширина
Z_LO, Z_HI = zy(935) + 0.6, zy(552) - 0.4
def drop(off, n=240):                          # контур «капли-луковки» со смещением off мм наружу, (X мм, z)
    s = np.linspace(0, 2 * np.pi, n)
    pts = []
    for a in s:                                 # параметр по контуру: низ — эллипс, верх — луковка
        if a <= np.pi:                          # левая и правая половины через угол
            pass
    zs = np.linspace(ZC - HB, ZC + HT, n)
    w = np.where(zs <= ZC, W * np.sqrt(np.clip(1 - ((zs - ZC) / HB) ** 2, 0, 1)), W * (1 + np.cos(np.pi * (zs - ZC) / HT)) / 2)
    X = np.r_[w, -w[::-1]]; ZZ = np.r_[zs, zs[::-1]]
    # смещение по нормали
    dX = np.gradient(X); dZ = np.gradient(ZZ); nl = np.hypot(dX, dZ) + 1e-9
    nx, nz = dZ / nl, -dX / nl
    sgn = np.sign((X * nx + (ZZ - ZC) * nz).mean()) or 1
    return X + sgn * off * nx, ZZ + sgn * off * nz
def to_surf(X, ZZ, tc):
    m = (ZZ > Z_LO) & (ZZ < Z_HI)
    segs = []; cur = []
    for x, z, ok in zip(X, ZZ, m):
        if ok: cur.append((z, tc + x / float(base(z))))
        elif cur: segs.append(cur); cur = []
    if cur: segs.append(cur)
    return segs
def spiral(cx, cz, r0, turns, ang0, sgn, n=80):
    a = ang0 + sgn * np.linspace(0, 2 * np.pi * turns, n); r = r0 * np.linspace(1, 0.25, n)
    return cx + r * np.cos(a), cz + r * np.sin(a)
for p in range(NP):
    tc = p * 2 * np.pi / NP
    for off, kind in ((0, "b"), (3.2, "l"), (6.4, "b"), (9.6, "b"), (12.8, "l"), (16.0, "b")):
        for seg in to_surf(*drop(off), tc):
            (beads_along if kind == "b" else line)(seg)
    # медальон: ось из бусин, 4 сердечка-завитка, 4 лилии на концах
    def S(x, z): return (ZC + z, tc + x / float(base(ZC + z)))
    for ax in range(4):
        ca, sa = np.cos(ax * np.pi / 2), np.sin(ax * np.pi / 2)
        beads_along([S(ca * r, sa * r) for r in np.linspace(0, 24, 30)], 3.0)
        for side in (1, -1):                   # завиток от оси к спирали в четверти
            b = ax * np.pi / 2 + side * np.pi / 4
            cx, cz = 17 * np.cos(b), 17 * np.sin(b)
            arc_t = np.linspace(0, 1, 30)
            sx = (1 - arc_t) * 6 * ca + arc_t * (cx + 6 * np.cos(b + side * 1.2)); sz = (1 - arc_t) * 6 * sa + arc_t * (cz + 6 * np.sin(b + side * 1.2))
            spx, spz = spiral(cx, cz, 6, 1.1, b + side * 1.2, -side)
            beads_along([S(x, z) for x, z in zip(np.r_[sx, spx], np.r_[sz, spz])], 2.9)
        # лилия: три лепестка
        tipx, tipz = 30 * ca, 30 * sa; nx_, nz_ = -sa, ca
        pet = []
        for u in np.linspace(-1, 1, 25):
            rr = 1 - u * u
            pet.append((tipx + ca * (6 * rr) + nx_ * u * 2.2, tipz + sa * (6 * rr) + nz_ * u * 2.2))
        poly([S(x, z) for x, z in pet])
        for sd in (1, -1):
            lp = []
            for u in np.linspace(0, 1, 18):
                lp.append((tipx + ca * (1 + 2.5 * np.sin(np.pi * u)) + nx_ * sd * (1 + 5 * u), tipz + sa * (1 + 2.5 * np.sin(np.pi * u)) + nz_ * sd * (1 + 5 * u)))
            lp.append((tipx + nx_ * sd * 1, tipz + nz_ * sd * 1))
            poly([S(x, z) for x, z in lp])
    add_bead(ZC, tc, 2.0, 1.7)
# ряды бусин на поясах
for zr in (zy(520), zy(966)):
    r = float(base(zr)); n = int(2 * np.pi * r / 3.0)
    for i in range(n): add_bead(zr, i * 2 * np.pi / n)
# валик из холста
M = np.asarray(cv.resize((NT, NZ), Image.BILINEAR), float) / 255 > 0.5
d = ndimage.distance_transform_edt(M, sampling=(DZ, float(np.mean(Rz)) * dth))
LV = np.minimum(1.0, 1.0 * np.sqrt(np.clip(d * (2.2 - d), 0, None)) / 1.1) * M
OV = np.maximum(OV, LV)
def clamp(R):
    R = R.copy()
    for j in range(1, NZ): R[j] = np.minimum(R[j], R[j - 1] + DZ * 0.98)
    return R
G = clamp(Rz[:, None] * np.ones((1, NT)) + 0.0)
G = np.maximum(G, Rz[:, None] - 0.0)
T = clamp(G + OV)
Rin = Rz - WALL
# ---------- сетки ----------
NI = 240; TI = np.arange(NI) * 2 * np.pi / NI
def zipper(oi, ii, flip):
    F = []; no, ni = len(oi), len(ii); a = b = 0
    while a < no or b < ni:
        if b >= ni or (a < no and (a + 1) / no <= (b + 1) / ni): t = (oi[a % no], oi[(a + 1) % no], ii[b % ni]); a += 1
        else: t = (oi[a % no], ii[(b + 1) % ni], ii[b % ni]); b += 1
        F.append(t[::-1] if flip else t)
    return F
def grid_faces(nr, nc, off, inward):
    a = np.arange(nr - 1)[:, None] * nc; i = np.arange(nc)[None, :]
    p00 = off + a + i; p10 = off + a + (i + 1) % nc; p11 = p10 + nc; p01 = p00 + nc
    if inward: f = np.stack([np.stack([p00, p11, p10], -1), np.stack([p00, p01, p11], -1)], 2)
    else: f = np.stack([np.stack([p00, p10, p11], -1), np.stack([p00, p11, p01], -1)], 2)
    return f.reshape(-1, 3)
def tube(j0, j1, floor=False):
    js = np.arange(j0, j1 + 1)
    O = np.stack([G[js] * np.cos(TH), G[js] * np.sin(TH), np.repeat(Z[js][:, None], NT, 1)], -1).reshape(-1, 3)
    ji = np.unique(np.r_[js[::4], js[-1]])
    if floor: ji = np.unique(np.r_[ji[Z[ji] >= WALL], int(round(WALL / DZ))])
    I = np.stack([Rin[ji][:, None] * np.cos(TI), Rin[ji][:, None] * np.sin(TI), np.repeat(Z[ji][:, None], NI, 1)], -1).reshape(-1, 3)
    off = len(O); V = [O, I]
    F = [grid_faces(len(js), NT, 0, False), grid_faces(len(ji), NI, off, True)]
    F.append(np.array(zipper(np.arange(NT) + (len(js) - 1) * NT, off + (len(ji) - 1) * NI + np.arange(NI), True)))
    bi = off + np.arange(NI)
    if not floor: F.append(np.array(zipper(np.arange(NT), bi, False)))
    else:
        c0 = off + len(I); V.append(np.array([[0, 0, Z[js[0]]], [0, 0, Z[ji[0]]]]))
        F.append(np.array([(c0, (i + 1) % NT, i) for i in range(NT)])); F.append(np.array([(c0 + 1, bi[i], bi[(i + 1) % NI]) for i in range(NI)]))
    return np.vstack(V), np.vstack(F)
def relief_mesh(M):
    lab, n = ndimage.label(M); V = []; F = []; nid = {}
    def node(j, i, top):
        i %= NT; key = (j, i, top)
        if key not in nid:
            r = T[j, i] if top else G[j, i]
            if top: r = max(r, G[j, i] + 0.08)
            nid[key] = len(V); V.append((r * np.cos(TH[i]), r * np.sin(TH[i]), Z[j]))
        return nid[key]
    js, is_ = np.where(M[:-1]); cl = set(zip(js.tolist(), is_.tolist()))
    for (j, i) in cl:
        a, b, c, d_ = node(j, i, 1), node(j, i + 1, 1), node(j + 1, i + 1, 1), node(j + 1, i, 1); F += [(a, b, c), (a, c, d_)]
        a, b, c, d_ = node(j, i, 0), node(j, i + 1, 0), node(j + 1, i + 1, 0), node(j + 1, i, 0); F += [(a, c, b), (a, d_, c)]
        for (nj, ni_, e0, e1) in ((j - 1, i, (j, i), (j, i + 1)), (j, i + 1, (j, i + 1), (j + 1, i + 1)),
                                   (j + 1, i, (j + 1, i + 1), (j + 1, i)), (j, i - 1, (j + 1, i), (j, i))):
            if (nj, ni_ % NT) in cl: continue
            t0, t1 = node(*e0, 1), node(*e1, 1); b0, b1 = node(*e0, 0), node(*e1, 0); F += [(t0, b0, b1), (t0, b1, t1)]
    return np.array(V, float), np.array(F), n
NAMES = {0: "фиолетовый", 1: "красный", 2: "зелёный", 3: "жёлтый"}
parts = []
bz = [b[0] for b in BANDS] + [H]
for q, (z0, c) in enumerate(BANDS):
    j0, j1 = int(round(z0 / DZ)), int(round(bz[q + 1] / DZ))
    V, F = tube(j0, j1, q == 0); parts.append(("%02d пояс %s" % (q, NAMES[c]), c, V, F))
YM = (T - G) > 0.12
for _ in range(10):                                   # убрать касание по диагонали (иначе неразделимое ребро)
    a, b, c, d2 = YM[:-1, :], np.roll(YM, -1, 1)[:-1, :], YM[1:, :], np.roll(YM, -1, 1)[1:, :]
    bad = (a & d2 & ~b & ~c) | (b & c & ~a & ~d2)
    if not bad.any(): break
    jj, ii = np.where(bad)
    for dj, di in ((0, 0), (0, 1), (1, 0), (1, 1)): YM[jj + dj, (ii + di) % NT] = True
V, F, ncomp = relief_mesh(YM); parts.append(("Бисер и узор жёлтый", 3, V, F))
CI = np.zeros((NZ, NT), int)
for q, (z0, c) in enumerate(BANDS): CI[(Z >= z0 - 1e-6)] = c
CI[YM] = 3
SP = "/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/"
np.savez_compressed(SP + "dombra.npz", G=G, T=T, Z=Z, TH=TH, CI=CI, RIN=Rin[-1], Zf=-1, Zr=1e9, YM=YM)
if os.environ.get("ONLY") == "grid": sys.exit()
import trimesh
for nm, c, V, F in parts:
    m = trimesh.Trimesh(V, F, process=True)
    print(nm, "треуг", len(F), "герм", m.is_watertight, "см3 %.1f" % (abs(m.volume) / 1000))
print("элементов узора", ncomp)
out = sys.argv[1] if len(sys.argv) > 1 else "vaza_kuvshin_biser_24sm.3mf"
cols = ["#6A2C91", "#B23A2A", "#1F7A43", "#F2B705"]
obj = io.StringIO(); obj.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n <resources>\n')
for q, (nm, col, V, F) in enumerate(parts):
    obj.write('  <object id="%d" type="model">\n<mesh>\n<vertices>\n' % (q + 1))
    obj.write("".join('<vertex x="%.3f" y="%.3f" z="%.3f"/>\n' % tuple(v) for v in V))
    obj.write('</vertices>\n<triangles>\n' + "".join('<triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(f) for f in F) + '</triangles>\n</mesh>\n  </object>\n')
obj.write(' </resources>\n</model>\n')
oid = len(parts) + 1
top = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.08.01.55</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" type="model">\n   <components>\n' % oid
top += "".join('    <component p:path="/3D/Objects/vaza.model" objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' % (q + 1) for q in range(len(parts)))
top += '   </components>\n  </object>\n </resources>\n <build>\n  <item objectid="%d" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>\n </build>\n</model>\n' % oid
ms = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="%d">\n    <metadata key="name" value="Кувшин с бисером"/>\n    <metadata key="extruder" value="2"/>\n' % oid
for q, (nm, col, V, F) in enumerate(parts):
    ms += '    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="%d"/>\n    </part>\n' % (q + 1, nm, col + 1)
ms += '  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n  </plate>\n</config>\n' % oid
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/_rels/3dmodel.model.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/vaza.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/3dmodel.model", top); z.writestr("3D/Objects/vaza.model", obj.getvalue())
    z.writestr("Metadata/model_settings.config", ms)
    z.writestr("Metadata/project_settings.config", '{\n "filament_colour": %s,\n "filament_type": ["PETG", "PETG", "PETG", "PETG"]\n}\n' % str(cols).replace("'", '"'))
print("готово", out)
