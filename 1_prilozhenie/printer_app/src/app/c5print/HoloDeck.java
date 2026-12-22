package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.OvershootInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * Один экран: поверх живой 3D-сцены висят маленькие живые виджеты. Нажатие — виджет вырастает из своего места поверх остальных,
 * сцена и соседи продолжают жить под ним. Закрыть: ✕, «назад» или нажатие мимо.
 */
final class HoloDeck extends FrameLayout {
    /** Рисует живое содержимое виджета. */
    interface Mini { void draw(Canvas c, RectF r, HoloDeck d, float t); }

    final class W extends View {
        final String title, ico; final Mini mini; View content; RectF from; final NeonViews.Ico ic; int side;
        private final RectF r = new RectF(); private final HudFrame bg = new HudFrame();
        W(String title, String ico, Mini mini) {
            super(HoloDeck.this.getContext()); this.title = title; this.ico = ico; this.mini = mini; ic = new NeonViews.Ico(ico, accent);
            setContentDescription(title); setOnClickListener(v -> open(this)); setCameraDistance(2600 * dp);
        }
        @Override protected void onDraw(Canvas c) {
            float t = SystemClock.uptimeMillis() % 1000000 / 1000f, w = getWidth(), h = getHeight(), pulse = 0.5f + 0.5f * (float) Math.sin(t * 2.1 + side);
            bg.setColor(0xB3081523); bg.setCornerRadius(18 * dp); bg.setStroke(Math.round(1.1f * dp), NeonViews.alpha(accent, 0.38f + 0.22f * pulse)); bg.setBounds(0, 0, getWidth(), getHeight()); bg.draw(c);
            int s = Math.round(15 * dp), x = Math.round(9 * dp), y = Math.round(7 * dp); ic.setBounds(x, y, x + s, y + s); ic.draw(c);
            tp.setTypeface(med); tp.setTextAlign(Paint.Align.LEFT); tp.setColor(dim); fit(title, 11.5f, w - x - s - 14 * dp); c.drawText(title, x + s + 5 * dp, y + s - 3 * dp, tp);
            r.set(9 * dp, y + s + 4 * dp, w - 9 * dp, h - 8 * dp);
            try { mini.draw(c, r, HoloDeck.this, t); } catch (RuntimeException ignored) { }
            if (isShown() && opened != this) postInvalidateDelayed(calm ? 500 : 66);
        }
    }

    final float dp; final int accent, fg, dim; boolean calm;
    final Paint tp = new Paint(Paint.ANTI_ALIAS_FLAG), pp = new Paint(Paint.ANTI_ALIAS_FLAG);
    static final Typeface med = Typeface.create("sans-serif-medium", Typeface.NORMAL), thin = Typeface.create("sans-serif-light", Typeface.NORMAL);
    final List<W> all = new ArrayList<>();
    W opened; private LinearLayout panel; private ScrollView scroll;
    int safeTop;                                             // ниже этой линии может стоять открытый виджет
    Runnable onChange;

    HoloDeck(Context c, Theme T, boolean calm) {
        super(c); dp = c.getResources().getDisplayMetrics().density; accent = T.accent; fg = 0xFFDDEBFA; dim = 0xFF9DB9D2; this.calm = calm; setClipChildren(false);
    }

