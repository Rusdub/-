package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * «Спектрум»: любой цвет из четырёх пластиков. Пластик в сопле не смешивается, поэтому цвет набирается тремя тонкими
 * слоями под поверхностью (каждый 0,4 мм, своей головкой): наружный даёт основной тон, средний и внутренний просвечивают.
 * Рецепт = (внутри, середина, снаружи) → 4³ = 64 цвета. Какой цвет даёт рецепт — сначала по расчёту (пластик как
 * светофильтр), после калибровочной пластины — как реально получилось на ваших катушках (фото, баланс по белому образцу).
 * Подбор рецепта под нужный цвет — по разнице CIEDE2000 (как видит глаз). Без Android.
 */
public final class Spectrum {
    private Spectrum() { }

    public static final int N = 64;
    public static final int COLS = 8;
    public static final double PATCH = 10, GAP = 3, PATCH_H = 1.93, BASE_H = 0.61;   // подложка: 0,25 + 3×0,12;   // 0,25 + 14×0,12: верхние слои рецепта точно по слоям 0.12

    public static int[] ink = {0xFF00A0E0, 0xFFE0007A, 0xFFF5D800, 0xFFF4F4F4};   // по умолчанию C, M, Y, белый
    public static double[][] measured;                 // Lab каждого рецепта с пластины (null — нет калибровки)
    public static String measuredInks = "";            // для каких пластиков снята калибровка
    public static double fitDe = -1;                   // насколько расчёт расходился с фото (средняя ΔE)
    private static final Map<Long, Integer> cache = new HashMap<>();

    public static int inner(int r) { return (r >> 4) & 3; }
    public static int mid(int r) { return (r >> 2) & 3; }
    public static int outer(int r) { return r & 3; }
    public static int recipe(int in, int md, int out) { return in * 16 + md * 4 + out; }

