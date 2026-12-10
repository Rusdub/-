package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.view.View;

/**
 * Живые шкалы главного экрана: значения не прыгают, а плавно доезжают; жидкость колышется, нагрев переливается.
 * Анимация идёт, только пока вид на экране (около 30 кадров в секунду), — батарею не ест, когда экран погашен.
 */
final class LiveViews {
    private LiveViews() { }

    static int alpha(int c, float a) { return NeonViews.alpha(c, a); }

    /** Общая основа: плавное значение и такт анимации. */
    abstract static class Anim extends View {
        float target, shown;
        long t0 = android.os.SystemClock.uptimeMillis();
        boolean moving = true;
        Anim(Context c) { super(c); setLayerType(LAYER_TYPE_HARDWARE, null); }
        float t() { return (android.os.SystemClock.uptimeMillis() - t0) / 1000f; }
        void value(float v) { target = Math.max(0, Math.min(1, v)); invalidate(); }
        /** Шаг к цели; true — ещё едем. */
        boolean step() {
            float d = target - shown;
            if (Math.abs(d) < 0.002f) { shown = target; return false; }
            shown += d * 0.12f;
            return true;
        }
        void tick() { if (isShown()) postInvalidateDelayed(33); }
    }

    /**
     * Полоса хода печати. Вид 1 — неоновая трубка с бегущим бликом и светящейся точкой на конце;
     * вид 2 — жидкость с волной по краю, процент поверх.
     */
    static final class Progress extends Anim {
        int from, to, track = 0x1FFFFFFF, textCol = 0xFFFFFFFF;
        boolean wave, live = true;
        String label = "";
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
        final Path path = new Path();
        Progress(Context c, boolean wave, int from, int to) {
            super(c); this.wave = wave; this.from = from; this.to = to;
            tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
            tp.setTextAlign(Paint.Align.CENTER);
        }
        void set(float f, String label, boolean live, int from, int to) {
            this.label = label == null ? "" : label; this.live = live; this.from = from; this.to = to; value(f);
        }
        @Override protected void onDraw(Canvas c) {
            step();
            float w = getWidth(), h = getHeight(), t = t();
            if (!wave) {
                float bh = Math.min(h, h * 0.55f), y = (h - bh) / 2, r = bh / 2;
                p.setShader(null); p.setColor(track);
                c.drawRoundRect(0, y, w, y + bh, r, r, p);
                float x = Math.max(bh, w * shown);
                if (shown > 0) {
                    p.setShader(new LinearGradient(0, 0, x, 0, from, to, Shader.TileMode.CLAMP));
                    p.setShadowLayer(bh * 1.2f, 0, 0, alpha(to, 0.8f));
                    c.drawRoundRect(0, y, x, y + bh, r, r, p);
                    p.clearShadowLayer();
                    if (live) {                                   // бегущий блик
                        float gx = (t * 0.35f % 1.4f - 0.2f) * x;
                        p.setShader(new LinearGradient(gx - bh * 3, 0, gx + bh * 3, 0, new int[]{0x00FFFFFF, 0x66FFFFFF, 0x00FFFFFF}, null, Shader.TileMode.CLAMP));
                        c.drawRoundRect(0, y, x, y + bh, r, r, p);
                    }
                    p.setShader(new RadialGradient(x - r, h / 2, h * 0.9f, new int[]{0xFFFFFFFF, alpha(to, 0.9f), 0x00000000}, new float[]{0, 0.35f, 1}, Shader.TileMode.CLAMP));
                    float pulse = live ? 1 + 0.12f * (float) Math.sin(t * 4) : 1;
                    c.drawCircle(x - r, h / 2, h * 0.45f * pulse, p);
                }
            } else {
                float r = Math.min(h / 2, 18 * getResources().getDisplayMetrics().density);
                p.setShader(null); p.setColor(track);
                c.drawRoundRect(0, 0, w, h, r, r, p);
                p.setColor(alpha(0xFFFFFFFF, 0.08f)); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(Math.max(1, h / 40));
                c.drawRoundRect(1, 1, w - 1, h - 1, r, r, p); p.setStyle(Paint.Style.FILL);
                float x = w * shown;
                if (shown > 0.005f) {
                    c.save();
                    path.reset(); path.addRoundRect(new RectF(0, 0, w, h), r, r, Path.Direction.CW); c.clipPath(path);
                    path.reset(); path.moveTo(0, 0);
                    float amp = live ? h * 0.09f : 0, ph = t * 3.2f;
                    path.lineTo(x, 0);
                    for (float yy = 0; yy <= h; yy += h / 16) path.lineTo(x + amp * (float) Math.sin(yy / h * 6.28f * 1.3f + ph), yy);
                    path.lineTo(0, h); path.close();
                    p.setShader(new LinearGradient(0, 0, 0, h, new int[]{alpha(from, 0.95f), to, alpha(to, 0.75f)}, null, Shader.TileMode.CLAMP));
                    p.setShadowLayer(h * 0.4f, 0, 0, alpha(to, 0.9f));
                    c.drawPath(path, p);
                    p.clearShadowLayer();
                    p.setShader(new LinearGradient(0, 0, 0, h * 0.5f, 0x55FFFFFF, 0x00FFFFFF, Shader.TileMode.CLAMP));   // стеклянный блик сверху
                    c.drawRoundRect(r * 0.4f, h * 0.12f, Math.max(r, x - r * 0.4f), h * 0.42f, h * 0.15f, h * 0.15f, p);
                    if (live) for (int i = 0; i < 4; i++) {                                                            // пузырьки
                        float bx = (x * (0.15f + 0.22f * i) + t * 18 * (i + 1)) % Math.max(1, x - r) + r * 0.5f;
                        float by = h * (0.3f + 0.5f * (float) Math.abs(Math.sin(t * (0.7f + i * 0.3f) + i)));
                        p.setShader(null); p.setColor(0x55FFFFFF);
                        c.drawCircle(bx, by, h * 0.05f, p);
                    }
                    c.restore();
                }
                if (!label.isEmpty()) {
                    tp.setTextSize(h * 0.55f); tp.setColor(textCol);
                    tp.setShadowLayer(h * 0.25f, 0, 0, alpha(to, 0.9f));
                    c.drawText(label, w / 2, h / 2 - (tp.descent() + tp.ascent()) / 2, tp);
                }
            }
            if (live || moving()) tick();
        }
        boolean moving() { return Math.abs(target - shown) > 0.002f; }
    }

