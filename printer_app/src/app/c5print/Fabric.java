package app.c5print;

/**
 * Рисунок на одежду: силуэт картинки (всё, что не фон) — плоская деталь нужной толщины. Фон — по углам картинки
 * или прозрачность PNG. Сетка общая для соседних пикселей — деталь замкнутая. Без Android.
 */
public final class Fabric {
    private Fabric() { }

    /** Толщины ткани для настроек: мм. */
    static final double[] THICK = {0, 0.3, 0.5, 0.8, 1.2};
    static final String[] THICK_NAMES = {"нет", "тонкая 0.3", "футболка 0.5", "толстовка 0.8", "джинса 1.2"};

    /** Какие пиксели — рисунок. argb — строки сверху вниз. */
    public static boolean[] mask(int[] argb, int w, int h) {
        int[] corner = {argb[0], argb[w - 1], argb[(h - 1) * w], argb[h * w - 1]};
        boolean alpha = false;
        for (int c : argb) if ((c >>> 24) < 128) { alpha = true; break; }
        long r = 0, g = 0, b = 0;
        for (int c : corner) { r += c >> 16 & 255; g += c >> 8 & 255; b += c & 255; }
        r /= 4; g /= 4; b /= 4;
        boolean[] m = new boolean[w * h];
        for (int i = 0; i < m.length; i++) {
            int c = argb[i];
            if (alpha) { m[i] = (c >>> 24) >= 128; continue; }
            long dr = (c >> 16 & 255) - r, dg = (c >> 8 & 255) - g, db = (c & 255) - b;
            m[i] = dr * dr + dg * dg + db * db > 60 * 60;
        }
        return m;
    }

    /** Деталь: пиксель px мм, толщина thick мм; картинка читается сверху (печать лицом вверх, на ткани). */
    public static Item item(boolean[] m, int w, int h, double px, double thick, String name) {
        int W = w + 1, H = h + 1, T = W * H;
        float[] v = new float[T * 2 * 3];
        for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
            int k = (j * W + i) * 3, q = (T + j * W + i) * 3;
            v[k] = v[q] = (float) (i * px); v[k + 1] = v[q + 1] = (float) (j * px); v[k + 2] = 0; v[q + 2] = (float) thick;
        }
        IntBuf t = new IntBuf();
        for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
            if (!on(m, w, h, i, j)) continue;
            int a = j * W + i, b = a + 1, c = a + W + 1, d = a + W;
            t.add(a, c, b); t.add(a, d, c);                               // низ
            t.add(T + a, T + b, T + c); t.add(T + a, T + c, T + d);       // верх
            if (!on(m, w, h, i, j - 1)) side(t, a, b, T);                 // перед (y−)
            if (!on(m, w, h, i, j + 1)) side(t, c, d, T);                 // зад (y+)
            if (!on(m, w, h, i - 1, j)) side(t, d, a, T);                 // слева
            if (!on(m, w, h, i + 1, j)) side(t, b, c, T);                 // справа
        }
        if (t.n == 0) throw new IllegalArgumentException("на картинке не нашёлся рисунок (всё как фон)");
        MeshIO.Mesh mesh = new MeshIO.Mesh();
        mesh.v = v; mesh.t = java.util.Arrays.copyOf(t.a, t.n); mesh.name = name;
        Item it = new Item();
        it.name = "👕 " + name;
        it.parts.add(mesh);
        it.plan = ColorPlan.build(it.parts);
        return it;
    }

    // строки картинки сверху вниз, а y детали — снизу вверх
    private static boolean on(boolean[] m, int w, int h, int i, int j) { return i >= 0 && j >= 0 && i < w && j < h && m[(h - 1 - j) * w + i]; }

    private static void side(IntBuf t, int a, int b, int T) { t.add(a, b, T + b); t.add(a, T + b, T + a); }

    private static final class IntBuf {
        int[] a = new int[1 << 12]; int n;
        void add(int x, int y, int z) {
            if (n + 3 > a.length) a = java.util.Arrays.copyOf(a, a.length * 2);
            a[n++] = x; a[n++] = y; a[n++] = z;
        }
    }
}
