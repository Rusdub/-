package app.c5print;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

/**
 * «Как будет напечатано»: из готового G-code берутся видимые линии (наружные стенки и верх/низ), каждая — цветом
 * пластика своего сопла, и рисуются в объёме с буфером глубины и полосами слоёв. Без Android: картинка — массив пикселей.
 */
public final class PrintPreview {
    public float[] seg = new float[0];      // x0, y0, x1, y1, z — по 5 чисел на отрезок
    public byte[] tool = new byte[0];
    public int n;
    public float layerH = 0.2f, x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f, zMax;

    /** Число из строки G-code после буквы (без лишних строк и исключений); NaN — нет. */
    static double num(String l, int from, int to) {
        double v = 0, f = 0; boolean neg = false, any = false;
        int i = from;
        if (i < to && (l.charAt(i) == '-' || l.charAt(i) == '+')) { neg = l.charAt(i) == '-'; i++; }
        for (; i < to; i++) {
            char c = l.charAt(i);
            if (c >= '0' && c <= '9') { any = true; if (f == 0) v = v * 10 + (c - '0'); else { v += (c - '0') * f; f /= 10; } }
            else if (c == '.' && f == 0) f = 0.1;
            else break;
        }
        return any ? (neg ? -v : v) : Double.NaN;
    }

