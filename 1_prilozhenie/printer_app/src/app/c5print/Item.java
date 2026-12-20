package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Деталь на столе: одна или несколько частей (из 3MF), двигаются вместе; цвета → сопла, полость, показ. Без Android (нужна и ноутбуку-мосту). */
public final class Item {
    String name;
    List<MeshIO.Mesh> parts = new ArrayList<>();
    ColorPlan plan;                              // цвета детали и их головки
    double[] pre = MeshIO.ident();               // повороты «на бок»
    static final double BED = 256;
    static long PREVIEW_TRIS = 120000;           // треугольников на экране (меньше — быстрее, больше — подробнее)
    double x = BED / 2, y = BED / 2, rot, scale = 1;
    double sink;          // насколько утоплена в стол, мм: низ ниже стола движок срезает
    float[][] hull;                              // контур каждой части сверху, мм от центра детали (до масштаба)
    double cx, cy, zmin, w, d, h;                // габариты после pre, до масштаба
    float[] pv;                                  // упрощённая сетка для показа: от центра детали, низ z = 0, до масштаба
    int[] pt;                                    // треугольники упрощённой сетки
    float[] pn;                                  // сглаженные нормали вершин (плавные тени)
    byte[] pp;                                   // цветовая группа каждого треугольника
    int[] pk, ppart;                             // треугольник показа → исходный треугольник и часть
    float sx0, sy0, sx1, sy1;                    // где деталь на экране (для нажатия)
    Cavity cav;                                  // объём для вычитания (горшок), null — нет
    byte[] photo;                                // фото, по которому красили (для ИИ-агента)
    Cavity.Shape cavShow;                        // полость для показа (в осях детали с масштабом)
    boolean[] hide;                              // треугольники показа над полостью (крышка) — не рисовать
    String cavKey = "";                          // для чего посчитан показ полости
    boolean cavBusy;
    int refineLevel;                             // сколько раз доводили (0…3): следующее «Довести» — сильнее
    int[][] rawTc;                               // цвета, как пришли из файла (до фильтра при загрузке)
    List<MeshIO.Mesh> rawParts;
    List<MeshIO.Mesh> holes = new ArrayList<>();  // гнёзда под шипы (пустота) — в тех же осях, что и части
    double speckle;                              // доля «крошек» после подготовки цветов
    List<Insert> inserts = new ArrayList<>();    // закладные (магниты, утяжелители): гнёзда + остановка на слое

