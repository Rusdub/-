package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Нарезка на телефоне: модели STL/3MF на столе 256×256 (двигать пальцем, двумя пальцами — размер и поворот),
 * копии, раскладка, головка (цвет) для каждой детали, настройки печати — и движок CuraEngine прямо в телефоне.
 * Готовый .gcode возвращается на главный экран, там обычное окно «Печатать».
 */
public class SliceActivity extends Activity {
    static final String EXTRA_FILE = "sliceFile", EXTRA_NAME = "sliceName", EXTRA_MATS = "sliceMats", EXTRA_COLORS = "sliceColors";
    static final String RES_FILE = "slicedFile", RES_NAME = "slicedName";
    static final double BED = 256, MAX_H = 250;
    private static final int ADD = 1;

    static final String[] LAYERS = {"0.12", "0.16", "0.2", "0.28"};
    static final String[] LAYER_NAMES = {"0.12 детально", "0.16 тонко", "0.2 обычно", "0.28 быстро"};
    static final int[] INFILL = {0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100};
    static final String[] PATTERNS = {"grid", "gyroid", "lines", "triangles", "cubic", "zigzag"};
    static final String[] PATTERN_NAMES = {"сетка", "гироид", "линии", "треугольники", "кубы", "зигзаг"};
    static final String[] SUPPORTS = {"none", "tree", "normal"}, SUPPORT_NAMES = {"нет", "деревом", "обычные"};
    static final String[] ADHESIONS = {"skirt", "brim", "none"}, ADHESION_NAMES = {"юбка", "кайма", "ничего"};
    static final String[] MATS = {"PETG", "PLA", "ABS", "ASA", "TPU"};

    /** Деталь на столе: одна или несколько частей (из 3MF), двигаются вместе, у каждой части своя головка. */
    static final class Item {
        String name;
        List<MeshIO.Mesh> parts = new ArrayList<>();
        int[] ext;
        double[] pre = MeshIO.ident();               // повороты «на бок»
        double x = BED / 2, y = BED / 2, rot, scale = 1;
        float[][] hull;                              // контур каждой части сверху, мм от центра детали (до масштаба)
        double cx, cy, zmin, w, d, h;                // габариты после pre, до масштаба

        Item copy() {
            Item c = new Item();
            c.name = name; c.parts = parts; c.ext = ext.clone(); c.pre = pre.clone();
            c.x = x; c.y = y; c.rot = rot; c.scale = scale; c.hull = hull; c.cx = cx; c.cy = cy; c.zmin = zmin; c.w = w; c.d = d; c.h = h;
            return c;
        }

        /** Матрица части на столе: сдвиг · поворот · масштаб · к центру · pre. */
        double[] matrix() {
            double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
            double[] center = {1, 0, 0, -cx, 0, 1, 0, -cy, 0, 0, 1, -zmin};
            double[] sc = {scale, 0, 0, 0, 0, scale, 0, 0, 0, 0, scale, 0};
            double[] place = {c, -s, 0, x, s, c, 0, y, 0, 0, 1, 0};
            return MeshIO.mul(place, MeshIO.mul(sc, MeshIO.mul(center, pre)));
        }

        /** Габарит сверху на столе: minX, minY, maxX, maxY. */
        double[] box() {
            double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
            double[] b = {1e9, 1e9, -1e9, -1e9};
            for (float[] hl : hull) for (int i = 0; i < hl.length; i += 2) {
                double px = hl[i] * scale, py = hl[i + 1] * scale;
                double X = x + px * c - py * s, Y = y + px * s + py * c;
                b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y);
            }
            return b;
        }

