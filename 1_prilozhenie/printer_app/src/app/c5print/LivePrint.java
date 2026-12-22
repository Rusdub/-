package app.c5print;

import android.app.Activity;
import android.app.Dialog;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.MotionEvent;
import android.view.View;
import android.view.Window;
import android.widget.FrameLayout;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * «Печать вживую»: объём строится из G-code, который сейчас печатается (все нити, бусины, жемчуг — как в файле).
 * Напечатанное — цветом пластика своего сопла, что ещё впереди — серым призраком, на текущем месте — сопло.
 * Слой берётся с принтера, место внутри слоя — по времени слоя из файла (;TIME_ELAPSED), с поправкой на реальную скорость.
 */
public final class LivePrint {
    static LivePrint cur;

    // ---------- данные файла ----------
    float[] seg = new float[0];     // x0 y0 x1 y1 z r — по 6 чисел (r > 0 — бусина/жемчужина радиусом r, иначе нить)
    byte[] tool = new byte[0];
    int[] lay = new int[0];         // слой каждого отрезка
    int n, nL;
    int[] layStart = new int[0];    // первый отрезок слоя
    double[] layT = new double[0];  // время начала слоя по файлу, с
    double totalT;
    long[] rawStart = new long[0]; long[][] ev = new long[0][]; int t0;
    String[] names = {"", "", "", ""}; int[] slotNo = {1, 2, 3, 4};
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f, zMax;
    byte[] crit = new byte[0];      // 1 — нить в длинном куске без опоры (мост, паутинка) — красным
    int[][] zones = new int[0][];   // критичные участки {первый слой, последний} (Krit)