    /** Шкала нагрева: заливка до цели, при нагреве по ней бежит жар. */
    static final class Heat extends Anim {
        int from, to, track = 0x1AFFFFFF;
        boolean heating;
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        Heat(Context c, int from, int to) { super(c); this.from = from; this.to = to; }
        void set(float f, boolean heating, int from, int to) { this.heating = heating; this.from = from; this.to = to; value(f); }
        @Override protected void onDraw(Canvas c) {
            boolean mv = step();
            float w = getWidth(), h = getHeight(), r = h / 2, x = Math.max(h, w * shown);
            p.setShader(null); p.setColor(track); c.drawRoundRect(0, 0, w, h, r, r, p);
            if (shown <= 0.001f) { if (mv) tick(); return; }
            p.setShader(new LinearGradient(0, 0, x, 0, from, to, Shader.TileMode.CLAMP));
            p.setShadowLayer(h, 0, 0, alpha(to, 0.7f));
            c.drawRoundRect(0, 0, x, h, r, r, p);
            p.clearShadowLayer();
            if (heating) {
                float gx = (t() * 0.6f % 1.3f - 0.15f) * x;
                p.setShader(new LinearGradient(gx - h * 4, 0, gx + h * 4, 0, new int[]{0x00FFFFFF, 0x88FFFFFF, 0x00FFFFFF}, null, Shader.TileMode.CLAMP));
                c.drawRoundRect(0, 0, x, h, r, r, p);
            }
            if (heating || mv) tick();
        }
    }

