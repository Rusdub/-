package app.c5print;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * Камеры главного экрана: маленькие живые окна. Нажатие — то же самое окно, не прерывая видео, плавно выезжает
 * и вырастает над сценой; под ним появляются кнопки. Ещё раз, «назад» или ✕ — уезжает на место.
 */
final class HoloCams extends FrameLayout {
    final class Tile extends FrameLayout {
        final View slot, bar; final FrameLayout f; final int keep; final TextView name, x; final float[] r = new float[4]; float k; ValueAnimator an;
        Tile(String title, FrameLayout f, int keep, View slot, View bar) {
            super(HoloCams.this.getContext()); this.f = f; this.keep = keep; this.slot = slot; this.bar = bar;
            GradientDrawable g = new HudFrame(); g.setCornerRadius(16 * dp); g.setColor(0xE0060D18); g.setStroke(Math.round(1.3f * dp), NeonViews.alpha(accent, 0.6f)); setBackground(g);
            int m = Math.round(3 * dp); LayoutParams p = new LayoutParams(-1, -1); p.setMargins(m, m, m, m); addView(f, p);
            name = label(title, 11); LayoutParams np = new LayoutParams(-2, -2, Gravity.START | Gravity.BOTTOM); np.setMargins(m * 2, 0, 0, m * 2); addView(name, np);
            x = label("✕", 18); x.setContentDescription("Свернуть камеру"); x.setPadding(m * 4, m * 2, m * 4, m * 2); LayoutParams xp = new LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM); xp.setMargins(0, 0, m * 2, m * 2); addView(x, xp); x.setOnClickListener(v -> close());
            setContentDescription(title); setOnClickListener(v -> { if (big != this) open(this); }); extras(false);
        }
        private void extras(boolean on) { for (int i = keep; i < f.getChildCount(); i++) f.getChildAt(i).setVisibility(on ? VISIBLE : GONE); x.setVisibility(on ? VISIBLE : GONE); }
        /** Маленькое окно забирает нажатие себе; у выросшего работают свои кнопки. */
        @Override public boolean onInterceptTouchEvent(MotionEvent e) { return big != this; }
        void go(boolean on) {
            if (an != null) an.cancel(); if (on) { bringToFront(); extras(true); } else extras(false);
            an = ValueAnimator.ofFloat(k, on ? 1 : 0); an.setDuration(calm ? 1 : 340); an.setInterpolator(new DecelerateInterpolator(1.6f));
            an.addUpdateListener(a -> { k = (float) a.getAnimatedValue(); put(this); }); an.start();
        }
    }

    private final float dp; private final int accent; private final boolean calm; final List<Tile> all = new ArrayList<>(); Tile big; int safeTop; Runnable onChange;

    HoloCams(Context c, int accent, boolean calm) { super(c); this.accent = accent; this.calm = calm; dp = c.getResources().getDisplayMetrics().density; }

    private TextView label(String s, float sp) {
        TextView t = new TextView(getContext()); t.setText(s); t.setTextSize(sp); t.setTextColor(Color.WHITE); t.setSingleLine(true); int q = Math.round(6 * dp); t.setPadding(q, q / 3, q, q / 3);
        GradientDrawable g = new GradientDrawable(); g.setColor(0x99060D18); g.setCornerRadius(8 * dp); t.setBackground(g); return t;
    }

    /** keep — сколько первых слоёв окна видно и в маленьком виде (картинка и её состояние). */
    Tile add(String title, FrameLayout f, int keep, View slot, View bar) { Tile t = new Tile(title, f, keep, slot, bar); all.add(t); addView(t, new LayoutParams(1, 1)); if (bar != null) { bar.setVisibility(GONE); addView(bar, new LayoutParams(-1, -2)); } return t; }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) { super.onSizeChanged(w, h, ow, oh); post(this::place); }
    void place() { for (Tile t : all) put(t); }

    private void put(Tile t) {
        if (getWidth() == 0 || t.slot.getWidth() == 0) return;
        int[] a = new int[2], b = new int[2]; getLocationInWindow(a); t.slot.getLocationInWindow(b);
        float x = b[0] - a[0], y = b[1] - a[1], w = t.slot.getWidth(), h = t.slot.getHeight(), m = 8 * dp, W = getWidth() - 2 * m, H = Math.min(W * 9 / 16, getHeight() * 0.6f), k = t.k;
        LayoutParams p = (LayoutParams) t.getLayoutParams(); int l = Math.round(x + (m - x) * k), tp = Math.round(y + (safeTop - y) * k), nw = Math.round(w + (W - w) * k), nh = Math.round(h + (H - h) * k);
        if (p.leftMargin != l || p.topMargin != tp || p.width != nw || p.height != nh) { p.leftMargin = l; p.topMargin = tp; p.width = nw; p.height = nh; t.setLayoutParams(p); }
        if (t.bar != null) { t.bar.setVisibility(k > 0.02f ? VISIBLE : GONE); t.bar.setAlpha(k); LayoutParams q = (LayoutParams) t.bar.getLayoutParams(); q.leftMargin = q.rightMargin = Math.round(m); if (q.topMargin != tp + nh) { q.topMargin = tp + nh; t.bar.setLayoutParams(q); } }
    }

    void open(Tile t) { if (onChange != null) onChange.run(); if (big != null && big != t) { Tile o = big; big = null; o.go(false); } big = t; t.go(true); if (t.bar != null) t.bar.bringToFront(); }
    boolean close() { if (big == null) return false; Tile t = big; big = null; t.go(false); return true; }
}
