package app.c5print;

import android.content.res.Resources;
import android.graphics.Bitmap;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;

/** Фон «BMW»: карбон, синие/красные отсветы по краям, хромовые «крылья» слева и справа с молниями. */
final class BmwBg extends Drawable {
    private static final float DP = Resources.getSystem().getDisplayMetrics().density;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint carbon = new Paint();
    private final Path wing = new Path();
    private final Runnable tick = this::invalidateSelf;
    private final boolean still;

    BmwBg(boolean still) {
        this.still = still;
        int s = (int) (8 * DP);
        Bitmap b = Bitmap.createBitmap(s * 2, s * 2, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        Paint q = new Paint(Paint.ANTI_ALIAS_FLAG);
        for (int i = 0; i < 2; i++) for (int j = 0; j < 2; j++) {             // плетение карбона: светлые/тёмные «клетки»
            boolean a = (i + j) % 2 == 0;
            q.setShader(new LinearGradient(i * s, j * s, a ? i * s + s : i * s, a ? j * s : j * s + s, 0xFF1A1D22, 0xFF0B0C0F, Shader.TileMode.CLAMP));
            c.drawRect(i * s, j * s, i * s + s, j * s + s, q);
        }
        carbon.setShader(new BitmapShader(b, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT));
    }

    @Override public void draw(Canvas c) {
        Rect b = getBounds();
        float w = b.width(), h = b.height();
        long now = android.os.SystemClock.uptimeMillis();
        double t = still ? 0 : now / 1000.0;
        c.drawRect(b, carbon);
        p.setShader(new LinearGradient(0, 0, 0, h, new int[]{0xB0000000, 0x60000000, 0xC0000000}, null, Shader.TileMode.CLAMP));
        c.drawRect(b, p);
        // отсветы: синий сверху слева, красный справа
        float br = 0.6f + 0.4f * (float) Math.sin(t * 1.3);
        p.setShader(new RadialGradient(w * 0.05f, h * 0.18f, w * 0.9f, ((int) (0x40 * br) << 24) | 0x1E6BFF, 0, Shader.TileMode.CLAMP));
        c.drawRect(b, p);
        p.setShader(new RadialGradient(w * 1.0f, h * 0.42f, w * 0.7f, ((int) (0x30 * (1.6f - br)) << 24) | 0xFF1E2E, 0, Shader.TileMode.CLAMP));
        c.drawRect(b, p);
        p.setShader(null);
        // хромовые крылья на уровне регулятора
        float cy = h * 0.36f, wh = Math.min(h * 0.22f, 220 * DP), ww = Math.min(w * 0.13f, 64 * DP);
        for (int side = 0; side < 2; side++) {
            float x0 = side == 0 ? 0 : w, d = side == 0 ? 1 : -1;
            wing.reset();
            wing.moveTo(x0, cy - wh / 2); wing.lineTo(x0 + d * ww * 0.55f, cy - wh / 2 + wh * 0.12f); wing.lineTo(x0 + d * ww, cy);
            wing.lineTo(x0 + d * ww * 0.55f, cy + wh / 2 - wh * 0.12f); wing.lineTo(x0, cy + wh / 2); wing.close();
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(x0, cy - wh / 2, x0 + d * ww, cy + wh / 2, new int[]{0xFF5A626C, 0xFF1C2026, 0xFF8A949E, 0xFF22272E}, null, Shader.TileMode.CLAMP));
            c.drawPath(wing, p); p.setShader(null);
            int col = side == 0 ? 0xFF2E8BFF : 0xFFFF2A3D;
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(2 * DP); p.setColor((col & 0x00FFFFFF) | ((int) (0xA0 * br) << 24));
            c.drawPath(wing, p);
            // молнии от крыла внутрь
            long slot = (long) (t * 2.2) + side * 977;
            if (!still && HudFrame.hash(slot) < 0.5f) {
                float ex = x0 + d * ww, ey = cy + (HudFrame.hash(slot * 3) - 0.5f) * wh * 0.6f;
                HudFrame.bolt(c, p, ex, ey, ex + d * (30 + HudFrame.hash(slot * 5) * 60) * DP, ey + (HudFrame.hash(slot * 7) - 0.5f) * 90 * DP, slot + now / 80, 9 * DP, col);
                if (HudFrame.hash(slot * 11) < 0.5f)
                    HudFrame.bolt(c, p, x0 + d * ww * 0.6f, cy - wh * 0.4f, x0 + d * ww * 0.3f, cy - wh * 0.4f - 70 * DP, slot * 13 + now / 90, 7 * DP, col);
            }
        }
        if (!still) { unscheduleSelf(tick); scheduleSelf(tick, now + 60); }
    }

    @Override public void setAlpha(int a) { }
    @Override public void setColorFilter(ColorFilter cf) { }
    @Override public int getOpacity() { return PixelFormat.OPAQUE; }
}