    /** Площадь опоры на столе, мм² (треугольники дна у самого низа): маленькая — модель может оторваться. */
    double baseArea() {
        double a = 0;
        for (MeshIO.Mesh m : parts) {
            for (int i = 0; i < m.t.length; i += 3) {
                double[] z = new double[3], x = new double[3], y = new double[3];
                for (int q = 0; q < 3; q++) {
                    int v = m.t[i + q] * 3;
                    x[q] = pre[0] * m.v[v] + pre[1] * m.v[v + 1] + pre[2] * m.v[v + 2];
                    y[q] = pre[4] * m.v[v] + pre[5] * m.v[v + 1] + pre[6] * m.v[v + 2];
                    z[q] = pre[8] * m.v[v] + pre[9] * m.v[v + 1] + pre[10] * m.v[v + 2] + pre[11];
                }
                if (Math.max(z[0], Math.max(z[1], z[2])) - zmin > 0.3) continue;
                a += Math.abs((x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])) / 2;
            }
        }
        return a * scale * scale;
    }                  // части, как пришли из файла (цвета до фильтра) — чтобы пересобрать с другим числом цветов

    Item copy() {
        Item c = new Item();
        c.name = name; c.parts = parts; c.plan = plan.copy(); c.pre = pre.clone();
        c.x = x; c.y = y; c.sink = sink; c.rot = rot; c.scale = scale; c.hull = hull; c.cx = cx; c.cy = cy; c.zmin = zmin; c.w = w; c.d = d; c.h = h;
        c.pv = pv; c.pt = pt; c.pp = pp; c.pn = pn; c.pk = pk; c.ppart = ppart;
        c.cav = cav == null ? null : cav.copy();
        c.photo = photo; c.refineLevel = refineLevel; c.rawTc = rawTc; c.rawParts = rawParts; c.holes = holes;
        for (Insert in : inserts) c.inserts.add(in.copy());
        return c;
    }

    /** Копия части: та же геометрия, свои цвета (их можно менять, не трогая оригинал). */
    static MeshIO.Mesh shallow(MeshIO.Mesh m) {
        MeshIO.Mesh c = new MeshIO.Mesh();
        c.name = m.name; c.group = m.group; c.v = m.v; c.t = m.t; c.tc = m.tc == null ? null : m.tc.clone(); c.color = m.color; c.extOf = m.extOf;
        c.sampler = m.sampler; c.st = m.st; c.orig = m.orig;
        return c;
    }

    /**
     * Цвета модели «как в Bambu Studio, только сами»: k цветов, очистка от пятен, тонкие границы (треугольники на границе
     * делятся, цвет мелких — из текстуры). Берётся из rawParts, результат — новые части (история держит старые). Без plan/measure.
     */
    void prepareColors(int k) {
        List<MeshIO.Mesh> np = new ArrayList<>();
        for (MeshIO.Mesh r : rawParts) np.add(shallow(r));
        if (Painter.flatColors(np)) {                            // цвета материалов — точные: только слить лишние, не чистить
            Painter.mergeColors(np, k);
            parts = np;
            refineLevel = 0;
            speckle = 0;
            return;
        }
        Painter.quantize(np, k);
        // «максимально готово»: доводка сильнее, пока остаются крошки, которые не напечатать (меньше ~3 мм²)
        int lv = 1;
        Painter.refine(np, lv);
        while (lv < 3 && Painter.speckleShare(np, 3.0) > 0.003) Painter.refine(np, ++lv);
        speckle = Painter.speckleShare(np, 3.0);
        long tot = 0;
        for (MeshIO.Mesh m : np) tot += m.tris();
        long cap = Math.min(1_500_000L, Math.max(300_000L, tot * 3));
        for (MeshIO.Mesh m : np) Subdiv.refine(m, 2, (int) Math.max(m.tris(), cap * m.tris() / Math.max(1, tot)), 0.3, true);
        parts = np;
        refineLevel = lv;
    }

    /** Матрица части на столе: сдвиг · поворот · масштаб · к центру · pre. */
    double[] matrix() { return MeshIO.mul(placeMatrix(), localMatrix()); }

    /** В осях детали: к центру, низ на 0, с масштабом (без поворота и сдвига по столу). */
    double[] localMatrix() {
        double[] center = {1, 0, 0, -cx, 0, 1, 0, -cy, 0, 0, 1, -zmin};
        double[] sc = {scale, 0, 0, 0, 0, scale, 0, 0, 0, 0, scale, 0};
        return MeshIO.mul(sc, MeshIO.mul(center, pre));
    }

    double[] placeMatrix() {
        double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
        return new double[]{c, -s, 0, x, s, c, 0, y, 0, 0, 1, -sink};
    }

    String cavKeyNow() {
        return cav == null ? "" : cav.mode + "/" + cav.wall + "/" + cav.bottom + "/" + cav.drain + "/" + cav.diam + "/" + cav.depth + "/" + scale + "/" + pv.length + "/" + pre[2] + pre[6];
    }

    /** Полость для показа — по упрощённой сетке (быстро); режется всегда по полной. */
    void cavPreview() {
        String key = cavKeyNow();
        if (cav == null) { cavShow = null; hide = null; cavKey = key; return; }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = new float[pv.length];
        for (int i = 0; i < pv.length; i++) m.v[i] = (float) (pv[i] * scale);
        m.t = pt;
        List<MeshIO.Mesh> one = new ArrayList<>();
        one.add(m);
        Cavity.Shape sh = cav.build(one);
        boolean[] hd = new boolean[pt.length / 3];
        if (sh.z != null) for (int j = 0; j < pt.length; j += 3) {
            double x = 0, y = 0, z = 0;
            for (int q = 0; q < 3; q++) { x += m.v[pt[j + q] * 3]; y += m.v[pt[j + q] * 3 + 1]; z += m.v[pt[j + q] * 3 + 2]; }
            hd[j / 3] = sh.inside(x / 3, y / 3, z / 3);
        }
        cavShow = sh; hide = hd; cavKey = key;
    }

    /** Цвета показа заново из цветов треугольников (после правки в редакторе) — без пересчёта сетки показа. */
    void recolorPreview() {
        if (pk == null) return;
        byte[] np = new byte[pk.length];
        for (int i = 0; i < pk.length; i++) {
            MeshIO.Mesh m = parts.get(ppart[i]);
            int g = plan.partGroup[ppart[i]];
            if (m.tc != null && pk[i] < m.tc.length) {
                int c = m.tc[pk[i]];
                for (int q = 0; q < plan.groups.size(); q++) if (plan.groups.get(q).rgb == c) { g = q; break; }
            }
            np[i] = (byte) g;
        }
        pp = np;
    }

    /** Габарит сверху на столе: minX, minY, maxX, maxY. */
    double[] box() {
        double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
        double[] b = {1e9, 1e9, -1e9, -1e9};
        for (float[] hl : hull) for (int i = 0; i < hl.length; i += 2) {
            double px = hl[i] * scale, py = hl[i + 1] * scale;
            double X = x + px * c - py * s, Y = y + px * s + py * c;
            b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y);
        }
        return b;
    }

    /** Пересчитать контур и габариты после поворота «на бок» (тяжёлая часть — в фоне). */
    void measure() {
        double[] mn = {1e18, 1e18, 1e18}, mx = {-1e18, -1e18, -1e18};
        List<float[]> pts = new ArrayList<>();
        for (MeshIO.Mesh m : parts) {
            float[] v = m.v;
            int n = v.length / 3, step = Math.max(1, n / 60000);
            float[] p = new float[(n / step + 1) * 2];
            int k = 0;
            for (int i = 0; i < n; i++) {
                double X = pre[0] * v[i * 3] + pre[1] * v[i * 3 + 1] + pre[2] * v[i * 3 + 2] + pre[3];
                double Y = pre[4] * v[i * 3] + pre[5] * v[i * 3 + 1] + pre[6] * v[i * 3 + 2] + pre[7];
                double Z = pre[8] * v[i * 3] + pre[9] * v[i * 3 + 1] + pre[10] * v[i * 3 + 2] + pre[11];
                mn[0] = Math.min(mn[0], X); mn[1] = Math.min(mn[1], Y); mn[2] = Math.min(mn[2], Z);
                mx[0] = Math.max(mx[0], X); mx[1] = Math.max(mx[1], Y); mx[2] = Math.max(mx[2], Z);
                if (i % step == 0 && k + 2 <= p.length) { p[k++] = (float) X; p[k++] = (float) Y; }
            }
            pts.add(Arrays.copyOf(p, k));
        }
        cx = (mn[0] + mx[0]) / 2; cy = (mn[1] + mx[1]) / 2; zmin = mn[2];
        w = mx[0] - mn[0]; d = mx[1] - mn[1]; h = mx[2] - mn[2];
        hull = new float[pts.size()][];
        for (int i = 0; i < pts.size(); i++) hull[i] = convexHull(pts.get(i), (float) cx, (float) cy);
        // упрощённая сетка для экрана (~24 тыс. треугольников на деталь)
        long total = 0;
        for (MeshIO.Mesh m : parts) total += m.tris();
        FloatList_ fv = new FloatList_();
        List<int[]> tl = new ArrayList<>();
        List<Integer> partOf = new ArrayList<>();
        MeshIO.IntList keepAll = new MeshIO.IntList(), partAll = new MeshIO.IntList();
        int ntri = 0;
        for (int pi = 0; pi < parts.size(); pi++) {
            MeshIO.Mesh m = parts.get(pi);
            float[] v = m.v;
            float[] lv = new float[v.length];
            for (int i = 0; i < v.length / 3; i++) {
                double X = v[i * 3], Y = v[i * 3 + 1], Z = v[i * 3 + 2];
                lv[i * 3] = (float) (pre[0] * X + pre[1] * Y + pre[2] * Z + pre[3] - cx);
                lv[i * 3 + 1] = (float) (pre[4] * X + pre[5] * Y + pre[6] * Z + pre[7] - cy);
                lv[i * 3 + 2] = (float) (pre[8] * X + pre[9] * Y + pre[10] * Z + pre[11] - zmin);
            }
            int floor = (int) Math.min(400, Math.max(12, PREVIEW_TRIS / Math.max(1, parts.size())));   // много деталей — не по 400 на каждую
            int target = (int) Math.max(floor, PREVIEW_TRIS * m.tris() / Math.max(1, total));
            Object[] r;
            r = preview(lv, m.t, m.tc, target);
            if (((int[]) r[1]).length / 3 > 3L * target + 2000) r = simplify(lv, m.t, target);   // упрощение не справилось — грубо по ячейкам
            float[] sv = (float[]) r[0];
            int[] st = (int[]) r[1];
            int base = fv.n / 3;
            fv.add(sv);
            int[] shifted = new int[st.length];
            for (int i = 0; i < st.length; i++) shifted[i] = st[i] + base;
            tl.add(shifted);
            int[] keep = (int[]) r[2];
            int[] tg = plan.triGroup[pi];
            for (int i = 0; i < st.length / 3; i++) {
                partOf.add(tg == null ? plan.partGroup[pi] : tg[keep == null ? i : keep[i]]);
                keepAll.add(keep == null ? i : keep[i]);                  // какой исходный треугольник показан (для редактора)
                partAll.add(pi);
            }
            ntri += st.length / 3;
        }
        pv = Arrays.copyOf(fv.a, fv.n);
        pt = new int[ntri * 3];
        int o = 0;
        for (int[] a : tl) { System.arraycopy(a, 0, pt, o, a.length); o += a.length; }
        pp = new byte[ntri];
        for (int i = 0; i < ntri; i++) pp[i] = (byte) (int) partOf.get(i);
        pk = keepAll.toArray();
        ppart = partAll.toArray();
        pn = new float[pv.length];
        for (int j = 0; j < pt.length; j += 3) {
            int a = pt[j] * 3, b = pt[j + 1] * 3, c = pt[j + 2] * 3;
            float ux = pv[b] - pv[a], uy = pv[b + 1] - pv[a + 1], uz = pv[b + 2] - pv[a + 2], wx = pv[c] - pv[a], wy = pv[c + 1] - pv[a + 1], wz = pv[c + 2] - pv[a + 2];
            float nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
            for (int q : new int[]{a, b, c}) { pn[q] += nx; pn[q + 1] += ny; pn[q + 2] += nz; }
        }
        for (int i = 0; i < pn.length; i += 3) {
            float l = (float) Math.sqrt(pn[i] * pn[i] + pn[i + 1] * pn[i + 1] + pn[i + 2] * pn[i + 2]);
            if (l > 0) { pn[i] /= l; pn[i + 1] /= l; pn[i + 2] /= l; }
        }
    }

