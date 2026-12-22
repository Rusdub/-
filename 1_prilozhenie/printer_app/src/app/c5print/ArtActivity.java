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

    private static final int BG = 0xFF060E1A, CARD = 0xE60E2033, TXT = 0xFFDDEBFA, DIM = 0xFF9DB9D2, ACC = 0xFF0A86A8;
    private final Woven.Params p = new Woven.Params();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private JSONObject pack;
    private SharedPreferences prefs;
    private boolean[] has = new boolean[4];
    private Runnable colorRefresh;
    static boolean HIDDEN_MODE(int m) { return m == 4; }          // дубль «Бисер узором»
    static boolean multi(int m) { return m == 3 || m == 4 || m == 5 || m == 6 || m == 10 || m == 12 || m == 14 || m == 16; }
    private boolean[] on = {true, true, true, true};   // какие слоты идут в изделие (полосы — в этом порядке снизу вверх)
    private int maxH = 12, gen = 0;
    private Woven.Result last;
    private File lastFile;
    private Preview preview;
    private TextView info;
    private Button go;
    private float dp;

    private final Runnable rebuild = this::rebuildNow;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); Theme.current(this);
        dp = getResources().getDisplayMetrics().density;
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        String[] mats = getIntent().getStringArrayExtra(EXTRA_MATS), cols = getIntent().getStringArrayExtra(EXTRA_COLS);
        boolean[] h = getIntent().getBooleanArrayExtra(EXTRA_HAS);
        if (mats != null) for (int i = 0; i < 4 && i < mats.length; i++) if (mats[i] != null && !mats[i].isEmpty()) p.mats[i] = mats[i];
        try {                                                                    // катушки со склада: их пластик и температура производителя
            java.util.List<Stock.Item> st = Stock.load(prefs);
            for (int i = 0; i < 4; i++) {
                Stock.Item it = Stock.find(st, Stock.linkOf(prefs, i + 1)); Woven.TS[i] = 0;
                if (it == null || it.tMax <= 0) continue;
                String m = it.material.toUpperCase(java.util.Locale.ROOT);
                p.mats[i] = m.contains("PETG") ? "PETG" : m.contains("TPU") ? "TPU" : m.contains("ABS") ? "ABS" : "PLA";
                Woven.TS[i] = Math.max(it.tMin, it.mid() - 5);
            }
        } catch (Throwable ignored) { }
        if (cols != null) for (int i = 0; i < 4 && i < cols.length; i++) if (cols[i] != null && cols[i].startsWith("#")) p.cols[i] = cols[i];
        if (h != null) has = h;
        p.mode = prefs.getInt("wvMode", 0); p.shape = prefs.getInt("wvShape", 0);
        if (p.shape == 8 || p.shape == 13) p.shape = Woven.MODE_SHAPE[Math.min(p.mode, Woven.MODE_SHAPE.length - 1)];
        p.height = prefs.getInt("wvH", 110); p.diameter = prefs.getInt("wvD", 90); p.slot = prefs.getInt("wvSlot", 0);
        { String os = prefs.getString("wvOn", "1111"); for (int i = 0; i < 4 && i < os.length(); i++) on[i] = os.charAt(i) == '1'; }
        p.k = prefs.getFloat("wvK", 0); maxH = prefs.getInt("wvMax", 12); p.strong = prefs.getInt("wvStrong", 1); p.purgeIn = prefs.getBoolean("wvPurgeIn", true); p.starBeads = prefs.getInt("wvBeads", 0); p.smoothIn = prefs.getBoolean("wvSmoothIn", false);
        try (InputStream in = getAssets().open("slicer/pack.json")) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            pack = new JSONObject(bo.toString("UTF-8"));
        } catch (Exception e) { finish(); return; }
        showKinds();
    }

    // ------------------------------------------------------------------ экран 1: виды печати
    private int screen = 0;
    private final Woven.Result[] thumbs = new Woven.Result[Woven.MODES.length];
    private final boolean[] thumbQ = new boolean[Woven.MODES.length];

    private LinearLayout page(String title, String sub) {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new HudSky(this));
        root.setPadding(px(14), px(14), px(14), px(14));
        root.addView(t(title, 20, TXT, true));
        if (sub != null) root.addView(t(sub, 12.5f, DIM, false));
        return root;
    }

    private void showKinds() {
        screen = 0;
        LinearLayout root = page("🎨 Художественная печать", "Выберите вид печати. Приложение само строит путь сопла и все настройки, а форму подгоняет так, чтобы печаталось правильно.");
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        ScrollView sv = new ScrollView(this); sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));
        // узоры стенки на ЛЮБОЙ модели (фигурки, баран): обычная нарезка, узором идёт только наружная нить
        String[][] anyM = {{"beads", "🔮 Бисер на любой модели", "Круглые бусины рядами со сдвигом, низ под 45° — без опор. Фигурки, баран, игрушки: ноги, голова, рога остаются. Модель режется как обычно, бусинами идёт только наружная нить — прочно."},
                {"knit", "🧶 Вязка на любой модели", "Петли-«V» столбиками, как чулочная вязка: шарф, шапка, морда. Можно вместе с бисером — свой узор для каждого цвета."},
                {"scales", "🐉 Чешуя (как плафоны с видео)", "Каждый слой волной, соседние слои в противофазе — мелкая плетёная сетка на любой форме, свет играет."}};
        for (String[] am : new String[0][]) {   // карточки «на любой модели» — это обычная нарезка, убраны
            LinearLayout card = new LinearLayout(this); card.setOrientation(LinearLayout.HORIZONTAL); card.setPadding(px(8), px(8), px(8), px(8));
            GradientDrawable d = new HudFrame(); d.setColor(CARD); d.setCornerRadius(px(14)); card.setBackground(d);
            android.widget.ImageView iv = new android.widget.ImageView(this);
            try (java.io.InputStream in = getAssets().open("tex/" + am[0] + ".jpg")) { iv.setImageBitmap(android.graphics.BitmapFactory.decodeStream(in)); } catch (Exception ignored) { }
            iv.setScaleType(android.widget.ImageView.ScaleType.CENTER_CROP);
            card.addView(iv, new LinearLayout.LayoutParams(px(124), px(110)));
            LinearLayout tx = new LinearLayout(this); tx.setOrientation(LinearLayout.VERTICAL); tx.setPadding(px(10), 0, 0, 0);
            tx.addView(t(am[1], 15, TXT, true));
            tx.addView(t("🆕 новое · 🧪 сначала маленький образец", 11.5f, 0xFFFFB238, true));
            tx.addView(t(am[2], 12, DIM, false));
            card.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
            card.setOnClickListener(v -> startActivity(new android.content.Intent(this, SliceActivity.class)
                    .putExtra(SliceActivity.EXTRA_TEX, am[0]).putExtra(SliceActivity.EXTRA_MATS, p.mats.clone()).putExtra(SliceActivity.EXTRA_COLORS, p.cols.clone())));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2); lp.bottomMargin = px(8);
            box.addView(card, lp);
        }
        if (!prefs.getBoolean("artSeed", false))                          // уже напечатано до учёта: звёздное плетение (ваза и чаша)
            prefs.edit().putBoolean("artSeed", true).putInt("artOk6", Math.max(2, prefs.getInt("artOk6", 0))).apply();
        Integer[] order = new Integer[Woven.MODES.length];
        for (int i = 0; i < order.length; i++) order[i] = i;
        java.util.Arrays.sort(order, (x, y) -> {                         // сверху — чаще всего допечатанные
            int c = Integer.compare(ArtLog.ok(prefs, y), ArtLog.ok(prefs, x));
            return c != 0 ? c : Integer.compare(ArtLog.ok(prefs, y) + ArtLog.bad(prefs, y), ArtLog.ok(prefs, x) + ArtLog.bad(prefs, x));
        });
        for (int i : order) {
            if (HIDDEN_MODE(i)) continue;
            final int m = i;
            LinearLayout card = new LinearLayout(this); card.setOrientation(LinearLayout.HORIZONTAL); card.setPadding(px(8), px(8), px(8), px(8));
            GradientDrawable d = new HudFrame(); d.setColor(CARD); d.setCornerRadius(px(14)); card.setBackground(d);
            Thumb th = new Thumb(m);
            card.addView(th, new LinearLayout.LayoutParams(px(124), px(148)));
            LinearLayout tx = new LinearLayout(this); tx.setOrientation(LinearLayout.VERTICAL); tx.setPadding(px(10), 0, 0, 0);
            tx.addView(t(Woven.MODES[m], 15, TXT, true));
            tx.addView(statusLine(m));
            tx.addView(t(Woven.INFO[m], 12, DIM, false));
            card.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
            card.setOnClickListener(v -> showKind(m));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2); lp.bottomMargin = px(8);
            box.addView(card, lp);
        }
        setContentView(root);
        makeThumbs();
    }

    private void makeThumbs() {
        for (int i = 0; i < thumbs.length; i++) {
            if (thumbs[i] != null || thumbQ[i]) continue;
            thumbQ[i] = true;
            final int m = i;
            work.execute(() -> {
                try {
                    Woven.Params q = new Woven.Params();
                    q.mode = m; q.shape = Woven.MODE_SHAPE[m]; q.diameter = 60; q.height = Math.max(40, 60 * Math.max(0.6, Woven.ASPECT[q.shape] > 0 ? Woven.ASPECT[q.shape] : 1.1));
                    q.mats = p.mats.clone(); q.cols = p.cols.clone(); q.slot = 0; q.mat = q.mats[0]; q.color = q.cols[0];
                    q.slots = m == 3 || m == 4 || m == 5 || m == 6 || m == 10 || m == 12 || m == 14 ? new int[]{0, 1, 2, 3} : new int[]{0};
                    if (m == 11) q.pic = demoPic();
                    Woven.Result r = Woven.make(pack, q, new File(getCacheDir(), "thumb.gcode"));
                    thumbs[m] = r;
                    ui.post(() -> { View v = getWindow().getDecorView(); v.invalidate(); invalidateAll(v); });
                } catch (Throwable ignored) { }
            });
        }
    }

    private static void invalidateAll(View v) {
        v.invalidate();
        if (v instanceof android.view.ViewGroup) { android.view.ViewGroup g = (android.view.ViewGroup) v; for (int i = 0; i < g.getChildCount(); i++) invalidateAll(g.getChildAt(i)); }
    }

    /** Пример для «рисунка рельефом»: ёлка и снег. */
    private static float[][] demoPic() {
        float[][] a = new float[90][120];
        for (int i = 0; i < 90; i++) for (int j = 0; j < 120; j++) {
            double y = i / 90.0, x = Math.abs(j - 60) / 60.0;
            boolean tree = y > 0.12 && y < 0.95 && x < 0.55 * (1 - (y - 0.12) / 0.83) * (0.75 + 0.25 * Math.abs(Math.sin(y * 18)));
            a[i][j] = tree || (y > 0.06 && y < 0.12 && x < 0.07) || y < 0.05 ? 1 : 0;
        }
        return a;
    }

    // ------------------------------------------------------------------ экран 2: откуда взять форму
    /** Строка учёта: ✓ допечатано (зелёным), ✗ не допечатано (красным); ни разу — оранжевым «проба». */
    private LinearLayout statusLine(int m) {
        LinearLayout r = new LinearLayout(this); r.setOrientation(LinearLayout.HORIZONTAL);
        int ok = ArtLog.ok(prefs, m), bad = ArtLog.bad(prefs, m);
        if (ok + bad == 0) { r.addView(t("🧪 ещё не печатали — сначала маленький образец", 11.5f, 0xFFFFB238, true)); return r; }
        if (ok > 0) r.addView(t("✓ допечатано: " + ok + "   ", 12, 0xFF7CFF4F, true));
        if (bad > 0) r.addView(t("✗ не допечатано: " + bad, 12, 0xFFFF4A4A, true));
        return r;
    }

    private void showKind(int m) {
        screen = 1;
        p.mode = m;
        LinearLayout root = page(Woven.MODES[m], Woven.INFO[m]);
        root.addView(statusLine(m));
        org.json.JSONArray hh = ArtLog.hist(prefs, m);
        for (int i = hh.length() - 1; i >= Math.max(0, hh.length() - 8); i--) {      // последние печати этим видом
            org.json.JSONObject o = hh.optJSONObject(i); if (o == null) continue;
            boolean ok = o.optBoolean("ok");
            root.addView(t((ok ? "✓ " : "✗ ") + o.optString("n") + "  · " + new java.text.SimpleDateFormat("dd.MM HH:mm", java.util.Locale.ROOT).format(new java.util.Date(o.optLong("t"))),
                    11.5f, ok ? 0xFF7CFF4F : 0xFFFF4A4A, false));
        }
        Thumb big = new Thumb(m);
        root.addView(big, new LinearLayout.LayoutParams(-1, px(200)));
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        ScrollView sv = new ScrollView(this); sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));
        box.addView(head("Создать"));
        GridLayout src = new GridLayout(this); src.setColumnCount(2);
        addBtn(src, m == 11 ? "🖼 Рисунок с фото" : "📷 По фото (силуэт)", 2, () -> pickPhoto());
        addBtn(src, "📦 По модели (STL / 3MF)", 2, this::pickModel);
        box.addView(src);
        box.addView(t(m == 11 ? "Рисунок: тёмное на фото станет выпуклым. Лучше контрастная картинка." :
                "Фото: ваза сбоку на однотонном фоне — приложение снимет силуэт. Модель: форма, пояса цветов и выпуклый узор берутся из файла; слишком пологие места приложение подправит для печати.", 12, DIM, false));
        java.util.List<String[]> hist = history();
        if (!hist.isEmpty()) {
            box.addView(head("Уже печатал"));
            GridLayout hg = new GridLayout(this); hg.setColumnCount(2);
            for (String[] e : hist) addBtn(hg, e[0], 2, () -> { loadHist(e[1]); showEditor(); });
            box.addView(hg);
        }
        box.addView(head("Готовые формы"));
        GridLayout g = new GridLayout(this); g.setColumnCount(3);
        for (int i = 0; i < Woven.SHAPES.length; i++) {
            if (i == 8 || i == 9 || i == 13) continue;   // 9 — плафон: не годится
            final int sh = i;
            addBtn(g, Woven.SHAPES[i], 3, () -> {
                p.shape = sh; p.grid = null; p.bandTop = null; p.bandSlot = null; p.gs = 1;
                if (Woven.ASPECT[sh] > 0) p.height = Math.max(20, Math.min(240, Math.round(p.diameter * Woven.ASPECT[sh])));
                if (m == 11 && p.pic == null) p.pic = demoPic();
                showEditor();
            });
        }
        box.addView(g);
        setContentView(root);
        makeThumbs();
    }

    private void addBtn(GridLayout g, String s, int colsN, Runnable r) {
        Button b = new Button(this); b.setText(s); b.setAllCaps(false); b.setTextSize(12.5f); b.setTextColor(TXT);
        GradientDrawable d = new HudFrame(); d.setColor(CARD); d.setCornerRadius(px(10)); d.setStroke(px(1), ACC); b.setBackground(d);
        b.setOnClickListener(v -> r.run());
        GridLayout.LayoutParams lp = new GridLayout.LayoutParams();
        lp.width = (getResources().getDisplayMetrics().widthPixels - px(40)) / colsN - px(6); lp.setMargins(px(3), px(3), px(3), px(3));
        g.addView(b, lp);
    }

    @Override public void onBackPressed() {
        if (screen == 2) showKind(p.mode);
        else if (screen == 1) showKinds();
        else super.onBackPressed();
    }

    // ------------------------------------------------------------------ история («уже печатал»)
    private java.util.List<String[]> history() {
        java.util.List<String[]> l = new java.util.ArrayList<>();
        try {
            org.json.JSONArray a = new org.json.JSONArray(prefs.getString("wvHist", "[]"));
            for (int i = a.length() - 1; i >= 0; i--) { JSONObject o = a.getJSONObject(i); l.add(new String[]{o.optString("name"), o.toString()}); }
        } catch (Exception ignored) { }
        return l;
    }

    private void addHistory() {
        try {
            JSONObject o = new JSONObject();
            String sh = p.grid != null ? "модель" : Woven.SHAPES[p.shape];
            o.put("name", sh + " " + (int) p.height + "×" + (int) p.diameter + " · " + Woven.MODES[p.mode].replaceAll("^\\S+ ", ""));
            o.put("mode", p.mode); o.put("shape", p.shape); o.put("h", p.height); o.put("d", p.diameter); o.put("k", p.k); o.put("slot", p.slot); o.put("gs", p.gs);
            if (p.custom != null) o.put("custom", java.util.Arrays.toString(p.custom).replaceAll("[\\[\\] ]", ""));
            if (gridFile != null) o.put("grid", gridFile);
            org.json.JSONArray a = new org.json.JSONArray(prefs.getString("wvHist", "[]")), b = new org.json.JSONArray();
            for (int i = Math.max(0, a.length() - 11); i < a.length(); i++) if (!a.getJSONObject(i).optString("name").equals(o.getString("name"))) b.put(a.get(i));
            b.put(o);
            prefs.edit().putString("wvHist", b.toString()).apply();
        } catch (Exception ignored) { }
    }

    private String gridFile;

    private void loadHist(String js) {
        try {
            JSONObject o = new JSONObject(js);
            p.mode = o.getInt("mode"); p.shape = o.getInt("shape"); p.height = o.getDouble("h"); p.diameter = o.getDouble("d"); p.k = o.optDouble("k", 0);
            p.slot = o.optInt("slot", 0); p.gs = o.optDouble("gs", 1);
            p.custom = null; p.grid = null; p.bandTop = null; p.bandSlot = null; gridFile = null;
            if (o.has("custom")) { String[] a = o.getString("custom").split(","); p.custom = new double[a.length]; for (int i = 0; i < a.length; i++) p.custom[i] = Double.parseDouble(a[i]); }
            if (o.has("grid")) loadGrid(o.getString("grid"));
            if (p.mode == 11 && p.pic == null) p.pic = demoPic();
        } catch (Exception ignored) { }
    }

    private void saveGrid(Object[] g) {
        try {
            File f = new File(getFilesDir(), "art_model_" + System.currentTimeMillis() + ".bin");
            try (java.io.ObjectOutputStream o = new java.io.ObjectOutputStream(new java.io.FileOutputStream(f))) { o.writeObject(g[0]); o.writeObject(g[1]); o.writeObject(g[2]); }
            gridFile = f.getPath();
        } catch (Exception ignored) { }
    }

    private void loadGrid(String path) {
        try (java.io.ObjectInputStream o = new java.io.ObjectInputStream(new java.io.FileInputStream(path))) {
            p.grid = (float[][]) o.readObject(); p.bandTop = (double[]) o.readObject(); p.bandSlot = (int[]) o.readObject(); p.shape = 13; gridFile = path;
        } catch (Exception ignored) { p.grid = null; }
    }

    // ------------------------------------------------------------------ экран 3: редактор
    private void showEditor() {
        screen = 2;
        LinearLayout root = page(Woven.MODES[p.mode], null);
        preview = new Preview();
        root.addView(preview, new LinearLayout.LayoutParams(-1, px(320)));
        root.addView(t("Пальцем — повернуть, двумя пальцами — размер, двойной тап — вид спереди.", 11.5f, DIM, false));
        info = t("Считаю…", 13, TXT, false);
        info.setPadding(0, px(6), 0, px(6));
        root.addView(info);

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        ScrollView sv = new ScrollView(this);
        sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));

        box.addView(head("Техника"));
        box.addView(chips(hide(Woven.MODES, 4), 2, () -> p.mode, v -> { p.mode = v; if (v == 11 && p.pic == null) p.pic = demoPic(); if (colorRefresh != null) colorRefresh.run(); }));
        if (p.grid == null) {
            box.addView(head("Форма"));
            box.addView(chips(hide(Woven.SHAPES, 9), 3, () -> p.shape, v -> {
                if (v == 13) { pickModel(); return; }
                p.shape = v;
                if (v == 8) { pickPhoto(); return; }
                if (Woven.ASPECT[v] > 0) setHeight(p.diameter * Woven.ASPECT[v]);       // пропорции как у образца
            }));
            LinearLayout hs = slider("Высота", 20, 240, (int) p.height, " мм", v -> p.height = v);
            hBar = (SeekBar) hs.getChildAt(1);
            box.addView(hs);
            LinearLayout ds = slider("Диаметр", 20, 240, (int) p.diameter, " мм", v -> p.diameter = v);
            dBar = (SeekBar) ds.getChildAt(1);
            box.addView(ds);
        } else {
            box.addView(head("Своя модель"));
            box.addView(t("Форма, пояса цветов и выпуклый узор — из файла. Лучше всего печатается «🧵 Тканьё волной»: форма точь-в-точь, на пологих местах витки сами идут чаще. Другие техники берут из модели только силуэт.", 12, DIM, false));
            box.addView(slider("Масштаб", 30, 150, (int) Math.round(p.gs * 100), " %", v -> p.gs = v / 100.0));
            addBtn(newRow(box), "Убрать модель", 1, () -> { p.grid = null; p.bandTop = null; p.bandSlot = null; p.gs = 1; gridFile = null; p.shape = 1; showEditor(); });
        }
        box.addView(slider("Капля / петля (0 — авто по размеру)", 0, 60, p.k <= 0 ? 0 : (int) Math.round((p.k - 0.8) * 100) + 1,
                "", v -> p.k = v == 0 ? 0 : 0.8 + (v - 1) / 100.0, v -> v == 0 ? "авто" : String.format(Locale.ROOT, "×%.2f", 0.8 + (v - 1) / 100.0)));
        box.addView(head("Прочность"));
        box.addView(chips(new String[]{"Обычная", "Прочнее", "Максимум"}, 3, () -> p.strong, v -> p.strong = v));
        box.addView(t("Прочнее — сопло на 4° горячее (PETG 236°), печать на 15 % медленнее, обдув чуть слабее, нить на 5 % толще: витки свариваются крепче, но не текут (по умолчанию).\nМаксимум — плюс гладкая внутренняя стенка за рельефом (звезда, рёбра, ромбы, рисунок): вдвое крепче, но вдвое дольше. Ажурные сетка и капли остаются лёгкими.", 12, DIM, false));
        box.addView(head("Мусор при смене цвета"));
        box.addView(chips(new String[]{"Внутрь изделия", "На край стола"}, 2, () -> p.purgeIn ? 0 : 1, v -> p.purgeIn = v == 0));
        box.addView(t("Внутрь — прочистка сопла над серединой, в пустоте изделия: капли и нитки падают на дно изнутри, снаружи чисто. На край стола — как раньше.", 12, DIM, false));
        box.addView(head("Звезда (обе): по желанию"));
        box.addView(chips(new String[]{"Внутри как есть", "Гладко внутри"}, 2, () -> p.smoothIn ? 1 : 0, v -> p.smoothIn = v == 1));
        box.addView(chips(new String[]{"Без бусин", "Бусины через зубец", "Бусины на каждом"}, 3, () -> p.starBeads, v -> p.starBeads = v));
        box.addView(t("Гладко внутри — сплошная ровная стенка изнутри на каждом витке: внутри чисто, изделие в разы крепче, печать дольше. Бусины — цветом полосы, без лишних смен.", 12, DIM, false));
        box.addView(slider("Не дольше (0 — без ограничения)", 0, 24, maxH, " ч", v -> maxH = v));
        box.addView(head("Цвета"));
        TextView hint = t("", 12, DIM, false); box.addView(hint);
        GridLayout gs = new GridLayout(this); gs.setColumnCount(4);
        Button[] sb = new Button[4];
        TextView order = t("", 13, TXT, false);
        Runnable paint = () -> {
            boolean multi = multi(p.mode);
            hint.setText(multi ? "Нажмите на слот — включить / выключить. Полосы идут снизу вверх по порядку включённых слотов: 1 → 2 → 3 → 4 → снова 1… Первый включённый — дно и основа."
                    : "Этот вид печатается одним цветом — нажмите нужный слот.");
            StringBuilder o = new StringBuilder();
            for (int j = 0; j < 4; j++) {
                boolean act = multi ? on[j] : j == p.slot;
                sb[j].setAlpha(act ? 1f : 0.3f);
                sb[j].setText((act ? "✓ " : "") + (j + 1) + "\n" + p.mats[j] + "\n" + colorName(p.cols[j]));
                if (act) o.append(o.length() == 0 ? "" : " → ").append(colorName(p.cols[j]));
            }
            order.setText((multi ? "Снизу вверх: " : "Цвет: ") + o + (multi ? " → …" : ""));
        };
        for (int i = 0; i < 4; i++) {
            final int k = i;
            sb[i] = new Button(this); sb[i].setAllCaps(false); sb[i].setTextSize(12);
            int c = parse(p.cols[i]);
            GradientDrawable g = new HudFrame(); g.setColor(c); g.setCornerRadius(px(10));
            sb[i].setBackground(g); sb[i].setTextColor(((c >> 16) & 0xFF) + ((c >> 8) & 0xFF) > 300 ? 0xFF202124 : 0xFFFFFFFF);
            sb[i].setOnClickListener(v -> {
                if (multi(p.mode)) { on[k] = !on[k]; if (!(on[0] || on[1] || on[2] || on[3])) on[k] = true; }
                else p.slot = k;
                paint.run(); changed();
            });
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams(); lp.width = px(78); lp.setMargins(px(3), px(3), px(3), px(3));
            gs.addView(sb[i], lp);
        }
        paint.run(); colorRefresh = paint;
        box.addView(gs);
        box.addView(order);
        CheckBox cal = new CheckBox(this);
        cal.setText("Тест-калибровка: 4 пояса снизу вверх — капля/петля ×0.8, ×0.95, ×1.1, ×1.25");
        cal.setTextColor(TXT); cal.setChecked(p.calib);
        cal.setOnCheckedChangeListener((v, c) -> { p.calib = c; changed(); });
        box.addView(cal);
        box.addView(t("Подсказки:\n• Плетение, бисер, тканьё — прочные. Капли столбиками и ажурная сетка — лёгкие, на большом размере хрупкие.\n• Крупное изделие — крупнее капля (авто): прочнее и быстрее.\n• Слишком пологие места (плечи, «экватор») приложение подправляет, чтобы нить не падала, — смотрите предпросмотр.\n• Узоры и полосы меняют головку; рядом с изделием будут капли прочистки — их просто снять.", 12, DIM, false));

        go = new Button(this); go.setAllCaps(false); go.setText("▶ Печатать"); go.setTextSize(16); go.setTextColor(0xFFFFFFFF);
        GradientDrawable gg = new HudFrame(); gg.setColor(ACC); gg.setCornerRadius(px(14)); go.setBackground(gg);
        go.setOnClickListener(v -> {
            if (lastFile == null || last == null) return;
            save(); addHistory();
            setResult(RESULT_OK, new Intent().putExtra(RES_FILE, lastFile.getPath()).putExtra(RES_NAME, lastFile.getName()));
            finish();
        });
        LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-1, px(54)); gl.topMargin = px(8);
        root.addView(go, gl);
        setContentView(root);
        changed();
    }

    private GridLayout newRow(LinearLayout box) { GridLayout g = new GridLayout(this); g.setColumnCount(1); box.addView(g); return g; }

    /** Размер пальцами: оба размера меняются вместе (у своей модели — масштаб). */
    private void scaleBy(double f) {
        if (p.grid != null) { p.gs = Math.max(0.3, Math.min(1.5, p.gs * f)); changed(); return; }
        setHeight(p.height * f);
        p.diameter = Math.max(20, Math.min(240, Math.round(p.diameter * f)));
        if (dBar != null) dBar.setProgress((int) p.diameter - 20);
        changed();
    }

    private SeekBar hBar, dBar;
    private static final int PICK = 1, MODEL = 2;

    private void setHeight(double hgt) {
        int v = (int) Math.max(20, Math.min(240, Math.round(hgt)));
        p.height = v;
        if (hBar != null) hBar.setProgress(v - 20);
    }

    private void pickPhoto() {
        Intent i = new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(Intent.createChooser(i, p.mode == 11 ? "Рисунок" : "Фото вазы"), PICK);
    }

    private void pickModel() {
        Intent i = new Intent(Intent.ACTION_GET_CONTENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(Intent.createChooser(i, "Модель STL / 3MF"), MODEL);
    }

    private void loadModel(android.net.Uri u) {
        Toast("Читаю модель…");
        work.execute(() -> {
            String err = null; Object[] g = null;
            try {
                String name = "model.3mf";
                try (android.database.Cursor c = getContentResolver().query(u, null, null, null, null)) {
                    if (c != null && c.moveToFirst()) { int ix = c.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME); if (ix >= 0) name = c.getString(ix); }
                } catch (Exception ignored) { }
                File f = new File(getCacheDir(), "art_in_" + name.replaceAll("[^\\w.]", "_"));
                try (InputStream in = getContentResolver().openInputStream(u); java.io.FileOutputStream o = new java.io.FileOutputStream(f)) {
                    byte[] buf = new byte[1 << 16]; int n; while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
                }
                java.util.List<MeshIO.Mesh> ms = MeshIO.read(f, name);
                f.delete();
                g = Woven.gridFromMeshes(ms);
                if (g == null) err = "Модель слишком низкая или слишком высокая (нужно 5–600 мм).";
            } catch (Throwable e) { err = "Не получилось прочитать модель: " + e.getMessage(); }
            final Object[] gg = g; final String er = err;
            ui.post(() -> {
                if (er != null) { Toast(er); return; }
                saveGrid(gg);
                p.grid = (float[][]) gg[0]; p.bandTop = (double[]) gg[1]; p.bandSlot = (int[]) gg[2]; p.shape = 13; p.gs = 1;
                double hh = p.grid.length * 0.5;
                if (hh > 230) p.gs = 230 / hh;
                if (p.mode != 5) p.mode = 5;
                showEditor();
            });
        });
    }

    private void Toast(String s) { android.widget.Toast.makeText(this, s, android.widget.Toast.LENGTH_LONG).show(); if (info != null && screen == 2) info.setText(s); }

    @Override protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rc != RESULT_OK || data == null || data.getData() == null) return;
        android.net.Uri u = data.getData();
        if (rq == MODEL) { loadModel(u); return; }
        if (rq != PICK) return;
        final boolean asPic = p.mode == 11;
        Toast(asPic ? "Готовлю рисунок…" : "Снимаю силуэт с фото…");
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
                    if (asPic) {
                        android.graphics.Bitmap sm = android.graphics.Bitmap.createScaledBitmap(bm, 160, Math.max(20, Math.round(160f * h / w)), true);
                        int W = sm.getWidth(), Hh = sm.getHeight(); int[] q = new int[W * Hh]; sm.getPixels(q, 0, W, 0, 0, W, Hh);
                        float mn = 1, mx = 0; float[] lum = new float[q.length];
                        for (int i = 0; i < q.length; i++) { int c = q[i]; lum[i] = (0.3f * ((c >> 16) & 255) + 0.59f * ((c >> 8) & 255) + 0.11f * (c & 255)) / 255f; mn = Math.min(mn, lum[i]); mx = Math.max(mx, lum[i]); }
                        float[][] pic = new float[Hh][W];
                        for (int y = 0; y < Hh; y++) for (int x = 0; x < W; x++) { float v = 1 - (lum[y * W + x] - mn) / Math.max(0.05f, mx - mn); pic[Hh - 1 - y][x] = v > 0.5f ? 1 : v > 0.35f ? 0.5f : 0; }
                        picRes = pic;
                    } else pr = Woven.fromPixels(px, w, h);
                }
            } catch (Throwable ignored) { }
            final double[] f = pr;
            ui.post(() -> {
                if (asPic) {
                    if (picRes == null) { Toast("Не получилось открыть картинку."); return; }
                    p.pic = picRes; picRes = null;
                    if (screen != 2) { if (p.shape == 8 || p.shape == 13) p.shape = 4; showEditor(); } else changed();
                    return;
                }
                if (f == null) { Toast("Не получилось снять силуэт: нужен однотонный фон и ваза целиком в кадре."); return; }
                p.custom = java.util.Arrays.copyOfRange(f, 1, f.length);
                p.shape = 8; p.grid = null; p.bandTop = null; p.bandSlot = null;
                p.height = Math.max(20, Math.min(240, Math.round(p.diameter * f[0])));
                if (screen != 2) showEditor(); else { setHeight(p.height); changed(); }
            });
        });
    }

    private volatile float[][] picRes;

    private void save() {
        prefs.edit().putInt("wvMode", p.mode).putInt("wvShape", p.shape).putInt("wvH", (int) p.height).putInt("wvD", (int) p.diameter)
                .putInt("wvSlot", p.slot).putString("wvOn", (on[0] ? "1" : "0") + (on[1] ? "1" : "0") + (on[2] ? "1" : "0") + (on[3] ? "1" : "0")).putInt("wvStrong", p.strong).putBoolean("wvPurgeIn", p.purgeIn).putInt("wvBeads", p.starBeads).putBoolean("wvSmoothIn", p.smoothIn).putFloat("wvK", (float) p.k).putInt("wvMax", maxH)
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
        if (multi(q.mode)) { for (int i = 0; i < 4; i++) if (on[i]) used.add(i); }
        if (used.isEmpty()) used.add(q.slot);
        q.slot = used.get(0);
        q.slots = new int[used.size()];
        for (int i = 0; i < q.slots.length; i++) q.slots[i] = used.get(i);
        q.mat = q.mats[q.slot]; q.color = q.cols[q.slot];
        final int mh = maxH;
        work.execute(() -> {
            String err = null; Woven.Result r = null;
            File f = new File(getCacheDir(), "art_" + new String[]{"pletenie", "biser", "kapli", "uzor", "tkanyo", "tkanyo_volna", "zvezda", "setka", "rebra", "romby", "utolscheniya", "risunok", "zvezda_plosk", "petli", "vyazka", "mini_biser", "rotang"}[Math.min(q.mode, 16)] + ".gcode");
            try {
                if (q.shape == 8 && q.custom == null) err = "Выберите фото вазы (форма «📷 По фото»).";
                else if ((q.mode == 3 || q.mode == 4) && q.slots.length < 2) err = "Для узора нужны хотя бы 2 заправленных слота.";
                else if (q.shape == 13 && q.grid == null) err = "Выберите модель (STL / 3MF).";
                else r = q.grid != null ? Woven.make(pack, q, f) : Woven.makeFit(pack, q, f, mh);
            } catch (Throwable e) { err = "Не получилось: " + e.getMessage(); }
            final Woven.Result rr = r; final String er = err;
            ui.post(() -> {
                if (my != gen) return;
                if (er != null) { info.setText(er); return; }
                last = rr; lastFile = f;
                preview.set(rr, q);
                StringBuilder s = new StringBuilder();
                s.append(String.format(Locale.ROOT, "%d×%d мм · %s · %.0f г", (int) Math.round(q.height), (int) Math.round(q.diameter), hm(rr.seconds), rr.grams));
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
        b.strong = a.strong; b.purgeIn = a.purgeIn; b.starBeads = a.starBeads; b.smoothIn = a.smoothIn; b.band = a.shape == 14 ? 3.0 : 4.0; b.grid = a.grid; b.bandTop = a.bandTop; b.bandSlot = a.bandSlot; b.gs = a.gs; b.pic = a.pic;
        return b;
    }

    private static String hm(int sec) { return sec >= 3600 ? (sec / 3600) + " ч " + (sec % 3600 / 60) + " мин" : (sec / 60) + " мин"; }

    // ------------------------------------------------------------------ UI-кусочки
    private int px(float v) { return Math.round(v * dp); }
    /** Название цвета по-русски — чтобы было понятно, какой слот какой. */
    static String colorName(String hex) {
        int c = parse(hex); float[] hsv = new float[3]; Color.colorToHSV(c, hsv);
        float hh = hsv[0], sa = hsv[1], v = hsv[2];
        if (v < 0.18f) return "чёрный";
        if (sa < 0.15f) return v > 0.85f ? "белый" : "серый";
        if (hh < 15 || hh >= 340) return "красный";
        if (hh < 40) return v < 0.6f ? "коричневый" : "оранжевый";
        if (hh < 70) return "жёлтый";
        if (hh < 165) return "зелёный";
        if (hh < 200) return "бирюзовый";
        if (hh < 255) return "синий";
        if (hh < 300) return "фиолетовый";
        return "розовый";
    }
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

    private static String[] hide(String[] a, int i) { String[] b = a.clone(); b[i] = null; return b; }
    private GridLayout chips(String[] names, int colsN, IntGet get, IntSet set) {
        GridLayout g = new GridLayout(this); g.setColumnCount(colsN);
        Button[] bs = new Button[names.length];
        Runnable upd = () -> { for (int i = 0; i < bs.length; i++) { bs[i].setAlpha(i == get.get() ? 1f : 0.45f); } };
        for (int i = 0; i < names.length; i++) {
            final int k = i;
            bs[i] = new Button(this); bs[i].setText(names[i] == null ? "" : names[i]); bs[i].setAllCaps(false); bs[i].setTextSize(12); bs[i].setTextColor(TXT);
            GradientDrawable d = new HudFrame(); d.setColor(CARD); d.setCornerRadius(px(10)); d.setStroke(px(1), ACC); bs[i].setBackground(d);
            bs[i].setOnClickListener(v -> { set.set(k); upd.run(); changed(); });
            if (names[i] == null) continue;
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

    /** Объёмный вид результата из точек пути сопла в цветах слотов. bmp — своя картинка у каждого окна: общая давала всем значкам одну и ту же модель. */
    private void draw3d(Canvas c, Woven.Result r, String[] cols, float yaw, float pitch, float w, float h, Paint pt, float dotScale, android.graphics.Bitmap[] surfBmp) {
        c.drawColor(0xFF060E1A);
        if (r == null) return;
        boolean small = dotScale > 1.2f;                                   // значок — грубее, редактор — подробно
        if (r.surf == null) r.surf = new WovenSurf[2];
        WovenSurf[] ss = (WovenSurf[]) r.surf;
        int si = small ? 0 : 1;
        if (ss[si] == null) ss[si] = small ? WovenSurf.of(r, 150, 170) : WovenSurf.of(r, 420, 360);
        int n = ss[si] != null ? ss[si].project(yaw, pitch, w, h, new int[]{parse(cols[0]), parse(cols[1]), parse(cols[2]), parse(cols[3])}) : 0;
        if (n > 0) {
            int bw = Math.max(1, (int) w), bh = Math.max(1, (int) h);         // программный холст: drawVertices с цветами работает на всех версиях
            if (surfBmp[0] == null || surfBmp[0].getWidth() != bw || surfBmp[0].getHeight() != bh)
                surfBmp[0] = android.graphics.Bitmap.createBitmap(bw, bh, android.graphics.Bitmap.Config.ARGB_8888);
            Canvas bc = new Canvas(surfBmp[0]); bc.drawColor(0xFF060E1A);
            Paint vp = new Paint(); vp.setAntiAlias(false);
            bc.drawVertices(Canvas.VertexMode.TRIANGLES, n * 2, ss[si].verts(), 0, null, 0, ss[si].colors(), 0, null, 0, 0, vp);
            c.drawBitmap(surfBmp[0], 0, 0, null);
            return;
        }
        if (r.p3N == 0) return;
        float minZ = 1e9f, maxZ = -1e9f, maxR = 1;
        for (int i = 0; i < r.p3N; i++) { float z = r.p3[i * 4 + 2]; minZ = Math.min(minZ, z); maxZ = Math.max(maxZ, z); maxR = Math.max(maxR, Math.abs(r.p3[i * 4] - 128)); maxR = Math.max(maxR, Math.abs(r.p3[i * 4 + 1] - 128)); }
        float cy0 = (minZ + maxZ) / 2, cyaw = (float) Math.cos(yaw), syaw = (float) Math.sin(yaw), cp = (float) Math.cos(pitch), spt = (float) Math.sin(pitch);
        float ext = Math.max(2 * maxR, (maxZ - minZ) * cp + 2 * maxR * Math.abs(spt));
        float s = Math.min(w, h) * 0.9f / Math.max(1, ext);
        s = Math.min((w * 0.92f) / (2 * maxR), (h * 0.92f) / Math.max(1, (maxZ - minZ) * cp + 2 * maxR * Math.abs(spt)));
        int[] col = new int[4];
        for (int i = 0; i < 4; i++) col[i] = parse(cols[i]);
        double area = 2 * Math.PI * maxR * (maxZ - minZ) + Math.PI * maxR * maxR;   // стенка + дно: точки рисуем так, чтобы смыкались без щелей
        float rad = (float) Math.max(1f, s * Math.max(0.45, 0.62 * Math.sqrt(area / Math.max(1, r.p3N))) * dotScale);
        for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < r.p3N; i++) {
                float x = r.p3[i * 4] - 128, y = r.p3[i * 4 + 1] - 128, z = r.p3[i * 4 + 2] - cy0;
                float X = x * cyaw - y * syaw, D = x * syaw + y * cyaw;               // D > 0 — дальняя сторона
                if ((pass == 0) != (D > 0)) continue;
                float Y = -z * cp + D * spt;
                int sl = (int) r.p3[i * 4 + 3]; boolean bead = sl >= 10; sl %= 10;
                int cc = col[Math.max(0, Math.min(3, sl))];
                int j = i + 1 < r.p3N ? i + 1 : i - 1;                                // нормаль нити: поперёк направления дорожки, наружу
                float tx = r.p3[j * 4] - r.p3[i * 4], ty = r.p3[j * 4 + 1] - r.p3[i * 4 + 1];
                float nx = ty, ny = -tx; if (nx * x + ny * y < 0) { nx = -nx; ny = -ny; }
                float nl = (float) Math.hypot(nx, ny); if (nl < 1e-4f) { nx = x; ny = y; nl = (float) Math.hypot(x, y) + 1e-4f; }
                nx /= nl; ny /= nl;
                float nxc = nx * cyaw - ny * syaw, ndc = nx * syaw + ny * cyaw;     // в координатах экрана
                float lam = Math.max(0, -0.45f * nxc - 0.8f * ndc);
                float k = 0.3f + 0.85f * lam;
                if (pass == 0) k *= 0.55f;
                pt.setColor(0xFF000000 | ((int) (((cc >> 16) & 255) * k) << 16) | ((int) (((cc >> 8) & 255) * k) << 8) | (int) ((cc & 255) * k));
                c.drawCircle(w / 2 + X * s, h / 2 + Y * s, bead ? rad * 2.4f : rad, pt);
            }
    }

    /** Карточка вида печати: маленький объёмный образец, медленно вращается. */
    private final class Thumb extends View {
        private final int m; private final Paint pt = new Paint(); private final android.graphics.Bitmap[] bmp = new android.graphics.Bitmap[1];
        Thumb(int m) { super(ArtActivity.this); this.m = m; }
        @Override protected void onDraw(Canvas c) {
            Woven.Result r = thumbs[m];
            if (r == null) { c.drawColor(0xFF060E1A); pt.setColor(DIM); pt.setTextSize(px(11)); c.drawText("…", getWidth() / 2f, getHeight() / 2f, pt); return; }
            draw3d(c, r, p.cols, (float) ((System.currentTimeMillis() % 20000) / 20000.0 * 2 * Math.PI), 0.35f, getWidth(), getHeight(), pt, 1.4f, bmp);
            if (screen < 2) postInvalidateDelayed(200);
        }
    }

    /** Предпросмотр в редакторе: пальцем крутить, щипком менять размер, двойной тап — спереди. */
    private final class Preview extends View {
        private Woven.Result r; private Woven.Params q;
        private final Paint pt = new Paint(); private final android.graphics.Bitmap[] bmp = new android.graphics.Bitmap[1];
        private float yaw = 0.0f, pitch = 0.3f, lx, ly; private double pinch0 = 0, scaleAcc = 1;
        private long lastTap;
        Preview() { super(ArtActivity.this); }
        void set(Woven.Result r, Woven.Params q) { this.r = r; this.q = q; invalidate(); }

        @Override public boolean onTouchEvent(android.view.MotionEvent e) {
            getParent().requestDisallowInterceptTouchEvent(true);
            switch (e.getActionMasked()) {
                case android.view.MotionEvent.ACTION_DOWN:
                    lx = e.getX(); ly = e.getY();
                    if (System.currentTimeMillis() - lastTap < 300) { yaw = 0; pitch = 0.3f; invalidate(); }
                    lastTap = System.currentTimeMillis();
                    return true;
                case android.view.MotionEvent.ACTION_POINTER_DOWN:
                    if (e.getPointerCount() == 2) { pinch0 = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1)); scaleAcc = 1; }
                    return true;
                case android.view.MotionEvent.ACTION_MOVE:
                    if (e.getPointerCount() >= 2 && pinch0 > 0) {
                        double d = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        scaleAcc = d / pinch0;
                        info.setText(String.format(Locale.ROOT, "Размер ×%.2f — отпустите, пересчитаю", scaleAcc));
                    } else {
                        yaw += (e.getX() - lx) / getWidth() * 3.5f;
                        pitch = Math.max(-0.2f, Math.min(1.3f, pitch + (e.getY() - ly) / getHeight() * 2f));
                        lx = e.getX(); ly = e.getY();
                        invalidate();
                    }
                    return true;
                case android.view.MotionEvent.ACTION_POINTER_UP:
                    if (pinch0 > 0 && Math.abs(scaleAcc - 1) > 0.03) scaleBy(scaleAcc);
                    pinch0 = 0; scaleAcc = 1;
                    lx = e.getX(e.getActionIndex() == 0 ? 1 : 0); ly = e.getY(e.getActionIndex() == 0 ? 1 : 0);
                    return true;
            }
            return true;
        }

        @Override protected void onDraw(Canvas c) {
            if (q == null) { c.drawColor(0xFF060E1A); return; }
            draw3d(c, r, q.cols, yaw, pitch, getWidth(), getHeight(), pt, 1f, bmp);
        }
    }
}