    /** Самый светлый пластик — им печатается тело (подложка-отражатель). */
    /**
     * Смешение точками (для непрозрачного пластика): каждая точка картинки — один чистый пластик, ошибка цвета
     * переносится на соседей (Флойд — Стейнберг). Издалека глаз смешивает точки в нужный оттенок. Цвета пластиков —
     * с пластины, если она снята. argb меняется на месте: в нём остаются только цвета 4 пластиков.
     */
    public static void dither(int[] argb, int w, int h, boolean[] has) {
        List<double[]> labs = new ArrayList<>();
        List<double[]> rgbs = new ArrayList<>();
        List<Integer> outs = new ArrayList<>();
        for (int e = 0; e < 4; e++) {
            if (has != null && !has[e]) continue;
            double[] lab = lab(e * 21);                                   // чистый рецепт: все три слоя одним пластиком
            int rgb = rgb(lab);
            labs.add(lab); outs.add(ink[e]);
            rgbs.add(new double[]{rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255});
        }
        if (outs.isEmpty()) return;
        double[][] buf = new double[w * h][3];
        for (int i = 0; i < buf.length; i++) { int c = argb[i]; buf[i][0] = c >> 16 & 255; buf[i][1] = c >> 8 & 255; buf[i][2] = c & 255; }
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
            int i = y * w + x;
            double[] p = buf[i];
            int c = 0xFF000000 | (int) Math.max(0, Math.min(255, p[0])) << 16 | (int) Math.max(0, Math.min(255, p[1])) << 8 | (int) Math.max(0, Math.min(255, p[2]));
            double[] q = Colors.lab(c);
            int bi = 0; double bd = 1e18;
            for (int k = 0; k < labs.size(); k++) {
                double[] l = labs.get(k);
                double d = (q[0] - l[0]) * (q[0] - l[0]) + (q[1] - l[1]) * (q[1] - l[1]) + (q[2] - l[2]) * (q[2] - l[2]);
                if (d < bd) { bd = d; bi = k; }
            }
            double[] r = rgbs.get(bi);
            argb[i] = outs.get(bi) | 0xFF000000;
            for (int ch = 0; ch < 3; ch++) {
                double err = p[ch] - r[ch];
                if (x + 1 < w) buf[i + 1][ch] += err * 7 / 16;
                if (y + 1 < h) {
                    if (x > 0) buf[i + w - 1][ch] += err * 3 / 16;
                    buf[i + w][ch] += err * 5 / 16;
                    if (x + 1 < w) buf[i + w + 1][ch] += err / 16;
                }
            }
        }
    }

    /** Частые цвета катушек: название и цвет (для выбора «что у меня есть»). */
    public static final String[] SPOOL_NAMES = {"белый", "жёлтый", "золотой", "оранжевый", "красный", "розовый", "пурпурный", "фиолетовый",
            "синий", "голубой", "зелёный", "салатовый", "коричневый", "бежевый", "серый", "чёрный"};
    public static final int[] SPOOL_RGB = {0xFFF4F4F0, 0xFFF5D400, 0xFFC9A227, 0xFFF07800, 0xFFD01F25, 0xFFF26DA8, 0xFFD5208A, 0xFF7A3FB0,
            0xFF1E4FB5, 0xFF00A6D6, 0xFF1F9B47, 0xFF8CC63F, 0xFF6B4226, 0xFFD9C3A0, 0xFF8A8D91, 0xFF202020};

    /** Результат подбора: индексы катушек (из списка) и средняя ошибка цвета ΔE. */
    public static final class Pick { public int[] idx; public double de; public int[] rgb; }

    /**
     * Какие 4 катушки лучше всего повторят картинку: перебор всех четвёрок из того, что есть, у каждой — 64 рецепта по
     * расчёту, ошибка = средняя ΔE от пикселя картинки до ближайшего рецепта. Возвращает лучшие (до top штук).
     */
    public static List<Pick> pickInks(int[] px, int[] spools, int top) {
        int n = spools.length;
        java.util.Random rnd = new java.util.Random(1);
        int S = Math.min(1500, px.length);
        double[][] sample = new double[S][];
        for (int i = 0; i < S; i++) {
            int c = px[px.length <= 1500 ? i : rnd.nextInt(px.length)];
            if ((c >>> 24) < 128) c = 0xFFFFFFFF;
            sample[i] = Colors.lab(c | 0xFF000000);
        }
        int[] save = ink.clone();
        List<Pick> all = new ArrayList<>();
        try {
            for (int a = 0; a < n; a++) for (int b = a + 1; b < n; b++) for (int c = b + 1; c < n; c++) for (int d = c + 1; d < n; d++) {
                int[] set = {spools[a], spools[b], spools[c], spools[d]};
                ink = set;
                double[][] pal = new double[N][];
                for (int r = 0; r < N; r++) pal[r] = predict(r);
                double err = 0;
                for (double[] q : sample) {
                    double best = 1e9;
                    for (double[] p : pal) {
                        double dl = q[0] - p[0], da = q[1] - p[1], db = q[2] - p[2];
                        double e2 = dl * dl + da * da + db * db;
                        if (e2 < best) best = e2;
                    }
                    err += Math.sqrt(best);
                }
                Pick pk = new Pick();
                pk.idx = new int[]{a, b, c, d}; pk.rgb = set; pk.de = err / S;
                all.add(pk);
            }
        } finally { ink = save; synchronized (cache) { cache.clear(); } }
        all.sort((x, y) -> Double.compare(x.de, y.de));
        return all.subList(0, Math.min(top, all.size()));
    }

    /** Головка подложки, выбранная человеком (−1 — самая светлая сама). */
    public static int bodyOverride = -1;

    public static int white() {
        if (bodyOverride >= 0 && bodyOverride < 4) return bodyOverride;
        int b = 0;
        for (int e = 1; e < 4; e++) if (Colors.lab(ink[e])[0] > Colors.lab(ink[b])[0]) b = e;
        return b;
    }

    public static String inkKey() {
        StringBuilder s = new StringBuilder();
        for (int c : ink) s.append(String.format(Locale.ROOT, "%06X", c & 0xFFFFFF));
        return s.toString();
    }

    public static boolean calibrated() { return measured != null && measuredInks.equals(inkKey()); }

    public static void setInks(int[] c) {
        if (Arrays.equals(c, ink)) return;
        ink = c.clone();
        synchronized (cache) { cache.clear(); }
    }

    // ------------------------------------------------------------------ модель цвета
    static double lin(int c, int ch) {
        double u = ((c >> (16 - 8 * ch)) & 255) / 255.0;
        return u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4);
    }

    /** Расчёт без калибровки: слои — светофильтры (среднее геометрическое отражений, наружный весит больше). */
    public static double[] predict(int r) {
        double[] w = {0.2, 0.3, 0.5};
        int[] e = {inner(r), mid(r), outer(r)};
        double[] rgb = new double[3];
        for (int ch = 0; ch < 3; ch++) {
            double s = 0;
            for (int k = 0; k < 3; k++) s += w[k] * Math.log(Math.max(0.02, lin(ink[e[k]], ch)));
            rgb[ch] = Math.exp(s);
        }
        return labLin(rgb);
    }

    static double[] labLin(double[] v) {
        double X = (0.4124 * v[0] + 0.3576 * v[1] + 0.1805 * v[2]) / 0.95047, Y = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2],
                Z = (0.0193 * v[0] + 0.1192 * v[1] + 0.9505 * v[2]) / 1.08883;
        double fx = f(X), fy = f(Y), fz = f(Z);
        return new double[]{116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)};
    }

    private static double f(double t) { return t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16.0 / 116; }

    /** Цвет рецепта (Lab): с пластины, если она снята для этих пластиков, иначе расчёт. */
    public static double[] lab(int r) { return calibrated() ? measured[r] : predict(r); }

    /** Lab → экранный цвет. */
    public static int rgb(double[] lab) {
        double fy = (lab[0] + 16) / 116, fx = fy + lab[1] / 500, fz = fy - lab[2] / 200;
        double X = 0.95047 * fi(fx), Y = fi(fy), Z = 1.08883 * fi(fz);
        double[] l = {3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.2040 * Y + 1.0570 * Z};
        int out = 0xFF000000;
        for (int i = 0; i < 3; i++) {
            double u = Math.max(0, Math.min(1, l[i]));
            u = u <= 0.0031308 ? 12.92 * u : 1.055 * Math.pow(u, 1 / 2.4) - 0.055;
            out |= (int) Math.round(u * 255) << (16 - 8 * i);
        }
        return out;
    }

    private static double fi(double t) { return t * t * t > 0.008856 ? t * t * t : (t - 16.0 / 116) / 7.787; }

    /** Разница цветов CIEDE2000 (меньше 2 — глаз не различает). */
    public static double de2000(double[] a, double[] b) {
        double L1 = a[0], a1 = a[1], b1 = a[2], L2 = b[0], a2 = b[1], b2 = b[2];
        double C1 = Math.hypot(a1, b1), C2 = Math.hypot(a2, b2), Cm = (C1 + C2) / 2;
        double G = 0.5 * (1 - Math.sqrt(Math.pow(Cm, 7) / (Math.pow(Cm, 7) + Math.pow(25, 7))));
        double ap1 = (1 + G) * a1, ap2 = (1 + G) * a2;
        double Cp1 = Math.hypot(ap1, b1), Cp2 = Math.hypot(ap2, b2);
        double hp1 = Cp1 == 0 ? 0 : Math.toDegrees(Math.atan2(b1, ap1)), hp2 = Cp2 == 0 ? 0 : Math.toDegrees(Math.atan2(b2, ap2));
        if (hp1 < 0) hp1 += 360;
        if (hp2 < 0) hp2 += 360;
        double dL = L2 - L1, dC = Cp2 - Cp1, dh;
        if (Cp1 * Cp2 == 0) dh = 0;
        else { dh = hp2 - hp1; if (dh > 180) dh -= 360; else if (dh < -180) dh += 360; }
        double dH = 2 * Math.sqrt(Cp1 * Cp2) * Math.sin(Math.toRadians(dh / 2));
        double Lm = (L1 + L2) / 2, Cpm = (Cp1 + Cp2) / 2, hm;
        if (Cp1 * Cp2 == 0) hm = hp1 + hp2;
        else if (Math.abs(hp1 - hp2) <= 180) hm = (hp1 + hp2) / 2;
        else hm = hp1 + hp2 < 360 ? (hp1 + hp2 + 360) / 2 : (hp1 + hp2 - 360) / 2;
        double T = 1 - 0.17 * Math.cos(Math.toRadians(hm - 30)) + 0.24 * Math.cos(Math.toRadians(2 * hm))
                + 0.32 * Math.cos(Math.toRadians(3 * hm + 6)) - 0.20 * Math.cos(Math.toRadians(4 * hm - 63));
        double dTh = 30 * Math.exp(-Math.pow((hm - 275) / 25, 2));
        double Rc = 2 * Math.sqrt(Math.pow(Cpm, 7) / (Math.pow(Cpm, 7) + Math.pow(25, 7)));
        double Sl = 1 + 0.015 * (Lm - 50) * (Lm - 50) / Math.sqrt(20 + (Lm - 50) * (Lm - 50));
        double Sc = 1 + 0.045 * Cpm, Sh = 1 + 0.015 * Cpm * T, Rt = -Math.sin(Math.toRadians(2 * dTh)) * Rc;
        double x = dL / Sl, y = dC / Sc, z = dH / Sh;
        return Math.sqrt(x * x + y * y + z * z + Rt * y * z);
    }

    /** Лучший рецепт под цвет (из головок, где есть пластик). */
    public static int best(int rgb, boolean[] has) {
        for (int e = 0; e < 4; e++) if ((ink[e] | 0xFF000000) == (rgb | 0xFF000000) && (has == null || has[e])) return e * 21;   // точка «чистым» пластиком
        long key = ((long) (rgb & 0xFCFCFC) << 4) | (has == null ? 15 : (has[0] ? 1 : 0) | (has[1] ? 2 : 0) | (has[2] ? 4 : 0) | (has[3] ? 8 : 0));
        synchronized (cache) { Integer c = cache.get(key); if (c != null) return c; }
        double[] t = Colors.lab(rgb);
        int b = -1;
        double bd = 1e18;
        for (int r = 0; r < N; r++) {
            if (has != null && (!has[inner(r)] || !has[mid(r)] || !has[outer(r)])) continue;
            double d = de2000(t, lab(r));
            if (d < bd) { bd = d; b = r; }
        }
        if (b < 0) b = recipe(white(), white(), white());
        synchronized (cache) { cache.put(key, b); }
        return b;
    }

    public static String name(int r) {
        String s = "1234";
        return "" + s.charAt(inner(r)) + s.charAt(mid(r)) + s.charAt(outer(r));
    }

    // ------------------------------------------------------------------ деталь → рецепты
    /** Раскрасить деталь спектром: каждому треугольнику — рецепт под его цвет. Возвращает число разных рецептов. */
    public static int apply(Item it, boolean[] has) {
        int body = white();
        int[][] spec = new int[it.parts.size()][];
        boolean[] used = new boolean[N];
        for (int pi = 0; pi < it.parts.size(); pi++) {
            MeshIO.Mesh m = it.parts.get(pi);
            int n = m.tris();
            int[] src = m.tc;
            if (it.rawTc != null && it.rawTc.length == it.parts.size() && it.rawTc[pi] != null && it.rawTc[pi].length == n) src = it.rawTc[pi];
            int[] sp = new int[n];
            for (int i = 0; i < n; i++) {
                int c = src != null ? src[i] : m.color;
                if ((c >>> 24) == 0) { sp[i] = -1; continue; }           // без цвета — тело (белое)
                sp[i] = best(c | 0xFF000000, has);
                used[sp[i]] = true;
            }
            spec[pi] = sp;
        }
        it.plan = ColorPlan.spectrum(it.parts, ink, body, spec);
        int k = 0;
        for (boolean u : used) if (u) k++;
        return k;
    }

    // ------------------------------------------------------------------ калибровочная пластина
    /** 64 квадрата 10×10 мм (8×8, рецепт k: столбец k%8, ряд k/8) и метка-кубик слева от квадрата №1. */
    public static Item plate() {
        Item it = new Item();
        it.name = "🌈 Пластина спектрума (64 цвета)";
        int[][] spec = new int[N + 2][];
        for (int k = 0; k < N; k++) {
            double x = (k % COLS) * (PATCH + GAP), y = -(k / COLS) * (PATCH + GAP);
            MeshIO.Mesh m = box(x, y, 0, x + PATCH, y + PATCH, PATCH_H);
            m.name = "Рецепт " + name(k);
            it.parts.add(m);
            spec[k] = new int[m.tris()];
            Arrays.fill(spec[k], k);
        }
        MeshIO.Mesh mark = box(-6, 3, 0, -2, 7, PATCH_H);              // метка: «здесь квадрат №1»
        mark.name = "Метка";
        it.parts.add(mark);
        spec[N] = null;
        // общая подложка (как в ТЗ): квадраты не отрываются соплом и не валятся при сменах, снизу — светлый фон
        double w = (COLS - 1) * (PATCH + GAP) + PATCH, h = (N / COLS - 1) * (PATCH + GAP) + PATCH;
        MeshIO.Mesh base = box(-9, -h + PATCH - 3, 0, w + 3, PATCH + 3, BASE_H);
        base.name = "Подложка";
        it.parts.add(base);
        spec[N + 1] = null;
        it.plan = ColorPlan.spectrum(it.parts, ink, white(), spec);
        it.plan.band = THIN;
        return it;
    }

    /**
     * Картина из фото: пластина толщиной thick, пиксель = px мм. Картинка — на НИЖНЕЙ грани (печатается лицом на стол:
     * гладко, как стекло, и все смены цвета — только в первых ~1,2 мм, дальше тело одним пластиком). Зеркалится, чтобы
     * после переворота читалась правильно. argb — строки сверху вниз.
     */
    /** Тонкий слой рецепта (как в ТЗ): один слой 0.12 — сквозь него видно нижние. */
    public static final double THIN = 0.12;

    public static Item picture(int[] argb, int w, int h, double px, double thick, String name) { return picture(argb, w, h, px, thick, name, false); }

    /** faceUp — картинка сверху (тонкие слои рецепта просвечивают на белой подложке); иначе — снизу, лицом на стол. */
    public static Item picture(int[] argb, int w, int h, double px, double thick, String name, boolean faceUp) {
        int W = w + 1, H = h + 1;
        float[] v = new float[W * H * 2 * 3];
        for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
            int k = (j * W + i) * 3, q = (W * H + j * W + i) * 3;
            v[k] = v[q] = (float) (i * px); v[k + 1] = v[q + 1] = (float) (j * px); v[k + 2] = 0; v[q + 2] = (float) thick;
        }
        int nt = w * h * 4 + (w + h) * 4;
        int[] t = new int[nt * 3], tc = new int[nt];
        int ti = 0, T = W * H;
        for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
            int a = j * W + i, b = a + 1, c = a + W + 1, d = a + W;
            int col = faceUp ? argb[(h - 1 - j) * w + i] | 0xFF000000 : argb[(h - 1 - j) * w + (w - 1 - i)] | 0xFF000000;   // снизу — зеркально
            int down = faceUp ? 0 : col, up = faceUp ? col : 0;
            t[ti * 3] = a; t[ti * 3 + 1] = c; t[ti * 3 + 2] = b; tc[ti++] = down;   // низ
            t[ti * 3] = a; t[ti * 3 + 1] = d; t[ti * 3 + 2] = c; tc[ti++] = down;
            t[ti * 3] = T + a; t[ti * 3 + 1] = T + b; t[ti * 3 + 2] = T + c; tc[ti++] = up;  // верх
            t[ti * 3] = T + a; t[ti * 3 + 1] = T + c; t[ti * 3 + 2] = T + d; tc[ti++] = up;
        }
        int[][] edges = new int[(w + h) * 2][];
        int e = 0;
        for (int i = 0; i < w; i++) { edges[e++] = new int[]{i, i + 1}; edges[e++] = new int[]{h * W + i + 1, h * W + i}; }
        for (int j = 0; j < h; j++) { edges[e++] = new int[]{(j + 1) * W, j * W}; edges[e++] = new int[]{j * W + w, (j + 1) * W + w}; }
        for (int[] g : edges) {
            int a = g[0], b = g[1];
            t[ti * 3] = a; t[ti * 3 + 1] = b; t[ti * 3 + 2] = T + b; ti++;
            t[ti * 3] = a; t[ti * 3 + 1] = T + b; t[ti * 3 + 2] = T + a; ti++;
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v; m.t = t; m.tc = tc; m.name = name;
        Item it = new Item();
        it.name = "🖼 " + name;
        it.parts.add(m);
        it.plan = ColorPlan.build(it.parts);
        return it;
    }

    static MeshIO.Mesh box(double x0, double y0, double z0, double x1, double y1, double z1) {
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = new float[]{(float) x0, (float) y0, (float) z0, (float) x1, (float) y0, (float) z0, (float) x1, (float) y1, (float) z0, (float) x0, (float) y1, (float) z0,
                (float) x0, (float) y0, (float) z1, (float) x1, (float) y0, (float) z1, (float) x1, (float) y1, (float) z1, (float) x0, (float) y1, (float) z1};
        m.t = new int[]{0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7};
        return m;
    }

    // ------------------------------------------------------------------ фото пластины → цвета
    /**
     * Считать цвета с фото. px — пиксели (ARGB), c — центры угловых квадратов на фото по порядку: №1 (у метки), №8 (тот же
     * ряд, другой конец), №64, №57 — по 2 числа. Баланс белого — по квадрату «белый-белый-белый». Возвращает Lab 64 рецептов.
     */
    public static double[][] extract(int[] px, int w, int h, float[] c) {
        double[] H = homography(new double[]{0, 0, COLS - 1, 0, COLS - 1, COLS - 1, 0, COLS - 1}, c);
        int[][] med = new int[N][];
        for (int k = 0; k < N; k++) {
            double u = k % COLS, v = k / COLS;
            double[] p = map(H, u, v), q = map(H, u + 1, v), s = map(H, u, v + 1);
            double half = 0.2 * Math.min(Math.hypot(q[0] - p[0], q[1] - p[1]), Math.hypot(s[0] - p[0], s[1] - p[1]));
            med[k] = median(px, w, h, p[0], p[1], Math.max(1, half));
        }
        int wr = recipe(white(), white(), white());
        double[] gain = new double[3];
        for (int ch = 0; ch < 3; ch++) gain[ch] = 245.0 / Math.max(8, med[wr][ch]);
        double[][] out = new double[N][];
        for (int k = 0; k < N; k++) {
            int rgb = 0xFF000000;
            for (int ch = 0; ch < 3; ch++) rgb |= (int) Math.min(255, Math.round(med[k][ch] * gain[ch])) << (16 - 8 * ch);
            out[k] = Colors.lab(rgb);
        }
        return out;
    }

    /** Принять снятые цвета; возвращает среднюю ΔE между расчётом и фото. */
    public static double accept(double[][] lab) {
        double s = 0;
        for (int r = 0; r < N; r++) s += de2000(predict(r), lab[r]);
        measured = lab;
        measuredInks = inkKey();
        fitDe = s / N;
        synchronized (cache) { cache.clear(); }
        return fitDe;
    }

    static int[] median(int[] px, int w, int h, double cx, double cy, double half) {
        int x0 = (int) Math.max(0, cx - half), x1 = (int) Math.min(w - 1, cx + half), y0 = (int) Math.max(0, cy - half), y1 = (int) Math.min(h - 1, cy + half);
        int n = Math.max(1, (x1 - x0 + 1) * (y1 - y0 + 1));
        int[][] ch = new int[3][n];
        int k = 0;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            int p = px[y * w + x];
            ch[0][k] = (p >> 16) & 255; ch[1][k] = (p >> 8) & 255; ch[2][k] = p & 255; k++;
        }
        int[] r = new int[3];
        for (int i = 0; i < 3; i++) { int[] a = Arrays.copyOf(ch[i], Math.max(1, k)); Arrays.sort(a); r[i] = a[a.length / 2]; }
        return r;
    }

    /** Перспектива по 4 точкам: src (сетка) → dst (фото). */
    static double[] homography(double[] s, float[] d) {
        double[][] A = new double[8][9];
        for (int i = 0; i < 4; i++) {
            double x = s[i * 2], y = s[i * 2 + 1], X = d[i * 2], Y = d[i * 2 + 1];
            A[i * 2] = new double[]{x, y, 1, 0, 0, 0, -X * x, -X * y, X};
            A[i * 2 + 1] = new double[]{0, 0, 0, x, y, 1, -Y * x, -Y * y, Y};
        }
        for (int c = 0; c < 8; c++) {
            int p = c;
            for (int r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
            double[] t = A[c]; A[c] = A[p]; A[p] = t;
            if (Math.abs(A[c][c]) < 1e-12) throw new IllegalArgumentException("точки на одной линии");
            for (int r = 0; r < 8; r++) if (r != c) {
                double f = A[r][c] / A[c][c];
                for (int q = c; q < 9; q++) A[r][q] -= f * A[c][q];
            }
        }
        double[] h = new double[9];
        for (int i = 0; i < 8; i++) h[i] = A[i][8] / A[i][i];
        h[8] = 1;
        return h;
    }

    static double[] map(double[] h, double x, double y) {
        double w = h[6] * x + h[7] * y + h[8];
        return new double[]{(h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w};
    }

    // ------------------------------------------------------------------ хранение
    public static String save() {
        StringBuilder s = new StringBuilder();
        s.append(measuredInks).append(';').append(String.format(Locale.ROOT, "%.3f", fitDe));
        if (measured != null) for (double[] l : measured) s.append(String.format(Locale.ROOT, ";%.2f,%.2f,%.2f", l[0], l[1], l[2]));
        return s.toString();
    }

    public static void load(String s) {
        measured = null; measuredInks = ""; fitDe = -1;
        if (s == null || s.isEmpty()) return;
        try {
            String[] p = s.split(";");
            if (p.length != N + 2) return;
            double[][] m = new double[N][3];
            for (int i = 0; i < N; i++) { String[] q = p[i + 2].split(","); for (int j = 0; j < 3; j++) m[i][j] = Double.parseDouble(q[j]); }
            measured = m; measuredInks = p[0]; fitDe = Double.parseDouble(p[1]);
        } catch (Exception ignored) { measured = null; }
        synchronized (cache) { cache.clear(); }
    }

    /** Все 64 рецепта по похожести на цвет (для палитры на экране): [рецепт] по яркости. */
    public static List<Integer> paletteOrder() {
        List<Integer> l = new ArrayList<>();
        for (int r = 0; r < N; r++) l.add(r);
        l.sort((a, b) -> Double.compare(lab(b)[0], lab(a)[0]));
        return l;
    }
}
