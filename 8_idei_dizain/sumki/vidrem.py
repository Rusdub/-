"""Ремни и ручки для картинки: та же форма, что печатается плоской."""
import numpy as np
from scipy.interpolate import CubicSpline
def liniya(T, n=400): T = np.array(T, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; return CubicSpline(t, T)(np.linspace(0, t[-1], n))
def polosa(T, W, hw, c, koncy=0., t=2.2):
    """hw — полуширина, koncy — полуширина у концов."""
    P = liniya(T); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); k = koncy or hw; return P, np.tile(np.array(W, float), (len(P), 1)), lambda s, w: np.abs(w) < np.interp(s, [0, 5, 18, 34, L - 34, L - 18, L - 5, L], [2, k, k, hw, hw, k, k, 2]), c, t
def shov(U, P, z, a, c, shag=11., w=2.7, n=0.):
    """Цветное кольцо, прошитое основным цветом: косые стежки каждые shag мм идут сквозь него снизу вверх и держат слои вместе."""
    k = max(8, int(round(P / shag))); s = ((U * k + n + (z - a) * .8 * k / P) % 1 - .5) * P / k; return np.where(np.abs(s) < w / 2, 0, c)
