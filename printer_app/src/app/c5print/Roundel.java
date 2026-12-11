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
        // синий неон: мигает (быстрое двойное мигание раз в ~2 с) + красные молнии по кругу
        double bp = (t % 2.0);
        float blink = still ? 1 : (bp < 0.08 || (bp > 0.18 && bp < 0.26)) ? 0.25f : 0.8f + 0.2f * (float) Math.sin(t * 6);
        p.setShader(new RadialGradient(cx, cy, R, new int[]{((int) (0x90 * blink) << 24) | 0x2E8BFF, 0}, new float[]{0.6f, 1f}, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, R, p); p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(R * 0.10f); p.setColor(((int) (0x50 * blink) << 24) | 0x2E8BFF); c.drawCircle(cx, cy, R * 0.94f, p);
        p.setStrokeWidth(R * 0.035f); p.setColor(((int) (0xFF * blink) << 24) | 0x8CC8FF); c.drawCircle(cx, cy, R * 0.94f, p);
        p.setStyle(Paint.Style.FILL);
        if (!still) {
            long slot = (long) (t * 9);
            float red = 0.5f + 0.5f * (float) Math.sin(t * 3.1);
            for (int k = 0; k < 3; k++) {
                if (HudFrame.hash(slot * 7 + k) > 0.35f + 0.4f * (1 - red)) continue;
                double a0 = HudFrame.hash(slot * 3 + k) * Math.PI * 2, a1 = a0 + 0.5 + HudFrame.hash(slot * 5 + k) * 0.6;
                float rr = R * (0.96f + 0.05f * k);
                HudFrame.bolt(c, p, cx + (float) Math.cos(a0) * rr, cy + (float) Math.sin(a0) * rr, cx + (float) Math.cos(a1) * rr, cy + (float) Math.sin(a1) * rr,
                        slot * 31 + k, R * 0.10f, 0xFFFF1E2E);
            }
            p.setStyle(Paint.Style.FILL);
        }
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