    int px(float v) { return Math.round(v * dp); }
    void fit(String s, float sp, float max) { tp.setTextSize(sp * dp); float w = tp.measureText(s); if (w > max && w > 0) tp.setTextSize(Math.max(8.5f * dp, sp * dp * max / w)); }
    /** Строка по месту: сама ужимается под ширину. Возвращает низ строки. */
    float line(Canvas c, String s, float x, float y, float max, float sp, int col, boolean big) {
        tp.setTypeface(big ? thin : med); tp.setTextAlign(Paint.Align.LEFT); tp.setColor(col); fit(s, sp, max); c.drawText(s, x, y, tp); return y;
    }
    void bar(Canvas c, float x, float y, float w, float f, int col, float t) {
        pp.setStyle(Paint.Style.FILL); pp.setColor(0x2DFFFFFF); c.drawRoundRect(x, y, x + w, y + 4 * dp, 2 * dp, 2 * dp, pp);
        f = Math.max(0, Math.min(1, f)); if (f <= 0.01f) return;
        pp.setColor(NeonViews.alpha(col, 0.75f + 0.25f * (float) Math.sin(t * 3))); c.drawRoundRect(x, y, x + w * f, y + 4 * dp, 2 * dp, 2 * dp, pp);
    }
    void ring(Canvas c, float cx, float cy, float rad, float f, int col, float t) {
        pp.setStyle(Paint.Style.STROKE); pp.setStrokeWidth(4 * dp); pp.setColor(0x26FFFFFF); c.drawCircle(cx, cy, rad, pp);
        pp.setColor(col); RectF o = new RectF(cx - rad, cy - rad, cx + rad, cy + rad); c.drawArc(o, -90, 360 * Math.max(0, Math.min(1, f)), false, pp);
        pp.setStrokeWidth(1.2f * dp); pp.setColor(NeonViews.alpha(col, 0.55f)); float g = rad + 5 * dp; o.set(cx - g, cy - g, cx + g, cy + g);
        for (int i = 0; i < 3; i++) c.drawArc(o, t * 40 % 360 + i * 120, 52, false, pp);
    }

    W add(String title, String ico, View content, Mini m) { W w = new W(title, ico, m); w.side = all.size(); w.content = content; all.add(w); return w; }

