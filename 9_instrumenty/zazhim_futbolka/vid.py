"""Вид: зажимы на столе с футболкой (схема) и один крупно. python3 vid.py выход.jpg"""
import sys, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import box
from model import P, SHIR, STOL
OR, CH, SE = (240, 118, 30), (44, 44, 50), (150, 150, 158)
g = np.random.default_rng(1)
def cli(c, ug):                                       # u внутрь стола, v вверх, ширина вдоль края
    m = trimesh.creation.extrude_polygon(P, SHIR); v = m.vertices.copy(); u, h, w = v[:, 0], v[:, 1] , v[:, 2] - SHIR / 2
    a = np.radians(ug); m.vertices = np.c_[c[0] + u * np.cos(a) - w * np.sin(a), c[1] + u * np.sin(a) + w * np.cos(a), h - 1. + .9]; m.invert(); return m
def kadr(S, W, H, az, el, mm, cen, n=5000000):
    ar = np.array([m.area for m, _ in S]); Z = np.full((H, W), -1e9); I = np.full((H, W, 3), 238.); a, e = np.radians(az), np.radians(el)
    r = np.array([np.cos(a), np.sin(a), 0]); f = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]); up = np.cross(r, f); l = np.array([-.35, -.5, .8]); l /= np.linalg.norm(l)
    for (m, c), q in zip(S, ar):
        p, k = trimesh.sample.sample_surface(m, int(min(n, q * mm * mm * 9)), seed=2); N = m.face_normals[k]; s = .45 + .6 * np.clip(np.abs(N @ l), 0, 1); d = p - cen
        x = (W / 2 + d @ r * mm).astype(int); y = (H / 2 - d @ up * mm).astype(int); z = -(d @ f); o = (x >= 0) & (x < W) & (y >= 0) & (y < H); x, y, z, s = x[o], y[o], z[o], s[o]
        j = np.argsort(z); x, y, z, s = x[j], y[j], z[j], s[j]; w = z > Z[y, x]; x, y, z, s = x[w], y[w], z[w], s[w]; Z[y, x] = z; I[y, x] = np.array(c) * s[:, None]
    return Image.fromarray(I.clip(0, 255).astype(np.uint8))
def b(x0, y0, z0, x1, y1, z1): m = trimesh.creation.box((x1 - x0, y1 - y0, z1 - z0)); m.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); return m
stol = [(b(0, 0, 0, 256, 256, STOL), SE)]; tk = [(b(-.6, 34, STOL + .1, 256.6, 236, STOL + .6), CH), (b(-.6, 34, -14, 0, 236, STOL + .6), CH), (b(256, 34, -14, 256.6, 236, STOL + .6), CH)]
Z4 = [(cli((-.0, y), 0), OR) for y in (75, 185)] + [(cli((256., y), 180), OR) for y in (75, 185)]
A = kadr(stol + tk + Z4, 1500, 1000, -28, 38, 4.1, np.array([128, 122, 8.])); B = kadr([(cli((0, 0), 0), OR)], 700, 1000, 14, 8, 17, np.array([11, 0, 13.]))
o = Image.new('RGB', (2200, 1070), 'white'); o.paste(A, (0, 70)); o.paste(B, (1500, 70)); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
d.text((20, 15), 'На столе: 2 слева, 2 справа', font=f, fill='black'); d.text((1520, 15), 'Один крупно: зубчики внутри', font=f, fill='black'); o.save(sys.argv[1], quality=92)