    /**
     * Видимые линии файла. Память ограничена: при переполнении остаётся каждая вторая линия (и дальше берётся реже),
     * так что даже файл на сотни мегабайт читается в maxSegments отрезков.
     */
    public static PrintPreview load(File gcode, int maxSegments) throws IOException {
        PrintPreview p = new PrintPreview();
        int cap = Math.max(1000, maxSegments);
        float[] s = new float[cap * 5];
        byte[] tl = new byte[cap];
        int n = 0, step = 1, skip = 0;
        double x = 0, y = 0, z = 0;
        int t = 0;
        boolean visible = false, body = false;
        double lastZ = -1;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(gcode), StandardCharsets.US_ASCII), 1 << 17)) {
            String l;
            while ((l = r.readLine()) != null) {
                int len = l.length();
                if (len == 0) continue;
                char c0 = l.charAt(0);
                if (c0 == ';') {
                    if (!body) { if (l.startsWith(";start_gcode end")) body = true; continue; }
                    if (l.startsWith(";end_gcode")) break;
                    if (l.startsWith(";TYPE:")) {
                        String ty = l.substring(6).trim().toUpperCase(java.util.Locale.ROOT);
                        visible = ty.equals("WALL-OUTER") || ty.equals("SKIN") || ty.startsWith("OUTER WALL") || ty.startsWith("TOP SURFACE") || ty.startsWith("BOTTOM SURFACE");
                    }
                    continue;
                }
                if (!body) continue;
                if (len == 2 && c0 == 'T' && Character.isDigit(l.charAt(1))) { t = l.charAt(1) - '0'; continue; }
                if (c0 != 'G' || len < 3 || (l.charAt(1) != '1' && l.charAt(1) != '0') || l.charAt(2) != ' ') continue;
                double nx = x, ny = y, nz = z;
                boolean e = false;
                int end = l.indexOf(';');
                if (end < 0) end = len;
                for (int i = 3; i < end; i++) {
                    char c = l.charAt(i);
                    if (c == ' ') continue;
                    int j = i + 1;
                    while (j < end && l.charAt(j) != ' ') j++;
                    double v = num(l, i + 1, j);
                    if (!Double.isNaN(v)) switch (c) {
                        case 'X': nx = v; break;
                        case 'Y': ny = v; break;
                        case 'Z': nz = v; break;
                        case 'E': e = v > 0; break;
                        default:
                    }
                    i = j;
                }
                if (e && visible && (nx != x || ny != y)) {
                    if (lastZ >= 0 && nz > lastZ + 1e-3 && nz - lastZ < 1) p.layerH = (float) Math.min(p.layerH == 0.2f ? 9 : p.layerH, nz - lastZ);
                    lastZ = nz;
                    p.x0 = (float) Math.min(p.x0, Math.min(x, nx)); p.x1 = (float) Math.max(p.x1, Math.max(x, nx));
                    p.y0 = (float) Math.min(p.y0, Math.min(y, ny)); p.y1 = (float) Math.max(p.y1, Math.max(y, ny));
                    p.zMax = (float) Math.max(p.zMax, nz);
                    if (++skip >= step) {
                        skip = 0;
                        if (n == cap) {                                             // полный — оставить каждую вторую
                            for (int k = 0; k < cap / 2; k++) { System.arraycopy(s, k * 2 * 5, s, k * 5, 5); tl[k] = tl[k * 2]; }
                            n = cap / 2;
                            step *= 2;
                        }
                        int o = n * 5;
                        s[o] = (float) x; s[o + 1] = (float) y; s[o + 2] = (float) nx; s[o + 3] = (float) ny; s[o + 4] = (float) nz;
                        tl[n++] = (byte) t;
                    }
                }
                x = nx; y = ny; z = nz;
            }
        }
        p.n = n;
        p.seg = java.util.Arrays.copyOf(s, n * 5);
        p.tool = java.util.Arrays.copyOf(tl, n);
        if (p.layerH > 1) p.layerH = 0.2f;
        return p;
    }

    /**
     * Нарисовать в px (w×h, ARGB): вид с поворотом az и наклоном el (как в «Объёме»), colors — цвет пластика каждого сопла.
     * Возвращает px.
     */
    public int[] render(int[] px, int w, int h, double az, double el, int[] colors, int bg) { return render(px, w, h, az, el, colors, bg, 1); }

    /** stride > 1 — каждая stride-я линия (быстро, пока вид крутят пальцем). */
    public int[] render(int[] px, int w, int h, double az, double el, int[] colors, int bg, int stride) {
        java.util.Arrays.fill(px, bg);
        float[] zb = new float[w * h];
        java.util.Arrays.fill(zb, -Float.MAX_VALUE);
        if (n == 0) return px;
        double ca = Math.cos(Math.toRadians(az)), sa = Math.sin(Math.toRadians(az)), ce = Math.cos(Math.toRadians(el)), se = Math.sin(Math.toRadians(el));
        double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        double rad = Math.max(Math.hypot(x1 - x0, y1 - y0) / 2, 1), sc = Math.min(w / (2.2 * rad), h / (zMax * ce + 2 * rad * se + 1) * 0.9);
        double ox = w / 2.0, oy = h / 2.0 + (zMax * ce) * sc / 2;
        // свет — сверху слева от зрителя; толщина линии на экране — с ширину линии печати
        double lx = -0.45, ly = 0.65, lz = 0.62;
        int thick = Math.max(2, (int) Math.ceil(0.5 * sc));
        int thickD = stride > 1 ? Math.max(thick, (int) Math.ceil(thick * 1.4)) : thick;
        for (int i = 0; i < n; i += Math.max(1, stride)) {
            int o = i * 5;
            double ax = seg[o] - cx, ay = seg[o + 1] - cy, bx = seg[o + 2] - cx, by = seg[o + 3] - cy, z = seg[o + 4];
            double a1 = ca * ax + sa * ay, a2 = -sa * ax + ca * ay, b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
            double sxa = ox + sc * a1, sya = oy - sc * (a2 * se + z * ce), da = -a2 * ce + z * se;
            double sxb = ox + sc * b1, syb = oy - sc * (b2 * se + z * ce), db = -b2 * ce + z * se;
            // нормаль стенки: поперёк линии в плоскости слоя; знак — к зрителю
            double dx = b1 - a1, dy = b2 - a2, ln = Math.hypot(dx, dy);
            double nr = ln > 0 ? dy / ln : 0, nf = ln > 0 ? -dx / ln : 0;            // в осях экрана: вправо, «вглубь»
            double toward = -nf * ce, up = nf * se;
            if (toward < 0) { nr = -nr; toward = -toward; up = -up; }
            double lam = Math.abs(nr * lx + up * ly + toward * lz);
            int layer = (int) Math.round(z / layerH);
            double ridge = (layer & 1) == 0 ? 1.0 : 0.88;                          // полосы слоёв
            int base = colors[Math.max(0, Math.min(colors.length - 1, tool[i]))];
            double shade = (0.35 + 0.65 * lam) * ridge;
            int col = 0xFF000000 | (int) Math.min(255, ((base >> 16) & 255) * shade + 12) << 16 | (int) Math.min(255, ((base >> 8) & 255) * shade + 12) << 8 | (int) Math.min(255, (base & 255) * shade + 12);
            int steps = (int) Math.max(1, Math.max(Math.abs(sxb - sxa), Math.abs(syb - sya)));
            for (int k = 0; k <= steps; k++) {
                double f = k / (double) steps;
                int X = (int) Math.round(sxa + (sxb - sxa) * f), Y = (int) Math.round(sya + (syb - sya) * f);
                float D = (float) (da + (db - da) * f);
                for (int ty = 0; ty < thickD; ty++) {                             // квадратик шириной в линию — без щелей между линиями
                    int yy = Y + ty - thickD / 2;
                    if (yy < 0 || yy >= h) continue;
                    for (int tx = 0; tx < thickD; tx++) {
                        int xx = X + tx - thickD / 2;
                        if (xx < 0 || xx >= w) continue;
                        int q = yy * w + xx;
                        if (D > zb[q]) { zb[q] = D; px[q] = col; }
                    }
                }
            }
        }
        return px;
    }
}
