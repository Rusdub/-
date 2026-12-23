"""Щели сверху: смотрит на готовую вещь сверху и ищет узкие провалы между нитями (клинышки между кольцами, дырки в крыше).
python3 -I shcheli.py файл.gcode [рисунок.png] [наименьшая ширина, мм = 0.15] [наименьшая глубина, мм = 0.5]
Печатает: сколько провалов, самые широкие, сквозные ли (до стола). proverka.py такое не видит: он смотрит только первый слой."""
import sys, math, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
def niti(fn):
    x = y = z = e = 0.; h = .3; L = -1; R = []; rel = True
    for l in open(fn, errors='replace'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l.startswith('M82'): rel = False
        elif l.startswith('M83'): rel = True
        elif l.startswith('G92') and 'E' in l: e = 0.
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {}
        for w in l.split(';')[0].split()[1:]:
            try: v[w[0]] = float(w[1:])
            except ValueError: pass
        nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); de = 0.
        if 'E' in v: de = v['E'] if rel else v['E'] - e; e = v['E'] if not rel else e
        d = math.hypot(nx - x, ny - y)
        if L >= 0 and de > 0 and d > 1e-3: R.append((x, y, nx, ny, z, de * 2.40528 / h / d, L))
        x, y = nx, ny
    return np.array(R)
def karta(A, k=20, pot=1.03):
    """Высота верхней нити в каждой точке (клетка 1/k мм). Нить — плоская лента своей ширины."""
    x0, y0 = A[:, [0, 2]].min() - 1, A[:, [1, 3]].min() - 1; W, H = int((A[:, [0, 2]].max() + 1 - x0) * k), int((A[:, [1, 3]].max() + 1 - y0) * k); M = np.zeros((H, W), np.float32)
    for L in np.unique(A[:, 6]):
        a = A[A[:, 6] == L]; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); z = a[0, 4]
        for p in a:
            X0, Y0, X1, Y1 = (p[0] - x0) * k, (p[1] - y0) * k, (p[2] - x0) * k, (p[3] - y0) * k; r = min(p[5] / pot, 1.2) * k / 2; q = math.hypot(X1 - X0, Y1 - Y0); ux, uy = (X1 - X0) / q * r, (Y1 - Y0) / q * r
            d.polygon([(X0 - uy, Y0 + ux), (X1 - uy, Y1 + ux), (X1 + uy, Y1 - ux), (X0 + uy, Y0 - ux)], fill=1); d.ellipse((X1 - r, Y1 - r, X1 + r, Y1 + r), fill=1)
        M[np.asarray(im) > 0] = z
    return M, x0, y0, k
def provaly(M, k, shir=.15, glub=.5, shag=1.2):
    """Провалы уже shag мм: закрытая сверху поверхность минус настоящая."""
    n = int(shag * k) | 1; yy, xx = np.ogrid[:n, :n]; f = (yy - n // 2) ** 2 + (xx - n // 2) ** 2 <= (n / 2) ** 2; Z = nd.grey_closing(M, footprint=f); D = Z - M > glub; r = max(1, int(round(shir * k / 2))); yy, xx = np.ogrid[-r:r + 1, -r:r + 1]; s = nd.binary_opening(D, structure=yy ** 2 + xx ** 2 <= r * r); return s, D, Z
if __name__ == '__main__':
    fn = sys.argv[1]; shir = float(sys.argv[3]) if len(sys.argv) > 3 else .15; glub = float(sys.argv[4]) if len(sys.argv) > 4 else .5
    A = niti(fn); A = A[A[:, 0] < 229] if A[:, 0].max() > 232 and (A[:, 0] > 229).sum() < 400 else A; M, x0, y0, k = karta(A); s, D, Z = provaly(M, k, shir, glub); lab, n = nd.label(s, np.ones((3, 3)))
    if n:
        ob = nd.find_objects(lab); dt = nd.distance_transform_edt(D); w = 2 * nd.maximum(dt, lab, range(1, n + 1)) / k; pl = nd.sum(s, lab, range(1, n + 1)) / k / k; dn = nd.minimum(M, lab, range(1, n + 1)); up = nd.maximum(Z, lab, range(1, n + 1)); c = nd.center_of_mass(s, lab, range(1, n + 1)); o = np.argsort(-w * 100 - pl)
        print('провалов: %d, из них до стола: %d; общая площадь %.1f мм²' % (n, (dn < .01).sum(), pl.sum()))
        for i in o[:10]: print('  ширина %.2f площадь %.2f мм² верх %.1f дно %.1f место [%.1f, %.1f]' % (w[i], pl[i], up[i], dn[i], c[i][1] / k + x0, c[i][0] / k + y0))
    else: print('провалов нет')
    if len(sys.argv) > 2 and sys.argv[2] != '-':
        g = (60 + 190 * M / max(M.max(), 1e-6)).astype(np.uint8) * (M > 0); im = np.stack([g, g, g], 2); q = nd.binary_dilation(s, iterations=3); im[q] = (255, 40, 40); Image.fromarray(im[::-1]).resize((im.shape[1] // 3, im.shape[0] // 3), Image.LANCZOS).save(sys.argv[2])
