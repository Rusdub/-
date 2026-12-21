"""Надпись «Бисмилля» шрифтом Amiri Bold по кругу (белые буквы в кольце каллиграфии)."""
import math, numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon
from shapely.ops import unary_union
FONT = 'shrift/Amiri-Bold.ttf'
TEXT = 'بسم الله الرحمن الرحيم'
def shaped(text=TEXT):
    blob = hb.Blob.from_file_path(FONT); face = hb.Face(blob); font = hb.Font(face)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(font, buf, {})
    tt = TTFont(FONT); gs = tt.getGlyphSet(); order = tt.getGlyphOrder(); upm = tt['head'].unitsPerEm
    x = 0; out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = DecomposingRecordingPen(gs); gs[order[info.codepoint]].draw(pen)
        ox, oy = x + pos.x_offset, pos.y_offset; cur = []; rings = []; p0 = None
        for op, args in pen.value:
            if op == 'moveTo': cur = [args[0]]
            elif op == 'lineTo': cur.append(args[0])
            elif op in ('qCurveTo', 'curveTo'):
                pts = [cur[-1]] + list(args)
                if op == 'qCurveTo':                       # TrueType: неявные точки на середине
                    ctrl = pts[1:-1]; seq = [pts[0]]
                    for i in range(len(ctrl)):
                        end = pts[-1] if i == len(ctrl) - 1 else ((ctrl[i][0] + ctrl[i + 1][0]) / 2, (ctrl[i][1] + ctrl[i + 1][1]) / 2)
                        a, b_ = seq[-1], ctrl[i]
                        for t in np.linspace(0, 1, 7)[1:]:
                            cur.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b_[0] + t * t * end[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b_[1] + t * t * end[1]))
                        seq.append(end)
                else:
                    a, b_, c_, d = pts[0], pts[1], pts[2], pts[3]
                    for t in np.linspace(0, 1, 9)[1:]:
                        cur.append(tuple((1 - t) ** 3 * np.array(a) + 3 * t * (1 - t) ** 2 * np.array(b_) + 3 * t * t * (1 - t) * np.array(c_) + t ** 3 * np.array(d)))
            elif op in ('closePath', 'endPath'):
                if len(cur) >= 3: rings.append([(px + ox, py + oy) for px, py in cur])
                cur = []
        out.append(rings); x += pos.x_advance
    parts = []
    for rings in out:                                  # внутри глифа — по направлению обхода (дырки букв), между глифами — объединение
        pos, neg = [], []                              # правило ненулевого обхода: по часовой — тело, против — дырка
        for r in rings:
            P = Polygon(r)
            if P.area < 1e-6: continue
            (neg if P.exterior.is_ccw else pos).append(P.buffer(0))
        parts.append(unary_union(pos).difference(unary_union(neg)).buffer(0))
    return unary_union(parts).buffer(0), x, upm
if __name__ == '__main__':
    G, w, upm = shaped(); b = G.bounds
    print('ширина', w, 'bounds', [round(v) for v in b], 'upm', upm, 'отношение ш/в %.2f' % ((b[2] - b[0]) / (b[3] - b[1])))

R_IN, R_OUT = 41.2, 62.9            # свободная чёрная полоса между белыми кольцами (39,7…64,4 мм) с запасом 1,5 мм
IMG = 'nadpis_astagfirulla.jpg'            # надпись владельца: «Астагфируллах аль-Азым ва атубу иляйх» (картинка)
def shaped_img(path=IMG):
    """контуры надписи прямо с картинки (тёмное — буквы)"""
    from PIL import Image
    from skimage import measure
    im = np.asarray(Image.open(path).convert('L'), float)
    m = np.pad(im < 128, 2)
    G = Polygon()
    for cc in measure.find_contours(m.astype(float), 0.5):
        if len(cc) < 8: continue
        G = G.symmetric_difference(Polygon(np.c_[cc[:, 1], -cc[:, 0]]).buffer(0))
    G = G.buffer(0).simplify(0.6)
    G = unary_union([q for q in getattr(G, 'geoms', [G]) if q.area > 15])
    return G, None, None
SHAPE = shaped_img
def krug(n=4, gap=5.0):
    """n копий по кругу: верхние — верхом наружу, нижние — верхом к центру (все читаются не вверх ногами)."""
    G, w, upm = SHAPE(); x0, y0, x1, y1 = G.bounds
    def ang(s):                     # суммарный угол всех копий при масштабе s
        a_out = (x1 - x0) * s / (R_IN - y0 * s); a_in = (x1 - x0) * s / (R_OUT + y0 * s)
        return (n // 2) * (a_out + a_in) + n * gap / ((R_IN + R_OUT) / 2)
    s = (R_OUT - R_IN) / (y1 - y0)
    while ang(s) > 2 * math.pi: s *= 0.995
    out = []
    W = (x1 - x0) * s; a_out = W / (R_IN - y0 * s); a_in = W / (R_OUT + y0 * s)
    spans = [a_out if k in (0, n - 1) else a_in for k in range(n)]   # верхние две копии — наружу, нижние — к центру
    g = (2 * math.pi - sum(spans)) / n; pos = math.pi / 2 - g / 2      # от верха по часовой, равные промежутки
    for k in range(n):
        th_c = pos - spans[k] / 2; pos -= spans[k] + g
        up = k in (0, n - 1)
        def mp(coords):
            res = []
            for x, y in coords:
                xc = (x - (x0 + x1) / 2) * s; yy_ = y * s
                if up: rb = R_IN - y0 * s; r = rb + yy_; th = th_c - xc / rb
                else:  rb = R_OUT + y0 * s; r = rb - yy_; th = th_c + xc / rb
                res.append((r * math.cos(th), r * math.sin(th)))
            return res
        for p in getattr(G, 'geoms', [G]):
            dense = p.segmentize(0.3 / s)
            out.append(Polygon(mp(dense.exterior.coords), [mp(i.coords) for i in dense.interiors]).buffer(0))
    T = unary_union(out).buffer(0.12).buffer(-0.12)                  # тонкие хвостики не теряются
    return T, s

def krug2(n=3, gap=6.0):
    """n копий через равные углы; копия в верхней половине — верхом наружу, в нижней — верхом к центру (читается без переворота)."""
    G, _, _ = SHAPE(); x0, y0, x1, y1 = G.bounds
    cen = [math.pi / 2 - 2 * math.pi * k / n for k in range(n)]
    ups = [math.sin(c) > -0.1 for c in cen]
    def spans(s):
        W = (x1 - x0) * s
        return [W / (R_IN + (y1 - y0) * s / 2) for u in ups]          # по средней линии строки
    s = (R_OUT - R_IN) / (y1 - y0)
    while sum(spans(s)) + n * gap / ((R_IN + R_OUT) / 2) > 2 * math.pi: s *= 0.995
    out = []
    for th_c, up in zip(cen, ups):
        def mp(coords):
            res = []
            for x, y in coords:
                xc = (x - (x0 + x1) / 2) * s; yy = (y - y0) * s
                if up: r = R_IN + yy; th = th_c - xc / ((R_IN + R_OUT) / 2)
                else:  r = R_OUT - yy; th = th_c + xc / ((R_IN + R_OUT) / 2)
                res.append((r * math.cos(th), r * math.sin(th)))
            return res
        for p in getattr(G, 'geoms', [G]):
            dense = p.segmentize(0.3 / s)
            out.append(Polygon(mp(dense.exterior.coords), [mp(i.coords) for i in dense.interiors]).buffer(0))
    return unary_union(out).buffer(0.12).buffer(-0.12), s
