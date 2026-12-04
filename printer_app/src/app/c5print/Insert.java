package app.c5print;

import java.util.Locale;

/**
 * Закладная — утяжелитель или магнит внутри детали. В детали вырезается гнездо (с зазором), а в файл печати перед слоем,
 * который закрывает гнездо, вставляется остановка: стол опускается, голова уезжает назад, принтер ждёт (по умолчанию 3 мин),
 * вы кладёте закладную — и печать сама продолжается, закрывая её сверху. Координаты — в осях детали (от центра, низ на 0,
 * с масштабом), поэтому гнездо поворачивается и двигается вместе с деталью. Без Android.
 */
public final class Insert {
    public static final int MAGNET = 0, WEIGHT = 1;
    public static final int CYL = 0, BOX = 1, BALL = 2, HEX = 3;
    public int kind = MAGNET, shape = CYL;
    public double d = 6, h = 3, w = 10, l = 10;       // цилиндр/шарик: d; брусок: w×l; шестигранник: d — «под ключ»; высота h
    public double x, y, z = 1.2;                       // центр по X/Y и низ гнезда, мм (в осях детали)
    public double clear = 0.15, top = 0.2;             // зазор по кругу и над закладной

    public Insert copy() {
        Insert c = new Insert();
        c.kind = kind; c.shape = shape; c.d = d; c.h = h; c.w = w; c.l = l; c.x = x; c.y = y; c.z = z; c.clear = clear; c.top = top;
        return c;
    }

    /** Высота самой закладной. */
    public double height() { return shape == BALL ? d : h; }

    /** Верх гнезда: начиная с этого места закладная должна лежать внутри. */
    public double pocketTop() { return z + height() + top; }

    /** Полуразмеры гнезда в плане (для проверки, что оно внутри детали). */
    public double[] halfSize() {
        switch (shape) {
            case BOX: return new double[]{w / 2 + clear, l / 2 + clear};
            case HEX: { double r = d / Math.sqrt(3) + clear; return new double[]{r, r}; }
            default: return new double[]{d / 2 + clear, d / 2 + clear};
        }
    }

    public String label() {
        String n = kind == MAGNET ? "магнит" : "груз";
        switch (shape) {
            case BOX: return String.format(Locale.ROOT, "%s %s×%s×%s", n, f(w), f(l), f(h));
            case BALL: return String.format(Locale.ROOT, "%s шарик Ø%s", n, f(d));
            case HEX: return String.format(Locale.ROOT, "гайка %s (под ключ %s, h %s)", nut(d), f(d), f(h));
            default: return String.format(Locale.ROOT, "%s Ø%s×%s", n, f(d), f(h));
        }
    }

    private static String nut(double s) { return s <= 8 ? "M5" : s <= 10 ? "M6" : s <= 13 ? "M8" : s <= 17 ? "M10" : "M12"; }

    private static String f(double v) { return v == Math.rint(v) ? String.valueOf((long) v) : String.format(Locale.ROOT, "%.1f", v); }

    /** Контур гнезда в плане (против часовой). */
    public double[][] outline() {
        double[] hs = halfSize();
        if (shape == BOX) return new double[][]{{x - hs[0], y - hs[1]}, {x + hs[0], y - hs[1]}, {x + hs[0], y + hs[1]}, {x - hs[0], y + hs[1]}};
        int n = shape == HEX ? 6 : 48;
        double r = hs[0];
        double[][] p = new double[n][];
        for (int i = 0; i < n; i++) { double a = 2 * Math.PI * i / n; p[i] = new double[]{x + r * Math.cos(a), y + r * Math.sin(a)}; }
        return p;
    }

    /** Гнездо — прямая призма от z до верха гнезда (шарик тоже кладётся в цилиндр). */
    public MeshIO.Mesh pocket() { return prism(outline(), z, pocketTop()); }

