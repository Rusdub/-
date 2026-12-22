import math, numpy as np, forma as f
def grid(PT, cols=None, wrap=False):
    n, m = PT.shape[:2]; V = PT.reshape(-1, 3); q = []; idx = np.arange(n * m).reshape(n, m)
    if wrap: idx = np.r_[idx, idx[:1]]
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); return V, F
def upper():
    out = []; smax = float(np.interp(0, -f.az_ - 45, f.sl)); NK = int(smax // f.P) + 1
    for k in range(-NK, NK + 1):
        sc = k * f.P
        if float(f.yfold(np.array([sc]))[0] - f.yopen(np.array([sc]))[0]) < 8: continue
        for side in (-1, 1):
            s = np.linspace(sc, sc + side * f.P / 2, 21); s = s if side > 0 else s[::-1]; d = np.abs(s - sc)[:, None]
            X, N, wl, (yy, y0, y1) = f.path(s); m = yy.shape[1]; op = np.ones(X.shape[:2]); op[:, :m] = np.clip((yy - y0[:, None] + 1) / 7.0, 0, 1)
            h = np.maximum(0, f.HR * np.minimum(wl, op) - f.HR * d / (f.P / 2)); Q = X + N * h[..., None]
            nr = np.cross(Q[-1, 150] - Q[0, 150], f.AX); nr = nr if nr @ N[10, 150] > 0 else -nr; sd = -1 if nr[0] < 0 else 1; panel = abs(k) <= f.NC
            col = f.art(sd, Q) if panel else np.full(h.shape, 5); col = np.where((col == 4) & (wl < 1), 0 if sd > 0 else 1, col); h = np.where(col == 4, np.maximum(0, h - 1.0), h)
            fl = h <= 0.02
            if panel: col = np.where(fl & (wl < 1), 1 if sc < 0 or (sc == 0 and side < 0) else 0, np.where(fl & (wl >= 1), 4, col))
            V, F = grid(X + N * h[..., None]); out.append((V, F, col[:-1, :-1].reshape(-1)))
    s = np.linspace(-smax, smax, 300); X, N, wl, _ = f.path(s); X[:, -1, 2] -= 2; B = X - N * f.TW; V, F = grid(X - N * 0.05); out.append((V, F, np.full(len(F), 5))); V, F = grid(B); out.append((V, F, np.full(len(F), 5)))
    e = np.linspace(0, math.pi, 9)[None, :, None]; mid = (X[:, 0] + B[:, 0]) / 2; r = (X[:, 0] - B[:, 0]) / 2 * 1.5; bk = np.tile(-f.AX, (len(s), 1)) * f.TW * 0.75        # валик по краю проёма
    V, F = grid(mid[:, None] + r[:, None] * np.cos(e) + bk[:, None] * np.sin(e) * 1.6); out.append((V, F, np.full(len(F), 5))); return out
def outline(n=1080):
    """контур подошвы: носок по стенке верха, дальше талия и пятка"""
    s = np.linspace(0, 130, 1500); x = f.prof(s)[0]; y = f.yfold(s); k = y > 38; toe = np.c_[x[k], y[k]]
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter1d
    yb = f.YT - f.TW - 6 - 252 - 10; Y = np.array([yb + 22, yb + 45, yb + 80, yb + 115, 2, 24, 38]); X = np.array([37.5, 41, 42.0, 43.5, 50.0, 54.3, f.HW]); yy = np.linspace(38, yb + 22, 300); side = np.c_[PchipInterpolator(Y, X)(yy), yy]
    a = np.linspace(0, math.pi / 2, 120); heel = np.c_[37.5 * np.cos(a) ** 0.85, yb + 22 - 22 * np.sin(a) ** 0.85]
    H = np.r_[toe, side[1:], heel[1:]]; H[-1, 0] = 0; H = np.r_[H, (H * [-1, 1])[::-1][1:-1]]; q = np.r_[H, H[:1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, d[-1], n, endpoint=False)
    O = np.c_[np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])]; return gaussian_filter1d(O, 2, axis=0, mode='wrap')
def sole():
    from scipy.ndimage import gaussian_filter1d
    O = outline(); n = len(O); T = np.roll(O, -3, 0) - np.roll(O, 3, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.c_[T[:, 1], -T[:, 0]]
    if (N * (O - O.mean(0))).sum() < 0: N = -N
    N = gaussian_filter1d(N, 6, axis=0, mode='wrap'); N /= np.linalg.norm(N, axis=1, keepdims=True); y = O[:, 1]
    back = f.ss((-20 - y) / 75); rim = f.ZR + 0.5 + 17 * back; bot = 9 * np.clip((y - 78) / 62, 0, 1) ** 2 + 4 * np.clip((-100 - y) / 34, 0, 1) ** 2
    ring = lambda ins, z: np.c_[O - N * np.broadcast_to(ins, n)[:, None], np.broadcast_to(z, n)]
    sidek = f.ss((92 - y) / 14) * f.ss((y + 128) / 10); R = [ring(12.0, bot), ring(6.5, bot)]
    vs = np.linspace(0, 1, 90)
    for v in vs:                                           # борт гранями: нижний скос, крутая грань, верхний скос, полочка
        z = bot + (rim - bot) * v; b = np.interp(v, [0, .30, .36, .80, .93, 1], [4.5, -2.0, -3.6, -4.6, -3.4, -2.6])
        # косые клинья: за каждым разрезом блок выступает и плавно уходит внутрь к следующему
        g = ((y - 60) + (z - 12) * 1.0) / 43.0; fr = g - np.floor(g); saw = 3.2 * (1 - fr) - 1.0; vv = 0.075 + 0.13 * (1 - v); cut = np.clip(1 - np.minimum(fr, 1 - fr) / vv, 0, 1) * 9.0
        R.append(ring(b + sidek * (saw + cut) * np.interp(v, [0, .78, .93, 1], [1, 1, .35, 0]), z))
    R += [ring(0.8, rim + 1.0), ring(4.0, rim + 0.6), ring(6.0, rim - 1.2), ring(7.0, np.maximum(f.ZF + 4, rim - 14)), ring(10.0, f.ZF)]
    R = np.stack(R, 1); V, F = grid(R, wrap=True); out = [(V, F, np.full(len(F), 5))]
    for r, c in ((R[:, 0], 5), (R[:, -1], 6)):
        V = np.r_[r, [[0, 0, r[:, 2].mean()]]]; i = np.arange(n); out.append((V, np.stack([i, (i + 1) % n, np.full(n, n), np.full(n, n)], -1), np.full(n, c)))
    a = math.pi / 4; W = R[:, :, :2].reshape(-1, 2) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); print('габарит', (R.reshape(-1, 3).max(0) - R.reshape(-1, 3).min(0)).round(), 'по диагонали стола', (W.max(0) - W.min(0)).round(1)); return out
def build():
    V, F, C, o = [], [], [], 0
    for v, q, c in upper() + sole(): V.append(v); F.append(q + o); C.append(c); o += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)
if __name__ == '__main__':
    V, F, C = build(); np.savez('/tmp/claude-0/s/129253375569/scratchpad/mul/v2.npz', V=V, F=F, C=C); print(len(V), V.min(0).round(1), V.max(0).round(1))
