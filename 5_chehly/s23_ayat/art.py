"""Рисунок спинки S23 Ultra: Аят аль-Курси по кругу + «Аллах» справа от камеры. Вид снаружи, мм: X вправо, Y вверх (верх телефона)."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
D = __file__.rsplit('/', 1)[0]
PX = 20.0                                         # пикселей на мм
X0, X1, Y0, Y1 = -40.0, 40.0, -84.0, 84.0
Wd, Hd = int((X1 - X0) * PX), int((Y1 - Y0) * PX)
AYAT = ("الله لا إله إلا هو الحي القيوم لا تأخذه سنة ولا نوم له ما في السماوات وما في الأرض "
        "من ذا الذي يشفع عنده إلا بإذنه يعلم ما بين أيديهم وما خلفهم ولا يحيطون بشيء من علمه إلا بما شاء "
        "وسع كرسيه السماوات والأرض ولا يئوده حفظهما وهو العلي العظيم")
FONT = D + '/Amiri-Bold.ttf'
CX, CY, R = 0.0, -30.0, 35.0                      # медальон
RINGS = [(25.0, 32.0), (16.0, 23.0)]              # полосы текста (r внутр, r наруж)

def strip(text, hpx=400):
    f = ImageFont.truetype(FONT, hpx, layout_engine=ImageFont.Layout.RAQM)
    b = f.getbbox(text, direction='rtl'); im = Image.new('L', (b[2] - b[0] + 20, b[3] - b[1] + 20), 0)
    ImageDraw.Draw(im).text((10 - b[0], 10 - b[1]), text, font=f, fill=255, direction='rtl')
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def split(words, lens):                            # слова по кольцам пропорционально длине окружности
    out = []; tot = sum(lens); n = len(words); i = 0
    w_len = [strip(w, 120).shape[1] + 40 for w in words]; W = sum(w_len); acc = 0
    for k, L in enumerate(lens):
        goal = W * sum(lens[:k + 1]) / tot; j = i
        while j < n and (acc + w_len[j] / 2 <= goal or k == len(lens) - 1): acc += w_len[j]; j += 1
        out.append(' '.join(words[i:j])); i = j
    return out

def grid():
    xs = X0 + (np.arange(Wd) + 0.5) / PX; ys = Y1 - (np.arange(Hd) + 0.5) / PX
    return np.meshgrid(xs, ys)

def ring_text(mask, text, r0, r1, start=-90.0):
    s = strip(text); h, w = s.shape
    X, Y = grid(); dx, dy = X - CX, Y - CY; r = np.hypot(dx, dy)
    th = (np.degrees(np.arctan2(dy, dx)) - start) % 360          # против часовой от начала
    # текст справа налево по кругу, верх букв наружу: начало строки (правый край полосы) — в точке start,
    # дальше идёт против часовой
    u = (1 - th / 360.0) * (w - 1); v = (r1 - r) / (r1 - r0) * (h - 1)
    ok = (r >= r0) & (r <= r1)
    ui = np.clip(u.astype(int), 0, w - 1); vi = np.clip(v.astype(int), 0, h - 1)
    mask |= ok & s[vi, ui]

def build():
    m = np.zeros((Hd, Wd), bool)
    words = AYAT.split()
    lens = [math.pi * (a + b) for a, b in RINGS]
    for (r0, r1), t in zip(RINGS, split(words, lens)): ring_text(m, t, r0, r1, start=-90.0)
    X, Y = grid(); dx, dy = X - CX, Y - CY; r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    m |= np.abs(r - (33.9 + 0.9 * np.abs(np.sin(18 * th)))) < 0.45          # кайма: фестоны
    m |= np.abs(r - 32.7) < 0.4                                              # внутренняя линия каймы
    m |= np.abs(r - 14.6) < 0.4                                              # круг вокруг середины
    def place(text, cx, cy, hmm, wmax):                                      # надпись прямо, по центру
        s = strip(text); h, w = s.shape; sc = min(hmm / h, wmax / w)        # мм на пиксель полосы
        u = ((X - cx) / sc + w / 2); v = ((cy - Y) / sc + h / 2)
        ok = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        m[ok] |= s[v[ok].astype(int), u[ok].astype(int)]
    place("آية الكرسي", CX, CY, 11.0, 24.0)
    place("الله", 19.0, 52.0, 24.0, 30.0)                                   # справа от камеры
    # печатаемость: убрать крошки тоньше сопла, тонкие черты утолщить до ~0,8 мм
    m = ndimage.binary_dilation(m, iterations=3)                             # +0,1 мм с каждой стороны
    lab, n = ndimage.label(m); sz = ndimage.sum(m, lab, range(1, n + 1))
    m &= np.isin(lab, 1 + np.nonzero(sz >= 0.5 * PX * PX)[0])               # островки меньше 0,5 мм² — прочь
    return m

if __name__ == '__main__':
    m = build(); np.save(D + '/art.npy', m)
    im = Image.new('RGB', (Wd, Hd), (60, 70, 80)); a = np.asarray(im).copy(); a[m] = (230, 255, 200)
    Image.fromarray(a).resize((Wd // 4, Hd // 4)).save(D + '/art_vid.png')
    print('ok', m.sum() / PX / PX, 'мм²')