    static MeshIO.Mesh prism(double[][] poly, double z0, double z1) {
        int n = poly.length;
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.name = "закладная";
        m.v = new float[(2 * n + 2) * 3];
        for (int i = 0; i < n; i++) {
            m.v[i * 3] = (float) poly[i][0]; m.v[i * 3 + 1] = (float) poly[i][1]; m.v[i * 3 + 2] = (float) z0;
            m.v[(n + i) * 3] = (float) poly[i][0]; m.v[(n + i) * 3 + 1] = (float) poly[i][1]; m.v[(n + i) * 3 + 2] = (float) z1;
        }
        double cx = 0, cy = 0;
        for (double[] p : poly) { cx += p[0] / n; cy += p[1] / n; }
        int cb = 2 * n, ct = 2 * n + 1;
        m.v[cb * 3] = (float) cx; m.v[cb * 3 + 1] = (float) cy; m.v[cb * 3 + 2] = (float) z0;
        m.v[ct * 3] = (float) cx; m.v[ct * 3 + 1] = (float) cy; m.v[ct * 3 + 2] = (float) z1;
        m.t = new int[n * 12];
        int k = 0;
        for (int i = 0; i < n; i++) {
            int j = (i + 1) % n;
            m.t[k++] = cb; m.t[k++] = j; m.t[k++] = i;                       // дно — нормаль вниз
            m.t[k++] = ct; m.t[k++] = n + i; m.t[k++] = n + j;               // верх — вверх
            m.t[k++] = i; m.t[k++] = j; m.t[k++] = n + j;                    // бока — наружу
            m.t[k++] = i; m.t[k++] = n + j; m.t[k++] = n + i;
        }
        return m;
    }

    /** Готовые размеры: подпись, вид, форма, d (или w), h, l. */
    public static final Object[][] PRESETS = {
            {"Ø5×2", MAGNET, CYL, 5.0, 2.0, 0.0}, {"Ø6×2", MAGNET, CYL, 6.0, 2.0, 0.0}, {"Ø6×3", MAGNET, CYL, 6.0, 3.0, 0.0},
            {"Ø8×3", MAGNET, CYL, 8.0, 3.0, 0.0}, {"Ø10×2", MAGNET, CYL, 10.0, 2.0, 0.0}, {"Ø10×3", MAGNET, CYL, 10.0, 3.0, 0.0},
            {"Ø12×3", MAGNET, CYL, 12.0, 3.0, 0.0}, {"Ø15×3", MAGNET, CYL, 15.0, 3.0, 0.0}, {"Ø20×3", MAGNET, CYL, 20.0, 3.0, 0.0},
            {"10×5×2", MAGNET, BOX, 10.0, 2.0, 5.0}, {"20×10×3", MAGNET, BOX, 20.0, 3.0, 10.0},
            {"шарик Ø6", WEIGHT, BALL, 6.0, 6.0, 0.0}, {"шарик Ø8", WEIGHT, BALL, 8.0, 8.0, 0.0}, {"шарик Ø10", WEIGHT, BALL, 10.0, 10.0, 0.0},
            {"шарик Ø12", WEIGHT, BALL, 12.0, 12.0, 0.0}, {"монета Ø24×2", WEIGHT, CYL, 24.0, 2.0, 0.0},
            {"гайка M6", WEIGHT, HEX, 10.0, 5.0, 0.0}, {"гайка M8", WEIGHT, HEX, 13.0, 6.5, 0.0}, {"гайка M10", WEIGHT, HEX, 17.0, 8.0, 0.0},
            {"пластина 30×20×5", WEIGHT, BOX, 30.0, 5.0, 20.0},
    };

    public static Insert preset(int i) {
        Object[] p = PRESETS[i];
        Insert s = new Insert();
        s.kind = (int) p[1]; s.shape = (int) p[2];
        if (s.shape == BOX) { s.w = (double) p[3]; s.h = (double) p[4]; s.l = (double) p[5]; }
        else { s.d = (double) p[3]; s.h = (double) p[4]; }
        s.clear = s.kind == MAGNET ? 0.12 : 0.2;
        return s;
    }

    /** Остановка для закладных в файле печати: высота верха гнезда (мм от стола), что положить, сколько ждать. */
    public static final class Pause {
        public double zTop; public String what; public int seconds;
        public Pause(double z, String what, int sec) { zTop = z; this.what = what; seconds = sec; }
    }

    /** Кусок G-кода остановки: втянуть, стол вниз на 10 мм, голову назад по центру, ждать, вернуться на место. */
    static String pauseGcode(String what, int seconds, double x, double y, double z) {
        return String.format(Locale.ROOT, ";INSERT_PAUSE_START\n; ЗАКЛАДНАЯ: %s — положите в гнёзда, печать продолжится сама через %d с\n"
                + "M400\nG1 E-1.5 F1800\nG91\nG1 Z10 F900\nG90\nG1 X128 Y250 F9000\nM400\nG4 S%d\n"
                + "G1 X%.3f Y%.3f F9000\nG1 Z%.3f F900\nG1 E1.5 F1800\n;INSERT_PAUSE_END\n", what.replace('\n', ' '), seconds, seconds, x, y, z);
    }
}
