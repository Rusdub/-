"""items_X.npy → top_X_K.npz: вид спереди (цвет, высота, маска) 600×600, единицы модели."""
import sys, numpy as np
from PIL import Image
X = sys.argv[1]; items = np.load(f'items_{X}.npy', allow_pickle=True)
N = 600
sheet = []
for k, it in enumerate(items):
    P = it['pts'].astype(np.float64) - it['c']; C = it['cols']; ax = it['ax']
    oth = [i for i in range(3) if i != ax]
    h = P[:, ax]
    # лицевая сторона — где выпирает центр (кнопка)
    r = np.linalg.norm(P[:, oth], axis=1); R = r.max()
    cen = r < 0.15 * R
    front = 1 if (h[cen].max() - np.median(h)) > (np.median(h) - h[cen].min()) else -1
    h = h * front
    # экран: вправо / вверх (как на картинке при взгляде спереди)
    if X == 'a': u, v = -P[:, 2] * front, P[:, 1]
    else: u, v = P[:, 0] * front, -P[:, 2]
    s = 2 * R * 1.04 / N
    iu = np.clip((u / s + N / 2).astype(int), 0, N - 1); iv = np.clip((N / 2 - v / s).astype(int), 0, N - 1)
    o = np.argsort(h)                                   # верхние точки пишутся последними
    img = np.zeros((N, N, 3), np.uint8); H = np.full((N, N), -np.inf)
    img[iv[o], iu[o]] = C[o]; H[iv[o], iu[o]] = h[o]
    hb = np.full((N, N), np.inf); ob = o[::-1]; hb[iv[ob], iu[ob]] = h[ob]   # низ
    np.savez_compressed(f'top_{X}_{k}.npz', img=img, H=H, Hb=hb, s=s, front=front)
    sheet.append(Image.fromarray(img).resize((300, 300)))
    print(k, 'лицо', front, 'размер %.3f' % (2 * R), 'толщина %.3f' % (h.max() - h.min()))
W = Image.new('RGB', (300 * len(sheet), 300)); [W.paste(im, (300 * i, 0)) for i, im in enumerate(sheet)]; W.save(f'top_{X}.png')
