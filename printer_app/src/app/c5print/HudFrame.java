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
    static boolean ON = true;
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
        if (big && ch > 0) {                                      // скобки на срезах — «прицел» HUD
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.6f * DP); p.setStrokeCap(Paint.Cap.SQUARE);
            p.setColor((ACC & 0x00FFFFFF) | 0xC0000000);
            float k = 10 * DP;
            c.drawLine(l, t + ch + k, l, t + ch, p); c.drawLine(l, t + ch, l + ch, t, p); c.drawLine(l + ch, t, l + ch + k, t, p);
            c.drawLine(r, bt - ch - k, r, bt - ch, p); c.drawLine(r, bt - ch, r - ch, bt, p); c.drawLine(r - ch, bt, r - ch - k, bt, p);
        }
    }
}
