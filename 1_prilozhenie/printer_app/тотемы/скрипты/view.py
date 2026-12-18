import sys, pickle, numpy as np
from PIL import Image
PAL = np.array([[242, 240, 234], [40, 40, 40], [200, 32, 40], [38, 150, 75]], float)
def render(tris, W=500, el=15, az=-25, sz=None):
    """tris: list of (V, F, color) в мм. Растеризация по треугольникам (z-буфер)."""
    a, e = np.radians(az), np.radians(el)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    allv = np.concatenate([V for V, F, c in tris]); M = Rx @ R
    P = allv @ M.T
    lo, hi = P.min(0), P.max(0); span = sz or max(hi[0] - lo[0], hi[2] - lo[2]) * 1.08
    s = W / span; cxp = (lo[0] + hi[0]) / 2; czp = (lo[2] + hi[2]) / 2
    Hh = W; img = np.full((Hh, W, 3), 255.0); zb = np.full((Hh, W), -1e9)
    L = np.array([0.5, -0.6, 0.7]); L /= np.linalg.norm(L)
    for V, F, c in tris:
        Q = V @ M.T; T = Q[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        sh = 0.25 + 0.85 * np.abs(n @ (M @ L)) ** 1.5
        X = (T[:, :, 0] - cxp) * s + W / 2; Y = Hh / 2 - (T[:, :, 2] - czp) * s; D = -T[:, :, 1]
        x0 = np.floor(X.min(1)).astype(int); x1 = np.ceil(X.max(1)).astype(int); y0 = np.floor(Y.min(1)).astype(int); y1 = np.ceil(Y.max(1)).astype(int)
        for i in range(len(F)):
            xa, xb, ya, yb = max(x0[i], 0), min(x1[i], W - 1), max(y0[i], 0), min(y1[i], Hh - 1)
            if xa > xb or ya > yb: continue
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            (ax_, ay), (bx, by), (cx_, cy) = zip(X[i], Y[i])
            den = (by - cy) * (ax_ - cx_) + (cx_ - bx) * (ay - cy)
            if abs(den) < 1e-12: continue
            w1 = ((by - cy) * (gx - cx_) + (cx_ - bx) * (gy - cy)) / den; w2 = ((cy - ay) * (gx - cx_) + (ax_ - cx_) * (gy - cy)) / den; w3 = 1 - w1 - w2
            m = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
            if not m.any(): continue
            dd = w1 * D[i, 0] + w2 * D[i, 1] + w3 * D[i, 2]
            yy, xx = gy[m].astype(int), gx[m].astype(int); dz = dd[m]
            ok = dz > zb[yy, xx]; yy, xx, dz = yy[ok], xx[ok], dz[ok]
            zb[yy, xx] = dz; img[yy, xx] = PAL[c] * sh[i]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
def load(n):
    return pickle.load(open(f'out/{n}.pkl', 'rb'))
def assembled(n, explode=0.0):
    d = load(n); out = []
    for i, M in enumerate(d['parts']):
        for c, (V, F) in M.items():
            V = V.astype(float).copy(); V[:, 2] += d['zs'][i] + explode * i; out.append((V, F, c))
    return out
if __name__ == '__main__':
    for n in sys.argv[1:]:
        ims = [render(assembled(n), 420, 10, -20), render(assembled(n), 420, 10, 160), render(assembled(n, 6), 420, 25, -35)]
        W = sum(i.width for i in ims); o = Image.new('RGB', (W, 420), 'white'); x = 0
        for i in ims: o.paste(i, (x, 0)); x += i.width
        o.save(f'out/{n}_view.png')
