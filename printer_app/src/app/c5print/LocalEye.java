package app.c5print;

/**
 * Свой анализ кадров на телефоне-мосте — без интернета и без ключей.
 * Кадр уменьшается до 96×72 серого; медиана трёх последних кадров убирает бегающую голову.
 * Сетка 12×9 клеток: в каждой — «узорчатость» (сумма перепадов яркости).
 * Пока печать идёт, медленно учим, как выглядит нормальный стол с деталью (растёт медленно).
 *  - «хаос»: резко и сразу во многих клетках выросла узорчатость → путаница нитей / сбитая деталь;
 *  - «замерло»: печать идёт, а картинка 10 мин не меняется вообще → принтер встал;
 *  - «пусто»: деталь была, а потом узор вернулся к пустому столу → деталь сорвало/унесло.
 * Это не нейросеть, а правила по картинке: ложные тревоги возможны при смене света (свет учитывается).
 */
public final class LocalEye {
    public static final int W = 96, H = 72, GX = 12, GY = 9;
    private final int[][] hist = new int[3][];
    private int hn;
    private double[] base;            // норма узорчатости по клеткам (медленно)
    private double[] empty;           // узор пустого стола (до печати)
    private double baseLuma = -1;
    private int learnLeft, chaosRun, emptyRun;
    private long stillSince;
    private int[] prev;
    public String state = "жду печать", last = "";
    public double score;

    /** Серый 96×72 из NV21 (первые w*h байт — яркость). */
    public static int[] gray(byte[] nv21, int w, int h) {
        int[] g = new int[W * H];
        for (int y = 0; y < H; y++) { int sy = y * h / H; for (int x = 0; x < W; x++) g[y * W + x] = nv21[sy * w + x * w / W] & 255; }
        return g;
    }

    static double[] cells(int[] g) {
        double[] c = new double[GX * GY];
        int cw = W / GX, ch = H / GY;
        for (int y = 1; y < H - 1; y++) for (int x = 1; x < W - 1; x++) {
            int v = g[y * W + x];
            int e = Math.abs(v - g[y * W + x + 1]) + Math.abs(v - g[(y + 1) * W + x]);
            c[Math.min(GY - 1, y / ch) * GX + Math.min(GX - 1, x / cw)] += e;
        }
        for (int i = 0; i < c.length; i++) c[i] /= cw * ch;
        return c;
    }

    static double mean(int[] g) { long s = 0; for (int v : g) s += v; return s / (double) g.length; }

    /**
     * Новый кадр (раз в 2–5 с). printing — идёт ли печать. Возвращает событие: "chaos", "stall", "gone" или null.
     */
    public String feed(int[] g, boolean printing, long now) {
        hist[hn++ % 3] = g;
        if (hn < 3) return null;
        int[] m = new int[W * H];
        for (int i = 0; i < m.length; i++) { int a = hist[0][i], b = hist[1][i], c = hist[2][i]; m[i] = Math.max(Math.min(a, b), Math.min(Math.max(a, b), c)); }
        double[] c = cells(m);
        double lum = mean(m);
        // замерло: сравниваем сырые кадры
        double moved = 0;
        if (prev != null) { int d = 0; for (int i = 0; i < g.length; i++) if (Math.abs(g[i] - prev[i]) > 10) d++; moved = d / (double) g.length; }
        prev = g;
        if (!printing) {
            base = null; chaosRun = 0; emptyRun = 0; stillSince = 0; score = 0;
            if (empty == null) empty = c.clone(); else for (int i = 0; i < c.length; i++) empty[i] += (c[i] - empty[i]) * 0.2;
            baseLuma = lum; state = "жду печать";
            return null;
        }
        if (base == null || Math.abs(lum - baseLuma) > 25) {         // начало печати или сменился свет — учимся заново
            base = c.clone(); baseLuma = lum; learnLeft = 10; chaosRun = 0; state = "учусь (печать)";
            return null;
        }
        String ev = null;
        if (learnLeft > 0) { learnLeft--; for (int i = 0; i < c.length; i++) base[i] += (c[i] - base[i]) * 0.3; return null; }
        // хаос: доля клеток, где узор вырос в 1.7 раза и заметно по абсолюту
        int hot = 0;
        for (int i = 0; i < c.length; i++) if (c[i] > base[i] * 1.7 + 3) hot++;
        score = hot / (double) c.length;
        if (score > 0.22) { if (++chaosRun >= 3) { ev = "chaos"; chaosRun = -20; } }
        else { if (chaosRun > 0) chaosRun = 0; else if (chaosRun < 0) chaosRun++; }
        // пусто: деталь была (узор выше пустого стола), а стал как пустой
        if (empty != null) {
            double was = 0, nowD = 0;
            for (int i = 0; i < c.length; i++) { was += Math.abs(base[i] - empty[i]); nowD += Math.abs(c[i] - empty[i]); }
            if (was > c.length * 2.5 && nowD < was * 0.3) { if (++emptyRun == 4) ev = "gone"; } else emptyRun = 0;
        }
        // замерло
        if (moved < 0.002) { if (stillSince == 0) stillSince = now; else if (now - stillSince > 600_000) { ev = ev == null ? "stall" : ev; stillSince = now + 3_600_000; } }
        else stillSince = 0;
        // норма учится медленно (деталь растёт), но не в момент тревоги
        if (score < 0.1) for (int i = 0; i < c.length; i++) base[i] += (c[i] - base[i]) * 0.02;
        baseLuma += (lum - baseLuma) * 0.05;
        state = score > 0.22 ? "⚠ хаос на столе?" : "норма";
        if (ev != null) last = ev;
        return ev;
    }
}
