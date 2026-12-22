package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

/** Слой поверх голограммы: процент и время, подписи с выносками у катушек, стола и сопла, нажатия и поворот пальцем. */
final class HoloHud extends View {
    interface Tap { void on(int what); }                     // 0–3 катушка, 4 стол, 5 сопло, 6 деталь, 7 двойное нажатие
    private final HoloView g;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), t = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private final float dp;
    private final int fg, dim, accent;
    private final Typeface med = Typeface.create("sans-serif-medium", Typeface.NORMAL), thin = Typeface.create("sans-serif-light", Typeface.NORMAL);
    String big = "", bigSub = "", right = "", rightSub = "", bed = "", noz = "", hint = "";
    final String[] sp1 = {"", "", "", ""}, sp2 = {"", "", "", ""};
    boolean compact;                                          // раздел открыт широко — сцена маленькая, подписи короче
    int state;
    Tap tap;

    HoloHud(Context c, HoloView g, int fg, int dim, int accent) {
        super(c); this.g = g; this.fg = fg; this.dim = dim; this.accent = accent; dp = c.getResources().getDisplayMetrics().density; state = accent;
    }

    private float fit(String s, float size, float max) { t.setTextSize(size); float w = t.measureText(s); if (w > max && w > 0) t.setTextSize(Math.max(9 * dp, size * max / w)); return t.getTextSize(); }

    @Override protected void onDraw(Canvas c) {
        float W = getWidth(), H = getHeight(), pad = 16 * dp;
        float pulse = 0.5f + 0.5f * (float) Math.sin(android.os.SystemClock.uptimeMillis() / 480.0);
        float top = g.stageTop * H, bot = g.stageBottom * H;
        t.setTextAlign(Paint.Align.LEFT);
        // крупно: процент слева, время справа
        if (!big.isEmpty()) {
            t.setTypeface(thin); t.setColor(fg); t.setShadowLayer((8 + 6 * pulse) * dp, 0, 0, NeonViews.alpha(state, 0.85f));
            fit(big, (compact ? 30 : 46) * dp, W * 0.42f);
            float y = top + t.getTextSize(); c.drawText(big, pad, y, t); t.clearShadowLayer();
            t.setTypeface(med); t.setColor(dim); fit(bigSub, 12.5f * dp, W * 0.40f); t.setShadowLayer(5 * dp, 0, 0, 0xFF02060C); c.drawText(bigSub, pad + 2 * dp, y + 17 * dp, t);
        }
        if (!right.isEmpty()) {
            t.setTextAlign(Paint.Align.RIGHT); t.setTypeface(med); t.setColor(fg); fit(right, (compact ? 15 : 18) * dp, W * 0.42f); float y = top + 22 * dp; t.setShadowLayer(5 * dp, 0, 0, 0xFF02060C); c.drawText(right, W - pad, y, t);
            t.setColor(dim); fit(rightSub, 12.5f * dp, W * 0.42f); c.drawText(rightSub, W - pad, y + 18 * dp, t); t.setTextAlign(Paint.Align.LEFT);
        }
        t.clearShadowLayer();
        float[] a = new float[21]; synchronized (g.anchors) { System.arraycopy(g.anchors, 0, a, 0, 21); }
        if (a[1] != 0) {
            t.setTextAlign(Paint.Align.CENTER);
            float step = (a[9] - a[0]) / 3 * W * 0.92f;
            for (int i = 0; i < 4; i++) {
                float x = a[i * 3] * W, y = a[i * 3 + 1] * H + a[i * 3 + 2] * H + (compact ? 7 : 11) * dp;
                boolean on = g.st.active == i;
                t.setTypeface(med); t.setColor(on ? 0xFFFFFFFF : fg); if (on) t.setShadowLayer(9 * dp, 0, 0, NeonViews.alpha(state, 0.9f)); String s1 = compact && step < 56 * dp && !sp1[i].isEmpty() ? String.valueOf(i + 1) : sp1[i]; fit(s1, (compact ? 11 : 13) * dp, step); c.drawText(s1, x, y, t); t.clearShadowLayer();
                if (compact) continue;
                t.setColor(on ? state : dim); fit(sp2[i], 12 * dp, step); c.drawText(sp2[i], x, y + 16 * dp, t);
            }
            t.setTextAlign(Paint.Align.LEFT);
            if (!compact) {
                callout(c, a[4 * 3] * W + a[4 * 3 + 2] * H * 0.75f, a[4 * 3 + 1] * H, W, bed, true, 0xFFFF9A4A, bot, H);
                callout(c, a[5 * 3] * W, a[5 * 3 + 1] * H, W, noz, false, state, bot, H);
            }
        }
        if (!hint.isEmpty() && !compact) { t.setTextAlign(Paint.Align.CENTER); t.setTypeface(med); t.setColor(NeonViews.alpha(dim, 0.55f + 0.45f * pulse)); fit(hint, 12 * dp, W - 2 * pad); c.drawText(hint, W / 2, bot + 6 * dp, t); }
        if (isShown()) postInvalidateDelayed(g.calm ? 90 : 40);
    }

    /** Выноска: точка на предмете, ломаная линия к краю экрана, подпись. */
    private void callout(Canvas c, float x, float y, float W, String s, boolean rightSide, int col, float bot, float H) {
        if (s.isEmpty()) return;
        t.setTypeface(med); t.setTextSize(12.5f * dp); float tw = t.measureText(s), pad = 12 * dp;
        float ty = rightSide ? y + 30 * dp : y + 26 * dp, x1 = rightSide ? W - pad - tw : pad + tw, xe = rightSide ? W - pad : pad;
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * dp); p.setColor(NeonViews.alpha(col, 0.75f));
        path.reset(); path.moveTo(x, y); path.lineTo(rightSide ? Math.max(x, x1 - 10 * dp) : Math.min(x, x1 + 10 * dp), ty + 4 * dp); path.lineTo(xe, ty + 4 * dp); c.drawPath(path, p);
        p.setStyle(Paint.Style.FILL); c.drawCircle(x, y, 3 * dp, p);
        t.setColor(fg); t.setShadowLayer(4 * dp, 0, 0, 0xFF02060C); c.drawText(s, rightSide ? x1 : pad, ty, t); t.clearShadowLayer();
    }

    private float lx, ly, dx, dy; private boolean moved;

    @Override public boolean onTouchEvent(MotionEvent e) {
        float H = getHeight(), W = getWidth();
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                if (e.getY() < g.stageTop * H - 4 * dp || e.getY() > g.stageBottom * H + 14 * dp) return false;
                lx = dx = e.getX(); ly = dy = e.getY(); moved = false; return true;
            case MotionEvent.ACTION_MOVE:
                if (!moved && Math.hypot(e.getX() - dx, e.getY() - dy) > 9 * dp) moved = true;
                if (moved) { g.drag += (e.getX() - lx) / W * 5f; g.tilt = Math.max(-12, Math.min(42, g.tilt + (e.getY() - ly) / H * 90)); }
                lx = e.getX(); ly = e.getY(); return true;
            case MotionEvent.ACTION_UP:
                if (moved || tap == null) return true;
                performClick();
                float[] a = new float[21]; synchronized (g.anchors) { System.arraycopy(g.anchors, 0, a, 0, 21); }
                for (int i = 0; i < 4; i++) if (Math.abs(dx - a[i * 3] * W) < W * 0.13f && dy > a[i * 3 + 1] * H - a[i * 3 + 2] * H && dy < a[i * 3 + 1] * H + a[i * 3 + 2] * H + 32 * dp) { tap.on(i); return true; }
                if (!compact && !noz.isEmpty() && dx < W * 0.36f && Math.abs(dy - (a[16] * H + 22 * dp)) < 20 * dp) { tap.on(5); return true; }
                if (!compact && !bed.isEmpty() && dx > W * 0.66f && Math.abs(dy - (a[13] * H + 26 * dp)) < 20 * dp) { tap.on(4); return true; }
                if (Math.hypot(dx - a[15] * W, dy - a[16] * H) < 30 * dp) { tap.on(5); return true; }
                tap.on(6); return true;
            default: return true;
        }
    }

    @Override public boolean performClick() { return super.performClick(); }
}
