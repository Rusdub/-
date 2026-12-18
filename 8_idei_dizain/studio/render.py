"""
Быстрый рендер деталей трассировкой лучей (embree): секунда на кадр вместо минут в браузере.
Отдаёт картинку, маску объекта и карту «какая деталь в каком пикселе» — их использует сравнение с фото.
"""
import math

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


class Scene:
    def __init__(self, parts):
        """parts: [(путь к STL или trimesh, '#RRGGBB'), ...]"""
        meshes, self.colors, ids = [], [], []
        for i, (m, col) in enumerate(parts):
            m = trimesh.load(m) if isinstance(m, str) else m
            meshes.append(m)
            self.colors.append(hex_rgb(col))
            ids.append(np.full(len(m.faces), i))
        self.mesh = trimesh.util.concatenate(meshes)
        self.face_part = np.concatenate(ids)
        self.colors = np.array(self.colors)
        self.rt = RayMeshIntersector(self.mesh)
        b = self.mesh.bounds
        self.center = (b[0] + b[1]) / 2
        self.radius = float(np.linalg.norm(b[1] - b[0]) / 2)
        self.zmin = float(b[0][2])

    def rays(self, az, el, fov, size, dist=None):
        """Камера смотрит на центр объекта. az — градусы от вида спереди (−Y), el — подъём над горизонтом."""
        w, h = size
        a, e = math.radians(az), math.radians(el)
        fwd = -np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        if dist is None:
            dist = self.radius / math.sin(math.radians(fov) / 2) * 1.02
        eye = self.center - fwd * dist
        t = math.tan(math.radians(fov) / 2)
        ys, xs = np.mgrid[0:h, 0:w]
        u = ((xs + 0.5) / w * 2 - 1) * t * (w / h)
        v = (1 - (ys + 0.5) / h * 2) * t
        d = fwd[None, None] + u[..., None] * right + v[..., None] * up
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        return np.broadcast_to(eye, d.shape).reshape(-1, 3).copy(), d.reshape(-1, 3)

    def render(self, az=0, el=8, fov=24, size=(540, 720), dist=None, shade=True, bg=(126, 120, 114), floor=True, ss=2, floor_rgb=(196, 193, 188), rim=0.0, gloss=0.25, gradient=None):
        """→ (rgb uint8 [h,w,3], part [h,w] int: −1 фон, иначе номер детали)"""
        w, h = size[0] * ss, size[1] * ss
        o, d = self.rays(az, el, fov, (w, h), dist)
        tri, ray, loc = self.rt.intersects_id(o, d, multiple_hits=False, return_locations=True)
        part = np.full(w * h, -1)
        part[ray] = self.face_part[tri]
        if not shade:
            return None, part.reshape(h, w)[::ss, ::ss]
        img = np.tile(np.array(bg, float), (w * h, 1))
        if gradient:                                            # фон-градиент сверху вниз
            t = np.repeat(np.linspace(0, 1, h), w)[:, None]
            img = np.array(gradient[0], float) * (1 - t) + np.array(gradient[1], float) * t
        key = np.array([-0.45, -0.75, 0.65]); key /= np.linalg.norm(key)
        fill = np.array([0.7, -0.4, 0.3]); fill /= np.linalg.norm(fill)
        if floor:                                                    # пол z = низ модели, с тенью
            with np.errstate(divide="ignore", invalid="ignore"):
                tf = (self.zmin - o[:, 2]) / d[:, 2]
            hitf = (d[:, 2] < 0) & (tf > 0) & (part < 0)
            pf = o[hitf] + d[hitf] * tf[hitf, None]
            sh = self.rt.intersects_any(pf + [0, 0, 0.05], np.tile(key, (len(pf), 1)))
            img[hitf] = np.array(floor_rgb, float) * np.where(sh, 0.72, 1.0)[:, None]
        n = self.mesh.face_normals[tri]
        n = np.where((np.einsum("ij,ij->i", n, d[ray]) > 0)[:, None], -n, n)          # нормаль к камере
        lit = self.rt.intersects_any(loc + n * 0.05, np.tile(key, (len(loc), 1)))
        dk = np.clip(n @ key, 0, 1) * np.where(lit, 0.25, 1.0)
        df = np.clip(n @ fill, 0, 1)
        hv = key - d[ray]; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        spec = np.clip(np.einsum("ij,ij->i", n, hv), 0, 1) ** 28 * np.where(lit, 0, gloss)
        rimk = rim * np.clip(1 - np.abs(np.einsum("ij,ij->i", n, -d[ray])), 0, 1) ** 3
        k = 0.30 + 0.62 * dk + 0.22 * df + rimk
        img[ray] = np.clip(self.colors[self.face_part[tri]] * k[:, None] + 255 * spec[:, None], 0, 255)
        img = img.reshape(h, w, 3)
        if ss > 1:
            img = img.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3))
        return img.astype(np.uint8), part.reshape(h, w)[::ss, ::ss]


if __name__ == "__main__":
    import sys, time
    from PIL import Image
    parts = [tuple(a.split(":")) for a in sys.argv[2:]]
    t = time.time()
    s = Scene(parts)
    img, _ = s.render()
    Image.fromarray(img).save(sys.argv[1])
    print("кадр за %.1f с" % (time.time() - t))
