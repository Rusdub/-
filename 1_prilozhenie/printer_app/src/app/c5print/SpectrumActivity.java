package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.InputStream;
import java.util.List;
import java.util.Locale;

/** Режим «Спектрум»: палитра 64 рецептов, калибровочная пластина, фото пластины → настоящие цвета, раскраска детали. */
public class SpectrumActivity extends Activity {
    static final String PREFS = "spectrum";
    private static final int PICK = 1, MATCH = 2;
    private static final int BG = 0xFF0A0B10, ACC = 0xFFB07CFF, CARD = 0xFF151821;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private float dp;
    private boolean[] has;
    private TextView status;
    private PaletteView pal;

    static void loadSaved(Context c) { Spectrum.load(c.getSharedPreferences(PREFS, 0).getString("cal", "")); }

    private int px(float v) { return Math.round(v * dp); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); Theme.current(this);
        dp = getResources().getDisplayMetrics().density;
        getWindow().setStatusBarColor(BG);
        int[] ink = getIntent().getIntArrayExtra("ink");
        if (ink != null && ink.length == 4) Spectrum.setInks(ink);
        has = getIntent().getBooleanArrayExtra("has");
        loadSaved(this);
        main();
    }

    private void main() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(16), px(16), px(16), px(16));
        TextView t = tv("🌈 Спектрум", 26, ACC, true);
        t.setShadowLayer(px(8), 0, 0, ACC);
        l.addView(t);
        l.addView(tv("Любой цвет из 4 пластиков. В сопле пластик не смешивается — цвет набирается тремя тонкими слоями под "
                + "поверхностью (по 0,4 мм), каждый своей головкой: наружный даёт тон, нижние просвечивают. 4×4×4 = 64 оттенка. "
                + "Тело детали — самым светлым пластиком (подложка).\n\nЛучше всего: голубой, пурпурный, жёлтый, белый — полупрозрачный PLA, слой 0,12.",
                13.5f, 0xFFB0B6C3, false));
        LinearLayout inks = new LinearLayout(this);
        inks.setPadding(0, px(10), 0, px(6));
        for (int e = 0; e < 4; e++) {
            TextView c = tv("Головка " + (e + 1) + (e == Spectrum.white() ? "\nтело" : "") + (has != null && !has[e] ? "\nпусто" : ""), 12, Color.WHITE, true);
            c.setGravity(Gravity.CENTER);
            c.setShadowLayer(px(3), 0, 0, Color.BLACK);
            c.setPadding(px(4), px(10), px(4), px(10));
            c.setBackground(round(Spectrum.ink[e], 12, 0x66FFFFFF));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
            lp.setMargins(px(3), 0, px(3), 0);
            inks.addView(c, lp);
        }
        l.addView(inks);
        status = tv("", 14, 0xFFDDE2EA, false);
        status.setPadding(px(14), px(12), px(14), px(12));
        status.setBackground(round(CARD, 16, 0x33B07CFF));
        l.addView(status);
        pal = new PaletteView(this);
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(-1, -2);
        pl.setMargins(0, px(10), 0, 0);
        l.addView(pal, pl);
        btn(l, "1️⃣ Калибровочная пластина на стол (64 цвета)", v -> done("plate"));
        btn(l, "2️⃣ Снять пластину: фото из галереи", v -> {
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.setType("image/*");
            i.addCategory(Intent.CATEGORY_OPENABLE);
            try { startActivityForResult(i, PICK); } catch (Exception e) { toast("Нет приложения для выбора фото"); }
        });
        if (PhoneBridge.on(this)) btn(l, "2️⃣ Снять пластину камерой моста (с подсветкой)", v -> {
            toast("Снимаю…");
            new Thread(() -> {
                byte[] j = PhoneBridge.snapshotLit(this);
                Bitmap bm = j == null ? null : BitmapFactory.decodeByteArray(j, 0, j.length);
                ui.post(() -> { if (bm == null) toast("Мост не дал кадр"); else corners(bm); });
            }).start();
        });
        btn(l, "🎯 Подобрать 4 катушки под картинку", v -> chooseSpools());
        btn(l, "3️⃣ Раскрасить выбранную деталь спектром", v -> done("apply"));
        btn(l, "↺ Сбросить калибровку (снова по расчёту)", v -> {
            Spectrum.measured = null;
            getSharedPreferences(PREFS, 0).edit().remove("cal").apply();
            Spectrum.load("");
            refresh();
        });
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(BG);
        sv.addView(l);
        setContentView(sv);
        refresh();
    }

    private void refresh() {
        String s;
        if (Spectrum.calibrated()) s = String.format(Locale.ROOT, "✓ Цвета сняты с вашей пластины (расчёт расходился на ΔE %.1f).", Spectrum.fitDe);
        else if (Spectrum.measured != null) s = "⚠ Калибровка была для других пластиков — сейчас цвета по расчёту. Напечатайте и снимите пластину заново.";
        else s = "Цвета пока по расчёту (примерно). Для точных: напечатайте пластину (1), снимите её (2).";
        boolean all = true;
        if (has != null) for (boolean h : has) all &= h;
        if (!all) s += "\n⚠ Не во всех головках есть пластик — рецепты только из заправленных.";
        status.setText(s + "\nНажмите на квадрат — увидите рецепт (головки снизу вверх).");
        pal.invalidate();
    }

    private void done(String act) {
        setResult(RESULT_OK, new Intent().putExtra("act", act));
        finish();
    }

    // ------------------------------------------------------------------ подбор катушек под картинку
    private void chooseSpools() {
        android.content.SharedPreferences p = getSharedPreferences(PREFS, 0);
        boolean[] on = new boolean[Spectrum.SPOOL_NAMES.length];
        String saved = p.getString("spools", "");
        for (int i = 0; i < on.length; i++) on[i] = saved.contains("|" + i + "|");
        new android.app.AlertDialog.Builder(this).setTitle("Какие катушки у вас есть?")
                .setMultiChoiceItems(Spectrum.SPOOL_NAMES, on, (d, i, c) -> on[i] = c)
                .setPositiveButton("Дальше: картинка", (d, w) -> {
                    StringBuilder sb = new StringBuilder("|");
                    int k = 0;
                    for (int i = 0; i < on.length; i++) if (on[i]) { sb.append(i).append('|'); k++; }
                    p.edit().putString("spools", sb.toString()).apply();
                    if (k < 4) { toast("Отметьте хотя бы 4 катушки"); return; }
                    Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                    i.setType("image/*");
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    try { startActivityForResult(i, MATCH); } catch (Exception e) { toast("Нет приложения для выбора фото"); }
                }).setNegativeButton("Отмена", null).show();
    }

    private void matchImage(Bitmap bm) {
        String saved = getSharedPreferences(PREFS, 0).getString("spools", "");
        List<Integer> have = new java.util.ArrayList<>();
        for (int i = 0; i < Spectrum.SPOOL_NAMES.length; i++) if (saved.contains("|" + i + "|")) have.add(i);
        int[] rgb = new int[have.size()];
        for (int i = 0; i < rgb.length; i++) rgb[i] = Spectrum.SPOOL_RGB[have.get(i)];
        Bitmap s = Bitmap.createScaledBitmap(bm, 60, Math.max(1, 60 * bm.getHeight() / bm.getWidth()), true);
        int[] px = new int[s.getWidth() * s.getHeight()];
        s.getPixels(px, 0, s.getWidth(), 0, 0, s.getWidth(), s.getHeight());
        android.app.AlertDialog wait = new android.app.AlertDialog.Builder(this).setMessage("Перебираю четвёрки катушек…").setCancelable(false).show();
        new Thread(() -> {
            List<Spectrum.Pick> top = Spectrum.pickInks(px, rgb, 3);
            ui.post(() -> {
                wait.dismiss();
                String[] rows = new String[top.size()];
                for (int t = 0; t < top.size(); t++) {
                    Spectrum.Pick pk = top.get(t);
                    int body = 0;
                    for (int e = 1; e < 4; e++) if (Colors.lab(pk.rgb[e])[0] > Colors.lab(pk.rgb[body])[0]) body = e;
                    StringBuilder r = new StringBuilder((t + 1) + ". ");
                    for (int e = 0; e < 4; e++) r.append(e > 0 ? " + " : "").append(Spectrum.SPOOL_NAMES[have.get(pk.idx[e])]).append(e == body ? " (тело)" : "");
                    r.append(String.format(Locale.ROOT, "\n   похожесть: %s (ΔE %.1f)", pk.de < 8 ? "отлично" : pk.de < 13 ? "хорошо" : pk.de < 20 ? "так себе" : "плохо", pk.de));
                    rows[t] = r.toString();
                }
                new android.app.AlertDialog.Builder(this).setTitle("Лучшие четвёрки для этой картинки")
                        .setItems(rows, (d, w) -> {
                            Spectrum.setInks(top.get(w).rgb);
                            refresh();
                            new android.app.AlertDialog.Builder(this).setTitle("Заправьте эти 4 катушки")
                                    .setMessage(rows[w] + "\n\nПалитра выше — уже для них (по расчёту). Заправьте катушки в любые головки: "
                                            + "приложение возьмёт цвета головок с принтера. Потом — пластина (1) и снимок (2) для точных цветов.")
                                    .setPositiveButton("Понятно", null).show();
                        }).setNegativeButton("Закрыть", null).show();
            });
        }).start();
    }

    @Override protected void onActivityResult(int rq, int rc, Intent d) {
        super.onActivityResult(rq, rc, d);
        if (rq == MATCH && rc == RESULT_OK && d != null && d.getData() != null) {
            try (InputStream in = getContentResolver().openInputStream(d.getData())) {
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inSampleSize = 8;
                Bitmap bm = BitmapFactory.decodeStream(in, null, o);
                if (bm == null) toast("Не удалось открыть картинку"); else matchImage(bm);
            } catch (Exception e) { toast("Не удалось открыть картинку: " + e.getMessage()); }
            return;
        }
        if (rq != PICK || rc != RESULT_OK || d == null || d.getData() == null) return;
        try (InputStream in = getContentResolver().openInputStream(d.getData())) {
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inSampleSize = 1;
            byte[] all = readAll(in);
            o.inJustDecodeBounds = true;
            BitmapFactory.decodeByteArray(all, 0, all.length, o);
            int s = 1;
            while (Math.max(o.outWidth, o.outHeight) / s > 2000) s *= 2;
            o.inJustDecodeBounds = false;
            o.inSampleSize = s;
            Bitmap bm = BitmapFactory.decodeByteArray(all, 0, all.length, o);
            if (bm == null) { toast("Не удалось открыть фото"); return; }
            corners(bm);
        } catch (Exception e) { toast("Не удалось открыть фото: " + e.getMessage()); }
    }

    static byte[] readAll(InputStream in) throws java.io.IOException {
        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
        byte[] b = new byte[65536];
        for (int n; (n = in.read(b)) > 0; ) bo.write(b, 0, n);
        return bo.toByteArray();
    }

    // ------------------------------------------------------------------ 4 угла на фото
    private void corners(Bitmap bm) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setBackgroundColor(BG);
        TextView hint = tv("", 15, Color.WHITE, true);
        hint.setPadding(px(12), px(10), px(12), px(10));
        l.addView(hint);
        CornerView cv = new CornerView(this, bm, hint);
        l.addView(cv, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout row = new LinearLayout(this);
        row.setPadding(px(8), 0, px(8), px(8));
        TextView again = tv("↺ Заново", 15, Color.WHITE, true), read = tv("✓ Считать цвета", 15, Color.WHITE, true), back = tv("✕", 15, Color.WHITE, true);
        for (TextView b : new TextView[]{back, again, read}) {
            b.setGravity(Gravity.CENTER);
            b.setPadding(px(10), px(13), px(10), px(13));
            b.setBackground(round(CARD, 14, 0x66B07CFF));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, b == back ? 0.5f : 1);
            lp.setMargins(px(4), px(8), px(4), 0);
            row.addView(b, lp);
        }
        l.addView(row);
        back.setOnClickListener(v -> main());
        again.setOnClickListener(v -> cv.reset());
        read.setOnClickListener(v -> {
            if (cv.n < 4) { toast("Отметьте все 4 угловых квадрата"); return; }
            try {
                int w = bm.getWidth(), h = bm.getHeight();
                int[] p = new int[w * h];
                bm.getPixels(p, 0, w, 0, 0, w, h);
                double de = Spectrum.accept(Spectrum.extract(p, w, h, cv.pts));
                getSharedPreferences(PREFS, 0).edit().putString("cal", Spectrum.save()).apply();
                main();
                new AlertDialog.Builder(this).setTitle("🌈 Цвета сняты")
                        .setMessage(String.format(Locale.ROOT, "64 рецепта записаны с вашей пластины. Расчёт отличался от фото на ΔE %.1f "
                                + "(до 2 — глаз не видит, до 5 — близко, больше — калибровка была нужна).\n\nТеперь «3️⃣ Раскрасить» подбирает рецепты по настоящим цветам.", de))
                        .setPositiveButton("Хорошо", null).show();
            } catch (Exception e) { toast("Не получилось: " + e.getMessage()); }
        });
        setContentView(l);
        cv.reset();
    }

    final class CornerView extends View {
        final Bitmap bm;
        final TextView hint;
        final float[] pts = new float[8];
        int n;
        private final RectF dst = new RectF();
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final String[] what = {"квадрат №1 — у маленькой метки", "№8 — другой конец того же ряда", "№64 — дальний угол", "№57 — последний угол"};

        CornerView(Context c, Bitmap b, TextView h) { super(c); bm = b; hint = h; }

        void reset() { n = 0; upd(); invalidate(); }

        private void upd() { hint.setText(n < 4 ? "Нажмите центр: " + (n + 1) + ") " + what[n] : "✓ Готово — «Считать цвета». Свет ровный, без бликов."); }

        @Override protected void onDraw(Canvas c) {
            float s = Math.min(getWidth() / (float) bm.getWidth(), getHeight() / (float) bm.getHeight());
            float w = bm.getWidth() * s, h = bm.getHeight() * s;
            dst.set((getWidth() - w) / 2, (getHeight() - h) / 2, (getWidth() + w) / 2, (getHeight() + h) / 2);
            c.drawBitmap(bm, null, dst, null);
            p.setTextSize(16 * dp);
            for (int i = 0; i < n; i++) {
                float x = dst.left + pts[i * 2] * s, y = dst.top + pts[i * 2 + 1] * s;
                p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(3 * dp); p.setColor(ACC);
                c.drawCircle(x, y, 12 * dp, p);
                p.setStyle(Paint.Style.FILL); p.setColor(Color.WHITE);
                c.drawText(String.valueOf(i + 1), x + 14 * dp, y - 8 * dp, p);
                if (i > 0) { p.setColor(ACC); c.drawLine(dst.left + pts[i * 2 - 2] * s, dst.top + pts[i * 2 - 1] * s, x, y, p); }
            }
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getAction() != MotionEvent.ACTION_UP || n >= 4 || dst.width() <= 0) return true;
            float s = dst.width() / bm.getWidth();
            pts[n * 2] = (e.getX() - dst.left) / s;
            pts[n * 2 + 1] = (e.getY() - dst.top) / s;
            n++;
            upd();
            invalidate();
            return true;
        }
    }

    // ------------------------------------------------------------------ палитра (как на пластине: 8×8)
    final class PaletteView extends View {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        PaletteView(Context c) { super(c); }

        @Override protected void onMeasure(int ws, int hs) { int w = MeasureSpec.getSize(ws); setMeasuredDimension(w, w); }

        @Override protected void onDraw(Canvas c) {
            float cell = getWidth() / 8f;
            p.setTextSize(cell * 0.24f);
            p.setTypeface(Typeface.MONOSPACE);
            for (int r = 0; r < Spectrum.N; r++) {
                boolean ok = has == null || has[Spectrum.inner(r)] && has[Spectrum.mid(r)] && has[Spectrum.outer(r)];
                int col = Spectrum.rgb(Spectrum.lab(r));
                float x = (r % 8) * cell, y = (r / 8) * cell;
                p.setStyle(Paint.Style.FILL);
                p.setColor(ok ? col : 0xFF222222);
                c.drawRoundRect(x + 2, y + 2, x + cell - 2, y + cell - 2, cell * 0.12f, cell * 0.12f, p);
                p.setColor(Colors.lab(col)[0] > 60 ? 0xAA000000 : 0xAAFFFFFF);
                c.drawText(Spectrum.name(r), x + cell * 0.12f, y + cell * 0.88f, p);
            }
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getAction() != MotionEvent.ACTION_UP) return true;
            float cell = getWidth() / 8f;
            int r = (int) (e.getY() / cell) * 8 + (int) (e.getX() / cell);
            if (r < 0 || r >= Spectrum.N) return true;
            double[] lab = Spectrum.lab(r);
            toast(String.format(Locale.ROOT, "Рецепт %s: снизу головка %d, середина %d, снаружи %d · #%06X · L %.0f",
                    Spectrum.name(r), Spectrum.inner(r) + 1, Spectrum.mid(r) + 1, Spectrum.outer(r) + 1, Spectrum.rgb(lab) & 0xFFFFFF, lab[0]));
            return true;
        }
    }

    private void toast(String s) { android.widget.Toast.makeText(this, s, android.widget.Toast.LENGTH_LONG).show(); }

    private TextView tv(String s, float size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(size); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private void btn(LinearLayout l, String s, View.OnClickListener c) {
        TextView b = tv(s, 15, Color.WHITE, true);
        b.setGravity(Gravity.CENTER);
        b.setPadding(px(14), px(13), px(14), px(13));
        b.setBackground(round(CARD, 14, 0x66B07CFF));
        b.setOnClickListener(c);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, px(8), 0, 0);
        l.addView(b, lp);
    }

    private GradientDrawable round(int color, int r, int stroke) {
        GradientDrawable g = new HudFrame();
        g.setColor(color); g.setCornerRadius(px(r)); g.setStroke(px(1), stroke);
        return g;
    }
}
