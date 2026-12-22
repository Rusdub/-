package app.c5print;

import android.view.View;
import android.view.ViewGroup;
import android.widget.ScrollView;

/** Объёмный список: карточки у краёв экрана отклоняются вглубь, в середине — прямо к зрителю. */
final class HoloDeck3 {
    static void tilt(ScrollView sv, ViewGroup list) {
        sv.getViewTreeObserver().addOnScrollChangedListener(() -> place(sv, list));
        list.addOnLayoutChangeListener((v, l, t, r, b, a, c, d, e) -> place(sv, list));
    }

    private static void place(ScrollView sv, ViewGroup list) {
        int[] a = new int[2], b = new int[2]; sv.getLocationInWindow(a); list.getLocationInWindow(b); float h = Math.max(1, sv.getHeight()), dp = sv.getResources().getDisplayMetrics().density;
        for (int i = 0; i < list.getChildCount(); i++) {
            View v = list.getChildAt(i); float y = (b[1] - a[1] + v.getTop() + v.getHeight() / 2f) / h * 2 - 1;      // −1 верх, 1 низ
            float k = Math.max(0, Math.abs(y) - 0.45f) / 0.55f; k = Math.min(1.3f, k) * Math.signum(y);
            v.setCameraDistance(3200 * dp); v.setPivotX(v.getWidth() / 2f); v.setPivotY(y > 0 ? 0 : v.getHeight()); v.setRotationX(-26 * k); v.setScaleX(1 - 0.05f * Math.abs(k)); v.setAlpha(1 - 0.35f * Math.min(1, Math.abs(k)));
        }
    }
    private HoloDeck3() { }
}
