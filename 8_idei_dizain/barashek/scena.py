"""G-code → нити для вида: python3 -I ... ; niti(файл) → массив [слой, x0,y0,x1,y1,z,полуширина,полувысота,головка]"""
import math, numpy as np
def niti(fn, flow=1.03):
    L = -1; x = y = z = 0.; h = .3; T = 0; R = []
    for l in open(fn):
        if l.startswith(';LAYER:'): L = int(l[7:]); continue
        if l.startswith(';H'): 
            try: h = float(l[2:])
            except ValueError: pass
            continue
        if l[0] == 'T' and l[1:2].isdigit(): T = int(l[1]); continue
        if l[:2] not in ('G0', 'G1') or L < 0: continue
        v = {w[0]: float(w[1:]) for w in l.split(';')[0].split()[1:]}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); e = v.get('E', 0.); d = math.hypot(nx - x, ny - y)
        if e > 0 and d > 1e-3: R.append((L, x, y, nx, ny, z, e * 2.40528 / flow / h / d / 2, h / 2, T))
        x, y = nx, ny
    return np.array(R, np.float64)
def zapis(fn, A, cvet, D=(0, 0, 0)):
    """Нити в плоскости слоя: сдвиг D; cvet — число или массив."""
    S = np.zeros((len(A), 11), np.float32); S[:, 0] = 2; S[:, 1] = cvet; S[:, 2] = A[:, 1] - D[0]; S[:, 3] = A[:, 2] - D[1]; S[:, 4] = A[:, 3] - D[0]; S[:, 5] = A[:, 4] - D[1]; S[:, 6] = A[:, 5] - A[:, 7] - D[2]; S[:, 7] = A[:, 6]; S[:, 8] = A[:, 7]; S.tofile(fn)
