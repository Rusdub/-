"""Вид спереди и ролик: python3 vid.py картинка.png ролик.mp4"""
import sys, subprocess, numpy as np, model as M, os
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from shapely import affinity as af
COL = dict(k=(92, 52, 34), s=(214, 178, 120))
def risuy(n, za, zp, ss=2):
    N = n * ss; K = N / 270.; H = np.zeros((N, N), np.float32); C = np.ones((N, N, 3), np.float32) * (np.array((188, 190, 194)) / 255.)
    for nm, a in (('zadnii', za), ('perednii', zp), ('krishka', zp)):
        for g, z0, z1, c in M.DET[nm]:
            g = af.rotate(g, a, origin=(0, 0)); im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im)
            for p in getattr(g, 'geoms', [g]):
                d.polygon([(N / 2 + x * K, N / 2 - y * K) for x, y in p.exterior.coords], fill=1)
                for r in p.interiors: d.polygon([(N / 2 + x * K, N / 2 - y * K) for x, y in r.coords], fill=0)
            m = np.asarray(im) > 0; e = nd.distance_transform_edt(m) / K; h = z1 - .9 * (1 - np.clip(e / .9, 0, 1)) ** 2; sl = m & (h > H); H[sl] = h[sl]; C[sl] = np.array(COL[c]) / 255.
    G = nd.gaussian_filter(H, .7); gy, gx = np.gradient(G * K); nz = 1 / np.sqrt(1 + np.clip(gx, -3, 3) ** 2 + np.clip(gy, -3, 3) ** 2); l = np.clip((np.clip(gx, -3, 3) * .42 + np.clip(gy, -3, 3) * .5 + .76) * nz, 0, 1); l = np.where(H == 0, .76, l)
    sh = np.zeros((N, N), np.float32)
    for q in np.r_[1.5, 3, 5, np.arange(7, 58, 1.7)]:
        s = nd.shift(H, (q * .5 * K, q * .32 * K), order=0); sh = np.maximum(sh, np.clip((s - H - q) / 1.5, 0, 1) * np.clip((5.5 - (s - H - q)) / 1.5, 0, 1) if q > 6 else np.clip((s - H - q) / 2.5, 0, 1))
    sh = nd.gaussian_filter(sh, 2.2 * ss); I = C * (.42 + .75 * l * (1 - .55 * sh))[..., None]; return Image.fromarray((np.clip(I, 0, 1) * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)
if __name__ == '__main__':
    risuy(1300, 12, -8).save(sys.argv[1])
    if len(sys.argv) > 2:
        from concurrent.futures import ProcessPoolExecutor as E
        F = 120                                                       # за 4 с каждый веер проходит 120° — петля без стыка, 5 об/мин
        with E(4) as ex: L = list(ex.map(risuy, [540] * F, [12 - i * 120 / F for i in range(F)], [-8 + i * 120 / F for i in range(F)], [2] * F))
        import shutil
        ff = shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe(); p = subprocess.Popen([ff, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '540x540', '-r', '30', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', sys.argv[2]], stdin=subprocess.PIPE)
        for _ in range(3):
            for i in L: p.stdin.write(i.tobytes())
        p.stdin.close(); print('ролик', p.wait())
