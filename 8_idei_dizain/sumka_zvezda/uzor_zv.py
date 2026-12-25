"""Узоры сумки со звездой, сняты с картинки владельца. Метки: 0 — чёрное, 1 — синий, 2 — красный, 3 — зелёный."""
import math, numpy as np
from scipy.spatial import cKDTree
SI, KR, ZE = 1, 2, 3; REL = [None]                             # REL[0] — рельеф вышивки: 1 — верх стежка, меньше — бороздка
def stezh(u, v, sh=2.1, nak=.9, gl=.42, zh=.40):
    """Гладь: косые стежки ёлочкой по обе стороны от жилки (u — вдоль, v — поперёк)."""
    return (1 - gl + gl * np.abs(np.sin(np.pi * (u - nak * np.abs(v)) / sh)) ** .7) * (1 - zh * np.exp(-(v / .5) ** 2))
def shnur(s, v, sh=2.6): return .62 + .38 * np.abs(np.sin(np.pi * (s + .9 * v) / sh)) ** .7      # витой шнур
def klast(L, m):
    """put(фигура, цвет, рельеф): фигура больше 0 — внутри."""
    def put(f, c, r=None):
        q = m & (f > 0); L[q] = c
        if REL[0] is not None: REL[0][q] = 1. if r is None else np.broadcast_to(r, q.shape)[q]
    return put
def pov(x, z, x0, z0, g): c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); X, Z = x - x0, z - z0; return X * c + Z * s, -X * s + Z * c
def list_(u, v, l, w, m=.55):
    """Лист от 0 до l вдоль u, самое широкое место на m, полуширина w; больше 0 — внутри."""
    t = u / l; return w * np.where(t < m, (np.clip(t / m, -9, 1)) ** 1. if False else t / m, (1 - t) / (1 - m)) - np.abs(v)
def cvetok(X, Z, R, n=8, w=.205, r0=.17, m=.62, g=22.5):
    """Цветок из n острых лепестков, между ними чёрные щели."""
    u, v = lepestok(X, Z, n, g); return list_(u - r0 * R, v, R * (1 - r0), w * R, m)
def lepestok(X, Z, n=8, g=22.5): t = np.arctan2(X, Z); ro = np.hypot(X, Z); s = 2 * math.pi / n; f = (t - math.radians(g) + s / 2) % s - s / 2; return ro * np.cos(f), ro * np.sin(f)
def krivaya(P, w):
    P = np.array(P, float); A, B = P[:-1], P[1:]; D = B - A; q = np.maximum((D ** 2).sum(1), 1e-9)
    def f(x, z): Q = np.c_[x, z]; t = np.clip(((Q[:, None] - A) * D).sum(2) / q, 0, 1); return w - np.linalg.norm(Q[:, None] - A - t[..., None] * D, axis=2).min(1)
    return f
def splain(P, n=40):
    from scipy.interpolate import CubicSpline
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return CubicSpline(t, P)(np.linspace(0, t[-1], n))
# завиток «қошқар мүйіз»: две дуги спинами друг к другу; размеры с картинки
_z1 = krivaya(splain([[-18.6, 3.2], [-17.4, 8.0], [-12.4, 10.4], [-6.9, 7.6], [-3.2, 1.6], [-2.6, -1.4], [-5.8, -7.4], [-11.2, -10.6], [-17., -9.8], [-19.6, -6.2]]), 1.75)
_zl = splain([[-18.6, 3.2], [-17.4, 8.0], [-12.4, 10.4], [-6.9, 7.6], [-3.2, 1.6], [-2.6, -1.4], [-5.8, -7.4], [-11.2, -10.6], [-17., -9.8], [-19.6, -6.2]], 400); _zt = cKDTree(_zl); _zs = np.r_[0, np.cumsum(np.hypot(*np.diff(_zl, axis=0).T))]
def zav_rel(X, Z): i = _zt.query(np.c_[-np.abs(X), Z])[1]; t = _zl[np.minimum(i + 1, 399)] - _zl[np.maximum(i - 1, 0)]; t /= np.hypot(*t.T)[:, None]; return shnur(_zs[i], (-np.abs(X) - _zl[i, 0]) * t[:, 1] - (Z - _zl[i, 1]) * t[:, 0])
def zavitok(X, Z): return np.maximum(_z1(-np.abs(X), Z), np.minimum(3.4 - np.abs(X), 3.6 - np.abs(Z)))
def serdce(X, Z, r=3.2):
    """Маленькое сердечко остриём вниз."""
    x = np.abs(X); return np.maximum(r * .60 - np.hypot(x - r * .47, Z - r * .34), np.minimum((.80 * (Z + r * 1.05) - x) * .78, r * .30 - Z))