static final class FloatList_ {
    float[] a = new float[3 * 4096];
    int n;
    void add(float[] b) { if (n + b.length > a.length) a = Arrays.copyOf(a, Math.max(a.length * 2, n + b.length)); System.arraycopy(b, 0, a, n, b.length); n += b.length; }
}

/** Упрощение сетки слиянием вершин по ячейкам (только для показа; режется всегда полная модель). */
/**
 * Сетка для экрана: схлопывание рёбер по квадрикам (тонкие детали остаются). Очень большие — сначала грубо до 500 тыс.
 * решёткой (памяти телефона мало), потом квадриками. keep — исходный треугольник для каждого показанного.
 */
static Object[] preview(float[] v, int[] t, int[] tc, int target) {
    if (t.length / 3 <= target) return new Object[]{v, t, null};
    try {
        if (t.length / 3 > 1_000_000) {
            Object[] g = simplify(v, t, 500_000);
            int[] gk = (int[]) g[2];
            int[] gtc = null;
            if (tc != null && gk != null) { gtc = new int[gk.length]; for (int i = 0; i < gk.length; i++) gtc[i] = tc[gk[i]]; }
            Object[] r = Decimate.run((float[]) g[0], (int[]) g[1], gtc, target);
            int[] k = (int[]) r[2];
            if (k != null && gk != null) for (int i = 0; i < k.length; i++) k[i] = gk[k[i]];
            else if (k == null) r[2] = gk;
            return r;
        }
        return Decimate.run(v, t, tc, target);
    } catch (OutOfMemoryError | RuntimeException e) { return simplify(v, t, target); }
}

