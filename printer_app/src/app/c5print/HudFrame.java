package app.c5print;

import android.content.res.Resources;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.drawable.GradientDrawable;

/**
 * HUD-рамка (стиль «Джарвис») для всех окон: прямоугольник со срезанными углами (левый верхний и правый нижний),
 * тонкая циановая обводка, у крупных блоков — светлые «скобки» на срезах. Заменяет скруглённые GradientDrawable
 * один к одному: те же setColor / setColors / setStroke / setCornerRadius; круги (OVAL) рисуются как раньше.
 */
public class HudFrame extends GradientDrawable {
    static int ACC = 0xFF00E5FF;                 // цвет скобок и обводки по умолчанию (акцент темы)
    static boolean ON = true, PULSE;
    static final int M1 = 0xFF3FA9F5, M2 = 0xFF1C69D4, M3 = 0xFFE4002B;   // BMW M: голубой, синий, красный
    static volatile long KICK;
    /** Вспышка всех рамок — при изменении параметров. */
    static void kick() { KICK = android.os.SystemClock.uptimeMillis(); }
    private static boolean red(int c) { return ((c >> 16) & 255) > 180 && ((c >> 8) & 255) < 120; }
    private static int mixW(int c) { int r = ((c >> 16) & 255), g = ((c >> 8) & 255), b = c & 255; return 0xFF000000 | ((r + 255) / 2 << 16) | ((g + 255) / 2 << 8) | ((b + 255) / 2); }
    static float hash(long n) { n = (n ^ 0x5DEECE66DL) * 0x9E3779B97F4A7C15L; n ^= n >>> 29; return ((n >>> 40) & 0xFFFFFF) / (float) 0x1000000; }
    private static final Path BP = new Path();
    /** Ломаная молния от (x0,y0) к (x1,y1): светящийся ореол + белая сердцевина. */
    static void bolt(Canvas c, Paint p, float x0, float y0, float x1, float y1, long seed, float amp, int col) {
        float dx = x1 - x0, dy = y1 - y0, len = (float) Math.hypot(dx, dy);
        if (len < 2) return;
        float nx = -dy / len, ny = dx / len;
        int n = Math.max(4, (int) (len / (9 * DP)));
        BP.reset(); BP.moveTo(x0, y0);
        for (int i = 1; i < n; i++) {
            float u = i / (float) n, o = (hash(seed * 101 + i) - 0.5f) * 2 * amp * (float) Math.sin(Math.PI * u);
            BP.lineTo(x0 + dx * u + nx * o, y0 + dy * u + ny * o);
        }
        BP.lineTo(x1, y1);
        p.setStyle(Paint.Style.STROKE); p.setStrokeJoin(Paint.Join.MITER); p.setShader(null);
        p.setStrokeWidth(6 * DP); p.setColor((col & 0x00FFFFFF) | 0x30000000); c.drawPath(BP, p);
        p.setStrokeWidth(2.6f * DP); p.setColor((col & 0x00FFFFFF) | 0x90000000); c.drawPath(BP, p);
        p.setStrokeWidth(1.1f * DP); p.setColor(0xF0FFFFFF); c.drawPath(BP, p);
    }
    private final Runnable tick = this::invalidateSelf;
    private final float phase = (float) Math.random() * 6.28f;
    private static final float DP = Resources.getSystem().getDisplayMetrics().density;

    private int fill, sw, sc;
    private int[] grad;
    private Orientation ori = Orientation.TOP_BOTTOM;
    private float rad;
    private boolean oval, stroke;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();

    public HudFrame() { super(); }
    public HudFrame(Orientation o, int[] c) { super(o, c); ori = o; grad = c; }

    @Override public void setColor(int c) { super.setColor(c); fill = c; grad = null; }
    @Override public void setColors(int[] c) { super.setColors(c); grad = c; }
    @Override public void setOrientation(Orientation o) { super.setOrientation(o); ori = o; }
    @Override public void setStroke(int w, int c) { super.setStroke(w, c); sw = w; sc = c; stroke = true; }
    @Override public void setCornerRadius(float r) { super.setCornerRadius(r); rad = r; }
    @Override public void setShape(int s) { super.setShape(s); oval = s == OVAL; }

