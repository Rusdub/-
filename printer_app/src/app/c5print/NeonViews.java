package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.SweepGradient;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.View;

/** Живые элементы неонового экрана: кольцо прогресса со шкалой, термометры-кольца, катушки, значки. Свечение — несколько проходов
 *  с убывающей яркостью (работает на аппаратном ускорении, без программного слоя). */
final class NeonViews {
    private NeonViews() { }

    static int alpha(int c, float a) { return (Math.max(0, Math.min(255, Math.round(255 * a))) << 24) | (c & 0x00FFFFFF); }

    static int mix(int a, int b, float t) {
        int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
        return 0xFF000000 | (Math.round(ar + (br - ar) * t) << 16) | (Math.round(ag + (bg - ag) * t) << 8) | Math.round(ab + (bb - ab) * t);
    }

    /** Дуга со свечением: 3 широких полупрозрачных прохода + сама линия. */
    static void glowArc(Canvas c, RectF r, float start, float sweep, float w, Paint p, int color, float glow) {
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeCap(Paint.Cap.ROUND);
        Shader sh = p.getShader();
        for (int i = 3; i >= 1; i--) {
            p.setStrokeWidth(w * (1 + i * 0.9f));
            p.setColor(alpha(color, glow * 0.10f / i * 2));
            if (sh != null) p.setAlpha(Math.round(255 * glow * 0.10f / i * 2));
            c.drawArc(r, start, sweep, false, p);
        }
        p.setStrokeWidth(w);
        p.setColor(color);
        if (sh != null) p.setAlpha(255);
        c.drawArc(r, start, sweep, false, p);
    }

    static void glowDot(Canvas c, float x, float y, float r, Paint p, int color, float glow) {
        p.setShader(null);
        p.setStyle(Paint.Style.FILL);
        for (int i = 3; i >= 1; i--) { p.setColor(alpha(color, glow * 0.16f / i)); c.drawCircle(x, y, r * (1 + i * 0.9f), p); }
        p.setColor(Color.WHITE); c.drawCircle(x, y, r * 0.55f, p);
        p.setColor(alpha(color, 0.9f)); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(r * 0.45f); c.drawCircle(x, y, r * 0.75f, p);
    }

    // ------------------------------------------------------------------ большое кольцо прогресса
    static final class HeroRing extends View {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rf = new RectF();
        private float target = -1, shown = 0;
        private String big = "•", l1 = "", l2 = "";
        private int c1 = 0xFF00E5FF, c2 = 0xFFFF3DCB, track = 0x14FFFFFF, fg = 0xFFEAF2FF, dim = 0xFF8FB8FF;
        private final long t0 = SystemClock.uptimeMillis();
        private final float dp;
        private boolean live;              // идёт печать — шкала «дышит», комета бежит

        HeroRing(Context c) { super(c); dp = c.getResources().getDisplayMetrics().density; tp.setTextAlign(Paint.Align.CENTER); }

        void style(int track, int fg, int dim, Typeface tf) { this.track = track; this.fg = fg; this.dim = dim; tp.setTypeface(tf); }

        /** Совместимо с прежним кольцом: доля (−1 — без дуги), крупная надпись, подпись. */
        void set(float frac, String big, String sub, int from, int to) { set(frac, big, sub, "", from, to, frac >= 0); }

        void set(float frac, String big, String l1, String l2, int from, int to, boolean live) {
            this.target = frac; this.big = big; this.l1 = l1 == null ? "" : l1; this.l2 = l2 == null ? "" : l2; this.c1 = from; this.c2 = to; this.live = live;
            invalidate();
        }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight(), cx = w / 2, cy = h / 2, R = Math.min(w, h) / 2 - 3 * dp;
            float t = (SystemClock.uptimeMillis() - t0) / 1000f;
            float tg = Math.max(0, target);
            shown += (tg - shown) * 0.08f;
            if (Math.abs(tg - shown) < 0.0005f) shown = tg;
            float breathe = live ? 0.75f + 0.25f * (float) Math.sin(t * 2.2) : 0.55f;