        /** Пересчитать контур и габариты после поворота «на бок» (тяжёлая часть — в фоне). */
        void measure() {
            double[] mn = {1e18, 1e18, 1e18}, mx = {-1e18, -1e18, -1e18};
            List<float[]> pts = new ArrayList<>();
            for (MeshIO.Mesh m : parts) {
                float[] v = m.v;
                int n = v.length / 3, step = Math.max(1, n / 60000);
                float[] p = new float[(n / step + 1) * 2];
                int k = 0;
                for (int i = 0; i < n; i++) {
                    double X = pre[0] * v[i * 3] + pre[1] * v[i * 3 + 1] + pre[2] * v[i * 3 + 2] + pre[3];
                    double Y = pre[4] * v[i * 3] + pre[5] * v[i * 3 + 1] + pre[6] * v[i * 3 + 2] + pre[7];
                    double Z = pre[8] * v[i * 3] + pre[9] * v[i * 3 + 1] + pre[10] * v[i * 3 + 2] + pre[11];
                    mn[0] = Math.min(mn[0], X); mn[1] = Math.min(mn[1], Y); mn[2] = Math.min(mn[2], Z);
                    mx[0] = Math.max(mx[0], X); mx[1] = Math.max(mx[1], Y); mx[2] = Math.max(mx[2], Z);
                    if (i % step == 0 && k + 2 <= p.length) { p[k++] = (float) X; p[k++] = (float) Y; }
                }
                pts.add(Arrays.copyOf(p, k));
            }
            cx = (mn[0] + mx[0]) / 2; cy = (mn[1] + mx[1]) / 2; zmin = mn[2];
            w = mx[0] - mn[0]; d = mx[1] - mn[1]; h = mx[2] - mn[2];
            hull = new float[pts.size()][];
            for (int i = 0; i < pts.size(); i++) hull[i] = convexHull(pts.get(i), (float) cx, (float) cy);
        }
    }

    /** Выпуклая оболочка (монотонная цепь), точки сдвигаются к центру. */
    static float[] convexHull(float[] p, float ox, float oy) {
        int n = p.length / 2;
        if (n < 3) return new float[0];
        Integer[] idx = new Integer[n];
        for (int i = 0; i < n; i++) idx[i] = i;
        Arrays.sort(idx, (a, b) -> p[a * 2] != p[b * 2] ? Float.compare(p[a * 2], p[b * 2]) : Float.compare(p[a * 2 + 1], p[b * 2 + 1]));
        int[] h = new int[2 * n];
        int k = 0;
        for (int t = 0; t < 2; t++) {
            int start = k;
            for (int j = 0; j < n; j++) {
                int i = idx[t == 0 ? j : n - 1 - j];
                while (k >= start + 2 && cross(p, h[k - 2], h[k - 1], i) <= 0) k--;
                h[k++] = i;
            }
            k--;
        }
        float[] r = new float[k * 2];
        for (int i = 0; i < k; i++) { r[i * 2] = p[h[i] * 2] - ox; r[i * 2 + 1] = p[h[i] * 2 + 1] - oy; }
        return r;
    }

    private static double cross(float[] p, int o, int a, int b) {
        return (double) (p[a * 2] - p[o * 2]) * (p[b * 2 + 1] - p[o * 2 + 1]) - (double) (p[a * 2 + 1] - p[o * 2 + 1]) * (p[b * 2] - p[o * 2]);
    }

    private Theme T;
    private float dp;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private SharedPreferences prefs;
    private final List<Item> items = new ArrayList<>();
    private Item sel;
    private BedView bed;
    private TextView info, settingsLine;
    private LinearLayout selPanel;
    private final SliceJob.Options opt = new SliceJob.Options();
    private final String[] slotColor = {"#3E7CB1", "#E0E0E0", "#C0392B", "#2E2E2E"};
    private final boolean[] slotHas = new boolean[4];
    private JSONObject pack;
    private int fileNo;

    private int px(float v) { return Math.round(v * dp); }

    private GradientDrawable shape(int c, float r) { GradientDrawable g = new GradientDrawable(); g.setColor(c); g.setCornerRadius(px(r)); return g; }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private Button btn(String s, int color, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextSize(13.5f); b.setTextColor(T.on(color));
        b.setBackground(shape(color, 14)); b.setStateListAnimator(null);
        b.setMinHeight(px(44)); b.setMinimumHeight(px(44)); b.setMinWidth(0); b.setMinimumWidth(0); b.setPadding(px(4), 0, px(4), 0);
        b.setOnClickListener(l);
        return b;
    }

    private LinearLayout row(View... vs) {
        LinearLayout r = new LinearLayout(this);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(i == 0 ? 0 : px(6), px(6), 0, 0);
            r.addView(vs[i], p);
        }
        return r;
    }

    static int color(String s, int def) {
        try { return Color.parseColor(s.length() == 9 ? "#" + s.substring(1, 7) : s); } catch (Exception e) { return def; }
    }

    static String matOf(String slotMaterial) {
        String m = slotMaterial == null ? "" : slotMaterial.toUpperCase(Locale.ROOT).trim();
        for (String k : MATS) if (m.startsWith(k)) return k;
        return null;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        T = Theme.current(this);
        prefs = getSharedPreferences("printer", Context.MODE_PRIVATE);
        loadOptions();
        String[] mats = getIntent().getStringArrayExtra(EXTRA_MATS), cols = getIntent().getStringArrayExtra(EXTRA_COLORS);
        for (int i = 0; i < 4; i++) {
            if (mats != null && i < mats.length && matOf(mats[i]) != null) { opt.mats[i] = matOf(mats[i]); slotHas[i] = true; }
            if (cols != null && i < cols.length && cols[i] != null && !cols[i].isEmpty()) slotColor[i] = cols[i].length() == 9 ? cols[i].substring(0, 7) : cols[i];
            opt.colors[i] = slotColor[i];
        }

        getWindow().setStatusBarColor(T.bg);
        getWindow().setNavigationBarColor(T.bg2);
        if (T.light) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{T.bg, T.bg2}));
        root.setFitsSystemWindows(true);
        root.setPadding(px(14), px(8), px(14), px(12));

        TextView title = text("Нарезка", 24, T.fg, true);
        title.setTypeface(T.head());
        root.addView(title);
        info = text("Добавьте модель STL или 3MF", 13, T.dim, false);
        root.addView(info);

        bed = new BedView(this);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, 0, 1);
        bp.setMargins(0, px(8), 0, 0);
        root.addView(bed, bp);

        selPanel = new LinearLayout(this);
        selPanel.setOrientation(LinearLayout.VERTICAL);
        root.addView(selPanel);

        root.addView(row(btn("＋ Модель", T.btn, v -> addModel()), btn("Разложить", T.btn, v -> arrange(true)), btn("⚙ Настройки", T.btn, v -> settings())));
        settingsLine = text("", 12.5f, T.dim, false);
        settingsLine.setPadding(0, px(8), 0, 0);
        settingsLine.setOnClickListener(v -> settings());
        root.addView(settingsLine);
        Button go = btn("✂ Нарезать", T.accent, v -> slice());
        go.setMinHeight(px(52)); go.setMinimumHeight(px(52)); go.setTextSize(16);
        LinearLayout.LayoutParams gp = new LinearLayout.LayoutParams(-1, -2);
        gp.setMargins(0, px(8), 0, 0);
        root.addView(go, gp);
        setContentView(root);
        renderSel();
        renderSettings();

        work.execute(() -> {                                   // пакет профилей (~0,3 МБ) — один раз
            try (InputStream in = getAssets().open("slicer/pack.json")) {
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                JSONObject p = new JSONObject(new String(bo.toByteArray(), StandardCharsets.UTF_8));
                ui.post(() -> pack = p);
            } catch (Throwable e) { ui.post(() -> toast("Нет профилей нарезки: " + e.getMessage())); }
        });
        String f = getIntent().getStringExtra(EXTRA_FILE);
        if (f != null) {                                       // копия: файл главного экрана может замениться
            File src = new File(f), dst = new File(inDir(), "in" + (fileNo++));
            work.execute(() -> {
                try { copy(new java.io.FileInputStream(src), dst); } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); return; }
                ui.post(() -> load(dst, getIntent().getStringExtra(EXTRA_NAME)));
            });
        }
    }

    @Override protected void onDestroy() { super.onDestroy(); work.shutdownNow(); }

    private File inDir() { File d = new File(getCacheDir(), "slice_in"); d.mkdirs(); return d; }

    private static void copy(InputStream in, File dst) throws java.io.IOException {
        try (InputStream i = in; OutputStream os = new FileOutputStream(dst)) {
            if (i == null) throw new java.io.IOException("файл не открывается");
            byte[] b = new byte[65536];
            int n;
            while ((n = i.read(b)) > 0) os.write(b, 0, n);
        }
    }

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    // ------------------------------------------------------------------ модели
    private void addModel() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, ADD);
    }

    @Override
    protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rq != ADD || rc != RESULT_OK || data == null || data.getData() == null) return;
        Uri u = data.getData();
        String name = "модель";
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && c.getString(0) != null) name = c.getString(0);
        } catch (Exception ignored) { }
        final String nm = name;
        File dst = new File(inDir(), "in" + (fileNo++));
        info.setText("Читаю «" + nm + "»…");
        work.execute(() -> {
            try { copy(getContentResolver().openInputStream(u), dst); } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); return; }
            ui.post(() -> load(dst, nm));
        });
    }

    private void load(File f, String name) {
        String nm = name == null ? "модель" : name;
        info.setText("Читаю «" + nm + "»…");
        work.execute(() -> {
            try {
                List<MeshIO.Mesh> ms = MeshIO.read(f, nm);
                if (ms.isEmpty()) throw new java.io.IOException("в файле нет моделей");
                List<Item> got = new ArrayList<>();
                int g = -1;
                Item cur = null;
                for (MeshIO.Mesh m : ms) {                         // части одной детали 3MF — вместе
                    if (cur == null || m.group != g) {
                        cur = new Item();
                        cur.name = m.name.contains(" · ") ? m.name.substring(0, m.name.indexOf(" · ")) : m.name;
                        got.add(cur);
                        g = m.group;
                    }
                    cur.parts.add(m);
                }
                int[] rr = {0};
                for (Item it : got) {
                    it.ext = new int[it.parts.size()];
                    for (int i = 0; i < it.ext.length; i++) it.ext[i] = it.parts.size() > 1 ? i % 4 : firstSlot();
                    it.measure();
                    rr[0] += it.parts.size();
                }
                boolean is3mf = nm.toLowerCase(Locale.ROOT).endsWith(".3mf");
                ui.post(() -> {
                    boolean keepPos = is3mf;                    // в проекте 3MF детали уже расставлены
                    for (Item it : got) {
                        if (keepPos) {
                            double[] m0 = null;
                            for (MeshIO.Mesh m : it.parts) { float[] bb = m.bounds(); m0 = m0 == null ? new double[]{bb[0], bb[1], bb[3], bb[4]}
                                    : new double[]{Math.min(m0[0], bb[0]), Math.min(m0[1], bb[1]), Math.max(m0[2], bb[3]), Math.max(m0[3], bb[4])}; }
                            it.x = (m0[0] + m0[2]) / 2; it.y = (m0[1] + m0[3]) / 2;
                        }
                        items.add(it);
                        if (!keepPos || !fits(it)) place(it);
                        if (it.w > BED * 1.5 || it.d > BED * 1.5) { it.scale = Math.min(1, (BED - 20) / Math.max(it.w, it.d)); place(it); }
                    }
                    sel = got.get(got.size() - 1);
                    info.setText("«" + nm + "»: деталей " + got.size() + (rr[0] > got.size() ? ", частей " + rr[0] : "") + ". Двигайте пальцем, двумя — размер и поворот.");
                    changed();
                });
            } catch (Throwable e) {
                ui.post(() -> { info.setText("Не получилось: " + e.getMessage()); toast("Это не модель STL/3MF: " + e.getMessage()); });
            }
        });
    }

    private int firstSlot() {
        for (int i = 0; i < 4; i++) if (slotHas[i]) return i;
        return 0;
    }

    boolean fits(Item it) {
        double[] b = it.box();
        boolean purge = b[2] > 206 && b[1] < 14;               // линия прочистки сопла в правом переднем углу
        return b[0] >= 2 && b[1] >= 2 && b[2] <= BED - 2 && b[3] <= BED - 2 && it.h * it.scale <= MAX_H && !purge;
    }

    private boolean overlaps(double[] a, double[] b, double gap) {
        return a[0] < b[2] + gap && b[0] < a[2] + gap && a[1] < b[3] + gap && b[1] < a[3] + gap;
    }

    /** Найти свободное место для детали (по сетке, от центра наружу). */
    private void place(Item it) {
        double best = 1e18, bx = BED / 2, by = BED / 2;
        for (double y = 10; y <= BED - 10; y += 4) for (double x = 10; x <= BED - 10; x += 4) {
            it.x = x; it.y = y;
            if (!fits(it)) continue;
            double[] a = it.box();
            boolean free = true;
            for (Item o : items) if (o != it && overlaps(a, o.box(), 5)) { free = false; break; }
            if (!free) continue;
            double dd = Math.hypot(x - BED / 2, y - BED / 2);
            if (dd < best) { best = dd; bx = x; by = y; }
        }
        it.x = bx; it.y = by;
    }

    /** Раскладка «полками» по габаритам сверху, всё вместе — по центру стола. */
    private void arrange(boolean tell) {
        if (items.isEmpty()) return;
        List<Item> l = new ArrayList<>(items);
        l.sort((a, b) -> Double.compare(b.box()[3] - b.box()[1], a.box()[3] - a.box()[1]));
        double gap = 6, x = 4, y = 18, rowH = 0, maxX = 0;
        boolean ok = true;
        double[][] at = new double[l.size()][];
        for (int i = 0; i < l.size(); i++) {
            double[] b = l.get(i).box();
            double w = b[2] - b[0], d = b[3] - b[1];
            if (x + w > BED - 4 && x > 4) { x = 4; y += rowH + gap; rowH = 0; }
            if (y + d > BED - 4 || w > BED - 8) ok = false;
            at[i] = new double[]{x + w / 2, y + d / 2, w, d};
            x += w + gap; rowH = Math.max(rowH, d); maxX = Math.max(maxX, x - gap);
        }
        double maxY = y + rowH;
        double sx = (BED - maxX - 4) / 2, sy = Math.max(0, (BED - maxY - 4) / 2 - 7);
        for (int i = 0; i < l.size(); i++) {
            Item it = l.get(i);
            double[] b = it.box();
            double ox = it.x - (b[0] + b[2]) / 2, oy = it.y - (b[1] + b[3]) / 2;   // центр вращения ≠ центр габарита
            it.x = at[i][0] + sx + ox; it.y = at[i][1] + sy + oy;
        }
        if (tell && !ok) toast("Всё на один стол не помещается — уменьшите или уберите детали");
        changed();
    }

    void changed() {
        bed.invalidate();
        renderSel();
    }

    private void renderSel() {
        selPanel.removeAllViews();
        if (sel == null || !items.contains(sel)) {
            sel = null;
            if (!items.isEmpty()) selPanel.addView(text("Нажмите на деталь, чтобы выбрать её", 13, T.dim, false));
            return;
        }
        Item it = sel;
        String size = String.format(Locale.ROOT, "%.0f × %.0f × %.0f мм · %.0f %%", it.w * it.scale, it.d * it.scale, it.h * it.scale, it.scale * 100);
        TextView t = text(it.name + "  ·  " + size + (fits(it) ? "" : "  · ⚠ не на столе"), 13.5f, fits(it) ? T.fg : T.danger, true);
        t.setPadding(0, px(6), 0, 0);
        selPanel.addView(t);
        for (int pi = 0; pi < it.parts.size(); pi++) {
            final int part = pi;
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            String pn = it.parts.size() > 1 ? it.parts.get(pi).name.replace(it.name + " · ", "") : "Головка";
            TextView lbl = text(pn, 12.5f, T.dim, false);
            lbl.setMaxWidth(px(130));
            lbl.setSingleLine(true);
            r.addView(lbl, new LinearLayout.LayoutParams(0, -2, 1));
            for (int e = 0; e < 4; e++) {
                final int ex = e;
                TextView c = text(String.valueOf(e + 1) + " " + opt.mats[e], 12, it.ext[pi] == e ? T.on(T.accent) : T.fg, true);
                c.setGravity(Gravity.CENTER);
                c.setPadding(px(8), px(6), px(8), px(6));
                GradientDrawable g = shape(it.ext[pi] == e ? T.accent : T.seg, 10);
                g.setStroke(px(3), color(slotColor[e], Color.GRAY));
                c.setBackground(g);
                c.setOnClickListener(v -> { it.ext[part] = ex; changed(); });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
                lp.setMargins(px(4), px(4), 0, 0);
                r.addView(c, lp);
            }
            selPanel.addView(r);
        }
        selPanel.addView(row(btn("↻ 90°", T.btn, v -> { it.rot = (it.rot + 90) % 360; keepOn(it); }),
                btn("⤵ На бок", T.btn, v -> layDown(it)),
                btn("Размер…", T.btn, v -> sizeDialog(it))));
        selPanel.addView(row(btn("Копия", T.btn, v -> { Item c = it.copy(); items.add(c); place(c); sel = c; if (!fits(c)) toast("Копия не влезает — разложите или уменьшите"); changed(); }),
                btn("По центру", T.btn, v -> { it.x = BED / 2; it.y = BED / 2; changed(); }),
                btn("Удалить", T.danger, v -> { items.remove(it); sel = null; changed(); })));
    }

    private void keepOn(Item it) {
        if (!fits(it)) {
            double[] b = it.box();
            if (b[0] < 2) it.x += 2 - b[0];
            if (b[2] > BED - 2) it.x -= b[2] - (BED - 2);
            if (b[1] < 2) it.y += 2 - b[1];
            if (b[3] > BED - 2) it.y -= b[3] - (BED - 2);
        }
        changed();
    }

    /** Повернуть на 90° вокруг оси X (следующее нажатие — следующая грань). */
    private void layDown(Item it) {
        double[] rx = {1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0};
        it.pre = MeshIO.mul(rx, it.pre);
        info.setText("Поворачиваю…");
        work.execute(() -> { it.measure(); ui.post(() -> { info.setText(it.name + ": повёрнута на бок"); keepOn(it); }); });
    }

    private void sizeDialog(Item it) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(String.format(Locale.ROOT, "Сейчас %.0f %%: %.1f × %.1f × %.1f мм", it.scale * 100, it.w * it.scale, it.d * it.scale, it.h * it.scale), 14, 0xFF3C4043, false));
        EditText pct = new EditText(this);
        pct.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        pct.setHint("размер в %, например 150");
        l.addView(pct);
        EditText hh = new EditText(this);
        hh.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        hh.setHint("или высота в мм");
        l.addView(hh);
        LinearLayout q = new LinearLayout(this);
        for (int v : new int[]{50, 75, 100, 150, 200}) {
            Button b = new Button(this);
            b.setText(v + "%"); b.setAllCaps(false);
            b.setOnClickListener(x -> { pct.setText(String.valueOf(v)); hh.setText(""); });
            q.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        l.addView(q);
        new AlertDialog.Builder(this).setTitle("Размер детали").setView(l)
                .setPositiveButton("Применить", (dd, w) -> {
                    try {
                        double s;
                        if (!hh.getText().toString().trim().isEmpty()) s = Double.parseDouble(hh.getText().toString().trim().replace(',', '.')) / Math.max(0.01, it.h);
                        else s = Double.parseDouble(pct.getText().toString().trim().replace(',', '.')) / 100;
                        if (s <= 0.01 || s > 50) { toast("Слишком мало или много"); return; }
                        it.scale = s;
                        keepOn(it);
                    } catch (Exception e) { toast("Введите число"); }
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ настройки
    private void loadOptions() {
        opt.layer = prefs.getString("sl_layer", "0.2");
        opt.infill = prefs.getInt("sl_infill", 15);
        opt.pattern = prefs.getString("sl_pattern", "grid");
        opt.walls = prefs.getInt("sl_walls", 2);
        opt.support = prefs.getString("sl_support", "none");
        opt.adhesion = prefs.getString("sl_adhesion", "skirt");
        opt.spiral = prefs.getBoolean("sl_spiral", false);
    }

    private void saveOptions() {
        prefs.edit().putString("sl_layer", opt.layer).putInt("sl_infill", opt.infill).putString("sl_pattern", opt.pattern).putInt("sl_walls", opt.walls)
                .putString("sl_support", opt.support).putString("sl_adhesion", opt.adhesion).putBoolean("sl_spiral", opt.spiral).apply();
    }

    private static int indexOf(String[] a, String v) { for (int i = 0; i < a.length; i++) if (a[i].equals(v)) return i; return 0; }

    private void renderSettings() {
        String s = "⚙ слой " + opt.layer + " мм · заполнение " + opt.infill + " % " + PATTERN_NAMES[indexOf(PATTERNS, opt.pattern)] + " · стенок " + opt.walls
                + " · поддержки " + SUPPORT_NAMES[indexOf(SUPPORTS, opt.support)] + " · " + ADHESION_NAMES[indexOf(ADHESIONS, opt.adhesion)]
                + (opt.spiral ? " · ваза спиралью" : "") + "\nголовки: ";
        for (int i = 0; i < 4; i++) s += (i + 1) + " " + opt.mats[i] + (i < 3 ? ", " : "");
        settingsLine.setText(s);
    }

    interface Pick { void on(int i); }

    /** Строка «чипов» с одним выбранным. */
    private View chips(String[] labels, int selected, Pick p) {
        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout r = new LinearLayout(this);
        TextView[] tv = new TextView[labels.length];
        for (int i = 0; i < labels.length; i++) {
            final int k = i;
            tv[i] = text(labels[i], 13.5f, 0xFF202124, false);
            tv[i].setPadding(px(12), px(8), px(12), px(8));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(6), 0);
            r.addView(tv[i], lp);
            tv[i].setOnClickListener(v -> {
                for (int j = 0; j < tv.length; j++) paintChip(tv[j], j == k);
                p.on(k);
            });
            paintChip(tv[i], i == selected);
        }
        hs.addView(r);
        return hs;
    }

    private void paintChip(TextView t, boolean on) {
        t.setBackground(shape(on ? T.accent : 0xFFE8EAED, 16));
        t.setTextColor(on ? T.on(T.accent) : 0xFF202124);
    }

    private TextView head(String s) {
        TextView t = text(s, 13, 0xFF5F6368, true);
        t.setPadding(0, px(14), 0, px(6));
        return t;
    }

    private void settings() {
        ScrollView sv = new ScrollView(this);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), 0, px(20), px(8));
        sv.addView(l);
        l.addView(head("Качество (высота слоя)"));
        l.addView(chips(LAYER_NAMES, indexOf(LAYERS, opt.layer), i -> opt.layer = LAYERS[i]));
        l.addView(head("Заполнение внутри"));
        String[] inf = new String[INFILL.length];
        int si = 0;
        for (int i = 0; i < INFILL.length; i++) { inf[i] = INFILL[i] + " %"; if (INFILL[i] == opt.infill) si = i; }
        l.addView(chips(inf, si, i -> opt.infill = INFILL[i]));
        l.addView(chips(PATTERN_NAMES, indexOf(PATTERNS, opt.pattern), i -> opt.pattern = PATTERNS[i]));
        l.addView(head("Стенки (сколько линий по краю)"));
        l.addView(chips(new String[]{"1", "2", "3", "4", "5"}, opt.walls - 1, i -> opt.walls = i + 1));
        l.addView(head("Поддержки под нависаниями"));
        l.addView(chips(SUPPORT_NAMES, indexOf(SUPPORTS, opt.support), i -> opt.support = SUPPORTS[i]));
        l.addView(head("Прилипание к столу"));
        l.addView(chips(new String[]{"юбка (обводка рядом)", "кайма (поля вокруг)", "ничего"}, indexOf(ADHESIONS, opt.adhesion), i -> opt.adhesion = ADHESIONS[i]));
        Switch sp = new Switch(this);
        sp.setText("Ваза спиралью — одна стенка без шва, без крышки (быстро и мало пластика)");
        sp.setTextSize(14);
        sp.setChecked(opt.spiral);
        sp.setPadding(0, px(14), 0, 0);
        sp.setOnCheckedChangeListener((v, on) -> opt.spiral = on);
        l.addView(sp);
        l.addView(head("Пластик в головках"));
        for (int e = 0; e < 4; e++) {
            final int ex = e;
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            View dot = new View(this);
            GradientDrawable g = shape(color(slotColor[e], Color.GRAY), 10);
            g.setStroke(1, 0xFF9AA0A6);
            dot.setBackground(g);
            LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(px(20), px(20));
            dl.setMargins(0, 0, px(8), 0);
            r.addView(dot, dl);
            r.addView(text((e + 1) + (slotHas[e] ? "" : " (пусто)"), 14, 0xFF202124, true), new LinearLayout.LayoutParams(px(78), -2));
            r.addView(chips(MATS, indexOf(MATS, opt.mats[e]), i -> opt.mats[ex] = MATS[i]), new LinearLayout.LayoutParams(0, -2, 1));
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(-1, -2);
            rp.setMargins(0, 0, 0, px(6));
            l.addView(r, rp);
        }
        new AlertDialog.Builder(this).setTitle("Настройки печати").setView(sv)
                .setPositiveButton("Готово", (d, w) -> { saveOptions(); renderSettings(); changed(); })
                .setOnDismissListener(d -> { saveOptions(); renderSettings(); changed(); })
                .show();
    }

    // ------------------------------------------------------------------ нарезка
    private void slice() {
        if (items.isEmpty()) { toast("Сначала добавьте модель"); return; }
        if (pack == null) { toast("Профили ещё загружаются, секунду…"); return; }
        for (Item it : items) if (!fits(it)) { sel = it; changed(); toast("«" + it.name + "» не помещается на столе (или заходит на угол прочистки справа спереди)"); return; }
        for (int i = 0; i < items.size(); i++) for (int j = i + 1; j < items.size(); j++)
            if (overlaps(items.get(i).box(), items.get(j).box(), -1)) { toast("Детали наезжают друг на друга — нажмите «Разложить»"); return; }
        File engine = new File(getApplicationInfo().nativeLibraryDir, "libcuraengine.so");
        if (!engine.exists()) { toast("Движок нарезки не найден в приложении"); return; }
        int[] usedCheck = new int[4];
        for (Item it : items) for (int e : it.ext) usedCheck[e]++;
        StringBuilder empty = new StringBuilder();
        boolean anySlot = false;
        for (boolean h : slotHas) anySlot |= h;
        if (anySlot) for (int e = 0; e < 4; e++) if (usedCheck[e] > 0 && !slotHas[e]) empty.append(e + 1).append(' ');
        if (empty.length() > 0) {
            new AlertDialog.Builder(this).setTitle("Пустая головка")
                    .setMessage("В головке " + empty.toString().trim() + " сейчас нет пластика, а деталь назначена на неё. Всё равно нарезать?")
                    .setPositiveButton("Нарезать", (d, w) -> runSlice(engine)).setNegativeButton("Исправить", null).show();
            return;
        }
        runSlice(engine);
    }

    private void runSlice(File engine) {
        final List<SliceJob.Part> parts = new ArrayList<>();
        final List<Item> snapshot = new ArrayList<>();
        for (Item it : items) snapshot.add(it.copy());
        String base = items.size() == 1 ? items.get(0).name : items.get(0).name + "_i_eshche_" + (items.size() - 1);
        base = base.replaceAll("(?i)\\.(stl|3mf)$", "");
        final String outName = SliceInfo.safeName(base + "_" + opt.layer.replace(".", "") + ".gcode");

        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(22), px(14), px(22), px(4));
        TextView stage = text("Готовлю модели…", 15, 0xFF202124, false);
        ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(6);
        pb.setProgress(0);
        TextView clock = text("", 13, 0xFF5F6368, false);
        l.addView(stage);
        l.addView(pb, new LinearLayout.LayoutParams(-1, -2));
        l.addView(clock);
        AtomicReference<Process> proc = new AtomicReference<>();
        final boolean[] cancelled = {false};
        AlertDialog dlg = new AlertDialog.Builder(this).setTitle("Нарезка").setView(l).setCancelable(false)
                .setNegativeButton("Отмена", (d, w) -> { cancelled[0] = true; Process p = proc.get(); if (p != null) p.destroy(); }).show();
        long t0 = System.currentTimeMillis();
        Runnable tick = new Runnable() {
            @Override public void run() {
                if (!dlg.isShowing()) return;
                long s = (System.currentTimeMillis() - t0) / 1000;
                clock.setText(String.format(Locale.ROOT, "%d:%02d — большие модели режутся до нескольких минут", s / 60, s % 60));
                ui.postDelayed(this, 1000);
            }
        };
        ui.post(tick);
        new Thread(() -> {
            try {
                for (Item it : snapshot) {
                    double[] m = it.matrix();
                    for (int i = 0; i < it.parts.size(); i++) parts.add(new SliceJob.Part(it.parts.get(i).transformed(m), it.ext[i]));
                }
                File workDir = new File(getCacheDir(), "slice_work");
                File[] old = workDir.listFiles();
                if (old != null) for (File o : old) o.delete();
                ui.post(() -> { pb.setProgress(1); stage.setText("Запускаю движок…"); });
                SliceJob.Result r = SliceJob.run(engine, pack, opt, parts, workDir, outName,
                        (s, n, name) -> ui.post(() -> { pb.setProgress(1 + s); stage.setText(name + "…"); }), proc);
                File outDir = new File(getFilesDir(), "sliced");
                outDir.mkdirs();
                File[] prev = outDir.listFiles();                  // хранить только последние файлы
                if (prev != null && prev.length > 5) {
                    Arrays.sort(prev, (a, b) -> Long.compare(a.lastModified(), b.lastModified()));
                    for (int i = 0; i < prev.length - 5; i++) prev[i].delete();
                }
                File dst = new File(outDir, outName);
                if (!r.gcode.renameTo(dst)) { copy(new java.io.FileInputStream(r.gcode), dst); r.gcode.delete(); }
                ui.post(() -> { dlg.dismiss(); done(dst, outName, r, System.currentTimeMillis() - t0); });
            } catch (Throwable e) {
                ui.post(() -> {
                    dlg.dismiss();
                    if (cancelled[0]) { toast("Нарезка отменена"); return; }
                    new AlertDialog.Builder(this).setTitle("Не получилось нарезать").setMessage(String.valueOf(e.getMessage()))
                            .setPositiveButton("Понятно", null).show();
                });
            }
        }).start();
    }

    private void done(File f, String name, SliceJob.Result r, long ms) {
        StringBuilder s = new StringBuilder();
        s.append(String.format(Locale.ROOT, "Печать: %d ч %02d мин\nПластик: %.1f г", r.seconds / 3600, r.seconds % 3600 / 60, r.totalGrams));
        for (int e = 0; e < 4; e++) if (r.grams[e] > 0.05) s.append(String.format(Locale.ROOT, "\n   головка %d (%s): %.1f г", e + 1, opt.mats[e], r.grams[e]));
        s.append(String.format(Locale.ROOT, "\n\nНарезано за %d с. Время — оценка: принтер может печатать немного быстрее или медленнее.", ms / 1000));
        new AlertDialog.Builder(this).setTitle("Готово ✂").setMessage(s.toString())
                .setPositiveButton("Печатать…", (d, w) -> {
                    setResult(RESULT_OK, new Intent().putExtra(RES_FILE, f.getPath()).putExtra(RES_NAME, name));
                    finish();
                })
                .setNegativeButton("Изменить", null).show();
    }

    // ------------------------------------------------------------------ стол
    final class BedView extends View {
        final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG), txt = new Paint(Paint.ANTI_ALIAS_FLAG);
        final Path path = new Path();
        float sc, ox, oy;
        Item drag;
        float lx, ly;
        double startDist, startAng, startScale, startRot;
        boolean two;

        BedView(Context c) {
            super(c);
            txt.setTextSize(11 * dp);
            txt.setTextAlign(Paint.Align.CENTER);
        }

        float X(double x) { return (float) (ox + x * sc); }
        float Y(double y) { return (float) (oy + (BED - y) * sc); }   // y = 0 — передний край, внизу

        @Override
        protected void onDraw(Canvas cv) {
            float side = Math.min(getWidth(), getHeight()) - 4 * dp;
            sc = (float) (side / BED);
            ox = (getWidth() - side) / 2f;
            oy = (getHeight() - side) / 2f;
            fill.setStyle(Paint.Style.FILL);
            fill.setColor(T.card);
            cv.drawRoundRect(ox, oy, ox + side, oy + side, 14 * dp, 14 * dp, fill);
            line.setStyle(Paint.Style.STROKE);
            line.setStrokeWidth(1);
            line.setColor(T.stroke2 != 0 ? T.stroke2 : 0x33888888);
            line.setPathEffect(null);
            for (int g = 32; g < BED; g += 32) { cv.drawLine(X(g), Y(0), X(g), Y(BED), line); cv.drawLine(X(0), Y(g), X(BED), Y(g), line); }
            line.setPathEffect(new DashPathEffect(new float[]{6 * dp, 4 * dp}, 0));          // угол прочистки сопла
            line.setColor(T.dim);
            cv.drawRect(X(206), Y(14), X(BED), Y(0), line);
            line.setPathEffect(null);
            txt.setColor(T.dim);
            cv.drawText("перед", X(BED / 2), Y(0) - 4 * dp, txt);
            if (items.isEmpty()) {
                txt.setTextSize(15 * dp);
                cv.drawText("Нажмите «＋ Модель»", X(BED / 2), Y(BED / 2), txt);
                txt.setTextSize(11 * dp);
                return;
            }
            for (Item it : items) {
                double c = Math.cos(Math.toRadians(it.rot)), s = Math.sin(Math.toRadians(it.rot));
                boolean ok = fits(it);
                for (int pi = 0; pi < it.hull.length; pi++) {
                    float[] h = it.hull[pi];
                    if (h.length < 6) continue;
                    path.reset();
                    for (int i = 0; i < h.length; i += 2) {
                        double px = h[i] * it.scale, py = h[i + 1] * it.scale;
                        float X = X(it.x + px * c - py * s), Y = Y(it.y + px * s + py * c);
                        if (i == 0) path.moveTo(X, Y); else path.lineTo(X, Y);
                    }
                    path.close();
                    int col = color(slotColor[it.ext[pi]], Color.GRAY);
                    fill.setColor((col & 0x00FFFFFF) | 0xB0000000);
                    cv.drawPath(path, fill);
                    line.setStrokeWidth((it == sel ? 3 : 1.5f) * dp);
                    line.setColor(!ok ? T.danger : it == sel ? T.accent : (col & 0x00FFFFFF) | 0xFF000000);
                    cv.drawPath(path, line);
                }
                double[] b = it.box();
                txt.setColor(T.fg);
                String lbl = String.format(Locale.ROOT, "%.0f мм", it.h * it.scale);
                cv.drawText(lbl, X((b[0] + b[2]) / 2), Y(b[1]) + 13 * dp, txt);
            }
            line.setStrokeWidth(1);
        }

        Item hit(float fx, float fy) {
            double x = (fx - ox) / sc, y = BED - (fy - oy) / sc;
            Item best = null;
            double bestA = 1e18;
            for (Item it : items) {
                double[] b = it.box();
                if (x >= b[0] - 4 && x <= b[2] + 4 && y >= b[1] - 4 && y <= b[3] + 4) {
                    double a = (b[2] - b[0]) * (b[3] - b[1]);
                    if (a < bestA) { bestA = a; best = it; }                   // маленькая поверх большой
                }
            }
            return best;
        }

        @Override
        public boolean onTouchEvent(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    drag = hit(e.getX(), e.getY());
                    if (drag != null) sel = drag;
                    two = false;
                    lx = e.getX(); ly = e.getY();
                    changed();
                    getParent().requestDisallowInterceptTouchEvent(true);
                    return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (sel != null && e.getPointerCount() == 2) {
                        two = true;
                        drag = sel;
                        startDist = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        startAng = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        startScale = sel.scale; startRot = sel.rot;
                    }
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (drag == null) return true;
                    if (two && e.getPointerCount() >= 2) {
                        double dd = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        double a = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        drag.scale = Math.max(0.05, Math.min(50, startScale * dd / Math.max(1, startDist)));
                        double r = startRot - Math.toDegrees(a - startAng);                       // экран: y вниз
                        r = ((r % 360) + 360) % 360;
                        for (int k = 0; k <= 360; k += 45) if (Math.abs(r - k) < 4) r = k % 360;  // «прилипает» к 45°
                        drag.rot = r;
                    } else if (!two) {
                        drag.x += (e.getX() - lx) / sc;
                        drag.y -= (e.getY() - ly) / sc;
                    }
                    lx = e.getX(); ly = e.getY();
                    invalidate();
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    drag = null;
                    two = false;
                    changed();
                    return true;
                default:
                    return true;
            }
        }
    }
}