def korona(X, Z): return np.maximum.reduce([list_(Z + 2.6, X, 6.2, 1.5), *[list_(*pov(Z + 2.4, X, 0, 0, g), 5.4, 1.35) for g in (34, -34)]])
def zvet4(X, Z, L, rel=False):
    """Зелёный цветок с картинки: четыре широких зубчатых листа длиной L=(верх, право, низ, лево), между ними короткие; rel — рельеф: жилки, стежки и бороздки между листьями."""
    q = np.mean(L); F = [6.2 - np.hypot(X, Z)]; S = [np.ones_like(X)]
    for i in range(8):
        l, w = (L[i // 2], .335 * q) if i % 2 == 0 else (.70 * q, .20 * q); g = math.radians(45 * i); a, b = X * math.sin(g) + Z * math.cos(g), X * math.cos(g) - Z * math.sin(g); zu = .8 * np.abs((((a + .35 * np.abs(b)) / 3.4) % 1) - .5) * 2 if i % 2 == 0 else 0.; F.append(list_(a, b, l, w, .45) - zu * (a > .34 * l) * (a < .9 * l)); S.append(stezh(a, b, 2.3, .8, .45, .5))
    F = np.array(F); r = F.max(0)
    if not rel: return r
    W = F.copy(); W[0] = -99; j = W.argmax(0); W2 = np.sort(W, 0)[-2:]; return np.take_along_axis(np.array(S), j[None], 0)[0] * (1 - .6 * np.exp(-((W2[1] - W2[0]) / .7) ** 2) * (W2[0] > -.6))
def krest(X, Z, R=6.6): return cvetok(X, Z, R, 4, .25, .16, .55, 0.)
def zubcy(x, z, z0, sh, h, t, niz=0.):
    """Ряд треугольников «ΛΛΛ»: z0 — низ, h — высота, t — толщина линии по высоте, niz — толщина нижней линии."""
    f = np.abs((x / sh) % 1 - .5) * 2; q = np.minimum(z - z0 - (1 - f) * (h - t), z0 + (1 - f) * (h - t) + t - z); return np.maximum(q, np.minimum(z - z0, z0 + niz - z)) if niz else q
def feston(x, z, zl, sh, t, h):
    """Зелёная линия, под ней зубчики остриём вниз."""
    f = np.abs((x / sh) % 1 - .5) * 2; return np.maximum(t / 2 - np.abs(z - zl), np.minimum(zl - z, (h * (1.28 - 1.62 * f)) - (zl - z)) * .8)
def rostok(X, Z): return np.maximum.reduce([np.minimum(1.15 - np.abs(X), 1.8 - np.abs(Z + 2.4))] + [list_(*pov(Z + 1.6, X, 0, 0, g), 8.2, 1.75, .6) for g in (30, -30)])
def romb(X, Z, a, b, t):
    q = 1 - np.abs(X) / a - np.abs(Z) / b; k = 1 / math.hypot(1 / a, 1 / b); return np.minimum(q * k, t - q * k)
def vetka(X, Z):
    """Зелёная веточка между цветками: сверху и снизу по три листа, посередине два ромба."""
    r = [romb(X, Z - 6.3, 4.3, 5.2, 1.75), romb(X, Z + 4.0, 4.3, 5.2, 1.75)]
    for g in (0, 38, -38): r.append(list_(*pov(Z - 11.2, X, 0, 0, g), 7.6, 1.45, .6)); r.append(list_(*pov(-Z - 8.8, X, 0, 0, g), 8.4, 1.5, .62))
    return np.maximum.reduce(r)
def zigzag(x, z, zc, sh, am, t): f = np.abs((x / sh) % 1 - .5) * 2; return t - np.abs(z - zc - am * (2 * f - 1))
def verh_uz(L, x, Z, m):
    """Верх лица и зада одинаковый: цветы на рогах, веточки под дугой, зелёная линия с зубчиками, красные треугольники."""
    ax = np.abs(x); put = klast(L, m); zl = 149.4 + 6.2 * (x / 88.) ** 2; zr = 136.2 + 5.6 * (np.maximum(ax - 10, 0) / 78.) ** 2
    put(feston(x, Z, zl, 9.6, 2.3, 4.7), ZE, shnur(x, Z - zl)); put(np.minimum(zubcy(x + 4.8, Z, zr, 9.6, 7.3, 2.8, 1.8), 98. - ax), KR, shnur(x, Z - zr))
    put(np.minimum(zubcy(x + 4.8, 2 * zr - Z, zr - 1.5, 9.6, 7.3, 2.8), np.minimum(98. - ax, ax - 74.)), KR, shnur(x, Z - zr))                                  # по краям — ромбы с крестами
    X, Y = ax - 80.6, Z - 169.8; put(cvetok(X, Y, 14.8), KR, stezh(*lepestok(X, Y))); put(2.5 - np.hypot(X, Y), ZE)
    for x0, z0, g in ((49.6, 161.2, 14), (43.2, 157.3, -36), (35.4, 154.9, 24)): u, v = pov(ax, Z, x0, z0, g); put(list_(u + 4.3, v, 8.6, 1.95, .5), KR, stezh(u, v))
    put(rostok(ax - 59.5, Z - 157.2), ZE)
def per_uz(L, x, Z, m):
    """Низ переда и зада (владелец 25.12.2026: из двух узоров один, лучший, на обе стороны): цветы, зелёные цветы, завитки."""
    ax = np.abs(x); put = klast(L, m)
    X, Y = ax - 92.4, Z - 101.; put(cvetok(X, Y, 15.), KR, stezh(*lepestok(X, Y))); put(2.5 - np.hypot(X, Y), ZE)
    for x0, z0, g, Ls in ((89.6, 67.4, -14, (17.2, 15.6, 17.2, 17.)), (37.6, 21.9, 14, (13.8, 19.2, 13.4, 18.6))): X, Y = pov(ax, Z, x0, z0, g); put(zvet4(X, Y, Ls), ZE, zvet4(X, Y, Ls, True)); put(krest(X, Y), KR); put(1.25 - np.hypot(X, Y), ZE)
    X, Y = pov(ax, Z, 70.4, 38., 47); put(zavitok(X, Y), KR, zav_rel(X, Y)); put(zavitok(x, Z - 18.4), KR, zav_rel(x, Z - 18.4))
    for s in (-1, 1): put(serdce(X - s * 11.6, Y + .4, 3.), KR)
    put(serdce(ax - 11.6, Z - 18., 3.), KR); put(korona(x, Z - 27.6), KR); put(korona(*pov(X, Y, 0, 9.6, 0)), KR); put(korona(*pov(X, Y, 0, -10.4, 180)), KR)
    for x0, z0, g in ((104.4, 76.4, 20), (79.4, 80.2, -25), (98.4, 50.2, 40), (76.8, 60.6, -60), (46.4, 36.2, -10), (24.6, 31.4, -30), (28.4, 8.8, 200), (53.2, 11.8, 160)): put(serdce(*pov(ax, Z, x0, z0, g), 3.), KR)
    for x0, z0, g in ((75.4, 84.6, -14), (77.4, 121.6, -8), (101.4, 122.4, 10)): put(rostok(*pov(ax, Z, x0, z0, -g)), ZE)
def bok_uz(L, y, Z, m):
    """Бока: те же цветы, зелёный цветок и завиток, что на лице; полоски сверху переходят с лица."""
    ay = np.abs(y); put = klast(L, m)
    put(feston(y, Z, 156.2, 9.6, 2.3, 4.7), ZE, shnur(y, Z)); put(zubcy(y + 4.8, Z, 142.4, 9.6, 7.3, 2.8, 1.8), KR, shnur(y, Z)); put(zubcy(y + 4.8, 2 * 142.4 - Z, 140.9, 9.6, 7.3, 2.8), KR, shnur(y, Z)); put(rostok(y, Z - 173.), ZE); put(serdce(y, Z - 165.2, 3.), KR)
    put(rostok(ay - 19., Z - 122.), ZE); put(cvetok(y, Z - 124., 7.6, 4, .24, .1, .55, 0.), KR); put(cvetok(y, Z - 101., 14.6), KR, stezh(*lepestok(y, Z - 101.))); put(2.5 - np.hypot(y, Z - 101.), ZE)
    X, Y = y, Z - 63.; put(zvet4(X, Y, (17., 17.6, 17., 17.6)), ZE, zvet4(X, Y, (17., 17.6, 17., 17.6), True)); put(krest(X, Y), KR); put(1.25 - np.hypot(X, Y), ZE); put(zavitok(y, Z - 25.4), KR, zav_rel(y, Z - 25.4)); put(korona(y, Z - 34.8), KR); put(serdce(ay - 11.6, Z - 25., 3.), KR)
    for y0, z0, g in ((22.4, 83.2, -18), (21.4, 44.4, 24)): put(serdce(*pov(ay, Z, y0, z0, g), 3.), KR)
def kaima(o, s, z):
    """Кайма крышки: красный зигзаг, по обе стороны от него зелёные треугольники. o — глубина от края кармана, s — место вдоль каймы."""
    e = (o - 8.) / 9.2; f = np.abs((s / 8.9 + .5) % 1 - .5) * 2; a = e - f; REL[0] = np.where(np.abs(a) < .31, shnur(o * 1.2, a * 3), .52 + .22 * np.abs(np.sin(np.pi * o / 1.9)) ** .7); return np.where((e < 0) | (e > 1), 0, np.where(np.abs(a) < .31, KR, ZE))
