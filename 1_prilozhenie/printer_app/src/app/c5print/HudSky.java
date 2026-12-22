package app.c5print;

import android.content.Context;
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
import android.os.SystemClock;

/** Живой фон остальных экранов в стиле главной сцены: глубокий синий, дышащее сияние, соты и пробегающая по ним волна. */
final class HudSky extends Drawable {
    private final Paint bg = new Paint(), glow = new Paint(), hex = new Paint(Paint.ANTI_ALIAS_FLAG), wave = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path cells = new Path();
    private final float dp;
    private final int accent;
    private final boolean still;
    private final Runnable tick = this::invalidateSelf;

    HudSky(Context c) {
        dp = c.getResources().getDisplayMetrics().density;
        accent = Theme.current(c).accent;
        still = c.getSharedPreferences("printer", Context.MODE_PRIVATE).getBoolean("holoCalm", false);
        for (Paint p : new Paint[]{hex, wave}) { p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp); }
        hex.setColor(NeonViews.alpha(accent, 0.045f));
    }

    @Override protected void onBoundsChange(Rect b) {
        cells.reset();
        float r = 27 * dp, sx = r * 1.7320508f, sy = r * 1.5f;
        for (int j = 0; j * sy < b.height() + r; j++) for (float x = (j & 1) * sx / 2; x < b.width() + sx; x += sx) {      // по три стороны на соту — соседние дают остальные
            float cy = j * sy, h = sx / 2;
            cells.moveTo(x - h, cy + r / 2); cells.lineTo(x - h, cy - r / 2); cells.lineTo(x, cy - r); cells.lineTo(x + h, cy - r / 2);
        }
        bg.setShader(new LinearGradient(0, 0, 0, Math.max(1, b.height()), new int[]{0xFF0A1728, 0xFF060E1A, 0xFF03070E}, null, Shader.TileMode.CLAMP));
        glow.setShader(new RadialGradient(b.width() / 2f, b.height() * 0.22f, Math.max(1, b.width() * 0.95f), NeonViews.alpha(accent, 0.20f), 0x00000000, Shader.TileMode.CLAMP));
    }

    @Override public void draw(Canvas c) {
        Rect b = getBounds();
        if (b.isEmpty()) return;
        float t = still ? 3 : (SystemClock.uptimeMillis() % 9000) / 9000f;
        c.save(); c.translate(b.left, b.top);
        c.drawRect(0, 0, b.width(), b.height(), bg);
        glow.setAlpha(still ? 170 : (int) (150 + 80 * Math.sin(SystemClock.uptimeMillis() / 700.0)));
        c.drawRect(0, 0, b.width(), b.height(), glow);
        c.drawPath(cells, hex);
        if (!still) {
            float y = t * (b.height() + 240 * dp) - 120 * dp;
            wave.setShader(new LinearGradient(0, y - 110 * dp, 0, y + 110 * dp, new int[]{0, NeonViews.alpha(accent, 0.28f), 0}, null, Shader.TileMode.CLAMP));
            c.save(); c.clipRect(0, y - 110 * dp, b.width(), y + 110 * dp); c.drawPath(cells, wave); c.restore();
            unscheduleSelf(tick); scheduleSelf(tick, SystemClock.uptimeMillis() + 60);
        }
        c.restore();
    }

    @Override public void setAlpha(int a) { }
    @Override public void setColorFilter(ColorFilter f) { }
    @Override public int getOpacity() { return PixelFormat.OPAQUE; }
}
