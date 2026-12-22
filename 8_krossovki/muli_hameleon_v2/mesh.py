import math, numpy as np, forma as f
def grid(PT, cols=None, wrap=False):
    n, m = PT.shape[:2]; V = PT.reshape(-1, 3); q = []; idx = np.arange(n * m).reshape(n, m)
    if wrap: idx = np.r_[idx, idx[:1]]
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); return V, F
def upper():
    out = []; S = 0.25; smax = float(np.interp(0, -f.az_, f.sl)); NK = int(smax // f.P) + 3
    for k in range(-NK, NK + 1):
        sc = k * f.P
        for side in (-1, 1):
            s = np.linspace(sc, sc + side * f.P / 2, 17); s = s if side > 0 else s[::-1]
            sm = np.full(17, sc)
            y1 = float(f.ytoe(np.array([sc]))[0]) ; y0 = float(f.yopen(np.array([sc]))[0]); 
            yb, ye = f.yopen(s), f.ytoe(s) + 5
            if y1 - y0 < 9: continue
            t = np.linspace(0, 1, 420); Y = yb[:, None] + (ye - yb)[:, None] * t[None]; SS = np.repeat(s[:, None], 420, 1)
            h = f.rib(SS, Y, y0 - 1.5, y1 + 2.0); n3 = f.normal(s); X = f.surf(SS, Y) + n3[:, None, :] * h[..., None]
            nr = np.cross(X[-1, 200] - X[0, 200], f.AX); nr = nr if nr @ n3[8] > 0 else -nr       # чья это грань: решает, с какой стороны её видно
            sd = -1 if nr[0] < 0 else 1; col = f.art(sd, X) if abs(k) <= f.NC else np.full(SS.shape, 5)
            h = np.where(col == 4, np.maximum(0, h - 0.9), h)
            X = f.surf(SS, Y) + f.normal(s)[:, None, :] * h[..., None]
            V, F = grid(X); c = col[:-1, :-1].reshape(-1).copy(); hh = h[:-1, :-1].reshape(-1); c[hh <= 0.02] = 5
            out.append((V, F, c))
    s = np.linspace(-smax - 6, smax + 6, 240); Y = f.yopen(s)[:, None] + (f.ytoe(s) + 5 - f.yopen(s))[:, None] * np.linspace(0, 1, 60)[None]    # изнанка и торец проёма
    SS = np.repeat(s[:, None], 60, 1); A = f.surf(SS, Y); B = A - f.normal(s)[:, None] * 3.2; V, F = grid(B); out.append((V, F, np.full(len(F), 5)))
    V, F = grid(np.stack([A[:, 0], B[:, 0]], 1)); out.append((V, F, np.full(len(F), 5))); return out
def outline(n=720):
    """контур подошвы: носок совпадает с линией верха, дальше талия и пятка"""
    x = np.linspace(0, f.HW * 0.9999, 400); a = np.interp(x, f.ax_[:-1], f.az_[:-1]); toe = np.c_[x, f.Y0 + a / math.tan(f.ALF)][::1]
    side = np.array([(51.0, 40), (50.0, 22), (46.5, 0), (42.0, -28), (39.0, -60), (38.0, -88), (35.0, -110), (27.0, -125), (15.0, -132), (0, -134)], float)
    from scipy.interpolate import PchipInterpolator, splprep, splev
    t, _ = splprep(side.T, s=2.0, k=3); q = np.array(splev(np.linspace(0, 1, 300), t)).T; q[-1, 0] = 0
    H = np.r_[toe, q]; H = np.r_[H, (H * [-1, 1])[::-1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]; u = np.linspace(0, d[-1], n, endpoint=False); return np.c_[np.interp(u, d, H[:, 0]), np.interp(u, d, H[:, 1])]
def sole():
    O = outline(); n = len(O); T = np.roll(O, -3, 0) - np.roll(O, 3, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.c_[T[:, 1], -T[:, 0]]
    if (N * (O - O.mean(0))).sum() < 0: N = -N
    from scipy.ndimage import gaussian_filter1d; N = gaussian_filter1d(N, 5, axis=0, mode='wrap'); N /= np.linalg.norm(N, axis=1, keepdims=True)
    y = O[:, 1]; back = np.clip((25 - y) / 110, 0, 1); back = back * back * (3 - 2 * back); rim = f.ZR + 13 * back; toe = np.clip((y - 70) / 62, 0, 1) ** 2 * 7
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]; out = []
    def ring(ins, z): p = O - N * np.asarray(ins).reshape(-1, 1) if np.ndim(ins) else O - N * ins; return np.c_[p, np.broadcast_to(z, n)]
    R = []
    R.append(ring(9.0, toe + 0.0)); 
    for v in np.linspace(0, 1, 40):                        # борт: снизу фаска, широкая полка, косые прорези «рёбра под 45°»
        z = toe + (rim - toe) * v; bulge = np.interp(v, [0, .16, .58, .66, 1], [2.5, -3.2, -3.8, -0.8, 0.2])
        g = ((per + z * 1.0 * np.sign(O[:, 0] + 1e-9)) % 34.0); cut = np.clip(1 - np.abs(g - 17) / 2.2, 0, 1) * 3.0 * np.interp(v, [0, .05, .56, .62], [1, 1, 1, 0]) * (np.abs(O[:, 0]) > 24) * np.clip((95 - y) / 20, 0, 1)
        R.append(ring(bulge + cut - 1.2, z))
    R += [ring(2.5, rim + 1.3), ring(5.0, rim + 0.8), ring(6.5, rim - 1.0), ring(8.5, np.maximum(13.0, rim - 9)), ring(12.0, 12.5 + 0 * rim)]
    V, F = grid(np.stack(R, 1), wrap=True); out.append((V, F, np.full(len(F), 5)))
    for r, fl in ((R[0], 1), (R[-1], 0)):
        V = np.r_[r, [[0, 0, r[:, 2].mean()]]]; i = np.arange(n); j = (i + 1) % n; F = np.stack([i, j, np.full(n, n), np.full(n, n)], -1); out.append((V, F, np.full(n, 6 if not fl else 5)))
    return out
def build():
    V, F, C, o = [], [], [], 0
    for v, q, c in upper() + sole(): V.append(v); F.append(q + o); C.append(c); o += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)
if __name__ == '__main__':
    V, F, C = build(); np.savez('/tmp/claude-0/s/129253375569/scratchpad/mul/v2.npz', V=V, F=F, C=C); print(len(V), V.min(0).round(1), V.max(0).round(1))