    /** Ряд виджетов, чуть развёрнутых к зрителю, как стёкла вокруг сцены. */
    LinearLayout row(int heightDp, W... ws) {
        LinearLayout l = new LinearLayout(getContext()); l.setClipChildren(false);
        for (int i = 0; i < ws.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, px(heightDp), 1); p.setMargins(i == 0 ? 0 : px(8), 0, 0, 0); l.addView(ws[i], p);
            ws[i].setRotationY(ws.length == 1 ? 0 : 9f - 18f * i / (ws.length - 1));
        }
        return l;
    }

    /** Раздел без своего виджета: вырастает прямо из нажатой подписи на сцене. */
    void open(W w, RectF from) { w.from = from; open(w); }
    private RectF at(W w) {
        if (w.getParent() == null) return w.from != null ? w.from : new RectF(getWidth() * 0.4f, getHeight() * 0.45f, getWidth() * 0.6f, getHeight() * 0.55f);
        int[] a = new int[2], b = new int[2]; getLocationInWindow(a); w.getLocationInWindow(b); return new RectF(b[0] - a[0], b[1] - a[1], b[0] - a[0] + w.getWidth(), b[1] - a[1] + w.getHeight());
    }

    void open(W w) {
        if (opened == w) { close(); return; }
        if (opened != null) drop();
        View ct = w.content; if (ct == null || getWidth() == 0) return;
        opened = w;
        panel = new LinearLayout(getContext()); panel.setOrientation(LinearLayout.VERTICAL); panel.setClickable(true);
        GradientDrawable g = new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xF60B1A2B, 0xFA060D18}); g.setCornerRadius(px(20)); g.setStroke(px(1.4f), NeonViews.alpha(accent, 0.75f)); panel.setBackground(g);
        LinearLayout h = new LinearLayout(getContext()); h.setGravity(Gravity.CENTER_VERTICAL); h.setPadding(px(14), px(6), px(4), 0);
        ImageView iv = new ImageView(getContext()); iv.setImageDrawable(new NeonViews.Ico(w.ico, accent)); h.addView(iv, new LinearLayout.LayoutParams(px(20), px(20)));
        TextView tv = new TextView(getContext()); tv.setText(w.title); tv.setTextColor(fg); tv.setTextSize(16); tv.setTypeface(med); tv.setPadding(px(9), 0, 0, 0); h.addView(tv, new LinearLayout.LayoutParams(0, -2, 1));
        TextView x = new TextView(getContext()); x.setText("✕"); x.setTextColor(dim); x.setTextSize(18); x.setGravity(Gravity.CENTER); x.setContentDescription("Закрыть"); x.setOnClickListener(v -> close()); h.addView(x, new LinearLayout.LayoutParams(px(46), px(42)));
        panel.addView(h);
        final int max = Math.round((getHeight() - safeTop) * 0.70f) - px(50);
        scroll = new ScrollView(getContext()) { @Override protected void onMeasure(int a, int b) { super.onMeasure(a, MeasureSpec.makeMeasureSpec(max, MeasureSpec.AT_MOST)); } };
        scroll.setVerticalFadingEdgeEnabled(true);
        if (ct.getParent() instanceof ViewGroup) ((ViewGroup) ct.getParent()).removeView(ct);
        ct.setVisibility(VISIBLE); scroll.addView(ct, new FrameLayout.LayoutParams(-1, -2)); panel.addView(scroll, new LinearLayout.LayoutParams(-1, -2));
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-1, -2); lp.setMargins(px(10), 0, px(10), 0); addView(panel, lp);
        final LinearLayout pn = panel; pn.setAlpha(0);
        final RectF o = at(w); final float wx = o.left, wy = o.top, ww = o.width(), wh = o.height();
        pn.addOnLayoutChangeListener((v, l, t, r, bt, ol, ot, or, ob) -> { if (bt - t != ob - ot) place(pn, wy + wh / 2); });
        pn.post(() -> {
            if (opened != w) return;
            place(pn, wy + wh / 2); w.setAlpha(0.25f);
            if (calm || pn.getWidth() == 0) { pn.setAlpha(1); return; }
            pn.setCameraDistance(3000 * dp); pn.setPivotX(wx + ww / 2 - pn.getLeft()); pn.setPivotY(Math.max(0, Math.min(pn.getHeight(), wy + wh / 2 - pn.getTranslationY())));
            pn.setScaleX(ww / pn.getWidth()); pn.setScaleY(Math.min(1, wh / Math.max(1, pn.getHeight()))); pn.setRotationY(w.getRotationY() * 3); pn.setAlpha(0.3f);
            pn.animate().scaleX(1).scaleY(1).rotationY(0).alpha(1).setDuration(300).setInterpolator(new OvershootInterpolator(0.9f)).start();
        });
        if (onChange != null) onChange.run();
    }

    /** Поставить открытый виджет рядом с его местом, не вылезая за экран. */
    private void place(View pn, float cy) { pn.setTranslationY(Math.max(safeTop, Math.min(getHeight() - pn.getHeight() - px(10), cy - pn.getHeight() / 2f))); }

    private void drop() {
        W w = opened; opened = null; LinearLayout p = panel; panel = null; if (w == null) return;
        w.setAlpha(1); w.invalidate(); scroll.removeAllViews(); if (p != null) { p.animate().cancel(); removeView(p); }
    }

    boolean close() {
        if (opened == null) return false;
        final LinearLayout p = panel; final W w = opened;
        if (calm || p == null) { drop(); if (onChange != null) onChange.run(); return true; }
        opened = null; panel = null; w.setAlpha(1); w.invalidate(); final ScrollView sc = scroll;
        p.animate().cancel(); p.animate().scaleX(at(w).width() / Math.max(1, p.getWidth())).scaleY(0.15f).alpha(0).setDuration(170).setInterpolator(new DecelerateInterpolator())
                .withEndAction(() -> { sc.removeAllViews(); removeView(p); }).start();
        if (onChange != null) onChange.run();
        return true;
    }

    /** Нажатие мимо открытого виджета и мимо соседей — закрыть. */
    private boolean outside;
    @Override public boolean onInterceptTouchEvent(android.view.MotionEvent e) {
        if (e.getActionMasked() != android.view.MotionEvent.ACTION_DOWN || opened == null || panel == null) return false;
        float y = e.getY(), t = panel.getTranslationY();
        if (y >= t && y <= t + panel.getHeight()) return false;
        int[] a = new int[2], b = new int[2]; getLocationInWindow(a);
        for (W w : all) { if (w == opened || !w.isShown()) continue; w.getLocationInWindow(b); if (e.getX() + a[0] >= b[0] && e.getX() + a[0] <= b[0] + w.getWidth() && y + a[1] >= b[1] && y + a[1] <= b[1] + w.getHeight()) return false; }
        return outside = true;
    }
    @Override public boolean onTouchEvent(android.view.MotionEvent e) {
        if (!outside) return false;
        if (e.getActionMasked() == android.view.MotionEvent.ACTION_UP) { outside = false; close(); } else if (e.getActionMasked() == android.view.MotionEvent.ACTION_CANCEL) outside = false;
        return true;
    }
}
