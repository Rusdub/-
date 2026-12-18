"""Маска света для портрета (в пикселях картинки): тёмное в фигуре (волосы, брови, глаза, рот, костюм) + контур кожи + светлые снежинки."""
import numpy as np
from PIL import Image
from scipy import ndimage
def build(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]; mx = a.max(2); mn = a.min(2); sat = (mx - mn) / (mx + 1); L = a.mean(2)
    skin0 = (mn > 140) & (sat < 0.25) & (R >= G - 5)
    dark = (L < 100) & (B - R < 25)                                   # тёмное без синевы фона
    lab, n = ndimage.label(skin0); ar = ndimage.sum(skin0, lab, range(1, n + 1))
    face = lab == (np.argmax(ar) + 1)
    labd, nd = ndimage.label(dark); ard = ndimage.sum(dark, labd, range(1, nd + 1))
    body = face | np.isin(labd, np.argsort(ard)[::-1][:2] + 1)
    person = ndimage.binary_fill_holes(ndimage.binary_closing(body, iterations=8))
    near = ndimage.binary_dilation(person, iterations=25)
    skin = np.zeros_like(skin0)                                       # лицо, шея, уши
    for i in range(1, n + 1):
        if ar[i - 1] > 1500 and (near & (lab == i)).any(): skin |= lab == i
    skin = ndimage.binary_opening(skin, iterations=2)
    edge = skin & ~ndimage.binary_erosion(skin, iterations=9)          # контур кожи ~0,7 мм
    feat = (L < 105) & ndimage.binary_dilation(person | skin, iterations=3) & ~((B - R) > 25)
    flakes = (L > 120) & ~ndimage.binary_dilation(person | skin, iterations=6)
    return feat | edge | flakes
if __name__ == '__main__':
    m = build('src_portret.png')
    Image.fromarray(np.where(m, 120, 235).astype(np.uint8)).resize((525, 748)).save('/tmp/claude-0/s/129253375569/scratchpad/p2.png')