    static LivePrint load(File f, int cap) throws Exception {
        LivePrint p = new LivePrint();
        float[] s = new float[cap * 6]; byte[] tl = new byte[cap]; int[] ly = new int[cap]; byte[] cr = new byte[cap];
        Krit kr = new Krit();
        int n = 0, step = 1, skip = 0, L = -1, t = 0, t0 = -1; long raw = 0;
        java.util.ArrayList<long[]> ev = new java.util.ArrayList<>();   // смены сопла: {номер нити в файле, сопло}
        java.util.ArrayList<Long> lr = new java.util.ArrayList<>();
        double x = 0, y = 0, z = 0, ePos = 0; boolean rel = false;
        java.util.ArrayList<Double> lt = new java.util.ArrayList<>();
        double lastT = 0; boolean wantT = false;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.US_ASCII), 1 << 17)) {
            String l;
            while ((l = r.readLine()) != null) {
                int len = l.length();
                if (len == 0) continue;
                char c0 = l.charAt(0);
                if (c0 == ';') {
                    if (l.startsWith(";LAYER:")) { L++; lt.add(lastT); lr.add(raw); wantT = true; kr.layer(); }
                    else if (l.startsWith(";TIME_ELAPSED:")) {
                        double v = PrintPreview.num(l, 14, len);
                        if (!Double.isNaN(v)) { lastT = v; if (wantT && L >= 0) { lt.set(L, v); wantT = false; } }
                    }
                    continue;
                }
                if (c0 == 'M' && l.startsWith("M83")) { rel = true; continue; }
                if (c0 == 'M' && l.startsWith("M82")) { rel = false; continue; }
                if (len == 2 && c0 == 'T' && Character.isDigit(l.charAt(1))) { t = l.charAt(1) - '0'; if (L < 0) t0 = t; else ev.add(new long[]{raw, t}); continue; }
                if (c0 == 'G' && l.startsWith("G92")) { int k = l.indexOf('E'); if (k > 0) { double v = PrintPreview.num(l, k + 1, len); if (!Double.isNaN(v)) ePos = v; } continue; }
                if (c0 != 'G' || len < 3 || (l.charAt(1) != '1' && l.charAt(1) != '0') || l.charAt(2) != ' ') continue;
                double nx = x, ny = y, nz = z, de = 0; boolean hx = false, hz = false;
                int end = l.indexOf(';'); if (end < 0) end = len;
                for (int i = 3; i < end; i++) {
                    char c = l.charAt(i);
                    if (c == ' ') continue;
                    int j = i + 1; while (j < end && l.charAt(j) != ' ') j++;
                    double v = PrintPreview.num(l, i + 1, j);
                    if (!Double.isNaN(v)) switch (c) {
                        case 'X': nx = v; hx = true; break;
                        case 'Y': ny = v; hx = true; break;
                        case 'Z': nz = v; hz = true; break;
                        case 'E': de = rel ? v : v - ePos; ePos = rel ? ePos + v : v; break;
                        default:
                    }
                    i = j;
                }
                if (L >= 0 && de > 0 && l.charAt(1) == '1') {
                    double sl = Math.hypot(nx - x, ny - y);
                    float rad = 0;
                    if (!hx && !hz && de > 0.3 && l.contains(" F200")) rad = 1.5f;                         // бусина: выдавливание на месте
                    else if (!hx && hz && de > 3 && l.charAt(3) == 'Z') rad = 2.5f;                        // жемчужина: растёт с подъёмом сопла
                    boolean line = hx && sl > 0 && (sl < 2 || de / sl > 0.008);     // протирка — не деталь
                    boolean cri = false;
                    if (rad > 0) kr.dot(x, y, rad); else if (line) cri = kr.line(x, y, nx, ny);
                    if (rad > 0 || line) {
                        raw++;
                        if (++skip >= step) {
                            skip = 0;
                            if (n == cap) {
                                for (int k = 0; k < cap / 2; k++) { System.arraycopy(s, k * 12, s, k * 6, 6); tl[k] = tl[k * 2]; ly[k] = ly[k * 2]; cr[k] = (byte) (cr[k * 2] | cr[k * 2 + 1]); }
                                n = cap / 2; step *= 2;
                            }
                            int o = n * 6;
                            float zz = (float) (rad > 0 && hz ? z : nz);
                            s[o] = (float) x; s[o + 1] = (float) y; s[o + 2] = (float) (rad > 0 ? x : nx); s[o + 3] = (float) (rad > 0 ? y : ny);
                            s[o + 4] = zz; s[o + 5] = rad; tl[n] = (byte) t; ly[n] = L; cr[n] = (byte) (cri ? 1 : 0); n++;
                            p.x0 = (float) Math.min(p.x0, Math.min(x, nx)); p.x1 = (float) Math.max(p.x1, Math.max(x, nx));
                            p.y0 = (float) Math.min(p.y0, Math.min(y, ny)); p.y1 = (float) Math.max(p.y1, Math.max(y, ny));
                            p.zMax = Math.max(p.zMax, zz + rad);
                        }
                    }
                } else if (hx) kr.brk();                                    // переезд — нить прервалась
                x = nx; y = ny; z = nz;
            }
        }
        p.n = n; p.seg = java.util.Arrays.copyOf(s, n * 6); p.tool = java.util.Arrays.copyOf(tl, n); p.lay = java.util.Arrays.copyOf(ly, n); p.crit = java.util.Arrays.copyOf(cr, n); p.zones = kr.zones();
        p.nL = Math.max(1, L + 1);
        p.layStart = new int[p.nL + 1];
        int k = 0;
        for (int i = 0; i <= p.nL; i++) { while (k < n && p.lay[k] < i) k++; p.layStart[i] = k; }
        p.layT = new double[p.nL + 1];
        for (int i = 0; i < p.nL; i++) p.layT[i] = i < lt.size() ? lt.get(i) : 0;
        p.totalT = Math.max(lastT, p.layT[p.nL - 1] + 1);
        p.layT[p.nL] = p.totalT;
        p.rawStart = new long[p.nL + 1];
        for (int i = 0; i < p.nL; i++) p.rawStart[i] = i < lr.size() ? lr.get(i) : raw;
        p.rawStart[p.nL] = raw;
        p.t0 = t0 >= 0 ? t0 : (ev.isEmpty() ? 0 : (int) ev.get(0)[1]);
        p.ev = ev.toArray(new long[0][]);
        for (int i = 1; i <= p.nL; i++) if (p.layT[i] < p.layT[i - 1]) p.layT[i] = p.layT[i - 1];
        return p;
    }

    // ---------- отрисовка ----------
    static final int GHOST = 0xFF2C5F78;

    // постоянный кадр: при движении печати дорисовываются только новые нити (z-буфер сохраняется)
    int W, H, drawn, stride = 1; int[] px, hi, pd, pg; float[] zb, zd, zg; double ca, sa, ce, se, cx, cy, sc, ox, oy; int thick; int bg = 0xFF050B14;
    static final double LX = -0.45, LY = 0.65, LZ = 0.62;

    void setup(int w, int h, double az, double el) {
        if (px == null || px.length != w * h) { px = new int[w * h]; hi = new int[w * h]; pd = new int[w * h]; pg = new int[w * h]; zb = new float[w * h]; zd = new float[w * h]; zg = new float[w * h]; }
        W = w; H = h;
        ca = Math.cos(Math.toRadians(az)); sa = Math.sin(Math.toRadians(az)); ce = Math.cos(Math.toRadians(el)); se = Math.sin(Math.toRadians(el));
        cx = (x0 + x1) / 2; cy = (y0 + y1) / 2;
        double rad = Math.max(Math.hypot(x1 - x0, y1 - y0) / 2, 1);
        sc = Math.min(w / (2.2 * rad), h / (zMax * ce + 2 * rad * se + 1) * 0.86);
        sc *= zoom;
        ox = w / 2.0 + panX; oy = h / 2.0 + (zMax * ce) * sc / 2 + panY;
        thick = Math.max(2, (int) Math.ceil(0.5 * sc)) + (stride > 1 ? 1 : 0);
    }

    /** Весь кадр заново: напечатанное до done — цветом, остальное — призраком. */
    void full(int done) {
        java.util.Arrays.fill(px, bg); java.util.Arrays.fill(hi, 0); java.util.Arrays.fill(zb, -Float.MAX_VALUE);
        java.util.Arrays.fill(pd, 0); java.util.Arrays.fill(pg, 0); java.util.Arrays.fill(zd, -Float.MAX_VALUE); java.util.Arrays.fill(zg, -Float.MAX_VALUE);
        bed();
        if (bgBuf == null || bgBuf.length != px.length) bgBuf = new int[px.length];
        System.arraycopy(px, 0, bgBuf, 0, px.length);                        // стол
        for (int i = 0; i < n; i += Math.max(1, stride)) drawSeg(i, i < done);
        compose(); drawn = done; noz(done);
    }

    /** Печать продвинулась — дорисовать только новое. */
    boolean advance(int done) {
        if (done == drawn) return false;
        if (done < drawn) { full(done); return true; }
        for (int i = drawn; i < Math.min(done, n); i++) drawSeg(i, true);
        compose(); drawn = done; noz(done); return true;
    }

    int[] bgBuf;
    /** Сборка кадра: напечатанное всегда видно; не напечатанное поверх него — лишь лёгкой дымкой. */
    void compose() {
        for (int q = 0; q < px.length; q++) {
            int d = pd[q], g = pg[q];
            if (d != 0) px[q] = g != 0 && zg[q] > zd[q] + 0.2f ? mix(d, g, 0.22) : d;
            else px[q] = g != 0 ? g : bgBuf[q];
        }
    }
    static int mix(int a, int b, double t) {
        int r = (int) (((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t), g = (int) (((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t), bl = (int) ((a & 255) * (1 - t) + (b & 255) * t);
        return 0xFF000000 | r << 16 | g << 8 | bl;
    }

    /** Стол — сетка, как в нарезке. */
    void bed() {
        double gx0 = x0 - 10, gx1 = x1 + 10, gy0 = y0 - 10, gy1 = y1 + 10;
        int c = 0xFF12455C;
        for (double g = Math.floor(gx0 / 10) * 10; g <= gx1; g += 10) line3(g, gy0, g, gy1, c);
        for (double g = Math.floor(gy0 / 10) * 10; g <= gy1; g += 10) line3(gx0, g, gx1, g, c);
    }
    void line3(double ax, double ay, double bx, double by, int c) {
        ax -= cx; ay -= cy; bx -= cx; by -= cy;
        double a1 = ca * ax + sa * ay, a2 = -sa * ax + ca * ay, b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
        double sxa = ox + sc * a1, sya = oy - sc * (a2 * se), sxb = ox + sc * b1, syb = oy - sc * (b2 * se);
        int steps = (int) Math.max(1, Math.max(Math.abs(sxb - sxa), Math.abs(syb - sya)));
        for (int k = 0; k <= steps; k++) {
            int X = (int) Math.round(sxa + (sxb - sxa) * k / steps), Y = (int) Math.round(sya + (syb - sya) * k / steps);
            if (X >= 0 && Y >= 0 && X < W && Y < H) px[Y * W + X] = c;
        }
    }

    void drawSeg(int i, boolean isDone) {
        int w = W, h = H;
        int o = i * 6;
        int base = isDone ? HoloView.lift(colors[Math.max(0, Math.min(colors.length - 1, tool[i]))]) : GHOST;
        if (i < crit.length && crit[i] != 0) base = isDone ? mix(base, 0xFFFF2A2A, 0.6) : 0xFFC03028;   // критичное место — красным
        float bias = isDone ? 0.05f : 0f;                                   // напечатанное ложится поверх своего призрака
        int[] P = isDone ? pd : pg; float[] Z = isDone ? zd : zg;
        double ax = seg[o] - cx, ay = seg[o + 1] - cy, bx = seg[o + 2] - cx, by = seg[o + 3] - cy, z = seg[o + 4], r = seg[o + 5];
        double a1 = ca * ax + sa * ay, a2 = -sa * ax + ca * ay;
        double sxa = ox + sc * a1, sya = oy - sc * (a2 * se + z * ce), da = -a2 * ce + z * se;
        if (r > 0) {                                                        // бусина — шарик с бликом
            int R = Math.max(2, (int) Math.round(r * sc));
            for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) {
                int q2 = dx * dx + dy * dy; if (q2 > R * R) continue;
                int xx = (int) sxa + dx, yy = (int) sya + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
                double nz = Math.sqrt(1 - q2 / (double) (R * R)), nxx = dx / (double) R, nyy = -dy / (double) R;
                float D = (float) (da + nz * r) + bias;
                int q = yy * w + xx;
                if (D > Z[q]) {
                    Z[q] = D;
                    double lam = Math.max(0, nxx * LX + nyy * LY + nz * LZ), sp = Math.pow(Math.max(0, nxx * -0.3 + nyy * 0.45 + nz * 0.84), 24) * (isDone ? 0.8 : 0.3);
                    P[q] = shade(base, 0.35 + 0.65 * lam, sp); if (isDone) hi[q] = glowOf(base);
                }
            }
            return;
        }
        double b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
        double sxb = ox + sc * b1, syb = oy - sc * (b2 * se + z * ce), db = -b2 * ce + z * se;
        double dx = b1 - a1, dy = b2 - a2, ln = Math.hypot(dx, dy);
        double nr = ln > 0 ? dy / ln : 0, nf = ln > 0 ? -dx / ln : 0;
        double toward = -nf * ce, up = nf * se;
        if (toward < 0) { nr = -nr; toward = -toward; up = -up; }
        double lam = Math.abs(nr * LX + up * LY + toward * LZ);
        int col = shade(base, (0.35 + 0.65 * lam) * ((lay[i] & 1) == 0 ? 1.0 : 0.9), 0);
        int hl = isDone ? glowOf(base) : 0;
        int steps = (int) Math.max(1, Math.max(Math.abs(sxb - sxa), Math.abs(syb - sya)));
        for (int k = 0; k <= steps; k++) {
            double f = k / (double) steps;
            int X = (int) Math.round(sxa + (sxb - sxa) * f), Y = (int) Math.round(sya + (syb - sya) * f);
            float D = (float) (da + (db - da) * f) + bias;
            for (int ty = 0; ty < thick; ty++) {
                int yy = Y + ty - thick / 2; if (yy < 0 || yy >= h) continue;
                for (int tx = 0; tx < thick; tx++) {
                    int xx = X + tx - thick / 2; if (xx < 0 || xx >= w) continue;
                    int q = yy * w + xx;
                    if (D > Z[q]) { Z[q] = D; P[q] = col; if (isDone) hi[q] = hl; }
                }
            }
        }
    }

    /** Где сопло: конец последней напечатанной нити. Без печати — не показывать. */
    void noz(int done) {
        if (live && done > 0 && done <= n) {
            int o = (done - 1) * 6;
            double bx = seg[o + 2] - cx, by = seg[o + 3] - cy, z = seg[o + 4] + seg[o + 5];
            double b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
            nozC = colors[Math.max(0, Math.min(colors.length - 1, tool[done - 1]))];
            nozX = (float) (ox + sc * b1); nozY = (float) (oy - sc * (b2 * se + z * ce)); nozS = (float) Math.max(12, 4 * sc);
        } else nozX = -1;
    }

    /** Сколько нитей уже напечатано — сейчас, по времени (плавно между опросами принтера). */
    int target() {
        if (!live) return n;
        int L = Math.max(0, Math.min(nL - 1, lastLayer));
        double lt = Math.max(1, (layT[L + 1] - layT[L]) * speedK);
        double f = heating ? 0 : Math.min(0.985, (System.currentTimeMillis() - layerAt) / 1000.0 / lt);
        int a = layStart[L], b = layStart[L + 1];
        return a + (int) ((b - a) * f);
    }
    volatile boolean live, heating; volatile double zoom = 1, panX, panY; volatile JSONObject lastD; long lastUpd;
    float nozX = -1, nozY, nozS; volatile int nozC = 0xFFFF4D8A;

    void swatch(android.text.SpannableStringBuilder sb, int tl) {
        int k = Math.max(0, Math.min(3, tl));
        int a = sb.length(); sb.append("■■ ");
        sb.setSpan(new android.text.style.ForegroundColorSpan(colors[k]), a, a + 2, 0);
        sb.append("слот " + slotNo[k] + (names[k].isEmpty() ? "" : " · " + names[k]) + " · " + colorName(colors[k]));
    }

    /** Ближайшее понятное название цвета. */
    static String colorName(int c) {
        int r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
        String[] nm = {"белый", "серый", "чёрный", "красный", "жёлтый", "золото", "зелёный", "синий", "голубой", "розовый", "фиолетовый", "оранжевый", "коричневый"};
        int[] rgb = {0xF2F2F2, 0x9A9EA6, 0x202020, 0xD02020, 0xF0D020, 0xC8A040, 0x30A040, 0x2040C0, 0x60B0E0, 0xF080B0, 0x8040B0, 0xF08020, 0x7A4A28};
        int best = 0; double bd = 1e18;
        for (int i = 0; i < nm.length; i++) {
            int R = (rgb[i] >> 16) & 255, G = (rgb[i] >> 8) & 255, B = rgb[i] & 255;
            double dd = 2 * (r - R) * (r - R) + 4 * (g - G) * (g - G) + 3 * (b - B) * (b - B);
            if (dd < bd) { bd = dd; best = i; }
        }
        return nm[best];
    }

    /** Свечение напечатанного: тот же цвет слота, светлее. */
    static int glowOf(int c) { return shade(c, 1.0, 0.45) & 0x00FFFFFF | 0xFF000000; }

    static int shade(int c, double k, double sp) {
        int r = (int) Math.min(255, ((c >> 16) & 255) * k + 255 * sp), g = (int) Math.min(255, ((c >> 8) & 255) * k + 255 * sp), b = (int) Math.min(255, (c & 255) * k + 255 * sp);
        return 0xFF000000 | r << 16 | g << 8 | b;
    }

    // ---------- окно ----------
    Dialog dlg; LiveView view; TextView info; int[] colors; Activity act;

    // ---------- на главном экране (всегда) ----------
    static LivePrint inl; static String inlKey = "", inlPath = ""; static volatile boolean inlLoading; static boolean idleShown;

    LivePrint share() {
        LivePrint q = new LivePrint();
        q.seg = seg; q.tool = tool; q.lay = lay; q.n = n; q.nL = nL; q.layStart = layStart; q.layT = layT; q.totalT = totalT;
        q.x0 = x0; q.y0 = y0; q.x1 = x1; q.y1 = y1; q.zMax = zMax; q.rawStart = rawStart; q.ev = ev; q.t0 = t0; q.crit = crit; q.zones = zones;
        return q;
    }

    static int cap() { return Runtime.getRuntime().maxMemory() >= 384L << 20 ? 700_000 : 300_000; }

    /** Объём в карточке «Ход печати»: во время печати — вживую, без печати — последний файл целиком. */
    static void inline(Activity a, FrameLayout box, TextView info, File f, int[] colors, String[] names, int[] slotNo, JSONObject d, boolean printing) {
        if (f == null) { if (inl == null) info.setText("Здесь будет 3D печати — для файлов, запущенных из приложения."); return; }
        String key = f.getPath() + ":" + f.length() + ":" + f.lastModified();
        if (!key.equals(inlKey)) {
            if (inlLoading) return;
            inlLoading = true; info.setText("Читаю файл печати…");
            new Thread(() -> {
                try {
                    LivePrint p = load(f, cap());
                    a.runOnUiThread(() -> {
                        p.act = a; p.colors = colors; p.names = names; p.slotNo = slotNo; box.removeAllViews();
                        p.view = new LiveView(a, p); box.addView(p.view, new FrameLayout.LayoutParams(-1, -1));
                        p.info = info; inl = p; inlKey = key; inlPath = f.getPath(); inlLoading = false; idleShown = false;
                    });
                } catch (Throwable e) {
                    a.runOnUiThread(() -> { inlLoading = false; inlKey = key; info.setText("Не удалось прочитать файл печати"); });
                }
            }).start();
            return;
        }
        LivePrint p = inl;
        if (p == null || p.view == null) return;
        p.colors = colors; p.names = names; p.slotNo = slotNo;
        if (printing && d != null) { idleShown = false; p.update(d); }
        else if (!idleShown) {
            idleShown = true; p.live = false; p.lastLayer = -1;
            p.info.setText("Последний файл: " + f.getName() + " · слоёв " + p.nL + (p.totalT > 0 ? " · по файлу " + SliceInfo.hms((int) p.totalT) : "") + p.zonesText());
            p.view.redraw();
        }
    }
    int lastLayer = -1; long layerAt; double speedK = 1, lastProg = -1;

    static void open(Activity a, File gcode, int[] colors, String[] names, int[] slotNo, JSONObject d) {
        TextView wait = new TextView(a); wait.setText("Читаю файл печати…"); wait.setTextColor(Color.WHITE); wait.setPadding(40, 40, 40, 40);
        Dialog dl = new Dialog(a, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
        dl.requestWindowFeature(Window.FEATURE_NO_TITLE);
        FrameLayout root = new FrameLayout(a); root.setBackgroundColor(0xFF050B14);
        root.addView(wait);
        dl.setContentView(root);
        dl.show();
        new Thread(() -> {
            try {
                LivePrint p = inl != null && gcode.getPath().equals(inlPath) ? inl.share() : load(gcode, cap());
                a.runOnUiThread(() -> {
                    if (!dl.isShowing()) return;
                    p.act = a; p.colors = colors; p.names = names; p.slotNo = slotNo; p.dlg = dl;
                    root.removeAllViews();
                    p.view = new LiveView(a, p); root.addView(p.view);
                    p.info = new TextView(a); p.info.setTextColor(Color.WHITE); p.info.setTextSize(15); p.info.setPadding(36, 36, 36, 24);
                    p.info.setShadowLayer(6, 0, 0, Color.BLACK); p.info.setBackgroundColor(0x66000000);
                    root.addView(p.info, new FrameLayout.LayoutParams(-1, -2));
                    TextView close = new TextView(a); close.setText("✕"); close.setTextColor(Color.WHITE); close.setTextSize(24); close.setPadding(40, 24, 40, 24);
                    close.setOnClickListener(v -> dl.dismiss());
                    FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-2, -2); lp.gravity = android.view.Gravity.END | android.view.Gravity.TOP;
                    root.addView(close, lp);
                    cur = p; dl.setOnDismissListener(x -> { if (cur == p) cur = null; });
                    if (d != null) p.update(d);
                });
            } catch (Throwable e) {
                a.runOnUiThread(() -> wait.setText("Не удалось прочитать файл печати: " + e.getMessage()));
            }
        }).start();
    }

    /** Новые данные с принтера (раз в пару секунд). */
    void update(JSONObject d) {
        if (info == null || d == null) return;
        lastD = d; lastUpd = System.currentTimeMillis();
        int pl = d.optInt("printLayer", 0), tgt = d.optInt("targetPrintLayer", 0);
        double prog = d.optDouble("printProgress", 0), dur = d.optDouble("printDuration", 0);
        int L = tgt > 0 && tgt != nL ? (int) Math.round((pl - 1) * (nL / (double) tgt)) : pl - 1;
        long now = System.currentTimeMillis();
        live = true; heating = pl <= 0 && dur <= 0 && prog <= 0;
        boolean byProg = pl <= 0 && !heating && totalT > 0;                   // номера слоя нет — место по проценту
        double ftp = prog * totalT;
        if (byProg) { L = 0; while (L < nL - 1 && layT[L + 1] <= ftp) L++; }
        L = Math.max(0, Math.min(nL - 1, L));
        if (L != lastLayer) {
            boolean first = lastLayer < 0;
            lastLayer = L; layerAt = now;
            if (layT[L] > 30 && dur > 30) speedK = Math.max(0.3, Math.min(3, dur / layT[L]));
            if (first && prog > 0 && totalT > 0) {                                  // открыли посреди слоя — сразу на своё место
                double ft = prog * totalT, ld = layT[L + 1] - layT[L];
                if (ld > 0 && ft > layT[L] && ft < layT[L + 1]) layerAt = now - (long) ((ft - layT[L]) / ld * ld * speedK * 1000);
            }
        }
        if (byProg) { speedK = 1; double ld = Math.max(1e-3, layT[L + 1] - layT[L]); if (lastProg != prog) { lastProg = prog; layerAt = now - (long) (Math.max(0, ftp - layT[L]) * 1000); } }
        double lt = Math.max(1, (layT[L + 1] - layT[L]) * speedK);
        double f = heating ? 0 : Math.min(0.985, (now - layerAt) / 1000.0 / lt);
        int left = nL - 1 - L;
        // чем печатает сейчас и что дальше
        long rawNow = rawStart[L] + (long) ((rawStart[L + 1] - rawStart[L]) * f);
        int tc = t0; int nx = -1; long nxRaw = 0;
        for (long[] e : ev) { if (e[0] <= rawNow) tc = (int) e[1]; else if (e[1] != tc) { nx = (int) e[1]; nxRaw = e[0]; break; } }
        double tNow = layT[L] + (layT[L + 1] - layT[L]) * f;
        String t = heating ? String.format(Locale.ROOT, "Нагрев — печать начнётся со слоя 1 из %d", nL)
                : String.format(Locale.ROOT, "Слой %d из %d · осталось слоёв %d\n%.0f%% готово", L + 1, nL, left, prog * 100);
        if (prog >= 0.02 && dur > 0) t += " · осталось ~" + SliceInfo.hms((int) (dur * (1 - prog) / prog));
        else if (totalT > 0) t += " · осталось ~" + SliceInfo.hms((int) Math.max(0, (totalT - layT[L]) * speedK));
        android.text.SpannableStringBuilder sb = new android.text.SpannableStringBuilder(t);
        sb.append("\nСейчас: "); swatch(sb, tc);
        if (nx >= 0) {
            int Ln = L; while (Ln < nL - 1 && rawStart[Ln + 1] <= nxRaw) Ln++;
            double fn = rawStart[Ln + 1] > rawStart[Ln] ? (nxRaw - rawStart[Ln]) / (double) (rawStart[Ln + 1] - rawStart[Ln]) : 0;
            double tn = layT[Ln] + (layT[Ln + 1] - layT[Ln]) * fn;
            sb.append("\nДальше через ~" + SliceInfo.hms((int) Math.max(0, (tn - tNow) * speedK)) + " (слой " + (Ln + 1) + "): "); swatch(sb, nx);
        } else sb.append("\nСмен пластика больше не будет");
        for (int[] z : zones) {                                                  // критичное место впереди / сейчас
            if (L > z[1] || L < z[0] - 3) continue;
            int a = sb.length();
            sb.append(L >= z[0] ? "\n⚠ Сейчас критичное место: слои " + (z[0] + 1) + "–" + (z[1] + 1) + " (нити без опоры)"
                    : "\n⚠ Через " + (z[0] - L) + " сл. критичное место: слои " + (z[0] + 1) + "–" + (z[1] + 1));
            sb.setSpan(new android.text.style.ForegroundColorSpan(0xFFFF6A5A), a, sb.length(), 0);
            if (this == inl && !heating && L >= z[0] - 2 && asked.add(z[0]) && kritAsk != null) kritAsk.ask(z[0], z[1], nL);
            break;
        }
        info.setText(sb);
    }

    // ---------- критичные места: предложить снизить скорость ----------
    interface KritAsk { void ask(int first, int last, int nL); }
    static KritAsk kritAsk;
    final java.util.HashSet<Integer> asked = new java.util.HashSet<>();

    String zonesText() {
        if (zones.length == 0) return "\nКритичных мест нет";
        StringBuilder b = new StringBuilder("\n⚠ Критичные места (красным): слои ");
        for (int i = 0; i < zones.length && i < 6; i++) b.append(i > 0 ? ", " : "").append(zones[i][0] + 1).append(zones[i][1] > zones[i][0] ? "–" + (zones[i][1] + 1) : "");
        if (zones.length > 6) b.append(" и ещё ").append(zones.length - 6);
        return b.toString();
    }

    /** Медленный участок пройден (или печать кончилась): вернуть прежнюю скорость. −1 — ничего не делать. */
    static int critDone(android.content.SharedPreferences prefs, JSONObject d, boolean printing) {
        int end = prefs.getInt("critEnd", -1);
        if (end < 0 || d == null) return -1;
        if (!printing) { prefs.edit().remove("critEnd").apply(); return -1; }
        int nL = prefs.getInt("critNL", 0), pl = d.optInt("printLayer", 0), tgt = d.optInt("targetPrintLayer", 0);
        if (pl <= 0) return -1;
        int L = tgt > 0 && nL > 0 && tgt != nL ? (int) Math.round((pl - 1) * (nL / (double) tgt)) : pl - 1;
        if (L <= end) return -1;
        prefs.edit().remove("critEnd").apply();
        return prefs.getInt("critPrev", 100);
    }

    static final class LiveView extends View {
        final LivePrint p; volatile Bitmap bmp, glw; final Paint gp = new Paint(Paint.FILTER_BITMAP_FLAG); volatile double az = 35, el = 28; volatile boolean needFull = true, run; float lx, ly;
        final Paint noz = new Paint(Paint.ANTI_ALIAS_FLAG), glow = new Paint(Paint.ANTI_ALIAS_FLAG), pb = new Paint(Paint.FILTER_BITMAP_FLAG);
        LiveView(Activity a, LivePrint p) { super(a); this.p = p; noz.setColor(0xFFFF4D8A); glow.setColor(0x66FF4D8A); }

        void redraw() { needFull = true; }

        @Override protected void onAttachedToWindow() {
            super.onAttachedToWindow();
            run = true;
            new Thread(() -> {                                                  // свой поток: кадр раз в ~80 мс, дорисовывается только новое
                Bitmap[] two = new Bitmap[2], gl = new Bitmap[2]; int k = 0;
                while (run) {
                    long t0 = System.currentTimeMillis();
                    int w = Math.max(200, getWidth() / 2), h = Math.max(200, getHeight() / 2);
                    if (getWidth() > 0 && p.colors != null) try {
                        boolean ch;
                        int tg = p.target();
                        if (needFull || p.W != w || p.H != h) { needFull = false; p.setup(w, h, az, el); p.full(tg); ch = true; }
                        else ch = p.advance(tg);
                        if (ch) {
                            if (two[k] == null || two[k].getWidth() != w || two[k].getHeight() != h) two[k] = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                            two[k].setPixels(p.px, 0, w, 0, 0, w, h);
                            if (gl[k] == null || gl[k].getWidth() != w || gl[k].getHeight() != h) gl[k] = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                            gl[k].setPixels(p.hi, 0, w, 0, 0, w, h);
                            final Bitmap b = two[k], g = gl[k]; k ^= 1;
                            post(() -> { bmp = b; glw = g; invalidate(); });
                        } else if (p.live) post(this::invalidate);                  // сопло мигает
                        if (p.live && p.lastD != null && System.currentTimeMillis() - p.lastUpd > 1000) {
                            p.lastUpd = System.currentTimeMillis(); final JSONObject dd = p.lastD;
                            post(() -> { try { p.update(dd); } catch (Throwable ignored) { } });   // время и «дальше через» тикают
                        }
                    } catch (Throwable ignored) { needFull = true; }                // ошибка кадра не должна ронять приложение
                    try { Thread.sleep(Math.max(25, 80 - (System.currentTimeMillis() - t0))); } catch (InterruptedException e) { break; }
                }
            }).start();
        }

        @Override protected void onDetachedFromWindow() { run = false; super.onDetachedFromWindow(); }

        float fx, fy, dist; boolean two; long lastTap;
        static float span(MotionEvent e) { return (float) Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1)); }
        @Override public boolean onTouchEvent(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    lx = e.getX(); ly = e.getY(); p.stride = 6; two = false; if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
                    long t = System.currentTimeMillis();
                    if (t - lastTap < 300) { p.zoom = 1; p.panX = 0; p.panY = 0; needFull = true; }   // двойной тап — как было
                    lastTap = t; return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (e.getPointerCount() == 2) { two = true; dist = Math.max(1, span(e)); fx = (e.getX(0) + e.getX(1)) / 2; fy = (e.getY(0) + e.getY(1)) / 2; }
                    return true;
                case MotionEvent.ACTION_POINTER_UP:
                    if (e.getPointerCount() == 2) { int k = e.getActionIndex() == 0 ? 1 : 0; lx = e.getX(k); ly = e.getY(k); }
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (e.getPointerCount() >= 2 && two) {
                        float d = Math.max(1, span(e)), nx = (e.getX(0) + e.getX(1)) / 2, ny = (e.getY(0) + e.getY(1)) / 2;
                        double nz = Math.max(0.5, Math.min(12, p.zoom * d / dist)), q = nz / p.zoom;
                        // точка под пальцами остаётся под пальцами (координаты кадра — половина экрана)
                        float bx = getWidth() / 4f, by = getHeight() / 4f, cxp = fx / 2 - bx, cyp = fy / 2 - by;
                        p.panX = (p.panX - cxp) * q + cxp + (nx - fx) / 2; p.panY = (p.panY - cyp) * q + cyp + (ny - fy) / 2;
                        p.zoom = nz; dist = d; fx = nx; fy = ny; needFull = true; return true;
                    }
                    if (two) return true;
                    az -= (e.getX() - lx) * 0.4; el = Math.max(5, Math.min(85, el + (e.getY() - ly) * 0.3));
                    lx = e.getX(); ly = e.getY(); needFull = true; return true;
                case MotionEvent.ACTION_UP: case MotionEvent.ACTION_CANCEL: p.stride = 1; needFull = true; return true;
                default: return true;
            }
        }

        @Override protected void onDraw(Canvas c) {
            Bitmap b = bmp;
            if (b == null) return;
            float k = Math.min(getWidth() / (float) b.getWidth(), getHeight() / (float) b.getHeight());
            float ox = (getWidth() - b.getWidth() * k) / 2, oy = (getHeight() - b.getHeight() * k) / 2;
            c.save(); c.translate(ox, oy); c.scale(k, k);
            c.drawBitmap(b, 0, 0, pb);
            float pulse = 0.5f + 0.5f * (float) Math.sin(System.currentTimeMillis() / 260.0);
            Bitmap g = glw;
            if (g != null && p.live && !p.heating) { gp.setAlpha((int) (40 + 150 * pulse)); c.drawBitmap(g, 0, 0, gp); }   // напечатанное горит своим цветом
            if (p.nozX >= 0) {
                noz.setColor(p.nozC); glow.setColor(p.nozC & 0x00FFFFFF | 0x88000000);                                                  // сопло — конус над точкой печати, вокруг вспышка
                float x = p.nozX, y = p.nozY, s = p.nozS / 2;
                c.drawCircle(x, y, s * (0.7f + 0.6f * pulse), glow);
                Path tri = new Path(); tri.moveTo(x, y); tri.lineTo(x - s * 0.6f, y - s * 1.6f); tri.lineTo(x + s * 0.6f, y - s * 1.6f); tri.close();
                c.drawPath(tri, noz);
                c.drawRect(x - s * 0.9f, y - s * 3.2f, x + s * 0.9f, y - s * 1.6f, noz);
            }
            c.restore();
        }
    }
}
