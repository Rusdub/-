# Ваза «вязаная основа + решётка + бисер» по картинке: 24 см, 4 цвета (фиол, красный, зелёный, жёлтый).
# Поверхность — сетка радиусов r(угол, высота): вязаные петли + диагональные рёбра + бусины на пересечениях,
# свесы срезаны до 45° (печать без поддержек). Детали по цветам, Bambu/Orca 3MF с головкой на деталь.
import numpy as np, zipfile, io, sys, os
BASE = os.environ.get('BASE', 'star'); YEL = os.environ.get('YEL', 'all'); NL = int(os.environ.get('NL', '18')); BRR = float(os.environ.get('BR', '3.7'))
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw, ImageFilter
H = 240.0; WALL = 2.4; DZ = 0.3; NT = 960          # шаг по высоте, точек по кругу
s = H / 240.0
# силуэт с фото (мм): z -> радиус стенки без узора
PZ = np.array([0, 0.8, 9, 11.4, 30, 60, 95, 127, 160, 185, 201, 205, 207, 240]) * s
PR = np.array([44.6, 45.3, 45.6, 47.0, 60, 72, 78, 79, 76, 69, 61, 58.5, 57.2, 57.2]) * s
base = PchipInterpolator(PZ, PR)
Z = np.arange(0, H + 1e-6, DZ); Z[-1] = H; NZ = len(Z)
TH = np.arange(NT) * 2 * np.pi / NT
Rb = base(Z)[:, None] * np.ones((1, NT))
# зоны цвета по высоте
Z_FOOT, Z_RIM = 10.0 * s, 205.0 * s
# 1) вязаная основа: петли «V» (как чулочная вязка), 120 петель по кругу, ряд 3.4 мм
NS, RH, KD = 120, 3.4 * s, 0.6
u = (TH[None, :] * NS / (2 * np.pi)) % 1.0; v = (Z[:, None] / RH) % 1.0
knit = np.zeros((NZ, NT))
for cx, sg in ((0.28, 1), (0.72, -1)):              # две ноги петли, наклонены навстречу
    du = (u - cx); dv = (v - 0.5)
    a = du * np.cos(0.5) + sg * dv * np.sin(0.5) * 0.9; b = -sg * du * np.sin(0.5) + dv * np.cos(0.5)
    d2 = (a / 0.2) ** 2 + (b / 0.55) ** 2
    knit = np.maximum(knit, KD * np.sqrt(np.clip(1 - d2, 0, 1)))
if BASE == 'star':
    K, BAND, SD = 128, 4.0 * s, 1.1
    f = (TH[None, :] * K / (2 * np.pi) + 0.5 * (np.floor(Z[:, None] / BAND) % 2)) % 1.0
    knit = SD * (1 - np.abs(2 * f - 1))
# 2) решётка: 18 ромбов по кругу, ряды бусин каждые P/2
N = NL; Z0, Z1 = 16.5 * s, 199.0 * s; ROWS = int(round((Z1 - Z0) / (2 * np.pi * 79 / N) * 2)) + 1; P = 2 * (Z1 - Z0) / (ROWS - 1)
A = TH[None, :] * N / (2 * np.pi) - (Z[:, None] - Z0) / P
B = TH[None, :] * N / (2 * np.pi) + (Z[:, None] - Z0) / P
arc = 2 * np.pi * Rb / N                            # мм на одну единицу A по кругу
gA = np.sqrt((1 / arc) ** 2 + (1 / P) ** 2)         # |∇A| в 1/мм
dA = np.abs(A - np.round(A)) / gA; dB = np.abs(B - np.round(B)) / gA
RW, RHt = 1.7, 1.5                                  # полуширина и высота ребра
rib = np.maximum(RHt * np.sqrt(np.clip(1 - (dA / RW) ** 2, 0, 1)), RHt * np.sqrt(np.clip(1 - (dB / RW) ** 2, 0, 1)))
zone = (Z[:, None] > Z_FOOT + 1) & (Z[:, None] < Z_RIM - 1.5)
fade = np.clip(np.minimum(Z[:, None] - (Z_FOOT + 1), (Z_RIM - 1.5) - Z[:, None]) / 2.0, 0, 1)
rib *= fade
# 3) бусины на пересечениях: Ø7.4 мм, выступ 3.2 мм
BR, BH = BRR, BRR * 0.86
bead = np.zeros((NZ, NT)); bid = -np.ones((NZ, NT), int)
cent = []
for k in range(ROWS):
    zc = Z0 + k * P / 2
    for m in range(N):
        tc = (m + 0.5 * (k % 2)) * 2 * np.pi / N; cent.append((zc, tc))