static Object[] simplify(float[] v, int[] t, int target) {
    if (t.length / 3 <= target) return new Object[]{v, t, null};
    float[] mn = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, mx = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
    int nv = v.length / 3;
    for (int i = 0; i < nv; i++) for (int k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], v[i * 3 + k]); mx[k] = Math.max(mx[k], v[i * 3 + k]); }
    double ext = Math.max(1e-3, Math.max(mx[0] - mn[0], Math.max(mx[1] - mn[1], mx[2] - mn[2])));
    double N = Math.sqrt(target / 6.0) * 1.6;
    Object[] best = null;
    for (int attempt = 0; attempt < 5; attempt++) {
        double cell = ext / N;
        int G = (int) Math.ceil(N) + 2;
        java.util.HashMap<Long, Integer> map = new java.util.HashMap<>(nv / 4);
        int[] cl = new int[nv];
        float[] sum = new float[Math.min(nv, 1 << 20) * 3 + 3];
        int[] cnt = new int[sum.length / 3];
        int nc = 0;
        for (int i = 0; i < nv; i++) {
            long ix = (long) ((v[i * 3] - mn[0]) / cell), iy = (long) ((v[i * 3 + 1] - mn[1]) / cell), iz = (long) ((v[i * 3 + 2] - mn[2]) / cell);
            long key = ix + iy * G + iz * (long) G * G;
            Integer c = map.get(key);
            if (c == null) {
                c = nc++;
                map.put(key, c);
                if (c >= cnt.length) { sum = Arrays.copyOf(sum, sum.length * 2); cnt = Arrays.copyOf(cnt, cnt.length * 2); }
            }
            cl[i] = c;
            sum[c * 3] += v[i * 3]; sum[c * 3 + 1] += v[i * 3 + 1]; sum[c * 3 + 2] += v[i * 3 + 2]; cnt[c]++;
        }
        int[] out = new int[t.length], keep = new int[t.length / 3];
        int k = 0;
        for (int i = 0; i < t.length; i += 3) {
            int a = cl[t[i]], b = cl[t[i + 1]], c = cl[t[i + 2]];
            if (a == b || b == c || a == c) continue;
            keep[k / 3] = i / 3;
            out[k++] = a; out[k++] = b; out[k++] = c;
        }
        float[] nvv = new float[nc * 3];
        for (int c = 0; c < nc; c++) { nvv[c * 3] = sum[c * 3] / cnt[c]; nvv[c * 3 + 1] = sum[c * 3 + 1] / cnt[c]; nvv[c * 3 + 2] = sum[c * 3 + 2] / cnt[c]; }
        best = new Object[]{nvv, Arrays.copyOf(out, k), Arrays.copyOf(keep, k / 3)};
        if (k / 3 <= target * 1.4) break;
        N *= 0.75;
    }
    return best;
}


