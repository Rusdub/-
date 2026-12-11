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
        if (PULSE && big) {                                      // дыхание рамки: 0.35…1, у каждой своя фаза
            double tt = android.os.SystemClock.uptimeMillis() / 1000.0;
            pulse = 0.35f + 0.65f * (float) (0.5 + 0.5 * Math.sin(tt * 2.2 + phase));
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * DP); p.setColor((ACC & 0x00FFFFFF) | ((int) (0x70 * pulse) << 24));
            c.drawPath(path, p);
            p.setStyle(Paint.Style.FILL);                       // M-полосы у левого верхнего среза
            float sx = l + ch + 14 * DP, sh = 3 * DP, sl = 18 * DP;
            int[] mc = {M1, M2, M3};
            for (int k = 0; k < 3; k++) {
                p.setColor((mc[k] & 0x00FFFFFF) | ((int) (255 * (0.55f + 0.45f * pulse)) << 24));
                c.drawRect(sx + k * (sl + 2 * DP), t - sh / 2 + 0.5f * DP, sx + k * (sl + 2 * DP) + sl, t + sh / 2 + 0.5f * DP, p);
            }
            // бегущий блик по верхней кромке
            float run = (float) ((tt * 0.25 + phase / 6.28) % 1.0);
            float bx = l + (r - l) * run;
            p.setShader(new LinearGradient(bx - 40 * DP, 0, bx + 40 * DP, 0, new int[]{0, (ACC & 0x00FFFFFF) | 0xE0000000, 0}, null, Shader.TileMode.CLAMP));
            c.drawRect(Math.max(l + ch, bx - 40 * DP), t - DP, Math.min(r, bx + 40 * DP), t + DP, p);
            p.setShader(null);
            unscheduleSelf(tick); scheduleSelf(tick, android.os.SystemClock.uptimeMillis() + 60);
        }
        if (big && ch > 0) {                                      // скобки на срезах — «прицел» HUD
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.6f * DP); p.setStrokeCap(Paint.Cap.SQUARE);
            p.setColor((ACC & 0x00FFFFFF) | ((int) (0xC0 * (PULSE ? 0.4f + 0.6f * pulse : 1)) << 24));
            float k = 10 * DP;
            c.drawLine(l, t + ch + k, l, t + ch, p); c.drawLine(l, t + ch, l + ch, t, p); c.drawLine(l + ch, t, l + ch + k, t, p);
            c.drawLine(r, bt - ch - k, r, bt - ch, p); c.drawLine(r, bt - ch, r - ch, bt, p); c.drawLine(r - ch, bt, r - ch - k, bt, p);
        }
    }
}
