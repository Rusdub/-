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
    public float layerH = 0.2f, zMin = 1e9f, x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f, zMax;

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
        boolean visible = false, body = false, rel = false;
        double ePos = 0;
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
                if (c0 == 'M' && l.startsWith("M83")) { rel = true; continue; }
                if (c0 == 'M' && l.startsWith("M82")) { rel = false; continue; }
                if (!body) continue;
                if (len == 2 && c0 == 'T' && Character.isDigit(l.charAt(1))) { t = l.charAt(1) - '0'; continue; }
                if (c0 == 'G' && l.startsWith("G92")) { int k = l.indexOf('E'); if (k > 0) { double v = num(l, k + 1, l.length()); if (!Double.isNaN(v)) ePos = v; } continue; }
                if (c0 != 'G' || len < 3 || (l.charAt(1) != '1' && l.charAt(1) != '0') || l.charAt(2) != ' ') continue;
                double nx = x, ny = y, nz = z, eAmt = 0;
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
                        case 'E': { double de = rel ? v : v - ePos; ePos = rel ? ePos + v : v; e = de > 0; eAmt = de; break; }
                        default:
                    }
                    i = j;
                }
                double segLen = Math.hypot(nx - x, ny - y);
                if (e && visible && segLen > 0 && (segLen < 2 || eAmt / segLen > 0.008)) {   // протирка/протяжка с каплей пластика — не деталь
                    if (lastZ >= 0 && nz > lastZ + 1e-3 && nz - lastZ < 1) p.layerH = (float) Math.min(p.layerH == 0.2f ? 9 : p.layerH, nz - lastZ);
                    lastZ = nz;
                    p.x0 = (float) Math.min(p.x0, Math.min(x, nx)); p.x1 = (float) Math.max(p.x1, Math.max(x, nx));
                    p.y0 = (float) Math.min(p.y0, Math.min(y, ny)); p.y1 = (float) Math.max(p.y1, Math.max(y, ny));
                    p.zMax = (float) Math.max(p.zMax, nz);
                    p.zMin = (float) Math.min(p.zMin, nz);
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

    /**
     * «Как в жизни»: каждая нить — выпуклая бусина своей ширины, свет и блик PETG, затенение в щелях, тень на столе.
     * flip — показать деталь так, как её снимут со стола и перевернут (лицо, напечатанное на столе, — вверх, гладкое).
     */
    public int[] renderReal(int[] px, int w, int h, double az, double el, int[] colors, int bg, boolean flip) {
        java.util.Arrays.fill(px, bg);
        if (n == 0) return px;
        final float NONE = -Float.MAX_VALUE;
        float[] zb = new float[w * h];
        java.util.Arrays.fill(zb, NONE);
        byte[] cid = new byte[w * h];
        boolean[] face = new boolean[w * h];
        el = Math.max(8, Math.min(90, el));
        double ca = Math.cos(Math.toRadians(az)), sa = Math.sin(Math.toRadians(az)), ce = Math.cos(Math.toRadians(el)), se = Math.sin(Math.toRadians(el));
        double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        double zTop = zMax, z1 = zMin;
        double rad = Math.max(Math.hypot(x1 - x0, y1 - y0) / 2, 1), H = zMax + layerH;
        double sc = Math.min(w / (2.08 * rad), h / (H * ce + 2 * rad * se + 1) * 0.94);
        double ox = w / 2.0, oy = h / 2.0 + (H * ce) * sc / 2;
        double slope = ce / Math.max(0.12, se) / sc;                     // наклон горизонтальной плоскости к зрителю: мм глубины на пиксель вниз
        double rF = Math.max(1.0, 0.30 * sc), rW = Math.max(0.8, 0.23 * sc);  // первый слой придавлен шире, стенки — 0,4–0,45
        int rr = (int) Math.ceil(rF);
        double bulge = Math.min(0.1, layerH / 2);
        // свет в осях мира (из-за левого плеча зрителя, высоко) → для тени; в осях экрана — для освещения
        double lsx = -0.45, lsy = 0.55, lsz = 0.70, ln0 = Math.sqrt(lsx * lsx + lsy * lsy + lsz * lsz);
        lsx /= ln0; lsy /= ln0; lsz /= ln0;
        // источник света в осях мира: слева от зрителя и чуть за деталью, высоко (тень падает вправо-вперёд)
        double lwx = -0.45 * ca - 0.4 * sa, lwy = -0.45 * sa + 0.4 * ca, lwz = 0.9;
        float[] shadow = new float[w * h];
        double step = 0.7 / sc;                                          // точки вдоль нити — чаще пикселя
        for (int i = 0; i < n; i++) {
            int o = i * 5;
            double ax = seg[o] - cx, ay = seg[o + 1] - cy, bx = seg[o + 2] - cx, by = seg[o + 3] - cy, zr = seg[o + 4];
            boolean isFace = flip && zr <= z1 + 0.02;
            double z = flip ? zTop - zr + layerH / 2 : zr - layerH / 2;
            if (flip) { ax = -ax; bx = -bx; }                            // перевернуть «через бок»: зеркало X + низ наверх
            double len = Math.hypot(bx - ax, by - ay);
            int ns = Math.max(1, (int) Math.ceil(len / step));
            int base = colors[Math.max(0, Math.min(colors.length - 1, tool[i]))];
            byte tc = (byte) Math.max(0, Math.min(colors.length - 1, tool[i]));
            double rad1 = isFace ? rF : rW;
            double r2 = rad1 * rad1;
            for (int k = 0; k <= ns; k++) {
                double f = k / (double) ns, wx = ax + (bx - ax) * f, wy = ay + (by - ay) * f;
                double a1 = ca * wx + sa * wy, a2 = -sa * wx + ca * wy;
                double sx = ox + sc * a1, sy = oy - sc * (a2 * se + z * ce), d = -a2 * ce + z * se;
                int X = (int) Math.round(sx), Y = (int) Math.round(sy);
                for (int dy = -rr; dy <= rr; dy++) {
                    int yy = Y + dy;
                    if (yy < 0 || yy >= h) continue;
                    for (int dx = -rr; dx <= rr; dx++) {
                        int q2 = dx * dx + dy * dy;
                        if (q2 > r2) continue;
                        int xx = X + dx;
                        if (xx < 0 || xx >= w) continue;
                        float D = (float) (d + dy * slope + (isFace ? 0 : bulge * Math.sqrt(1 - q2 / r2)));
                        int q = yy * w + xx;
                        if (D > zb[q]) { zb[q] = D; cid[q] = tc; face[q] = isFace; }
                    }
                }
                // тень: точка, спроецированная по свету на стол (z = 0)
                double t = z / lwz, gx = wx - lwx * t, gy = wy - lwy * t;
                double g1 = ca * gx + sa * gy, g2 = -sa * gx + ca * gy;
                int SX = (int) Math.round(ox + sc * g1), SY = (int) Math.round(oy - sc * (g2 * se));
                if (SX >= 0 && SX < w && SY >= 0 && SY < h) shadow[SY * w + SX] = 1;
            }
        }
        // тень мягкая, затенение щелей — по размытой глубине
        int sr = Math.max(2, (int) (0.6 * sc));
        float[] sh = boxBlur(boxBlur(dilate(shadow, w, h, Math.max(1, (int) (0.3 * sc))), w, h, sr), w, h, sr);
        float[] zf = new float[w * h];
        float zLow = Float.MAX_VALUE;
        for (int q = 0; q < w * h; q++) if (zb[q] != NONE && zb[q] < zLow) zLow = zb[q];
        for (int q = 0; q < w * h; q++) zf[q] = zb[q] != NONE ? zb[q] : zLow - 2;
        int ar = Math.max(2, (int) (0.8 * sc));
        float[] zbl = boxBlur(zf, w, h, ar);
        double hx = lsx, hy = lsy, hz = lsz + 1, hn = Math.sqrt(hx * hx + hy * hy + hz * hz); hx /= hn; hy /= hn; hz /= hn;
        double[] lin = new double[256];
        for (int c = 0; c < 256; c++) lin[c] = Math.pow(c / 255.0, 2.2);
        int bR = (bg >> 16) & 255, bG = (bg >> 8) & 255, bB = bg & 255;
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) {
                int q = y * w + x;
                if (zb[q] == NONE) {
                    double k = 1 - Math.min(0.45, sh[q] * 0.45);
                    px[q] = 0xFF000000 | (int) (bR * k) << 16 | (int) (bG * k) << 8 | (int) (bB * k);
                    continue;
                }
                double gx = grad(zb, w, h, x, y, 1, 0, NONE) * sc, gy = grad(zb, w, h, x, y, 0, 1, NONE) * sc;
                gx = Math.max(-5, Math.min(5, gx)); gy = Math.max(-5, Math.min(5, gy));
                double nx = -gx, ny = gy, nz = 1, nl = Math.sqrt(nx * nx + ny * ny + 1);   // экран: вправо, вверх, к зрителю
                nx /= nl; ny /= nl; nz /= nl;
                double ndl = Math.max(0, nx * lsx + ny * lsy + nz * lsz), ndh = Math.max(0, nx * hx + ny * hy + nz * hz);
                double ao = Math.max(0.55, Math.min(1, 1 - Math.max(0, zbl[q] - zb[q]) * 1.2));
                boolean fc = face[q];
                double spec = fc ? 0.5 * Math.pow(ndh, 90) : 0.22 * Math.pow(ndh, 30);
                int base = colors[cid[q]];
                double kd = (0.28 + 0.85 * ndl) * ao;
                int r = gam(lin[(base >> 16) & 255] * kd + spec), g = gam(lin[(base >> 8) & 255] * kd + spec), b = gam(lin[base & 255] * kd + spec);
                px[q] = 0xFF000000 | r << 16 | g << 8 | b;
            }
        return px;
    }

    static int gam(double v) { return (int) Math.round(255 * Math.pow(Math.max(0, Math.min(1, v)), 1 / 2.2)); }

    /** Наклон глубины по соседям (без перепадов через край детали и обрывы). */
    static double grad(float[] z, int w, int h, int x, int y, int dx, int dy, float none) {
        int xa = Math.max(0, x - dx), ya = Math.max(0, y - dy), xb = Math.min(w - 1, x + dx), yb = Math.min(h - 1, y + dy);
        float c = z[y * w + x], a = z[ya * w + xa], b = z[yb * w + xb];
        boolean okA = a != none && Math.abs(a - c) < 0.35, okB = b != none && Math.abs(b - c) < 0.35;
        if (okA && okB) return (b - a) / ((xb - xa) + (yb - ya));
        if (okA && (xa != x || ya != y)) return c - a;
        if (okB && (xb != x || yb != y)) return b - c;
        return 0;
    }

    static float[] dilate(float[] a, int w, int h, int r) {
        float[] t = new float[w * h], o = new float[w * h];
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (a[y * w + x] > 0) for (int k = Math.max(0, x - r); k <= Math.min(w - 1, x + r); k++) t[y * w + k] = 1;
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (t[y * w + x] > 0) for (int k = Math.max(0, y - r); k <= Math.min(h - 1, y + r); k++) o[k * w + x] = 1;
        return o;
    }

    /** Размытие квадратом (два прохода — почти гаусс), за время, не зависящее от радиуса. */
    static float[] boxBlur(float[] a, int w, int h, int r) {
        float[] t = new float[w * h], o = new float[w * h];
        for (int y = 0; y < h; y++) {
            double s = 0; int row = y * w;
            for (int x = -r; x <= r; x++) s += a[row + Math.max(0, Math.min(w - 1, x))];
            for (int x = 0; x < w; x++) {
                t[row + x] = (float) (s / (2 * r + 1));
                s += a[row + Math.min(w - 1, x + r + 1)] - a[row + Math.max(0, x - r)];
            }
        }
        for (int x = 0; x < w; x++) {
            double s = 0;
            for (int y = -r; y <= r; y++) s += t[Math.max(0, Math.min(h - 1, y)) * w + x];
            for (int y = 0; y < h; y++) {
                o[y * w + x] = (float) (s / (2 * r + 1));
                s += t[Math.min(h - 1, y + r + 1) * w + x] - t[Math.max(0, y - r) * w + x];
            }
        }
        return o;
    }

    /** Лицо печатается на столе: в первом слое два цвета и больше (рисунок) — смотреть его надо перевёрнутым. */
    public boolean faceOnBed() {
        int mask = 0;
        for (int i = 0; i < n; i++) if (seg[i * 5 + 4] <= zMin + 0.02f) mask |= 1 << Math.max(0, Math.min(7, tool[i]));
        return Integer.bitCount(mask) >= 2;
    }
}