/**
 * Части для движка: детали на столе, цвета → сопла (доп. цвета — оболочками), полости горшков. Сетки считаются в осях
 * детали один раз на одинаковые детали (копии стола): у каждой копии — только своя матрица места. 20 копий — памяти как на одну.
 */
static List<SliceJob.Part> partsFor(List<Item> items) {
    List<SliceJob.Part> parts = new ArrayList<>();
    java.util.Map<String, List<SliceJob.Part>> done = new java.util.HashMap<>();
    for (Item it : items) {
        String key = it.sliceKey();
        List<SliceJob.Part> local = done.get(key);
        if (local == null) { local = it.localSliceParts(); done.put(key, local); }
        double[] at = it.placeMatrix();
        for (SliceJob.Part lp : local) {
            SliceJob.Part p = new SliceJob.Part(lp.mesh, lp.extruder, at);
            p.cutting = lp.cutting; p.hole = lp.hole;
            parts.add(p);
        }
    }
    return parts;
}

/** Остановки для закладных всех деталей стола: одна на высоту (гнёзда одной высоты — за одну остановку). */
static List<Insert.Pause> pausesFor(List<Item> items, int seconds) {
    java.util.TreeMap<Long, java.util.LinkedHashMap<String, Integer>> byZ = new java.util.TreeMap<>();
    for (Item it : items) for (Insert in : it.inserts) {
        long k = Math.round(in.pocketTop() * 20);
        byZ.computeIfAbsent(k, q -> new java.util.LinkedHashMap<>()).merge(in.label(), 1, Integer::sum);
    }
    List<Insert.Pause> out = new ArrayList<>();
    for (java.util.Map.Entry<Long, java.util.LinkedHashMap<String, Integer>> e : byZ.entrySet()) {
        StringBuilder w = new StringBuilder();
        for (java.util.Map.Entry<String, Integer> q : e.getValue().entrySet()) { if (w.length() > 0) w.append(", "); w.append(q.getKey()).append(q.getValue() > 1 ? " ×" + q.getValue() : ""); }
        out.add(new Insert.Pause(e.getKey() / 20.0, w.toString(), seconds));
    }
    return out;
}

