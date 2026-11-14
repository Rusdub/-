"""
Сравнение модели с фото-образцом — в цифрах, без «на глаз».

1. Вырезает предмет на фото (GrabCut).
2. Подбирает камеру (поворот, подъём, перспектива) так, чтобы силуэт модели лёг на силуэт с фото.
3. Считает совпадение: силуэт (IoU) и каждая цветная деталь-акцент (F-мера с допуском на толщину линий).
4. Рисует лист: фото | модель той же камерой | контуры модели поверх фото.

Запуск:
  python3 studio/compare.py --ref фото.jpg --out лист.png деталь.stl:#цвет[:имя] ...
Первая деталь — основной цвет; остальные — акценты, по ним считается совпадение рисунка.
"""
import argparse
import itertools
import json

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage.color import rgb2lab

from render import Scene, hex_rgb


def ref_mask(rgb, box=None):
    h, w = rgb.shape[:2]
    rect = box or (int(w * 0.03), int(h * 0.02), int(w * 0.94), int(h * 0.96))
    m = np.zeros((h, w), np.uint8)
    cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), m, rect, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
    fg = ((m == 1) | (m == 3)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        fg = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)       # самый крупный кусок
    return ndimage.binary_fill_holes(fg).astype(bool)


def bbox(m):
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def norm(lab, H=220):
    """Карта меток (−1 фон) в общем кадре: одинаковая высота предмета, центр по горизонтали. Масштаб по обеим осям
    один — если модель у́же или шире, чем на фото, это остаётся видно и снижает оценку."""
    lab = np.asarray(lab).astype(int)
    x0, y0, x1, y1 = bbox(lab >= 0)
    k = H / (y1 - y0)
    w = max(1, round((x1 - x0) * k))
    r = cv2.resize((lab[y0:y1, x0:x1] + 1).astype(np.uint8), (w, H), interpolation=cv2.INTER_NEAREST).astype(int) - 1
    out = np.full((H, H), -1)
    if w >= H:
        o = (w - H) // 2
        out[:] = r[:, o:o + H]
    else:
        o = (H - w) // 2
        out[:, o:o + w] = r
    return out


def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def fit_camera(scene, ref_classes, n_parts, az_range, log=print):
    """Камера, при которой совпадают и силуэт, и рисунок акцентов (по одному силуэту круглую вазу не повернуть)."""
    target = norm(ref_classes)

    def score(az, el, fov):
        _, part = scene.render(az, el, fov, size=(165, 220), shade=False, ss=1)
        if (part >= 0).sum() < 50:
            return 0
        m = norm(part)
        s = iou(m >= 0, target >= 0)
        if n_parts > 1:
            s += 0.6 * float(np.mean([fscore(m == i, target == i, 3.0)[2] for i in range(1, n_parts)]))
        return s

    best = (-1, 0, 8, 24)
    for az, el, fov in itertools.product(az_range, (0, 6, 12, 18), (14, 24, 38)):
        s = score(az, el, fov)
        if s > best[0]:
            best = (s, az, el, fov)
    step = [6, 4, 6]
    for _ in range(4):                                                   # уточнение по одной оси
        for k in range(3):
            for sgn in (-1, 1):
                p = list(best[1:]); p[k] += sgn * step[k]
                p[1] = min(max(p[1], 0), 30); p[2] = min(max(p[2], 12), 55)
                s = score(*p)
                if s > best[0]:
                    best = (s, *p)
        step = [x / 2 for x in step]
    log("камера: поворот %.0f°, подъём %.0f°, угол обзора %.0f°" % best[1:])
    return best[1:]


def classify(rgb, mask, palette):
    """Каждому пикселю предмета — ближайший цвет палитры (Lab, яркость учитывается слабее: на фото свет и тени)."""
    lab = rgb2lab(rgb / 255.0)
    pal = rgb2lab(np.array(palette, float)[None] / 255.0)[0]
    wgt = np.array([0.45, 1.0, 1.0])
    d = np.linalg.norm((lab[:, :, None, :] - pal[None, None]) * wgt, axis=-1)
    c = d.argmin(-1)
    c[~mask] = -1
    return c


def fscore(a, b, tol):
    """Совпадение двух областей с допуском tol пикселей: доля каждой, лежащая рядом с другой."""
    if a.sum() == 0 or b.sum() == 0:
        return 0.0, 0.0, 0.0
    da = ndimage.distance_transform_edt(~a)
    db = ndimage.distance_transform_edt(~b)
    prec = float((db[a] <= tol).mean())        # модель рядом с фото
    rec = float((da[b] <= tol).mean())         # фото рядом с моделью
    return prec, rec, 2 * prec * rec / max(prec + rec, 1e-9)


