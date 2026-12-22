package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.GestureDetector;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.View;

import java.util.ArrayList;
import java.util.Locale;

/**
 * Всё о печати — прямо на голограмме: подписи с линиями к самим предметам (сопла, стол, воздух, деталь, катушки), каждая величина один раз.
 * Осмотр: та же деталь на весь экран — вращение со всех сторон, приближение, размеры, лента слоёв с цветами, сменами и критичными местами.
 */
final class HoloHud extends View {
    static final int BED = 4, PART = 6, TWICE = 7, AIR = 8, EXIT = 9;
    interface Tap { void on(int what, RectF from); }         // 0–3 сопло и его катушка, остальное — константы выше
    private final HoloView g;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), t = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private final float dp; private final int fg, dim, accent;
    private final Typeface med = Typeface.create("sans-serif-medium", Typeface.NORMAL), thin = Typeface.create("sans-serif-light", Typeface.NORMAL);
    String big = "", bigSub = "", right = "", rightSub = "", bed = "", bedSub = "", air = "", file = "", warn = "";
    final String[][] nz = {{"", ""}, {"", ""}, {"", ""}, {"", ""}}, sp = {{"", "", ""}, {"", "", ""}, {"", "", ""}, {"", "", ""}}; final boolean[] low = new boolean[4];
    float labTop, bottom;                                     // откуда можно писать подписи сопел; низ свободного места
    int state; Tap tap; double speedK = 1;

    HoloHud(Context c, HoloView g, int fg, int dim, int accent) {
        super(c); this.g = g; this.fg = fg; this.dim = dim; this.accent = accent; dp = c.getResources().getDisplayMetrics().density; state = accent;
        gd = new GestureDetector(c, new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onSingleTapConfirmed(MotionEvent e) { return hit(e.getX(), e.getY(), false); }
            @Override public boolean onDoubleTap(MotionEvent e) { return hit(e.getX(), e.getY(), true); }
        });
        sd = new ScaleGestureDetector(c, new ScaleGestureDetector.SimpleOnScaleGestureListener() {
            @Override public boolean onScale(ScaleGestureDetector d) {
                if (g.full) g.zoom = Math.max(0.6f, Math.min(14, g.zoom * d.getScaleFactor())); else { pinch *= d.getScaleFactor(); if (pinch > 1.2f && tap != null) { pinch = 1; tap.on(TWICE, null); } }
                return true;
            }
        });
    }

    private static final class Hit { final RectF r; final int k; Hit(RectF r, int k) { this.r = r; this.k = k; } }
    private ArrayList<Hit> hits = new ArrayList<>(), next = new ArrayList<>();
    private void spot(int k, float l, float tp, float r, float b) { next.add(new Hit(new RectF(l, tp, r, b), k)); }

    private float txt(Canvas c, String s, float x, float y, float size, int col, int al, float max, boolean big) {
        if (s.isEmpty()) return 0;
        t.setTypeface(big ? thin : med); t.setTextAlign(al < 0 ? Paint.Align.LEFT : al > 0 ? Paint.Align.RIGHT : Paint.Align.CENTER); t.setTextSize(size * dp); float w = t.measureText(s);
        if (w > max && w > 0) { t.setTextSize(Math.max(8.5f * dp, size * dp * max / w)); w = t.measureText(s); }
        t.setColor(col); t.setShadowLayer(4 * dp, 0, 0, 0xFF02060C); c.drawText(s, x, y, t); t.clearShadowLayer(); return w;
    }
    private void line(Canvas c, int col, float wd, float... q) {
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(wd * dp); p.setColor(col); path.reset(); path.moveTo(q[0], q[1]); for (int i = 2; i < q.length; i += 2) path.lineTo(q[i], q[i + 1]); c.drawPath(path, p);
    }
    /** Мягкая тень под подписью: сцена за ней не мешает читать. */
    private void shade(Canvas c, float l, float tp, float r, float b) { p.setStyle(Paint.Style.FILL); p.setColor(0x8C050B14); c.drawRoundRect(new RectF(l, tp, r, b), 8 * dp, 8 * dp, p); }
    private void dot(Canvas c, float x, float y, float r, int col) { p.setStyle(Paint.Style.FILL); p.setColor(col); c.drawCircle(x, y, r * dp, p); }

    @Override protected void onDraw(Canvas c) {
        float W = getWidth(), H = getHeight(), k = g.fullK, pulse = 0.5f + 0.5f * (float) Math.sin(android.os.SystemClock.uptimeMillis() / 480.0);
        float[] a = new float[HoloView.NA * 3]; synchronized (g.anchors) { System.arraycopy(g.anchors, 0, a, 0, a.length); }
        next = new ArrayList<>();
        if (a[1] != 0) {
            float m = Math.max(0, 1 - k * 2.2f), n = Math.max(0, k * 2.2f - 1.2f);
            if (m > 0) { int sv = m < 1 ? c.saveLayerAlpha(0, 0, W, H, (int) (255 * m)) : c.save(); home(c, a, W, H, pulse); c.restoreToCount(sv); }
            if (n > 0) { int sv = n < 1 ? c.saveLayerAlpha(0, 0, W, H, (int) (255 * n)) : c.save(); inspect(c, a, W, H, pulse); c.restoreToCount(sv); }
        }
        hits = next;
        if (isShown()) postInvalidateDelayed(g.calm ? 90 : 40);
    }

    // ------------------------------------------------------------------ главный экран
    private void home(Canvas c, float[] a, float W, float H, float pulse) {
        float cw = W / 4;
        for (int i = 0; i < 4; i++) {                          // сопла: подпись и линия к самой головке
            boolean on = g.st.active == i, has = g.st.has[i]; float cx = cw * (i + 0.5f), y = labTop, hx = a[21 + i * 3] * W, hy = a[22 + i * 3] * H, b = y + 47 * dp;
            int pc = has ? HoloView.lift(g.st.col[i]) : dim, lc = NeonViews.alpha(pc, on ? 0.65f + 0.35f * pulse : 0.45f);
            line(c, lc, on ? 2 : 1, cx, b, cx, b + 4 * dp + i * 2 * dp, hx, Math.max(b + 6 * dp + i * 2 * dp, hy - 10 * dp), hx, hy); dot(c, hx, hy, on ? 3.5f : 2.2f, lc); line(c, lc, on ? 2 : 1, cx - cw * 0.42f, b, cx + cw * 0.42f, b);
            txt(c, "Сопло " + (i + 1), cx, y + 11 * dp, 11, on ? fg : dim, 0, cw - 6 * dp, false);
            txt(c, nz[i][0], cx, y + 27 * dp, 14, fg, 0, cw - 6 * dp, false);
            txt(c, nz[i][1], cx, y + 41 * dp, 11.5f, on ? NeonViews.alpha(0xFF39E27D, 0.8f + 0.2f * pulse) : dim, 0, cw - 6 * dp, false);
            spot(i, cw * i, y - 4 * dp, cw * (i + 1), b + 6 * dp);
        }
        for (int i = 0; i < 4; i++) {                          // катушки: пластик и сколько его
            float x = a[i * 3] * W, y = a[i * 3 + 1] * H + a[i * 3 + 2] * H + 10 * dp, r = a[i * 3 + 2] * H, st = (a[9] - a[0]) / 3 * W * 0.94f;
            txt(c, sp[i][0], x, y, 13, fg, 0, st, false); txt(c, sp[i][1], x, y + 15 * dp, 11.5f, dim, 0, st, false); txt(c, sp[i][2], x, y + 29 * dp, 11.5f, low[i] ? 0xFFFFB238 : dim, 0, st, false);
            spot(i, x - st / 2, y - 10 * dp - 2 * r, x + st / 2, y + 32 * dp);
        }
        float bx = a[12] * W + a[14] * H * 0.75f, by = a[13] * H, e = W - 12 * dp;                      // стол и воздух — справа
        float floor = a[1] * H - a[2] * H - 8 * dp, ty = Math.min(by + 24 * dp, floor - 58 * dp), tw = 0;
        if (!bed.isEmpty()) {
            t.setTypeface(med); t.setTextSize(13 * dp); tw = t.measureText(bed); shade(c, e - Math.max(tw, 104 * dp) - 5 * dp, ty - 15 * dp, W - 5 * dp, ty + 23 * dp); line(c, 0xC0FF9A4A, 1.2f, bx, by, Math.max(bx, e - tw - 10 * dp), ty + 4 * dp, e, ty + 4 * dp); dot(c, bx, by, 3, 0xFFFF9A4A);
            txt(c, bed, e, ty, 13, fg, 1, W / 2, false); txt(c, bedSub, e, ty + 18 * dp, 11.5f, dim, 1, W * 0.42f, false); spot(BED, e - Math.max(tw, 96 * dp) - 8 * dp, ty - 18 * dp, W, ty + 23 * dp);
        }
        if (!air.isEmpty()) {
            float y = ty + 48 * dp, x = a[48] * W; t.setTypeface(med); t.setTextSize(13 * dp); tw = t.measureText(air); shade(c, e - tw - 5 * dp, y - 15 * dp, W - 5 * dp, y + 8 * dp); line(c, 0xB0B46BFF, 1.2f, x, a[49] * H, Math.max(x, e - tw - 10 * dp), y + 4 * dp, e, y + 4 * dp); dot(c, x, a[49] * H, 3, 0xFFB46BFF);
            txt(c, air, e, y, 13, fg, 1, W / 2, false); spot(AIR, e - Math.max(tw, 96 * dp) - 8 * dp, y - 18 * dp, W, y + 14 * dp);
        }
        float px = 12 * dp, py = Math.max(labTop + 104 * dp, Math.min(a[19] * H + 6 * dp, floor - 62 * dp)), mw = W * 0.36f;         // деталь: ход печати — слева
        if (!big.isEmpty()) {
            shade(c, 5 * dp, py - 28 * dp, px + (right.isEmpty() ? 84 : 112) * dp, py + 62 * dp); float bw = txt(c, big, px, py, 30, state, -1, mw, true), y = py + 6 * dp; line(c, NeonViews.alpha(state, 0.7f), 1.2f, px, y, px + Math.max(bw, 70 * dp), y, a[18] * W, a[19] * H); dot(c, a[18] * W, a[19] * H, 3, state);
            for (String s : new String[]{right, bigSub, rightSub}) if (!s.isEmpty()) { y += 17 * dp; txt(c, s, px, y, s == right ? 13 : 11.5f, s == right ? fg : dim, -1, mw, false); }
            spot(PART, 0, py - 30 * dp, px + Math.max(bw, 110 * dp), y + 6 * dp);
        }
        spot(PART, W * 0.2f, labTop + 56 * dp, W * 0.8f, floor);
        String hs = "⛶  осмотр детали — дважды по ней или сюда"; if (!warn.isEmpty()) txt(c, warn, W / 2, bottom - 26 * dp, 12, NeonViews.alpha(0xFFFF8A6A, 0.6f + 0.4f * pulse), 0, W - 24 * dp, false);
        txt(c, hs, W / 2, bottom - 7 * dp, 12, NeonViews.alpha(accent, 0.65f + 0.3f * pulse), 0, W - 24 * dp, false); next.add(0, new Hit(new RectF(W * 0.15f, bottom - 23 * dp, W * 0.85f, bottom + 8 * dp), TWICE));
    }

    // ------------------------------------------------------------------ осмотр детали
    private LivePrint of; private byte[] mask; private int[][] span; private float sTop, sBot;
    /** Какие сопла в каком слое и сколько раз включались — один раз на файл. */
    private void study(LivePrint l) {
        if (of == l) return; byte[] m = new byte[l.nL]; int[][] s = {{-1, 0}, {-1, 0}, {-1, 0}, {-1, 0}};
        for (int i = 0; i < l.n; i++) { int L = l.lay[i], q = l.tool[i] & 3; m[L] |= 1 << q; if (s[q][0] < 0) s[q][0] = L; s[q][1] = L; }
        mask = m; span = s; of = l;
    }
    private int plastic(LivePrint l, int tool) { int[] cl = l.colors; return HoloView.lift(cl == null ? 0xFF9A9EA6 : cl[tool]); }
    static float zOf(LivePrint l, int L) { L = Math.max(0, Math.min(l.nL - 1, L)); int i = Math.max(0, Math.min(l.n - 1, l.layStart[L])); return l.seg[i * 6 + 4]; }

    private void inspect(Canvas c, float[] a, float W, float H, float pulse) {
        float top = 14 * dp, e = W - 12 * dp; LivePrint l = g.shown();
        txt(c, "✕", W - 26 * dp, top + 22 * dp, 22, fg, 0, 60 * dp, false); spot(EXIT, W - 56 * dp, 0, W, top + 44 * dp);
        String[] v = {"Спереди", "Справа", "Сзади", "Слева", "Сверху", "Снизу"}; float bw = (W - 24 * dp) / 6, by = H - 46 * dp;
        for (int i = 0; i < 6; i++) { float x = 12 * dp + bw * i; p.setStyle(Paint.Style.FILL); p.setColor(0xB3081523); RectF r = new RectF(x + 2 * dp, by, x + bw - 2 * dp, by + 34 * dp); c.drawRoundRect(r, 8 * dp, 8 * dp, p);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp); p.setColor(NeonViews.alpha(accent, 0.5f)); c.drawRoundRect(r, 8 * dp, 8 * dp, p); txt(c, v[i], r.centerX(), by + 21.5f * dp, 11.5f, fg, 0, bw - 8 * dp, false); spot(20 + i, r.left, r.top - 5 * dp, r.right, r.bottom + 10 * dp); }
        if (l == null) { txt(c, "Файла этой печати нет в телефоне — детали нет, виден сам принтер", W / 2, by - 16 * dp, 13, dim, 0, W - 24 * dp, false); return; }
        study(l); boolean run = g.st.printing; int cur = run ? Math.max(0, Math.min(l.nL - 1, l.lastLayer)) : l.nL - 1, L = g.scrub >= 0 ? Math.min(l.nL - 1, g.scrub) : cur;
        // чем занята деталь
        txt(c, file, 12 * dp, top + 10 * dp, 12, dim, -1, W - 80 * dp, false); float bgw = txt(c, big, 12 * dp, top + 42 * dp, 30, state, -1, W * 0.4f, true);
        txt(c, right, 22 * dp + bgw, top + 29 * dp, 13, fg, -1, W * 0.45f, false); txt(c, rightSub, 22 * dp + bgw, top + 44 * dp, 11.5f, dim, -1, W * 0.45f, false);
        // размеры на самой детали
        float[] q = {a[33] * W, a[34] * H, a[36] * W, a[37] * H, a[39] * W, a[40] * H, a[42] * W, a[43] * H}; int dc = NeonViews.alpha(accent, 0.8f);
        line(c, dc, 1.1f, q[4], q[5], q[0], q[1], q[6], q[7]); line(c, dc, 1.1f, q[0], q[1], q[2], q[3]); for (int i = 0; i < 4; i++) dot(c, q[i * 2], q[i * 2 + 1], 2.2f, accent);
        dim(c, String.format(Locale.ROOT, "%.0f мм", l.x1 - l.x0), q[4], q[5], q[0], q[1]); dim(c, String.format(Locale.ROOT, "%.0f мм", l.y1 - l.y0), q[0], q[1], q[6], q[7]); dim(c, String.format(Locale.ROOT, "%.0f мм", l.zMax), q[0], q[1], q[0] + (q[2] - q[0]) * 0.36f, q[1] + (q[3] - q[1]) * 0.36f);
        // лента слоёв: снизу вверх, цвет — пластик, красным — нити без опоры
        float x0 = W - 30 * dp, x1 = W - 14 * dp; sTop = top + 76 * dp; sBot = by - 22 * dp; float sh = sBot - sTop; int rows = Math.max(1, (int) (sh / Math.max(1, 1.5f * dp)));
        p.setStyle(Paint.Style.FILL);
        for (int r = 0; r < rows; r++) {
            int l0 = (int) ((long) r * l.nL / rows), l1 = Math.max(l0 + 1, (int) ((long) (r + 1) * l.nL / rows)), b = 0; for (int i = l0; i < l1 && i < l.nL; i++) b |= mask[i];
            int n = Integer.bitCount(b), j = 0; float yb = sBot - sh * r / rows, yt = sBot - sh * (r + 1) / rows; if (n == 0) continue;
            for (int s = 0; s < 4; s++) if ((b >> s & 1) == 1) { p.setColor(NeonViews.alpha(plastic(l, s), l0 <= L ? 1 : 0.32f)); c.drawRect(x0 + (x1 - x0) * j / n, yt, x0 + (x1 - x0) * (j + 1) / n, yb + 0.5f, p); j++; }
        }
        p.setColor(0xFFFF5A4A); for (int[] z : l.zones) c.drawRect(x0 - 5 * dp, sBot - sh * (z[1] + 1) / l.nL, x0 - 2 * dp, Math.max(sBot - sh * z[0] / l.nL, sBot - sh * (z[1] + 1) / l.nL + 2 * dp), p);
        if (run && g.scrub >= 0) { float y = sBot - sh * (cur + 0.5f) / l.nL; line(c, 0xFFFFFFFF, 1, x0 - 3 * dp, y, x1 + 3 * dp, y); }
        // выбранный слой: всё о нём, линия к месту на детали
        float y = sBot - sh * (L + 0.5f) / l.nL, bx = x0 - 12 * dp, ly = Math.max(sTop + 14 * dp, Math.min(sBot - 50 * dp, y)); line(c, 0xFFFFB873, 2, x0 - 6 * dp, y, x1 + 4 * dp, y);
        line(c, 0x90FFB873, 1, a[45] * W, a[46] * H, bx - 120 * dp, ly + 5 * dp, bx, ly + 5 * dp, x0 - 6 * dp, y); dot(c, a[45] * W, a[46] * H, 3, 0xFFFFB873);
        shade(c, bx - 124 * dp, ly - 15 * dp, bx + 5 * dp, ly + 40 * dp); txt(c, "слой " + (L + 1) + " из " + l.nL, bx, ly, 13.5f, fg, 1, W * 0.5f, false); txt(c, String.format(Locale.ROOT, "высота %.1f мм", zOf(l, L)), bx, ly + 19 * dp, 11.5f, dim, 1, W * 0.5f, false);
        String tm = l.layT[L] > 0 || L == 0 ? run && L > cur ? "будет через " + SliceInfo.hms((int) Math.max(0, (l.layT[L] - l.layT[cur]) * l.speedK)) : L == cur && run ? "печатается сейчас" : SliceInfo.hms((int) (l.layT[L] * l.speedK)) + " от начала" : ""; txt(c, tm, bx, ly + 34 * dp, 11.5f, dim, 1, W * 0.5f, false);
        for (int[] z : l.zones) if (L >= z[0] && L <= z[1]) { txt(c, "⚠ нити без опоры", bx, ly + 49 * dp, 11.5f, 0xFFFF7A6A, 1, W * 0.5f, false); break; }
        // чем напечатана
        float yy = by - 14 * dp;
        for (int i = 3; i >= 0; i--) { if (span[i][0] < 0) continue; int slot = l.slotNo == null ? i + 1 : l.slotNo[i]; boolean on = (mask[L] >> i & 1) == 1; dot(c, 17 * dp, yy - 4 * dp, 5, plastic(l, i));
            txt(c, "сопло " + slot + (l.names == null || l.names[i].isEmpty() ? "" : " · " + l.names[i]) + (gram[slot & 3].isEmpty() ? "" : " · " + gram[slot & 3]) + " · слои " + (span[i][0] + 1) + "–" + (span[i][1] + 1), 28 * dp, yy, 12, on ? fg : dim, -1, W * 0.62f, false); yy -= 18 * dp; }
        if (l.zones.length > 0) { p.setStyle(Paint.Style.FILL); p.setColor(0xFFFF5A4A); c.drawRect(12 * dp, yy - 8 * dp, 22 * dp, yy - 2 * dp, p); txt(c, "нити без опоры: слои " + weak(l), 28 * dp, yy, 12, dim, -1, W * 0.6f, false); }
        if (g.scrub >= 0 && run) { txt(c, "↺ к текущему слою", 12 * dp, top + 66 * dp, 12.5f, accent, -1, W * 0.5f, false); spot(30, 0, top + 50 * dp, W * 0.5f, top + 78 * dp); }
    }
    final String[] gram = {"", "", "", ""};                   // граммы в файле, по номеру слота & 3
    private static String weak(LivePrint l) { StringBuilder b = new StringBuilder(); for (int i = 0; i < l.zones.length && i < 3; i++) { int[] z = l.zones[i]; b.append(i > 0 ? ", " : "").append(z[0] + 1).append(z[1] > z[0] ? "–" + (z[1] + 1) : ""); } return b + (l.zones.length > 3 ? " и ещё " + (l.zones.length - 3) : ""); }
    private void dim(Canvas c, String s, float ax, float ay, float bx, float by) { if (Math.hypot(ax - bx, ay - by) < 26 * dp) return; txt(c, s, (ax + bx) / 2, (ay + by) / 2 - 4 * dp, 13, fg, 0, 90 * dp, false); }

    // ------------------------------------------------------------------ пальцы
    private final GestureDetector gd; private final ScaleGestureDetector sd; private float lx, ly, dx, dy, pinch = 1; private boolean moved, scrub, multi; private int cnt;

    private boolean hit(float x, float y, boolean twice) {
        performClick(); if (tap == null) return true;
        for (Hit h : hits) if (h.r.contains(x, y)) {
            if (h.k == PART) { if (twice) tap.on(TWICE, h.r); else tap.on(PART, new RectF(x - 20 * dp, y - 20 * dp, x + 20 * dp, y + 20 * dp)); }
            else if (h.k >= 20 && h.k < 26) { float[][] v = {{0, 6}, {-90, 6}, {180, 6}, {90, 6}, {0, 88}, {0, -88}}; g.look((float) Math.toRadians(v[h.k - 20][0]), v[h.k - 20][1]); }
            else if (h.k == 30) g.scrub = -1; else tap.on(h.k, h.r);
            return true;
        }
        if (twice) { if (g.full) { g.zoom = 1; g.panX = g.panY = 0; } else tap.on(TWICE, null); }
        return true;
    }

    private void toLayer(float y) { LivePrint l = g.shown(); if (l != null) g.scrub = Math.max(0, Math.min(l.nL - 1, (int) ((sBot - y) / Math.max(1, sBot - sTop) * l.nL))); }

    @Override public boolean onTouchEvent(MotionEvent e) {
        float H = getHeight(), W = getWidth(); int act = e.getActionMasked();
        if (act == MotionEvent.ACTION_DOWN) {
            if (!g.full && (e.getY() < labTop - 6 * dp || e.getY() > bottom + 8 * dp)) return false;
            moved = multi = false; pinch = 1; scrub = g.full && g.shown() != null && e.getX() > W - 46 * dp && e.getY() > sTop - 16 * dp && e.getY() < sBot + 16 * dp; if (scrub) { toLayer(e.getY()); return true; }
        }
        if (scrub) { if (act == MotionEvent.ACTION_MOVE) toLayer(e.getY()); return true; }
        sd.onTouchEvent(e); if (e.getPointerCount() > 1) multi = true; if (!multi || act == MotionEvent.ACTION_CANCEL) gd.onTouchEvent(e);
        float x = 0, y = 0; int n = e.getPointerCount(); for (int i = 0; i < n; i++) { x += e.getX(i) / n; y += e.getY(i) / n; }
        if (act == MotionEvent.ACTION_DOWN || n != cnt || act != MotionEvent.ACTION_MOVE) { if (act == MotionEvent.ACTION_DOWN) { dx = x; dy = y; } lx = x; ly = y; cnt = n; return true; }
        if (!moved && Math.hypot(x - dx, y - dy) > 9 * dp) moved = true;
        if (moved) {
            g.held();
            if (n > 1) { if (g.full) { g.panX += (x - lx) / W * 2; g.panY -= (y - ly) / H * 2; } }
            else if (!multi) { g.drag += (x - lx) / W * 5f; g.tilt = Math.max(-108, Math.min(72, g.tilt + (y - ly) / W * 150)); }
        }
        lx = x; ly = y; return true;
    }

    @Override public boolean performClick() { return super.performClick(); }
}
