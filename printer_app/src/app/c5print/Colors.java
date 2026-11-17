package app.c5print;

/** Цвета по восприятию (CIE Lab) — для покраски по фото и подбора сопел. Без Android. */
public final class Colors {
    private Colors() { }

    public static double[] lab(int c) {
        double[] v = new double[3];
        for (int i = 0; i < 3; i++) {
            double u = ((c >> (16 - 8 * i)) & 255) / 255.0;
            v[i] = u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4);
        }
        double X = (0.4124 * v[0] + 0.3576 * v[1] + 0.1805 * v[2]) / 0.95047, Y = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2],
                Z = (0.0193 * v[0] + 0.1192 * v[1] + 0.9505 * v[2]) / 1.08883;
        double fx = f(X), fy = f(Y), fz = f(Z);
        return new double[]{116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)};
    }

    private static double f(double t) { return t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16.0 / 116; }

    /** Разница цветов (квадрат), яркость с половинным весом: на фото и камере пластик темнее или светлее. */
    public static double dist(int a, int b) {
        double[] x = lab(a), y = lab(b);
        double dl = (x[0] - y[0]) * 0.5, da = x[1] - y[1], db = x[2] - y[2];
        return dl * dl + da * da + db * db;
    }
}
