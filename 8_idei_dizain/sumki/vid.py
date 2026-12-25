"""Вид сумки по нитям из файла: python3 vid.py файл.gcode выход.png [вид=g] [шаг=.3] [путей=12] [xmax=101] [ширина высота]"""
import sys, os, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z + '/../sumka_yurta']
import vid_yurta as v
def kosa(P, c, r=1.75, w=2.5):
    """Коса из трёх прядей вдоль линии P — только для картинки, печатается отдельным файлом."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, s[-1], .5); Q = np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; Y = np.array([0, 1., 0]); S = np.cross(T, Y); n = np.linalg.norm(S, axis=1); S[n < .3] = [1, 0, 0]; S /= np.linalg.norm(S, axis=1)[:, None]; N = np.cross(S, T); r_ = []
    k = np.clip(np.minimum(t, t[-1] - t) / 10, .15, 1)
    for i in range(3):
        f = 2 * np.pi * (t / 16 + i / 3); G = Q + S * (w * k * np.sin(f))[:, None] + N * (1.1 * k * np.sin(2 * f))[:, None]
        for dz in np.arange(-r, r, .3) + .15: h = np.sqrt(r * r - dz * dz); r_.append(np.c_[G[:, 0] - .3, G[:, 1], G[:, 0] + .3, G[:, 1], G[:, 2] + dz, np.full(len(G), .3), np.full(len(G), 2 * h), np.full(len(G), c)])
    return np.vstack(r_).astype(np.float32)
def remen(P, L, maska, c, t=2.1):
    """Плоский ремень: P — линия (точки 3D), L — направление ширины в каждой точке, maska(s, w) — где есть материал."""
    P = np.array(P, float); L = np.array(L, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.arange(0, s[-1], .28); w = np.arange(-24., 24.1, .28) if c == 3 else np.arange(-13, 13, .28); I = lambda Q: np.c_[[np.interp(u, s, Q[:, i]) for i in range(3)]].T; Q = I(P); W = I(L); W /= np.linalg.norm(W, axis=1)[:, None]; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, W); m = maska(u[:, None], w[None]); r = []
    for o in np.arange(-t / 2 + .15, t / 2, .3):
        G = (Q[:, None] + W[:, None] * w[None, :, None] + N[:, None] * o)[m]; r.append(np.c_[G[:, 0] - .22, G[:, 1], G[:, 0] + .22, G[:, 1], G[:, 2], np.full(len(G), .44), np.full(len(G), .44), np.full(len(G), c)])
    return np.vstack(r).astype(np.float32)
def main():
    a = sys.argv; fn, out = a[1:3]; q = a[3] if len(a) > 3 else 'g'; st = float(a[4]) if len(a) > 4 else .3; spp = int(a[5]) if len(a) > 5 else 12; xm = float(a[6]) if len(a) > 6 else 101.
    if os.environ.get('BEL'):
        import types; r0 = v.subprocess.run
        def run(q, **k):
            if 'steklo' in q[0]:
                for f in q:
                    if 'mat_' in str(f): t = open(f).read().replace('1 0 .020 .020 .023 .55', '1 0 .86 .85 .82 .5'); open(f, 'w').write(t)
            return r0(q, **k)
        v.subprocess = types.SimpleNamespace(run=run)
    d = out + '_tmp'; os.makedirs(d, exist_ok=True); v.S = d + '/'; v.bins(); A = v.niti(fn); A = A[np.maximum(A[:, 0], A[:, 2]) < xm]; h = A[:, 4].max() / 2; m = os.environ.get('SUMKA')
    if m:
        import importlib; sys.path[:0] = [Z, Z + '/../klatch']; R = getattr(importlib.import_module(m), 'RUCH', [])
        for e in R: A = np.vstack([A, kosa(np.array(e[0], float), e[1]) if len(e) == 2 else remen(*e)]); h = max(h, A[:, 4].max() / 2)
    n, lo = v.obem(A, st)
    vv = getattr(sys.modules.get(m or ''), 'VID', {}); c = {'g': (-66, 17, 1000, 4000, 0, 0, h), 'v': (-68, 48, 1000, 3800, 0, 0, h), 'p': (-90, 5, 1000, 4000, 0, 0, h), 'z': (70, 17, 1000, 4000, 0, 0, h)}[q]; c = vv.get(q, c); v.kadr(c, 1200, 1100, 'k', n, lo, st, spp).save(out)
    for f in os.listdir(d): os.remove(d + '/' + f)
    os.rmdir(d)
main()
