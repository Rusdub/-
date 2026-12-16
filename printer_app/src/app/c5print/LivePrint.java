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

    static LivePrint load(File f, int cap) throws Exception {
        LivePrint p = new LivePrint();
        float[] s = new float[cap * 6]; byte[] tl = new byte[cap]; int[] ly = new int[cap];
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
                    if (l.startsWith(";LAYER:")) { L++; lt.add(lastT); lr.add(raw); wantT = true; }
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
                    if (rad > 0 || line) {
                        raw++;
                        if (++skip >= step) {
                            skip = 0;
                            if (n == cap) {
                                for (int k = 0; k < cap / 2; k++) { System.arraycopy(s, k * 12, s, k * 6, 6); tl[k] = tl[k * 2]; ly[k] = ly[k * 2]; }
                                n = cap / 2; step *= 2;
                            }
                            int o = n * 6;
                            float zz = (float) (rad > 0 && hz ? z : nz);
                            s[o] = (float) x; s[o + 1] = (float) y; s[o + 2] = (float) (rad > 0 ? x : nx); s[o + 3] = (float) (rad > 0 ? y : ny);
                            s[o + 4] = zz; s[o + 5] = rad; tl[n] = (byte) t; ly[n] = L; n++;
                            p.x0 = (float) Math.min(p.x0, Math.min(x, nx)); p.x1 = (float) Math.max(p.x1, Math.max(x, nx));
                            p.y0 = (float) Math.min(p.y0, Math.min(y, ny)); p.y1 = (float) Math.max(p.y1, Math.max(y, ny));
                            p.zMax = Math.max(p.zMax, zz + rad);
                        }
                    }
                }
                x = nx; y = ny; z = nz;
            }
        }
        p.n = n; p.seg = java.util.Arrays.copyOf(s, n * 6); p.tool = java.util.Arrays.copyOf(tl, n); p.lay = java.util.Arrays.copyOf(ly, n);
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
    static final int GHOST = 0xFFB9BEC6;

    int[] render(int[] px, int w, int h, double az, double el, int[] colors, int bg, int done, int stride) {
        java.util.Arrays.fill(px, bg);
        float[] zb = new float[w * h];
        java.util.Arrays.fill(zb, -Float.MAX_VALUE);
        if (n == 0) return px;
        double ca = Math.cos(Math.toRadians(az)), sa = Math.sin(Math.toRadians(az)), ce = Math.cos(Math.toRadians(el)), se = Math.sin(Math.toRadians(el));
        double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        double rad = Math.max(Math.hypot(x1 - x0, y1 - y0) / 2, 1), sc = Math.min(w / (2.2 * rad), h / (zMax * ce + 2 * rad * se + 1) * 0.86);
        double ox = w / 2.0, oy = h / 2.0 + (zMax * ce) * sc / 2;
        double lx = -0.45, ly = 0.65, lz = 0.62;
        int thick = Math.max(2, (int) Math.ceil(0.5 * sc)) + (stride > 1 ? 1 : 0);
        for (int i = 0; i < n; i += Math.max(1, stride)) {
            int o = i * 6;
            boolean isDone = i < done;
            int base = isDone ? colors[Math.max(0, Math.min(colors.length - 1, tool[i]))] : GHOST;
            double ax = seg[o] - cx, ay = seg[o + 1] - cy, bx = seg[o + 2] - cx, by = seg[o + 3] - cy, z = seg[o + 4], r = seg[o + 5];
            double a1 = ca * ax + sa * ay, a2 = -sa * ax + ca * ay;
            double sxa = ox + sc * a1, sya = oy - sc * (a2 * se + z * ce), da = -a2 * ce + z * se;
            if (r > 0) {                                                        // бусина — шарик с бликом
                int R = Math.max(2, (int) Math.round(r * sc));
                for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) {
                    int q2 = dx * dx + dy * dy; if (q2 > R * R) continue;
                    int xx = (int) sxa + dx, yy = (int) sya + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
                    double nz = Math.sqrt(1 - q2 / (double) (R * R)), nxx = dx / (double) R, nyy = -dy / (double) R;
                    float D = (float) (da + nz * r);
                    int q = yy * w + xx;
                    if (D > zb[q]) {
                        zb[q] = D;
                        double lam = Math.max(0, nxx * lx + nyy * ly + nz * lz), sp = Math.pow(Math.max(0, nxx * -0.3 + nyy * 0.45 + nz * 0.84), 24) * (isDone ? 0.8 : 0.3);
                        px[q] = shade(base, 0.35 + 0.65 * lam, sp);
                    }
                }
                continue;
            }
            double b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
            double sxb = ox + sc * b1, syb = oy - sc * (b2 * se + z * ce), db = -b2 * ce + z * se;
            double dx = b1 - a1, dy = b2 - a2, ln = Math.hypot(dx, dy);
            double nr = ln > 0 ? dy / ln : 0, nf = ln > 0 ? -dx / ln : 0;
            double toward = -nf * ce, up = nf * se;
            if (toward < 0) { nr = -nr; toward = -toward; up = -up; }
            double lam = Math.abs(nr * lx + up * ly + toward * lz);
            int col = shade(base, (0.35 + 0.65 * lam) * ((lay[i] & 1) == 0 ? 1.0 : 0.9), 0);
            int steps = (int) Math.max(1, Math.max(Math.abs(sxb - sxa), Math.abs(syb - sya)));
            for (int k = 0; k <= steps; k++) {
                double f = k / (double) steps;
                int X = (int) Math.round(sxa + (sxb - sxa) * f), Y = (int) Math.round(sya + (syb - sya) * f);
                float D = (float) (da + (db - da) * f);
                for (int ty = 0; ty < thick; ty++) {
                    int yy = Y + ty - thick / 2; if (yy < 0 || yy >= h) continue;
                    for (int tx = 0; tx < thick; tx++) {
                        int xx = X + tx - thick / 2; if (xx < 0 || xx >= w) continue;
                        int q = yy * w + xx;
                        if (D > zb[q]) { zb[q] = D; px[q] = col; }
                    }
                }
            }
        }
        // сопло: где сейчас печатает
        if (done > 0 && done <= n) {
            int o = (done - 1) * 6;
            double bx = seg[o + 2] - cx, by = seg[o + 3] - cy, z = seg[o + 4] + seg[o + 5];
            double b1 = ca * bx + sa * by, b2 = -sa * bx + ca * by;
            nozX = (float) (ox + sc * b1); nozY = (float) (oy - sc * (b2 * se + z * ce)); nozS = (float) Math.max(10, 4 * sc);
        } else nozX = -1;
        return px;
    }
    float nozX = -1, nozY, nozS;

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
        q.x0 = x0; q.y0 = y0; q.x1 = x1; q.y1 = y1; q.zMax = zMax; q.rawStart = rawStart; q.ev = ev; q.t0 = t0;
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
                        p.act = a; box.removeAllViews();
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
        if (printing && d != null && d.optInt("printLayer", 0) > 0) { idleShown = false; p.update(d); }
        else if (!idleShown) {
            idleShown = true; p.done = p.n;
            p.info.setText("Последний файл: " + f.getName() + " · слоёв " + p.nL + (p.totalT > 0 ? " · по файлу " + SliceInfo.hms((int) p.totalT) : ""));
            p.view.redraw();
        }
    }
    int lastLayer = -1; long layerAt; double speedK = 1;
    volatile int done;

    static void open(Activity a, File gcode, int[] colors, String[] names, int[] slotNo, JSONObject d) {
        TextView wait = new TextView(a); wait.setText("Читаю файл печати…"); wait.setTextColor(Color.WHITE); wait.setPadding(40, 40, 40, 40);
        Dialog dl = new Dialog(a, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
        dl.requestWindowFeature(Window.FEATURE_NO_TITLE);
        FrameLayout root = new FrameLayout(a); root.setBackgroundColor(0xFF15171B);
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
        if (info == null) return;
        int pl = d.optInt("printLayer", 0), tgt = d.optInt("targetPrintLayer", 0);
        double prog = d.optDouble("printProgress", 0), dur = d.optDouble("printDuration", 0);
        int L = tgt > 0 && tgt != nL ? (int) Math.round((pl - 1) * (nL / (double) tgt)) : pl - 1;
        L = Math.max(0, Math.min(nL - 1, L));
        long now = System.currentTimeMillis();
        if (L != lastLayer) { lastLayer = L; layerAt = now; if (layT[L] > 30 && dur > 30) speedK = Math.max(0.3, Math.min(3, dur / layT[L])); }
        double lt = Math.max(1, (layT[L + 1] - layT[L]) * speedK);
        double f = Math.min(0.97, (now - layerAt) / 1000.0 / lt);
        int a = layStart[L], b = layStart[L + 1];
        done = a + (int) ((b - a) * f);
        int left = nL - 1 - L;
        // чем печатает сейчас и что дальше
        long rawNow = rawStart[L] + (long) ((rawStart[L + 1] - rawStart[L]) * f);
        int tc = t0; int nx = -1; long nxRaw = 0;
        for (long[] e : ev) { if (e[0] <= rawNow) tc = (int) e[1]; else if (e[1] != tc) { nx = (int) e[1]; nxRaw = e[0]; break; } }
        double tNow = layT[L] + (layT[L + 1] - layT[L]) * f;
        String t = String.format(Locale.ROOT, "Слой %d из %d · осталось слоёв %d\n%.0f%% готово", L + 1, nL, left, prog * 100);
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
        info.setText(sb);
        view.redraw();
    }

    static final class LiveView extends View {
        final LivePrint p; Bitmap bmp; int[] px; double az = 35, el = 28; boolean busy, again; float lx, ly; boolean drag;
        final Paint noz = new Paint(Paint.ANTI_ALIAS_FLAG);
        LiveView(Activity a, LivePrint p) { super(a); this.p = p; noz.setColor(0xFFFF4D8A); }

        void redraw() {
            if (getWidth() == 0) { post(this::redraw); return; }
            if (busy) { again = true; return; }
            busy = true;
            final int w = Math.max(200, getWidth() / 2), h = Math.max(200, getHeight() / 2);
            final double A = az, E = el; final int st = drag ? 8 : 1; final int dn = p.done;
            new Thread(() -> {
                int[] buf = new int[w * h];
                p.render(buf, w, h, A, E, p.colors, 0xFF15171B, dn, st);
                Bitmap b = Bitmap.createBitmap(buf, w, h, Bitmap.Config.ARGB_8888);
                post(() -> { bmp = b; busy = false; invalidate(); if (again) { again = false; redraw(); } });
            }).start();
        }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) { redraw(); }

        @Override public boolean onTouchEvent(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN: lx = e.getX(); ly = e.getY(); drag = true; if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true); return true;
                case MotionEvent.ACTION_MOVE:
                    az -= (e.getX() - lx) * 0.4; el = Math.max(5, Math.min(85, el + (e.getY() - ly) * 0.3));
                    lx = e.getX(); ly = e.getY(); redraw(); return true;
                case MotionEvent.ACTION_UP: case MotionEvent.ACTION_CANCEL: drag = false; redraw(); return true;
                default: return true;
            }
        }

        @Override protected void onDraw(Canvas c) {
            if (bmp == null) return;
            float k = Math.min(getWidth() / (float) bmp.getWidth(), getHeight() / (float) bmp.getHeight());
            float ox = (getWidth() - bmp.getWidth() * k) / 2, oy = (getHeight() - bmp.getHeight() * k) / 2;
            c.save(); c.translate(ox, oy); c.scale(k, k);
            Paint pb = new Paint(Paint.FILTER_BITMAP_FLAG);
            c.drawBitmap(bmp, 0, 0, pb);
            if (p.nozX >= 0) {                                                  // сопло — конус над точкой печати
                float x = p.nozX, y = p.nozY, s = p.nozS / 2;
                Path tri = new Path(); tri.moveTo(x, y); tri.lineTo(x - s * 0.6f, y - s * 1.6f); tri.lineTo(x + s * 0.6f, y - s * 1.6f); tri.close();
                c.drawPath(tri, noz);
                c.drawRect(x - s * 0.9f, y - s * 3.2f, x + s * 0.9f, y - s * 1.6f, noz);
            }
            c.restore();
        }
    }
}
