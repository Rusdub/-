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
    public static Result paint(List<MeshIO.Mesh> parts, double azDeg, int[] px, int w, int h, int colors) {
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
        int[] pal = kmeans(px, obj, w, h, Math.max(1, Math.min(4, colors)));
        int[] lab = new int[w * h];                      // метка цвета каждого пикселя (-1 — фон)
        for (int i = 0; i < lab.length; i++) lab[i] = obj[i] ? nearest(px[i], pal) : -1;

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
            smooth(m, tl, pal.length, 3);
            m.tc = new int[nt];
            m.color = 0;
            for (int k = 0; k < nt; k++) { m.tc[k] = pal[tl[k]]; res.count[tl[k]]++; }
        }
        return res;
    }

    /** Мелкие пятна — в цвет соседей: каждый треугольник берёт самый частый цвет вокруг своих вершин. */
    static void smooth(MeshIO.Mesh m, int[] tl, int k, int iterations) {
        int nv = m.v.length / 3;
        long[] key = new long[nv];
        for (int i = 0; i < nv; i++) {
            long qx = Math.round(m.v[i * 3] * 1000.0) + (1L << 20), qy = Math.round(m.v[i * 3 + 1] * 1000.0) + (1L << 20), qz = Math.round(m.v[i * 3 + 2] * 1000.0) + (1L << 20);
            key[i] = ((qx & 0x1FFFFF) << 42) | ((qy & 0x1FFFFF) << 21) | (qz & 0x1FFFFF);
        }
        Integer[] ord = new Integer[nv];
        for (int i = 0; i < nv; i++) ord[i] = i;
        Arrays.sort(ord, (a, b) -> Long.compare(key[a], key[b]));
        int[] weld = new int[nv];
        int nw = 0;
        for (int i = 0; i < nv; i++) weld[ord[i]] = i > 0 && key[ord[i]] == key[ord[i - 1]] ? nw - 1 : nw++;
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

    static int nearest(int c, int[] pal) {
        int b = 0, bd = Integer.MAX_VALUE;
        for (int i = 0; i < pal.length; i++) { int d = dist(c, pal[i]); if (d < bd) { bd = d; b = i; } }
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
        c[0] = rgb(sample[n / 2]);
        for (int j = 1; j < k; j++) {                        // самые непохожие — начальные центры
            double bd = -1;
            for (int i = 0; i < n; i += 3) {
                double d = 1e18;
                for (int q = 0; q < j; q++) d = Math.min(d, d2(rgb(sample[i]), c[q]));
                if (d > bd) { bd = d; c[j] = rgb(sample[i]); }
            }
        }
        int[] size = new int[k];
        for (int it = 0; it < 15; it++) {
            double[][] s = new double[k][3];
            Arrays.fill(size, 0);
            for (int i = 0; i < n; i++) {
                double[] x = rgb(sample[i]);
                int b = 0;
                for (int j = 1; j < k; j++) if (d2(x, c[j]) < d2(x, c[b])) b = j;
                s[b][0] += x[0]; s[b][1] += x[1]; s[b][2] += x[2]; size[b]++;
            }
            for (int j = 0; j < k; j++) if (size[j] > 0) c[j] = new double[]{s[j][0] / size[j], s[j][1] / size[j], s[j][2] / size[j]};
        }
        Integer[] ord = new Integer[k];
        for (int j = 0; j < k; j++) ord[j] = j;
        Arrays.sort(ord, (a, b) -> size[b] - size[a]);
        int[] pal = new int[k];
        for (int j = 0; j < k; j++) { double[] x = c[ord[j]]; pal[j] = 0xFF000000 | (int) Math.round(x[0]) << 16 | (int) Math.round(x[1]) << 8 | (int) Math.round(x[2]); }
        return pal;
    }

    static double[] rgb(int c) { return new double[]{(c >> 16) & 255, (c >> 8) & 255, c & 255}; }

    static double d2(double[] a, double[] b) { double r = a[0] - b[0], g = a[1] - b[1], bl = a[2] - b[2]; return r * r + g * g + bl * bl; }
}