/** Одинаковые сетки, масштаб, повороты, сопла и полость — одинаковые части для движка. */
String sliceKey() {
    StringBuilder k = new StringBuilder();
    k.append(System.identityHashCode(parts)).append('/').append(System.identityHashCode(holes)).append('/').append(Arrays.toString(localMatrix()));
    for (MeshIO.Mesh m : parts) k.append('/').append(System.identityHashCode(m)).append(':').append(System.identityHashCode(m.tc));
    for (ColorPlan.Group g : plan.groups) k.append('/').append(g.ext);
    if (plan.spec != null) k.append("/spec").append(System.identityHashCode(plan.spec));
    k.append('/').append(Arrays.toString(plan.partGroup));
    for (Insert in : inserts) k.append("/ins").append(in.label()).append(',').append(in.x).append(',').append(in.y).append(',').append(in.z).append(',').append(in.clear);
    if (cav != null) k.append("/cav").append(cav.mode).append(',').append(cav.wall).append(',').append(cav.bottom).append(',').append(cav.drain).append(',').append(cav.diam).append(',').append(cav.depth);
    return k.toString();
}

/** Части для движка в осях детали (к центру, низ на 0, с масштабом) — без места на столе. */
List<SliceJob.Part> localSliceParts() {
    double[] lm = localMatrix();
    List<MeshIO.Mesh> local = new ArrayList<>();
    for (MeshIO.Mesh pm : parts) local.add(pm.transformed(lm));
    List<SliceJob.Part> out = new ArrayList<>(plan.sliceParts(local));
    int body = plan.groups.get(plan.partGroup[0]).ext;
    if (holes != null) for (MeshIO.Mesh hm : holes) { SliceJob.Part hp = new SliceJob.Part(hm.transformed(lm), body); hp.hole = true; out.add(hp); }
    for (Insert in : inserts) { SliceJob.Part hp = new SliceJob.Part(in.pocket(), body); hp.hole = true; out.add(hp); }
    if (cav != null) {                                        // полость горшка — по полной сетке
        Cavity.Shape sh = cav.build(local);
        for (MeshIO.Mesh hm : sh.meshes) { SliceJob.Part hp = new SliceJob.Part(hm, body); hp.hole = true; out.add(hp); }
    }
    return out;
}

/** Сопла новой детали — как были у исходной: цвета из файла — по цвету, части без цвета — по сопле своей части. */
static void keepNozzles(ColorPlan np, List<MeshIO.Mesh> parts, List<Integer> oldExt, List<ColorPlan> oldPlans) {
    for (ColorPlan.Group g : np.groups) for (ColorPlan op : oldPlans) for (ColorPlan.Group og : op.groups) if (g.rgb != 0 && og.rgb == g.rgb) g.ext = og.ext;
    for (int pi = 0; pi < parts.size(); pi++) {
        ColorPlan.Group g = np.groups.get(np.partGroup[pi]);
        if (g.rgb == 0 && oldExt.get(pi) >= 0) g.ext = oldExt.get(pi);
    }
}

/**
 * «Отделить»: деталь из нескольких частей (или из нескольких отдельных кусков) → отдельные детали на тех же местах.
 * Куски внутри других (полости, вставки) остаются со своим «хозяином». Пусто — делить нечего.
 */
