package app.c5print;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.GridLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Художественная печать: плетение, бисер, капли, узоры. Всё редактируется (техника, форма, размер, капля, время),
 * а настройки печати и G-code пересчитываются сами после каждого изменения; сбоку — живой предпросмотр.
 */
public class ArtActivity extends Activity {
    public static final String EXTRA_MATS = "mats", EXTRA_COLS = "cols", EXTRA_HAS = "has";
    public static final String RES_FILE = "file", RES_NAME = "name";

    private static final int BG = 0xFF14121F, CARD = 0xFF221F33, TXT = 0xFFF2F0FA, DIM = 0xFFA9A3C9, ACC = 0xFFE0457B;
    private final Woven.Params p = new Woven.Params();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private JSONObject pack;
    private SharedPreferences prefs;
    private boolean[] has = new boolean[4];
    private int maxH = 12, gen = 0;
    private Woven.Result last;
    private File lastFile;
    private Preview preview;
    private TextView info;
    private Button go;
    private float dp;

    private final Runnable rebuild = this::rebuildNow;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        String[] mats = getIntent().getStringArrayExtra(EXTRA_MATS), cols = getIntent().getStringArrayExtra(EXTRA_COLS);
        boolean[] h = getIntent().getBooleanArrayExtra(EXTRA_HAS);
        if (mats != null) for (int i = 0; i < 4 && i < mats.length; i++) if (mats[i] != null && !mats[i].isEmpty()) p.mats[i] = mats[i];
        if (cols != null) for (int i = 0; i < 4 && i < cols.length; i++) if (cols[i] != null && cols[i].startsWith("#")) p.cols[i] = cols[i];
        if (h != null) has = h;
        p.mode = prefs.getInt("wvMode", 0); p.shape = prefs.getInt("wvShape", 0);
        p.height = prefs.getInt("wvH", 110); p.diameter = prefs.getInt("wvD", 90); p.slot = prefs.getInt("wvSlot", 0);
        p.k = prefs.getFloat("wvK", 0); maxH = prefs.getInt("wvMax", 12);
        try { String cs = prefs.getString("wvCustom", ""); if (!cs.isEmpty()) { String[] a = cs.split(","); p.custom = new double[a.length]; for (int i = 0; i < a.length; i++) p.custom[i] = Double.parseDouble(a[i]); } } catch (Exception ignored) { p.custom = null; }
        try (InputStream in = getAssets().open("slicer/pack.json")) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            pack = new JSONObject(bo.toString("UTF-8"));
        } catch (Exception e) { finish(); return; }

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(BG);
        root.setPadding(px(14), px(14), px(14), px(14));
        TextView title = t("🎨 Художественная печать", 20, TXT, true);
        root.addView(title);
        root.addView(t("Без нарезчика: приложение само строит путь сопла и все настройки печати под выбранный размер.", 12.5f, DIM, false));
        preview = new Preview();
        root.addView(preview, new LinearLayout.LayoutParams(-1, px(300)));
        info = t("Считаю…", 13, TXT, false);
        info.setPadding(0, px(6), 0, px(6));
        root.addView(info);

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        ScrollView sv = new ScrollView(this);
        sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));

        box.addView(head("Техника"));
        box.addView(chips(Woven.MODES, 2, () -> p.mode, v -> p.mode = v));
        box.addView(head("Форма"));
        box.addView(chips(Woven.SHAPES, 3, () -> p.shape, v -> {
            p.shape = v;
            if (v == 8) { pickPhoto(); return; }
            if (Woven.ASPECT[v] > 0) setHeight(p.diameter * Woven.ASPECT[v]);       // пропорции как у образца
        }));
        box.addView(t("📷 По фото: снимите вазу сбоку на однотонном фоне (стена, лист бумаги) — приложение снимет силуэт.", 12, DIM, false));
        LinearLayout hs = slider("Высота", 20, 220, (int) p.height, " мм", v -> p.height = v);
        hBar = (SeekBar) hs.getChildAt(1);
        box.addView(hs);
        box.addView(slider("Диаметр", 20, 200, (int) p.diameter, " мм", v -> p.diameter = v));
        box.addView(slider("Капля / петля (0 — авто по размеру)", 0, 60, p.k <= 0 ? 0 : (int) Math.round((p.k - 0.8) * 100) + 1,
                "", v -> p.k = v == 0 ? 0 : 0.8 + (v - 1) / 100.0, v -> v == 0 ? "авто" : String.format(Locale.ROOT, "×%.2f", 0.8 + (v - 1) / 100.0)));
        box.addView(slider("Не дольше (0 — без ограничения)", 0, 24, maxH, " ч", v -> maxH = v));
        box.addView(head("Слот фона / основной цвет (для узоров остальные заправленные слоты дают рисунок)"));
        GridLayout gs = new GridLayout(this); gs.setColumnCount(4);
        Button[] sb = new Button[4];
        for (int i = 0; i < 4; i++) {
            final int k = i;
            sb[i] = new Button(this); sb[i].setAllCaps(false); sb[i].setTextSize(12);
            sb[i].setText((i + 1) + "\n" + p.mats[i] + (has[i] ? "" : "\n(пусто?)"));
            int c = parse(p.cols[i]);
            GradientDrawable g = new GradientDrawable(); g.setColor(c); g.setCornerRadius(px(10));
            sb[i].setBackground(g); sb[i].setTextColor(((c >> 16) & 0xFF) + ((c >> 8) & 0xFF) > 300 ? 0xFF202124 : 0xFFFFFFFF);
            sb[i].setOnClickListener(v -> { p.slot = k; for (int j = 0; j < 4; j++) sb[j].setAlpha(j == k ? 1f : 0.4f); changed(); });
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams(); lp.width = px(78); lp.setMargins(px(3), px(3), px(3), px(3));
            gs.addView(sb[i], lp);
        }
        for (int j = 0; j < 4; j++) sb[j].setAlpha(j == p.slot ? 1f : 0.4f);
        box.addView(gs);
        CheckBox cal = new CheckBox(this);
        cal.setText("Тест-калибровка: 4 пояса снизу вверх — капля/петля ×0.8, ×0.95, ×1.1, ×1.25");
        cal.setTextColor(TXT);
        cal.setOnCheckedChangeListener((v, c) -> { p.calib = c; changed(); });
        box.addView(cal);
        box.addView(t("Подсказки:\n• Плетение и бисер — прочные: нити и капли сплавлены по всей стенке.\n• Капли столбиками — ажурные, на большом размере хрупкие: держатся только столбиками.\n• Крупное изделие — крупнее капля (авто): прочнее и быстрее.\n• 🧵 Тканьё волной — как на видео «tejido»: сплошная нить волной вверх-вниз, полосы цветов по виткам. Самая прочная из узорных.\n• Узор и тканьё меняют головку по рядам; рядом с изделием будут капли прочистки — их просто снять.", 12, DIM, false));

        go = new Button(this); go.setAllCaps(false); go.setText("▶ Печатать"); go.setTextSize(16); go.setTextColor(0xFFFFFFFF);
        GradientDrawable gg = new GradientDrawable(); gg.setColor(ACC); gg.setCornerRadius(px(14)); go.setBackground(gg);
        go.setOnClickListener(v -> {
            if (lastFile == null || last == null) return;
            save();
            setResult(RESULT_OK, new Intent().putExtra(RES_FILE, lastFile.getPath()).putExtra(RES_NAME, lastFile.getName()));
            finish();
        });
        LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-1, px(54)); gl.topMargin = px(8);
        root.addView(go, gl);
        setContentView(root);
        changed();
    }

    private SeekBar hBar;
    private static final int PICK = 1;

    private void setHeight(double hgt) {
        int v = (int) Math.max(20, Math.min(220, Math.round(hgt)));
        p.height = v;
        if (hBar != null) hBar.setProgress(v - 20);
    }

    private void pickPhoto() {
        Intent i = new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(Intent.createChooser(i, "Фото вазы"), PICK);
    }

    @Override protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rq != PICK || rc != RESULT_OK || data == null || data.getData() == null) return;
        android.net.Uri u = data.getData();
        info.setText("Снимаю силуэт с фото…");
        work.execute(() -> {
            double[] pr = null;
            try (InputStream in = getContentResolver().openInputStream(u)) {
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inSampleSize = 1;
                android.graphics.Bitmap bm0 = android.graphics.BitmapFactory.decodeStream(in, null, o);
                if (bm0 != null) {
                    float sc = Math.min(1f, 900f / Math.max(bm0.getWidth(), bm0.getHeight()));
                    android.graphics.Bitmap bm = sc < 1 ? android.graphics.Bitmap.createScaledBitmap(bm0, Math.round(bm0.getWidth() * sc), Math.round(bm0.getHeight() * sc), true) : bm0;
                    int w = bm.getWidth(), h = bm.getHeight();
                    int[] px = new int[w * h];
                    bm.getPixels(px, 0, w, 0, 0, w, h);
                    pr = Woven.fromPixels(px, w, h);
                }
            } catch (Throwable ignored) { }
            final double[] f = pr;
            ui.post(() -> {
                if (f == null) { info.setText("Не получилось снять силуэт: нужен однотонный фон и ваза целиком в кадре."); return; }
                p.custom = java.util.Arrays.copyOfRange(f, 1, f.length);
                setHeight(p.diameter * f[0]);
                changed();
            });
        });
    }

    private void save() {
        prefs.edit().putInt("wvMode", p.mode).putInt("wvShape", p.shape).putInt("wvH", (int) p.height).putInt("wvD", (int) p.diameter)
                .putInt("wvSlot", p.slot).putFloat("wvK", (float) p.k).putInt("wvMax", maxH)
                .putString("wvCustom", p.custom == null ? "" : java.util.Arrays.toString(p.custom).replaceAll("[\\[\\] ]", "")).apply();
    }

    private void changed() {
        go.setEnabled(false); go.setAlpha(0.5f);
        info.setText("Считаю…");
        ui.removeCallbacks(rebuild);
        ui.postDelayed(rebuild, 350);
    }

    private void rebuildNow() {
        final int my = ++gen;
        final Woven.Params q = copy(p);
        java.util.List<Integer> used = new java.util.ArrayList<>();
        used.add(q.slot);
        for (int i = 0; i < 4; i++) if (i != q.slot && has[i]) used.add(i);
        q.slots = new int[used.size()];
        for (int i = 0; i < q.slots.length; i++) q.slots[i] = used.get(i);
        q.mat = q.mats[q.slot]; q.color = q.cols[q.slot];
        final int mh = maxH;
        work.execute(() -> {
            String err = null; Woven.Result r = null;
            File f = new File(getCacheDir(), "art_" + new String[]{"pletenie", "biser", "kapli", "uzor", "tkanyo", "tkanyo_volna"}[q.mode] + ".gcode");
            try {
                if (q.shape == 8 && q.custom == null) err = "Выберите фото вазы (форма «📷 По фото»).";
                else if ((q.mode == 3 || q.mode == 4) && q.slots.length < 2) err = "Для узора нужны хотя бы 2 заправленных слота.";
                else r = Woven.makeFit(pack, q, f, mh);
            } catch (Throwable e) { err = "Не получилось: " + e.getMessage(); }
            final Woven.Result rr = r; final String er = err;
            ui.post(() -> {
                if (my != gen) return;
                if (er != null) { info.setText(er); return; }
                last = rr; lastFile = f;
                preview.set(rr, q);
                StringBuilder s = new StringBuilder();
                s.append(String.format(Locale.ROOT, "%d×%d мм · %s · %.0f г", (int) q.height, (int) q.diameter, hm(rr.seconds), rr.grams));
                if (rr.beads > 0) s.append(" · капель ").append(rr.beads);
                if (rr.changes > 0) s.append(" · смен головки ").append(rr.changes);
                s.append(String.format(Locale.ROOT, "\nкапля/петля ×%.2f%s", rr.kUsed, p.k <= 0 ? " (авто)" : ""));
                for (int i = 0; i < 4; i++) if (rr.slotGrams[i] > 0.05) s.append(String.format(Locale.ROOT, " · слот %d: %.0f г", i + 1, rr.slotGrams[i]));
                if (!rr.warn.isEmpty()) s.append("\n⚠ ").append(rr.warn);
                info.setText(s);
                go.setEnabled(true); go.setAlpha(1f);
            });
        });
    }

    private static Woven.Params copy(Woven.Params a) {
        Woven.Params b = new Woven.Params();
        b.shape = a.shape; b.height = a.height; b.diameter = a.diameter; b.slot = a.slot; b.mode = a.mode; b.k = a.k; b.calib = a.calib;
        b.amp = a.amp; b.cell = a.cell; b.layer = a.layer; b.width = a.width;
        b.mats = a.mats.clone(); b.cols = a.cols.clone(); b.custom = a.custom;
        return b;
    }

    private static String hm(int sec) { return sec >= 3600 ? (sec / 3600) + " ч " + (sec % 3600 / 60) + " мин" : (sec / 60) + " мин"; }

    // ------------------------------------------------------------------ UI-кусочки
    private int px(float v) { return Math.round(v * dp); }
    private static int parse(String c) { try { return Color.parseColor(c); } catch (Exception e) { return 0xFF888888; } }

    private TextView t(String s, float sp, int color, boolean bold) {
        TextView v = new TextView(this); v.setText(s); v.setTextSize(sp); v.setTextColor(color);
        if (bold) v.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return v;
    }

    private TextView head(String s) { TextView v = t(s, 14, TXT, true); v.setPadding(0, px(12), 0, px(4)); return v; }

    interface IntGet { int get(); }
    interface IntSet { void set(int v); }
    interface Fmt { String f(int v); }

    private GridLayout chips(String[] names, int colsN, IntGet get, IntSet set) {
        GridLayout g = new GridLayout(this); g.setColumnCount(colsN);
        Button[] bs = new Button[names.length];
        Runnable upd = () -> { for (int i = 0; i < bs.length; i++) { bs[i].setAlpha(i == get.get() ? 1f : 0.45f); } };
        for (int i = 0; i < names.length; i++) {
            final int k = i;
            bs[i] = new Button(this); bs[i].setText(names[i]); bs[i].setAllCaps(false); bs[i].setTextSize(12); bs[i].setTextColor(TXT);
            GradientDrawable d = new GradientDrawable(); d.setColor(CARD); d.setCornerRadius(px(10)); d.setStroke(px(1), ACC); bs[i].setBackground(d);
            bs[i].setOnClickListener(v -> { set.set(k); upd.run(); changed(); });
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams();
            lp.width = (getResources().getDisplayMetrics().widthPixels - px(40)) / colsN - px(6); lp.setMargins(px(3), px(3), px(3), px(3));
            g.addView(bs[i], lp);
        }
        upd.run();
        return g;
    }

    private LinearLayout slider(String name, int min, int max, int val, String unit, IntSet set) {
        return slider(name, min, max, val, unit, set, v -> v + unit);
    }

    private LinearLayout slider(String name, int min, int max, int val, String unit, IntSet set, Fmt fmt) {
        LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); l.setPadding(0, px(8), 0, 0);
        TextView lab = t(name + ": " + fmt.f(val), 14, TXT, true);
        SeekBar sb = new SeekBar(this);
        sb.setMax(max - min); sb.setProgress(Math.max(0, Math.min(max - min, val - min)));
        sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int pr, boolean user) { int v = pr + min; lab.setText(name + ": " + fmt.f(v)); set.set(v); if (user) changed(); }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });
        l.addView(lab); l.addView(sb);
        return l;
    }

    /** Вид сбоку на то, что получится: капли — кружками в цвете слота, нить — точками. */
    private final class Preview extends View {
        private Woven.Result r; private Woven.Params q;
        private final Paint pt = new Paint(Paint.ANTI_ALIAS_FLAG);
        Preview() { super(ArtActivity.this); }
        void set(Woven.Result r, Woven.Params q) { this.r = r; this.q = q; invalidate(); }

        @Override protected void onDraw(Canvas c) {
            c.drawColor(0xFF0E0C17);
            if (r == null || r.prevN == 0) return;
            float minX = 1e9f, maxX = -1e9f, maxZ = 1;
            for (int i = 0; i < r.prevN; i++) { float x = r.prev[i * 4], z = r.prev[i * 4 + 1]; minX = Math.min(minX, x); maxX = Math.max(maxX, x); maxZ = Math.max(maxZ, z); }
            float w = getWidth(), h = getHeight(), pad = px(10);
            float s = Math.min((w - 2 * pad) / Math.max(1, maxX - minX), (h - 2 * pad) / maxZ);
            float ox = (w - (maxX - minX) * s) / 2, oy = h - pad;
            float rad = (float) Math.max(1.2f, 1.35 * r.kUsed * s * 0.9);
            int[] col = new int[4];
            for (int i = 0; i < 4; i++) col[i] = parse(q.cols[i]);
            for (int i = 0; i < r.prevN; i++) {
                float x = ox + (r.prev[i * 4] - minX) * s, y = oy - r.prev[i * 4 + 1] * s;
                int sl = (int) r.prev[i * 4 + 2];
                pt.setColor(col[Math.max(0, Math.min(3, sl))]);
                c.drawCircle(x, y, r.prev[i * 4 + 3] > 0 ? rad : Math.max(1f, s * 0.35f), pt);
            }
        }
    }
}
