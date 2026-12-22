"""ДЕТСКАЯ 20x8 см: всё в «взрослых» мм, на деталь умножить на KD = 200/255. Мюля-хамелеон по картинке. X — поперёк, Y — к носку, Z — вверх, мм. Стопа владельца: длина 255, ширина принята 100.
Верх = пологий скат (разворачиваемая поверхность, рёбра прямые) + крутая стенка носка высотой HWALL с зубцами."""
import math, os, numpy as np
import maski2
MELKO = os.environ.get('MELKO') == '1'                   # рёбра вдвое мельче, уклон тот же
ALF = math.radians(29.0); TA = math.tan(ALF); P, HR = (5.0, 4.0) if MELKO else (10.0, 8.0)
ZF = 10.0; ZR = 25.0; HWALL = 18.0; TW = 3.5              # стелька, верх борта, стенка носка, толщина основы верха
FOOT = 255.0; HW = 58.5; LU = 113.0; HA = LU * TA; YT = 137.0; Y0 = YT - LU; NC = 12 if MELKO else 6
KD = 200 / 255
AX = np.array([0, math.cos(ALF), -math.sin(ALF)]); ex = 2.6
th = np.linspace(0, math.pi / 2, 4000); ax_ = np.r_[HW * np.sin(th) ** (2 / ex), HW]; az_ = np.r_[HA * np.cos(th) ** (2 / ex), -90.0]
sl = np.r_[0, np.cumsum(np.hypot(np.diff(ax_), np.diff(az_) * math.cos(ALF)))]
def prof(s): a = np.abs(s); return np.sign(s) * np.interp(a, sl, ax_), np.interp(a, sl, az_)
def surf(s, y): x, za = prof(s); return np.stack([x + 0 * y, y + 0 * x, ZR + HWALL + za - (y - Y0) * TA], -1)
def normal(s):
    e = 0.05; x1, z1 = prof(s - e); x2, z2 = prof(s + e); dx, dz = x2 - x1, z2 - z1
    n = np.stack([-dz, dx * TA, dx], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def zfold(y): return ZR + HWALL * ss((y - 0) / 75.0) - 5 * ss((25 - y) / 40.0)      # перелом: у носка высоко, по бокам сходит в подошву
def yfold(s):
    lo, hi = np.full(np.shape(s), -150.0), np.full(np.shape(s), 200.0); _, za = prof(s)
    for _ in range(50):
        m = (lo + hi) / 2; up = ZR + HWALL + za - (m - Y0) * TA > zfold(m); lo = np.where(up, m, lo); hi = np.where(up, hi, m)
    return lo
def yopen(s): _, za = prof(s); return Y0 - 3 - 66 * (np.maximum(HA - za, 0) / (HA + 42)) ** 1.25
VL = np.array([-0.60, 0.70, 0.36]); VL /= np.linalg.norm(VL)
IR, DM = maski2.iron(), maski2.doom()
CS, CY, FH = 1.0, Y0 + 47.5, 77.0
PADD = 0
def art(side, Q3):
    v = VL * np.array([1.0 if side < 0 else -1.0, 1, 1]); e = np.cross(v, AX); e /= np.linalg.norm(e); e = e if e[0] > 0 else -e
    ap = AX - v * (AX @ v); ap /= np.linalg.norm(ap); C = surf(np.array(CS * (1 if side < 0 else -1)), np.array(CY)); Q = Q3 - C
    u = Q @ e / FH; w = Q @ ap / FH + 0.5; A = IR if side < 0 else DM
    pd = 0 if side < 0 else PADD
    i = np.clip(((u - maski2.X0) * maski2.R).astype(int) + pd, 0, A.shape[1] - 1); j = np.clip(((w - maski2.Y0) * maski2.R).astype(int) + pd, 0, A.shape[0] - 1); return A[j, i]
def path(s, nm=300, nw=70):
    """нить поверхности для каждого s: скат -> скруглённый перелом -> стенка. Возвращает точки, нормали, долю стенки (1 перелом … 0 подошва)"""
    y0, y1 = yopen(s), yfold(s); n1 = normal(s); d = 0.2; o = lambda q: np.stack([prof(q)[0], yfold(q)], -1)
    t = o(s + d) - o(s - d); n2 = np.stack([-t[:, 1], t[:, 0], 0 * s], -1); n2 /= np.linalg.norm(n2, axis=1, keepdims=True) + 1e-9
    n2 *= np.where((n2 * np.stack([prof(s)[0], yfold(s) - 40, 0 * s], -1)).sum(1) < 0, -1, 1)[:, None]
    yy = y0[:, None] + (y1 - y0)[:, None] * np.linspace(0, 1, nm)[None]; A = surf(np.repeat(s[:, None], nm, 1), yy); F = A[:, -1]
    q = np.linspace(0, 1, nw)[None, 1:, None]; B = np.repeat(F[:, None], nw - 1, 1).copy(); zb = ZR - 1.5; B[..., 2] = F[:, None, 2] + (zb - F[:, None, 2]) * q[..., 0]
    X = np.concatenate([A, B], 1); wl = np.concatenate([np.ones_like(yy), 1 - np.repeat(q[..., 0], len(s), 0)], 1)
    wd = np.minimum(np.maximum(F[:, 2] - zb, 0.01), 1e9)[:, None]
    # поворот нормали у перелома на длине ±5 мм
    a = np.concatenate([(yy - y1[:, None]) / math.cos(ALF), wd * np.repeat(q[..., 0], len(s), 0)], 1); k = ss((a + 4) / 8)[..., None] * np.minimum(1, wd / 8)[..., None]
    N = n1[:, None] * (1 - k) + n2[:, None] * k; N /= np.linalg.norm(N, axis=-1, keepdims=True); return X, N, wl, (yy, y0, y1)
def foot():
    """грубая стопа EU40 с носком: (отступ от кончика пальцев, полуширина, высота)"""
    T = np.array([(2, 18, 17), (8, 30, 24), (20, 41, 27), (40, 48, 33), (60, 50, 42), (75, 50, 49), (90, 48, 57), (105, 44, 65), (112, 42, 68)], float); return T
def check():
    tip = YT - TW - 6.0; r = []; g = np.linspace(-HW * 1.4, HW * 1.4, 4001); 
    for d, w, h in foot():
        y = tip - d; best = 99
        for a in np.linspace(0, math.pi / 2, 25):
            x = w * math.cos(a) ** 0.8; z = ZF + h * math.sin(a) ** 0.8
            xs, za = prof(g); zt = ZR + HWALL + za - (y - Y0) * TA; c = np.interp(x, xs[2000:], zt[2000:]) if x < HW - .01 else -9
            yf = np.interp(x, xs[2000:], yfold(g[2000:])) if x < HW - .01 else -9
            best = min(best, (c - z) * math.cos(ALF) - TW, HW - TW - x if y < yf - 1 else yf - y - TW)
        r.append((d, h, round(best, 1)))
    return r
if __name__ == '__main__': print('запас вокруг стопы, мм (отступ от пальцев, высота стопы, запас):', check())