static List<Item> separate(Item it) {
    List<List<MeshIO.Mesh>> pieces = new ArrayList<>();
    List<Integer> pieceExt = new ArrayList<>();
    if (it.parts.size() > 1) {
        for (int pi = 0; pi < it.parts.size(); pi++) {
            List<MeshIO.Mesh> one = new ArrayList<>();
            one.add(it.parts.get(pi));
            pieces.add(one);
            pieceExt.add(it.plan.groups.get(it.plan.partGroup[pi]).ext);
        }
    } else {
        MeshIO.Mesh m = it.parts.get(0);
        int nt = m.tris();
        int[] w = Topo.weld(m.v);
        int[] nb = Topo.neighbors(m.t, w, w[w.length - 1]);
        int[] comp = new int[nt];
        Arrays.fill(comp, -1);
        int[] stack = new int[nt];
        int nc = 0;
        List<int[]> sizes = new ArrayList<>();
        for (int s0 = 0; s0 < nt; s0++) {
            if (comp[s0] >= 0) continue;
            int sp = 0, cnt = 0;
            stack[sp++] = s0; comp[s0] = nc;
            while (sp > 0) { int t = stack[--sp]; cnt++; for (int k = 0; k < 3; k++) { int u = nb[t * 3 + k]; if (u >= 0 && comp[u] < 0) { comp[u] = nc; stack[sp++] = u; } } }
            sizes.add(new int[]{nc, cnt});
            nc++;
        }
        if (nc < 2) return new ArrayList<>();
        // габарит каждого куска; кусок внутри габарита другого (больше его) — к нему
        float[][] bb = new float[nc][];
        for (int c = 0; c < nc; c++) bb[c] = new float[]{Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        for (int t = 0; t < nt; t++) for (int q = 0; q < 3; q++) {
            int v = m.t[t * 3 + q] * 3;
            float[] b = bb[comp[t]];
            for (int k = 0; k < 3; k++) { b[k] = Math.min(b[k], m.v[v + k]); b[k + 3] = Math.max(b[k + 3], m.v[v + k]); }
        }
        int[] owner = new int[nc];
        for (int c = 0; c < nc; c++) {
            owner[c] = c;
            double best = Double.MAX_VALUE;
            for (int o = 0; o < nc; o++) {
                if (o == c) continue;
                boolean in = true;
                for (int k = 0; k < 3; k++) in &= bb[c][k] >= bb[o][k] - 1e-3 && bb[c][k + 3] <= bb[o][k + 3] + 1e-3;
                double vol = (double) (bb[o][3] - bb[o][0]) * (bb[o][4] - bb[o][1]) * (bb[o][5] - bb[o][2]);
                if (in && vol < best && !(Arrays.equals(bb[c], bb[o]) && o > c)) { best = vol; owner[c] = o; }
            }
        }
        for (int c = 0; c < nc; c++) { int r = c, g = 0; while (owner[r] != r && g++ < nc) r = owner[r]; owner[c] = r; }
        // корни — отдельные детали; больше 40 — мелочь вместе в последнюю
        List<Integer> roots = new ArrayList<>();
        int[] rootSize = new int[nc];
        for (int[] sz : sizes) rootSize[owner[sz[0]]] += sz[1];
        for (int c = 0; c < nc; c++) if (owner[c] == c) roots.add(c);
        if (roots.size() < 2) return new ArrayList<>();
        roots.sort((x, y) -> rootSize[y] - rootSize[x]);
        int[] pieceOf = new int[nc];
        for (int i = 0; i < roots.size(); i++) pieceOf[roots.get(i)] = Math.min(i, 39);
        int np = Math.min(roots.size(), 40);
        for (int c = 0; c < nc; c++) pieceOf[c] = pieceOf[owner[c]];
        int[] cnt = new int[np];
        for (int t = 0; t < nt; t++) cnt[pieceOf[comp[t]]]++;
        for (int p = 0; p < np; p++) {
            int[] map = new int[m.v.length / 3];
            Arrays.fill(map, -1);
            MeshIO.FloatList nv = new MeshIO.FloatList();
            int[] tt = new int[cnt[p] * 3];
            int[] tc = m.tc == null ? null : new int[cnt[p]];
            int k = 0;
            for (int t = 0; t < nt; t++) {
                if (pieceOf[comp[t]] != p) continue;
                for (int q = 0; q < 3; q++) {
                    int v = m.t[t * 3 + q];
                    if (map[v] < 0) { map[v] = nv.size() / 3; nv.add(m.v[v * 3]); nv.add(m.v[v * 3 + 1]); nv.add(m.v[v * 3 + 2]); }
                    tt[k * 3 + q] = map[v];
                }
                if (tc != null) tc[k] = m.tc[t];
                k++;
            }
            MeshIO.Mesh pm = new MeshIO.Mesh();
            pm.name = m.name; pm.group = m.group; pm.color = m.color; pm.extOf = m.extOf;
            pm.v = nv.toArray(); pm.t = tt; pm.tc = tc;
            List<MeshIO.Mesh> one = new ArrayList<>();
            one.add(pm);
            pieces.add(one);
            pieceExt.add(it.plan.groups.get(it.plan.partGroup[0]).ext);
        }
    }
    List<Item> out = new ArrayList<>();
    double c = Math.cos(Math.toRadians(it.rot)), s = Math.sin(Math.toRadians(it.rot));
    List<ColorPlan> old = new ArrayList<>();
    old.add(it.plan);
    for (int i = 0; i < pieces.size(); i++) {
        Item n = new Item();
        n.name = it.name + " · " + (i + 1);
        n.parts = pieces.get(i);
        n.pre = it.pre.clone();
        n.rot = it.rot; n.scale = it.scale; n.sink = it.sink;
        n.plan = ColorPlan.build(n.parts);
        List<Integer> ex = new ArrayList<>();
        for (int q = 0; q < n.parts.size(); q++) ex.add(pieceExt.get(i));
        keepNozzles(n.plan, n.parts, ex, old);
        n.measure();
        double dx = (n.cx - it.cx) * it.scale, dy = (n.cy - it.cy) * it.scale;
        n.x = it.x + dx * c - dy * s;
        n.y = it.y + dx * s + dy * c;
        n.photo = it.photo;
        out.add(n);
    }
    if (it.cav != null && !out.isEmpty()) out.get(0).cav = it.cav.copy();
    return out;
}

/** «Объединить»: несколько деталей → одна (двигаются и режутся вместе), всё остаётся на своих местах. */
static Item merge(List<Item> items) {
    Item n = new Item();
    List<Integer> ex = new ArrayList<>();
    List<ColorPlan> old = new ArrayList<>();
    for (Item it : items) {
        double[] m = it.matrix();
        old.add(it.plan);
        for (int pi = 0; pi < it.parts.size(); pi++) {
            MeshIO.Mesh pm = it.parts.get(pi).transformed(m);
            n.parts.add(pm);
            ex.add(it.plan.groups.get(it.plan.partGroup[pi]).ext);
        }
        if (it.holes != null) for (MeshIO.Mesh hm : it.holes) n.holes.add(hm.transformed(m));
    }
    n.name = items.get(0).name + (items.size() > 1 ? " + " + (items.size() - 1) : "");
    n.plan = ColorPlan.build(n.parts);
    keepNozzles(n.plan, n.parts, ex, old);
    n.measure();
    n.x = n.cx; n.y = n.cy;
    n.photo = items.get(0).photo;
    return n;
}

/** Выпуклая оболочка (монотонная цепь), точки сдвигаются к центру. */
static float[] convexHull(float[] p, float ox, float oy) {
    int n = p.length / 2;
    if (n < 3) return new float[0];
    Integer[] idx = new Integer[n];
    for (int i = 0; i < n; i++) idx[i] = i;
    Arrays.sort(idx, (a, b) -> p[a * 2] != p[b * 2] ? Float.compare(p[a * 2], p[b * 2]) : Float.compare(p[a * 2 + 1], p[b * 2 + 1]));
    int[] h = new int[2 * n];
    int k = 0;
    for (int t = 0; t < 2; t++) {
        int start = k;
        for (int j = 0; j < n; j++) {
            int i = idx[t == 0 ? j : n - 1 - j];
            while (k >= start + 2 && cross(p, h[k - 2], h[k - 1], i) <= 0) k--;
            h[k++] = i;
        }
        k--;
    }
    float[] r = new float[k * 2];
    for (int i = 0; i < k; i++) { r[i * 2] = p[h[i] * 2] - ox; r[i * 2 + 1] = p[h[i] * 2 + 1] - oy; }
    return r;
}

private static double cross(float[] p, int o, int a, int b) {
    return (double) (p[a * 2] - p[o * 2]) * (p[b * 2 + 1] - p[o * 2 + 1]) - (double) (p[a * 2 + 1] - p[o * 2 + 1]) * (p[b * 2] - p[o * 2]);
}

}