    @Override public void draw(Canvas c) {
        if (!ON || oval) { super.draw(c); return; }
        Rect b = getBounds();
        float w = b.width(), h = b.height();
        if (w <= 0 || h <= 0) return;
        float ch = rad <= 0 ? 0 : Math.min(Math.min(rad * 0.6f, 12 * DP), Math.min(w, h) * 0.3f);
        float in = stroke ? sw / 2f : 0.5f * DP;
        float l = b.left + in, t = b.top + in, r = b.right - in, bt = b.bottom - in;
        path.reset();
        path.moveTo(l + ch, t); path.lineTo(r, t); path.lineTo(r, bt - ch); path.lineTo(r - ch, bt); path.lineTo(l, bt); path.lineTo(l, t + ch); path.close();
        p.setStyle(Paint.Style.FILL);
        if (grad != null && grad.length >= 2) {
            float x0 = l, y0 = t, x1 = l, y1 = bt;
            switch (ori) {
                case LEFT_RIGHT: x1 = r; y1 = t; break;
                case RIGHT_LEFT: x0 = r; x1 = l; y1 = t; break;
                case BOTTOM_TOP: y0 = bt; y1 = t; break;
                case TL_BR: x1 = r; break;
                case BR_TL: x0 = r; y0 = bt; y1 = t; break;
                case BL_TR: y0 = bt; x1 = r; y1 = t; break;
                case TR_BL: x0 = r; x1 = l; break;
                default: break;
            }
            p.setShader(new LinearGradient(x0, y0, x1, y1, grad, null, Shader.TileMode.CLAMP));
        } else { p.setShader(null); p.setColor(fill); }
        c.drawPath(path, p);
        p.setShader(null);
        boolean big = w > 110 * DP && h > 56 * DP;
        int sCol = stroke ? sc : (rad > 0 && (fill >>> 24) < 0x90 && (big || grad != null)) ? (ACC & 0x00FFFFFF) | 0x38000000 : 0;
        if (sCol != 0 && (!stroke || sw > 0)) {
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(stroke ? sw : DP); p.setColor(sCol);
            c.drawPath(path, p);
        }
        float pulse = 1;
        if (PULSE && big) {                                      // неон: свечение дышит, по кромке бьют молнии; при изменении — вспышка
            long now = android.os.SystemClock.uptimeMillis();
            double tt = now / 1000.0;
            float kick = Math.max(0, 1 - (now - KICK) / 600f);
            pulse = 0.55f + 0.45f * (float) (0.5 + 0.5 * Math.sin(tt * 2.4 + phase));
            pulse = Math.min(1.4f, pulse + kick);
            int base = stroke && sc != 0 && red(sc) ? 0xFFFF2A3D : ACC;
            int rgb = base & 0x00FFFFFF;
            p.setStyle(Paint.Style.STROKE); p.setStrokeJoin(Paint.Join.ROUND);
            float[] ws = {9, 5, 2.6f, 1.2f}; int[] al = {0x14, 0x2A, 0x60, 0xFF};
            for (int k = 0; k < 4; k++) {
                p.setStrokeWidth(ws[k] * DP);
                p.setColor(k == 3 ? (0x00FFFFFF & mixW(base)) | ((int) Math.min(255, 200 * pulse) << 24) : rgb | ((int) Math.min(255, al[k] * pulse) << 24));
                c.drawPath(path, p);
            }
            // молния: в случайные моменты (у каждой рамки свои), при «вспышке» — сразу на двух кромках
            long slot = (long) Math.floor(tt * 1.1 + phase);
            float inSlot = (float) (tt * 1.1 + phase - slot);
            boolean strike = hash(slot * 31 + (long) (phase * 1000)) < 0.22f && inSlot < 0.16f;
            if (strike || kick > 0.3f) {
                int n = kick > 0.3f ? 2 : 1;
                for (int e = 0; e < n; e++) {
                    int edge = (int) (hash(slot * 7 + e * 13 + (long) (phase * 100)) * 4);
                    float u0 = hash(slot * 3 + e) * 0.5f, u1 = u0 + 0.25f + hash(slot * 5 + e) * 0.25f;
                    float x0, y0, x1, y1;
                    switch (edge) {
                        case 0: x0 = l + (r - l) * u0; x1 = l + (r - l) * u1; y0 = y1 = t; break;
                        case 1: x0 = x1 = r; y0 = t + (bt - t) * u0; y1 = t + (bt - t) * u1; break;
                        case 2: x0 = l + (r - l) * u0; x1 = l + (r - l) * u1; y0 = y1 = bt; break;
                        default: x0 = x1 = l; y0 = t + (bt - t) * u0; y1 = t + (bt - t) * u1;
                    }
                    bolt(c, p, x0, y0, x1, y1, slot * 17 + e + (long) (now / 70), 7 * DP, base);
                }
            }
            unscheduleSelf(tick); scheduleSelf(tick, now + 50);
        }
        if (PULSE && !big && stroke && sw > 0) {               // мелкие кнопки — ровное неоновое свечение
            int base = red(sc) ? 0xFFFF2A3D : (sc >>> 24) > 0x60 ? sc : ACC;
            p.setStyle(Paint.Style.STROKE); p.setStrokeJoin(Paint.Join.ROUND);
            p.setStrokeWidth(5 * DP); p.setColor((base & 0x00FFFFFF) | 0x22000000); c.drawPath(path, p);
            p.setStrokeWidth(2.2f * DP); p.setColor((base & 0x00FFFFFF) | 0x55000000); c.drawPath(path, p);
        }
        if (big && ch > 0 && !PULSE) {                                      // скобки на срезах — «прицел» HUD
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.6f * DP); p.setStrokeCap(Paint.Cap.SQUARE);
            p.setColor((ACC & 0x00FFFFFF) | ((int) (0xC0 * (PULSE ? 0.4f + 0.6f * pulse : 1)) << 24));
            float k = 10 * DP;
            c.drawLine(l, t + ch + k, l, t + ch, p); c.drawLine(l, t + ch, l + ch, t, p); c.drawLine(l + ch, t, l + ch + k, t, p);
            c.drawLine(r, bt - ch - k, r, bt - ch, p); c.drawLine(r, bt - ch, r - ch, bt, p); c.drawLine(r - ch, bt, r - ch - k, bt, p);
        }
    }
}