            // шкала: 60 делений, каждое 5-е длиннее; пройденные — светятся
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeCap(Paint.Cap.ROUND);
            for (int i = 0; i < 60; i++) {
                double a = Math.toRadians(-90 + i * 6);
                boolean major = i % 5 == 0;
                float r0 = R - (major ? 9 : 5) * dp, r1 = R;
                boolean lit = target >= 0 && i / 60f <= shown;
                p.setStrokeWidth((major ? 2f : 1.2f) * dp);
                p.setColor(lit ? alpha(mix(c1, c2, i / 60f), 0.55f + 0.45f * breathe) : alpha(fg, major ? 0.28f : 0.14f));
                c.drawLine(cx + (float) Math.cos(a) * r0, cy + (float) Math.sin(a) * r0, cx + (float) Math.cos(a) * r1, cy + (float) Math.sin(a) * r1, p);
            }
            float rr = R - 20 * dp, sw = 10 * dp;
            rf.set(cx - rr, cy - rr, cx + rr, cy + rr);
            p.setStrokeWidth(sw);
            p.setColor(track);
            c.drawArc(rf, 0, 360, false, p);
            if (target >= 0) {
                SweepGradient g = new SweepGradient(cx, cy, new int[]{c1, c2, c1}, new float[]{0, 0.5f, 1});
                android.graphics.Matrix m = new android.graphics.Matrix();
                m.setRotate(-90, cx, cy);
                g.setLocalMatrix(m);
                p.setShader(g);
                float sweep = Math.max(1.5f, shown * 360);
                glowArc(c, rf, -90, sweep, sw, p, c1, breathe);
                p.setShader(null);
                double ea = Math.toRadians(-90 + sweep);
                glowDot(c, cx + (float) Math.cos(ea) * rr, cy + (float) Math.sin(ea) * rr, 6.5f * dp, p, mix(c1, c2, shown), breathe);
            }
            // внутренний бегущий сканер
            float ir = rr - 16 * dp;
            rf.set(cx - ir, cy - ir, cx + ir, cy + ir);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.2f * dp);
            p.setColor(alpha(fg, 0.10f));
            c.drawArc(rf, 0, 360, false, p);
            if (live) {
                p.setColor(alpha(c1, 0.55f));
                p.setStrokeWidth(2f * dp);
                c.drawArc(rf, (t * 90) % 360, 40, false, p);
                p.setColor(alpha(c2, 0.45f));
                c.drawArc(rf, (t * 90 + 180) % 360, 22, false, p);
            }
            // надписи
            tp.setColor(fg);
            tp.setTextSize(R * (big.length() > 4 ? 0.30f : 0.36f));
            tp.setShadowLayer(10 * dp, 0, 0, alpha(c1, 0.7f * breathe));
            float by = cy + (l1.isEmpty() ? tp.getTextSize() * 0.35f : -R * 0.02f);
            c.drawText(big, cx, by, tp);
            tp.setShadowLayer(0, 0, 0, 0);
            tp.setTextSize(R * 0.115f);
            tp.setColor(dim);
            if (!l1.isEmpty()) c.drawText(l1, cx, by + R * 0.22f, tp);
            tp.setColor(alpha(fg, 0.85f));
            if (!l2.isEmpty()) c.drawText(l2, cx, by + R * 0.40f, tp);
            if (isShown() && (live || Math.abs(tg - shown) > 0.0005f)) postInvalidateDelayed(33);
        }
    }

    // ------------------------------------------------------------------ термометр-кольцо со шкалой
    static final class Gauge extends View {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rf = new RectF();
        String name = "";
        float cur, tgt, max = 300, shown;
        int color = 0xFF00E5FF, fg = 0xFFEAF2FF, dim = 0xFF8FB8FF, track = 0x14FFFFFF;
        boolean active, off;
        private final long t0 = SystemClock.uptimeMillis();
        private final float dp;

        Gauge(Context c, String name, int color, float max) {
            super(c); this.name = name; this.color = color; this.max = max;
            dp = c.getResources().getDisplayMetrics().density;
            tp.setTextAlign(Paint.Align.CENTER);
            tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        }

        void set(String name, float cur, float tgt, boolean active) {
            this.name = name; this.cur = cur; this.tgt = tgt; this.active = active; off = false;
            invalidate();
        }

        @Override protected void onMeasure(int ws, int hs) {
            int w = MeasureSpec.getSize(ws);
            setMeasuredDimension(w, Math.round(w * 1.05f));
        }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), cx = w / 2, R = w / 2 - 4 * dp, cy = R + 4 * dp;
            float t = (SystemClock.uptimeMillis() - t0) / 1000f;
            shown += (cur - shown) * 0.12f;
            if (Math.abs(cur - shown) < 0.05f) shown = cur;
            boolean heating = tgt > 0 && Math.abs(cur - tgt) > 3;
            float pulse = heating ? 0.65f + 0.35f * (float) Math.sin(t * 5) : 0.8f;
            // шкала 270°: деление на каждые max/30, каждое 5-е длиннее
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeCap(Paint.Cap.ROUND);
            for (int i = 0; i <= 30; i++) {
                double a = Math.toRadians(135 + i * 9);
                boolean major = i % 5 == 0;
                float r1 = R, r0 = R - (major ? 6 : 3.5f) * dp;
                boolean lit = i / 30f <= shown / max;
                p.setStrokeWidth((major ? 1.6f : 1f) * dp);
                p.setColor(lit ? alpha(color, 0.85f) : alpha(fg, major ? 0.30f : 0.15f));
                c.drawLine(cx + (float) Math.cos(a) * r0, cy + (float) Math.sin(a) * r0, cx + (float) Math.cos(a) * r1, cy + (float) Math.sin(a) * r1, p);
            }
            float rr = R - 11 * dp, sw = 5 * dp;
            rf.set(cx - rr, cy - rr, cx + rr, cy + rr);
            p.setStrokeWidth(sw);
            p.setColor(track);
            c.drawArc(rf, 135, 270, false, p);
            float f = Math.max(0, Math.min(1, shown / max));
            if (f > 0.003f) glowArc(c, rf, 135, 270 * f, sw, p, color, active ? pulse : 0.45f);
            if (tgt > 0) {                                           // цель — белая засечка
                double a = Math.toRadians(135 + 270 * Math.min(1, tgt / max));
                p.setStrokeWidth(2.2f * dp);
                p.setColor(Color.WHITE);
                float r0 = rr - sw, r1 = rr + sw;
                c.drawLine(cx + (float) Math.cos(a) * r0, cy + (float) Math.sin(a) * r0, cx + (float) Math.cos(a) * r1, cy + (float) Math.sin(a) * r1, p);
            }
            if (active) {                                            // работающее сопло: бегущая дуга внутри
                float ir = rr - 9 * dp;
                rf.set(cx - ir, cy - ir, cx + ir, cy + ir);
                p.setStrokeWidth(1.8f * dp);
                p.setColor(alpha(color, 0.75f));
                float a0 = (t * 200) % 360;
                c.drawArc(rf, a0, 70, false, p);
                p.setColor(alpha(color, 0.30f));
                c.drawArc(rf, a0 + 180, 40, false, p);
            }
            tp.setColor(fg);
            tp.setTextSize(R * 0.40f);
            tp.setShadowLayer(active ? 8 * dp : 0, 0, 0, alpha(color, 0.8f));
            c.drawText(Math.round(shown) + "°", cx, cy + R * 0.10f, tp);
            tp.setShadowLayer(0, 0, 0, 0);
            tp.setTextSize(R * 0.21f);
            tp.setColor(tgt > 0 ? alpha(color, 0.95f) : dim);
            c.drawText(tgt > 0 ? "/" + Math.round(tgt) + "°" : "выкл", cx, cy + R * 0.38f, tp);
            tp.setTextSize(Math.max(10 * dp, R * 0.24f));
            tp.setColor(active ? fg : dim);
            tp.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
            c.drawText(name, cx, cy + R * 0.95f, tp);
            tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
            if (isShown() && (active || heating || Math.abs(cur - shown) > 0.05f)) postInvalidateDelayed(40);
        }
    }

    // ------------------------------------------------------------------ катушка
    static final class Spool extends View {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        int color = 0xFF888888, glow = 0xFF00E5FF;
        float frac = -1;            // остаток 0..1, −1 — неизвестно
        boolean has, active;
        private float ang;
        private final float dp;

        Spool(Context c) { super(c); dp = c.getResources().getDisplayMetrics().density; }

        void set(int color, boolean has, boolean active, float frac, int glow) {
            this.color = color; this.has = has; this.active = active; this.frac = frac; this.glow = glow; invalidate();
        }

        @Override protected void onMeasure(int ws, int hs) { int w = MeasureSpec.getSize(ws); setMeasuredDimension(w, w); }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), cx = w / 2, cy = w / 2, R = w / 2 - 6 * dp;
            if (active) {
                float br = 0.7f + 0.3f * (float) Math.sin(SystemClock.uptimeMillis() / 300.0);
                p.setStyle(Paint.Style.STROKE);
                for (int i = 3; i >= 1; i--) { p.setStrokeWidth(2 * dp * (1 + i)); p.setColor(alpha(glow, 0.12f * br / i * 2)); c.drawCircle(cx, cy, R + 1 * dp, p); }
                p.setStrokeWidth(2 * dp); p.setColor(glow); c.drawCircle(cx, cy, R + 1 * dp, p);
                ang += 2.2f;
            }
            p.setStyle(Paint.Style.FILL);
            p.setColor(0x22FFFFFF);
            c.drawCircle(cx, cy, R * 0.97f, p);                                  // щека катушки
            float rh = R * 0.40f, ro = R * 0.90f;
            if (has) {
                float f = frac < 0 ? 0.75f : Math.max(0.06f, Math.min(1, frac));
                float rf = rh + (ro - rh) * f;
                p.setShader(new LinearGradient(cx - rf, cy - rf, cx + rf, cy + rf, mix(color, 0xFFFFFFFF, 0.25f), mix(color, 0xFF000000, 0.35f), Shader.TileMode.CLAMP));
                c.drawCircle(cx, cy, rf, p);
                p.setShader(null);
                p.setStyle(Paint.Style.STROKE);                                  // витки
                p.setStrokeWidth(0.8f * dp);
                p.setColor(0x22000000);
                for (float r = rh + 2.5f * dp; r < rf; r += 2.5f * dp) c.drawCircle(cx, cy, r, p);
                p.setStyle(Paint.Style.FILL);
            }
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.4f * dp);
            p.setColor(0x55FFFFFF);
            c.drawCircle(cx, cy, R * 0.97f, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(0xFF0B0D1A);
            c.drawCircle(cx, cy, rh, p);                                         // ступица
            p.setColor(0xFF2A2F45);
            c.save();
            c.rotate(ang, cx, cy);
            for (int i = 0; i < 3; i++) {                                        // окна ступицы — видно, что крутится
                c.rotate(120, cx, cy);
                c.drawCircle(cx, cy - rh * 0.62f, rh * 0.20f, p);
            }
            c.restore();
            p.setColor(has ? alpha(active ? glow : 0xFFFFFFFF, active ? 0.9f : 0.35f) : 0x33FFFFFF);
            c.drawCircle(cx, cy, rh * 0.22f, p);
            if (!has) {
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(1.2f * dp);
                p.setPathEffect(new android.graphics.DashPathEffect(new float[]{4 * dp, 4 * dp}, 0));
                p.setColor(0x44FFFFFF);
                c.drawCircle(cx, cy, ro, p);
                p.setPathEffect(null);
            }
            if (active && isShown()) postInvalidateDelayed(40);
        }
    }

    /** Название цвета по-русски (ближайший из основных). */
    static String colorName(int c) {
        String[] n = {"Белый", "Чёрный", "Серый", "Красный", "Оранжевый", "Жёлтый", "Зелёный", "Голубой", "Синий", "Фиолетовый", "Розовый", "Коричневый", "Бежевый", "Серебро", "Бирюзовый", "Лайм"};
        int[] v = {0xFFFFFF, 0x111111, 0x808080, 0xE02020, 0xFF8C1A, 0xF5D30F, 0x2EAA3A, 0x4FC3F7, 0x1E4FD8, 0x8A3FD1, 0xFF6FB0, 0x7A4A24, 0xE8D3A8, 0xC0C4CC, 0x1FC7B5, 0xA6E22E};
        int r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255, best = 0;
        double bd = 1e18;
        for (int i = 0; i < v.length; i++) {
            int R = (v[i] >> 16) & 255, G = (v[i] >> 8) & 255, B = v[i] & 255;
            double rm = (r + R) / 2.0, d = (2 + rm / 256) * (r - R) * (r - R) + 4 * (g - G) * (g - G) + (2 + (255 - rm) / 256) * (b - B) * (b - B);
            if (d < bd) { bd = d; best = i; }
        }
        return n[best];
    }

    // ------------------------------------------------------------------ значки (линии в квадрате 24×24)
    static final class Ico extends Drawable {
        final String name;
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        int color;
        Ico(String name, int color) { this.name = name; this.color = color; p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeJoin(Paint.Join.ROUND); }

        Ico tint(int c) { color = c; invalidateSelf(); return this; }

        @Override public void draw(Canvas c) {
            android.graphics.Rect b = getBounds();
            float s = Math.min(b.width(), b.height()) / 24f;
            c.save();
            c.translate(b.left + (b.width() - 24 * s) / 2, b.top + (b.height() - 24 * s) / 2);
            c.scale(s, s);
            p.setColor(color);
            p.setStrokeWidth(1.8f);
            p.setStyle(Paint.Style.STROKE);
            Path h = new Path();
            switch (name) {
                case "home": h.moveTo(3, 11); h.lineTo(12, 3.5f); h.lineTo(21, 11); h.moveTo(5.5f, 9.5f); h.lineTo(5.5f, 20); h.lineTo(18.5f, 20); h.lineTo(18.5f, 9.5f); h.moveTo(10, 20); h.lineTo(10, 14); h.lineTo(14, 14); h.lineTo(14, 20); break;
                case "device": c.drawRoundRect(3.5f, 3.5f, 20.5f, 20.5f, 2.5f, 2.5f, p); h.moveTo(3.5f, 8); h.lineTo(20.5f, 8); h.moveTo(10, 8); h.lineTo(10, 12); h.lineTo(14, 12); h.lineTo(14, 8); h.moveTo(12, 12); h.lineTo(12, 14.5f); h.moveTo(7, 17.5f); h.lineTo(17, 17.5f); break;
                case "control": h.moveTo(5, 4); h.lineTo(5, 20); h.moveTo(12, 4); h.lineTo(12, 20); h.moveTo(19, 4); h.lineTo(19, 20); c.drawCircle(5, 14, 2.3f, p); c.drawCircle(12, 8, 2.3f, p); c.drawCircle(19, 15.5f, 2.3f, p); break;
                case "gear": c.drawCircle(12, 12, 3.2f, p); for (int i = 0; i < 8; i++) { double a = Math.PI / 4 * i; h.moveTo(12 + (float) Math.cos(a) * 6.5f, 12 + (float) Math.sin(a) * 6.5f); h.lineTo(12 + (float) Math.cos(a) * 9, 12 + (float) Math.sin(a) * 9); } c.drawCircle(12, 12, 6.5f, p); break;
                case "pause": h.moveTo(9, 6); h.lineTo(9, 18); h.moveTo(15, 6); h.lineTo(15, 18); p.setStrokeWidth(2.6f); break;
                case "play": h.moveTo(8, 5.5f); h.lineTo(18.5f, 12); h.lineTo(8, 18.5f); h.close(); break;
                case "stop": c.drawRoundRect(6.5f, 6.5f, 17.5f, 17.5f, 2, 2, p); break;
                case "bulb": h.moveTo(9.5f, 17); h.lineTo(14.5f, 17); h.moveTo(10, 20); h.lineTo(14, 20); h.moveTo(9.5f, 17); h.cubicTo(9.5f, 14, 6, 12.5f, 6, 9); h.cubicTo(6, 5.5f, 8.7f, 3.5f, 12, 3.5f); h.cubicTo(15.3f, 3.5f, 18, 5.5f, 18, 9); h.cubicTo(18, 12.5f, 14.5f, 14, 14.5f, 17); break;
                case "cam": c.drawRoundRect(3, 7, 17, 18, 2.5f, 2.5f, p); h.moveTo(17, 10.5f); h.lineTo(21, 8); h.lineTo(21, 17); h.lineTo(17, 14.5f); break;
                case "layers": h.moveTo(12, 3.5f); h.lineTo(21, 8.5f); h.lineTo(12, 13.5f); h.lineTo(3, 8.5f); h.close(); h.moveTo(3, 12.5f); h.lineTo(12, 17.5f); h.lineTo(21, 12.5f); h.moveTo(3, 16.5f); h.lineTo(12, 21.5f); h.lineTo(21, 16.5f); break;
                case "clock": c.drawCircle(12, 12, 8.5f, p); h.moveTo(12, 7); h.lineTo(12, 12); h.lineTo(15.5f, 14); break;
                case "scissors": c.drawCircle(6.5f, 6.5f, 2.8f, p); c.drawCircle(6.5f, 17.5f, 2.8f, p); h.moveTo(8.7f, 8.3f); h.lineTo(20, 18); h.moveTo(8.7f, 15.7f); h.lineTo(20, 6); break;
                case "calendar": c.drawRoundRect(3.5f, 5, 20.5f, 20.5f, 2.5f, 2.5f, p); h.moveTo(3.5f, 10); h.lineTo(20.5f, 10); h.moveTo(8, 3); h.lineTo(8, 7); h.moveTo(16, 3); h.lineTo(16, 7); h.moveTo(8, 14.5f); h.lineTo(9, 14.5f); h.moveTo(12, 14.5f); h.lineTo(13, 14.5f); h.moveTo(16, 14.5f); h.lineTo(17, 14.5f); break;
                case "folder": h.moveTo(3, 7); h.lineTo(3, 19); h.lineTo(21, 19); h.lineTo(21, 8.5f); h.lineTo(11.5f, 8.5f); h.lineTo(9.5f, 5.5f); h.lineTo(3, 5.5f); h.close(); break;
                case "grid": c.drawRoundRect(4, 4, 11, 11, 1.5f, 1.5f, p); c.drawRoundRect(13, 4, 20, 11, 1.5f, 1.5f, p); c.drawRoundRect(4, 13, 11, 20, 1.5f, 1.5f, p); c.drawRoundRect(13, 13, 20, 20, 1.5f, 1.5f, p); break;
                case "printer": c.drawRoundRect(4, 9, 20, 17, 2, 2, p); h.moveTo(7, 9); h.lineTo(7, 4); h.lineTo(17, 4); h.lineTo(17, 9); h.moveTo(7, 14); h.lineTo(7, 20); h.lineTo(17, 20); h.lineTo(17, 14); break;
                case "palette": h.moveTo(12, 3.5f); h.cubicTo(7, 3.5f, 3.5f, 7.3f, 3.5f, 12); h.cubicTo(3.5f, 16.7f, 7.3f, 20.5f, 12, 20.5f); h.cubicTo(13.4f, 20.5f, 13.8f, 19.4f, 13, 18.4f); h.cubicTo(12.2f, 17.3f, 13, 15.8f, 14.4f, 15.8f); h.lineTo(16.5f, 15.8f); h.cubicTo(18.8f, 15.8f, 20.5f, 14, 20.5f, 11.5f); h.cubicTo(20.5f, 7, 16.7f, 3.5f, 12, 3.5f); h.close();
                    p.setStyle(Paint.Style.FILL); c.drawCircle(8, 11, 1.3f, p); c.drawCircle(10.5f, 7.5f, 1.3f, p); c.drawCircle(15, 7.8f, 1.3f, p); p.setStyle(Paint.Style.STROKE); break;
                case "full": h.moveTo(4, 9); h.lineTo(4, 4); h.lineTo(9, 4); h.moveTo(15, 4); h.lineTo(20, 4); h.lineTo(20, 9); h.moveTo(20, 15); h.lineTo(20, 20); h.lineTo(15, 20); h.moveTo(9, 20); h.lineTo(4, 20); h.lineTo(4, 15); break;
                case "rec": p.setStyle(Paint.Style.FILL); c.drawCircle(12, 12, 6, p); p.setStyle(Paint.Style.STROKE); c.drawCircle(12, 12, 9, p); break;
                case "eye": h.moveTo(2.5f, 12); h.cubicTo(5, 7, 8.5f, 5, 12, 5); h.cubicTo(15.5f, 5, 19, 7, 21.5f, 12); h.cubicTo(19, 17, 15.5f, 19, 12, 19); h.cubicTo(8.5f, 19, 5, 17, 2.5f, 12); c.drawCircle(12, 12, 3, p); break;
                case "bell": h.moveTo(6, 17); h.lineTo(6, 11); h.cubicTo(6, 7.5f, 8.7f, 5, 12, 5); h.cubicTo(15.3f, 5, 18, 7.5f, 18, 11); h.lineTo(18, 17); h.lineTo(19.5f, 18.5f); h.lineTo(4.5f, 18.5f); h.close(); h.moveTo(10.3f, 21); h.lineTo(13.7f, 21); break;
                case "film": c.drawRoundRect(4, 3.5f, 20, 20.5f, 2, 2, p); h.moveTo(8, 3.5f); h.lineTo(8, 20.5f); h.moveTo(16, 3.5f); h.lineTo(16, 20.5f); h.moveTo(4, 9); h.lineTo(8, 9); h.moveTo(4, 15); h.lineTo(8, 15); h.moveTo(16, 9); h.lineTo(20, 9); h.moveTo(16, 15); h.lineTo(20, 15); break;
                case "magnet": h.moveTo(6, 4); h.lineTo(6, 12); h.cubicTo(6, 15.5f, 8.7f, 18, 12, 18); h.cubicTo(15.3f, 18, 18, 15.5f, 18, 12); h.lineTo(18, 4); h.moveTo(10, 4); h.lineTo(10, 12); h.cubicTo(10, 13.2f, 10.9f, 14, 12, 14); h.cubicTo(13.1f, 14, 14, 13.2f, 14, 12); h.lineTo(14, 4); h.moveTo(6, 7.5f); h.lineTo(10, 7.5f); h.moveTo(14, 7.5f); h.lineTo(18, 7.5f); break;
                case "info": c.drawCircle(12, 12, 8.5f, p); h.moveTo(12, 11); h.lineTo(12, 16.5f); h.moveTo(12, 7.8f); h.lineTo(12, 7.9f); break;
                case "globe": c.drawCircle(12, 12, 8.5f, p); h.moveTo(3.5f, 12); h.lineTo(20.5f, 12); h.moveTo(12, 3.5f); h.cubicTo(8, 8, 8, 16, 12, 20.5f); h.moveTo(12, 3.5f); h.cubicTo(16, 8, 16, 16, 12, 20.5f); break;
                case "laptop": c.drawRoundRect(5, 5, 19, 15, 1.5f, 1.5f, p); h.moveTo(2.5f, 18.5f); h.lineTo(21.5f, 18.5f); break;
                case "robot": c.drawRoundRect(5, 8, 19, 19, 3, 3, p); h.moveTo(12, 8); h.lineTo(12, 4.5f); c.drawCircle(12, 3.8f, 1, p); c.drawCircle(9, 13, 1.3f, p); c.drawCircle(15, 13, 1.3f, p); h.moveTo(9.5f, 16.5f); h.lineTo(14.5f, 16.5f); h.moveTo(5, 13); h.lineTo(3, 13); h.moveTo(19, 13); h.lineTo(21, 13); break;
                case "brain": c.drawCircle(9, 9, 4, p); c.drawCircle(15, 9, 4, p); c.drawCircle(9, 15, 4, p); c.drawCircle(15, 15, 4, p); break;
                case "flame": h.moveTo(12, 3); h.cubicTo(13, 7, 18, 9, 18, 14); h.cubicTo(18, 17.5f, 15.3f, 20.5f, 12, 20.5f); h.cubicTo(8.7f, 20.5f, 6, 17.5f, 6, 14); h.cubicTo(6, 11, 8, 9.5f, 9, 8); h.cubicTo(9.5f, 10, 10.5f, 11, 11.5f, 11); h.cubicTo(12.5f, 8.5f, 12.5f, 5.5f, 12, 3); break;
                case "snow": for (int i = 0; i < 3; i++) { double a = Math.PI / 3 * i; h.moveTo(12 + (float) Math.cos(a) * 9, 12 + (float) Math.sin(a) * 9); h.lineTo(12 - (float) Math.cos(a) * 9, 12 - (float) Math.sin(a) * 9); } break;
                case "plus": c.drawRoundRect(3.5f, 3.5f, 20.5f, 20.5f, 5, 5, p); h.moveTo(12, 8); h.lineTo(12, 16); h.moveTo(8, 12); h.lineTo(16, 12); break;
                case "rotate": h.addArc(new android.graphics.RectF(4.5f, 4.5f, 19.5f, 19.5f), -60, 300); h.moveTo(19.3f, 4); h.lineTo(19.3f, 8.5f); h.lineTo(14.8f, 8.5f); break;
                case "target": c.drawCircle(12, 12, 6.5f, p); c.drawCircle(12, 12, 2, p); h.moveTo(12, 2.5f); h.lineTo(12, 5.5f); h.moveTo(12, 18.5f); h.lineTo(12, 21.5f); h.moveTo(2.5f, 12); h.lineTo(5.5f, 12); h.moveTo(18.5f, 12); h.lineTo(21.5f, 12); break;
                case "size": h.moveTo(4, 20); h.lineTo(20, 4); h.moveTo(13, 4); h.lineTo(20, 4); h.lineTo(20, 11); h.moveTo(4, 13); h.lineTo(4, 20); h.lineTo(11, 20); break;
                case "sliders": h.moveTo(4, 7); h.lineTo(20, 7); h.moveTo(4, 12); h.lineTo(20, 12); h.moveTo(4, 17); h.lineTo(20, 17); c.drawCircle(9, 7, 2, p); c.drawCircle(15, 12, 2, p); c.drawCircle(8, 17, 2, p); break;
                case "spark": h.moveTo(12, 3); h.lineTo(13.8f, 10.2f); h.lineTo(21, 12); h.lineTo(13.8f, 13.8f); h.lineTo(12, 21); h.lineTo(10.2f, 13.8f); h.lineTo(3, 12); h.lineTo(10.2f, 10.2f); h.close(); break;
                case "redo": h.moveTo(19, 9); h.lineTo(9, 9); h.cubicTo(5.5f, 9, 4, 11.5f, 4, 14); h.cubicTo(4, 16.5f, 5.5f, 19, 9, 19); h.lineTo(12, 19); h.moveTo(15, 5); h.lineTo(19, 9); h.lineTo(15, 13); break;
                case "undo": h.moveTo(5, 9); h.lineTo(15, 9); h.cubicTo(18.5f, 9, 20, 11.5f, 20, 14); h.cubicTo(20, 16.5f, 18.5f, 19, 15, 19); h.lineTo(12, 19); h.moveTo(9, 5); h.lineTo(5, 9); h.lineTo(9, 13); break;
                case "arrange": c.drawRoundRect(3.5f, 3.5f, 10.5f, 10.5f, 1.5f, 1.5f, p); c.drawRoundRect(13.5f, 13.5f, 20.5f, 20.5f, 1.5f, 1.5f, p); h.moveTo(14, 7); h.lineTo(20, 7); h.moveTo(17, 4); h.lineTo(20, 7); h.lineTo(17, 10); h.moveTo(10, 17); h.lineTo(4, 17); h.moveTo(7, 14); h.lineTo(4, 17); h.lineTo(7, 20); break;
                case "back": h.moveTo(15, 5); h.lineTo(8, 12); h.lineTo(15, 19); break;
                default: c.drawCircle(12, 12, 8, p);
            }
            c.drawPath(h, p);
            c.restore();
        }

        @Override public void setAlpha(int a) { p.setAlpha(a); }
        @Override public void setColorFilter(ColorFilter cf) { p.setColorFilter(cf); }
        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }
}
