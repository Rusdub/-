import struct, numpy as np
def load(p):
    b = open(p, 'rb').read(); o = 0
    def I():
        nonlocal o; v = struct.unpack('>i', b[o:o + 4])[0]; o += 4; return v
    out = []
    for _ in range(I()):
        n = I(); v = np.frombuffer(b, '>f4', n, o).astype(np.float32).reshape(-1, 3); o += 4 * n
        n = I(); t = np.frombuffer(b, '>i4', n, o).astype(np.int64).reshape(-1, 3); o += 4 * n
        n = I(); tc = np.frombuffer(b, '>i4', n, o).astype(np.int64) & 0xFFFFFFFF if n else None; o += 4 * n
        col = I(); out.append((v, t, tc, col))
    return out
def rgb(tc): return np.c_[(tc >> 16) & 255, (tc >> 8) & 255, tc & 255]
def splat(v, t, tc, out, view='front', W=700):
    from PIL import Image
    c = v[t].mean(1); col = rgb(tc)
    if view == 'front': X, Y, D = c[:, 0], c[:, 2], -c[:, 1]
    elif view == 'side': X, Y, D = c[:, 1], c[:, 2], c[:, 0]
    else: X, Y, D = c[:, 0], c[:, 1], c[:, 2]
    s = (W - 20) / max(np.ptp(X), np.ptp(Y)); H = int(np.ptp(Y) * s) + 20; Wd = int(np.ptp(X) * s) + 20
    ix = ((X - X.min()) * s + 10).astype(int); iy = (H - 10 - (Y - Y.min()) * s).astype(int)
    o = np.argsort(D)                                        # дальние сначала, ближние поверх
    img = np.full((H, Wd, 3), 235, np.uint8); img[iy[o], ix[o]] = col[o]
    Image.fromarray(img).save(out)