for n_, (zc, tc) in enumerate(cent):
    j0, j1 = int((zc - BR - 1) / DZ), int((zc + BR + 1) / DZ) + 1
    r0 = float(base(zc)); dth = (BR + 1) / r0; i0 = int((tc - dth) / (2 * np.pi) * NT) - 1; i1 = int((tc + dth) / (2 * np.pi) * NT) + 2
    jj = np.arange(max(0, j0), min(NZ, j1)); ii = np.arange(i0, i1) % NT
    dz_ = Z[jj][:, None] - zc; dt = (TH[ii][None, :] - tc + np.pi) % (2 * np.pi) - np.pi
    d = np.sqrt(dz_ ** 2 + (dt * r0) ** 2)
    h = BH * np.clip(1 - (d / BR) ** 2, 0, 1) ** 0.5
    sub = bead[np.ix_(jj, ii)]; sid = bid[np.ix_(jj, ii)]
    upd = h > sub; sub[upd] = h[upd]; sid[upd] = n_
    bead[np.ix_(jj, ii)] = sub; bid[np.ix_(jj, ii)] = sid
bead *= (Z[:, None] > Z_FOOT + 0.6) & (Z[:, None] < Z_RIM - 1.0)
YB = np.array([YEL == 'all' or (k // N) % 2 == 0 for k in range(len(cent))])
# 4) пояс-орнамент на горле: «қошқар мүйіз», 10 раппортов, рельеф 0.9 мм
TW, TH_ = 400, 140
im = Image.new("L", (TW, TH_), 0); dr = ImageDraw.Draw(im)
def curl(cx, cy, sx, sy):
    t = np.linspace(0, 3.6 * np.pi, 120); rr = 30 * np.exp(-0.17 * t)
    pts = [(cx + sx * rr[i] * np.cos(t[i]), cy + sy * rr[i] * np.sin(t[i])) for i in range(len(t))]
    dr.line(pts, fill=255, width=9, joint="curve")
for sx in (1, -1):
    curl(200 + sx * 70, 48, sx, 1); curl(200 + sx * 70, 92, sx, -1)
    dr.line([(200, 70), (200 + sx * 40, 48)], fill=255, width=9); dr.line([(200, 70), (200 + sx * 40, 92)], fill=255, width=9)
    curl(200 + sx * 170, 70, -sx, 1)
dr.polygon([(200, 30), (215, 62), (200, 110), (185, 62)], fill=255)
im = im.filter(ImageFilter.GaussianBlur(3)); orn = np.asarray(im, float) / 255.0
ZR0, ZR1 = 211.0 * s, 233.0 * s
ornh = np.zeros((NZ, NT))
jr = np.where((Z >= ZR0) & (Z <= ZR1))[0]
ti = ((TH * 10 / (2 * np.pi)) % 1.0 * (TW - 1)).astype(int)
for j in jr:
    yy = int((1 - (Z[j] - ZR0) / (ZR1 - ZR0)) * (TH_ - 1)); ornh[j] = 0.9 * np.clip(orn[yy, ti] * 1.6, 0, 1)
ring = np.zeros(NZ)                                  # два валика по краям пояса
for zc in (208.5 * s, 235.5 * s): ring = np.maximum(ring, 1.2 * np.sqrt(np.clip(1 - ((Z - zc) / 1.8) ** 2, 0, 1)))
lip = 0.8 * np.sqrt(np.clip(1 - ((Z - 9.3 * s) / 1.5) ** 2, 0, 1))   # валик ножки
# поверхности
def clamp(R):                                        # свес не круче 45°: радиус растёт вверх не быстрее DZ
    R = R.copy()
    for j in range(1, NZ): R[j] = np.minimum(R[j], R[j - 1] + DZ * 0.98)
    return R
knitz = knit * ((Z[:, None] > Z_FOOT + 1) & (Z[:, None] < Z_RIM - 1))
G = clamp(Rb + np.maximum(knitz, rib) + ornh + ring[:, None] + lip[:, None])
T = clamp(Rb + np.maximum(np.maximum(knitz, rib), bead) + ornh + ring[:, None] + lip[:, None])
Rin = base(Z) - WALL
# ---------- сетки ----------
NI = 240                                             # внутренняя стенка грубее
TI = np.arange(NI) * 2 * np.pi / NI
def P3(r, th, z): return np.stack([r * np.cos(th), r * np.sin(th), np.full_like(r, z)], -1)
def zipper(outer_idx, inner_idx, flip):
    # полоса между кольцами разной длины (по углу), оба кольца — индексы вершин, углы равномерные
    F = []; no, ni = len(outer_idx), len(inner_idx); a = b = 0
    while a < no or b < ni:
        if b >= ni or (a < no and (a + 1) / no <= (b + 1) / ni):
            t = (outer_idx[a % no], outer_idx[(a + 1) % no], inner_idx[b % ni]); a += 1
        else:
            t = (outer_idx[a % no], inner_idx[(b + 1) % ni], inner_idx[b % ni]); b += 1
        F.append(t[::-1] if flip else t)
    return F
def tube(j0, j1, bottom_disc=False):
    js = np.arange(j0, j1 + 1); V = []; F = []
    o = P3(G[js], TH[None, :], 0).reshape(len(js), NT, 3); o[:, :, 2] = Z[js][:, None]; V.append(o.reshape(-1, 3))
    ji = np.unique(np.r_[js[::4], js[-1]])
    if bottom_disc: ji = ji[Z[ji] >= WALL]
    rin = Rin[ji][:, None] * np.ones((1, NI)); q = P3(rin, TI[None, :], 0); q[:, :, 2] = Z[ji][:, None]
    off = len(js) * NT; V.append(q.reshape(-1, 3))
    for a in range(len(js) - 1):
        for i in range(NT):
            p00, p10, p11, p01 = a * NT + i, a * NT + (i + 1) % NT, (a + 1) * NT + (i + 1) % NT, (a + 1) * NT + i
            F += [(p00, p10, p11), (p00, p11, p01)]
    for a in range(len(ji) - 1):
        for i in range(NI):
            p00, p10, p11, p01 = off + a * NI + i, off + a * NI + (i + 1) % NI, off + (a + 1) * NI + (i + 1) % NI, off + (a + 1) * NI + i
            F += [(p00, p11, p10), (p00, p01, p11)]
    top_o = np.arange(NT) + (len(js) - 1) * NT; top_i = off + (len(ji) - 1) * NI + np.arange(NI)
    F += zipper(top_o, top_i, True)
    bot_i = off + np.arange(NI)
    if not bottom_disc:
        F += zipper(np.arange(NT), bot_i, False)
    else:                                            # дно: внизу сплошной круг, сверху пол на высоте WALL
        Vb = np.vstack(V); c0 = len(Vb); c1 = c0 + 1
        V.append(np.array([[0, 0, Z[js[0]]], [0, 0, Z[ji[0]]]]))
        for i in range(NT): F.append((c0, (i + 1) % NT, i))
        for i in range(NI): F.append((c1, bot_i[i], bot_i[(i + 1) % NI]))
    return np.vstack(V), np.array(F)
def beads_mesh():
    V = []; F = []; nv = 0
    M = (T - G) > 0.12
    for n_ in range(len(cent)):
        js, is_ = np.where(M & (bid == n_))
        if len(js) == 0: continue
        jlo, jhi = js.min(), js.max() + 1; ilo = is_.min(); ihi = is_.max() + 1
        wrap = ihi - ilo > NT // 2
        if wrap: is_ = (is_ + NT // 2) % NT; ilo, ihi = is_.min(), is_.max() + 1; sh = NT // 2
        else: sh = 0
        cells = set(zip(js.tolist(), ((is_ - sh) % NT).tolist()))
        # ячейка (j,i) — между узлами j..j+1 и i..i+1; берём ячейки, у которых центр-узел в маске
        cl = set((j, i) for (j, i) in cells if j + 1 < NZ)
        nid = {}
        def node(j, i, top):
            key = (j, i % NT, top)
            if key not in nid:
                ii = i % NT; r = T[j, ii] if top else G[j, ii]
                if top: r = max(r, G[j, ii] + 0.08)
                nid[key] = nv + len(nid); V.append((r * np.cos(TH[ii]), r * np.sin(TH[ii]), Z[j]))
            return nid[key]
        for (j, i) in cl:
            a, b, c, d = node(j, i, 1), node(j, i + 1, 1), node(j + 1, i + 1, 1), node(j + 1, i, 1)
            F += [(a, b, c), (a, c, d)]
            a, b, c, d = node(j, i, 0), node(j, i + 1, 0), node(j + 1, i + 1, 0), node(j + 1, i, 0)
            F += [(a, c, b), (a, d, c)]
            for (nj, ni_, e0, e1) in ((j - 1, i, (j, i), (j, i + 1)), (j, i + 1, (j, i + 1), (j + 1, i + 1)),
                                       (j + 1, i, (j + 1, i + 1), (j + 1, i)), (j, i - 1, (j + 1, i), (j, i))):
                if (nj, ni_ % NT) in cl or (nj, ni_) in cl: continue
                t0, t1 = node(*e0, 1), node(*e1, 1); b0, b1 = node(*e0, 0), node(*e1, 0)
                F += [(t0, b0, b1), (t0, b1, t1)]
        nv += len(nid)
    return np.array(V, float), np.array(F)
jf = int(round(Z_FOOT / DZ)); jr_ = int(round(Z_RIM / DZ))
parts = []
V, F = tube(0, jf, True); parts.append(("Ножка красная", 1, V, F))
V, F = tube(jf, jr_); parts.append(("Вязаная основа зелёная", 2, V, F))
V, F = tube(jr_, NZ - 1); parts.append(("Пояс с орнаментом фиолетовый", 0, V, F))
V, F = beads_mesh(); parts.append(("Бисер жёлтый", 3, V, F))
if os.environ.get("ONLY") == "grid":
    np.savez_compressed(os.environ["NPZ"], YM=YB[np.maximum(bid, 0)] & (bid >= 0), G=G, T=T, Z=Z, TH=TH, Zf=Z_FOOT, Zr=Z_RIM); sys.exit()
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "vaza_biser_vyazanaya_24sm.3mf"
    import trimesh
    for nm, c, V, F in parts:
        m = trimesh.Trimesh(V, F, process=True)
        if m.volume < 0: m.invert()
        print(nm, "треуг", len(F), "герметична", m.is_watertight, "объём см3 %.1f" % (abs(m.volume) / 1000), "тел", len(m.split(only_watertight=False)) if len(F) < 400000 else "-")
    np.savez_compressed(os.environ.get("NPZ", "/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/biser_grid.npz"), YM=YB[np.maximum(bid, 0)] & (bid >= 0), G=G, T=T, Z=Z, TH=TH, Zf=Z_FOOT, Zr=Z_RIM)
    cols = ["#6A2C91", "#C62828", "#1F7A43", "#F2B705"]
    obj = io.StringIO(); obj.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n <resources>\n')
    for k, (nm, col, V, F) in enumerate(parts):
        obj.write('  <object id="%d" type="model">\n<mesh>\n<vertices>\n' % (k + 1))
        obj.write("".join('<vertex x="%.3f" y="%.3f" z="%.3f"/>\n' % tuple(v) for v in V))
        obj.write('</vertices>\n<triangles>\n' + "".join('<triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(f) for f in F) + '</triangles>\n</mesh>\n  </object>\n')
    obj.write(' </resources>\n</model>\n')
    oid = len(parts) + 1
    top = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.08.01.55</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Vaza biser</metadata>\n <resources>\n  <object id="%d" type="model">\n   <components>\n' % oid
    top += "".join('    <component p:path="/3D/Objects/vaza.model" objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' % (k + 1) for k in range(len(parts)))
    top += '   </components>\n  </object>\n </resources>\n <build>\n  <item objectid="%d" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>\n </build>\n</model>\n' % oid
    ms = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="%d">\n    <metadata key="name" value="Ваза бисер"/>\n    <metadata key="extruder" value="3"/>\n' % oid
    for k, (nm, col, V, F) in enumerate(parts):
        ms += '    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="%d"/>\n    </part>\n' % (k + 1, nm, col + 1)
    ms += '  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n  </plate>\n</config>\n' % oid
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
        z.writestr("3D/_rels/3dmodel.model.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/vaza.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
        z.writestr("3D/3dmodel.model", top); z.writestr("3D/Objects/vaza.model", obj.getvalue())
        z.writestr("Metadata/model_settings.config", ms)
        z.writestr("Metadata/project_settings.config", '{\n "filament_colour": %s,\n "filament_type": ["PETG", "PETG", "PETG", "PETG"]\n}\n' % str(cols).replace("'", '"'))
    print("готово", out)
