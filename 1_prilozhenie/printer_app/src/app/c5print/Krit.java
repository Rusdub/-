package app.c5print;

/**
 * Критические места печати: нити, под которыми нет опоры (ни в прошлом, ни в позапрошлом слое
 * в пределах ~0,5 мм) — мосты, паутинки потолка, крутые нависания. Без Android — проверяется на ПК.
 * Слои, где таких нитей много, объединяются в зоны: там приложение предлагает снизить скорость.
 */
final class Krit {
    static final float CELL = 0.5f; static final int N = 560; static final float OFF = 10f;   // стол −10…270 мм
    private long[] cur = new long[N * N / 64 + 1], p1 = new long[N * N / 64 + 1], p2 = new long[N * N / 64 + 1];
    final java.util.ArrayList<double[]> lay = new java.util.ArrayList<>();   // по слою: {длина нитей, длина без опоры}
    private int L = -1;

    void layer() {
        flush(); long[] t = p2; p2 = p1; p1 = cur; cur = t; java.util.Arrays.fill(cur, 0);
        L++; lay.add(new double[2]);
    }

    private static int cell(double v) { int c = (int) ((v + OFF) / CELL); return c < 0 ? 0 : c >= N ? N - 1 : c; }
    private static boolean get(long[] a, int i, int j) { int k = i * N + j; return (a[k >> 6] >>> (k & 63) & 1L) != 0; }
    private static void set(long[] a, int i, int j) { int k = i * N + j; a[k >> 6] |= 1L << (k & 63); }
    private boolean held(int i, int j) {
        for (int di = -1; di <= 1; di++) for (int dj = -1; dj <= 1; dj++) {
            int a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= N || b >= N) continue;
            if (get(p1, a, b) || get(p2, a, b)) return true;
        }
        return false;
    }

    static final double RUN = 3.0;   // без опоры подряд дольше 3 мм — мост/паутинка, короткие куски не в счёт
    private double run;
    private void flush() { if (run >= RUN && L >= 0) lay.get(L)[1] += run; run = 0; }
    /** Переезд без пластика — непрерывная нить кончилась. */
    void brk() { flush(); }

    /** Нить слоя: true — она в длинном куске без опоры. Запоминается как опора для следующих слоёв. */
    boolean line(double x0, double y0, double x1, double y1) {
        double len = Math.hypot(x1 - x0, y1 - y0);
        int n = Math.max(1, (int) Math.ceil(len / 0.4));
        double st = len / n; boolean check = L >= 1;                       // 1-й слой лежит на столе
        for (int s = 1; s <= n; s++) {
            double f = s / (double) n; int i = cell(x0 + (x1 - x0) * f), j = cell(y0 + (y1 - y0) * f);
            if (check && !held(i, j)) run += st; else flush();
        }
        for (int s = 0; s <= n; s++) { double f = s / (double) n; set(cur, cell(x0 + (x1 - x0) * f), cell(y0 + (y1 - y0) * f)); }
        if (L >= 0) lay.get(L)[0] += len;
        return run >= RUN;
    }

    /** Бусина/жемчужина: опора для следующих слоёв, сама не проверяется. */
    void dot(double x, double y, double r) {
        int i0 = cell(x - r), i1 = cell(x + r), j0 = cell(y - r), j1 = cell(y + r);
        for (int i = i0; i <= i1; i++) for (int j = j0; j <= j1; j++) set(cur, i, j);
    }

    /** Зоны {первый слой, последний слой} (номера слоёв файла с нуля). */
    int[][] zones() {
        boolean[] c = new boolean[lay.size()];
        // критичный слой: больше 15 мм мостов/паутинки
        for (int i = 1; i < c.length; i++) { double[] a = lay.get(i); c[i] = a[1] > 15; }
        java.util.ArrayList<int[]> z = new java.util.ArrayList<>();
        for (int i = 0; i < c.length; i++) {
            if (!c[i]) continue;
            if (!z.isEmpty() && i - z.get(z.size() - 1)[1] <= 3) z.get(z.size() - 1)[1] = i;   // рядом — одна зона
            else z.add(new int[]{i, i});
        }
        return z.toArray(new int[0][]);
    }
}