def run(ref_path, parts, out, box=None, ref_colors=None, az_range=(-30, -20, -10, 0, 10, 20, 30), log=print):
    ref = np.asarray(Image.open(ref_path).convert("RGB"))
    if ref.shape[0] > 900:
        k = 900 / ref.shape[0]
        ref = cv2.resize(ref, (round(ref.shape[1] * k), 900), interpolation=cv2.INTER_AREA)
        if box: box = tuple(round(v * k) for v in box)
    rm = ref_mask(ref, box)
    x0, y0, x1, y1 = bbox(rm)
    scene = Scene([(p[0], p[1]) for p in parts])
    names = [p[2] if len(p) > 2 else "деталь %d" % (i + 1) for i, p in enumerate(parts)]
    pal = [hex_rgb(c) for c in (ref_colors or [p[1] for p in parts])] + [np.array([18, 10, 10.0])]      # последний — тень/вырез
    rc = classify(ref, rm, pal)
    rc_fit = np.where(rc >= len(parts), 0, rc)                           # тень и вырез — к основному цвету
    az, el, fov = fit_camera(scene, rc_fit, len(parts), az_range, log)

    # рендер той же камерой, вписанный в габарит предмета на фото
    H = 900
    img, part = scene.render(az, el, fov, size=(round(H * 0.75), H), floor=False, bg=(40, 40, 44))
    mx0, my0, mx1, my1 = bbox(part >= 0)
    k = (y1 - y0) / (my1 - my0)                                   # один масштаб по обеим осям: высота как на фото
    M = np.float32([[k, 0, (x0 + x1) / 2 - (mx0 + mx1) / 2 * k], [0, k, y0 - my0 * k]])
    size = (ref.shape[1], ref.shape[0])
    img_a = cv2.warpAffine(img, M, size, flags=cv2.INTER_AREA, borderValue=(40, 40, 44))
    part_a = cv2.warpAffine((part + 1).astype(np.uint8), M, size, flags=cv2.INTER_NEAREST) .astype(int) - 1
    mm = part_a >= 0

    res = {"камера": {"поворот": az, "подъём": el, "угол_обзора": fov}, "силуэт_IoU": round(iou(mm, rm), 3),
           "пропорции_ширина_к_высоте": {"фото": round((x1 - x0) / (y1 - y0), 3), "модель": round((mx1 - mx0) / (my1 - my0), 3)}}
    tol = max(2.0, (y1 - y0) * 0.012)
    res["детали"] = {}
    for i in range(1, len(parts)):
        pr, rcall, f = fscore(part_a == i, rc == i, tol)
        res["детали"][names[i]] = {"совпадение": round(f, 3), "модель_там_где_на_фото": round(pr, 3), "фото_покрыто_моделью": round(rcall, 3),
                                   "площадь_модель_к_фото": round(float((part_a == i).sum() / max((rc == i).sum(), 1)), 2)}

    # лист: фото | модель | контуры модели на фото | что фото считает акцентами
    ov = ref.copy()
    for i in range(len(parts)):
        edge = (part_a == i) & ~ndimage.binary_erosion(part_a == i, iterations=1)
        col = (0, 255, 255) if i == 0 else (0, 255, 0) if i == 1 else (255, 0, 255)
        ov[ndimage.binary_dilation(edge)] = col
    seg = (ref * 0.25).astype(np.uint8)
    for i in range(1, len(parts)):
        seg[rc == i] = np.clip(pal[i], 0, 255)
    edge = rm & ~ndimage.binary_erosion(rm)
    seg[ndimage.binary_dilation(edge)] = (255, 255, 255)
    sheet = Image.fromarray(np.concatenate([ref, img_a, ov, seg], 1))
    d = ImageDraw.Draw(sheet)
    from PIL import ImageFont
    try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    except Exception: font = None
    for i, t in enumerate(["фото", "модель", "контуры модели на фото", "что распознано на фото"]):
        d.text((i * ref.shape[1] + 10, 8), t, fill=(255, 255, 255), font=font)
    sheet.save(out)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--box", help="габарит предмета на фото x0,y0,ширина,высота — если автоматика ошиблась")
    ap.add_argument("--ref-colors", help="цвета деталей на фото через запятую, если они не совпадают с цветами пластика")
    ap.add_argument("parts", nargs="+", help="файл.stl:#цвет[:имя]")
    a = ap.parse_args()
    r = run(a.ref, [tuple(p.split(":")) for p in a.parts], a.out,
            tuple(int(v) for v in a.box.split(",")) if a.box else None, a.ref_colors.split(",") if a.ref_colors else None)
    print(json.dumps(r, ensure_ascii=False, indent=1))
