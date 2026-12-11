package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.SweepGradient;
import android.graphics.Typeface;
import android.view.View;

/** Круглая эмблема в стиле BMW: хромовый обод, чёрное кольцо с буквами, бело-синие четверти; вращается монетой. */
final class Roundel extends View {
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path arc = new Path();
    private final RectF r = new RectF();
    private final long t0 = android.os.SystemClock.uptimeMillis();
    private final boolean still;

    Roundel(Context c) {
        super(c);
        float sc = 1;
        try { sc = android.provider.Settings.Global.getFloat(c.getContentResolver(), android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f); } catch (Throwable ignored) { }
        still = sc == 0;
        tp.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
        tp.setColor(0xFFFFFFFF); tp.setTextAlign(Paint.Align.CENTER);
    }

    @Override protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), R = Math.min(w, h) / 2f - 2, cx = w / 2f, cy = h / 2f;
        double t = still ? 0 : (android.os.SystemClock.uptimeMillis() - t0) / 1000.0;
        // монета: полный оборот за 6 с, на лицевой стороне задерживается
        double ph = (t % 6.0) / 6.0, ang = ph < 0.55 ? 0 : (ph - 0.55) / 0.45 * Math.PI * 2;
        float sx = (float) Math.cos(ang);
        // свечение
        p.setShader(new RadialGradient(cx, cy, R * 1.0f, new int[]{0x553FA9F5, 0}, null, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, R, p); p.setShader(null);
        c.save();
        c.scale(Math.max(0.04f, Math.abs(sx)), 1, cx, cy);
        float Rr = R * 0.92f;
        // хромовый обод
        p.setShader(new SweepGradient(cx, cy, new int[]{0xFFF4F6F8, 0xFF6C7580, 0xFFE6EAEE, 0xFF4E5660, 0xFFF4F6F8}, null));
        c.drawCircle(cx, cy, Rr, p); p.setShader(null);
        // чёрное кольцо
        p.setColor(0xFF0B0B0C); c.drawCircle(cx, cy, Rr * 0.93f, p);
        // буквы по дуге
        float ringR = Rr * 0.72f;
        tp.setTextSize(Rr * 0.30f);
        arc.reset(); r.set(cx - ringR, cy - ringR, cx + ringR, cy + ringR);
        arc.addArc(r, 180, 180);
        c.drawTextOnPath("B   M   W", arc, 0, tp.getTextSize() * 0.36f, tp);
        // тонкий хром внутри
        p.setColor(0xFFB8C0C8); c.drawCircle(cx, cy, Rr * 0.56f, p);
        // четверти
        float ir = Rr * 0.52f;
        r.set(cx - ir, cy - ir, cx + ir, cy + ir);
        boolean back = sx < 0;
        int blue = 0xFF0A6BC2, white = 0xFFF7F9FB;
        p.setColor(back ? white : blue); c.drawArc(r, 270, 90, true, p); c.drawArc(r, 90, 90, true, p);
        p.setColor(back ? blue : white); c.drawArc(r, 0, 90, true, p); c.drawArc(r, 180, 90, true, p);
        // блик по эмблеме
        float gl = (float) ((t * 0.4) % 1.0) * 2 - 0.5f;
        p.setShader(new android.graphics.LinearGradient(cx - Rr + gl * 2 * Rr - Rr * 0.3f, cy - Rr, cx - Rr + gl * 2 * Rr + Rr * 0.3f, cy + Rr,
                new int[]{0, 0x55FFFFFF, 0}, null, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, Rr, p); p.setShader(null);
        c.restore();
        if (!still) postInvalidateOnAnimation();
    }
}