    /**
     * Пробирка с пластиком сопла: уровень — остаток (катушки или нужного в этой печати), цвет — цвет прутка.
     * Поверхность колышется; работающее сопло — пузырьки и свечение, горячее — светится сильнее.
     */
    static final class Tube extends Anim {
        int col = 0xFF888888;
        boolean has, active;
        float hot;                       // 0…1 — насколько горячее сопло
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), g = new Paint(Paint.ANTI_ALIAS_FLAG);
        final Path tube = new Path(), liq = new Path();
        Tube(Context c) { super(c); g.setStyle(Paint.Style.STROKE); }
        void set(int col, boolean has, boolean active, float level, float hot) {
            this.col = col; this.has = has; this.active = active; this.hot = Math.max(0, Math.min(1, hot)); value(has ? level : 0);
        }
        @Override protected void onMeasure(int ws, int hs) {
            int w = MeasureSpec.getSize(ws);
            setMeasuredDimension(w, Math.round(w * 1.25f));
        }
        @Override protected void onDraw(Canvas c) {
            step();
            float W = getWidth(), H = getHeight(), d = getResources().getDisplayMetrics().density;
            float tw = Math.min(W * 0.42f, H * 0.34f), cx = W / 2, top = H * 0.07f, bot = H * 0.95f, l = cx - tw / 2, rr = cx + tw / 2;
            tube.reset();
            tube.moveTo(l, top + tw * 0.15f); tube.lineTo(l, bot - tw / 2);
            tube.arcTo(new RectF(l, bot - tw, rr, bot), 180, -180, false);
            tube.lineTo(rr, top + tw * 0.15f);
            float t = t();
            int lc = has ? col : 0xFF6B7080;
            // свечение работающего/горячего сопла
            float glow = has ? Math.max(active ? 0.75f : 0, hot * 0.6f) : 0;
            if (glow > 0.02f) {
                float pul = active ? 0.85f + 0.15f * (float) Math.sin(t * 3) : 1;
                p.setShader(new RadialGradient(cx, (top + bot) / 2 + H * 0.1f, H * 0.55f, new int[]{alpha(lc, 0.45f * glow * pul), 0x00000000}, null, Shader.TileMode.CLAMP));
                c.drawRect(0, 0, W, H, p);
            }
            // жидкость
            float inner = bot - (top + tw * 0.4f), lvl = bot - inner * Math.max(0, Math.min(1, shown));
            if (shown > 0.005f) {
                c.save();
                c.clipPath(tube);
                liq.reset();
                float amp = tw * 0.06f, ph = t * (active ? 4.5f : 2.2f);
                liq.moveTo(l - 2, H);
                for (float x = l - 2; x <= rr + 2; x += tw / 12) liq.lineTo(x, lvl + amp * (float) Math.sin((x - l) / tw * 6.28f + ph));
                liq.lineTo(rr + 2, H); liq.close();
                p.setShader(new LinearGradient(l, 0, rr, 0, new int[]{alpha(lc, 0.75f), lc, alpha(blend(lc, 0xFFFFFFFF, 0.35f), 1f), lc, alpha(lc, 0.7f)}, null, Shader.TileMode.CLAMP));
                p.setShadowLayer(tw * 0.5f, 0, 0, alpha(lc, 0.9f));
                c.drawPath(liq, p);
                p.clearShadowLayer();
                p.setShader(null);
                p.setColor(alpha(blend(lc, 0xFFFFFFFF, 0.6f), 0.7f));                              // светлая кромка поверхности
                for (float x = l; x <= rr; x += tw / 24) c.drawCircle(x, lvl + amp * (float) Math.sin((x - l) / tw * 6.28f + ph), Math.max(1, d * 0.8f), p);
                if (active) for (int i = 0; i < 5; i++) {                                           // пузырьки
                    float k = (t * (0.35f + 0.08f * i) + i * 0.21f) % 1f;
                    float by = bot - tw * 0.3f - k * (bot - tw * 0.3f - lvl);
                    float bx = l + tw * (0.25f + 0.5f * (float) Math.abs(Math.sin(i * 1.7f + t * 0.8f)));
                    p.setColor(0x66FFFFFF);
                    c.drawCircle(bx, by, tw * (0.035f + 0.02f * (i % 2)), p);
                }
                c.restore();
            }
            // стекло
            g.setShader(null);
            g.setStrokeWidth(Math.max(1.5f, d * 1.6f));
            g.setColor(has ? 0x99D8DEEA : 0x55D8DEEA);
            c.drawPath(tube, g);
            g.setStrokeWidth(Math.max(2f, d * 2.6f));
            c.drawLine(l - tw * 0.14f, top + tw * 0.15f, rr + tw * 0.14f, top + tw * 0.15f, g);               // бортик
            g.setStrokeWidth(Math.max(1f, d * 1.2f));
            g.setColor(0x44FFFFFF);
            c.drawLine(l + tw * 0.2f, top + tw * 0.45f, l + tw * 0.2f, bot - tw * 0.7f, g);                   // блик на стекле
            if (active || hot > 0.05f || moving()) tick();
        }
        boolean moving() { return Math.abs(target - shown) > 0.002f; }
    }

    static int blend(int a, int b, float k) {
        int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
        return 0xFF000000 | Math.round(ar + (br - ar) * k) << 16 | Math.round(ag + (bg - ag) * k) << 8 | Math.round(ab + (bb - ab) * k);
    }

    /** Спидометр: дуга 240°, деления, стрелка плавно едет к скорости, число по центру. */
    static final class Gauge extends Anim {
        float max = 300; String value = "—", unit = "мм/с", sub = ""; int from, to, fg = 0xFFFFFFFF, dim = 0x88FFFFFF;
        boolean live;
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
        final RectF r = new RectF();
        Gauge(Context c, int from, int to) { super(c); this.from = from; this.to = to; tp.setTextAlign(Paint.Align.CENTER); }
        /** v — мм/с (меньше 0 — неизвестно). */
        void set(float v, String sub, boolean live) {
            this.live = live; this.sub = sub == null ? "" : sub;
            value = v < 0 ? "—" : String.valueOf(Math.round(v));
            value(v < 0 ? 0 : v / max);
        }
        @Override protected void onDraw(Canvas c) {
            boolean mv = step();
            float w = getWidth(), h = getHeight(), t = t();
            float rad = Math.min(w * 0.44f, h * 0.54f), cx = w / 2f, cy = h * 0.05f + rad;   // число и «мм/с» — в проёме дуги снизу, не вылезают
            float sw = rad * 0.16f;
            r.set(cx - rad, cy - rad, cx + rad, cy + rad);
            p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND); p.setShader(null);
            p.setStrokeWidth(sw); p.setColor(0x22FFFFFF);
            c.drawArc(r, 150, 240, false, p);
            float sh = shown;
            if (live) sh = Math.max(0, Math.min(1, shown + (float) Math.sin(t * 9) * 0.006f));   // стрелка «дышит», как живая
            if (sh > 0.002f) {
                p.setShader(new android.graphics.SweepGradient(cx, cy, new int[]{to, from, 0xFFFF3D6E, to}, new float[]{0f, 0.42f, 0.75f, 1f}));
                c.save(); c.rotate(0, cx, cy);
                p.setShadowLayer(sw, 0, 0, alpha(from, 0.7f));
                c.drawArc(r, 150, 240 * sh, false, p);
                p.clearShadowLayer(); c.restore();
                p.setShader(null);
            }
            p.setStrokeWidth(Math.max(1, rad * 0.025f)); p.setColor(dim);           // деления: каждые 50 мм/с
            for (int k = 0; k <= 6; k++) {
                double a = Math.toRadians(150 + 240.0 * k / 6);
                float r1 = rad - sw * 1.1f, r2 = rad - sw * (k % 2 == 0 ? 2.0f : 1.6f);
                c.drawLine(cx + (float) Math.cos(a) * r1, cy + (float) Math.sin(a) * r1, cx + (float) Math.cos(a) * r2, cy + (float) Math.sin(a) * r2, p);
            }
            double a = Math.toRadians(150 + 240 * sh);                         // стрелка
            p.setStrokeWidth(rad * 0.05f); p.setColor(fg); p.setShadowLayer(rad * 0.12f, 0, 0, alpha(from, 0.9f));
            c.drawLine(cx, cy, cx + (float) Math.cos(a) * (rad - sw * 1.4f), cy + (float) Math.sin(a) * (rad - sw * 1.4f), p);
            p.clearShadowLayer();
            p.setStyle(Paint.Style.FILL); c.drawCircle(cx, cy, rad * 0.08f, p);
            tp.setColor(fg); tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD)); tp.setTextSize(rad * 0.38f);
            tp.setShadowLayer(rad * 0.15f, 0, 0, alpha(from, 0.8f));
            c.drawText(value, cx, cy + rad * 0.5f, tp);
            tp.clearShadowLayer(); tp.setTypeface(Typeface.DEFAULT); tp.setTextSize(rad * 0.2f); tp.setColor(dim);
            c.drawText(unit, cx, Math.min(h - 2, cy + rad * 0.76f), tp);
            if (mv || live) tick();
        }
    }

    /**
     * Крутилка скорости (HUD): кольцо 30–200 % с зонами Тихий (зелёная) → Стандартный (жёлтая) → Быстрый (красная).
     * Защита от случайного нажатия: провернуть ручку к нужной отметке, затем в течение 3 с дважды нажать на ручку —
     * только тогда скорость уходит на принтер; иначе ручка возвращается. Дуга «живая»: пульс и плазменные искры
     * сильнее при большем расходе пластика (мм³/с); при перетаскивании — вспышка и смещение рисок.
     * Системное «убрать анимацию» — без пульса и искр.
     */
    static final class Dial extends Anim {
        interface On { void pct(int pct); void mode(int k); }
        static final int MIN = 30, MAX = 200;
        static final int[] MARK = {60, 100, 130};
        static final String[] MARKN = {"Тихий", "Стандартный", "Быстрый"};
        static final int GREEN = 0xFF2BE38B, YELLOW = 0xFFFFD23F, RED = 0xFFFF3D5A;
        On on; int from, to, fg = 0xFFFFFFFF, dim = 0x99FFFFFF, mode = 1;
        String mms = "—", line1 = "", line2 = "", line3 = "";
        int pct = 100; boolean live, auto; float flow;
        private boolean dragging, pending; private int dragPct; private long pendAt, lastTap, flashAt;
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), tp = new Paint(Paint.ANTI_ALIAS_FLAG);
        final RectF r = new RectF();
        private final boolean still;
        Dial(Context c, int from, int to) {
            super(c); this.from = from; this.to = to; tp.setTextAlign(Paint.Align.CENTER);
            float sc = 1;
            try { sc = android.provider.Settings.Global.getFloat(c.getContentResolver(), android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f); } catch (Throwable ignored) { }
            still = sc == 0f;
        }
        void set(float v, int pct, boolean live) {
            this.live = live; mms = v < 0 ? "—" : String.valueOf(Math.round(v));
            if (!dragging && !pending) { this.pct = pct; value(frac(pct)); }
            invalidate();
        }
        void lines(String a, String b, String c) { line1 = a == null ? "" : a; line2 = b == null ? "" : b; line3 = c == null ? "" : c; invalidate(); }
        static float frac(int pct) { return (Math.max(MIN, Math.min(MAX, pct)) - MIN) / (float) (MAX - MIN); }
        static int zone(int pct) { return pct < 80 ? GREEN : pct <= 115 ? YELLOW : RED; }
        private float cx, cy, rad;
        @Override protected void onMeasure(int ws, int hs) { int w = MeasureSpec.getSize(ws); setMeasuredDimension(w, Math.round(w * 0.94f)); }
        private int pctAt(float x, float y) {
            double a = Math.toDegrees(Math.atan2(y - cy, x - cx)); if (a < 0) a += 360;
            double rel = a - 135; if (rel < 0) rel += 360;
            if (rel > 270) rel = rel > 315 ? 0 : 270;
            int v = (int) Math.round(MIN + (MAX - MIN) * rel / 270.0);
            for (int m : MARK) if (Math.abs(v - m) <= 3) v = m;
            return v;
        }
        private float[] knob(int pc) { double a = Math.toRadians(135 + 270 * frac(pc)); return new float[]{cx + (float) Math.cos(a) * rad, cy + (float) Math.sin(a) * rad}; }
        @Override public boolean onTouchEvent(android.view.MotionEvent e) {
            float d = (float) Math.hypot(e.getX() - cx, e.getY() - cy);
            long now = android.os.SystemClock.uptimeMillis();
            switch (e.getActionMasked()) {
                case android.view.MotionEvent.ACTION_DOWN: {
                    if (pending) {                                                 // ждём подтверждения: двойное нажатие на ручку
                        float[] k = knob(dragPct);
                        if (Math.hypot(e.getX() - k[0], e.getY() - k[1]) < rad * 0.28f) {
                            if (now - lastTap < 450) { confirm(); lastTap = 0; }
                            else lastTap = now;
                            getParent().requestDisallowInterceptTouchEvent(true);
                            invalidate(); return true;
                        }
                    }
                    if (d < rad * 0.62f || d > rad * 1.3f) return false;
                    float[] k = knob(pending ? dragPct : pct);
                    if (Math.hypot(e.getX() - k[0], e.getY() - k[1]) > rad * 0.35f) return false;   // крутить — только взяв ручку
                    getParent().requestDisallowInterceptTouchEvent(true);
                    dragging = true; pending = false; dragPct = pct; flashAt = now; invalidate(); return true;
                }
                case android.view.MotionEvent.ACTION_MOVE:
                    if (!dragging) return pending;
                    dragPct = pctAt(e.getX(), e.getY()); invalidate(); return true;
                case android.view.MotionEvent.ACTION_UP:
                case android.view.MotionEvent.ACTION_CANCEL:
                    if (!dragging) return pending;
                    dragging = false;
                    if (dragPct != pct) { pending = true; pendAt = now; lastTap = 0; }
                    invalidate(); return true;
            }
            return false;
        }
        private void confirm() {
            pending = false; pct = dragPct; value(frac(pct)); flashAt = android.os.SystemClock.uptimeMillis();
            if (on != null) {
                int mk = -1; for (int k = 0; k < MARK.length; k++) if (MARK[k] == pct) mk = k;
                if (mk >= 0) on.mode(mk); else on.pct(pct);
            }
        }
        private static float h01(int n) { n = (n << 13) ^ n; return ((n * (n * n * 15731 + 789221) + 1376312589) & 0x7fffffff) / (float) 0x7fffffff; }
        @Override protected void onDraw(Canvas c) {
            boolean mv = step();
            long now = android.os.SystemClock.uptimeMillis();
            if (pending && now - pendAt > 3000) { pending = false; invalidate(); }       // не подтвердили — назад
            float w = getWidth(), h = getHeight(), t = still ? 0 : t();
            rad = Math.min(w * 0.34f, h * 0.38f); cx = w / 2f; cy = rad * 1.25f + h * 0.02f;
            float sw = rad * 0.10f;
            float inten = Math.max(0.15f, Math.min(1f, flow / 12f)) * (live ? 1 : 0.3f);
            float flash = still ? 0 : Math.max(0, 1 - (now - flashAt) / 600f);
            int showPct = dragging || pending ? dragPct : pct;
            float sh = dragging || pending ? frac(dragPct) : shown;
            // внешние сегменты зон (тонкие, по краю)
            p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.BUTT); p.setShader(null);
            float ro = rad + sw * 1.15f;
            r.set(cx - ro, cy - ro, cx + ro, cy + ro);
            int[][] zones = {{MIN, 79, GREEN}, {80, 115, YELLOW}, {116, MAX, RED}};
            for (int[] z : zones) {
                p.setStrokeWidth(sw * 0.28f); p.setColor(alpha(z[2], 0.55f));
                c.drawArc(r, 135 + 270 * frac(z[0]) + 1, 270 * (frac(z[1]) - frac(z[0])) - 2, false, p);
            }
            // трек
            r.set(cx - rad, cy - rad, cx + rad, cy + rad);
            p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeWidth(sw); p.setColor(0x1AFFFFFF);
            c.drawArc(r, 135, 270, false, p);
            // живая дуга: зелёный → жёлтый → красный
            float pulse = still ? 0 : (float) Math.sin(t * (3 + 5 * inten)) * 0.5f + 0.5f;
            if (sh > 0.002f) {
                p.setShader(new android.graphics.SweepGradient(cx, cy, new int[]{RED, GREEN, GREEN, YELLOW, RED, RED}, new float[]{0f, 0.375f, 0.42f, 0.6f, 0.85f, 1f}));
                p.setShadowLayer(sw * (0.6f + 0.9f * inten * pulse + flash * 1.5f), 0, 0, alpha(zone(showPct), 0.55f + 0.4f * inten));
                c.drawArc(r, 135, 270 * sh, false, p);
                p.clearShadowLayer(); p.setShader(null);
            }
            // плазменные искры вдоль дуги — чем больше расход, тем больше
            if (!still && sh > 0.01f && live) {
                int n = (int) (4 + 18 * inten), fr = (int) (t * 24);
                p.setStrokeCap(Paint.Cap.ROUND);
                for (int k = 0; k < n; k++) {
                    float u = h01(fr * 131 + k * 17) * sh, a0 = (float) Math.toRadians(135 + 270 * u);
                    float len = sw * (0.4f + 1.4f * h01(fr * 7 + k * 3)) * inten, off = (h01(fr * 3 + k * 29) - 0.5f) * sw * 1.6f;
                    float rr = rad + off;
                    double a1 = a0 + (h01(k * 11 + fr) - 0.5f) * 0.12f;
                    p.setStrokeWidth(Math.max(1, sw * 0.12f));
                    p.setColor(alpha(k % 3 == 0 ? 0xFFFFFFFF : zone((int) (MIN + (MAX - MIN) * u)), 0.5f + 0.5f * h01(k + fr)));
                    c.drawLine(cx + (float) Math.cos(a0) * rr, cy + (float) Math.sin(a0) * rr, cx + (float) Math.cos(a1) * (rr + len), cy + (float) Math.sin(a1) * (rr + len), p);
                }
            }
            // риски каждые 10 % (при перетаскивании — сдвигаются внутрь)
            float shift = (dragging ? sw * 0.35f : 0) + flash * sw * 0.3f;
            p.setStrokeCap(Paint.Cap.BUTT); p.setStrokeWidth(Math.max(1, rad * 0.012f));
            for (int k = MIN; k <= MAX; k += 10) {
                double a = Math.toRadians(135 + 270.0 * frac(k));
                boolean big = k % 50 == 0;
                float r1 = rad - sw * 0.95f - shift, r2 = rad - sw * (big ? 1.9f : 1.4f) - shift;
                p.setColor(frac(k) <= sh ? alpha(zone(k), 0.9f) : (big ? dim : 0x33FFFFFF));
                c.drawLine(cx + (float) Math.cos(a) * r1, cy + (float) Math.sin(a) * r1, cx + (float) Math.cos(a) * r2, cy + (float) Math.sin(a) * r2, p);
            }
            // подписи зон
            tp.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL)); tp.setTextSize(rad * 0.105f);
            for (int k = 0; k < MARK.length; k++) {
                double a = Math.toRadians(135 + 270.0 * frac(MARK[k]));
                boolean act = !auto && mode == k;
                int zc = k == 0 ? GREEN : k == 1 ? YELLOW : RED;
                float rr = rad + sw * 2.1f;
                tp.setColor(act ? zc : alpha(zc, 0.6f));
                c.drawText(MARKN[k], cx + (float) Math.cos(a) * rr, cy + (float) Math.sin(a) * rr + rad * 0.04f, tp);
            }
            // ручка
            float[] kp = knob(showPct);
            int kc = zone(showPct);
            p.setStyle(Paint.Style.FILL);
            p.setColor(fg); p.setShadowLayer(sw * (1 + flash * 1.5f + (pending ? pulse : 0)), 0, 0, alpha(kc, 0.95f));
            c.drawCircle(kp[0], kp[1], sw * (dragging ? 0.95f : 0.72f), p);
            p.clearShadowLayer();
            if (pending) {                                                         // кольцо-таймер подтверждения
                float left = Math.max(0, 1 - (now - pendAt) / 3000f);
                p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(Math.max(2, sw * 0.18f)); p.setColor(kc);
                RectF kr = new RectF(kp[0] - sw * 1.5f, kp[1] - sw * 1.5f, kp[0] + sw * 1.5f, kp[1] + sw * 1.5f);
                c.drawArc(kr, -90, 360 * left, false, p);
            }
            p.setStyle(Paint.Style.STROKE);
            // центр
            tp.setColor(fg); tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
            tp.setTextSize(rad * 0.42f); tp.setShadowLayer(rad * 0.10f, 0, 0, alpha(from, 0.7f));
            c.drawText(mms, cx, cy + rad * 0.02f, tp);
            tp.clearShadowLayer(); tp.setTypeface(Typeface.DEFAULT); tp.setTextSize(rad * 0.12f); tp.setColor(dim);
            c.drawText("мм/с", cx, cy + rad * 0.19f, tp);
            tp.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD)); tp.setTextSize(rad * 0.22f);
            tp.setColor(dragging || pending ? 0xFFFFFFFF : zone(showPct));
            c.drawText(showPct + "%" + (auto && !dragging && !pending ? " авто" : ""), cx, cy + rad * 0.46f, tp);
            tp.setTypeface(Typeface.DEFAULT); tp.setTextSize(rad * 0.10f);
            float by = cy + rad * 1.08f;
            if (dragging) { tp.setColor(0xFFFFFFFF); c.drawText("крутите к нужной отметке", cx, by, tp); }
            else if (pending) { tp.setColor(kc); c.drawText("нажмите на ручку 2 раза — задать " + dragPct + "%", cx, by, tp); }
            else {
                tp.setColor(dim);
                String a = line1 + (line1.isEmpty() || line2.isEmpty() ? "" : " · ") + line2;
                c.drawText(a, cx, by, tp);
                if (!line3.isEmpty()) c.drawText(line3, cx, by + rad * 0.14f, tp);
            }
            if (mv || live || dragging || pending || flash > 0) tick();
        }
    }
}
