package app.c5print;

import java.util.Arrays;
import java.util.List;

/**
 * «Покрасить по фото»: картинка проецируется на модель с той стороны, откуда на неё смотрят (сзади — тот же рисунок),
 * цвета фото сводятся к 2–4 (столько, сколько сопел), каждый треугольник получает цвет, мелкие пятна сглаживаются.
 * Без Android: картинка — массив пикселей ARGB.
 */
public final class Painter {
    private Painter() { }

    public static final class Result {
        public int[] palette;          // цвета (ARGB), по убыванию доли на фото
        public int[] count;            // треугольников каждого цвета
    }

    /**
     * parts — части детали, повёрнутые так, как они стоят на столе (ось Z вверх); azDeg — откуда смотрим (как в виде «Объём»):
     * вправо по экрану — (cos az, sin az). Цвет каждого треугольника записывается в mesh.tc.
     */
    /** Пятна меньше этой площади (мм²) сливаются с соседями: такое не напечатать отдельным цветом. */
    public static double minIsland = 6;

    /** Цвета фото: до 8 кандидатов {цвет…} и их доли (0…1), по убыванию. */
    public static final class Candidates { public int[] colors; public double[] share; }

    static boolean[] objectMask(int[] px, int w, int h, int[] bbox) {
        int bg = background(px, w, h);
        boolean[] obj = new boolean[w * h];
        int x0 = w, y0 = h, x1 = -1, y1 = -1;
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
            int c = px[y * w + x];
            boolean o = (c >>> 24) > 128 && dist(c, bg) > 45 * 45 * 3;
            obj[y * w + x] = o;
            if (o) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
        }
        if (x1 < 0) { x0 = 0; y0 = 0; x1 = w - 1; y1 = h - 1; Arrays.fill(obj, true); }
        bbox[0] = x0; bbox[1] = y0; bbox[2] = x1; bbox[3] = y1;
        return obj;
    }

    public static Candidates candidates(int[] px, int w, int h) {
        boolean[] obj = objectMask(px, w, h, new int[4]);
        int[] pal = kmeans(px, obj, w, h, 8);
        double[] cnt = new double[pal.length];
        double tot = 0;
        for (int i = 0; i < px.length; i += 2) if (obj[i]) { cnt[nearest(px[i], pal)]++; tot++; }
        Integer[] ord = new Integer[pal.length];
        for (int i = 0; i < ord.length; i++) ord[i] = i;
        Arrays.sort(ord, (x, y) -> Double.compare(cnt[y], cnt[x]));
        Candidates c = new Candidates();
        java.util.List<Integer> keep = new java.util.ArrayList<>();
        for (int i : ord) if (cnt[i] / Math.max(1, tot) >= 0.004) keep.add(i);
        c.colors = new int[keep.size()]; c.share = new double[keep.size()];
        for (int i = 0; i < keep.size(); i++) { c.colors[i] = pal[keep.get(i)]; c.share[i] = cnt[keep.get(i)] / Math.max(1, tot); }
        return c;
    }

    /** Цвета модели (по треугольникам, с весом площади) → до 8 кандидатов. */
    static Candidates candidatesFromMesh(List<MeshIO.Mesh> parts) {
        double tot = 0;
        for (MeshIO.Mesh m : parts) for (int i = 0; i < m.t.length; i += 3) tot += ColorPlan.area(m.v, m.t, i);
        int want = 60000;
        int[] s = new int[want + 1000];
        int n = 0;
        java.util.Random rnd = new java.util.Random(1);
        for (MeshIO.Mesh m : parts) for (int i = 0; i < m.t.length && n < s.length; i += 3) {
            double k = ColorPlan.area(m.v, m.t, i) / Math.max(1e-9, tot) * want;          // выборка пропорционально площади
            int c = (int) k + (rnd.nextDouble() < k - (int) k ? 1 : 0);
            for (int q = 0; q < c && n < s.length; q++) s[n++] = m.tc[i / 3];
        }
        int[] px = Arrays.copyOf(s, Math.max(1, n));
        boolean[] obj = new boolean[px.length];
        Arrays.fill(obj, true);
        int[] pal = kmeans(px, obj, px.length, 1, 8);
        double[] cnt = new double[pal.length];
        for (int c : px) cnt[nearest(c, pal)]++;
        Integer[] ord = new Integer[pal.length];
        for (int i = 0; i < ord.length; i++) ord[i] = i;
        Arrays.sort(ord, (x, y) -> Double.compare(cnt[y], cnt[x]));
        java.util.List<Integer> keep = new java.util.ArrayList<>();
        for (int i : ord) if (cnt[i] / px.length >= 0.004) keep.add(i);
        Candidates c = new Candidates();
        c.colors = new int[keep.size()]; c.share = new double[keep.size()];
        for (int i = 0; i < keep.size(); i++) { c.colors[i] = pal[keep.get(i)]; c.share[i] = cnt[keep.get(i)] / px.length; }
        return c;
    }

    /**
     * Модель пришла со своими цветами (текстура, цвет вершин, 3MF): свести к k цветам по тем же правилам, что и фото —
     * оттенки одного цвета вместе, тени в основной, мелкие пятна — к соседям. Если цветов и так не больше k — как есть.
     */
    public static Result quantize(List<MeshIO.Mesh> parts, int k) {
        java.util.Set<Integer> distinct = new java.util.HashSet<>();
        for (MeshIO.Mesh m : parts) if (m.tc != null) for (int c : m.tc) { distinct.add(c); if (distinct.size() > k) break; }
        Result res = new Result();
        if (distinct.size() <= k) {
            res.palette = new int[distinct.size()];
            int i = 0;
            for (int c : distinct) res.palette[i++] = c;
            res.count = new int[res.palette.length];
            return res;
        }
        Candidates cand = candidatesFromMesh(parts);
        boolean[] pick = defaultPick(cand, Math.max(1, Math.min(4, k)));
        int n = 0;
        for (boolean b : pick) if (b) n++;
        int[] pal = new int[n];
        n = 0;
        for (int i = 0; i < pick.length; i++) if (pick[i]) pal[n++] = cand.colors[i];
        int[] map = new int[cand.colors.length];
        for (int i = 0; i < map.length; i++) {
            int best = 0;
            double bd = Double.MAX_VALUE;
            for (int j = 0; j < pal.length; j++) {
                double d = pal[j] == cand.colors[i] ? -1 : hueDist(cand.colors[i], pal[j]) + Math.sqrt(d2(lab(cand.colors[i]), lab(pal[j]))) * 0.25;
                if (d < bd) { bd = d; best = j; }
            }
            map[i] = bd >= 0 && Colors.lab(cand.colors[i])[0] < 20 ? 0 : best;
        }
        res.palette = pal;
        res.count = new int[pal.length];
        for (MeshIO.Mesh m : parts) {
            if (m.tc == null) continue;
            int nt = m.tc.length;
            int[] tl = new int[nt];
            for (int t = 0; t < nt; t++) tl[t] = map[nearest(m.tc[t], cand.colors)];
            smooth(m, tl, pal.length, 2);
            islands(m, tl, pal.length, minIsland);
            for (int t = 0; t < nt; t++) m.tc[t] = pal[tl[t]];
            m.color = 0;
        }
        refine(parts);                                           // доводка: цвет по рельефу
        for (MeshIO.Mesh m : parts) if (m.tc != null) for (int c : m.tc) for (int j = 0; j < pal.length; j++) if (pal[j] == c) res.count[j]++;
        return res;
    }

    /** Выбор по умолчанию: самые частые, но заметно разные цвета (тени и блики того же цвета не берём). */
    public static boolean[] defaultPick(Candidates c, int k) {
        boolean[] pick = new boolean[c.colors.length];
        int n = 0;
        // почти чёрное на фото — обычно тени и щели; берём его, только если цветов не хватает
        boolean[] dark = new boolean[c.colors.length];
        for (int i = 1; i < c.colors.length; i++) dark[i] = Colors.lab(c.colors[i])[0] < 20;
        for (double minD = 28; minD >= 8 && n < k; minD -= 6)
            for (int i = 0; i < c.colors.length && n < k; i++) {
                if (pick[i] || dark[i]) continue;
                boolean far = true;
                for (int j = 0; j < c.colors.length; j++) if (pick[j] && hueDist(c.colors[i], c.colors[j]) < minD) far = false;
                if (far) { pick[i] = true; n++; }
            }
        for (double minD = 28; minD >= 8 && n < k; minD -= 6)
            for (int i = 0; i < c.colors.length && n < k; i++) {
                if (pick[i]) continue;
                boolean far = true;
                for (int j = 0; j < c.colors.length; j++) if (pick[j] && hueDist(c.colors[i], c.colors[j]) < minD) far = false;
                if (far) { pick[i] = true; n++; }
            }
        return pick;
    }

    /** Разница цветов в основном по оттенку и насыщенности: светлое и тёмное золото — «один цвет». */
    static double hueDist(int a, int b) {
        double[] x = Colors.lab(a), y = Colors.lab(b);
        double cx = Math.hypot(x[1], x[2]), cy = Math.hypot(y[1], y[2]);
        boolean nx = cx < 12, ny = cy < 12;                      // нейтральный: серый, белый, чёрный
        if (nx && ny) return Math.abs(x[0] - y[0]) * 0.8;
        if (nx != ny) return 40 + Math.abs(cx - cy) * 0.3;
        double dh = Math.abs(Math.toDegrees(Math.atan2(x[2], x[1]) - Math.atan2(y[2], y[1])));
        if (dh > 180) dh = 360 - dh;
        return dh * 0.8 + Math.abs(cx - cy) * 0.6 + Math.abs(x[0] - y[0]) * 0.15;
    }

    public static Result paint(List<MeshIO.Mesh> parts, double azDeg, int[] px, int w, int h, int colors) {
        Candidates c = candidates(px, w, h);
        boolean[] pick = defaultPick(c, Math.max(1, Math.min(4, colors)));
        int n = 0;
        for (boolean b : pick) if (b) n++;
        int[] pal = new int[n];
        n = 0;
        for (int i = 0; i < pick.length; i++) if (pick[i]) pal[n++] = c.colors[i];
        return paint(parts, azDeg, px, w, h, pal);
    }

    /** palette — выбранные цвета (первый — основной: им же красится внутренность); остальные цвета фото — к ближайшему. */
    public static Result paint(List<MeshIO.Mesh> parts, double azDeg, int[] px, int w, int h, int[] pal) {
        int[] bb = new int[4];
        boolean[] obj = objectMask(px, w, h, bb);
        int x0 = bb[0], y0 = bb[1], x1 = bb[2], y1 = bb[3];
        // каждый оттенок фото → выбранный цвет: тот же — он; почти чёрный (тени, щели) — основной; иначе ближайший по оттенку
        Candidates cand = candidates(px, w, h);
        int[] map = new int[cand.colors.length];
        for (int i = 0; i < map.length; i++) {
            int best = 0;
            double bd = Double.MAX_VALUE;
            for (int j = 0; j < pal.length; j++) {
                double d = pal[j] == cand.colors[i] ? -1 : hueDist(cand.colors[i], pal[j]) + Math.sqrt(d2(lab(cand.colors[i]), lab(pal[j]))) * 0.25;
                if (d < bd) { bd = d; best = j; }
            }
            boolean picked = bd < 0;
            map[i] = !picked && Colors.lab(cand.colors[i])[0] < 20 ? 0 : best;
        }
        int[] lab = new int[w * h];                      // метка цвета каждого пикселя (-1 — фон)
        for (int i = 0; i < lab.length; i++) lab[i] = obj[i] ? map[nearest(px[i], cand.colors)] : -1;

        double ca = Math.cos(Math.toRadians(azDeg)), sa = Math.sin(Math.toRadians(azDeg));
        double u0 = 1e18, u1 = -1e18, z0 = 1e18, z1 = -1e18;
        for (MeshIO.Mesh m : parts)
            for (int i = 0; i < m.v.length; i += 3) {
                double u = ca * m.v[i] + sa * m.v[i + 1];
                u0 = Math.min(u0, u); u1 = Math.max(u1, u); z0 = Math.min(z0, m.v[i + 2]); z1 = Math.max(z1, m.v[i + 2]);
            }
        double su = (x1 - x0) / Math.max(1e-6, u1 - u0), sz = (y1 - y0) / Math.max(1e-6, z1 - z0);
        int win = Math.max(1, Math.min(w, h) / 160);
        Result res = new Result();
        res.palette = pal;
        res.count = new int[pal.length];
        int[] votes = new int[pal.length];
        for (MeshIO.Mesh m : parts) {
            int nt = m.t.length / 3;
            int[] tl = new int[nt];
            for (int k = 0; k < nt; k++) {
                double u = 0, z = 0;
                for (int q = 0; q < 3; q++) { int a = m.t[k * 3 + q] * 3; u += ca * m.v[a] + sa * m.v[a + 1]; z += m.v[a + 2]; }
                u /= 3; z /= 3;
                int ix = (int) Math.round(x0 + (u - u0) * su), iy = (int) Math.round(y1 - (z - z0) * sz);
                Arrays.fill(votes, 0);
                int best = -1;
                for (int r = win; r <= win * 8 && best < 0; r *= 2) {           // нет объекта рядом — смотрим шире
                    for (int dy = -r; dy <= r; dy += Math.max(1, r / win)) for (int dx = -r; dx <= r; dx += Math.max(1, r / win)) {
                        int xx = ix + dx, yy = iy + dy;
                        if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
                        int l = lab[yy * w + xx];
                        if (l >= 0) votes[l]++;
                    }
                    int bv = 0;
                    for (int c = 0; c < votes.length; c++) if (votes[c] > bv) { bv = votes[c]; best = c; }
                }
                tl[k] = best < 0 ? 0 : best;
            }
            // внутренние поверхности (горшок, ваза изнутри): нормаль смотрит к оси — основной цвет, а не рисунок снаружи
            double ax = 0, ay = 0;
            for (MeshIO.Mesh mm : parts) { float[] mb = mm.bounds(); ax += (mb[0] + mb[3]) / 2; ay += (mb[1] + mb[4]) / 2; }
            ax /= parts.size(); ay /= parts.size();
            boolean[] inner = new boolean[nt];
            int innerN = 0;
            for (int k = 0; k < nt; k++) {
                int a = m.t[k * 3] * 3, b = m.t[k * 3 + 1] * 3, c = m.t[k * 3 + 2] * 3;
                double ux = m.v[b] - m.v[a], uy = m.v[b + 1] - m.v[a + 1], uz = m.v[b + 2] - m.v[a + 2];
                double wx = m.v[c] - m.v[a], wy = m.v[c + 1] - m.v[a + 1], wz = m.v[c + 2] - m.v[a + 2];
                double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, nl = Math.sqrt(nx * nx + ny * ny + nz * nz);
                if (nl == 0) continue;
                double cx = (m.v[a] + m.v[b] + m.v[c]) / 3 - ax, cy = (m.v[a + 1] + m.v[b + 1] + m.v[c + 1]) / 3 - ay, cl = Math.hypot(cx, cy);
                if (cl > 1e-6 && (nx * cx + ny * cy) / (nl * cl) < -0.35) { inner[k] = true; innerN++; }
            }
            // больше половины «внутри» — значит нормали не те (сетка вывернута или незамкнута): правило не применяем
            if (innerN < nt / 2) for (int k = 0; k < nt; k++) if (inner[k]) tl[k] = 0;
            smooth(m, tl, pal.length, 4);
            islands(m, tl, pal.length, minIsland);
            m.tc = new int[nt];
            m.color = 0;
            for (int k = 0; k < nt; k++) m.tc[k] = pal[tl[k]];
        }
        refine(parts);                                           // доводка: цвет по рельефу
        for (MeshIO.Mesh m : parts) if (m.tc != null) for (int c : m.tc) for (int j = 0; j < pal.length; j++) if (pal[j] == c) res.count[j]++;
        return res;
    }

    /**
     * Доводка покраски: цвет следует рельефу. 1) Сглаживание, которое не переходит через изломы поверхности (края рельефа).
     * 2) Небольшие части поверхности между изломами (рог, завиток, лента), окрашенные в основном одним цветом, — целиком этим цветом.
     * 3) Пятна меньше minIsland — к соседям. Возвращает число перекрашенных треугольников.
     */
    public static int refine(List<MeshIO.Mesh> parts) { return refine(parts, 0); }

    /** Сила доводки 0…3: 0 — бережно (только рельеф и крошки), 1 — фильтр при загрузке, 2–3 — крупнее пятна, ровнее края. */
    static final int[] SMOOTH = {0, 3, 6, 10};
    static final double[] ISLAND = {0.0004, 0.0015, 0.004, 0.01};

    public static int refine(List<MeshIO.Mesh> parts, int level) {
        level = Math.max(0, Math.min(3, level));
        int changed = 0;
        for (MeshIO.Mesh m : parts) {
            if (m.tc == null) continue;
            Topo tp = new Topo(m, 35);
            int nt = tp.nt;
            java.util.List<Integer> pal = new java.util.ArrayList<>();
            int[] tl = new int[nt];
            for (int t = 0; t < nt; t++) { int c = m.tc[t]; int i = pal.indexOf(c); if (i < 0) { pal.add(c); i = pal.size() - 1; } tl[t] = i; }
            int k = pal.size();
            if (k < 2) continue;
            int[] before = tl.clone();
            double total = 0;
            for (double a : tp.area) total += a;
            // 1) сглаживание вдоль поверхности, слабое через изломы
            double[] sc = new double[k];
            for (int it = 0; it < 6; it++) {
                int[] nl = tl.clone();
                for (int t = 0; t < nt; t++) {
                    Arrays.fill(sc, 0);
                    sc[tl[t]] += 1.2;
                    for (int e = 0; e < 3; e++) { int u = tp.nb[t * 3 + e]; if (u >= 0) sc[tl[u]] += tp.crease[t * 3 + e] ? 0.15 : 1; }
                    int best = tl[t];
                    for (int c = 0; c < k; c++) if (sc[c] > sc[best]) best = c;
                    nl[t] = best;
                }
                tl = nl;
            }
            // 1б) фильтр: цвет по большинству вокруг вершин (шире, чем соседи по рёбрам) — рваные края и полоски уходят
            if (SMOOTH[level] > 0) smooth(m, tl, k, SMOOTH[level]);
            // 2) части рельефа между изломами — одним цветом, если он там явно преобладает
            int[] seg = tp.segmentsSoft(12);                      // элементы рельефа (рог, завиток, лента) по мягким изломам
            int ns = 0;
            for (int s : seg) ns = Math.max(ns, s + 1);
            double[] segArea = new double[ns];
            double[][] segCol = new double[ns][k];
            for (int t = 0; t < nt; t++) { segArea[seg[t]] += tp.area[t]; segCol[seg[t]][tl[t]] += tp.area[t]; }
            for (int t = 0; t < nt; t++) {
                int s = seg[t];
                if (segArea[s] > total * 0.3 || segArea[s] < 1) continue;          // большие части (фон) не трогаем
                int best = 0;
                for (int c = 1; c < k; c++) if (segCol[s][c] > segCol[s][best]) best = c;
                if (segCol[s][best] >= segArea[s] * 0.55) tl[t] = best;
            }
            // 2б) цвет рельефа, «перелезший» на фон за излом: узкая полоса того же цвета у края — в цвет фона
            int[] segMaj = new int[ns];
            for (int q = 0; q < ns; q++) { int best = 0; for (int c = 1; c < k; c++) if (segCol[q][c] > segCol[q][best]) best = c; segMaj[q] = best; }
            boolean[] done = new boolean[nt];
            for (int t = 0; t < nt; t++) {
                int s0 = seg[t];
                if (done[t] || segArea[s0] <= total * 0.3 || tl[t] == segMaj[s0]) continue;
                final int[] tlf = tl;
                final int c0 = tl[t];
                java.util.List<Integer> reg = tp.flood(t, (x, y) -> seg[y] == s0 && tlf[y] == c0);
                double ra = 0, touch = 0;
                for (int x : reg) {
                    done[x] = true;
                    ra += tp.area[x];
                    for (int e = 0; e < 3; e++) {                        // соседняя часть рельефа того же цвета?
                        int u = tp.nb[x * 3 + e];
                        if (u >= 0 && seg[u] != s0 && segArea[seg[u]] <= total * 0.3 && segMaj[seg[u]] == c0) touch = Math.max(touch, segArea[seg[u]]);
                    }
                }
                if (touch > 0 && ra < touch * 0.5) for (int x : reg) tl[x] = segMaj[s0];
            }
            // 3) мелкие пятна — к соседям
            islands(m, tl, k, Math.max(Math.max(minIsland, 8), total * ISLAND[level]));   // пятна — с учётом размера модели
            if (level > 0) islands(m, tl, k, Math.max(Math.max(minIsland, 8), total * ISLAND[level]));  // после слияния — ещё раз
            for (int t = 0; t < nt; t++) { if (tl[t] != before[t]) changed++; m.tc[t] = pal.get(tl[t]); }
        }
        return changed;
    }

    /** Цвета заданы материалами/деталями (их мало, ≤ 16), а не текстурой: такие цвета точные — их не «чистить». */
    public static boolean flatColors(List<MeshIO.Mesh> parts) {
        java.util.Set<Integer> d = new java.util.HashSet<>();
        for (MeshIO.Mesh m : parts) if (m.tc != null) for (int c : m.tc) { d.add(c); if (d.size() > 16) return false; }
        return true;
    }

    /**
     * Точные цвета → не больше k: самые похожие цвета сливаются (с учётом площади), мелкие цветные детали — полумесяцы,
     * шпили — остаются своим цветом. Ничего не сглаживается. Возвращает число цветов.
     */
    public static int mergeColors(List<MeshIO.Mesh> parts, int k) {
        java.util.Map<Integer, Double> area = new java.util.LinkedHashMap<>();
        for (MeshIO.Mesh m : parts) if (m.tc != null) for (int t = 0; t < m.tris(); t++) area.merge(m.tc[t], ColorPlan.area(m.v, m.t, t * 3) + 1e-9, Double::sum);
        java.util.List<Integer> cols = new java.util.ArrayList<>(area.keySet());
        java.util.Map<Integer, Integer> to = new java.util.HashMap<>();
        for (int c : cols) to.put(c, c);
        while (cols.size() > k) {
            int bi = 0, bj = 1;
            double bd = Double.MAX_VALUE;
            for (int i = 0; i < cols.size(); i++) for (int j = i + 1; j < cols.size(); j++) {
                double d = Colors.dist(cols.get(i), cols.get(j));          // только по цвету: мелкая деталь не тонет в большой
                if (d < bd) { bd = d; bi = i; bj = j; }
            }
            int keep = area.get(cols.get(bi)) >= area.get(cols.get(bj)) ? cols.get(bi) : cols.get(bj), gone = keep == cols.get(bi) ? cols.get(bj) : cols.get(bi);
            area.put(keep, area.get(keep) + area.remove(gone));
            for (java.util.Map.Entry<Integer, Integer> e : to.entrySet()) if (e.getValue() == gone) e.setValue(keep);
            cols.remove(Integer.valueOf(gone));
        }
        for (MeshIO.Mesh m : parts) if (m.tc != null) { int[] n = m.tc.clone(); for (int t = 0; t < n.length; t++) n[t] = to.get(n[t]); m.tc = n; m.color = 0; }
        return cols.size();
    }

    /** Доля поверхности в «крошках» — пятнах одного цвета меньше minArea мм² (такие не напечатать чисто). */
    public static double speckleShare(List<MeshIO.Mesh> parts, double minArea) {
        double small = 0, total = 0;
        for (MeshIO.Mesh m : parts) {
            if (m.tc == null) continue;
            int nt = m.tris();
            int[] wl = Topo.weld(m.v);
            int[] nb = Topo.neighbors(m.t, wl, wl[wl.length - 1]);
            boolean[] seen = new boolean[nt];
            int[] stack = new int[nt];
            java.util.List<Integer> mem = new java.util.ArrayList<>();
            for (int s0 = 0; s0 < nt; s0++) {
                if (seen[s0]) continue;
                int sp = 0; double ar = 0;
                stack[sp++] = s0; seen[s0] = true; mem.clear();
                while (sp > 0) {
                    int t = stack[--sp];
                    double a = ColorPlan.area(m.v, m.t, t * 3);
                    ar += a; total += a;
                    for (int e = 0; e < 3; e++) { int u = nb[t * 3 + e]; if (u >= 0 && !seen[u] && m.tc[u] == m.tc[s0]) { seen[u] = true; stack[sp++] = u; } }
                }
                if (ar < minArea) small += ar;
            }
        }
        return total == 0 ? 0 : small / total;
    }

    /** Связные пятна одного цвета площадью меньше minArea — в самый частый цвет вокруг. */
    static void islands(MeshIO.Mesh m, int[] tl, int k, double minArea) {
        int nt = tl.length;
        int[] wl = Topo.weld(m.v);
        int[] nb = Topo.neighbors(m.t, wl, wl[wl.length - 1]);
        double[] area = new double[nt];
        for (int t = 0; t < nt; t++) area[t] = ColorPlan.area(m.v, m.t, t * 3);
        int[] comp = new int[nt];
        Arrays.fill(comp, -1);
        int[] stack = new int[nt];
        java.util.List<Integer> members = new java.util.ArrayList<>();
        for (int s0 = 0; s0 < nt; s0++) {
            if (comp[s0] >= 0) continue;
            int sp = 0;
            stack[sp++] = s0;
            comp[s0] = s0;
            members.clear();
            double ar = 0;
            int[] around = new int[k];
            while (sp > 0) {
                int t = stack[--sp];
                members.add(t);
                ar += area[t];
                for (int e = 0; e < 3; e++) {
                    int u = nb[t * 3 + e];
                    if (u < 0) continue;
                    if (tl[u] == tl[s0]) { if (comp[u] < 0) { comp[u] = s0; stack[sp++] = u; } }
                    else around[tl[u]]++;
                }
            }
            if (ar >= minArea) continue;
            int best = -1, bv = 0;
            for (int c = 0; c < k; c++) if (around[c] > bv) { bv = around[c]; best = c; }
            if (best >= 0) for (int t : members) tl[t] = best;
        }
    }

    /** Мелкие пятна — в цвет соседей: каждый треугольник берёт самый частый цвет вокруг своих вершин. */
    static void smooth(MeshIO.Mesh m, int[] tl, int k, int iterations) {
        int[] weld = Topo.weld(m.v);
        int nw = weld[weld.length - 1];
        int[] cnt = new int[nw * k];
        for (int it = 0; it < iterations; it++) {
            Arrays.fill(cnt, 0);
            for (int t = 0; t < tl.length; t++) for (int q = 0; q < 3; q++) cnt[weld[m.t[t * 3 + q]] * k + tl[t]]++;
            int[] nl = new int[tl.length];
            for (int t = 0; t < tl.length; t++) {
                int best = tl[t], bv = -1;
                for (int c = 0; c < k; c++) {
                    int s = 0;
                    for (int q = 0; q < 3; q++) s += cnt[weld[m.t[t * 3 + q]] * k + c];
                    if (c == tl[t]) s += 1;                                     // при равенстве — свой цвет
                    if (s > bv) { bv = s; best = c; }
                }
                nl[t] = best;
            }
            System.arraycopy(nl, 0, tl, 0, tl.length);
        }
    }

    /** Цвет фона — средний по краю картинки. */
    static int background(int[] px, int w, int h) {
        long r = 0, g = 0, b = 0, n = 0;
        for (int x = 0; x < w; x += 2) for (int y : new int[]{0, h - 1}) { int c = px[y * w + x]; r += (c >> 16) & 255; g += (c >> 8) & 255; b += c & 255; n++; }
        for (int y = 0; y < h; y += 2) for (int x : new int[]{0, w - 1}) { int c = px[y * w + x]; r += (c >> 16) & 255; g += (c >> 8) & 255; b += c & 255; n++; }
        return 0xFF000000 | (int) (r / n) << 16 | (int) (g / n) << 8 | (int) (b / n);
    }

    static int dist(int a, int b) {
        int r = ((a >> 16) & 255) - ((b >> 16) & 255), g = ((a >> 8) & 255) - ((b >> 8) & 255), bl = (a & 255) - (b & 255);
        return r * r + g * g + bl * bl;
    }

    /** Цвет по восприятию: яркость с весом 0,45 — тени и блики на фото не становятся отдельными цветами. */
    static double[] lab(int c) {
        double[] v = Colors.lab(c);
        v[0] *= 0.45;
        return v;
    }

    static int nearest(int c, int[] pal) {
        double[] x = lab(c);
        int b = 0;
        double bd = Double.MAX_VALUE;
        for (int i = 0; i < pal.length; i++) { double d = d2(x, lab(pal[i])); if (d < bd) { bd = d; b = i; } }
        return b;
    }

    /** k-средних по пикселям модели; результат — по убыванию доли. */
    static int[] kmeans(int[] px, boolean[] obj, int w, int h, int k) {
        int step = Math.max(1, (int) Math.sqrt((double) w * h / 40000));
        int[] sample = new int[(w / step + 1) * (h / step + 1)];
        int n = 0;
        for (int y = 0; y < h; y += step) for (int x = 0; x < w; x += step) if (obj[y * w + x]) sample[n++] = px[y * w + x];
        if (n == 0) return new int[]{0xFF808080};
        double[][] c = new double[k][];
        c[0] = lab(sample[n / 2]);
        for (int j = 1; j < k; j++) {                        // самые непохожие — начальные центры
            double bd = -1;
            for (int i = 0; i < n; i += 3) {
                double d = 1e18;
                for (int q = 0; q < j; q++) d = Math.min(d, d2(lab(sample[i]), c[q]));
                if (d > bd) { bd = d; c[j] = lab(sample[i]); }
            }
        }
        int[] size = new int[k];
        double[][] rgbSum = new double[k][3];
        for (int it = 0; it < 15; it++) {
            for (double[] rs : rgbSum) java.util.Arrays.fill(rs, 0);
            double[][] s = new double[k][3];
            Arrays.fill(size, 0);
            for (int i = 0; i < n; i++) {
                double[] x = lab(sample[i]);
                int b = 0;
                for (int j = 1; j < k; j++) if (d2(x, c[j]) < d2(x, c[b])) b = j;
                s[b][0] += x[0]; s[b][1] += x[1]; s[b][2] += x[2]; size[b]++;
                double[] q = rgb(sample[i]);
                rgbSum[b][0] += q[0]; rgbSum[b][1] += q[1]; rgbSum[b][2] += q[2];
            }
            for (int j = 0; j < k; j++) if (size[j] > 0) c[j] = new double[]{s[j][0] / size[j], s[j][1] / size[j], s[j][2] / size[j]};
        }
        Integer[] ord = new Integer[k];
        for (int j = 0; j < k; j++) ord[j] = j;
        Arrays.sort(ord, (a, b) -> size[b] - size[a]);
        int[] pal = new int[k];
        for (int j = 0; j < k; j++) {
            double[] x = rgbSum[ord[j]];
            double nn = Math.max(1, size[ord[j]]);
            pal[j] = 0xFF000000 | (int) Math.round(x[0] / nn) << 16 | (int) Math.round(x[1] / nn) << 8 | (int) Math.round(x[2] / nn);
        }
        return pal;
    }

    /** Слить ближайшие по оттенку цвета (светлый и тёмный один цвет), пока не останется k; доли — по пикселям фото. */
    static int[] merge(int[] pal, int[] px, boolean[] obj, int k) {
        java.util.List<double[]> c = new java.util.ArrayList<>();          // {r, g, b, вес}
        double[] wgt = new double[pal.length];
        for (int i = 0; i < px.length; i += 3) if (obj[i]) wgt[nearest(px[i], pal)]++;
        for (int i = 0; i < pal.length; i++) c.add(new double[]{(pal[i] >> 16) & 255, (pal[i] >> 8) & 255, pal[i] & 255, Math.max(1, wgt[i])});
        while (c.size() > k) {
            int bi = 0, bj = 1;
            double bd = Double.MAX_VALUE;
            for (int i = 0; i < c.size(); i++) for (int j = i + 1; j < c.size(); j++) {
                double[] a = Colors.lab(toInt(c.get(i))), b = Colors.lab(toInt(c.get(j)));
                double dl = (a[0] - b[0]) * 0.25, da = a[1] - b[1], db = a[2] - b[2];
                double d = (dl * dl + da * da + db * db) * Math.min(c.get(i)[3], c.get(j)[3]);   // малые и похожие сливаем первыми
                if (d < bd) { bd = d; bi = i; bj = j; }
            }
            double[] a = c.get(bi), b = c.get(bj), m = new double[4];
            m[3] = a[3] + b[3];
            for (int q = 0; q < 3; q++) m[q] = (a[q] * a[3] + b[q] * b[3]) / m[3];
            c.remove(bj); c.set(bi, m);
        }
        c.sort((a, b) -> Double.compare(b[3], a[3]));
        int[] out = new int[c.size()];
        for (int i = 0; i < out.length; i++) out[i] = toInt(c.get(i));
        return out;
    }

    static int toInt(double[] x) { return 0xFF000000 | (int) Math.round(x[0]) << 16 | (int) Math.round(x[1]) << 8 | (int) Math.round(x[2]); }

    static double[] rgb(int c) { return new double[]{(c >> 16) & 255, (c >> 8) & 255, c & 255}; }

    static double d2(double[] a, double[] b) { double r = a[0] - b[0], g = a[1] - b[1], bl = a[2] - b[2]; return r * r + g * g + bl * bl; }
}
