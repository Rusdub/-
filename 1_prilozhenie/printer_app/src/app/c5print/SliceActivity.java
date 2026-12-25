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
    static final String EXTRA_TEX = "sliceTex";     // из «Художественной печати»: узор стенки на любой модели
    static final String EXTRA_FILE = "sliceFile", EXTRA_NAME = "sliceName", EXTRA_MATS = "sliceMats", EXTRA_COLORS = "sliceColors";
    static final String RES_FILE = "slicedFile", RES_NAME = "slicedName", RES_RESUME = "slicedResume";
    static final String RES_QUEUE = "slicedQueue", RES_QUEUE_NAMES = "slicedQueueNames";
    static final String EXTRA_RESUME_Z = "resumeZ", EXTRA_NO_TOWER = "resumeNoTower", EXTRA_RESUME_LAYER = "resumeLayer", EXTRA_RESUME_TOOL = "resumeTool";
    static final double BED = 256, MAX_H = 250;
    private static final int ADD = 1, PAINT = 2, PHOTO3D = 3, SAVE3MF = 4, SPECTRUM = 5, PICTURE = 6, CLOTH = 7;
    /** «☑ Несколько»: отмеченные детали (удалить, объединить, двигать вместе, сохранить). */
    final java.util.Set<Item> multi = new java.util.LinkedHashSet<>();
    boolean multiMode;
    private List<Item> saveList;
    private double resumeZ = -1;                       // «супер-старт»: продолжить с этой высоты; детали не двигаются
    private int resumeLayer;
    private Item paintItem;

    boolean locked() { return resumeZ >= 0; }

    static final String[] LAYERS = {"0.12", "0.16", "0.2", "0.28"};
    static final String[] LAYER_NAMES = {"0.12 детально", "0.16 тонко", "0.2 обычно", "0.28 быстро"};
    static final int[] INFILL = {0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100};
    static final String[] PATTERNS = {"grid", "gyroid", "lines", "triangles", "cubic", "zigzag", "lightning"};
    static final String[] SHELLS = {"std", "outer", "strong", "thin", "solid"};
    static final String[] SHELL_NAMES = {"обычная", "точная снаружи", "прочная", "тонкие детали", "монолит"};
    static final String[] SHELL_HINT = {"Стенки изнутри наружу, как в профиле.",
            "Наружная стенка печатается первой: размер точнее, поверхность ровнее (для вкладышей, пазов, крышек).",
            "+2 стенки, крышка 6 и дно 5 слоёв, стенка вокруг заполнения — для нагрузки и винтов.",
            "Стенки до 0,2 мм и заполнение щелей: зубцы, надписи, тонкие лепестки не пропадают.",
            "Всё сплошное (100 % линиями) — маленькие прочные детали, шестерёнки."};
    static final String[] SEAMS = {"back", "sharpest_corner", "random", "shortest"};
    static final String[] PATTERN_NAMES = {"сетка", "гироид", "линии", "треугольники", "кубы", "зигзаг", "молния (макеты: только под верхом)"};
    static final String[] SUPPORTS = {"none", "pick", "tree", "normal"}, SUPPORT_NAMES = {"нет", "выбрать места", "деревом", "обычные"};
    private int supBridge = 0;                         // опора-мостики: 0 обычная, 1 редко, 2 средне, 3 часто
    private int supSlot = -2;                          // опоры: -2 — сам подберу другой пластик, -1 — тем же, 0..3 — головка
    private MeshIO.Mesh pickedSupport;                 // опоры, выбранные человеком перед нарезкой
    private boolean supportPicked;
    static final String[] ADHESIONS = {"skirt", "brim", "none"}, ADHESION_NAMES = {"юбка", "кайма", "ничего"};
    static final String[] MATS = SliceJob.MATS;

    private Theme T;
    private float dp;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private SharedPreferences prefs;
    private final List<Item> items = new ArrayList<>();          // детали текущего стола
    private final List<List<Item>> plates = new ArrayList<>();     // все столы (текущий — копия items, сверяется при переключении)
    private int plate;
    private LinearLayout plateBar;
    private Item sel;
    private BedView bed;
    private TextView info, settingsLine;
    private LinearLayout selPanel, addRow, bottomBar;
    private TextView title;
    private final SliceJob.Options opt = new SliceJob.Options();
    private final String[] slotColor = {"#3E7CB1", "#E0E0E0", "#C0392B", "#2E2E2E"};
    private final boolean[] slotHas = new boolean[4];
    private JSONObject pack;
    private int fileNo;

    private int px(float v) { return Math.round(v * dp); }

    private GradientDrawable shape(int c, float r) { GradientDrawable g = new HudFrame(); g.setColor(c); g.setCornerRadius(px(r)); return g; }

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
        texMax = Runtime.getRuntime().maxMemory() >= 384L << 20 ? 4096 : 2048;
        ColorModels.decoder = (data, wh) -> {                    // текстуры цветных моделей: полный размер (до 4096 px), мелкий узор не теряется
            android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            android.graphics.BitmapFactory.decodeByteArray(data, 0, data.length, o);
            int smp = 1;
            while (Math.max(o.outWidth, o.outHeight) / smp > texMax) smp *= 2;
            o = new android.graphics.BitmapFactory.Options();
            o.inSampleSize = smp;
            android.graphics.Bitmap tb = android.graphics.BitmapFactory.decodeByteArray(data, 0, data.length, o);
            if (tb == null) throw new java.io.IOException("текстура не читается");
            wh[0] = tb.getWidth(); wh[1] = tb.getHeight();
            int[] px = new int[wh[0] * wh[1]];
            tb.getPixels(px, 0, wh[0], 0, 0, wh[0], wh[1]);
            return px;
        };
        String[] mats = getIntent().getStringArrayExtra(EXTRA_MATS), cols = getIntent().getStringArrayExtra(EXTRA_COLORS);
        for (int i = 0; i < 4; i++) {
            if (mats != null && i < mats.length && matOf(mats[i]) != null) { opt.mats[i] = matOf(mats[i]); slotHas[i] = true; }
            if (cols != null && i < cols.length && cols[i] != null && !cols[i].isEmpty()) slotColor[i] = cols[i].length() == 9 ? cols[i].substring(0, 7) : cols[i];
            String oc = prefs.getString("slotOv" + i, ""), om = prefs.getString("slotMat" + i, "");   // ручная замена: цвет и пластик головки
            if (!oc.isEmpty()) { slotColor[i] = oc; slotHas[i] = true; }
            if (!om.isEmpty()) { opt.mats[i] = om; slotHas[i] = true; }
            opt.colors[i] = slotColor[i];
        }

        getWindow().setStatusBarColor(T.bg);
        getWindow().setNavigationBarColor(T.bg2);
        if (T.light) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setFitsSystemWindows(true);
        root.setPadding(px(12), px(6), px(12), px(10));

        // ---- верх: ← · «Нарезка» и строка состояния · назад / вперёд
        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        android.widget.ImageView back = icoBtn("back", T.fg, false);
        back.setOnClickListener(v -> onBackPressed());
        top.addView(back, new LinearLayout.LayoutParams(px(40), px(40)));
        LinearLayout tcol = new LinearLayout(this);
        tcol.setOrientation(LinearLayout.VERTICAL);
        title = text("Нарезка", 19, T.fg, true);
        title.setTypeface(T.head());
        tcol.addView(title);
        info = text("Добавьте модель STL, 3MF или GLB", 12, T.dim, false);
        info.setMaxLines(1);
        info.setEllipsize(android.text.TextUtils.TruncateAt.END);
        info.setOnClickListener(v -> new AlertDialog.Builder(this).setMessage(info.getText()).setPositiveButton("ОК", null).show());
        tcol.addView(info);
        LinearLayout.LayoutParams tcl = new LinearLayout.LayoutParams(0, -2, 1);
        tcl.setMargins(px(4), 0, px(6), 0);
        top.addView(tcol, tcl);
        undoBtn = icoBtn("undo", T.accent, true);
        redoBtn = icoBtn("redo", T.accent, true);
        undoBtn.setOnClickListener(x -> undoAct());
        redoBtn.setOnClickListener(x -> redoAct());
        LinearLayout.LayoutParams ul = new LinearLayout.LayoutParams(px(42), px(42));
        top.addView(undoBtn, ul);
        LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(px(42), px(42));
        rl.setMargins(px(8), 0, 0, 0);
        top.addView(redoBtn, rl);
        root.addView(top);

        // ---- стол на всю высоту, инструменты — поверх него
        bed = new BedView(this);
        android.widget.FrameLayout bedBox = new android.widget.FrameLayout(this);
        bedBoxV = bedBox;
        bedBox.addView(bed, new android.widget.FrameLayout.LayoutParams(-1, -1));

        plateBar = new LinearLayout(this);                         // столы: 1 · 2 · ＋ (очередь печати)
        plateBar.setBackground(shape(T.bg2, 12));
        plateBar.setPadding(px(3), px(3), px(3), px(3));
        bedBox.addView(plateBar, flp(Gravity.TOP | Gravity.START, 8, 8, 0, 0));

        LinearLayout vt = new LinearLayout(this);                 // вид: объём / сверху, под ним — «как выйдет»
        vt.setBackground(shape(T.bg2, 12));
        vt.setPadding(px(3), px(3), px(3), px(3));
        TextView v3 = text("Объём", 12.5f, T.fg, true), vTop = text("Сверху", 12.5f, T.fg, true);
        for (TextView t : new TextView[]{v3, vTop}) { t.setPadding(px(10), px(5), px(10), px(5)); vt.addView(t); }
        Runnable paintView = () -> {
            v3.setBackground(bed.top ? null : shape(T.accent, 10)); v3.setTextColor(bed.top ? T.dim : T.on(T.accent));
            vTop.setBackground(bed.top ? shape(T.accent, 10) : null); vTop.setTextColor(bed.top ? T.on(T.accent) : T.dim);
        };
        v3.setOnClickListener(x -> { bed.setTop(false); paintView.run(); });
        vTop.setOnClickListener(x -> { bed.setTop(true); paintView.run(); });
        paintView.run();
        bedBox.addView(vt, flp(Gravity.TOP | Gravity.END, 0, 8, 8, 0));
        android.widget.ImageView eye = icoBtn("eye", T.accent, true);
        eye.setOnClickListener(v -> previewLast());
        tipOn(eye, "Как выйдет: слои последней нарезки в цветах пластика");
        android.widget.FrameLayout.LayoutParams el = flp(Gravity.TOP | Gravity.END, 0, 50, 10, 0);
        el.width = el.height = px(40);
        bedBox.addView(eye, el);

        toolBar = new LinearLayout(this);                         // слева: инструменты выбранной детали
        toolBar.setOrientation(LinearLayout.VERTICAL);
        toolBar.setBackground(shape(T.bg2, 16));
        toolBar.setPadding(px(3), px(4), px(3), px(4));
        bedBox.addView(toolBar, flp(Gravity.START | Gravity.CENTER_VERTICAL, 6, 0, 0, 0));

        toolScroll = new ScrollView(this) {                        // плавающая панель инструмента: не выше ~2/3 стола
            @Override protected void onMeasure(int w, int h) {
                int mh = (int) (bedBox.getHeight() * (editor != null || multiMode ? 0.42f : 0.74f));
                super.onMeasure(w, mh > 0 ? MeasureSpec.makeMeasureSpec(mh, MeasureSpec.AT_MOST) : h);
            }
        };
        GradientDrawable pbg = shape((T.bg2 & 0x00FFFFFF) | 0xF0000000, 18);
        pbg.setStroke(Math.max(1, px(1)), (T.accent & 0x00FFFFFF) | 0x66000000);
        toolScroll.setBackground(pbg);
        toolScroll.setVerticalScrollBarEnabled(false);
        selPanel = new LinearLayout(this);
        selPanel.setOrientation(LinearLayout.VERTICAL);
        selPanel.setPadding(px(10), px(6), px(10), px(10));
        toolScroll.addView(selPanel);
        bedBox.addView(toolScroll, flp(Gravity.TOP | Gravity.START, 70, 48, 0, 0));

        addRow = new LinearLayout(this);                          // справа: добавить и расставить
        addRow.setOrientation(LinearLayout.VERTICAL);
        addRow.setGravity(Gravity.CENTER_HORIZONTAL);
        addRow.addView(roundBtn("plus", "Модель", v -> addMenu()));
        addRow.addView(roundBtn("cam", "По фото", v -> pickPhoto3d()));
        addRow.addView(roundBtn("target", "По центру", v -> centerSel()));
        addRow.addView(roundBtn("arrange", "Разложить", v -> arrange(true)));
        bedBox.addView(addRow, flp(Gravity.END | Gravity.CENTER_VERTICAL, 0, 40, 4, 0));

        bottomBar = new LinearLayout(this);                       // низ стола: сколько деталей и «Несколько»
        bottomBar.setGravity(Gravity.CENTER_VERTICAL);
        bottomBar.setBackground(shape(T.bg2, 20));
        bottomBar.setPadding(px(12), px(4), px(4), px(4));
        countPill = text("", 12, T.fg, false);
        countPill.setMaxLines(1);
        countPill.setEllipsize(android.text.TextUtils.TruncateAt.END);
        bottomBar.addView(countPill);
        multiChip = text("☐ Несколько", 12, T.fg, true);
        multiChip.setPadding(px(10), px(5), px(10), px(5));
        multiChip.setOnClickListener(v -> {
            if (items.isEmpty()) { toast("Сначала добавьте модели"); return; }
            if (editor != null) closeEditor();
            multiMode = !multiMode;
            multi.clear();
            if (multiMode && sel != null) multi.add(sel);
            if (!multiMode && sel == null && !items.isEmpty()) sel = items.get(0);
            changed();
        });
        LinearLayout.LayoutParams mcl = new LinearLayout.LayoutParams(-2, -2);
        mcl.setMargins(px(8), 0, 0, 0);
        bottomBar.addView(multiChip, mcl);
        bedBox.addView(bottomBar, flp(Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL, 8, 0, 8, 8));

        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, 0, 1);
        bp.setMargins(0, px(6), 0, 0);
        root.addView(bedBox, bp);
        plates.add(new ArrayList<>());
        renderPlates();
        updateUndo();

        // ---- под столом: настройки одной строкой и большая «Нарезать»
        settingsLine = text("", 12.5f, T.fg, false);
        settingsLine.setSingleLine(true);
        settingsLine.setEllipsize(android.text.TextUtils.TruncateAt.END);
        settingsLine.setGravity(Gravity.CENTER);
        GradientDrawable sbg = shape(T.bg2, 22);
        sbg.setStroke(Math.max(1, px(1)), (T.accent & 0x00FFFFFF) | 0x40000000);
        settingsLine.setBackground(sbg);
        settingsLine.setPadding(px(14), px(10), px(14), px(10));
        settingsLine.setOnClickListener(v -> settings());
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-1, -2);
        sl.setMargins(0, px(8), 0, 0);
        root.addView(settingsLine, sl);
        goBtn = btn("✂ Нарезать", T.accent, v -> slice());
        goBtn.setTextSize(17);
        goBtn.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
        goBtn.setBackground(new HudFrame(GradientDrawable.Orientation.LEFT_RIGHT, new int[]{T.accent, blend(T.accent, T.accent2, 0.35f)}) {{ setCornerRadius(px(18)); }});
        LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-1, px(56));
        gl.setMargins(0, px(8), 0, 0);
        root.addView(goBtn, gl);
        View scene = HoloView.under(this, root, 1); stage = (HoloView) scene.getTag();
        setContentView(scene);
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
        resumeZ = getIntent().getDoubleExtra(EXTRA_RESUME_Z, -1);
        resumeLayer = getIntent().getIntExtra(EXTRA_RESUME_LAYER, 0);
        if (locked()) {
            opt.noTower = getIntent().getBooleanExtra(EXTRA_NO_TOWER, false);
            title.setText("Продолжение");
            info.setText("Читаю сохранённый стол…");
            addRow.setVisibility(View.GONE);
            plateBar.setVisibility(View.GONE);                    // продолжение — только тот стол, что печатался
            work.execute(() -> {
                try {
                    List<Item> got = Scene.load(new File(getFilesDir(), "scene"), opt);
                    int rt = getIntent().getIntExtra(EXTRA_RESUME_TOOL, -1);
                    if (rt >= 0) { opt.bands = new ArrayList<>(); opt.bands.add(new double[]{0, rt}); }   // дальше всё — этой головкой
                    ui.post(() -> {
                        items.addAll(got);
                        sel = items.isEmpty() ? null : items.get(0);
                        info.setText(String.format(Locale.ROOT, "Продолжение со слоя %d (%.2f мм)%s. Детали стоят там же, где печатались — их не сдвинуть. "
                                + "Можно перекрасить и поменять настройки.", resumeLayer, resumeZ, rt >= 0 ? " головкой " + (rt + 1) : ""));
                        renderSettings();
                        changed();
                    });
                } catch (Throwable e) { ui.post(() -> info.setText("Сохранённый стол не читается: " + e.getMessage())); }
            });
            return;
        }
        String f = getIntent().getStringExtra(EXTRA_FILE);
        if (f != null) {                                       // копия: файл главного экрана может замениться
            File src = new File(f), dst = new File(inDir(), "in" + (fileNo++));
            work.execute(() -> {
                try { copy(new java.io.FileInputStream(src), dst); } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); return; }
                ui.post(() -> load(dst, getIntent().getStringExtra(EXTRA_NAME)));
            });
        }
        String tx = getIntent().getStringExtra(EXTRA_TEX);
        if (tx != null) {
            opt.tex = tx; saveOptions();
            int k = Math.max(0, indexOf(TEXES, tx));
            toast("Узор «" + TEX_NAMES[k] + "» включён для всей модели. Выберите модель. Свой узор для каждого цвета — ⚙ настройки → «Свой узор для цвета».");
            if (f == null) addModel();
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
        if (rq == PAINT && rc == RESULT_OK && data != null && data.getData() != null && paintItem != null) { paintFrom(paintItem, data.getData()); return; }
        if (rq == PHOTO3D && rc == RESULT_OK && data != null && data.getData() != null) { photo3dDialog(data.getData()); return; }
        if (rq == CLOTH && rc == RESULT_OK && data != null && data.getData() != null) { clothDialog(data.getData()); return; }
        if (rq == PICTURE && rc == RESULT_OK && data != null && data.getData() != null) { pictureDialog(data.getData()); return; }
        if (rq == SPECTRUM) { if (rc == RESULT_OK && data != null) spectrumAct(data.getStringExtra("act")); return; }
        if (rq == SAVE3MF) { if (rc == RESULT_OK && data != null && data.getData() != null && saveList != null) writeSave(data.getData(), saveList); saveList = null; return; }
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

    private volatile Item askColors;
    private boolean splitPlates;                                   // при загрузке — каждая модель на свой стол

    /** В архиве несколько моделей: собрать в одну деталь, разложить на одном столе или каждую — на свой стол (очередь). */
    private void multiDialog(List<Item> got, int files, int k, boolean generated, Runnable body) {
        // похоже на одну собранную модель (части в общих координатах, габариты пересекаются) — советуем «вместе»
        double[][] bx = new double[got.size()][];
        for (int i = 0; i < got.size(); i++) {
            double[] b = {1e18, 1e18, -1e18, -1e18};
            for (MeshIO.Mesh m : got.get(i).parts) { float[] mb = m.bounds(); b[0] = Math.min(b[0], mb[0]); b[1] = Math.min(b[1], mb[1]); b[2] = Math.max(b[2], mb[3]); b[3] = Math.max(b[3], mb[4]); }
            bx[i] = b;
        }
        int touching = 0;
        for (int i = 0; i < bx.length; i++) for (int j = i + 1; j < bx.length; j++) if (overlaps(bx[i], bx[j], 0)) touching++;
        boolean assembled = touching >= got.size() - 1;
        String[] opts = {
                "Всё вместе — одна модель, одна нарезка" + (assembled ? " (похоже, это части одной модели)" : ""),
                "Отдельными деталями на одном столе",
                "Каждую на свой стол — печать по очереди"};
        new AlertDialog.Builder(this).setTitle("В архиве моделей: " + files).setCancelable(false).setItems(opts, (d, w) -> {
            if (w == 2) { splitPlates = true; body.run(); return; }
            if (w == 1) { body.run(); return; }
            info.setText("Собираю модель из частей…");
            work.execute(() -> {
                Item j = new Item();
                j.name = got.get(0).name;
                boolean raw = true;
                List<MeshIO.Mesh> rp = new ArrayList<>();
                for (Item it : got) { j.parts.addAll(it.parts); if (it.rawParts == null) raw = false; else rp.addAll(it.rawParts); }
                try {
                    if (raw && !rp.isEmpty()) { j.rawParts = rp; j.prepareColors(k); }
                    else if (Painter.flatColors(j.parts)) Painter.mergeColors(j.parts, k);
                    if (generated && upsideDown(j.parts)) j.pre = MeshIO.mul(new double[]{1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 0}, j.pre);
                    j.plan = ColorPlan.build(j.parts);
                    j.measure();
                } catch (Throwable e) { ui.post(() -> { toast("Не собралось: " + e.getMessage() + " — кладу отдельно"); body.run(); }); return; }
                final boolean ask = raw;
                ui.post(() -> { got.clear(); got.add(j); if (ask) askColors = j; body.run(); });
            });
        }).show();
    }
    private volatile int forceK;                                   // сколько цветов сделать при следующей загрузке
    private Object[] photoOpts;                                    // {высота мм, горшок, фото jpeg} для модели по фото

    // ------------------------------------------------------------------ модель по фото (Meshy)
    private void pickPhoto3d() {
        String pending = prefs.getString("meshyTask", "");
        if (!pending.isEmpty()) {
            new AlertDialog.Builder(this).setTitle("Модель по фото уже делается")
                    .setMessage("Прошлая модель ещё не забрана. Продолжить её (кредиты не потратятся заново)?")
                    .setPositiveButton("Продолжить", (d, w) -> runPhoto3d(null, prefs.getInt("meshyK", 4), prefs.getFloat("meshyH", 100), prefs.getBoolean("meshyPot", false),
                            prefs.getBoolean("meshyCol", false), prefs.getString("meshyKey", ""), pending))
                    .setNeutralButton("Новое фото", (d, w) -> { prefs.edit().remove("meshyTask").apply(); pickPhoto3d(); })
                    .setNegativeButton("Отмена", null).show();
            return;
        }
        Intent pi = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        pi.addCategory(Intent.CATEGORY_OPENABLE);
        pi.setType("image/*");
        startActivityForResult(pi, PHOTO3D);
    }

    /** Фото → уменьшенный JPEG (до 1024 px): быстрее отправка, Meshy больше и не нужно. */
    private byte[] photoJpeg(Uri u) throws java.io.IOException {
        android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = getContentResolver().openInputStream(u)) { android.graphics.BitmapFactory.decodeStream(in, null, o); }
        int sz = 1;
        while (Math.max(o.outWidth, o.outHeight) / sz > 2048) sz *= 2;
        android.graphics.BitmapFactory.Options o2 = new android.graphics.BitmapFactory.Options();
        o2.inSampleSize = sz;
        android.graphics.Bitmap b;
        try (InputStream in = getContentResolver().openInputStream(u)) { b = android.graphics.BitmapFactory.decodeStream(in, null, o2); }
        if (b == null) throw new java.io.IOException("картинка не читается");
        double k = 2048.0 / Math.max(b.getWidth(), b.getHeight());
        if (k < 1) b = android.graphics.Bitmap.createScaledBitmap(b, (int) (b.getWidth() * k), (int) (b.getHeight() * k), true);
        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
        b.compress(android.graphics.Bitmap.CompressFormat.JPEG, 90, bo);
        return bo.toByteArray();
    }

    private void photo3dDialog(Uri u) {
        byte[] jpeg;
        try { jpeg = photoJpeg(u); } catch (Throwable e) { toast("Фото не открылось: " + e.getMessage()); return; }
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(6), px(20), 0);
        android.widget.ImageView iv = new android.widget.ImageView(this);
        iv.setImageBitmap(android.graphics.BitmapFactory.decodeByteArray(jpeg, 0, jpeg.length));
        iv.setAdjustViewBounds(true);
        iv.setMaxHeight(px(170));
        l.addView(iv, new LinearLayout.LayoutParams(-1, px(170)));
        l.addView(head("Сколько цветов (сопел)"));
        int loaded = 0;
        for (boolean h : slotHas) if (h) loaded++;
        int[] k = {Math.max(2, loaded == 0 ? 4 : loaded)};
        l.addView(chips(new String[]{"2", "3", "4"}, k[0] - 2, i -> k[0] = i + 2));
        EditText hgt = num(l, "Высота модели, мм", prefs.getFloat("meshyH", 100));
        android.widget.CheckBox pot = new android.widget.CheckBox(this);
        pot.setText("🪴 Это горшок — сразу сделать полость и дренаж");
        pot.setTextColor(T.fg);
        pot.setChecked(prefs.getBoolean("meshyPot", false));
        l.addView(pot);
        android.widget.CheckBox mc = new android.widget.CheckBox(this);
        mc.setText("Раскраска Meshy «для многоцветной печати» (3MF, тратит доп. кредиты; иначе раскрашу сам)");
        mc.setTextColor(T.fg);
        mc.setChecked(prefs.getBoolean("meshyCol", false));
        l.addView(mc);
        l.addView(head("Ключ Meshy"));
        EditText key = new EditText(this);
        key.setHint("msy_…  (meshy.ai → API → ключ)");
        key.setSingleLine(true);
        key.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        key.setText(prefs.getString("meshyKey", ""));
        l.addView(key);
        TextView hint = text("Модель делает сайт Meshy (как в MakerWorld у Bambu): 1–3 минуты. Нужен ключ API — на meshy.ai в разделе API "
                + "(платный план Meshy). Фото: предмет целиком, на ровном фоне, без обрезанных краёв. «Проба» — пример без ключа и кредитов.", 12, T.dim, false);
        hint.setPadding(0, px(6), 0, 0);
        l.addView(hint);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("📷 Модель по фото").setView(sv)
                .setPositiveButton("Создать", (d, w) -> {
                    double h;
                    try { h = Math.max(10, Math.min(250, val(hgt))); } catch (Exception e) { h = 100; }
                    String kk = key.getText().toString().trim();
                    if (kk.isEmpty()) { toast("Введите ключ Meshy или нажмите «Проба»"); return; }
                    runPhoto3d(jpeg, k[0], h, pot.isChecked(), mc.isChecked(), kk, null);
                })
                .setNeutralButton("Проба", (d, w) -> runPhoto3d(jpeg, k[0], 100, pot.isChecked(), false, PhotoTo3D.TEST_KEY, null))
                .setNegativeButton("Отмена", null).show();
    }

    private void runPhoto3d(byte[] jpeg, int k, double height, boolean pot, boolean meshyColors, String key, String resumeId) {
        boolean test = key.equals(PhotoTo3D.TEST_KEY);
        if (!test) prefs.edit().putString("meshyKey", key).putInt("meshyK", k).putFloat("meshyH", (float) height).putBoolean("meshyPot", pot).putBoolean("meshyCol", meshyColors).apply();
        if (jpeg != null) try { Scene.putFile(new File(getFilesDir(), "scene"), "photo3d.jpg", jpeg); } catch (Throwable ignored) { }
        final byte[] photo = jpeg;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(22), px(14), px(22), px(4));
        TextView stage = text("Отправляю фото…", 15, T.fg, false);
        ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(100);
        TextView note = text("Можно свернуть приложение — модель не потеряется: при следующем «📷 По фото» продолжу.", 12.5f, T.dim, false);
        l.addView(stage);
        l.addView(pb, new LinearLayout.LayoutParams(-1, -2));
        l.addView(note);
        PhotoTo3D api = new PhotoTo3D(key);
        AlertDialog dlg = new AlertDialog.Builder(this).setTitle("📷 Модель по фото").setView(l).setCancelable(false)
                .setNegativeButton("Скрыть", (d, w) -> api.cancelled = true).show();
        File dir = inDir();
        new Thread(() -> {
            try {
                String[] task = new String[1];
                PhotoTo3D.Result r = api.run(photo == null ? new byte[0] : photo, 300000, k, meshyColors, dir, (st, p) -> ui.post(() -> {
                    if (task[0] != null && !test) prefs.edit().putString("meshyTask", task[0]).apply();
                    stage.setText(st + "… " + p + "%");
                    pb.setProgress(p);
                }), task, resumeId);
                if (!test) prefs.edit().remove("meshyTask").apply();
                byte[] ph = photo;
                if (ph == null) try { ph = java.nio.file.Files.readAllBytes(new File(new File(getFilesDir(), "scene"), "photo3d.jpg").toPath()); } catch (Throwable ignored) { }
                final byte[] fph = ph;
                ui.post(() -> {
                    dlg.dismiss();
                    if (!r.note.isEmpty()) toast(r.note);
                    forceK = k;
                    photoOpts = new Object[]{height, pot, fph};
                    load(r.file, (test ? "Проба Meshy" : "Модель по фото") + "." + r.kind);
                });
            } catch (Throwable e) {
                ui.post(() -> {
                    dlg.dismiss();
                    if (api.cancelled) { toast("Скрыл. Модель делается дальше — нажмите «📷 По фото», чтобы забрать"); return; }
                    new AlertDialog.Builder(this).setTitle("Модель по фото не получилась").setMessage(String.valueOf(e.getMessage()))
                            .setPositiveButton("Понятно", null).show();
                });
            }
        }).start();
    }

    /** После модели по фото: нужная высота, горшок, фото — для проверки ИИ-агентом. */
    private void applyPhotoOpts(Item it, Object[] o) {
        double h = (double) o[0];
        if (it.h > 0) { it.scale = h / it.h; keepOn(it); }
        if (o[2] != null) it.photo = (byte[]) o[2];
        if ((boolean) o[1]) {
            Cavity c = new Cavity();
            c.drain = 6;
            it.cav = c;
            work.execute(() -> { it.cavPreview(); ui.post(this::changed); });
        }
        info.setText(String.format(Locale.ROOT, "Модель по фото готова: высота %.0f мм%s. Проверьте цвета и сопла, 👁 — как выйдет.", h, (boolean) o[1] ? ", горшок с полостью" : ""));
    }                         // показать окно цветов после загрузки

    /** Окно цветов при открытии (как в Bambu Studio): сколько цветов оставить и какой цвет — на какое сопло. */
    private void colorsDialog(Item it) {
        if (!items.contains(it)) return;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(6), px(20), 0);
        int maxK = 4;
        int cur = it.plan.groups.size();
        double ba = it.baseArea();
        TextView st = text(String.format(Locale.ROOT, "Проверка: цвета очищены (крошек %.1f%%, ступень %d), границы сглажены, опора на столе %.0f мм²%s.\nСколько цветов оставить:",
                it.speckle * 100, it.refineLevel, ba, ba < 80 ? " — маленькая, включена кайма" : " — хорошо"), 13.5f, T.fg, false);
        l.addView(st);
        LinearLayout rows = new LinearLayout(this);
        rows.setOrientation(LinearLayout.VERTICAL);
        AlertDialog[] dlg = new AlertDialog[1];
        Runnable[] fill = new Runnable[1];
        String[] ks = new String[maxK - 1];
        for (int i = 0; i < ks.length; i++) ks[i] = String.valueOf(i + 2);
        if (it.rawParts != null) l.addView(chips(ks, Math.max(0, Math.min(ks.length - 1, cur - 2)), i -> {
            int k = i + 2;
            st.setText("Пересчитываю на " + k + " цв.…");
            pushHistory();
            work.execute(() -> {
                Item tmp = it.copy();
                try { tmp.prepareColors(k); tmp.plan = ColorPlan.build(tmp.parts); tmp.measure(); }
                catch (Throwable e) { ui.post(() -> { dropHistory(); st.setText("Не получилось: " + e.getMessage()); }); return; }
                ui.post(() -> {
                    it.parts = tmp.parts; it.plan = tmp.plan; it.refineLevel = tmp.refineLevel;
                    it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart;
                    autoNozzles();
                    st.setText("Цветов: " + it.plan.groups.size() + ". Сопло для каждого цвета:");
                    fill[0].run();
                    changed();
                });
            });
        }));
        l.addView(rows);
        fill[0] = () -> {
            rows.removeAllViews();
            double all = 0;
            for (ColorPlan.Group g : it.plan.groups) all += g.amount;
            for (ColorPlan.Group g : it.plan.groups) {
                LinearLayout r = new LinearLayout(this);
                r.setGravity(Gravity.CENTER_VERTICAL);
                r.setPadding(0, px(8), 0, 0);
                View sw = new View(this);
                GradientDrawable d = shape(g.rgb != 0 ? g.rgb : 0xFF808080, 8);
                d.setStroke(px(1), 0xFF9AA0A6);
                sw.setBackground(d);
                r.addView(sw, new LinearLayout.LayoutParams(px(30), px(30)));
                TextView pc = text(String.format(Locale.ROOT, " %.0f%%", g.amount * 100 / Math.max(1e-9, all)), 13, T.fg, false);
                r.addView(pc, new LinearLayout.LayoutParams(px(48), -2));
                LinearLayout noz = new LinearLayout(this);
                for (int e = 0; e < 4; e++) {
                    final int ee = e;
                    TextView b = text(String.valueOf(e + 1), 15, g.ext == e ? T.on(T.accent) : T.fg, true);
                    b.setGravity(Gravity.CENTER);
                    GradientDrawable bg = shape(g.ext == e ? T.accent : 0xFF16283C, 8);
                    if (slotHas[e]) bg.setStroke(px(3), color(slotColor[e], 0xFF808080));
                    b.setBackground(bg);
                    b.setOnClickListener(v -> { pushHistory(); g.ext = ee; fill[0].run(); changed(); });
                    LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(px(40), px(36));
                    bp.setMargins(px(4), 0, 0, 0);
                    noz.addView(b, bp);
                }
                r.addView(noz);
                rows.addView(r);
            }
            TextView h = text("Рамка кнопки — цвет пластика в сопле. Одно сопло на два цвета — они напечатаются одним пластиком.", 12, T.dim, false);
            h.setPadding(0, px(8), 0, 0);
            rows.addView(h);
        };
        fill[0].run();
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        dlg[0] = new AlertDialog.Builder(this).setTitle("🎨 Цвета модели → сопла").setView(sv)
                .setPositiveButton("Готово", null)
                .setNegativeButton("Сопла авто", (d, w) -> autoDialog())
                .setNeutralButton("👁 Как выйдет", (d, w) -> previewLast()).show();
    }

    /** «〰 Края»: граница цвета из крупных треугольников — лесенкой; делим треугольники на границе и сглаживаем. */
    private void smoothEdges(Item it) {
        if (editor != null) closeEditor();
        boolean any = false;
        for (MeshIO.Mesh m : it.parts) any |= m.tc != null;
        if (!any) { toast("Деталь одного цвета — границ нет"); return; }
        info.setText("Сглаживаю границы цветов…");
        pushHistory();
        work.execute(() -> {
            Item tmp = it.copy();
            int add = 0;
            try {
                List<MeshIO.Mesh> np = new ArrayList<>();
                long tot = 0;
                for (MeshIO.Mesh m : it.parts) { np.add(Item.shallow(m)); tot += m.tris(); }
                long cap = Math.min(2_000_000L, tot * 3 + 200_000);
                for (MeshIO.Mesh m : np) add += Subdiv.refine(m, 2, (int) Math.max(m.tris(), cap * m.tris() / Math.max(1, tot)), 0.25, false);
                tmp.parts = np;
                tmp.plan = ColorPlan.build(np);
                for (int g = 0; g < tmp.plan.groups.size() && g < it.plan.groups.size(); g++)
                    for (ColorPlan.Group og : it.plan.groups) if (og.rgb == tmp.plan.groups.get(g).rgb) tmp.plan.groups.get(g).ext = og.ext;
                tmp.measure();
            } catch (Throwable e) {
                ui.post(() -> { dropHistory(); info.setText(e instanceof OutOfMemoryError ? "Не хватило памяти — модель и так очень подробная" : "Не получилось: " + e.getMessage()); });
                return;
            }
            final int added = add;
            ui.post(() -> {
                if (added == 0) { dropHistory(); info.setText("Границы уже тонкие — делить нечего"); toast("Границы уже тонкие"); return; }
                it.parts = tmp.parts; it.plan = tmp.plan;
                it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart;
                String msg = String.format(Locale.ROOT, "Границы сглажены: +%d мелких треугольников по краям цветов. ↶ — вернуть", added);
                info.setText(msg);
                toast("Границы сглажены");
                changed();
            });
        });
    }

    /** Самая большая текстура (px); при нехватке памяти — меньше. */
    static volatile int texMax = 4096;
    /** Треугольников всего, если модель не влезла в память с первого раза (облегчённое открытие). */
    static final int LITE_TRIS = 350_000;

    private void load(File f, String name) {
        String nm = name == null ? "модель" : name;
        info.setText("Читаю «" + nm + "»…");
        final int fk = forceK;
        work.execute(() -> {
            try { loadTry(f, nm, false, fk); }
            catch (OutOfMemoryError e) {                       // не влезла — освободить и открыть облегчённой (без потери формы на глаз)
                askColors = null;
                System.gc();
                ui.post(() -> info.setText("Модель очень большая — открываю облегчённой…"));
                int tm = texMax;
                try { texMax = 1024; loadTry(f, nm, true, fk); }
                catch (OutOfMemoryError e2) {
                    ui.post(() -> new AlertDialog.Builder(this).setTitle("Модель слишком большая для телефона")
                            .setMessage("Не хватило памяти даже на облегчённую модель. Закройте другие модели на столе (🗑) и попробуйте ещё раз, "
                                    + "или выгрузите модель с меньшим числом треугольников (в генераторе — «низкая/средняя детализация»).").setPositiveButton("Понятно", null).show());
                } catch (Throwable e2) {
                    ui.post(() -> { info.setText("Не получилось: " + e2.getMessage()); toast("Модель не открылась: " + e2.getMessage()); });
                } finally { texMax = tm; }
            } catch (Throwable e) {
                ui.post(() -> { info.setText("Не получилось: " + e.getMessage()); toast("Модель не открылась: " + e.getMessage()); });
            }
        });
    }

    /** Облегчить сетку до target треугольников (решёткой — мало памяти); цвета треугольников сохраняются. */
    static void lighten(MeshIO.Mesh m, int target) {
        if (m.tris() <= target) return;
        Object[] r = Item.simplify(m.v, m.t, target);
        int[] keep = (int[]) r[2];
        if (m.tc != null && keep != null) { int[] tc = new int[keep.length]; for (int i = 0; i < keep.length; i++) tc[i] = m.tc[keep[i]]; m.tc = tc; }
        m.v = (float[]) r[0]; m.t = (int[]) r[1];
        m.sampler = null; m.st = null; m.orig = null;
    }

    private void loadTry(File f, String nm, boolean lite, int fk) throws Exception {
        {
            {
                List<MeshIO.Mesh> ms = MeshIO.read(f, nm);
                long allTris = 0;
                for (MeshIO.Mesh m : ms) allTris += m.tris();
                final long liteFrom = lite ? allTris : 0;
                if (lite && allTris > LITE_TRIS) for (MeshIO.Mesh m : ms) lighten(m, (int) Math.max(200, LITE_TRIS * m.tris() / allTris));
                final String warn = MeshIO.warning;
                final int zipFiles = MeshIO.filesInZip;
                final int kColors;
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
                // у модели свои цвета (текстура, цвет вершин, цветной 3MF) — свести к числу заправленных сопел
                int loaded = 0;
                for (boolean h : slotHas) if (h) loaded++;
                int k = loaded == 0 ? 4 : loaded;
                if (fk > 0) { k = fk; forceK = 0; }
                kColors = k;
                StringBuilder colorNote = new StringBuilder();
                for (Item it : got) {
                    boolean colored = false;
                    for (MeshIO.Mesh m : it.parts) if (m.tc != null) colored = true;
                    boolean fromProject = false;
                    for (MeshIO.Mesh m : it.parts) if (m.extOf != null) fromProject = true;
                    if (colored && fromProject) {
                        Painter.quantize(it.parts, 4);
                        colorNote.append('p');
                    } else if (colored && lite) {
                        Painter.quantize(it.parts, k);
                        colorNote.append('c');
                    } else if (colored) {                             // как Bambu Studio: k цветов, очистка, тонкие границы
                        it.rawParts = new ArrayList<>();
                        for (MeshIO.Mesh m : it.parts) it.rawParts.add(Item.shallow(m));
                        try { it.prepareColors(k); colorNote.append('c'); askColors = it; }
                        catch (OutOfMemoryError oom) { it.rawParts = null; Painter.quantize(it.parts, k); colorNote.append('c'); }
                    }
                }
                boolean generated = nm.toLowerCase(Locale.ROOT).matches(".*\\.(glb|obj|zip)$");
                StringBuilder flipNote = new StringBuilder();
                for (Item it : got) {
                    if (generated && upsideDown(it.parts)) { it.pre = MeshIO.mul(new double[]{1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 0}, it.pre); flipNote.append(it.name); }
                    it.plan = ColorPlan.build(it.parts);
                    it.measure();
                    rr[0] += it.parts.size();
                }
                boolean is3mf = nm.toLowerCase(Locale.ROOT).endsWith(".3mf");
                String fileBase = nm.replaceAll("(?i)\\.(stl|3mf|glb|obj|zip)$", "");
                for (int gi = 0; gi < got.size(); gi++) {
                    Item it = got.get(gi);
                    boolean junk = it.name == null || it.name.isEmpty() || it.name.matches("(?i).*[0-9a-f]{8}-[0-9a-f]{4}.*") || it.name.length() > 40;
                    if (got.size() == 1 || junk) it.name = got.size() == 1 ? fileBase : fileBase + " " + (gi + 1);
                }
                Runnable body = () -> {
                    boolean keepPos = is3mf;                    // в проекте 3MF детали уже расставлены
                    boolean own = splitPlates;
                    splitPlates = false;
                    if (own) {                                   // каждая модель — на свой стол (очередь)
                        syncPlate();
                        for (int gi = 1; gi < got.size(); gi++) { List<Item> pl = new ArrayList<>(); plates.add(pl); Item it = got.get(gi); placeOn(it, pl); pl.add(it); }
                        Item first = got.get(0);
                        got.clear();
                        got.add(first);
                        renderPlates();
                    }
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
                    autoNozzles();
                    if (photoOpts != null && !got.isEmpty()) { applyPhotoOpts(got.get(0), photoOpts); photoOpts = null; }
                    for (Item it : got) {                                  // опора: маленькая — кайма, чтобы не оторвалась
                        double ba = it.baseArea();
                        if (ba < 80 && !"brim".equals(opt.adhesion)) {
                            opt.adhesion = "brim"; saveOptions(); renderSettings();
                            toast(String.format(Locale.ROOT, "У «%s» маленькая опора (%.0f мм²) — включил кайму, чтобы не оторвалась", it.name, ba));
                        }
                    }
                    if (askColors != null && got.contains(askColors)) { Item ac = askColors; askColors = null; ui.postDelayed(() -> colorsDialog(ac), 300); }
                    else if (colorNote.length() > 0) toast("Цвета взяты из модели и разложены по соплам");
                    else if (!warn.isEmpty()) new AlertDialog.Builder(this).setTitle("Цвета модели не прочитались")
                            .setMessage("Модель открылась одним цветом: " + warn + ".\n\nЧто сделать: сохраните модель как 3MF с покраской "
                                    + "(Flash Studio / Orca / Bambu) или GLB со встроенной текстурой PNG/JPG. Или покрасьте здесь: «Цвета» слева → «Варианты», «По фото», «Кисть».")
                            .setPositiveButton("Понятно", null).show();
                    if (liteFrom > LITE_TRIS) new AlertDialog.Builder(this).setTitle("Модель облегчена")
                            .setMessage(String.format(Locale.ROOT, "В модели %,d треугольников — в память телефона целиком не влезла. Открыл облегчённой: %,d тыс. "
                                    + "Для печати 3–5 см этого хватает, мелкие детали тоньше ~0,3 мм могут сгладиться.", liteFrom, LITE_TRIS / 1000))
                            .setPositiveButton("Понятно", null).show();
                    if (flipNote.length() > 0) toast("Модель лежала вверх дном — перевернул (кнопка «⤴ Перевернуть» на вкладке «Размер»)");
                    info.setText("«" + nm + "»: деталей " + got.size() + (rr[0] > got.size() ? ", частей " + rr[0] : "") + ". Двигайте пальцем, двумя — размер и поворот.");
                    if (own) toast("Модели разложены по столам: " + plates.size() + ". Переключение — внизу стола");
                    changed();
                };
                if (zipFiles > 1 && got.size() > 1) ui.post(() -> multiDialog(got, zipFiles, kColors, generated, body));
                else ui.post(body);
            }
        }
    }

    /** Одинаковые цвета разных деталей — в одно сопло; больше пластика — меньший номер сопла (не больше 4 сопел). */
    private void autoNozzles() { autoNozzles(-1); }

    /** «Цвета авто»: выбор правила и что получилось. */
    private void autoDialog() {
        boolean known = false;
        for (boolean h : slotHas) known |= h;
        String[] opts = known ? new String[]{"По цвету пластика в соплах (как подходит)", "Больше пластика — сопло 1"} : new String[]{"Больше пластика — сопло 1"};
        boolean finalKnown = known;
        new AlertDialog.Builder(this).setTitle("Разложить цвета по соплам")
                .setItems(opts, (d, w) -> {
                    pushHistory();
                    autoNozzles(finalKnown && w == 0 ? 0 : 1);
                    changed();
                    if (sel != null) {
                        StringBuilder sb = new StringBuilder();
                        for (ColorPlan.Group g : sel.plan.groups)
                            sb.append(String.format(Locale.ROOT, "%.0f%%→%d  ", g.amount / Math.max(1e-9, sel.plan.total) * 100, g.ext + 1));
                        info.setText("Сопла: " + sb.toString().trim());
                    }
                })
                .setNegativeButton("Отмена", null).show();
    }

    /** mode: -1 — как в файле (3MF из Flash Studio/Orca), иначе по пластику в соплах или по количеству; 0 — по цвету; 1 — по количеству. */
    private void autoNozzles(int mode) {
        // у деталей «Спектрум» головки = рецепты (физические сопла) — их не переставлять
        java.util.Map<ColorPlan.Group, Integer> keep = new java.util.HashMap<>();
        for (Item it : items) if (it.plan.spec != null) for (ColorPlan.Group g : it.plan.groups) keep.put(g, g.ext);
        autoNozzles0(mode);
        for (java.util.Map.Entry<ColorPlan.Group, Integer> e : keep.entrySet()) e.getKey().ext = e.getValue();
    }

    private void autoNozzles0(int mode) {
        if (mode == -1) {                                          // файл сам говорит, какой цвет каким соплом (как Flash Studio)
            boolean any = false;
            for (Item it : items) any |= applyFileNozzles(it);
            if (any) return;
        }
        int[] slotInts = new int[4];
        boolean known = false;
        for (int e = 0; e < 4; e++) { slotInts[e] = slotHas[e] ? color(slotColor[e], 0xFF808080) : 0; known |= slotHas[e]; }
        boolean anyColor = false;
        for (Item it : items) for (ColorPlan.Group g : it.plan.groups) if (g.rgb != 0) anyColor = true;
        if (known && anyColor && mode != 1) {                  // принтер сообщил, что заправлено: цвета → сопла с похожим пластиком
            for (Item it : items) {
                int[] ext = Agent.remap(it.plan.groups, slotInts);
                for (int i = 0; i < ext.length; i++) it.plan.groups.get(i).ext = ext[i];
            }
            return;
        }
        List<ColorPlan.Group> all = new ArrayList<>();
        for (Item it : items) all.addAll(it.plan.groups);
        List<int[]> keys = new ArrayList<>();                 // {цвет, индекс первой группы}
        List<Double> amt = new ArrayList<>();
        int[] keyOf = new int[all.size()];
        for (int i = 0; i < all.size(); i++) {
            ColorPlan.Group g = all.get(i);
            int found = -1;
            if (g.rgb != 0) for (int k = 0; k < keys.size(); k++) if (keys.get(k)[0] == g.rgb) found = k;
            if (found < 0) { keys.add(new int[]{g.rgb, i}); amt.add(0.0); found = keys.size() - 1; }
            keyOf[i] = found;
            amt.set(found, amt.get(found) + g.amount * Math.pow(itemOf(g).scale, 3));
        }
        Integer[] ord = new Integer[keys.size()];
        for (int i = 0; i < ord.length; i++) ord[i] = i;
        Arrays.sort(ord, (a, b) -> Double.compare(amt.get(b), amt.get(a)));
        int[] nozzle = new int[keys.size()];
        for (int r = 0; r < ord.length; r++) {
            int k = ord[r];
            if (r < 4) { nozzle[k] = r; continue; }
            int best = 0; double bd = 1e18;                    // пятый цвет и дальше — в сопло с самым похожим цветом
            for (int q = 0; q < 4; q++) {
                int c1 = keys.get(k)[0], c2 = keys.get(ord[q])[0];
                double d = ColorPlan.dist(ColorPlan.rgb(c1), ColorPlan.rgb(c2));
                if (d < bd) { bd = d; best = q; }
            }
            nozzle[k] = best;
        }
        for (int i = 0; i < all.size(); i++) all.get(i).ext = nozzle[keyOf[i]];
    }

    /** Сопла из самого файла (3MF Flash Studio/Orca/Bambu: номер пластика у раскраски и у частей). */
    private boolean applyFileNozzles(Item it) {
        java.util.Map<Integer, Integer> map = new java.util.HashMap<>();
        for (MeshIO.Mesh m : it.parts) if (m.extOf != null) map.putAll(m.extOf);
        if (map.isEmpty()) return false;
        for (ColorPlan.Group g : it.plan.groups) { Integer e = map.get(g.rgb); if (e != null && e >= 1 && e <= 4) g.ext = e - 1; }
        return true;
    }

    private Item itemOf(ColorPlan.Group g) {
        for (Item it : items) if (it.plan.groups.contains(g)) return it;
        return items.get(0);
    }

    private int firstSlot() {
        for (int i = 0; i < 4; i++) if (slotHas[i]) return i;
        return 0;
    }

    boolean fits(Item it) {
        double[] b = it.box();
        boolean purge = b[2] > 206 && b[1] < 14;               // линия прочистки сопла в правом переднем углу
        double m = towerLikely() ? 2 : 0.4;                    // без башни стол берёт 255 мм (проверено линейкой), с башней — запас 2 мм
        return b[0] >= m && b[1] >= m && b[2] <= BED - m && b[3] <= BED - m && it.h * it.scale <= MAX_H && !purge;
    }

    /** Будет ли башня очистки: больше одной головки и башню не отключили. */
    boolean towerLikely() {
        if (opt.noTower) return false;
        java.util.Set<Integer> ex = new java.util.HashSet<>();
        for (Item it : items) if (it.plan != null) for (ColorPlan.Group g : it.plan.groups) if (g.ext >= 0) ex.add(g.ext);
        return ex.size() > 1;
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

    // ------------------------------------------------------------------ столы и очередь
    private void syncPlate() { plates.set(plate, new ArrayList<>(items)); }

    private void renderPlates() {
        if (plateBar == null) return;
        plateBar.removeAllViews();
        for (int i = 0; i <= plates.size(); i++) {
            final int k = i;
            boolean add = i == plates.size();
            int n = add ? 0 : (i == plate ? items.size() : plates.get(i).size());
            TextView t = text(add ? "＋ стол" : (plates.size() == 1 ? "Стол 1" : "Стол " + (i + 1)) + (n > 0 && i != plate ? " ·" + n : ""), 12.5f,
                    i == plate ? T.on(T.accent) : T.dim, true);
            t.setPadding(px(10), px(5), px(10), px(5));
            if (i == plate) t.setBackground(shape(T.accent, 10));
            t.setOnClickListener(v -> { if (add) { syncPlate(); plates.add(new ArrayList<>()); switchPlate(plates.size() - 1); toast("Новый стол " + plates.size() + " — детали печатаются по очереди, после вашего подтверждения"); } else switchPlate(k); });
            if (!add) t.setOnLongClickListener(v -> { plateMenu(k); return true; });
            plateBar.addView(t);
        }
    }

    private void switchPlate(int np) {
        if (np == plate && plates.size() > 0) { renderPlates(); return; }
        if (editor != null) closeEditor();
        syncPlate();
        plate = np;
        items.clear();
        items.addAll(plates.get(np));
        undoStack.clear(); redoStack.clear(); updateUndo();       // история — у каждого стола своя, при смене начинается заново
        sel = items.isEmpty() ? null : items.get(0);
        bed.viewDirty = true;
        info.setText("Стол " + (np + 1) + (items.isEmpty() ? ": пусто — «＋ Модель» справа или перенесите деталь («Детали» → «→ Стол»)" : ": деталей " + items.size()));
        renderPlates();
        changed();
    }

    private void plateMenu(int k) {
        if (plates.size() <= 1) return;
        new AlertDialog.Builder(this).setTitle("Стол " + (k + 1))
                .setItems(new String[]{"Удалить стол (детали — на стол 1)", "Удалить стол вместе с деталями"}, (d, w) -> {
                    syncPlate();
                    List<Item> gone = plates.remove(k);
                    if (w == 0) { int to = k == 0 ? 0 : 0; plates.get(to).addAll(gone); }
                    int np = Math.min(plate, plates.size() - 1);
                    plate = -1;
                    items.clear();
                    switchPlateFresh(np);
                }).show();
    }

    private void switchPlateFresh(int np) {
        plate = np;
        items.clear();
        items.addAll(plates.get(np));
        undoStack.clear(); redoStack.clear(); updateUndo();
        sel = items.isEmpty() ? null : items.get(0);
        renderPlates();
        changed();
    }

    private void moveToPlate(Item it) {
        syncPlate();
        String[] opts = new String[plates.size() + 1];
        for (int i = 0; i < plates.size(); i++) opts[i] = "Стол " + (i + 1) + (i == plate ? " (этот)" : "") + " — деталей " + plates.get(i).size();
        opts[plates.size()] = "＋ Новый стол";
        new AlertDialog.Builder(this).setTitle("Перенести «" + it.name + "»").setItems(opts, (d, w) -> {
            if (w == plate) return;
            if (w == plates.size()) plates.add(new ArrayList<>());
            items.remove(it);
            syncPlate();
            List<Item> dst = plates.get(w);
            dst.add(it);
            placeOn(it, dst);
            undoStack.clear(); redoStack.clear(); updateUndo();
            sel = null;
            renderPlates();
            toast("«" + it.name + "» — на столе " + (w + 1));
            changed();
        }).show();
    }

    /** Место для детали на другом столе (не на текущем). */
    private void placeOn(Item it, List<Item> on) {
        List<Item> keep = new ArrayList<>(items);
        items.clear(); items.addAll(on); items.remove(it);
        place(it);
        items.clear(); items.addAll(keep);
    }

    private int filledPlates() { syncPlate(); int n = 0; for (List<Item> p : plates) if (!p.isEmpty()) n++; return n; }

    private List<String[]> queueOut;                              // нарезка всех столов: {файл, имя, секунды, граммы}
    private int queuePos;

    private void sliceAll(File engine) {
        syncPlate();
        queueOut = new ArrayList<>();
        queuePos = -1;
        nextPlateSlice(engine);
    }

    private void nextPlateSlice(File engine) {
        queuePos++;
        while (queuePos < plates.size() && plates.get(queuePos).isEmpty()) queuePos++;
        if (queuePos >= plates.size()) { finishQueue(); return; }
        switchPlateFresh(queuePos);
        for (Item it : items) if (!fits(it)) { queueOut = null; sel = it; changed(); toast("Стол " + (queuePos + 1) + ": «" + it.name + "» не помещается"); return; }
        for (int i = 0; i < items.size(); i++) for (int j = i + 1; j < items.size(); j++)
            if (overlaps(items.get(i).box(), items.get(j).box(), -1)) { queueOut = null; toast("Стол " + (queuePos + 1) + ": детали наезжают — нажмите «Разложить»"); return; }
        bed.post(() -> runSlice(engine));                          // после перерисовки — картинка стола для агента
    }

    private void finishQueue() {
        List<String[]> q = queueOut;
        queueOut = null;
        if (q == null || q.isEmpty()) return;
        StringBuilder s = new StringBuilder();
        long tot = 0;
        double g = 0;
        for (int i = 0; i < q.size(); i++) {
            long sec = Long.parseLong(q.get(i)[2]);
            tot += sec; g += Double.parseDouble(q.get(i)[3]);
            s.append(String.format(Locale.ROOT, "Стол %d: %d ч %02d мин, %.0f г\n", i + 1, sec / 3600, sec % 3600 / 60, Double.parseDouble(q.get(i)[3])));
        }
        s.append(String.format(Locale.ROOT, "\nВсего: %d ч %02d мин, %.0f г.\n\nПечать по очереди: стол 1 сразу, каждый следующий — когда прошлый закончится и вы подтвердите, что стол пустой.",
                tot / 3600, tot % 3600 / 60, g));
        String[] fs = new String[q.size()], ns = new String[q.size()];
        for (int i = 0; i < q.size(); i++) { fs[i] = q.get(i)[0]; ns[i] = q.get(i)[1]; }
        new AlertDialog.Builder(this).setTitle("Готово: столов " + q.size()).setMessage(s.toString())
                .setPositiveButton("▶ Печатать очередь", (d, w) -> { setResult(RESULT_OK, new Intent().putExtra(RES_QUEUE, fs).putExtra(RES_QUEUE_NAMES, ns)); finish(); })
                .setNeutralButton("👁 Стол 1", (d, w) -> showPreview(new File(fs[0]), ns[0], null))
                .setNegativeButton("Изменить", null).show();
    }

    /** Раскладка «полками» по габаритам сверху, всё вместе — по центру стола. Не влезает — пробует повернуть детали. */
    private void arrange(boolean tell) {
        if (!items.isEmpty()) pushHistory();
        if (items.isEmpty()) { if (tell) toast("На столе нет деталей"); return; }
        if (items.size() == 1) {
            Item it = items.get(0);
            double[] b = it.box();
            it.x += BED / 2 - (b[0] + b[2]) / 2; it.y += BED / 2 - (b[1] + b[3]) / 2;
            if (tell) toast(fits(it) ? "Одна деталь — поставил в центр стола" : "Деталь больше стола — уменьшите её");
            changed();
            return;
        }
        boolean ok = shelves();
        if (!ok) {                                             // длинной стороной вдоль X и ещё раз
            for (Item it : items) { double[] b = it.box(); if (b[3] - b[1] > b[2] - b[0]) it.rot = (it.rot + 90) % 360; }
            ok = shelves();
        }
        if (tell) toast(ok ? "Разложил деталей: " + items.size() : "Всё на один стол не помещается — уменьшите или уберите детали");
        changed();
    }

    private boolean shelves() {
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
            at[i] = new double[]{x + w / 2, y + d / 2};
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
        return ok;
    }

    void changed() {
        renderPlates();
        bed.invalidate();
        renderSel();
    }

    private int selTab = 1;                                        // 0 — цвета, 1 — размер и поворот, 2 — ещё
    // ---------- история: назад / вперёд для всего — место, размер, поворот, цвета, сопла, полость, редактор
    static final class Snap { final List<Item> items = new ArrayList<>(); final List<Object[]> st = new ArrayList<>(); }
    private final List<Snap> undoStack = new ArrayList<>(), redoStack = new ArrayList<>();
    private View undoBtn, redoBtn;

    private Snap snap() {
        Snap sn = new Snap();
        for (Item it : items) {
            sn.items.add(it);
            int[] ext = new int[it.plan.groups.size()];
            for (int i = 0; i < ext.length; i++) ext[i] = it.plan.groups.get(i).ext;
            int[][] tc = new int[it.parts.size()][];
            for (int p = 0; p < tc.length; p++) tc[p] = it.parts.get(p).tc;          // массивы не меняются на месте (копия при правке)
            sn.st.add(new Object[]{it.x, it.y, it.rot, it.scale, it.pre.clone(), it.cav == null ? null : it.cav.copy(), ext, tc, it.parts});
        }
        return sn;
    }

    void pushHistory() { pushSnap(snap()); }

    void pushSnap(Snap sn) {
        undoStack.add(sn);
        if (undoStack.size() > 30) undoStack.remove(0);
        redoStack.clear();
        trimHistory();
        updateUndo();
    }

    /** История не больше ~40 МБ цветов: у больших моделей каждый шаг держит свою копию — старые шаги уходят. */
    private void trimHistory() {
        java.util.Set<Object> seen = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        for (Item it : items) for (MeshIO.Mesh m : it.parts) { if (m.tc != null) seen.add(m.tc); seen.add(m.v); seen.add(m.t); }
        long bytes = 0, cap = Math.max(24L << 20, Runtime.getRuntime().maxMemory() / 8);   // сетки и цвета старых шагов
        for (int i = undoStack.size() - 1; i >= 0; i--) {
            for (Object[] o : undoStack.get(i).st) {
                for (int[] a : (int[][]) o[7]) if (a != null && seen.add(a)) bytes += a.length * 4L;
                @SuppressWarnings("unchecked") List<MeshIO.Mesh> ps = (List<MeshIO.Mesh>) o[8];
                for (MeshIO.Mesh m : ps) { if (seen.add(m.v)) bytes += m.v.length * 4L; if (seen.add(m.t)) bytes += m.t.length * 4L; }
            }
            if (bytes > cap && i < undoStack.size() - 2) {
                for (int k = 0; k <= i; k++) undoStack.remove(0);
                break;
            }
        }
    }

    /** Вернуть последнее сохранённое (действие не удалось). */
    void restoreLast() { if (!undoStack.isEmpty()) { restore(undoStack.remove(undoStack.size() - 1)); updateUndo(); } }

    void dropHistory() { if (!undoStack.isEmpty()) undoStack.remove(undoStack.size() - 1); updateUndo(); }

    private void restore(Snap sn) {
        items.clear();
        items.addAll(sn.items);
        for (int i = 0; i < sn.items.size(); i++) {
            Item it = sn.items.get(i);
            Object[] o = sn.st.get(i);
            boolean preChanged = !Arrays.equals(it.pre, (double[]) o[4]);
            it.x = (double) o[0]; it.y = (double) o[1]; it.rot = (double) o[2]; it.scale = (double) o[3];
            it.pre = ((double[]) o[4]).clone();
            it.cav = o[5] == null ? null : ((Cavity) o[5]).copy();
            @SuppressWarnings("unchecked") List<MeshIO.Mesh> sp = (List<MeshIO.Mesh>) o[8];
            if (sp != it.parts) {                                     // другие части (границы делили) — показ пересчитать
                if (editItem == it) closeEditor();
                it.parts = sp;
                preChanged = true;
            }
            int[][] tc = (int[][]) o[7];
            for (int p = 0; p < tc.length && p < it.parts.size(); p++) it.parts.get(p).tc = tc[p];
            it.plan = ColorPlan.build(it.parts);
            int[] ext = (int[]) o[6];
            if (ext.length == it.plan.groups.size()) for (int g = 0; g < ext.length; g++) it.plan.groups.get(g).ext = ext[g];
            if (preChanged) work.execute(() -> { Item tmp = it.copy(); tmp.measure(); ui.post(() -> { it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart; it.hull = tmp.hull; it.cx = tmp.cx; it.cy = tmp.cy; it.zmin = tmp.zmin; it.w = tmp.w; it.d = tmp.d; it.h = tmp.h; it.recolorPreview(); changed(); }); });
            else it.recolorPreview();
        }
        if (editItem != null && !items.contains(editItem)) closeEditor();
        if (sel != null && !items.contains(sel)) sel = null;
        bed.viewDirty = true;
        changed();
    }

    private void undoAct() {
        if (undoStack.isEmpty()) { toast("Отменять нечего"); return; }
        redoStack.add(snap());
        restore(undoStack.remove(undoStack.size() - 1));
        updateUndo();
    }

    private void redoAct() {
        if (redoStack.isEmpty()) { toast("Повторять нечего"); return; }
        undoStack.add(snap());
        restore(redoStack.remove(redoStack.size() - 1));
        updateUndo();
    }

    private void updateUndo() {
        if (undoBtn == null) return;
        undoBtn.setAlpha(undoStack.isEmpty() ? 0.35f : 1f);
        redoBtn.setAlpha(redoStack.isEmpty() ? 0.35f : 1f);
    }

    private PaintEditor editor;                                 // редактор покраски открыт
    private Item editItem;
    private int editTool, editColor;                            // 0 — кисть, 1 — палочка, 2 — контур
    private boolean wandRelief = true;
    private double brushMm = 3;
    private static final int[] FREE = {0xFFE53935, 0xFFFF8F00, 0xFFFDD835, 0xFF7CB342, 0xFF2E7D32, 0xFF00ACC1, 0xFF1E88E5, 0xFF5E35B1,
            0xFF8E24AA, 0xFFEC407A, 0xFFF8BBD0, 0xFFFFE0B2, 0xFF6D4C41, 0xFF9E9E9E, 0xFF212121, 0xFFFAFAFA};

    /** Цвета для редактора: цвета детали + пластик в соплах. */
    private List<Integer> editPalette() {
        List<Integer> l = new ArrayList<>();
        for (ColorPlan.Group g : editItem.plan.groups) if (g.rgb != 0 && !l.contains(g.rgb)) l.add(g.rgb);
        for (int e = 0; e < 4; e++) if (slotHas[e]) { int c = color(slotColor[e], 0); if (c != 0 && !l.contains(c)) l.add(c); }
        // любые цвета — для «🌈 Спектрум» (смешает из 4 пластиков); без спектрума похожие сольются до 4
        for (int c : FREE) if (!l.contains(c)) l.add(c);
        return l;
    }

    /** Новый цвет (пластик из сопла, которого ещё нет в детали) — добавить группу до первого мазка. */
    void ensureColor() {
        for (ColorPlan.Group g : editItem.plan.groups) if (g.rgb == editColor) return;
        // цвет появится после первого действия; группу пересоберём по факту (см. ACTION_UP)
    }

    private void openEditor(Item it) {
        int def = color(slotColor[0], 0xFF808080);
        editor = new PaintEditor(it, def);
        editItem = it;
        it.plan = ColorPlan.build(it.parts);
        it.recolorPreview();
        List<Integer> pal = editPalette();
        editColor = pal.isEmpty() ? def : pal.get(0);
        bed.zoom = 1;
        bed.viewDirty = true;
        editHint();
        renderSel();
        bed.invalidate();
        bed.prepareView();
    }

    private void editHint() {
        info.setText(editTool == 0 ? "Кисть: ведите пальцем · два пальца — поворот и приближение" : editTool == 1
                ? "Палочка: нажмите на элемент · два пальца — поворот и приближение" : editTool == 2 ? "Контур: обведите область · два пальца — поворот и приближение"
                : editTool == 3 ? "Пояс: проведите пальцем сверху вниз по детали — полоса по кругу на этой высоте"
                : "Удалить: нажмите на элемент (надпись, буква) — уберётся целиком; или обведите несколько");
    }

    private void closeEditor() {
        Item it = editItem;
        editor = null;
        editItem = null;
        it.plan = ColorPlan.build(it.parts);
        it.recolorPreview();
        info.setText(it.name + ": правка сохранена · «💾 Сохранить» — в файл 3MF");
        changed();
    }

    /** Компактная панель редактора: инструменты и «Готово» в одну строку, цвета, одна настройка инструмента. */
    private void renderEditor() {
        LinearLayout r1 = new LinearLayout(this);
        r1.setGravity(Gravity.CENTER_VERTICAL);
        String[] tools = {"🖌", "🪄", "➰", "↕", "🗑"};
        for (int i = 0; i < 5; i++) {
            final int k = i;
            TextView tb = text(tools[i], 20, T.fg, false);
            tb.setGravity(Gravity.CENTER);
            tb.setBackground(shape(i == editTool ? T.accent : T.seg, 12));
            tb.setOnClickListener(v -> { editTool = k; editHint(); renderSel(); });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(px(44), px(44));
            lp.setMargins(0, 0, px(4), 0);
            r1.addView(tb, lp);
        }
        Button done = btn("💾 Сохранить", T.accent, v -> { closeEditor(); toast("Правка сохранена. В файл — «💾 Сохранить» у детали"); });
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(0, px(44), 1);
        dl.setMargins(px(6), 0, 0, 0);
        r1.addView(done, dl);
        LinearLayout.LayoutParams r1p = new LinearLayout.LayoutParams(-1, -2);
        r1p.setMargins(0, px(6), 0, 0);
        selPanel.addView(r1, r1p);
        LinearLayout sw = new LinearLayout(this);                       // цвета: детали и пластик в соплах
        sw.setPadding(0, px(8), 0, 0);
        for (int c : editPalette()) {
            View d = new View(this);
            GradientDrawable g = shape(c, 15);
            g.setStroke(px(c == editColor ? 4 : 1), c == editColor ? T.accent : T.dim);
            d.setBackground(g);
            d.setOnClickListener(v -> { editColor = c; renderSel(); });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(px(32), px(32));
            lp.setMargins(0, 0, px(8), 0);
            sw.addView(d, lp);
        }
        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        hs.addView(sw);
        selPanel.addView(hs);
        if (editTool == 1) selPanel.addView(chips2(new String[]{"весь элемент рельефа", "пятно того же цвета"}, wandRelief ? 0 : 1, i -> wandRelief = i == 0));
        if (editTool == 0) {
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            TextView lbl = text(String.format(Locale.ROOT, "%.0f мм", brushMm), 12.5f, T.fg, false);
            r.addView(lbl, new LinearLayout.LayoutParams(px(46), -2));
            android.widget.SeekBar sb = new android.widget.SeekBar(this);
            sb.setMax(19);
            sb.setProgress((int) brushMm - 1);
            sb.setOnSeekBarChangeListener(new android.widget.SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(android.widget.SeekBar b, int v, boolean u) { brushMm = v + 1; lbl.setText(String.format(Locale.ROOT, "%.0f мм", brushMm)); }
                @Override public void onStartTrackingTouch(android.widget.SeekBar b) { }
                @Override public void onStopTrackingTouch(android.widget.SeekBar b) { }
            });
            r.addView(sb, new LinearLayout.LayoutParams(0, -2, 1));
            selPanel.addView(r);
        }
    }

    /** Строка «чипов» на тёмном фоне экрана нарезки. */
    private View chips2(String[] labels, int selected, Pick p) {
        LinearLayout r = new LinearLayout(this);
        r.setPadding(0, px(4), 0, 0);
        TextView[] tv = new TextView[labels.length];
        for (int i = 0; i < labels.length; i++) {
            final int k = i;
            tv[i] = text(labels[i], 12.5f, i == selected ? T.on(T.accent2) : T.fg, false);
            tv[i].setPadding(px(10), px(6), px(10), px(6));
            tv[i].setBackground(shape(i == selected ? T.accent2 : T.seg, 12));
            tv[i].setOnClickListener(v -> { p.on(k); renderSel(); });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(6), 0);
            r.addView(tv[i], lp);
        }
        return r;
    }

    /** Удалить элементы детали (отдельные «оболочки» — надпись, буквы), задетые seeds; слитое с моделью не трогаем. */
    private void deleteShells(Item it, List<Integer> seeds) {
        if (seeds.isEmpty()) { toast("Мимо — нажмите прямо на элемент"); return; }
        info.setText("Удаляю…");
        work.execute(() -> {
            List<MeshIO.Mesh> np = new ArrayList<>(it.parts);
            int removed = 0, refused = 0;
            java.util.Map<Integer, List<Integer>> byPart = new java.util.HashMap<>();
            for (int v : seeds) byPart.computeIfAbsent(v >>> 24, k -> new ArrayList<>()).add(v & 0xFFFFFF);
            for (java.util.Map.Entry<Integer, List<Integer>> e : byPart.entrySet()) {
                MeshIO.Mesh m = it.parts.get(e.getKey());
                int[] w = Topo.weld(m.v);
                int[] nb = Topo.neighbors(m.t, w, w[w.length - 1]);
                int nt = m.tris();
                int[] comp = new int[nt];
                java.util.Arrays.fill(comp, -1);
                boolean[] del = new boolean[nt];
                int[] stack = new int[nt];
                for (int s0 : e.getValue()) {
                    if (s0 >= nt || comp[s0] >= 0) continue;
                    int sp = 0, cnt = 0;
                    stack[sp++] = s0; comp[s0] = s0;
                    List<Integer> mem = new ArrayList<>();
                    while (sp > 0) { int t = stack[--sp]; mem.add(t); cnt++; for (int k = 0; k < 3; k++) { int u = nb[t * 3 + k]; if (u >= 0 && comp[u] < 0) { comp[u] = s0; stack[sp++] = u; } } }
                    if (cnt > nt * 0.4 && it.parts.size() == 1 || cnt == nt && it.parts.size() == 1) { refused++; continue; }   // это почти вся деталь — надпись слита с моделью
                    for (int t : mem) del[t] = true;
                }
                int keep = 0;
                for (boolean d : del) if (!d) keep++;
                if (keep == nt) continue;
                removed += nt - keep;
                MeshIO.Mesh c = new MeshIO.Mesh();
                c.name = m.name; c.group = m.group; c.color = m.color; c.extOf = m.extOf; c.v = m.v;
                c.t = new int[keep * 3];
                c.tc = m.tc == null ? null : new int[keep];
                int k = 0;
                for (int t = 0; t < nt; t++) if (!del[t]) { System.arraycopy(m.t, t * 3, c.t, k * 3, 3); if (c.tc != null) c.tc[k] = m.tc[t]; k++; }
                np.set(e.getKey(), keep == 0 ? null : c);
            }
            np.removeIf(java.util.Objects::isNull);
            final int fr = removed, ff = refused;
            if (removed == 0 || np.isEmpty()) { ui.post(() -> info.setText(ff > 0 ? "Это слито с моделью в одно целое — отдельно не удалить" : "Нечего удалять")); return; }
            Item tmp = it.copy();
            tmp.parts = np;
            tmp.plan = ColorPlan.build(np);
            for (ColorPlan.Group g : tmp.plan.groups) for (ColorPlan.Group og : it.plan.groups) if (og.rgb != 0 && og.rgb == g.rgb) g.ext = og.ext;
            tmp.measure();
            ui.post(() -> {
                pushHistory();
                closeEditor();
                it.parts = tmp.parts; it.plan = tmp.plan; it.rawParts = null;
                it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart;
                it.hull = tmp.hull; it.cx = tmp.cx; it.cy = tmp.cy; it.zmin = tmp.zmin; it.w = tmp.w; it.d = tmp.d; it.h = tmp.h;
                openEditor(it);
                editTool = 4; editHint(); renderSel();
                info.setText(String.format(Locale.ROOT, "Удалено: %d треуг.%s ↶ — вернуть", fr, ff > 0 ? " (кое-что слито с моделью — не тронуто)." : "."));
            });
        });
    }

    /** «✂ На части»: разрезать по узким местам, со встроенными шипами-ромбами; каждая часть — на свой стол. */
    private void splitDialog(Item it) {
        if (editor != null) closeEditor();
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(6), px(20), 0);
        l.addView(head("Как резать"));
        int[] dir = {0};
        l.addView(chips(new String[]{"вдоль (по длине)", "поперёк (верх и низ)"}, 0, i -> dir[0] = i));
        l.addView(head("Сколько частей"));
        int[] n = {3};
        l.addView(chips(new String[]{"2", "3", "4"}, 1, i -> n[0] = i + 2));
        Switch pins = new Switch(this);
        pins.setText("Встроенные шипы: на одной части выступ-ромб, в соседней гнездо — вставляются и разбираются");
        pins.setChecked(true);
        l.addView(pins);
        l.addView(head("Куда"));
        int[] where = {0};
        l.addView(chips(new String[]{"каждая на свой стол (надёжнее)", "все на этот стол"}, 0, i -> where[0] = i));
        android.widget.CheckBox fill = new android.widget.CheckBox(this);
        fill.setText("Заполнить каждый стол копиями своей части (все низы вместе, все верхи вместе — смены цвета делятся на всех)");
        fill.setTextColor(T.fg);
        fill.setChecked(true);
        l.addView(fill);
        TextView h = text("Режу по самым узким местам рядом с равными долями — не через купола и башни. Срез закрыт, шипы печатаются без поддержек. "
                + "Не понравится — ↶ вернёт целую модель.", 12.5f, T.dim, false);
        h.setPadding(0, px(8), 0, 0);
        l.addView(h);
        new AlertDialog.Builder(this).setTitle("✂ Разрезать на части").setView(l)
                .setPositiveButton("Разрезать", (d, w) -> {
                    info.setText("Режу на части…");
                    boolean withPins = pins.isChecked();
                    work.execute(() -> {
                        List<Item> got;
                        Split.Plan sp;
                        try {
                            sp = Split.plan(Split.local(it), n[0], dir[0] == 1);
                            got = Split.split(it, sp, withPins);
                        } catch (Throwable e) { ui.post(() -> info.setText(e instanceof OutOfMemoryError ? "Не хватило памяти для разреза" : "Не получилось разрезать: " + e.getMessage())); return; }
                        final Split.Plan fp = sp;
                        ui.post(() -> {
                            pushHistory();
                            items.remove(it);
                            if (where[0] == 0) {
                                syncPlate();
                                Item first = got.get(0);
                                items.add(first); place(first);
                                for (int i = 1; i < got.size(); i++) { List<Item> pl = new ArrayList<>(); plates.add(pl); Item x = got.get(i); placeOn(x, pl); pl.add(x); }
                                syncPlate();
                            } else { items.addAll(got); arrange(false); }
                            sel = got.get(0);
                            int copies = 0;
                            if (where[0] == 0 && fill.isChecked()) {                     // каждый стол — копиями своей части
                                syncPlate();
                                for (int pi = 0; pi < plates.size(); pi++) {
                                    List<Item> pl = plates.get(pi);
                                    if (pl.size() != 1 || !got.contains(pl.get(0))) continue;
                                    copies = Math.max(copies, fillPlate(pl, pl.get(0)));
                                }
                                items.clear(); items.addAll(plates.get(plate));
                            }
                            autoNozzles();
                            renderPlates();
                            if (copies > 1) toast("На каждом столе — по " + copies + " шт. своей части. «✂ Нарезать» → все столы");
                            info.setText(String.format(Locale.ROOT, "Разрезано на %d части%s%s", got.size(),
                                    withPins ? (fp.pins > 0 ? ", шипов " + fp.pins : ", шипы не поместились (тонкий срез)") : "",
                                    where[0] == 0 ? ". Столы — внизу; «✂ Нарезать» → все столы — очередь" : ""));
                            changed();
                        });
                    });
                })
                .setNegativeButton("Отмена", null).show();
    }

    /** Сколько копий детали влезает на стол pl (с запасом 5 мм, угол прочистки свободен); добавить их. Итог — штук на столе. */
    private int fillPlate(List<Item> pl, Item proto) {
        List<Item> keep = new ArrayList<>(items);
        items.clear(); items.addAll(pl);
        int added = 0;
        for (int k = 0; k < 60; k++) {
            Item c = proto.copy();
            items.add(c);
            place(c);
            boolean ok = fits(c);
            for (Item o : items) if (ok && o != c && overlaps(c.box(), o.box(), 3)) ok = false;
            if (!ok) { items.remove(c); break; }
            added++;
        }
        pl.clear(); pl.addAll(items);
        items.clear(); items.addAll(keep);
        return added + 1;
    }

    /** «📋 Заполнить стол»: копии выбранной детали, пока влезают. */
    private void fillDialog(Item it) {
        List<Item> test = new ArrayList<>(items);
        int max = fillPlate(test, it) - items.size() + 1;                    // сколько всего будет штук этой детали
        if (max <= 1) { toast("Больше копий не влезает — уменьшите деталь или освободите стол"); return; }
        new AlertDialog.Builder(this).setTitle("📋 Заполнить стол копиями")
                .setMessage("Влезает ещё " + (max - 1) + " шт. «" + it.name + "» (всего " + max + "). На многоцветной печати смены сопла и прочистка идут на слой, "
                        + "а не на деталь — на штуку выходит намного быстрее и дешевле.")
                .setPositiveButton("Заполнить", (d, w) -> { pushHistory(); syncPlate(); List<Item> pl = plates.get(plate); fillPlate(pl, it); items.clear(); items.addAll(pl); autoNozzles(); changed();
                    toast("На столе " + items.size() + " деталей. ✂ Нарезать — покажет время и пластик на весь стол"); })
                .setNegativeButton("Отмена", null).show();
    }

    /** «🎨 Варианты»: несколько готовых раскрасок картинками — нажал на понравившуюся, и она на детали (↶ — вернуть). */
    private void variantsDialog(Item it) {
        if (editor != null) closeEditor();
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(12), px(6), px(12), 0);
        TextView st = text("Готовлю варианты…", 13, T.dim, false);
        l.addView(st);
        LinearLayout grid = new LinearLayout(this);
        grid.setOrientation(LinearLayout.VERTICAL);
        ScrollView sv = new ScrollView(this);
        sv.addView(grid);
        l.addView(sv, new LinearLayout.LayoutParams(-1, -2));
        AlertDialog dlg = new AlertDialog.Builder(this).setTitle("🎨 Варианты покраски").setView(l).setNegativeButton("Закрыть", null).show();
        int[] pal = new int[4];
        for (int e = 0; e < 4; e++) pal[e] = slotHas[e] ? color(slotColor[e], 0) : 0;
        double az = bed.az, el = Math.max(15, bed.top ? 25 : bed.el);
        int sz = Math.max(160, Math.min(420, (getResources().getDisplayMetrics().widthPixels - px(80)) / 2));
        work.execute(() -> {
            List<Variants.V> vs;
            try {
                vs = Variants.build(it, pal);
                for (Variants.V v : vs) v.px = Variants.render(it, v.tc, sz, sz, az, el, 0xFFF1F3F4);
            } catch (Throwable e) {
                ui.post(() -> st.setText(e instanceof OutOfMemoryError ? "Не хватило памяти телефона на варианты" : "Не получилось: " + e.getMessage()));
                return;
            }
            ui.post(() -> {
                if (!dlg.isShowing()) return;
                st.setText("Нажмите на вариант — он ляжет на деталь. Сопла подберутся сами, ↶ — вернуть.");
                LinearLayout rowL = null;
                for (int i = 0; i < vs.size(); i++) {
                    Variants.V v = vs.get(i);
                    if (i % 2 == 0) { rowL = new LinearLayout(this); grid.addView(rowL); }
                    LinearLayout cell = new LinearLayout(this);
                    cell.setOrientation(LinearLayout.VERTICAL);
                    cell.setGravity(Gravity.CENTER_HORIZONTAL);
                    cell.setPadding(px(4), px(6), px(4), px(6));
                    android.widget.ImageView iv = new android.widget.ImageView(this);
                    iv.setImageBitmap(android.graphics.Bitmap.createBitmap(v.px, sz, sz, android.graphics.Bitmap.Config.ARGB_8888));
                    iv.setAdjustViewBounds(true);
                    cell.addView(iv, new LinearLayout.LayoutParams(-1, -2));
                    java.util.Set<Integer> cs = new java.util.HashSet<>();
                    for (int[] a : v.tc) for (int c : a) { cs.add(c); if (cs.size() > 9) break; }
                    cell.addView(text(v.name, 14, T.fg, true));
                    cell.addView(text(v.note + " · цветов " + (cs.size() > 9 ? "много" : String.valueOf(cs.size())), 12, T.dim, false));
                    cell.setOnClickListener(x -> { dlg.dismiss(); applyVariant(it, v); });
                    rowL.addView(cell, new LinearLayout.LayoutParams(0, -2, 1));
                }
            });
        });
    }

    private void applyVariant(Item it, Variants.V v) {
        pushHistory();
        for (int p = 0; p < it.parts.size() && p < v.tc.length; p++) it.parts.get(p).tc = v.tc[p];
        info.setText("Применяю «" + v.name + "»…");
        work.execute(() -> {
            ColorPlan np = ColorPlan.build(it.parts);
            ui.post(() -> {
                it.plan = np;
                it.recolorPreview();
                autoNozzles();
                info.setText("Покраска: «" + v.name + "». ↶ — вернуть, 👁 — как выйдет.");
                changed();
            });
        });
    }

    /** «✨ Довести»: цвет по рельефу, без пятен (в фоне), с отменой в редакторе. */
    private boolean refining;

    private void refineItem(Item it) {
        if (refining) { toast("Ещё довожу — подождите пару секунд"); return; }
        boolean any = false;
        for (MeshIO.Mesh m : it.parts) if (m.tc != null) any = true;
        if (!any) { toast("Деталь одного цвета — доводить нечего. Покрасьте по фото, в редакторе или выберите «🎨 Варианты»"); return; }
        refining = true;
        final int level = Math.min(3, it.refineLevel + 1);
        pushHistory();
        for (MeshIO.Mesh m : it.parts) if (m.tc != null) m.tc = m.tc.clone();   // история держит старые цвета
        info.setText("Довожу покраску…");
        work.execute(() -> {
            int n;
            ColorPlan np;
            try {
                n = Painter.refine(it.parts, level);
                np = ColorPlan.build(it.parts);
            } catch (Throwable e) {
                ui.post(() -> {
                    refining = false;
                    restoreLast();
                    info.setText(e instanceof OutOfMemoryError ? "Не хватило памяти телефона — уменьшите детализацию модели" : "Не получилось довести: " + e.getMessage());
                    changed();
                });
                return;
            }
            ui.post(() -> {
                refining = false;
                it.plan = np;
                it.recolorPreview();
                if (editor == null) autoNozzles();
                if (n == 0) dropHistory();
                int all = 0;
                for (MeshIO.Mesh m : it.parts) all += m.tris();
                it.refineLevel = level;
                String msg = n == 0 ? (level >= 3 ? "Уже очищено по максимуму. Дальше — «🎨 Варианты» или редактор ✏️" : "На этой ступени менять нечего — нажмите ещё раз, будет сильнее")
                        : String.format(Locale.ROOT, "Доведено (ступень %d из 3): перекрашено %.1f%% поверхности. %s ↶ — вернуть", level, n * 100.0 / Math.max(1, all),
                        level < 3 ? "Ещё нажатие — сильнее." : "");
                info.setText(msg);
                toast(msg);
                changed();
            });
        });
    }

    /**
     * «🌀 Спиннер»: кинетический топпер «печать в сборе» — подиум, ось на воротнике, ротор с ободом, декор; 4 цвета, без
     * поддержек и сборки. Все правила (зазор, 45°, стенки ≥ 1,2 мм) соблюдает генератор, здесь — только размеры.
     */
    private void spinnerDialog() {
        if (editor != null) closeEditor();
        Kinetic.Params kp = new Kinetic.Params();
        final double[] H = {20, 22, 25}, D = {16, 18, 20}, CL = {0.4, 0.35, 0.25};
        final int[] BL = {0, 4, 6, 8};
        final int[] pick = {2, 2, 0, 2};
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), px(4));
        TextView how = text("Вертушка печатается сразу в сборе: подиум стоит, ось с ротором крутится от щелчка пальцем. "
                + "Ось держится «ромбом»-воротником в канавке подиума — не выпадет. Все нависания ≤ 45°, поддержки не нужны.", 13, T.dim, false);
        l.addView(how);
        l.addView(text("Высота, мм", 14, T.fg, true));
        l.addView(chips(new String[]{"20", "22", "25"}, pick[0], i -> pick[0] = i));
        l.addView(text("Диаметр подиума, мм", 14, T.fg, true));
        l.addView(chips(new String[]{"16", "18", "20"}, pick[1], i -> pick[1] = i));
        l.addView(text("Зазор (под сопло)", 14, T.fg, true));
        l.addView(chips(new String[]{"0.40 — сопло 0.4", "0.35 — сопло 0.4, гладкий PETG", "0.25 — сопло 0.25"}, pick[2], i -> pick[2] = i));
        l.addView(text("Лопасти на роторе", 14, T.fg, true));
        l.addView(chips(new String[]{"нет (гироскоп)", "4", "6", "8"}, pick[3], i -> pick[3] = i));
        android.widget.CheckBox fine = new android.widget.CheckBox(this);
        fine.setText("Слой 0.12 мм, поддержки выкл. (для 2-сантиметровых деталей)");
        fine.setTextColor(T.fg);
        fine.setChecked(true);
        l.addView(fine);
        TextView tip = text("Цвета: подиум — сопло 1, ось — 2, ротор — 3, лопасти и шапочка — 4 (поменять можно в «🎨 Цвета»). "
                + "Башня очистки включается сама — она снимает каплю с сопла после смены, лицо фигурки останется чистым.", 12, T.dim, false);
        tip.setPadding(0, px(6), 0, 0);
        l.addView(tip);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🌀 Спиннер-топпер (печать в сборе)").setView(sv)
                .setNegativeButton("Отмена", null)
                .setPositiveButton("Создать", (d, w) -> {
                    kp.height = H[pick[0]]; kp.baseD = D[pick[1]]; kp.clearance = CL[pick[2]]; kp.blades = BL[pick[3]];
                    kp.nozzle = kp.clearance < 0.3 ? 0.25 : 0.4;
                    if (fine.isChecked()) { opt.layer = "0.12"; opt.support = "none"; saveOptions(); renderSettings(); }
                    makeSpinner(kp);
                }).show();
    }

    private void makeSpinner(Kinetic.Params kp) {
        info.setText("Строю спиннер…");
        work.execute(() -> {
            Kinetic.Result r;
            Item it = new Item();
            try {
                r = Kinetic.spinner(kp);
                for (int k = 0; k < r.parts.size(); k++) {                 // цвет части — пластик своего сопла
                    MeshIO.Mesh m = r.parts.get(k);
                    m.color = slotHas[k] ? color(slotColor[k], MeshIO.FALLBACK[k + 1]) : MeshIO.FALLBACK[k + 1];
                    m.group = 0;
                }
                it.name = String.format(Locale.ROOT, "Спиннер %.0f×%.0f", kp.baseD, kp.height);
                it.parts = r.parts;
                it.plan = ColorPlan.build(r.parts);
                for (int k = 0; k < r.parts.size(); k++) it.plan.groups.get(it.plan.partGroup[k]).ext = k;
                it.measure();
            } catch (Throwable e) { ui.post(() -> info.setText("Не получилось: " + e.getMessage())); return; }
            final String note = r.note;
            ui.post(() -> {
                pushHistory();
                items.add(it);
                place(it);
                sel = it;
                multiMode = false;
                info.setText("🌀 " + note);
                boolean pla = false;
                for (String m : opt.mats) pla |= "PLA".equals(m);
                new AlertDialog.Builder(this).setTitle("Спиннер готов")
                        .setMessage(note + "\n\nКак печатать:\n• слой 0.12 мм, поддержки выкл., скорость стенок не выше ~100 мм/с;"
                                + "\n• гладкий глянцевый PLA+ или PETG — меньше трение, крутится дольше;"
                                + "\n• после печати подержите подиум и щёлкните ротор: первые 2–3 оборота «срывают» волоски, дальше крутится легко."
                                + (pla ? "\n\n⚠ PLA: откройте переднюю дверцу и снимите верхнюю крышку — в закрытой камере мелкие детали поплывут." : ""))
                        .setPositiveButton("Понятно", null).show();
                changed();
            });
        });
    }

    /** Панель «☑ Несколько»: нажатие на деталь — отметить, палец по отмеченной — двигать все вместе. */
    private void renderMulti() {
        TextView t = text(multi.isEmpty() ? "☑ Нажимайте на детали — отмечу" : "☑ Отмечено " + multi.size() + " из " + items.size() + " · тяните — двигаются вместе", 12.5f, T.fg, true);
        t.setPadding(0, px(4), 0, px(2));
        selPanel.addView(t);
        boolean all = multi.size() == items.size();
        selPanel.addView(row(pbtn(all ? "Снять все" : "Все", T.btn, v -> { if (all) multi.clear(); else multi.addAll(items); renderSel(); bed.invalidate(); }),
                pbtn("По центру", T.btn, v -> centerSel()),
                pbtn("🗑 Удалить", multi.isEmpty() ? T.btn : T.danger, v -> { if (multi.isEmpty()) toast("Сначала отметьте детали"); else deleteItems(new ArrayList<>(multi)); })));
        selPanel.addView(row(pbtn("🔗 Объединить", T.btn, v -> mergeSelected()),
                pbtn("Отделить", T.btn, v -> { if (multi.size() != 1) toast("Отметьте одну деталь — она разделится на куски"); else separateItem(multi.iterator().next()); }),
                pbtn("💾 В 3MF", T.btn, v -> saveDialog(new ArrayList<>(multi.isEmpty() ? items : multi)))));
    }

    /** Убрать детали со стола (↶ — вернуть). */
    private void deleteItems(List<Item> del) {
        if (del.isEmpty()) return;
        Runnable go = () -> {
            pushHistory();
            items.removeAll(del);
            multi.removeAll(del);
            if (del.contains(sel)) sel = null;
            if (items.isEmpty()) multiMode = false;
            info.setText(del.size() == 1 ? "«" + del.get(0).name + "» удалена. ↶ — вернуть" : "Удалено деталей: " + del.size() + ". ↶ — вернуть");
            System.gc();
            changed();
        };
        if (del.size() == 1) { go.run(); return; }
        new AlertDialog.Builder(this).setTitle("Удалить " + del.size() + " дет.?").setMessage("Можно вернуть кнопкой ↶.")
                .setPositiveButton("Удалить", (d, w) -> go.run()).setNegativeButton("Отмена", null).show();
    }

    /** «✂ Отделить»: части детали (или отдельные куски одной сетки) → отдельные детали на тех же местах. */
    private void separateItem(Item it) {
        if (editor != null) closeEditor();
        info.setText("Разделяю «" + it.name + "»…");
        work.execute(() -> {
            List<Item> got;
            try { got = Item.separate(it); }
            catch (Throwable e) { ui.post(() -> info.setText(e instanceof OutOfMemoryError ? "Не хватило памяти, чтобы разделить" : "Не получилось: " + e.getMessage())); return; }
            ui.post(() -> {
                if (got.isEmpty()) {
                    info.setText("«" + it.name + "» — одно целое, отделять нечего. Разрезать — «Детали» → «✂ Разрезать»");
                    toast("Деталь — одно целое: отделять нечего");
                    return;
                }
                pushHistory();
                int at = Math.max(0, items.indexOf(it));
                items.remove(it);
                items.addAll(Math.min(at, items.size()), got);
                multi.clear();
                multiMode = true;                                    // сразу можно отметить ненужные и удалить
                sel = got.get(0);
                info.setText("«" + it.name + "» разделена на " + got.size() + " дет. Отметьте ненужные и «🗑 Удалить», или «☑ Несколько» внизу — закончить. ↶ — вернуть");
                changed();
            });
        });
    }

    /** «🔗 Объединить»: отмеченные детали → одна (двигается, режется и сохраняется вместе). */
    private void mergeSelected() {
        if (multi.size() < 2) { toast("Отметьте хотя бы две детали"); return; }
        List<Item> g = new ArrayList<>();
        for (Item it : items) if (multi.contains(it)) g.add(it);
        boolean pots = false;
        for (Item it : g) pots |= it.cav != null;
        info.setText("Объединяю…");
        final boolean fp = pots;
        work.execute(() -> {
            Item n;
            try { n = Item.merge(g); }
            catch (Throwable e) { ui.post(() -> info.setText(e instanceof OutOfMemoryError ? "Не хватило памяти, чтобы объединить" : "Не получилось: " + e.getMessage())); return; }
            ui.post(() -> {
                pushHistory();
                int at = items.indexOf(g.get(0));
                items.removeAll(g);
                items.add(Math.max(0, Math.min(at, items.size())), n);
                multi.clear();
                multiMode = false;
                sel = n;
                info.setText("Объединено: " + g.size() + " дет. → одна. ↶ — вернуть" + (fp ? " (полость горшка снята — задайте заново)" : ""));
                changed();
            });
        });
    }

    /** «💾 Сохранить»: деталь(и) в файл 3MF с цветами — открыть потом здесь или в Flash Studio / Orca / Bambu. */
    private void saveDialog(List<Item> list) {
        if (list.isEmpty()) return;
        if (editor != null) closeEditor();
        saveList = new ArrayList<>(list);
        String base = list.size() == 1 ? list.get(0).name : list.get(0).name + "_i_eshche_" + (list.size() - 1);
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/vnd.ms-package.3dmanufacturing-3dmodel+xml");
        i.putExtra(Intent.EXTRA_TITLE, SliceInfo.safeName(base.replaceAll("(?i)\\.(stl|3mf|glb|obj|zip)$", "")) + ".3mf");
        try { startActivityForResult(i, SAVE3MF); }
        catch (Exception e) { saveList = null; toast("Нет приложения для сохранения файлов"); }
    }

    private void writeSave(Uri u, List<Item> list) {
        info.setText("Сохраняю…");
        int[] slots = new int[4];
        for (int e = 0; e < 4; e++) slots[e] = slotHas[e] ? color(slotColor[e], 0xFFB0B0B0) : 0;
        work.execute(() -> {
            try (java.io.OutputStream os = getContentResolver().openOutputStream(u)) {
                if (os == null) throw new java.io.IOException("файл не открылся");
                Model3mf.write(new java.io.BufferedOutputStream(os, 1 << 16), list, slots);
                ui.post(() -> { info.setText("Сохранено в 3MF: " + list.size() + " дет. (с цветами)"); toast("Сохранено"); });
            } catch (Throwable e) {
                ui.post(() -> { info.setText("Не сохранилось: " + e.getMessage()); toast("Не сохранилось: " + e.getMessage()); });
            }
        });
    }

    // ---------------------------------------------------------------- панель инструментов поверх стола
    private android.widget.FrameLayout bedBoxV;
    private LinearLayout toolBar;
    private ScrollView toolScroll;
    private TextView countPill, multiChip;
    private Button goBtn;
    private static final String[][] TOOLS = {{"rotate", "Поворот"}, {"palette", "Цвета"}, {"size", "Размер"}, {"layers", "Детали"}, {"spark", "Фишки"}};
    private Item baItem; private double[] baPre; private List<MeshIO.Mesh> baParts; private double baVal;

    private static int blend(int a, int b, float k) {
        int r = 0;
        for (int s = 0; s < 32; s += 8) r |= Math.round(((a >>> s) & 255) * (1 - k) + ((b >>> s) & 255) * k) << s;
        return r;
    }

    private android.widget.FrameLayout.LayoutParams flp(int g, int l, int t, int r, int b) {
        android.widget.FrameLayout.LayoutParams p = new android.widget.FrameLayout.LayoutParams(-2, -2, g);
        p.setMargins(px(l), px(t), px(r), px(b));
        return p;
    }

    /** Круглая неоновая кнопка с линейной иконкой. */
    private android.widget.ImageView icoBtn(String ico, int col, boolean ring) {
        android.widget.ImageView iv = new android.widget.ImageView(this);
        iv.setImageDrawable(new NeonViews.Ico(ico, col));
        iv.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
        iv.setPadding(px(9), px(9), px(9), px(9));
        if (ring) {
            GradientDrawable g = new HudFrame();
            g.setShape(GradientDrawable.OVAL);
            g.setColor((col & 0x00FFFFFF) | 0x1A000000);
            g.setStroke(Math.max(1, px(1.5f)), (col & 0x00FFFFFF) | 0xAA000000);
            iv.setBackground(g);
        }
        return iv;
    }

    /** Кнопка правой колонки: кружок и подпись под ним. */
    private View roundBtn(String ico, String label, View.OnClickListener l) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setGravity(Gravity.CENTER_HORIZONTAL);
        c.setPadding(0, px(4), 0, px(4));
        android.widget.ImageView iv = icoBtn(ico, T.accent, true);
        GradientDrawable g = (GradientDrawable) iv.getBackground();
        g.setColor((T.bg2 & 0x00FFFFFF) | 0xE6000000);
        c.addView(iv, new LinearLayout.LayoutParams(px(44), px(44)));
        TextView t = text(label, 10, T.fg, false);
        t.setGravity(Gravity.CENTER);
        t.setShadowLayer(px(3), 0, 0, T.bg);
        c.addView(t, new LinearLayout.LayoutParams(px(64), -2));
        c.setOnClickListener(l);
        iv.setOnClickListener(l);
        return c;
    }

    private void tipOn(View v, String msg) { v.setOnLongClickListener(x -> { toast(msg); return true; }); }

    private void addMenu() {
        if (locked()) return;
        new AlertDialog.Builder(this).setTitle("Добавить на стол")
                .setItems(new String[]{"📂 Модель из файла (STL, 3MF, GLB, OBJ, ZIP)", "📷 3D-модель по фото", "🌀 Спиннер", "🌈 Спектрум — любой цвет из 4 пластиков", "🖼 Картина из фото (спектрум, лицом на стол)", "👕 Рисунок на одежду из картинки"}, (d, w) -> {
                    if (w == 0) addModel(); else if (w == 1) pickPhoto3d(); else if (w == 2) spinnerDialog(); else if (w == 3) openSpectrum();
                    else { Intent i = new Intent(Intent.ACTION_GET_CONTENT); i.setType("image/*"); startActivityForResult(i, w == 4 ? PICTURE : CLOTH); }
                }).show();
    }

    // ------------------------------------------------------------------ «Спектрум»
    private boolean[] spectrumHas() {
        boolean any = false;
        for (boolean h : slotHas) any |= h;
        return any ? slotHas.clone() : null;                       // принтер не сказал, что заправлено — считаем, что всё
    }

    /** Цвета пластиков спектрума — из того, что сейчас в головках (иначе тело может взяться старым пластиком). */
    /** Цвет и марка пластика головки вручную (если принтер не знает или заправили другую катушку). */
    private void editSlot(int e, GradientDrawable dotBg, TextView lbl) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), px(4));
        android.widget.GridLayout grid = new android.widget.GridLayout(this);
        grid.setColumnCount(4);
        final String[] pick = {slotColor[e]};
        TextView cur = text("Выбран: " + Spectrum.SPOOL_NAMES[nearestSpool(color(slotColor[e], Color.GRAY))], 14, T.fg, true);
        for (int i = 0; i < Spectrum.SPOOL_RGB.length; i++) {
            final int k = i;
            TextView c = text(Spectrum.SPOOL_NAMES[i], 11, Colors.lab(Spectrum.SPOOL_RGB[i])[0] > 60 ? Color.BLACK : Color.WHITE, false);
            c.setGravity(Gravity.CENTER);
            c.setBackground(shape(Spectrum.SPOOL_RGB[i], 10));
            c.setOnClickListener(v -> { pick[0] = String.format(Locale.ROOT, "#%06X", Spectrum.SPOOL_RGB[k] & 0xFFFFFF); cur.setText("Выбран: " + Spectrum.SPOOL_NAMES[k]); });
            android.widget.GridLayout.LayoutParams gp = new android.widget.GridLayout.LayoutParams();
            gp.width = px(70); gp.height = px(40); gp.setMargins(px(3), px(3), px(3), px(3));
            grid.addView(c, gp);
        }
        l.addView(grid);
        l.addView(cur);
        EditText hex = new EditText(this);
        hex.setHint("или свой цвет: #RRGGBB");
        hex.setSingleLine(true);
        l.addView(hex);
        EditText brand = new EditText(this);
        brand.setHint("Марка (например: eSUN PETG, Bambu, Creality)");
        brand.setText(prefs.getString("slotBrand" + e, ""));
        brand.setSingleLine(true);
        l.addView(brand);
        new AlertDialog.Builder(this).setTitle("Головка " + (e + 1) + " — какой пластик").setView(l)
                .setPositiveButton("Сохранить", (d, w) -> {
                    String h = hex.getText().toString().trim();
                    if (h.matches("#?[0-9A-Fa-f]{6}")) pick[0] = h.startsWith("#") ? h : "#" + h;
                    slotColor[e] = pick[0]; opt.colors[e] = pick[0]; slotHas[e] = true;
                    String b = brand.getText().toString().trim();
                    prefs.edit().putString("slotOv" + e, pick[0]).putString("slotBrand" + e, b).putString("slotMat" + e, opt.mats[e]).apply();
                    dotBg.setColor(color(pick[0], Color.GRAY));
                    lbl.setText((e + 1) + (b.isEmpty() ? "" : "\n" + b));
                    syncInks();
                    changed();
                })
                .setNeutralButton("Как в принтере", (d, w) -> {
                    prefs.edit().remove("slotOv" + e).remove("slotMat" + e).remove("slotBrand" + e).apply();
                    toast("Головка " + (e + 1) + ": снова как сообщает принтер — откройте нарезку заново");
                })
                .setNegativeButton("Отмена", null).show();
    }

    private static int nearestSpool(int c) {
        double[] l = Colors.lab(c);
        int b = 0; double bd = 1e18;
        for (int i = 0; i < Spectrum.SPOOL_RGB.length; i++) {
            double[] q = Colors.lab(Spectrum.SPOOL_RGB[i]);
            double d = (l[0] - q[0]) * (l[0] - q[0]) + (l[1] - q[1]) * (l[1] - q[1]) + (l[2] - q[2]) * (l[2] - q[2]);
            if (d < bd) { bd = d; b = i; }
        }
        return b;
    }

    private int[] syncInks() {
        int[] ink = Spectrum.ink.clone();
        for (int e = 0; e < 4; e++) if (slotHas[e] || slotColor[e] != null && !slotColor[e].isEmpty()) ink[e] = color(slotColor[e], ink[e]);
        Spectrum.setInks(ink);
        return ink;
    }

    private void openSpectrum() {
        int[] ink = syncInks();
        startActivityForResult(new Intent(this, SpectrumActivity.class).putExtra("ink", ink).putExtra("has", spectrumHas()), SPECTRUM);
    }

    private void spectrumAct(String act) {
        if ("plate".equals(act)) {
            info.setText("Строю пластину спектрума…");
            work.execute(() -> {
                Item it = Spectrum.plate();
                try { it.measure(); } catch (Throwable e) { ui.post(() -> info.setText("Не получилось: " + e.getMessage())); return; }
                ui.post(() -> {
                    pushHistory();
                    items.add(it);
                    place(it);
                    sel = it;
                    multiMode = false;
                    opt.layer = "0.12"; saveOptions(); renderSettings();
                    info.setText("🌈 Пластина спектрума: 64 квадрата, слой 0.12");
                    changed();
                    new AlertDialog.Builder(this).setTitle("🌈 Калибровочная пластина")
                            .setMessage("64 квадрата 10×10 мм — все рецепты (снизу, середина, снаружи) из 4 головок, тело — самым светлым пластиком. "
                                    + "Маленький кубик-метка стоит слева от квадрата №1.\n\nПосле печати: положите пластину на ровный дневной свет "
                                    + "(без бликов), откройте ⊕ → 🌈 Спектрум → «2️⃣ Снять пластину» и отметьте 4 угловых квадрата.")
                            .setPositiveButton("Понятно", null).show();
                });
            });
            return;
        }
        if ("apply".equals(act)) {
            Item it = sel;
            if (it == null) { toast("Сначала выберите деталь на столе (нажмите на неё), потом 🌈 → «3️⃣ Раскрасить»"); return; }
            pushHistory();
            info.setText("Подбираю рецепты цветов…");
            syncInks();
            boolean[] has = spectrumHas();
            work.execute(() -> {
                int n;
                try { n = Spectrum.apply(it, has); it.measure(); } catch (Throwable e) { ui.post(() -> info.setText("Не получилось: " + e.getMessage())); return; }
                final int k = n;
                ui.post(() -> {
                    if (!"0.12".equals(opt.layer) && !"0.08".equals(opt.layer)) { opt.layer = "0.12"; saveOptions(); renderSettings(); }
                    info.setText("🌈 Спектрум: " + k + " оттенков" + (Spectrum.calibrated() ? " (по вашей пластине)" : " (по расчёту)"));
                    changed();
                    if (k == 0) toast("У детали нет цветов (одноцветная) — будет белой. Раскрасьте её или загрузите цветную модель (3MF, GLB с текстурой).");
                    else new AlertDialog.Builder(this).setTitle("🌈 Деталь раскрашена спектром")
                            .setMessage("Цвета модели → " + k + " рецептов из 4 пластиков: под поверхностью 3 слоя по 0,4 мм, тело — самым светлым. "
                                    + "На экране видно только наружный слой — настоящий цвет получится смешением слоёв."
                                    + (Spectrum.calibrated() ? "" : "\n\n⚠ Пластина ещё не снята — цвета по расчёту. Для точности: 🌈 → пластина → фото.")
                                    + "\n\nСлой 0.12. Если поменяете цвета детали — снова 🌈 → «3️⃣ Раскрасить».")
                            .setPositiveButton("Понятно", null).show();
                });
            });
        }
    }

    /** Рисунок на одежду: ширина и толщина на выбор; потом передвиньте его на столе туда, где будет ткань. */
    private void clothDialog(Uri u) {
        String[] sizes = {"5 см", "8 см", "10 см", "15 см", "20 см"};
        int[] mm = {50, 80, 100, 150, 200};
        String[] th = {"0.6 мм — мягко, гнётся с тканью", "1.0 мм — обычно", "1.5 мм — объёмно"};
        double[] tv = {0.6, 1.0, 1.5};
        new AlertDialog.Builder(this).setTitle("👕 Ширина рисунка").setItems(sizes, (d, w) ->
                new AlertDialog.Builder(this).setTitle("👕 Толщина рисунка").setItems(th, (d2, k) -> {
                    info.setText("Строю рисунок…");
                    work.execute(() -> {
                        try {
                            android.graphics.Bitmap b;
                            try (InputStream in = getContentResolver().openInputStream(u)) { b = android.graphics.BitmapFactory.decodeStream(in); }
                            if (b == null) throw new java.io.IOException("картинка не читается");
                            int pw = Math.min(400, mm[w] * 2), ph = Math.max(1, Math.round((float) pw * b.getHeight() / b.getWidth()));
                            if (ph > 400) { pw = Math.max(1, pw * 400 / ph); ph = 400; }
                            double pxmm = mm[w] / (double) pw;
                            android.graphics.Bitmap s = android.graphics.Bitmap.createScaledBitmap(b, pw, ph, true);
                            int[] px = new int[pw * ph];
                            s.getPixels(px, 0, pw, 0, 0, pw, ph);
                            Item it = Fabric.item(Fabric.mask(px, pw, ph), pw, ph, pxmm, tv[k], "Рисунок " + Math.round(pw * pxmm) + "×" + Math.round(ph * pxmm) + " мм");
                            it.measure();
                            ui.post(() -> {
                                pushHistory();
                                items.add(it); place(it); sel = it; multiMode = false;
                                if (opt.fabric <= 0) opt.fabric = 0.5;
                                opt.layer = "0.2"; opt.support = "none"; saveOptions(); renderSettings();
                                info.setText("👕 Рисунок на ткань: толщина ткани " + opt.fabric + " мм (Настройки → «Печать на ткани»)");
                                changed();
                                new AlertDialog.Builder(this).setTitle("👕 Печать на одежде")
                                        .setMessage("1. Передвиньте рисунок на столе туда, где будет нужное место ткани.\n"
                                                + "2. В настройках «Печать на ткани» выберите толщину ткани (сейчас " + opt.fabric + " мм).\n"
                                                + "3. Запустите печать на ПУСТОМ столе: принтер прогреется, проведёт полосу прочистки и остановится на 3 мин — голова уедет назад.\n"
                                                + "4. За это время положите ткань гладко, без складок, ОДНИМ слоем: у футболки на стол — только нужная сторона, вторую отверните наружу. "
                                                + "Прижмите канцелярскими зажимами по краям стола.\n"
                                                + "5. Печать пойдёт сама: первый слой горячее на 10°, медленно и без обдува — пластик впаивается в волокна.\n\n"
                                                + "Лучше всего держится на хлопке и смесовой ткани. Один цвет — надёжнее (башни очистки на ткани нет). "
                                                + "Стирать — наизнанку, в холодной воде, не гладить по рисунку.")
                                        .setPositiveButton("Понятно", null).show();
                            });
                        } catch (Throwable e) { ui.post(() -> info.setText("Не получилось: " + e.getMessage())); }
                    });
                }).show()).show();
    }

    /** Картина: ширина на выбор, пиксель 1 мм (сопло 0,4 — мельче не различить), толщина 2,4 мм. */
    private void pictureDialog(Uri u) {
        String[] sizes = {"10 см", "15 см", "20 см"};
        int[] mm = {100, 150, 200};
        String[] modes = {"Точками — для обычного (непрозрачного) пластика", "Слоями 0,12 мм (по ТЗ) — лицом вверх, на светлой подложке"};
        syncInks();
        String[] bodies = new String[4];
        Spectrum.bodyOverride = -1;
        int auto = Spectrum.white();
        for (int e = 0; e < 4; e++) bodies[e] = "Головка " + (e + 1) + " · " + Spectrum.SPOOL_NAMES[nearestSpool(Spectrum.ink[e])] + (e == auto ? " — самая светлая (советую)" : "");
        new AlertDialog.Builder(this).setTitle("🖼 Как смешивать цвета").setItems(modes, (d0, mode) ->
        new AlertDialog.Builder(this).setTitle("🖼 Подложка — чем печатать тело (лучше белым)").setItems(bodies, (db, body) ->
        new AlertDialog.Builder(this).setTitle("🖼 Ширина картины").setItems(sizes, (d, w) -> {
            Spectrum.bodyOverride = body;
            info.setText("Строю картину…");
            syncInks();
            boolean[] has = spectrumHas();
            work.execute(() -> {
                try {
                    android.graphics.Bitmap b;
                    try (InputStream in = getContentResolver().openInputStream(u)) { b = android.graphics.BitmapFactory.decodeStream(in); }
                    if (b == null) throw new java.io.IOException("картинка не читается");
                    int pw = mm[w], ph = Math.max(1, Math.round((float) pw * b.getHeight() / b.getWidth()));
                    if (ph > 200) { pw = Math.max(1, pw * 200 / ph); ph = 200; }
                    android.graphics.Bitmap s = android.graphics.Bitmap.createScaledBitmap(b, pw, ph, true);
                    int[] px = new int[pw * ph];
                    s.getPixels(px, 0, pw, 0, 0, pw, ph);
                    if (mode == 0) Spectrum.dither(px, pw, ph, has);
                    Item it = Spectrum.picture(px, pw, ph, 1.0, mode == 0 ? 2.4 : 2.41, "Картина " + pw + "×" + ph + " мм", mode == 1);
                    int k = Spectrum.apply(it, has);
                    final int bodyHead = Spectrum.white() + 1;
                    Spectrum.bodyOverride = -1;
                    if (mode == 1) it.plan.band = Spectrum.THIN;                  // слоями: тонкие слои 0.12 сверху на белой подложке
                    it.measure();
                    ui.post(() -> {
                        pushHistory();
                        items.add(it); place(it); sel = it; multiMode = false;
                        opt.layer = "0.12"; saveOptions(); renderSettings();
                        info.setText("🖼 Картина: " + k + " оттенков из 4 пластиков, слой 0.12 · подложка — головка " + bodyHead);
                        changed();
                        new AlertDialog.Builder(this).setTitle("🖼 Картина готова к нарезке")
                                .setMessage((mode == 1 ? "Печатается лицом вверх: светлая подложка, сверху 3 тонких слоя по 0,12 мм — нижние просвечивают сквозь верхние. Все смены цвета — в последних 0,36 мм. " : "Печатается лицом вниз, на стекле: лицо выйдет гладким и блестящим. Все смены цвета — только в первых 1,2 мм, ")
                                        + (mode == 1 ? "" : "дальше — задник одним пластиком, поэтому быстро.") + "\n\nПервый слой должен лечь идеально: стол чистый, без отпечатков пальцев. "
                                        + "После печати дайте столу остыть — картина отстанет сама." + (Spectrum.calibrated() ? "" : "\n\n⚠ Цвета по расчёту: для точности снимите пластину 🌈 Спектрума."))
                                .setPositiveButton("Понятно", null).show();
                    });
                } catch (Throwable e) { ui.post(() -> info.setText("Не получилось: " + e.getMessage())); }
            });
        }).show()).show()).show();
    }

    private void centerSel() {
        if (locked()) return;
        List<Item> l = new ArrayList<>();
        if (multiMode && !multi.isEmpty()) l.addAll(multi); else if (sel != null) l.add(sel);
        if (l.isEmpty()) { if (items.isEmpty()) toast("Стол пуст"); else toast("Нажмите на деталь — поставлю её в центр"); return; }
        pushHistory();
        double cx = 0, cy = 0;
        for (Item it : l) { cx += it.x; cy += it.y; }
        cx /= l.size(); cy /= l.size();
        for (Item it : l) { it.x += BED / 2 - cx; it.y += BED / 2 - cy; }
        changed();
    }

    private double baseAreaCached(Item it) {
        if (baItem != it || baPre != it.pre || baParts != it.parts) { baItem = it; baPre = it.pre; baParts = it.parts; baVal = it.baseArea(); }
        return baVal;
    }

    /** Видимость частей экрана по состоянию: выбрана деталь, «Несколько», редактор покраски. */
    private void layoutMode() {
        if (toolBar == null) return;
        boolean ed = editor != null, has = sel != null && items.contains(sel);
        // левая полоса инструментов
        toolBar.removeAllViews();
        boolean showTools = has && !ed && !multiMode;
        toolBar.setVisibility(showTools ? View.VISIBLE : View.GONE);
        if (showTools) for (int i = 0; i < TOOLS.length; i++) {
            if (locked() && i != 1) continue;
            final int k = i;
            boolean on = selTab == i;
            LinearLayout b = new LinearLayout(this);
            b.setOrientation(LinearLayout.VERTICAL);
            b.setGravity(Gravity.CENTER_HORIZONTAL);
            b.setPadding(px(2), px(6), px(2), px(5));
            if (on) b.setBackground(shape((T.accent & 0x00FFFFFF) | 0x33000000, 12));
            android.widget.ImageView iv = new android.widget.ImageView(this);
            iv.setImageDrawable(new NeonViews.Ico(TOOLS[i][0], on ? T.accent : T.fg));
            iv.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
            b.addView(iv, new LinearLayout.LayoutParams(px(22), px(22)));
            TextView t = text(TOOLS[i][1], 9.5f, on ? T.accent : T.dim, on);
            t.setGravity(Gravity.CENTER);
            b.addView(t, new LinearLayout.LayoutParams(px(54), -2));
            b.setOnClickListener(v -> { selTab = selTab == k ? -1 : k; renderSel(); });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, i == 0 ? 0 : px(2), 0, 0);
            toolBar.addView(b, lp);
        }
        // плавающая панель
        boolean panel = selPanel.getChildCount() > 0;
        toolScroll.setVisibility(panel ? View.VISIBLE : View.GONE);
        android.widget.FrameLayout.LayoutParams pl = (android.widget.FrameLayout.LayoutParams) toolScroll.getLayoutParams();
        int sw = getResources().getDisplayMetrics().widthPixels;
        if (ed || multiMode) {                                    // редактор и «Несколько» — снизу во всю ширину
            pl.gravity = Gravity.BOTTOM | Gravity.START;
            pl.width = -1;
            pl.setMargins(px(8), 0, px(8), px(ed ? 8 : 52));
        } else {
            pl.gravity = Gravity.TOP | Gravity.START;
            pl.width = Math.min(px(320), sw - px(24) - px(70) - px(70));
            pl.setMargins(px(70), px(48), 0, 0);
        }
        toolScroll.setLayoutParams(pl);
        // правая колонка, низ стола, настройки и «Нарезать»
        addRow.setVisibility(!locked() && !ed && !multiMode ? View.VISIBLE : View.GONE);
        plateBar.setVisibility(!locked() && !ed ? View.VISIBLE : View.GONE);
        bottomBar.setVisibility(ed ? View.GONE : View.VISIBLE);
        multiChip.setVisibility(locked() || items.isEmpty() ? View.GONE : View.VISIBLE);
        multiChip.setText(multiMode ? "☑ Несколько" : "☐ Несколько");
        multiChip.setTextColor(multiMode ? T.on(T.accent) : T.fg);
        multiChip.setBackground(shape(multiMode ? T.accent : T.seg, 14));
        countPill.setText(items.isEmpty() ? "Стол пуст · «＋ Модель» справа"
                : multiMode ? "Отмечено " + multi.size() + " из " + items.size() + " · тяните вместе"
                : has ? "Деталей: " + items.size() + " · двигайте пальцем" : "Деталей: " + items.size() + " · нажмите на деталь");
        settingsLine.setVisibility(ed ? View.GONE : View.VISIBLE);
        goBtn.setVisibility(ed ? View.GONE : View.VISIBLE);
        goBtn.setText(goLabel());
    }

    /** «✂ Нарезать (1–3 PETG)»: какие сопла и пластик пойдут в печать. */
    private String goLabel() {
        java.util.TreeSet<Integer> ex = new java.util.TreeSet<>();
        for (Item it : items) for (ColorPlan.Group g : it.plan.groups) ex.add(g.ext);
        if (opt.bands != null) for (double[] bd : opt.bands) ex.add((int) bd[1]);
        if (ex.isEmpty()) return "✂ Нарезать";
        java.util.LinkedHashSet<String> m = new java.util.LinkedHashSet<>();
        for (int e : ex) if (e >= 0 && e < 4) m.add(opt.mats[e]);
        String n;
        if (ex.size() == 1) n = String.valueOf(ex.first() + 1);
        else if (ex.last() - ex.first() + 1 == ex.size()) n = (ex.first() + 1) + "–" + (ex.last() + 1);
        else { StringBuilder sb = new StringBuilder(); for (int e : ex) sb.append(sb.length() > 0 ? "," : "").append(e + 1); n = sb.toString(); }
        return "✂ Нарезать  (" + n + " · " + String.join("/", m) + ")";
    }

    private TextView panelHead(String s, boolean close) {
        TextView t = text(s, 14, T.fg, true);
        t.setPadding(0, px(4), 0, px(2));
        if (close) {
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
            TextView x = text("✕", 16, T.dim, false);
            x.setPadding(px(10), px(2), px(2), px(2));
            x.setOnClickListener(v -> { selTab = -1; renderSel(); });
            r.addView(x);
            selPanel.addView(r);
        } else selPanel.addView(t);
        return t;
    }

    private Button pbtn(String s, int color, View.OnClickListener l) {
        Button b = btn(s, color, l);
        b.setTextSize(12.5f);
        b.setMinHeight(px(38)); b.setMinimumHeight(px(38));
        return b;
    }

    /** Пересчитать цвета детали на k штук (из исходных цветов модели). */
    private void recolorK(Item it, int k) {
        info.setText("Пересчитываю на " + k + " цв.…");
        pushHistory();
        work.execute(() -> {
            Item tmp = it.copy();
            try { tmp.prepareColors(k); tmp.plan = ColorPlan.build(tmp.parts); tmp.measure(); }
            catch (Throwable e) { ui.post(() -> { dropHistory(); info.setText("Не получилось: " + e.getMessage()); }); return; }
            ui.post(() -> {
                it.parts = tmp.parts; it.plan = tmp.plan; it.refineLevel = tmp.refineLevel; it.speckle = tmp.speckle;
                it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart;
                autoNozzles();
                info.setText(it.name + ": цветов " + it.plan.groups.size());
                changed();
            });
        });
    }

    private void renderSel() {
        selPanel.removeAllViews();
        multi.retainAll(items);
        if (sel != null && !items.contains(sel)) sel = null;
        if (editor != null && sel != null) { renderEditor(); layoutMode(); return; }
        if (multiMode) { renderMulti(); layoutMode(); return; }
        if (sel == null || selTab < 0 || locked() && selTab != 1) { layoutMode(); return; }
        Item it = sel;
        String size = String.format(Locale.ROOT, "%.0f×%.0f×%.0f мм · %.0f%%", it.w * it.scale, it.d * it.scale, it.h * it.scale, it.scale * 100);
        panelHead(selTab == 0 ? "↻ Поворот" : selTab == 1 ? "🎨 Цвета модели → сопла" : selTab == 2 ? "📏 Размер" : selTab == 3 ? "🧩 Деталь" : "✨ Фишки", true);
        TextView nm = text(it.name + " · " + size + (fits(it) ? "" : " · ⚠ не на столе"), 11.5f, fits(it) ? T.dim : T.danger, false);
        nm.setSingleLine(true);
        nm.setEllipsize(android.text.TextUtils.TruncateAt.MIDDLE);
        nm.setPadding(0, 0, 0, px(4));
        nm.setOnClickListener(v -> sizeDialog(it));
        selPanel.addView(nm);
        if (selTab == 0) {
            selPanel.addView(row(pbtn("↻ 90°", T.btn, v -> { pushHistory(); it.rot = (it.rot + 90) % 360; keepOn(it); }),
                    pbtn("↺ 90°", T.btn, v -> { pushHistory(); it.rot = (it.rot + 270) % 360; keepOn(it); })));
            selPanel.addView(row(pbtn("⤵ На бок", T.btn, v -> layDown(it)), pbtn("⤴ Перевернуть", T.btn, v -> flipItem(it))));
            TextView h = text("Двигать — пальцем по детали. Без поддержек: широкой стороной вниз.", 11, T.dim, false);
            h.setPadding(0, px(6), 0, 0);
            selPanel.addView(h);
        } else if (selTab == 1) {
            boolean multiColor = false;
            for (MeshIO.Mesh m : it.parts) multiColor |= m.tc != null;
            if (multiColor) {
                double ba = baseAreaCached(it);
                boolean good = it.speckle < 0.01 && ba >= 80;
                TextView st = text(String.format(Locale.ROOT, "%s Крошек %.1f%%, опора %.0f мм² — %s", good ? "✓" : "⚠", it.speckle * 100, ba,
                        good ? "отлично" : ba < 80 ? "опора мала, будет кайма" : "есть крошки: «✨ Довести»"), 11.5f, good ? 0xFF3DFFB2 : 0xFFFFC24A, false);
                st.setPadding(0, 0, 0, px(4));
                selPanel.addView(st);
            }
            if (it.rawParts != null && !locked()) {                      // сколько цветов: 2 · 3 · 4
                LinearLayout kr = new LinearLayout(this);
                kr.setGravity(Gravity.CENTER_VERTICAL);
                kr.addView(text("Цветов:", 12, T.dim, false), new LinearLayout.LayoutParams(px(58), -2));
                int cur = it.plan.groups.size();
                for (int k = 2; k <= 4; k++) {
                    final int kk = k;
                    TextView c = text(String.valueOf(k), 13, k == cur ? T.on(T.accent) : T.fg, true);
                    c.setGravity(Gravity.CENTER);
                    c.setPadding(0, px(5), 0, px(5));
                    c.setBackground(shape(k == cur ? T.accent : T.seg, 9));
                    c.setOnClickListener(v -> { if (kk != it.plan.groups.size()) recolorK(it, kk); });
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
                    lp.setMargins(px(4), 0, 0, 0);
                    kr.addView(c, lp);
                }
                selPanel.addView(kr);
            }
            for (int gi = 0; gi < it.plan.groups.size(); gi++) {
                ColorPlan.Group grp = it.plan.groups.get(gi);
                LinearLayout r = new LinearLayout(this);
                r.setGravity(Gravity.CENTER_VERTICAL);
                View dot = new View(this);
                GradientDrawable dg = shape(grp.rgb != 0 ? grp.rgb : color(slotColor[grp.ext], Color.GRAY), 9);
                dg.setStroke(Math.max(1, px(1)), T.fg);
                dot.setBackground(dg);
                LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(px(18), px(18));
                dl.setMargins(0, px(4), px(4), 0);
                r.addView(dot, dl);
                r.addView(text(String.format(Locale.ROOT, "%.0f%%→", grp.amount / Math.max(1e-9, it.plan.total) * 100), 11.5f, T.fg, false), new LinearLayout.LayoutParams(px(40), -2));
                for (int e = 0; e < 4; e++) {
                    final int ex = e;
                    boolean on = grp.ext == e;
                    TextView c = text((on ? "✓" : "") + (e + 1), 12.5f, on ? T.on(T.accent) : T.fg, true);
                    c.setGravity(Gravity.CENTER);
                    c.setPadding(0, px(5), 0, px(5));
                    GradientDrawable sw = shape(on ? T.accent : T.seg, 8);
                    sw.setStroke(px(2), color(slotColor[e], Color.GRAY));      // рамка — цвет пластика в сопле
                    c.setBackground(sw);
                    c.setOnClickListener(v -> { if (grp.ext != ex) { pushHistory(); grp.ext = ex; changed(); } });
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
                    lp.setMargins(px(3), px(4), 0, 0);
                    r.addView(c, lp);
                }
                selPanel.addView(r);
            }
            if (locked()) {
                selPanel.addView(row(pbtn("Сопла авто", T.btn, v -> autoDialog()), pbtn("🌈 По высоте", T.btn, v -> bandEditor(null))));
                layoutMode();
                return;
            }
            selPanel.addView(row(pbtn("📷 По фото", T.accent2, v -> {
                paintItem = it;
                Intent pi = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                pi.addCategory(Intent.CATEGORY_OPENABLE);
                pi.setType("image/*");
                startActivityForResult(pi, PAINT);
            }), pbtn("Сопла авто", T.btn, v -> autoDialog())));
            selPanel.addView(row(pbtn("Варианты", T.btn, v -> variantsDialog(it)), pbtn("Ровные края", T.btn, v -> smoothEdges(it))));
            selPanel.addView(row(pbtn("✏️ Кисть", T.accent, v -> openEditor(it)), pbtn("✨ Довести", T.btn, v -> refineItem(it))));
        } else if (selTab == 2) {
            selPanel.addView(row(pbtn("−10%", T.btn, v -> scaleBy(it, -0.10)), pbtn("−1%", T.btn, v -> scaleBy(it, -0.01)),
                    pbtn("+1%", T.btn, v -> scaleBy(it, 0.01)), pbtn("+10%", T.btn, v -> scaleBy(it, 0.10))));
            selPanel.addView(row(pbtn("100%", T.btn, v -> { pushHistory(); it.scale = 1; keepOn(it); }), pbtn("📏 Точно, мм", T.accent2, v -> sizeDialog(it))));
        } else if (selTab == 3) {
            selPanel.addView(row(pbtn("Копия", T.btn, v -> { pushHistory(); Item c = it.copy(); items.add(c); place(c); sel = c; if (!fits(c)) toast("Копия не влезает — разложите или уменьшите"); changed(); }),
                    pbtn("📋 Заполнить", T.btn, v -> fillDialog(it))));
            selPanel.addView(row(pbtn("✂ Разрезать", T.btn, v -> splitDialog(it)), pbtn("Отделить", T.btn, v -> separateItem(it))));
            selPanel.addView(row(pbtn("→ Стол…", T.btn, v -> moveToPlate(it)), pbtn("💾 В 3MF", T.btn, v -> saveDialog(java.util.Collections.singletonList(it)))));
            selPanel.addView(row(pbtn("🗑 Удалить", T.danger, v -> deleteItems(java.util.Collections.singletonList(it)))));
        } else {
            selPanel.addView(row(pbtn(it.cav == null ? "🪴 Горшок" : "🪴 Полость ✓", it.cav == null ? T.btn : T.accent2, v -> potDialog(it)),
                    pbtn(it.inserts.isEmpty() ? "🧲 Магниты" : "🧲 Закладные: " + it.inserts.size(), it.inserts.isEmpty() ? T.btn : T.accent2, v -> insertDialog(it))));
            selPanel.addView(row(pbtn("🌈 Цвета по высоте", opt.bands != null && !opt.bands.isEmpty() ? T.accent2 : T.btn, v -> bandEditor(null))));
        }
        layoutMode();
    }


    private void scaleBy(Item it, double d) {
        pushHistory();
        it.scale = Math.max(0.05, Math.min(50, Math.round((it.scale + d) * 100) / 100.0));
        keepOn(it);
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
    /** «Покрасить по фото»: проекция картинки на модель с той стороны, откуда смотрим, цвета → сопла. */
    /** «Покрасить по фото»: сначала читаем фото и находим его цвета, потом окно выбора (галочки и сторона), потом красим. */
    private void paintFrom(Item it, Uri u) {
        info.setText("Читаю фото…");
        work.execute(() -> {
            try {
                android.graphics.BitmapFactory.Options bo = new android.graphics.BitmapFactory.Options();
                bo.inJustDecodeBounds = true;
                try (InputStream in = getContentResolver().openInputStream(u)) { android.graphics.BitmapFactory.decodeStream(in, null, bo); }
                int smp = 1;
                while (Math.max(bo.outWidth, bo.outHeight) / smp > 900) smp *= 2;
                bo = new android.graphics.BitmapFactory.Options();
                bo.inSampleSize = smp;
                android.graphics.Bitmap bm;
                try (InputStream in = getContentResolver().openInputStream(u)) { bm = android.graphics.BitmapFactory.decodeStream(in, null, bo); }
                if (bm == null) throw new java.io.IOException("картинка не открывается");
                int bw = 400, bh = Math.max(1, bm.getHeight() * 400 / bm.getWidth());
                java.io.ByteArrayOutputStream pj = new java.io.ByteArrayOutputStream();
                android.graphics.Bitmap.createScaledBitmap(bm, Math.min(800, bm.getWidth()), Math.max(1, bm.getHeight() * Math.min(800, bm.getWidth()) / bm.getWidth()), true)
                        .compress(android.graphics.Bitmap.CompressFormat.JPEG, 85, pj);
                byte[] photo = pj.toByteArray();
                android.graphics.Bitmap sm = android.graphics.Bitmap.createScaledBitmap(bm, bw, bh, true);
                int[] px = new int[bw * bh];
                sm.getPixels(px, 0, bw, 0, 0, bw, bh);
                Painter.Candidates cand = Painter.candidates(px, bw, bh);
                boolean[] pick = Painter.defaultPick(cand, 4);
                ui.post(() -> { info.setText(it.name); paintDialog(it, px, bw, bh, photo, cand, pick); });
            } catch (Throwable e) { ui.post(() -> info.setText("Фото не открылось: " + e.getMessage())); }
        });
    }

    private void paintDialog(Item it, int[] px, int bw, int bh, byte[] photo, Painter.Candidates cand, boolean[] pick) {
        final double[] side = {0};
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(4), px(20), 0);
        l.addView(head("Цвета на фото — отметьте до 4 (столько сопел)"));
        TextView cnt = text("", 12.5f, T.dim, false);
        android.widget.GridLayout g = new android.widget.GridLayout(this);
        g.setColumnCount(4);
        TextView[] sw = new TextView[cand.colors.length];
        Runnable paint = () -> {
            int n = 0;
            for (int i = 0; i < sw.length; i++) {
                GradientDrawable d = shape(cand.colors[i], 12);
                d.setStroke(px(pick[i] ? 4 : 1), pick[i] ? 0xFF1A73E8 : 0xFF9AA0A6);
                sw[i].setBackground(d);
                sw[i].setText((pick[i] ? "✓ " : "") + Math.round(cand.share[i] * 100) + "%");
                if (pick[i]) n++;
            }
            cnt.setText("Выбрано: " + n + ". Неотмеченные цвета уйдут в ближайший отмеченный, тёмные тени — в основной (первый отмеченный).");
        };
        for (int i = 0; i < sw.length; i++) {
            final int k = i;
            double[] lab = Agent.lab(cand.colors[i]);
            sw[i] = text("", 13, lab[0] > 60 ? 0xFF202124 : Color.WHITE, true);
            sw[i].setGravity(Gravity.CENTER);
            sw[i].setShadowLayer(px(2), 0, 0, lab[0] > 60 ? 0x00000000 : 0x88000000);
            sw[i].setOnClickListener(v -> {
                int n = 0;
                for (boolean b : pick) if (b) n++;
                if (!pick[k] && n >= 4) { toast("Не больше 4 цветов — сначала снимите галочку с другого"); return; }
                if (pick[k] && n <= 1) return;
                pick[k] = !pick[k];
                paint.run();
            });
            android.widget.GridLayout.LayoutParams lp = new android.widget.GridLayout.LayoutParams();
            lp.width = px(62); lp.height = px(52);
            lp.setMargins(px(3), px(3), px(3), px(3));
            g.addView(sw[i], lp);
        }
        paint.run();
        l.addView(g);
        l.addView(cnt);
        l.addView(head("С какой стороны модели рисунок с фото"));
        final double nowAz = bed.top ? 0 : bed.az;
        double[] azs = {0, nowAz, 90, 180, 270};
        l.addView(chips(new String[]{"спереди", "как на экране", "справа", "сзади", "слева"}, 0, i -> side[0] = azs[i]));
        TextView hint = text("Фото — модель прямо спереди, на светлом однотонном фоне. Модель на столе поверните лицом к «перед». "
                + "Сзади ляжет тот же рисунок, внутри (горшок, ваза) — основной цвет. Мелкие пятна, которые не напечатать, сливаются с соседними.", 12.5f, T.dim, false);
        hint.setPadding(0, px(8), 0, 0);
        l.addView(hint);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🎨 Покрасить по фото").setView(sv)
                .setPositiveButton("Покрасить", (d, w) -> {
                    info.setText("Крашу…");
                    int n = 0;
                    for (boolean b : pick) if (b) n++;
                    int[] pal = new int[n];
                    n = 0;
                    for (int i = 0; i < pick.length; i++) if (pick[i]) pal[n++] = cand.colors[i];     // по убыванию доли: первый — основной
                    final double az = side[0];
                    pushHistory();
                    work.execute(() -> {
                        try {
                            it.photo = photo;
                            List<MeshIO.Mesh> world = new ArrayList<>();
                            double[] m = it.matrix();
                            for (MeshIO.Mesh pm : it.parts) world.add(pm.transformed(m));
                            Painter.Result pr = Painter.paint(world, az, px, bw, bh, pal);
                            for (int i = 0; i < it.parts.size(); i++) { it.parts.get(i).tc = world.get(i).tc; it.parts.get(i).color = 0; }
                            ColorPlan np = ColorPlan.build(it.parts);          // новый показ считаем отдельно — экран рисует старый
                            Item tmp = it.copy();
                            tmp.plan = np;
                            tmp.measure();
                            ui.post(() -> {
                                for (Item o : items) if (o.parts == it.parts) {
                                    o.plan = o == it ? np : np.copy();
                                    o.pv = tmp.pv; o.pt = tmp.pt; o.pp = tmp.pp; o.pn = tmp.pn; o.hull = tmp.hull; o.cavKey = "";
                                }
                                autoNozzles();
                                info.setText(it.name + ": покрашено по фото в " + pr.palette.length + " цв. Больше пластика — сопло 1.");
                                selTab = 0;
                                changed();
                            });
                        } catch (Throwable e) { ui.post(() -> info.setText("Не получилось покрасить: " + e.getMessage())); }
                    });
                })
                .setNegativeButton("Отмена", null).show();
    }

    /** Закладные (магниты, утяжелители): гнёзда в детали и остановка печати, чтобы положить. */
    private void insertDialog(Item it) {
        if (it.pv == null) { toast("Модель ещё готовится, секунду…"); return; }
        double L = Double.parseDouble(opt.layer), L0 = 0.25;
        try { L0 = pack.getJSONObject("base").getJSONObject(opt.layer).optDouble("layer_height_0", 0.25); } catch (Exception ignored) { }
        new InsertEditor(this, it, L, L0, () -> { pushHistory(); changed(); if (!it.inserts.isEmpty()) toast("Закладных: " + it.inserts.size() + ". При нарезке в файл встанет остановка — положите их, печать продолжится сама."); }).show();
    }

    /** Объём для вычитания: полость горшка по форме детали (ровная стенка) или цилиндр; дренаж в дне. */
    private void potDialog(Item it) {
        Cavity c = it.cav != null ? it.cav.copy() : new Cavity();
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(4), px(20), 0);
        l.addView(head("Форма полости"));
        LinearLayout cylBox = new LinearLayout(this);
        cylBox.setOrientation(LinearLayout.VERTICAL);
        LinearLayout shapeBox = new LinearLayout(this);
        shapeBox.setOrientation(LinearLayout.VERTICAL);
        l.addView(chips(new String[]{"по форме (ровные стенки)", "цилиндр"}, c.mode, i -> {
            c.mode = i;
            cylBox.setVisibility(i == Cavity.CYLINDER ? View.VISIBLE : View.GONE);
            shapeBox.setVisibility(i == Cavity.SHAPE ? View.VISIBLE : View.GONE);
        }));
        EditText wall = num(shapeBox, "Толщина стенки, мм", c.wall);
        EditText diam = num(cylBox, "Диаметр отверстия, мм", c.diam);
        EditText depth = num(cylBox, "Глубина, мм", Math.min(c.depth, it.h * it.scale - c.bottom));
        l.addView(shapeBox);
        l.addView(cylBox);
        cylBox.setVisibility(c.mode == Cavity.CYLINDER ? View.VISIBLE : View.GONE);
        shapeBox.setVisibility(c.mode == Cavity.SHAPE ? View.VISIBLE : View.GONE);
        EditText bottom = num(l, "Толщина дна, мм", c.bottom);
        EditText drain = num(l, "Дренаж в дне, Ø мм (0 — без)", c.drain);
        Button max = btn("⇲ Максимальная полость (стенка 1,2 · дно 1,0)", T.btn, v -> {
            c.mode = Cavity.SHAPE;
            wall.setText("1.2"); bottom.setText("1.0");
            cylBox.setVisibility(View.GONE); shapeBox.setVisibility(View.VISIBLE);
        });
        l.addView(max, new LinearLayout.LayoutParams(-1, -2));
        android.widget.CheckBox ins = new android.widget.CheckBox(this);
        ins.setText("🪴 Сразу сделать вкладыш-горшок под полость (зазор 0,5 мм, стенка 1,6, дренаж)");
        ins.setTextColor(T.fg);
        l.addView(ins);
        TextView hint = text("Полость открыта сверху. Стенка 2,5–4 мм — крепкий горшок; минимум — 1,2 мм (3 линии), дно 1 мм. "
                + "Вкладыш печатается отдельно и вставляется внутрь — в него сажают растение.", 12.5f, T.dim, false);
        hint.setPadding(0, px(8), 0, 0);
        l.addView(hint);
        AlertDialog.Builder bd = new AlertDialog.Builder(this).setTitle("🪴 Горшок — объём для вычитания").setView(l)
                .setPositiveButton("Применить", (d, w) -> {
                    try {
                        c.wall = Math.max(1.2, val(wall)); c.bottom = Math.max(0.8, val(bottom)); c.drain = Math.max(0, val(drain));
                        c.diam = Math.max(2, val(diam)); c.depth = Math.max(1, val(depth));
                    } catch (Exception e) { toast("Введите числа"); return; }
                    pushHistory();
                    it.cav = c;
                    info.setText(it.name + ": полость считается…");
                    work.execute(() -> {
                        it.cavPreview();
                        boolean empty = it.cavShow == null || it.cavShow.z == null || it.cavShow.z.length == 0;
                        ui.post(() -> {
                            if (empty) { it.cav = null; toast("Полость не помещается: горловина уже стенки — уменьшите стенку или выберите «цилиндр»"); }
                            else info.setText(String.format(Locale.ROOT, "%s: горшок, полость глубиной %.0f мм", it.name, it.cavShow.top - 1 - it.cavShow.z[0]));
                            changed();
                            if (!empty && ins.isChecked()) makeInsert(it, c.drain > 0 ? c.drain : 6);
                        });
                    });
                })
                .setNegativeButton("Отмена", null);
        if (it.cav != null) bd.setNeutralButton("Убрать полость", (d, w) -> { it.cav = null; changed(); });
        bd.show();
    }

    /** Вкладыш-горшок: точная форма полости минус зазор, отдельная деталь рядом. */
    private void makeInsert(Item pot, double drain) {
        info.setText("Строю вкладыш…");
        work.execute(() -> {
            Item tmp = pot.copy();
            Cavity full = pot.cav.copy();
            List<MeshIO.Mesh> local = new ArrayList<>();                        // полная сетка в осях детали с масштабом
            double[] lm = tmp.localMatrix();
            for (MeshIO.Mesh m : pot.parts) local.add(m.transformed(lm));
            Cavity.Shape sh = full.build(local);
            MeshIO.Mesh m = Cavity.insert(sh, 0.5, 1.6, 1.2, drain);
            ui.post(() -> {
                if (m == null) { toast("Полость слишком узкая для вкладыша"); return; }
                Item in = new Item();
                in.name = pot.name + " вкладыш";
                in.parts.add(m);
                work.execute(() -> {
                    in.plan = ColorPlan.build(in.parts);
                    in.measure();
                    ui.post(() -> {
                        pushHistory();
                        items.add(in);
                        place(in);
                        sel = in;
                        autoNozzles();
                        info.setText(String.format(Locale.ROOT, "Вкладыш готов: %.0f × %.0f × %.0f мм — печатается отдельно (можно другим цветом)", in.w, in.d, in.h));
                        changed();
                    });
                });
            });
        });
    }

    private EditText num(LinearLayout parent, String label, double v) {
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.addView(text(label, 15, T.fg, false), new LinearLayout.LayoutParams(0, -2, 1));
        EditText e = new EditText(this);
        e.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        e.setTextSize(18);
        e.setSelectAllOnFocus(true);
        e.setText(String.format(Locale.ROOT, v == Math.rint(v) ? "%.0f" : "%.1f", v));
        r.addView(e, new LinearLayout.LayoutParams(px(90), -2));
        parent.addView(r);
        return e;
    }

    private static double val(EditText e) { return Double.parseDouble(e.getText().toString().trim().replace(',', '.')); }

    /** Вверх дном? Плоская широкая площадка сверху и узкое (или пустое) дно — значит, перевёрнута. */
    static boolean upsideDown(List<MeshIO.Mesh> parts) {
        float z0 = Float.MAX_VALUE, z1 = -Float.MAX_VALUE;
        for (MeshIO.Mesh m : parts) { float[] b = m.bounds(); z0 = Math.min(z0, b[2]); z1 = Math.max(z1, b[5]); }
        double tol = Math.max(0.8, (z1 - z0) * 0.012), bottom = 0, top = 0;
        for (MeshIO.Mesh m : parts) for (int i = 0; i < m.t.length; i += 3) {
            int a = m.t[i] * 3, b = m.t[i + 1] * 3, c = m.t[i + 2] * 3;
            double ux = m.v[b] - m.v[a], uy = m.v[b + 1] - m.v[a + 1], uz = m.v[b + 2] - m.v[a + 2], wx = m.v[c] - m.v[a], wy = m.v[c + 1] - m.v[a + 1], wz = m.v[c + 2] - m.v[a + 2];
            double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.sqrt(nx * nx + ny * ny + nz * nz);
            if (l == 0) continue;
            double z = (m.v[a + 2] + m.v[b + 2] + m.v[c + 2]) / 3;
            if (nz / l < -0.85 && z - z0 < tol) bottom += l / 2;
            if (nz / l > 0.85 && z1 - z < tol) top += l / 2;
        }
        return top > 50 && top > bottom * 3;
    }

    private void flipItem(Item it) {
        pushHistory();
        it.pre = MeshIO.mul(new double[]{1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 0}, it.pre);
        info.setText("Переворачиваю…");
        work.execute(() -> { Item tmp = it.copy(); tmp.measure(); ui.post(() -> {
            it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart; it.hull = tmp.hull;
            it.cx = tmp.cx; it.cy = tmp.cy; it.zmin = tmp.zmin; it.w = tmp.w; it.d = tmp.d; it.h = tmp.h; it.cavKey = "";
            info.setText(it.name + ": перевёрнута"); keepOn(it); }); });
    }

    private void layDown(Item it) {
        pushHistory();
        double[] rx = {1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0};
        it.pre = MeshIO.mul(rx, it.pre);
        info.setText("Поворачиваю…");
        work.execute(() -> { it.measure(); ui.post(() -> { info.setText(it.name + ": повёрнута на бок"); keepOn(it); }); });
    }

    /** Размер: ширина, глубина, высота в мм или %; меняется одно — остальные пересчитываются (пропорции сохраняются). */
    private void sizeDialog(Item it) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        String[] names = {"Ширина, мм", "Глубина, мм", "Высота, мм", "Размер, %"};
        double[] base = {it.w, it.d, it.h, 1};
        EditText[] f = new EditText[4];
        final double[] cur = {it.scale};
        final boolean[] busy = {false};
        for (int i = 0; i < 4; i++) {
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.addView(text(names[i], 15, T.fg, false), new LinearLayout.LayoutParams(0, -2, 1));
            f[i] = new EditText(this);
            f[i].setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
            f[i].setTextSize(20);
            f[i].setSelectAllOnFocus(true);
            r.addView(f[i], new LinearLayout.LayoutParams(px(120), -2));
            l.addView(r);
        }
        Runnable fill = () -> {
            busy[0] = true;
            for (int i = 0; i < 4; i++) if (!f[i].hasFocus())
                f[i].setText(String.format(Locale.ROOT, i == 3 ? "%.0f" : "%.1f", i == 3 ? cur[0] * 100 : base[i] * cur[0]));
            busy[0] = false;
        };
        for (int i = 0; i < 4; i++) {
            final int k = i;
            f[i].addTextChangedListener(new android.text.TextWatcher() {
                @Override public void beforeTextChanged(CharSequence c, int a, int b, int d) { }
                @Override public void onTextChanged(CharSequence c, int a, int b, int d) { }
                @Override public void afterTextChanged(android.text.Editable e) {
                    if (busy[0] || !f[k].hasFocus()) return;
                    try {
                        double v = Double.parseDouble(e.toString().trim().replace(',', '.'));
                        double sc = k == 3 ? v / 100 : v / Math.max(0.01, base[k]);
                        if (sc > 0.01 && sc <= 50) { cur[0] = sc; fill.run(); }
                    } catch (NumberFormatException ignored) { }
                }
            });
        }
        fill.run();
        LinearLayout q = new LinearLayout(this);
        for (int v : new int[]{50, 75, 100, 150, 200}) {
            Button b = new Button(this);
            b.setText(v + "%"); b.setAllCaps(false);
            b.setOnClickListener(x -> { for (EditText e : f) e.clearFocus(); cur[0] = v / 100.0; fill.run(); });
            q.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        l.addView(q);
        TextView hint = text("Наибольший размер стола 256 × 256 мм, высота до 250 мм.", 12.5f, T.dim, false);
        hint.setPadding(0, px(6), 0, 0);
        l.addView(hint);
        new AlertDialog.Builder(this).setTitle("Размер детали").setView(l)
                .setPositiveButton("Применить", (dd, w) -> { pushHistory(); it.scale = cur[0]; keepOn(it); })
                .setNeutralButton("Во весь стол", (dd, w) -> {
                    pushHistory();
                    it.scale = Math.min((BED - 20) / Math.max(it.w, it.d), MAX_H / it.h);
                    it.x = BED / 2; it.y = BED / 2;
                    keepOn(it);
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ настройки
    private void loadOptions() {
        opt.layer = prefs.getString("sl_layer", "0.2");
        opt.infill = prefs.getInt("sl_infill", 15);
        opt.pattern = prefs.getString("sl_pattern", "grid");
        opt.walls = prefs.getInt("sl_walls", 2);
        opt.shell = prefs.getString("sl_shell", "std");
        opt.topBottom = prefs.getInt("sl_tb", 0);
        opt.seam = prefs.getString("sl_seam", "back");
        opt.slowSmall = prefs.getBoolean("sl_slow", false); opt.lock = prefs.getBoolean("sl_lock", false);
        opt.fast = prefs.getBoolean("sl_fast", false);
        opt.tex = prefs.getString("sl_tex", "none");
        opt.texSize = prefs.getInt("sl_texs", 1);
        for (int e = 0; e < 4; e++) opt.texSlot[e] = prefs.getString("sl_tex" + "s" + e, null);
        opt.support = prefs.getString("sl_support", "none");
        opt.adhesion = prefs.getString("sl_adhesion", "skirt");
        opt.fabric = prefs.getFloat("sl_fabric", 0f);
        opt.spiral = prefs.getBoolean("sl_spiral", false);
        opt.fine = prefs.getBoolean("sl_fine", true); opt.tpuCase = prefs.getInt("sl_tpucase", 0); opt.clear = prefs.getBoolean("sl_clear", false); opt.light = prefs.getInt("sl_light", 0);
        int vq = prefs.getInt("viewQuality", Runtime.getRuntime().maxMemory() >= 384L << 20 ? 1 : 0);
        Item.PREVIEW_TRIS = VIEW_TRIS[Math.max(0, Math.min(2, vq))];
    }

    static final long[] VIEW_TRIS = {100_000, 200_000, 400_000};

    private void saveOptions() {
        prefs.edit().putString("sl_layer", opt.layer).putInt("sl_infill", opt.infill).putString("sl_pattern", opt.pattern).putInt("sl_walls", opt.walls)
                .putString("sl_support", opt.support).putFloat("sl_fabric", (float) opt.fabric).putString("sl_adhesion", opt.adhesion).putBoolean("sl_spiral", opt.spiral).putBoolean("sl_fine", opt.fine).putInt("sl_tpucase", opt.tpuCase).putBoolean("sl_clear", opt.clear).putInt("sl_light", opt.light)
                .putString("sl_shell", opt.shell).putInt("sl_tb", opt.topBottom).putString("sl_seam", opt.seam).putBoolean("sl_slow", opt.slowSmall).putBoolean("sl_lock", opt.lock).putBoolean("sl_fast", opt.fast)
                .putString("sl_tex", opt.tex).putInt("sl_texs", opt.texSize)
                .putString("sl_texs0", opt.texSlot[0]).putString("sl_texs1", opt.texSlot[1]).putString("sl_texs2", opt.texSlot[2]).putString("sl_texs3", opt.texSlot[3]).apply();
    }

    private int fabricIndex() { for (int i = 0; i < Fabric.THICK.length; i++) if (Math.abs(Fabric.THICK[i] - opt.fabric) < 1e-6) return i; return 0; }

    private static int indexOf(String[] a, String v) { for (int i = 0; i < a.length; i++) if (a[i].equals(v)) return i; return 0; }

    private void renderSettings() {
        String s = "⚙ " + opt.layer + " мм · " + opt.infill + "% " + PATTERN_NAMES[indexOf(PATTERNS, opt.pattern)].toLowerCase(Locale.ROOT) + " · " + opt.walls + " стен."
                + ("none".equals(opt.support) ? " · без поддержек" : " · поддержки " + SUPPORT_NAMES[indexOf(SUPPORTS, opt.support)].toLowerCase(Locale.ROOT))
                + ("brim".equals(opt.adhesion) ? " · кайма" : "")
                + (opt.spiral ? " · ваза" : "") + (!"std".equals(opt.shell) ? " · оболочка" : "")
                + (opt.lock ? " · 🔗 замок" : "") + (opt.slowSmall ? " · 🐢 медленно" : "") + (opt.fast && !opt.slowSmall ? " · ⚡ быстро" : "")
                + (opt.bands != null && !opt.bands.isEmpty() ? " · 🌈" : "")
                + (!"none".equals(opt.tex) ? " · текстура" : "")
                + (opt.texSlot[0] != null || opt.texSlot[1] != null || opt.texSlot[2] != null || opt.texSlot[3] != null ? " · узор по цветам" : "");
        settingsLine.setText(s);
        if (goBtn != null) goBtn.setText(goLabel());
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
            tv[i] = text(labels[i], 13.5f, T.fg, false);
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
        t.setBackground(shape(on ? T.accent : 0xFF16283C, 16));
        t.setTextColor(on ? T.on(T.accent) : T.fg);
    }

    private String bandsLine() {
        if (opt.bands == null || opt.bands.isEmpty()) return "";
        StringBuilder b = new StringBuilder(" · смена головки:");
        for (double[] x : opt.bands) b.append(String.format(Locale.ROOT, " с %.1f мм → %s", x[0], x[1] < 0 ? "как было" : String.valueOf((int) x[1] + 1)));
        return b.toString();
    }

    /** Голова, которой печатается тело первой модели (одноцветная модель). */
    private int bodyHead() {
        try { Item it = items.get(0); return it.plan.groups.get(it.plan.partGroup[0]).ext; } catch (Throwable e) { return 0; }
    }

    /** «Цвета по высоте»: силуэт самой высокой модели в полосах головок; одни и те же высоты — для всех моделей стола. */
    private void bandEditor(Runnable after) {
        if (items.isEmpty()) { toast("Сначала добавьте модель"); return; }
        Item tall = items.get(0);
        for (Item it : items) if (it.h * it.scale > tall.h * tall.scale) tall = it;
        final double maxZ = tall.h * tall.scale;
        BandView bv = new BandView(this);
        bv.maxZ = maxZ;
        bv.layer = Double.parseDouble(opt.layer);
        for (int e = 0; e < 4; e++) bv.headCol[e] = color(slotColor[e], 0xFF808080);
        int body = bodyHead();
        if (opt.bands.isEmpty()) bv.stripes.add(new double[]{0, body});
        else {
            List<double[]> b = new ArrayList<>(opt.bands);
            b.sort((x, y) -> Double.compare(x[0], y[0]));
            if (b.get(0)[0] > 0) bv.stripes.add(new double[]{0, body});
            for (double[] x : b) bv.stripes.add(new double[]{x[0], x[1] < 0 ? body : x[1]});
        }
        bv.setBackground(shape(0xFF1E1F24, 14));
        final List<BandView>[] thumbsRef = new List[]{new ArrayList<BandView>()};
        final Item src = tall;
        work.execute(() -> {                                   // силуэт сбоку — в фоне, сетки бывают большие
            try {
                double[] m = src.matrix();
                List<float[]> vs = new ArrayList<>(); List<int[]> ts = new ArrayList<>();
                for (MeshIO.Mesh me : src.parts) {
                    float[] v = new float[me.v.length];
                    for (int i = 0; i < v.length; i += 3) {
                        double x = me.v[i], y = me.v[i + 1], z = me.v[i + 2];
                        v[i] = (float) (m[0] * x + m[1] * y + m[2] * z + m[3]);
                        v[i + 1] = (float) (m[4] * x + m[5] * y + m[6] * z + m[7]);
                        v[i + 2] = (float) (m[8] * x + m[9] * y + m[10] * z + m[11]);
                    }
                    vs.add(v); ts.add(me.t);
                }
                android.graphics.Bitmap bm = BandView.silhouette(vs, ts, maxZ);
                ui.post(() -> { bv.mask = bm; bv.invalidate(); for (BandView t : thumbsRef[0]) { t.mask = bm; t.invalidate(); } });
            } catch (Throwable ignored) { }
        });
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(16), px(4), px(16), 0);
        l.addView(text("Выбери вариант — так и напечатается. Одни и те же высоты для всех моделей на столе: одна смена сопла на границу.", 12.5f, T.dim, false));
        List<Integer> loaded = new ArrayList<>();
        for (int e = 0; e < 4; e++) if (slotHas[e]) loaded.add(e);
        if (loaded.isEmpty()) for (int e = 0; e < 4; e++) loaded.add(e);
        int[] heads = new int[loaded.size()];
        for (int i = 0; i < heads.length; i++) heads[i] = loaded.get(i);
        // 10 готовых вариантов на этой модели
        List<Object[]> vars = rainbowVariants(heads, body, maxZ, bv.layer);
        HorizontalScrollView vs = new HorizontalScrollView(this);
        vs.setHorizontalScrollBarEnabled(false);
        LinearLayout vr = new LinearLayout(this);
        List<BandView> thumbs = new ArrayList<>();
        LinearLayout[] cards = new LinearLayout[vars.size()];
        for (int i = 0; i < vars.size(); i++) {
            final int k = i;
            @SuppressWarnings("unchecked") List<double[]> st = (List<double[]>) vars.get(i)[1];
            BandView tv = new BandView(this);
            tv.thumb = true; tv.maxZ = maxZ; tv.layer = bv.layer; tv.headCol = bv.headCol;
            for (double[] x : st) tv.stripes.add(x.clone());
            thumbs.add(tv);
            tv.setBackground(shape(0xFF1E1F24, 10));
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(px(4), px(4), px(4), px(4));
            card.addView(tv, new LinearLayout.LayoutParams(px(78), px(96)));
            TextView cap = text((i + 1) + ". " + vars.get(i)[0], 11.5f, T.fg, false);
            cap.setGravity(android.view.Gravity.CENTER);
            cap.setMaxWidth(px(84));
            card.addView(cap, new LinearLayout.LayoutParams(px(84), -2));
            card.setBackground(shape(0xFF16283C, 12));
            card.setOnClickListener(v -> {
                bv.stripes.clear();
                for (double[] x : st) bv.stripes.add(x.clone());
                bv.sel = 0; bv.invalidate();
                for (int j = 0; j < cards.length; j++) cards[j].setBackground(shape(j == k ? NeonViews.alpha(T.accent, 0.4f) : 0xFF16283C, 12));
            });
            cards[i] = card;
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-2, -2);
            cp.setMargins(0, px(6), px(6), 0);
            vr.addView(card, cp);
        }
        thumbsRef[0].addAll(thumbs);
        if (bv.mask != null) for (BandView t : thumbs) t.mask = bv.mask;
        vs.addView(vr);
        l.addView(vs);
        l.addView(text("Поправить вручную: нажми полосу → кнопка головки; границу тяни пальцем.", 12.5f, T.dim, false));
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, px(300));
        bp.setMargins(0, px(8), 0, px(8));
        l.addView(bv, bp);
        LinearLayout hr = new LinearLayout(this);
        for (int e = 0; e < 4; e++) {
            final int k = e;
            int c = color(slotColor[e], 0xFF808080);
            Button b = btn((e + 1) + "\n" + opt.mats[e], c, v -> { bv.stripes.get(bv.sel)[1] = k; bv.invalidate(); });
            b.setTextSize(12.5f);
            LinearLayout.LayoutParams q = new LinearLayout.LayoutParams(0, px(54), 1);
            q.setMargins(e == 0 ? 0 : px(6), 0, 0, 0);
            hr.addView(b, q);
        }
        l.addView(hr);
        LinearLayout ar = new LinearLayout(this);
        Button sp = btn("÷ Разделить полосу", T.btn, v -> bv.split());
        Button rm = btn("✕ Убрать полосу", T.btn, v -> bv.remove());
        LinearLayout.LayoutParams a1 = new LinearLayout.LayoutParams(0, px(46), 1), a2 = new LinearLayout.LayoutParams(0, px(46), 1);
        a2.setMargins(px(6), 0, 0, 0);
        a1.setMargins(0, px(6), 0, 0); a2.topMargin = px(6);
        ar.addView(sp, a1); ar.addView(rm, a2);
        l.addView(ar);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🌈 Радуга").setView(sv)
                .setPositiveButton("Готово", (d, w) -> {
                    opt.bands = new ArrayList<>();
                    boolean plain = bv.stripes.size() == 1 && (int) bv.stripes.get(0)[1] == body;
                    if (!plain) for (double[] x : bv.stripes) opt.bands.add(new double[]{x[0], x[1]});
                    if (after != null) after.run();
                    renderSettings(); changed();
                    if (!plain) toast((bv.stripes.size() - 1) + " смен(ы) цвета на модель — нарежь, и в «👁» будет видно полосы");
                })
                .setNeutralButton("Сбросить", (d, w) -> { opt.bands = new ArrayList<>(); if (after != null) after.run(); renderSettings(); changed(); })
                .setNegativeButton("Отмена", null).show();
    }

    /** 10 готовых раскрасок по высоте: A — цвет тела, B, C, D — другие заправленные головки (по кругу, если их меньше). */
    static List<Object[]> rainbowVariants(int[] heads, int body, double H, double lh) {
        List<Integer> o = new ArrayList<>();
        o.add(body);
        for (int h : heads) if (h != body) o.add(h);
        for (int e = 0; e < 4; e++) if (!o.contains(e)) o.add(e);              // незаправленные — в конец
        int A = o.get(0), B = o.get(1), C = o.get(2), D = o.get(3);
        List<Object[]> v = new ArrayList<>();
        v.add(new Object[]{"два цвета", st(H, lh, 0, A, .5, B)});
        v.add(new Object[]{"три поровну", st(H, lh, 0, A, 1 / 3.0, B, 2 / 3.0, C)});
        v.add(new Object[]{"четыре поровну", st(H, lh, 0, A, .25, B, .5, C, .75, D)});
        v.add(new Object[]{"цветная верхушка", st(H, lh, 0, A, .78, B)});
        v.add(new Object[]{"цветное основание", st(H, lh, 0, B, .18, A)});
        v.add(new Object[]{"пояс", st(H, lh, 0, A, .42, B, .58, A)});
        v.add(new Object[]{"два пояса", st(H, lh, 0, A, .28, B, .38, A, .62, C, .72, A)});
        v.add(new Object[]{"зебра", st(H, lh, 0, A, 1 / 6.0, B, 2 / 6.0, A, 3 / 6.0, B, 4 / 6.0, A, 5 / 6.0, B)});
        v.add(new Object[]{"лесенка", st(H, lh, 0, A, .4, B, .7, C, .9, D)});
        v.add(new Object[]{"низ и верх", st(H, lh, 0, B, .15, A, .85, C)});
        return v;
    }

    /** Полосы из пар (доля высоты, головка); границы — по слоям, полосы тоньше 2 слоёв выбрасываются. */
    private static List<double[]> st(double H, double lh, double... fz) {
        List<double[]> out = new ArrayList<>();
        for (int i = 0; i + 1 < fz.length; i += 2) {
            double z = i == 0 ? 0 : SliceJob.snap(fz[i] * H, lh);
            if (!out.isEmpty() && z - out.get(out.size() - 1)[0] < 2 * lh) continue;
            if (!out.isEmpty() && out.get(out.size() - 1)[1] == fz[i + 1]) continue;
            out.add(new double[]{z, fz[i + 1]});
        }
        return out;
    }

    /** Новая метка: высота (по высоте моделей на столе, к границе слоя) и головка. */
    private void addBandDialog(Runnable after) {
        double top = 0;
        for (Item it : items) top = Math.max(top, it.h * it.scale);
        final double maxZ = top > 0 ? top : 300;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        TextView hint = text(String.format(Locale.ROOT, "Высота, мм (модели на столе — до %.1f мм). Посмотреть слои с высотами можно в «Как будет» после нарезки.", maxZ),
                13, T.dim, false);
        l.addView(hint);
        EditText z = new EditText(this);
        z.setInputType(android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL);
        z.setHint("например 10");
        l.addView(z);
        final int[] tool = {1};
        String[] names = new String[5];
        for (int e = 0; e < 4; e++) names[e] = "головка " + (e + 1) + " · " + opt.mats[e];
        names[4] = "как было";
        l.addView(chips(names, 1, i -> tool[0] = i == 4 ? -1 : i));
        new AlertDialog.Builder(this).setTitle("Метка смены головки").setView(l)
                .setPositiveButton("Добавить", (d, w) -> {
                    double v;
                    try { v = Double.parseDouble(z.getText().toString().replace(',', '.')); } catch (Exception e) { toast("Введите высоту в мм"); return; }
                    if (v <= 0 || v >= maxZ) { toast(String.format(Locale.ROOT, "Высота должна быть от 0 до %.1f мм", maxZ)); return; }
                    double lh = Double.parseDouble(opt.layer);
                    opt.bands.add(new double[]{SliceJob.snap(v, lh), tool[0]});
                    after.run(); renderSettings(); changed();
                })
                .setNegativeButton("Отмена", null).show();
    }

    static final String[] TEXES = {"none", "random", "ribs", "triangles", "wave", "rings", "dots", "knurl", "beads", "knit", "scales"};
    static final String[] TEX_NAMES = {"Гладко", "Шершаво", "Рёбра", "Зубчики", "Волна", "Кольца", "Массажёр", "Накатка", "Бисер", "Вязка", "Чешуя"};
    static final String[] TEX_SIZES = {"мелко", "средне", "крупно"};
    static final String[] TEX_HINT = {
            "Обычная гладкая стенка.",
            "Случайная шершавость, как бархатистая наждачка: не скользит, прячет слои и мелкие огрехи.",
            "Вертикальные рёбра с плоской гранью — как у крышки бутылки, удобно крутить пальцами.",
            "Острые вертикальные зубчики (треугольники) — сильный хват, звонко под ногтем.",
            "Мягкие круглые рёбра — гладкая волна по кругу, приятно держать.",
            "Горизонтальные кольца-бороздки поперёк высоты.",
            "Пупырышки в шахматку, как у массажёра — мягкие бугорки по всей стенке.",
            "Ромбы-накатка, как на ручке инструмента — хват во все стороны.",
            "Бисер: круглые бусины рядами со сдвигом на полбусины, низ бусины под 45° — печатается без опор на любой модели (фигурки, баран).",
            "Вязка: петли-«V» столбиками, как чулочная вязка — для шарфа, шапки, морды.",
            "Чешуя, как у плафонов с видео: каждый слой волной, соседние слои в противофазе — мелкая плетёная сетка, свет играет.",
    };

    /** Плитки-примеры узора: настоящая нарезка цилиндра этим движком, отрисованная «как после печати». */
    private View texTiles(TextView hint) {
        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout r = new LinearLayout(this);
        LinearLayout[] cards = new LinearLayout[TEXES.length];
        for (int i = 0; i < TEXES.length; i++) {
            final int k = i;
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setPadding(px(4), px(4), px(4), px(6));
            android.widget.ImageView iv = new android.widget.ImageView(this);
            try (InputStream in = getAssets().open("tex/" + TEXES[i] + ".jpg")) {
                iv.setImageBitmap(android.graphics.BitmapFactory.decodeStream(in));
            } catch (Exception ignored) { }
            iv.setScaleType(android.widget.ImageView.ScaleType.CENTER_CROP);
            c.addView(iv, new LinearLayout.LayoutParams(px(96), px(80)));
            TextView t = text(TEX_NAMES[i], 12.5f, T.fg, true);
            t.setGravity(android.view.Gravity.CENTER);
            c.addView(t, new LinearLayout.LayoutParams(-1, -2));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(6), px(6));
            r.addView(c, lp);
            cards[i] = c;
            c.setOnClickListener(v -> {
                opt.tex = TEXES[k]; hint.setText(TEX_HINT[k]);
                for (int j = 0; j < cards.length; j++) cards[j].setBackground(shape(j == k ? NeonViews.alpha(T.accent, 0.4f) : 0xFF16283C, 12));
            });
            c.setBackground(shape(TEXES[i].equals(opt.tex) ? NeonViews.alpha(T.accent, 0.4f) : 0xFF16283C, 12));
        }
        hs.addView(r);
        return hs;
    }

    private TextView head(String s) {
        TextView t = text(s, 13, T.dim, true);
        t.setPadding(0, px(14), 0, px(6));
        return t;
    }

    private void settings() {
        ScrollView sv = new ScrollView(this);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), 0, px(20), px(8));
        sv.addView(l);
        Button auto = new Button(this);
        auto.setAllCaps(false);
        auto.setText("🤖 Авто по модели — 3 варианта");
        auto.setOnClickListener(v -> { if (setDlg != null) setDlg.dismiss(); autoSettings(); });
        l.addView(auto);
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
        l.addView(head("Оболочка — структура стенок"));
        TextView shHint = text(SHELL_HINT[Math.max(0, indexOf(SHELLS, opt.shell))], 12.5f, T.dim, false);
        l.addView(chips(SHELL_NAMES, Math.max(0, indexOf(SHELLS, opt.shell)), i -> { opt.shell = SHELLS[i]; shHint.setText(SHELL_HINT[i]); }));
        l.addView(shHint);
        l.addView(head("Крышка и дно (сплошных слоёв)"));
        l.addView(chips(new String[]{"по профилю", "3", "4", "6", "8"}, Math.max(0, Arrays.asList(0, 3, 4, 6, 8).indexOf(opt.topBottom)), i -> opt.topBottom = new int[]{0, 3, 4, 6, 8}[i]));
        l.addView(head("Шов (где начинается каждый слой)"));
        l.addView(chips(new String[]{"сзади", "в углу", "случайно", "кратчайший"}, Math.max(0, indexOf(SEAMS, opt.seam)), i -> opt.seam = SEAMS[i]));
        l.addView(head("🌈 Радуга — цвета по высоте"));
        l.addView(text("Метка: с какой высоты печатать другой головкой — до следующей метки или до верха. "
                + "Например, одноцветная модель: с 10 мм — головка 2. Принтер сам сменит сопло, нагреет и прочистит его на башне.", 12.5f, T.dim, false));
        LinearLayout bandList = new LinearLayout(this);
        bandList.setOrientation(LinearLayout.VERTICAL);
        l.addView(bandList);
        Runnable[] showBands = new Runnable[1];
        showBands[0] = () -> {
            bandList.removeAllViews();
            opt.bands.sort((a, b) -> Double.compare(a[0], b[0]));
            for (double[] bd : new ArrayList<>(opt.bands)) {
                LinearLayout row = new LinearLayout(this);
                row.setGravity(android.view.Gravity.CENTER_VERTICAL);
                TextView t = text(String.format(Locale.ROOT, "с %.2f мм — %s", bd[0], bd[1] < 0 ? "как было" : "головка " + ((int) bd[1] + 1) + " (" + opt.mats[(int) bd[1]] + ")"),
                        14, T.fg, false);
                Button del = new Button(this);
                del.setText("✕");
                del.setOnClickListener(v -> { opt.bands.remove(bd); showBands[0].run(); });
                row.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
                row.addView(del, new LinearLayout.LayoutParams(-2, -2));
                bandList.addView(row);
            }
        };
        showBands[0].run();
        Button addBand = new Button(this);
        addBand.setAllCaps(false);
        addBand.setText("🌈 Радуга — выбрать вариант");
        addBand.setOnClickListener(v -> bandEditor(showBands[0]));
        l.addView(addBand);
        l.addView(head("Поверхность снаружи (на ощупь)"));
        TextView texHint = text(TEX_HINT[indexOf(TEXES, opt.tex)], 12.5f, T.dim, false);
        l.addView(texTiles(texHint));
        l.addView(chips(new String[]{"мелко", "средне", "крупно"}, opt.texSize, i -> opt.texSize = i));
        l.addView(texHint);
        l.addView(text("Свой узор для цвета (например, белое тело — бисер, шарф — вязка):", 12.5f, T.dim, false));
        LinearLayout perSlot = new LinearLayout(this);
        for (int e = 0; e < 4; e++) {
            final int ee = e;
            Button b = new Button(this);
            b.setAllCaps(false);
            Runnable lbl = () -> b.setText((ee + 1) + ": " + (opt.texSlot[ee] == null ? "общий" : TEX_NAMES[Math.max(0, indexOf(TEXES, opt.texSlot[ee]))]));
            lbl.run();
            if (slotHas[ee]) b.setTextColor(color(slotColor[ee], T.fg));
            b.setOnClickListener(v -> {
                String[] items = new String[TEX_NAMES.length + 1];
                items[0] = "как общий";
                System.arraycopy(TEX_NAMES, 0, items, 1, TEX_NAMES.length);
                new android.app.AlertDialog.Builder(this).setTitle("Узор для слота " + (ee + 1))
                        .setItems(items, (d, w) -> { opt.texSlot[ee] = w == 0 ? null : TEXES[w - 1]; lbl.run(); saveOptions(); }).show();
            });
            perSlot.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        l.addView(perSlot);
        Switch slow = new Switch(this);
        slow.setText("🐢 Супер-медленно для мелких деталей — стенки 15 мм/с, мягкие ускорения, слой не быстрее 15 с; "
                + "обдув и сопло под пластик: PLA 100 % и −5°, PETG 30–60 % и 230° (первый слой 240°, стол 80°), ABS/ASA 20–35 %, TPU 60–80 %; "
                + "без усов: откат 0,8–1 мм, подъём 0,4 мм, накат. Скорость зашивается в файл при нарезке — "
                + "режимы на главной (Тихий/Стандартный/Быстрый) только ускоряют или замедляют уже нарезанный файл");
        slow.setTextSize(14);
        slow.setPadding(0, px(14), 0, 0);
        slow.setChecked(opt.slowSmall);
        slow.setOnCheckedChangeListener((v, on) -> { opt.slowSmall = on; if (on && Double.parseDouble(opt.layer) > 0.16) toast("Для мелких деталей лучше слой 0.12 мм"); });
        l.addView(slow);
        Switch fst = new Switch(this);
        fst.setText("⚡ Быстро (топперы, тираж) — слой не ждёт остывания дольше 5 с (при смене цвета он и так стоит), "
                + "заполнение 10 % (если выбрано больше 20 % — не меняется), внутренние стенки на полной скорости, башня очистки меньше (кроме PETG), ждущее сопло остывает и греется заранее, "
                + "чтобы не капало. Наружная стенка — как обычно. Со слоем 0.28 мм — ещё примерно на четверть быстрее");
        fst.setTextSize(14);
        fst.setPadding(0, px(10), 0, 0);
        fst.setChecked(opt.fast);
        fst.setOnCheckedChangeListener((v, on) -> { opt.fast = on; if (on && opt.slowSmall) { opt.slowSmall = false; slow.setChecked(false); } });
        slow.setOnCheckedChangeListener((v, on) -> { opt.slowSmall = on; if (on) { if (opt.fast) { opt.fast = false; fst.setChecked(false); } if (Double.parseDouble(opt.layer) > 0.16) toast("Для мелких деталей лучше слой 0.12 мм"); } });
        l.addView(fst);
        Switch lk = new Switch(this);
        lk.setText("🔗 Замок двух пластиков — на стыке деталей из разных слотов маленькие балки одного материала заходят в другой и через каждые 2 слоя меняют направление. "
                + "Держится механически, даже если пластики не свариваются (PLA и PETG). Детали должны касаться друг друга; стык лучше от 10 мм, тоньше 5 мм балок почти нет");
        lk.setTextSize(14);
        lk.setPadding(0, px(10), 0, 0);
        lk.setChecked(opt.lock);
        lk.setOnCheckedChangeListener((v, on) -> opt.lock = on);
        l.addView(lk);
        l.addView(head("Поддержки под нависаниями"));
        l.addView(chips(SUPPORT_NAMES, indexOf(SUPPORTS, opt.support), i -> opt.support = SUPPORTS[i]));
        l.addView(head("👕 Печать на ткани (толщина ткани)"));
        l.addView(chips(Fabric.THICK_NAMES, fabricIndex(), i -> opt.fabric = Fabric.THICK[i]));
        l.addView(head("💎 Прозрачный PETG — как стекло"));
        l.addView(chips(new String[]{"выкл", "вкл (слой 0.1, нить 0.7, 100 %, поток 1,1, 20 мм/с, 265 °C, без обдува)"}, opt.clear ? 1 : 0, i -> {
            opt.clear = i == 1;
            if (opt.clear) toast("Прозрачный PETG: печать в 3–4 раза дольше, деталь сплошная. Лучше для плоских и толстостенных деталей");
        }));
        l.addView(head("📱 Чехол из TPU — чтобы не растягивался (вид снаружи тот же)"));
        l.addView(chips(new String[]{"выкл", "TPU сплошной", "TPU + жёсткое ядро PETG", "Гибрид: спинка PETG, борта TPU + ядро"}, opt.tpuCase, i -> {
            opt.tpuCase = i;
            if (i == 2) toast("Ядро PETG внутри стенок: снаружи TPU. Смена головки на каждом слое — печать дольше");
            if (i == 3) toast("Спинка (дно чехла) целиком PETG — жёсткая; борта TPU с ядром PETG. Высоту спинки приложение находит само");
        }));
        l.addView(head("🪶 Облегчить — пусто внутри, рёбра сеткой, верх мостами (меньше пластика и времени)"));
        l.addView(chips(new String[]{"выкл", "рёбра через 30 мм", "рёбра через 20 мм (прочнее)"}, opt.light, i -> {
            opt.light = i;
            if (i > 0) toast("Внутри только рёбра, снизу без дна, первый слой крышки — медленным мостом между рёбрами. При 30 мм крышка может провиснуть, ровнее — 20 мм");
        }));
        l.addView(head("Прилипание к столу"));
        l.addView(chips(new String[]{"юбка (обводка рядом)", "кайма (поля вокруг)", "ничего"}, indexOf(ADHESIONS, opt.adhesion), i -> opt.adhesion = ADHESIONS[i]));
        Switch fn = new Switch(this);
        fn.setText("Мелкие детали — как в Orca/Bambu: точный контур, не выкидывать маленькие элементы (файл чуть больше)");
        fn.setChecked(opt.fine);
        fn.setOnCheckedChangeListener((x, on) -> opt.fine = on);
        l.addView(fn);
        l.addView(head("Модель на экране (на печать не влияет — печатается всегда полная)"));
        int vq0 = Arrays.binarySearch(VIEW_TRIS, Item.PREVIEW_TRIS);
        l.addView(chips(new String[]{"быстрее", "подробно", "максимум"}, Math.max(0, vq0), i -> {
            prefs.edit().putInt("viewQuality", i).apply();
            if (Item.PREVIEW_TRIS == VIEW_TRIS[i]) return;
            Item.PREVIEW_TRIS = VIEW_TRIS[i];
            for (Item it : new ArrayList<>(items)) work.execute(() -> { Item tmp = it.copy(); tmp.measure(); ui.post(() -> {
                it.pv = tmp.pv; it.pt = tmp.pt; it.pp = tmp.pp; it.pn = tmp.pn; it.pk = tmp.pk; it.ppart = tmp.ppart; it.recolorPreview(); bed.viewDirty = true; changed(); }); });
        }));
        Switch sp = new Switch(this);
        sp.setText("Ваза спиралью — одна стенка без шва, без крышки (быстро и мало пластика)");
        sp.setTextSize(14);
        sp.setChecked(opt.spiral);
        sp.setPadding(0, px(14), 0, 0);
        sp.setOnCheckedChangeListener((v, on) -> opt.spiral = on);
        l.addView(sp);
        l.addView(head("Пластик в головках (нажмите на кружок — цвет и марка)"));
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
            String brand = prefs.getString("slotBrand" + e, "");
            TextView lbl = text((e + 1) + (slotHas[e] ? "" : " (пусто)") + (brand.isEmpty() ? "" : "\n" + brand), 13, T.fg, true);
            r.addView(lbl, new LinearLayout.LayoutParams(px(78), -2));
            View.OnClickListener edit = v -> editSlot(ex, g, lbl);
            dot.setOnClickListener(edit); lbl.setOnClickListener(edit);
            r.addView(chips(MATS, indexOf(MATS, opt.mats[ex]), i -> { opt.mats[ex] = MATS[i]; prefs.edit().putString("slotMat" + ex, MATS[i]).apply(); }), new LinearLayout.LayoutParams(0, -2, 1));
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(-1, -2);
            rp.setMargins(0, 0, 0, px(6));
            l.addView(r, rp);
        }
        setDlg = new AlertDialog.Builder(this).setTitle("Настройки печати").setView(sv)
                .setPositiveButton("Готово", (d, w) -> { saveOptions(); renderSettings(); changed(); })
                .setOnDismissListener(d -> { saveOptions(); renderSettings(); changed(); })
                .show();
    }

    private AlertDialog setDlg;

    /** Настройки под эту модель: высота, толщина деталей, нависания, опора о стол — и три варианта. */
    private void autoSettings() {
        if (items.isEmpty()) { toast("Сначала добавьте модель"); return; }
        AlertDialog wait = new AlertDialog.Builder(this).setMessage("Смотрю модель…").setCancelable(false).show();
        new Thread(() -> {
            List<MeshIO.Mesh> placed = new ArrayList<>();
            List<Supports.Region> rs;
            double H = 0, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, vol = 0, area = 0, base = 0;
            try {
                for (SliceJob.Part p : Item.partsFor(items)) if (!p.cutting && !p.hole) placed.add(p.at == null ? p.mesh : p.mesh.transformed(p.at));
                for (MeshIO.Mesh m : placed) {
                    float[] v = m.v; int[] t = m.t;
                    for (int i = 0; i < v.length; i += 3) { H = Math.max(H, v[i + 2]); x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); }
                    for (int k = 0; k < t.length; k += 3) {
                        int a = t[k] * 3, b = t[k + 1] * 3, c = t[k + 2] * 3;
                        double ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2], wx = v[c] - v[a], wy = v[c + 1] - v[a + 1], wz = v[c + 2] - v[a + 2];
                        double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, L = Math.sqrt(nx * nx + ny * ny + nz * nz);
                        area += L / 2;
                        vol += (v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) - v[a + 1] * (v[b] * v[c + 2] - v[b + 2] * v[c]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c])) / 6;
                        if (L > 0 && nz / L < -0.9 && Math.max(v[a + 2], Math.max(v[b + 2], v[c + 2])) < 0.5) base += L / 2;
                    }
                }
                Supports.AIR_SPAN = tpuOnPlate() ? 15 : 40; rs = Supports.find(placed, 50);
            } catch (Throwable e) { rs = new ArrayList<>(); }
            final double h = H, w = Math.max(1, Math.min(x1 - x0, y1 - y0)), thick = area > 0 ? 2 * Math.abs(vol) / area : 5, bs = base;
            int crit = 0, mid = 0;
            for (Supports.Region r : rs) { if (r.level == 2) crit++; else if (r.level == 1) mid++; }
            final int c2 = crit, m1 = mid;
            ui.post(() -> { wait.dismiss(); autoPick(h, w, thick, bs, c2, m1); });
        }).start();
    }

    private void autoPick(double H, double w, double thick, double base, int crit, int mid) {
        boolean thin = thick < 2.5, tiny = H < 30, tall = H > 2.2 * w || base < 150;
        String sup = crit > 0 ? "pick" : "none", adh = tall ? "brim" : "skirt";
        // {слой, заполнение, узор, стенки, оболочка, шов, медленно, быстро, опоры, прилипание}
        Object[][] v = {
            {thin || tiny ? "0.2" : "0.28", 8, "grid", thin ? 3 : 2, "std", "shortest", false, true, sup, adh},
            {tiny ? "0.16" : "0.2", 15, "gyroid", thin ? 3 : 2, "std", "sharpest_corner", false, false, sup, adh},
            {H < 60 ? "0.12" : "0.16", 20, "gyroid", thin ? 4 : 3, "outer", "sharpest_corner", thin || tiny, false, crit + mid > 0 ? "pick" : "none", adh},
        };
        String[] names = {"⚡ Быстро и экономно", "⚖ Сбалансировано (советую)", "💎 Качество и прочность"};
        String why = String.format(Locale.ROOT, "Модель: высота %.0f мм, ширина %.0f мм, детали %s (≈%.1f мм), опора о стол %s, нависаний: критичных %d, средних %d.",
                H, w, thin ? "тонкие" : "толстые", thick, tall ? "мала — нужна кайма" : "хорошая", crit, mid);
        String[] items2 = new String[3];
        for (int i = 0; i < 3; i++) {
            Object[] o = v[i];
            items2[i] = names[i] + "\n   слой " + o[0] + " · " + o[1] + "% " + PATTERN_NAMES[indexOf(PATTERNS, (String) o[2])].toLowerCase(Locale.ROOT) + " · стенки " + o[3]
                    + ((boolean) o[6] ? " · медленно мелкое" : "") + ((boolean) o[7] ? " · быстро" : "")
                    + " · " + ("pick".equals(o[8]) ? "опоры: выберу места" : "без опор") + ("brim".equals(o[9]) ? " · кайма" : "");
        }
        new AlertDialog.Builder(this).setTitle("Авто по модели").setMessage(why.length() > 0 ? null : null)
                .setItems(items2, (d, i) -> {
                    Object[] o = v[i];
                    opt.layer = (String) o[0]; opt.infill = (int) o[1]; opt.pattern = (String) o[2]; opt.walls = (int) o[3]; opt.shell = (String) o[4];
                    opt.seam = (String) o[5]; opt.slowSmall = (boolean) o[6]; opt.fast = (boolean) o[7]; opt.support = (String) o[8]; opt.adhesion = (String) o[9];
                    opt.tex = "none"; java.util.Arrays.fill(opt.texSlot, null); opt.spiral = false; opt.topBottom = 0;
                    saveOptions(); renderSettings(); changed();
                    toast(names[i] + " — настройки поставлены");
                }).setNegativeButton("Отмена", null).show();
        toast(why);
    }

    // ------------------------------------------------------------------ нарезка
    private void slice() {
        if (editor != null) closeEditor();
        if (items.isEmpty()) { toast("Сначала добавьте модель"); return; }
        if (pack == null) { toast("Профили ещё загружаются, секунду…"); return; }
        for (Item it : items) if (!fits(it)) { sel = it; changed(); toast("«" + it.name + "» не помещается на столе (или заходит на угол прочистки справа спереди)"); return; }
        for (int i = 0; i < items.size(); i++) for (int j = i + 1; j < items.size(); j++)
            if (overlaps(items.get(i).box(), items.get(j).box(), -1)) { toast("Детали наезжают друг на друга — нажмите «Разложить»"); return; }
        File engine = new File(getApplicationInfo().nativeLibraryDir, "libcuraengine.so");
        if (!engine.exists()) { toast("Движок нарезки не найден в приложении"); return; }
        if (!locked() && filledPlates() > 1 && queueOut == null) {
            new AlertDialog.Builder(this).setTitle("Столов с деталями: " + filledPlates())
                    .setItems(new String[]{"Все столы — очередь печати", "Только этот стол (" + (plate + 1) + ")"}, (d, w) -> {
                        if (w == 0) sliceAll(engine); else sliceOne(engine);
                    }).show();
            return;
        }
        sliceOne(engine);
    }

    private void sliceOne(File engine) {
        int[] usedCheck = new int[4];
        for (Item it : items) for (ColorPlan.Group g : it.plan.groups) usedCheck[g.ext]++;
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

    private boolean noSupWarned;
    private void runSlice(File engine) {
        if ("pick".equals(opt.support) && !supportPicked) { pickSupports(engine); return; }
        if ("none".equals(opt.support) && !supportPicked && !noSupWarned) {          // без опор: предупредить, если они точно нужны
            new Thread(() -> {
                List<MeshIO.Mesh> placed = new ArrayList<>();
                List<Supports.Region> rs;
                try {
                    for (SliceJob.Part p : Item.partsFor(items)) if (!p.cutting && !p.hole) placed.add(p.at == null ? p.mesh : p.mesh.transformed(p.at));
                    Supports.AIR_SPAN = tpuOnPlate() ? 15 : 40; rs = Supports.find(placed, 50);
                } catch (Throwable e) { rs = new ArrayList<>(); }
                int crit = 0, mid = 0, air = 0;
                for (Supports.Region r : rs) { if (r.level == 2) crit++; else if (r.level == 1) mid++; if (r.air) air++; }
                final List<Supports.Region> regions = rs; final int c = crit, m = mid, ai = air;
                ui.post(() -> {
                    if (ai > 0) toast("✈ По воздуху (мостом, без опор): мест " + ai);
                    if (c + m == 0) { noSupWarned = true; runSlice(engine); noSupWarned = false; return; }
                    new AlertDialog.Builder(this).setTitle(c > 0 ? "⚠ Тут обязательно нужны опоры" : "Опоры желательны")
                            .setMessage((c > 0 ? "Критичных мест: " + c + " — мостом по воздуху их не перекрыть (висят или пролёт больше " + (int) Supports.AIR_SPAN + " мм). " : "") + (m > 0 ? "Средних: " + m + ". " : "") + (ai > 0 ? "Ещё " + ai + " мест напечатаю по воздуху сам." : ""))
                            .setPositiveButton("Выбрать опоры", (d, w) -> showSupports(engine, placed, regions))
                            .setNegativeButton("Печатать без", (d, w) -> { noSupWarned = true; runSlice(engine); noSupWarned = false; }).show();
                });
            }).start();
            return;
        }
        supportPicked = false;
        runSlice0(engine);
    }

    /** Где нужны опоры: каждое место — с номером на картинке, размером, высотой, граммами и советом; человек оставляет нужные. */
    private void pickSupports(File engine) {
        AlertDialog wait = new AlertDialog.Builder(this).setMessage("Ищу нависания…").setCancelable(false).show();
        new Thread(() -> {
            List<MeshIO.Mesh> placed = new ArrayList<>();
            List<Supports.Region> rs;
            try {
                for (SliceJob.Part p : Item.partsFor(items)) if (!p.cutting && !p.hole) placed.add(p.at == null ? p.mesh : p.mesh.transformed(p.at));
                Supports.AIR_SPAN = tpuOnPlate() ? 15 : 40; rs = Supports.find(placed, 50);
            } catch (Throwable e) { rs = new ArrayList<>(); }
            final List<Supports.Region> regions = rs;
            ui.post(() -> { wait.dismiss(); showSupports(engine, placed, regions); });
        }).start();
    }

    private void showSupports(File engine, List<MeshIO.Mesh> placed, List<Supports.Region> rs) {
        if (rs.isEmpty()) {
            toast("Нависаний нет — печатаю без опор");
            pickedSupport = null; supportPicked = true; runSlice(engine); return;
        }
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(16), px(8), px(16), px(8));
        android.widget.ImageView img = new android.widget.ImageView(this);
        img.setAdjustViewBounds(true);
        l.addView(img, new LinearLayout.LayoutParams(-1, -2));
        TextView sum = text("", 14, T.fg, true);
        l.addView(sum);
        l.addView(text("Оранжевым — где опора будет, серо-синим — где уберу. Номера на картинке — как в списке (вид спереди и сверху).", 12, T.dim, false));
        List<android.widget.CheckBox> boxes = new ArrayList<>();
        Runnable refresh = () -> {
            img.setImageBitmap(supportPicture(placed, rs));
            int k = 0; double g = 0;
            for (Supports.Region r : rs) if (r.keep) { k++; g += r.grams; }
            sum.setText(String.format(Locale.ROOT, "Опор: %d из %d мест · ≈%.1f г", k, rs.size(), g));
        };
        int nOpt = 0;
        for (Supports.Region r : rs) if (r.level == 0) nOpt++;
        TextView more = text(nOpt > 0 ? "▸ ещё мелкие, по желанию: " + nOpt + " (показать)" : "", 13, 0xFF1A73E8, true);
        List<View> opts = new ArrayList<>();
        for (int lv = 2; lv >= 0; lv--) for (Supports.Region r : rs) {
            if (r.level != lv) continue;
            android.widget.CheckBox cb = new android.widget.CheckBox(this);
            if (lv == 0) opts.add(cb);
            if (lv == 2) cb.setTextColor(0xFFD93025);
            cb.setText((lv == 2 ? "❗ " : lv == 1 ? "• " : "") + r.label());
            cb.setChecked(r.keep);
            cb.setOnCheckedChangeListener((v, on) -> { r.keep = on; refresh.run(); });
            cb.setTag(r);
            boxes.add(cb);
            if (lv == 0 && opts.size() == 1) l.addView(more);
            l.addView(cb);
            if (lv == 0) cb.setVisibility(View.GONE);
        }
        more.setOnClickListener(v -> { for (View o : opts) o.setVisibility(View.VISIBLE); more.setVisibility(View.GONE); });
        LinearLayout row = new LinearLayout(this);
        String[] bn = {"критичные", "+средние", "все", "ни одной"};
        for (int i = 0; i < 4; i++) {
            final int w = i;
            Button b = new Button(this);
            b.setText(bn[i]); b.setAllCaps(false); b.setTextSize(12);
            b.setOnClickListener(v -> { for (android.widget.CheckBox cb : boxes) { int lv = ((Supports.Region) cb.getTag()).level; cb.setChecked(w == 0 ? lv == 2 : w == 1 ? lv >= 1 : w == 2); } });
            row.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        l.addView(row);
        // опора другим пластиком: PLA к PETG (и наоборот) не прилипает — снимается рукой, низ модели гладкий
        int mExt = 0;
        for (Item it : items) if (!it.plan.groups.isEmpty()) { mExt = it.plan.groups.get(0).ext; break; }
        final String mMat = opt.mats[mExt];
        int best = -1;
        for (int e = 0; e < 4; e++) if (slotHas[e] && !opt.mats[e].equals(mMat) && (best < 0 || ("PLA".equals(opt.mats[e]) || "PETG".equals(opt.mats[e])))) best = e;
        if (supSlot == -2) supSlot = best;
        l.addView(text("Опора мостиками (меньше пластика, легко отламывается)", 14, T.fg, true));
        l.addView(text("Под нависанием ставятся тонкие рёбра, а между ними потолок печатается мостом по воздуху. Реже — меньше пластика, но потолок может чуть провиснуть. Рёбра: редко 12 / средне 8 / часто 5,5 мм; для TPU чаще — 7 / 5 / 3,5 мм. Для чехлов: «средне».", 12, T.dim, false));
        android.widget.RadioGroup bg = new android.widget.RadioGroup(this);
        bg.setOrientation(LinearLayout.HORIZONTAL);
        String[] bnm = {"обычная", "редко", "средне", "часто"};
        for (int i = 0; i < 4; i++) { android.widget.RadioButton rb = new android.widget.RadioButton(this); rb.setText(bnm[i]); rb.setTextSize(12); rb.setId(200 + i); bg.addView(rb); }
        bg.check(200 + supBridge);
        bg.setOnCheckedChangeListener((gr, id) -> supBridge = id - 200);
        android.widget.HorizontalScrollView bsv = new android.widget.HorizontalScrollView(this);
        bsv.addView(bg);
        l.addView(bsv);
        l.addView(text("Чем печатать опоры", 14, T.fg, true));
        android.widget.RadioGroup rg = new android.widget.RadioGroup(this);
        android.widget.RadioButton same = new android.widget.RadioButton(this);
        same.setText("Тем же пластиком (" + mMat + ") — с зазором, снимать труднее"); same.setId(100);
        rg.addView(same);
        for (int e = 0; e < 4; e++) {
            if (!slotHas[e] || opt.mats[e].equals(mMat)) continue;
            android.widget.RadioButton rb = new android.widget.RadioButton(this);
            rb.setText("Головка " + (e + 1) + " · " + opt.mats[e] + " — к " + mMat + " не прилипнет, снимается рукой" + (e == best ? " (советую)" : ""));
            rb.setId(101 + e);
            rg.addView(rb);
        }
        rg.check(supSlot >= 0 ? 101 + supSlot : 100);
        rg.setOnCheckedChangeListener((gr, id) -> supSlot = id == 100 ? -1 : id - 101);
        l.addView(rg);
        if (best < 0) l.addView(text("Совет: заправьте " + ("PLA".equals(mMat) ? "PETG" : "PLA") + " в свободную головку — опора из него к " + mMat + " не прилипнет и снимется рукой, а низ будет гладким.", 12, T.dim, false));
        double low = 0;                                            // критичное место у самого низа — проще утопить модель в стол
        for (Supports.Region r : rs) if (r.level == 2 && r.z1 < 4) low = Math.max(low, r.z1);
        final double sinkBy = Math.ceil((low + 0.05) * 10) / 10;
        final AlertDialog[] dlg = {null};
        if (low > 0) {
            Button sk = new Button(this);
            sk.setAllCaps(false);
            sk.setText(String.format(Locale.ROOT, "⬇ Опустить в стол на %.1f мм — низ срежется, опора не нужна", sinkBy));
            sk.setOnClickListener(v -> {
                for (Item it : items) it.sink += sinkBy;
                if (dlg[0] != null) dlg[0].dismiss();
                changed();
                toast(String.format(Locale.ROOT, "Опустил на %.1f мм", sinkBy));
                pickSupports(engine);
            });
            l.addView(sk);
        }
        refresh.run();
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        dlg[0] = new AlertDialog.Builder(this).setTitle("Поддержки — где ставить").setView(sv)
                .setPositiveButton("Нарезать", (d, w) -> {
                    pickedSupport = Supports.mesh(rs);
                    supportPicked = true;
                    runSlice(engine);
                }).setNegativeButton("Отмена", null).show();
    }

    /** На столе есть модель из TPU — мосты короче (мягкая нить провисает). */
    private boolean tpuOnPlate() {
        for (Item it : items) for (int k = 0; k < it.plan.groups.size(); k++) { int e = it.plan.groups.get(k).ext; if (e >= 0 && e < 4 && opt.mats[e] != null && opt.mats[e].startsWith("TPU")) return true; }
        return false;
    }

    /** Картинка: модель серым (спереди и сверху), места опор цветом и номером. */
    private android.graphics.Bitmap supportPicture(List<MeshIO.Mesh> placed, List<Supports.Region> rs) {
        double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z1 = 1;
        for (MeshIO.Mesh m : placed) for (int i = 0; i < m.v.length; i += 3) {
            x0 = Math.min(x0, m.v[i]); x1 = Math.max(x1, m.v[i]); y0 = Math.min(y0, m.v[i + 1]); y1 = Math.max(y1, m.v[i + 1]); z1 = Math.max(z1, m.v[i + 2]);
        }
        int W = 900, gap = 30;
        double w = Math.max(1, x1 - x0), sc = (W - gap) / 2.0 / w;
        double hz = z1 * sc, hy = (y1 - y0) * sc;
        if (Math.max(hz, hy) > 700) { sc *= 700 / Math.max(hz, hy); }
        int H = (int) Math.max(z1 * sc, (y1 - y0) * sc) + 20;
        android.graphics.Bitmap bm = android.graphics.Bitmap.createBitmap(W, H, android.graphics.Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bm);
        c.drawColor(0xFFF4F4F4);
        Paint p = new Paint();
        p.setColor(0xFF9AA0A6);
        int off = (int) ((x1 - x0) * sc) + gap;
        for (MeshIO.Mesh m : placed) {
            int step = Math.max(1, m.v.length / 3 / 120000);
            for (int i = 0; i < m.v.length; i += 3 * step) {
                float x = (float) ((m.v[i] - x0) * sc);
                c.drawPoint(x, (float) (H - 10 - m.v[i + 2] * sc), p);
                c.drawPoint(off + x, (float) (10 + (y1 - m.v[i + 1]) * sc), p);
            }
        }
        Paint t = new Paint(Paint.ANTI_ALIAS_FLAG);
        t.setTextSize(30); t.setFakeBoldText(true);
        for (Supports.Region r : rs) {
            p.setColor(r.keep ? 0xFFFF8A00 : 0xFF7E9CC0);
            for (float[] f : r.faces) for (int k = 0; k < 9; k += 3) {
                float x = (float) ((f[k] - x0) * sc);
                float zb = (float) (H - 10 - f[k + 2] * sc);
                c.drawRect(x - 2, zb - 2, x + 2, zb + 2, p);
                if (r.keep) c.drawLine(x, zb, x, H - 10, p);
                float yy = (float) (10 + (y1 - f[k + 1]) * sc);
                c.drawRect(off + x - 2, yy - 2, off + x + 2, yy + 2, p);
            }
            t.setColor(r.keep ? 0xFFB34700 : 0xFF2F4F7F);
            c.drawText(String.valueOf(r.id), (float) ((r.cx - x0) * sc) + 6, (float) (H - 10 - r.cz * sc) - 6, t);
            c.drawText(String.valueOf(r.id), off + (float) ((r.cx - x0) * sc) + 6, (float) (10 + (y1 - r.cy) * sc) - 6, t);
        }
        return bm;
    }

    private void runSlice0(File engine) {
        final MeshIO.Mesh supMesh = "pick".equals(opt.support) ? pickedSupport : null;
        pendingKey = sceneKey();
        final List<SliceJob.Part> parts = new ArrayList<>();
        final List<Item> snapshot = new ArrayList<>();
        for (Item it : items) snapshot.add(it.copy());
        String base = items.size() == 1 ? items.get(0).name : items.get(0).name + "_i_eshche_" + (items.size() - 1);
        base = base.replaceAll("(?i)\\.(stl|3mf)$", "");
        final String outName = SliceInfo.safeName(base + (queueOut != null ? "_stol" + (queuePos + 1) : "") + "_" + opt.layer.replace(".", "") + (locked() ? "_prodolzhenie" : "") + ".gcode");
        byte[] expected = null;                                // как должно выглядеть — картинка стола для ИИ-агента
        try {
            android.graphics.Bitmap eb = android.graphics.Bitmap.createBitmap(Math.max(1, bed.getWidth()), Math.max(1, bed.getHeight()), android.graphics.Bitmap.Config.ARGB_8888);
            bed.draw(new Canvas(eb));
            java.io.ByteArrayOutputStream eo = new java.io.ByteArrayOutputStream();
            eb.compress(android.graphics.Bitmap.CompressFormat.JPEG, 85, eo);
            expected = eo.toByteArray();
        } catch (Throwable ignored) { }
        final byte[] expectedJpg = expected;
        int[] slotInts = new int[4];
        for (int e = 0; e < 4; e++) slotInts[e] = slotHas[e] ? color(slotColor[e], 0xFF808080) : 0;
        final String colorsTxt = Agent.colorsInfo(items, slotInts, opt.mats);

        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(22), px(14), px(22), px(4));
        TextView stage = text("Готовлю модели…", 15, T.fg, false);
        ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(6);
        pb.setProgress(0);
        TextView clock = text("", 13, T.dim, false);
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
                parts.addAll(Item.partsFor(snapshot));
                opt.supOther = false; opt.supExt = -1; opt.supBridge = supBridge;
                if (supMesh != null && !parts.isEmpty()) {
                    int se = parts.get(0).extruder;
                    if (supSlot >= 0 && supSlot < 4 && slotHas[supSlot] && !opt.mats[supSlot].equals(opt.mats[se])) { se = supSlot; opt.supOther = true; }
                    SliceJob.Part sp = new SliceJob.Part(supMesh, se); sp.support = true; parts.add(sp); opt.supExt = se;
                }
                opt.pauses = Item.pausesFor(snapshot, prefs.getInt("insPauseSec", 180));
                File sceneDir = new File(getFilesDir(), "scene");
                long tris = 0;
                for (SliceJob.Part p : parts) tris += p.mesh.t.length / 3;
                try {                                                // стол для «супер-старта» и агента — не мешает нарезке, если не сохранился
                    if (tris > 3_000_000) throw new java.io.IOException("слишком большая сцена");
                    Scene.save(sceneDir, snapshot, opt, outName);
                    Scene.putFile(sceneDir, "expected.jpg", expectedJpg);
                    for (Item it : snapshot) if (it.photo != null) { Scene.putFile(sceneDir, "photo.jpg", it.photo); break; }
                    Scene.putFile(sceneDir, "colors.txt", colorsTxt.getBytes(StandardCharsets.UTF_8));
                } catch (Throwable se) { try { Scene.deleteAll(new File(sceneDir.getPath() + ".tmp")); } catch (Throwable ignored) { } }
                String dip = prefs.getString("deskIp", "");          // стол — и на ноутбук-мост
                if (!dip.isEmpty()) new Thread(() -> { try { Desk.pushScene(dip, prefs.getString("deskToken", ""), sceneDir); } catch (Throwable ignored) { } }).start();
                File workDir = new File(getCacheDir(), "slice_work");
                File[] old = workDir.listFiles();
                if (old != null) for (File o : old) o.delete();
                ui.post(() -> { pb.setProgress(1); stage.setText("Запускаю движок…"); });
                SliceJob.Result r = SliceJob.run(engine, pack, opt, parts, workDir, outName,
                        (s, n, name) -> ui.post(() -> { pb.setProgress(1 + s); stage.setText(name + "…"); }), proc);
                File outDir = new File(getFilesDir(), "sliced");
                outDir.mkdirs();
                File[] prev = outDir.listFiles();                  // хранить только последние файлы
                int keepN = Math.max(5, plates.size() + 3);         // файлы очереди не стираются
                if (prev != null && prev.length > keepN) {
                    Arrays.sort(prev, (a, b) -> Long.compare(a.lastModified(), b.lastModified()));
                    for (int i = 0; i < prev.length - keepN; i++) prev[i].delete();
                }
                File dst = new File(outDir, outName);
                {                                                   // остановки для закладных — для уведомления «положите магниты»
                    StringBuilder ps = new StringBuilder();
                    for (int k = 0; k < r.pauseLayers.size(); k++) ps.append(k > 0 ? ";" : "").append(r.pauseLayers.get(k)[0]).append('|').append(r.pauseLayers.get(k)[1]).append('|').append(r.pauseWhat.get(k).replace(";", ","));
                    String key = "insPause_" + SliceInfo.safeName(outName);
                    if (ps.length() > 0) prefs.edit().putString(key, ps.toString()).apply(); else prefs.edit().remove(key).apply();
                }
                if (locked()) {                                    // оставить только слои выше места остановки
                    ui.post(() -> stage.setText("Отрезаю уже напечатанное…"));
                    Resume.Info ri = Resume.cut(r.gcode, dst, resumeZ, 1.27);
                    r.gcode.delete();
                    r.seconds = (int) ri.seconds;
                    r.grams = ri.grams;
                    r.totalGrams = ri.grams[0] + ri.grams[1] + ri.grams[2] + ri.grams[3];
                } else if (!r.gcode.renameTo(dst)) { copy(new java.io.FileInputStream(r.gcode), dst); r.gcode.delete(); }
                ui.post(() -> {
                    dlg.dismiss();
                    if (queueOut != null) { queueOut.add(new String[]{dst.getPath(), outName, String.valueOf(r.seconds), String.valueOf(r.totalGrams)}); nextPlateSlice(engine); }
                    else done(dst, outName, r, System.currentTimeMillis() - t0);
                });
            } catch (Throwable e) {
                ui.post(() -> {
                    dlg.dismiss();
                    queueOut = null;
                    if (cancelled[0]) { toast("Нарезка отменена"); return; }
                    new AlertDialog.Builder(this).setTitle("Не получилось нарезать").setMessage(e instanceof OutOfMemoryError
                                    ? "Не хватило памяти телефона. Уберите лишние детали со стола или разделите их на два стола (＋ стол) и нарежьте по очереди."
                                    : String.valueOf(e.getMessage()))
                            .setPositiveButton("Понятно", null).show();
                });
            }
        }).start();
    }

    private void done(File f, String name, SliceJob.Result r, long ms) {
        StringBuilder s = new StringBuilder();
        s.append(String.format(Locale.ROOT, "Печать: %d ч %02d мин\nПластик: %.1f г", r.seconds / 3600, r.seconds % 3600 / 60, r.totalGrams));
        for (int e = 0; e < 4; e++) if (r.grams[e] > 0.05) s.append(String.format(Locale.ROOT, "\n   головка %d (%s): %.1f г", e + 1, opt.mats[e], r.grams[e]));
        if (r.supportGrams > 0.05) s.append(String.format(Locale.ROOT, "\nиз них опоры: %.1f г", r.supportGrams));
        if (r.note != null) s.append("\n⚠ ").append(r.note);
        if (r.towerGrams > 0.05) s.append(String.format(Locale.ROOT, "\nиз них башня очистки (сзади справа): %.1f г, сторона %.0f мм%s", r.towerGrams, opt.towerSize, opt.towerSize < 30 ? " — мелкая печать, экономно" : ""));
        if (r.towerGrams > 0.05) s.append("\n\n").append(Kopilka.forecast(this, r.towerBy));
        s.append(String.format(Locale.ROOT, "\nНарезано за %d с (время печати — оценка).", ms / 1000));
        boolean pla = false;
        for (int e = 0; e < 4; e++) pla |= r.grams[e] > 0.05 && "PLA".equals(opt.mats[e]);
        if (pla) s.append("\n\n⚠ PLA: перед печатью откройте переднюю дверцу и снимите верхнюю крышку — в закрытой камере станет жарко и мелкие детали поплывут.");
        if (locked()) s.insert(0, String.format(Locale.ROOT, "Продолжение со слоя %d (%.2f мм).\n", resumeLayer, resumeZ));
        int changes = 0;
        double fillLen = 0, allLen = 0;                   // для совета «облегчить»: сколько пути — заполнение
        try (java.io.BufferedReader br = new java.io.BufferedReader(new java.io.FileReader(f))) {
            String l, type = ""; double x = 0, y = 0;
            while ((l = br.readLine()) != null) {
                if (l.length() == 2 && l.charAt(0) == 'T' && Character.isDigit(l.charAt(1))) { changes++; continue; }
                if (l.startsWith(";TYPE:")) { type = l.substring(6).trim(); continue; }
                if (!(l.startsWith("G1 ") || l.startsWith("G0 "))) continue;
                double nx = x, ny = y; boolean e = false;
                for (String w : l.split(" ")) {
                    if (w.isEmpty()) continue;
                    char c = w.charAt(0);
                    try {
                        if (c == 'X') nx = Double.parseDouble(w.substring(1)); else if (c == 'Y') ny = Double.parseDouble(w.substring(1));
                        else if (c == 'E' && Double.parseDouble(w.substring(1)) > 0) e = true;
                    } catch (NumberFormatException ignored) { }
                }
                if (e && l.startsWith("G1") && !type.startsWith("PRIME") && !type.startsWith("SKIRT")) {
                    double d = Math.hypot(nx - x, ny - y); allLen += d; if (type.equals("FILL")) fillLen += d;
                }
                x = nx; y = ny;
            }
        } catch (Exception ignored) { }
        if (opt.light == 0 && allLen > 0) {
            double fillG = (r.totalGrams - r.towerGrams - r.supportGrams) * fillLen / allLen, save = fillG * 0.7;
            if (save > 8) s.append(String.format(Locale.ROOT, "\n\n💡 Можно облегчить: заполнение — %.0f г. В настройках «🪶 Облегчить → рёбра через 30 мм»: примерно −%.0f г пластика и меньше времени (низ без сплошного дна, верх мостами).", fillG, save));
        }
        if (changes > 0) s.append(String.format(Locale.ROOT, "\nСмен сопла: %d.", changes));
        lastFile = f; lastName = name; lastSummary = s.toString(); lastKey = pendingKey;
        showPreview(f, name, lastSummary);
    }

    final java.util.concurrent.ExecutorService prevPool = java.util.concurrent.Executors.newSingleThreadExecutor();
    File lastFile;
    String lastName, lastSummary;
    String lastKey = "", pendingKey = "";

    /** Что влияет на нарезку: детали, их место, цвета, сопла, полости, настройки. Совпало — готовый файл ещё верен. */
    String sceneKey() {
        StringBuilder b = new StringBuilder();
        b.append(opt.fabric).append(opt.layer).append(opt.infill).append(opt.walls).append(opt.pattern).append(opt.support).append(opt.adhesion).append(opt.spiral).append(opt.fine)
                .append(opt.tpuCase).append(opt.clear ? 'C' : 'c').append('L').append(opt.light).append(supBridge).append(opt.shell).append(opt.topBottom).append(opt.seam).append(opt.slowSmall).append(opt.lock ? 'Z' : 'z').append(opt.fast).append(String.join(",", opt.mats)).append(locked()).append(resumeZ).append('|');
        for (Item it : items) {
            b.append(System.identityHashCode(it.parts)).append(':').append(it.x).append(',').append(it.y).append(',').append(it.rot).append(',').append(it.scale)
                    .append(Arrays.toString(it.pre)).append(it.cavKeyNow());
            for (MeshIO.Mesh m : it.parts) b.append('t').append(System.identityHashCode(m.tc));
            for (ColorPlan.Group g : it.plan.groups) b.append('e').append(g.ext);
            b.append(';');
        }
        return b.toString();
    }

    /** «👁»: последний результат, если стол с тех пор не меняли; иначе — нарезать заново. */
    private void previewLast() {
        if (lastFile != null && lastFile.exists() && lastKey.equals(sceneKey())) showPreview(lastFile, lastName, lastSummary);
        else if (items.isEmpty()) toast("Сначала добавьте модель");
        else { toast("Нарезаю — и сразу покажу, как выйдет"); slice(); }
    }

    /** «Как будет напечатано»: готовый файл в цветах пластика сопел, с полосами слоёв; поворот пальцем. */
    private void showPreview(File f, String name, String summary) {
        android.app.Dialog dlg = new android.app.Dialog(this, android.R.style.Theme_DeviceDefault_NoActionBar);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setBackgroundColor(T.bg);
        l.setPadding(px(14), px(14), px(14), px(14));
        TextView t = text("Как будет напечатано", 20, T.fg, true);
        l.addView(t);
        TextView sub = text("Поверните пальцем.", 12.5f, T.dim, false);
        l.addView(sub);
        if (summary != null) { TextView sm = text(summary, 13, T.fg, false); sm.setPadding(0, px(6), 0, 0); l.addView(sm); }
        android.widget.ImageView iv = new android.widget.ImageView(this);
        iv.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
        LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(-1, 0, 1);
        ip.setMargins(0, px(8), 0, px(8));
        l.addView(iv, ip);
        LinearLayout legend = new LinearLayout(this);
        int[] slotCols = new int[4], modelCols = new int[4];
        for (int e = 0; e < 4; e++) slotCols[e] = color(opt.colors[e], 0xFF808080);
        double[] best = new double[4];                                   // цвет модели на каждом сопле — по большему расходу
        boolean anyModel = false;
        for (Item it : items) for (ColorPlan.Group g : it.plan.groups)
            if (g.rgb != 0 && g.amount + 1e-9 > best[g.ext]) { best[g.ext] = g.amount + 1e-9; modelCols[g.ext] = g.rgb | 0xFF000000; anyModel = true; }
        for (int e = 0; e < 4; e++) if (modelCols[e] == 0) modelCols[e] = slotCols[e];
        final int[] cols = (anyModel ? modelCols : slotCols).clone();
        Runnable[] fillLegend = new Runnable[1];
        fillLegend[0] = () -> {
            legend.removeAllViews();
            for (int e = 0; e < 4; e++) {
                TextView c = text("  " + (e + 1) + " " + opt.mats[e] + "  ", 12.5f, T.fg, false);
                GradientDrawable sw = shape(cols[e], 6);
                sw.setSize(px(14), px(14));
                c.setCompoundDrawablesRelativeWithIntrinsicBounds(sw, null, null, null);
                legend.addView(c);
            }
        };
        fillLegend[0].run();
        HorizontalScrollView lh = new HorizontalScrollView(this);
        lh.addView(legend);
        l.addView(lh);
        Runnable[] redraw = new Runnable[1];
        if (anyModel) l.addView(chips2(new String[]{"цвета модели", "пластик в соплах"}, 0, i -> {
            System.arraycopy(i == 0 ? modelCols : slotCols, 0, cols, 0, 4);
            fillLegend[0].run();
            if (redraw[0] != null) redraw[0].run();
        }));
        final int[] mode = {1};                                          // 0 — линии, 1 — как в жизни, 2 — как в жизни лицом вверх
        final boolean[] modeTouched = {false};
        LinearLayout modeBox = new LinearLayout(this);
        Runnable[] fillMode = new Runnable[1];
        fillMode[0] = () -> {
            modeBox.removeAllViews();
            modeBox.addView(chips2(new String[]{"линии", "как в жизни", "лицом вверх"}, mode[0], i -> {
                mode[0] = i; modeTouched[0] = true;
                if (redraw[0] != null) redraw[0].run();
            }), new LinearLayout.LayoutParams(-1, -2));
        };
        fillMode[0].run();
        l.addView(modeBox);
        l.addView(row(btn("Изменить", T.btn, v -> dlg.dismiss()), btn("▶ Печатать…", T.accent, v -> {
            dlg.dismiss();
            setResult(RESULT_OK, new Intent().putExtra(RES_FILE, f.getPath()).putExtra(RES_NAME, name).putExtra(RES_RESUME, locked()));
            finish();
        })));
        dlg.setContentView(l);
        dlg.show();
        final double[] view = {bed.az, Math.max(12, bed.top ? 20 : bed.el)};
        final PrintPreview[] pv = {null};
        final boolean[] busy = {false}, again = {false}, dragging = {false};
        final int[][] pxBuf = {null};
        final int[] bgc = {T.bg};
        Runnable[] draw = new Runnable[1];
        draw[0] = () -> {
            if (pv[0] == null) return;
            if (busy[0]) { again[0] = true; return; }
            busy[0] = true;
            final double az = view[0], el = view[1];
            final boolean fast = dragging[0];                      // пальцем крутят — быстро и грубо, отпустили — во всех деталях
            int W = Math.max(200, iv.getWidth() / 2 * 2), H = Math.max(200, iv.getHeight() / 2 * 2);
            final int md = mode[0];
            int cap = md > 0 ? (fast ? 420 : 1200) : fast ? 640 : 1600;
            final int w = Math.min(cap, W), h = Math.min(cap * H / Math.max(1, W), H);
            final int stride = fast ? Math.max(1, pv[0].n / 120000) : 1;
            prevPool.execute(() -> {
                android.graphics.Bitmap b = null;
                try {
                    int[] px = new int[w * h];
                    if (md > 0) pv[0].renderReal(px, w, h, az, el, cols, 0xFFCFCDC8, md == 2);   // светлый стол — видно тени, как на фото
                    else pv[0].render(px, w, h, az, el, cols, bgc[0], stride);
                    b = android.graphics.Bitmap.createBitmap(px, w, h, android.graphics.Bitmap.Config.ARGB_8888);
                } catch (Throwable ignored) { }
                final android.graphics.Bitmap fb = b;
                ui.post(() -> {
                    if (fb != null && dlg.isShowing()) iv.setImageBitmap(fb);
                    busy[0] = false;
                    if (again[0] && dlg.isShowing()) { again[0] = false; draw[0].run(); }
                });
            });
        };
        redraw[0] = draw[0];
        sub.setText("Читаю файл…");
        prevPool.execute(() -> {                                   // своя очередь: не ждёт другие фоновые задачи
            try {
                PrintPreview p = PrintPreview.load(f, Runtime.getRuntime().maxMemory() >= 384L << 20 ? 1_500_000 : 500_000);   // все видимые линии
                final boolean flip = p.faceOnBed();
                ui.post(() -> {
                    pv[0] = p;
                    if (flip && !modeTouched[0]) { mode[0] = 2; fillMode[0].run(); }
                    sub.setText(flip ? "Рисунок печатается на столе — показан лицом вверх, как снимете. Поверните пальцем." : "Поверните пальцем.");
                    iv.post(draw[0]);
                });
            } catch (OutOfMemoryError e) {
                ui.post(() -> sub.setText("Файл слишком большой для показа на телефоне — но печатать его можно"));
            } catch (Throwable e) { ui.post(() -> sub.setText("Не получилось прочитать: " + e.getMessage())); }
        });
        final float[] last = new float[2];
        iv.setOnTouchListener((v, e) -> {
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) { last[0] = e.getX(); last[1] = e.getY(); dragging[0] = true; return true; }
            if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL) { dragging[0] = false; draw[0].run(); return true; }
            if (e.getActionMasked() == MotionEvent.ACTION_MOVE) {
                view[0] = (view[0] - (e.getX() - last[0]) * 0.4) % 360;
                view[1] = Math.max(0, Math.min(89, view[1] + (e.getY() - last[1]) * 0.3));
                last[0] = e.getX(); last[1] = e.getY();
                draw[0].run();
            }
            return true;
        });
    }

    // ------------------------------------------------------------------ стол
    /** Стол и модели в объёме (или сверху): настоящая форма модели с тенями. Пальцем — двигать деталь или вращать вид. */
    private HoloView stage; private final int[] stA = new int[2], stB = new int[2];

    final class BedView extends View {
        final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG), txt = new Paint(Paint.ANTI_ALIAS_FLAG), tri = new Paint();
        final Path path = new Path();
        double az = 25, el = 38;                          // вид: поворот вокруг стола и наклон (90 — строго сверху)
        boolean top;
        float s, ox, oy;
        double ca, sa, ce, se;
        Item drag;
        boolean movedItem;
        boolean orbit, two;
        float lx, ly;
        double startDist, startAng, startScale, startRot;
        float[] vbuf = new float[0], dbuf = new float[0], sbuf = new float[0];
        int[] colbuf = new int[0];
        float[] svbuf = new float[0];
        int[] cbuf = new int[(0) * 2];
        long[] keys = new long[0];

        BedView(Context c) {
            super(c);
            txt.setTextSize(11 * dp);
            txt.setTextAlign(Paint.Align.CENTER);
            if (android.os.Build.VERSION.SDK_INT < 29) setLayerType(LAYER_TYPE_SOFTWARE, null);   // drawVertices
        }

        void setTop(boolean t) { top = t; invalidate(); }

        // мир (мм стола) → экран; up — вверх по экрану, depth — к зрителю
        float[] proj(double wx, double wy, double wz, float[] o) {
            double px = wx - BED / 2, py = wy - BED / 2;
            double x1 = ca * px + sa * py, y1 = -sa * px + ca * py;
            double up = y1 * se + wz * ce;
            o[0] = (float) (ox + s * x1);
            o[1] = (float) (oy - s * up);
            o[2] = (float) (-y1 * ce + wz * se);
            return o;
        }

        void camera() {
            double a = top ? 0 : az, e = top ? 90 : el;
            ca = Math.cos(Math.toRadians(a)); sa = Math.sin(Math.toRadians(a));
            ce = Math.cos(Math.toRadians(e)); se = Math.sin(Math.toRadians(e));
            List<double[]> pts = new ArrayList<>();                      // углы стола + верх каждой детали
            if (editor == null) for (double[] c : new double[][]{{0, 0}, {BED, 0}, {0, BED}, {BED, BED}}) pts.add(new double[]{c[0], c[1], 0});
            else {                                                         // редактор: крупно сама деталь
                double[] b = editItem.box();
                double hz = editItem.h * editItem.scale;
                for (double[] c : new double[][]{{b[0], b[1]}, {b[2], b[1]}, {b[0], b[3]}, {b[2], b[3]}}) { pts.add(new double[]{c[0], c[1], 0}); pts.add(new double[]{c[0], c[1], hz}); }
            }
            for (Item it : editor != null ? new ArrayList<Item>() : items) {
                double[] b = it.box();
                double hz = it.h * it.scale;
                for (double[] c : new double[][]{{b[0], b[1]}, {b[2], b[1]}, {b[0], b[3]}, {b[2], b[3]}}) pts.add(new double[]{c[0], c[1], hz});
            }
            double minX = 1e9, maxX = -1e9, minU = 1e9, maxU = -1e9;
            for (double[] c : pts)
                for (double z : new double[]{c[2]}) {
                    double px = c[0] - BED / 2, py = c[1] - BED / 2;
                    double x1 = ca * px + sa * py, y1 = -sa * px + ca * py, up = y1 * se + z * ce;
                    minX = Math.min(minX, x1); maxX = Math.max(maxX, x1); minU = Math.min(minU, up); maxU = Math.max(maxU, up);
                }
            float W = getWidth(), H = getHeight() - 16 * dp;
            s = (float) Math.min(W / (maxX - minX), H / (maxU - minU)) * 0.96f * (editor != null ? (float) zoom : 1f);
            ox = (float) (W / 2 - s * (minX + maxX) / 2);
            oy = (float) (8 * dp + H / 2 + s * (minU + maxU) / 2);
        }

        @Override
        protected void onDraw(Canvas cv) {
            camera();
            HoloView g = stage; boolean gl = g != null && g.getParent() != null;      // сетку и объём печати рисует 3D-сцена под столом — той же проекцией
            if (gl) {
                getLocationInWindow(stA); g.getLocationInWindow(stB);
                float[] k = {(float) ca, (float) sa, (float) ce, (float) se, s, ox + stA[0] - stB[0], oy + stA[1] - stB[1]};
                if (!Arrays.equals(k, g.cam)) { g.cam = k; g.camAt = android.os.SystemClock.uptimeMillis(); }
                g.emptyBed = items.isEmpty();
            }
            float[] q = new float[3];
            // стол
            path.reset();
            double[][] cor = {{0, 0}, {BED, 0}, {BED, BED}, {0, BED}};
            for (int i = 0; i < 4; i++) { proj(cor[i][0], cor[i][1], 0, q); if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]); }
            path.close();
            fill.setStyle(Paint.Style.FILL);
            fill.setColor(T.card);
            if (!gl) cv.drawPath(path, fill);
            line.setStyle(Paint.Style.STROKE);
            line.setPathEffect(null);
            line.setStrokeWidth(1);
            line.setColor(T.stroke2 != 0 ? T.stroke2 : 0x33888888);
            float[] q2 = new float[3];
            if (!gl) for (int i = 32; i < BED; i += 32) {
                proj(i, 0, 0, q); proj(i, BED, 0, q2); cv.drawLine(q[0], q[1], q2[0], q2[1], line);
                proj(0, i, 0, q); proj(BED, i, 0, q2); cv.drawLine(q[0], q[1], q2[0], q2[1], line);
            }
            line.setColor(T.dim);
            line.setStrokeWidth(1.5f * dp);
            cv.drawPath(path, line);
            line.setPathEffect(new DashPathEffect(new float[]{6 * dp, 4 * dp}, 0));          // угол прочистки сопла
            path.reset();
            double[][] pz = {{206, 0}, {BED, 0}, {BED, 14}, {206, 14}};
            for (int i = 0; i < 4; i++) { proj(pz[i][0], pz[i][1], 0, q); if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]); }
            path.close();
            cv.drawPath(path, line);
            line.setPathEffect(null);
            txt.setColor(T.dim);
            proj(BED / 2, 0, 0, q);
            cv.drawText("перед", q[0], q[1] + 13 * dp, txt);
            if (items.isEmpty()) {
                txt.setTextSize(15 * dp);
                proj(BED / 2, BED / 2, 0, q);
                cv.drawText("Нажмите «＋ Модель»", q[0], q[1], txt);
                txt.setTextSize(11 * dp);
                return;
            }
            // следы деталей на столе (выбранная — цветом выделения, не влезающая — красным)
            for (Item it : items) {
                boolean ok = fits(it);
                double c = Math.cos(Math.toRadians(it.rot)), sn = Math.sin(Math.toRadians(it.rot));
                for (float[] h : it.hull) {
                    if (h.length < 6) continue;
                    path.reset();
                    for (int i = 0; i < h.length; i += 2) {
                        double px = h[i] * it.scale, py = h[i + 1] * it.scale;
                        proj(it.x + px * c - py * sn, it.y + px * sn + py * c, 0, q);
                        if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]);
                    }
                    path.close();
                    boolean mk = multiMode && multi.contains(it);
                    line.setStrokeWidth((mk ? 4 : it == sel && !multiMode ? 3 : 1.5f) * dp);
                    line.setColor(!ok ? T.danger : mk ? 0xFFFFB300 : it == sel && !multiMode ? T.accent : 0x66FFFFFF & T.dim);
                    cv.drawPath(path, line);
                }
            }
            drawModels(cv);
            if (multiMode) {                                               // отметки «выбрано» над деталями
                Paint bp = new Paint(Paint.ANTI_ALIAS_FLAG);
                bp.setTextAlign(Paint.Align.CENTER);
                bp.setTextSize(13 * dp);
                bp.setFakeBoldText(true);
                for (Item it : items) {
                    boolean mk = multi.contains(it);
                    float cx = (it.sx0 + it.sx1) / 2, cy = it.sy0 - 12 * dp;
                    bp.setStyle(Paint.Style.FILL);
                    bp.setColor(mk ? 0xFFFFB300 : 0x88000000);
                    cv.drawCircle(cx, cy, 10 * dp, bp);
                    bp.setStyle(Paint.Style.STROKE); bp.setStrokeWidth(1.5f * dp); bp.setColor(0xFFFFFFFF);
                    cv.drawCircle(cx, cy, 10 * dp, bp);
                    if (mk) { bp.setStyle(Paint.Style.FILL); bp.setColor(0xFF202124); cv.drawText("✓", cx, cy + 4.5f * dp, bp); }
                }
            }
            if (editor != null && !lasso.isEmpty()) {
                line.setStyle(Paint.Style.STROKE); line.setStrokeWidth(2.5f * dp); line.setColor(0xFFFFFFFF);
                line.setPathEffect(new DashPathEffect(new float[]{8 * dp, 6 * dp}, 0));
                cv.drawPath(lasso, line);
                line.setPathEffect(null);
            }
            for (Item it : items) {
                txt.setColor(fits(it) ? T.fg : T.danger);
                proj(it.x, it.y, it.h * it.scale, q);
                cv.drawText(String.format(Locale.ROOT, "%.0f мм", it.h * it.scale), q[0], Math.min(it.sy0, q[1]) - 5 * dp, txt);
            }
        }

        /** Все треугольники всех деталей: проекция, свет, сортировка по глубине (дальние рисуются первыми). */
        void drawModels(Canvas cv) {
            int n = 0;
            for (Item it : items) {
                n += it.pt.length / 3;
                if (it.cav != null && !it.cavKeyNow().equals(it.cavKey) && !it.cavBusy) {   // полость пересчитать в фоне
                    it.cavBusy = true;
                    work.execute(() -> { it.cavPreview(); ui.post(() -> { it.cavBusy = false; invalidate(); }); });
                }
                if (it.cav == null) { it.cavShow = null; it.hide = null; }
                if (it.cavShow != null) for (MeshIO.Mesh cm : it.cavShow.meshes) n += cm.t.length / 3;
            }
            // очень тяжёлая модель (100 МБ и больше): на экран не больше ~400 тыс. треугольников, буферы не создаём каждый кадр
            final int LIM = 400_000, stride = Math.max(1, (n + LIM - 1) / LIM);
            n = Math.min(n, LIM + 1024);
            if (vbuf.length < n * 6) {
                vbuf = null; cbuf = null; sbuf = null; colbuf = null; dbuf = null; keys = null;
                vbuf = new float[n * 6]; cbuf = new int[(n * 3) * 2]; dbuf = new float[n]; keys = new long[n]; sbuf = new float[n * 6]; colbuf = new int[n * 3];
            }
            float[] sxy = sbuf;
            int[] col = colbuf;
            float[] depth = dbuf;
            int k = 0;
            // свет — слева сверху от зрителя
            double lx0 = -0.45, ly0 = 0.65, lz0 = 0.62;
            for (Item it : items) {
                double c = Math.cos(Math.toRadians(it.rot)), sn = Math.sin(Math.toRadians(it.rot)), sc = it.scale;
                boolean ok = fits(it);
                int[] base = new int[it.plan.groups.size()];
                for (int gi = 0; gi < base.length; gi++) { ColorPlan.Group grp = it.plan.groups.get(gi); base[gi] = it.plan.spec == null && grp.ext >= 0 && grp.ext < 4 && slotHas[grp.ext] ? color(slotColor[grp.ext], grp.rgb) : grp.rgb != 0 ? grp.rgb : color(slotColor[grp.ext], Color.GRAY); }   // вид — цветом заправленной катушки
                float[] v = it.pv;
                int[] t = it.pt;
                int nv = v.length / 3;
                if (svbuf.length < nv * 3) { svbuf = null; svbuf = new float[nv * 3]; }
                float[] sv = svbuf;
                float x0 = Float.MAX_VALUE, y0 = Float.MAX_VALUE, x1 = -Float.MAX_VALUE, y1 = -Float.MAX_VALUE;
                for (int i = 0; i < nv; i++) {
                    double px = v[i * 3] * sc, py = v[i * 3 + 1] * sc, pz = v[i * 3 + 2] * sc;
                    double wx = it.x + px * c - py * sn - BED / 2, wy = it.y + px * sn + py * c - BED / 2;
                    double a1 = ca * wx + sa * wy, b1 = -sa * wx + ca * wy;
                    sv[i * 3] = (float) (ox + s * a1);
                    sv[i * 3 + 1] = (float) (oy - s * (b1 * se + pz * ce));
                    sv[i * 3 + 2] = (float) (-b1 * ce + pz * se);
                    x0 = Math.min(x0, sv[i * 3]); x1 = Math.max(x1, sv[i * 3]); y0 = Math.min(y0, sv[i * 3 + 1]); y1 = Math.max(y1, sv[i * 3 + 1]);
                }
                it.sx0 = x0; it.sy0 = y0; it.sx1 = x1; it.sy1 = y1;
                boolean[] hd = it.hide != null && it.hide.length == t.length / 3 ? it.hide : null;
                for (int j = 0; j < t.length; j += 3) {
                    if (stride > 1 && (j / 3) % stride != 0) continue;
                    if (k >= n) break;
                    if (hd != null && hd[j / 3]) continue;                    // крышка над полостью — видно внутрь
                    int a = t[j], b = t[j + 1], d = t[j + 2];
                    int bc = ok ? base[it.pp[j / 3]] : 0xFFE05050;
                    int[] vi = {a, b, d};
                    for (int q = 0; q < 3; q++) {                // плавная тень по нормали вершины
                        int w = vi[q] * 3;
                        double nx = it.pn[w], ny = it.pn[w + 1], nz = it.pn[w + 2];
                        double bx = nx * c - ny * sn, by = nx * sn + ny * c;
                        double r1 = ca * bx + sa * by, f1 = -sa * bx + ca * by;
                        double lam = Math.abs(r1 * lx0 + (f1 * se + nz * ce) * ly0 + (-f1 * ce + nz * se) * lz0);
                        double shade = 0.28 + 0.72 * lam;
                        int rr = (int) Math.min(255, Color.red(bc) * shade + 18 * lam), gg = (int) Math.min(255, Color.green(bc) * shade + 18 * lam),
                                bb = (int) Math.min(255, Color.blue(bc) * shade + 18 * lam);
                        col[k * 3 + q] = 0xFF000000 | (rr << 16) | (gg << 8) | bb;
                    }
                    sxy[k * 6] = sv[a * 3]; sxy[k * 6 + 1] = sv[a * 3 + 1];
                    sxy[k * 6 + 2] = sv[b * 3]; sxy[k * 6 + 3] = sv[b * 3 + 1];
                    sxy[k * 6 + 4] = sv[d * 3]; sxy[k * 6 + 5] = sv[d * 3 + 1];
                    depth[k] = (sv[a * 3 + 2] + sv[b * 3 + 2] + sv[d * 3 + 2]) / 3f;
                    k++;
                }
                if (it.cavShow != null) {                                     // стенки полости изнутри: только дальние
                    int inner = base[it.plan.partGroup[0]];
                    inner = Color.rgb(Color.red(inner) / 2, Color.green(inner) / 2, Color.blue(inner) / 2);
                    for (MeshIO.Mesh cm : it.cavShow.meshes) {
                        float[] cvv = cm.v;
                        int[] ct = cm.t;
                        for (int j = 0; j < ct.length; j += 3) {
                            if (stride > 1 && (j / 3) % stride != 0) continue;
                            float[][] P = new float[3][];
                            for (int q = 0; q < 3; q++) {
                                int w = ct[j + q] * 3;
                                double px = cvv[w], py = cvv[w + 1], pz = cvv[w + 2];
                                double wx = it.x + px * c - py * sn - BED / 2, wy = it.y + px * sn + py * c - BED / 2;
                                double a1 = ca * wx + sa * wy, b1 = -sa * wx + ca * wy;
                                P[q] = new float[]{(float) (ox + s * a1), (float) (oy - s * (b1 * se + pz * ce)), (float) (-b1 * ce + pz * se)};
                            }
                            double cross = (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]);
                            if (cross < 0) continue;                         // смотрит на нас — это наружная сторона полости
                            if (k >= n) break;
                            int i0 = ct[j] * 3, i1 = ct[j + 1] * 3, i2 = ct[j + 2] * 3;   // дно светлее, стенки темнее
                            double ux = cvv[i1] - cvv[i0], uy = cvv[i1 + 1] - cvv[i0 + 1], uz = cvv[i1 + 2] - cvv[i0 + 2];
                            double vx = cvv[i2] - cvv[i0], vy = cvv[i2 + 1] - cvv[i0 + 1], vz = cvv[i2 + 2] - cvv[i0 + 2];
                            double nz = ux * vy - uy * vx, nl = Math.sqrt(Math.pow(uy * vz - uz * vy, 2) + Math.pow(uz * vx - ux * vz, 2) + nz * nz);
                            double lam = 0.55 + 0.45 * (nl > 0 ? Math.abs(nz / nl) : 0);
                            int cc = Color.rgb((int) (Color.red(inner) * lam), (int) (Color.green(inner) * lam), (int) (Color.blue(inner) * lam));
                            col[k * 3] = col[k * 3 + 1] = col[k * 3 + 2] = cc;
                            for (int q = 0; q < 3; q++) { sxy[k * 6 + q * 2] = P[q][0]; sxy[k * 6 + q * 2 + 1] = P[q][1]; }
                            depth[k] = (P[0][2] + P[1][2] + P[2][2]) / 3f;
                            k++;
                        }
                    }
                }
            }
            if (k == 0) return;
            float dmin = Float.MAX_VALUE, dmax = -Float.MAX_VALUE;
            for (int i = 0; i < k; i++) { dmin = Math.min(dmin, depth[i]); dmax = Math.max(dmax, depth[i]); }
            double kq = 1e6 / Math.max(1e-6, dmax - dmin);
            for (int i = 0; i < k; i++) keys[i] = ((long) ((depth[i] - dmin) * kq) << 32) | i;
            Arrays.sort(keys, 0, k);
            for (int o = 0; o < k; o++) {
                int i = (int) (keys[o] & 0xFFFFFFFFL);
                System.arraycopy(sxy, i * 6, vbuf, o * 6, 6);
                cbuf[o * 3] = col[i * 3]; cbuf[o * 3 + 1] = col[i * 3 + 1]; cbuf[o * 3 + 2] = col[i * 3 + 2];
            }
            cv.drawVertices(Canvas.VertexMode.TRIANGLES, k * 6, vbuf, 0, null, 0, cbuf, 0, null, 0, 0, tri);
        }

        // ---------- редактор покраски: один палец — инструмент, два — поворот и приближение
        double zoom = 1, zStart, azStart, elStart, dStart;
        float ax0, ay0;
        boolean twoEdit, viewDirty = true, stroke;
        android.graphics.Path lasso = new android.graphics.Path();
        MeshIO.FloatList lassoPts = new MeshIO.FloatList();
        float lastBx, lastBy;

        int viewVer, strokeN;
        double bandZ0 = Double.NaN, bandZ1 = Double.NaN;
        Snap strokeBefore;
        int[][] savedTc;

        /** Проекция с замороженными параметрами вида — можно считать в фоне, пока вид снова не изменят. */
        PaintEditor.Projector snapProjector() {
            final double fca = ca, fsa = sa, fce = ce, fse = se;
            final float fox = ox, foy = oy, fs = s;
            return (wx, wy, wz, o) -> {
                double px = wx - BED / 2, py = wy - BED / 2;
                double x1 = fca * px + fsa * py, y1 = -fsa * px + fca * py;
                o[0] = (float) (fox + fs * x1);
                o[1] = (float) (foy - fs * (y1 * fse + wz * fce));
                o[2] = (float) (-y1 * fce + wz * fse);
            };
        }

        void prepareView() {
            if (editor == null) return;
            final int ver = ++viewVer, w = getWidth(), h = getHeight();
            post(() -> {                                                              // после перерисовки — уже с новым видом
                final PaintEditor.Projector pr = snapProjector();
                final PaintEditor ed = editor;
                if (ed == null) return;
                work.execute(() -> { ed.view(pr, w, h); ui.post(() -> { if (ver == viewVer && editor == ed) viewDirty = false; }); });
            });
        }

        boolean editTouch(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    getParent().requestDisallowInterceptTouchEvent(true);
                    twoEdit = false;
                    if (viewDirty) { editor.view(snapProjector(), getWidth(), getHeight()); viewDirty = false; viewVer++; }
                    strokeBefore = snap();                                              // шаг истории — только если мазок что-то изменил
                    savedTc = new int[editItem.parts.size()][];
                    for (int p = 0; p < savedTc.length; p++) savedTc[p] = editItem.parts.get(p).tc;
                    editor.begin();
                    stroke = false;
                    strokeN = 0;
                    lastBx = e.getX(); lastBy = e.getY();
                    if (editTool == 0) { ensureColor(); strokeN += editor.brush(e.getX(), e.getY(), (float) (brushMm * s), editColor); stroke = true; editItem.recolorPreview(); invalidate(); }
                    if (editTool == 3) { bandZ0 = bandZ1 = editor.pickZ(e.getX(), e.getY()); }
                    if (editTool == 2 || editTool == 4) { lasso.reset(); lasso.moveTo(e.getX(), e.getY()); lassoPts = new MeshIO.FloatList(); lassoPts.add(e.getX()); lassoPts.add(e.getY()); }
                    return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (e.getPointerCount() == 2) {
                        twoEdit = true;
                        if (savedTc != null) {                                           // это жест вида, не мазок: вернуть цвета
                            for (int p = 0; p < savedTc.length && p < editItem.parts.size(); p++) editItem.parts.get(p).tc = savedTc[p];
                            editItem.recolorPreview();
                        }
                        strokeBefore = null;
                        stroke = false;
                        lasso.reset();
                        dStart = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        zStart = zoom; azStart = az; elStart = el;
                        ax0 = (e.getX(0) + e.getX(1)) / 2; ay0 = (e.getY(0) + e.getY(1)) / 2;
                    }
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (twoEdit && e.getPointerCount() >= 2) {
                        double d = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        zoom = Math.max(0.6, Math.min(6, zStart * d / Math.max(1, dStart)));
                        float mx = (e.getX(0) + e.getX(1)) / 2, my = (e.getY(0) + e.getY(1)) / 2;
                        if (!top) { az = (azStart - (mx - ax0) * 0.4) % 360; el = Math.max(5, Math.min(90, elStart + (my - ay0) * 0.3)); }
                        viewDirty = true;
                        invalidate();
                        return true;
                    }
                    if (twoEdit) return true;
                    if (editTool == 0) {                                            // кисть: штрих без пропусков
                        float x = e.getX(), y = e.getY(), r = (float) (brushMm * s);
                        int steps = (int) Math.max(1, Math.hypot(x - lastBx, y - lastBy) / Math.max(2, r * 0.5));
                        for (int i = 1; i <= steps; i++) strokeN += editor.brush(lastBx + (x - lastBx) * i / steps, lastBy + (y - lastBy) * i / steps, r, editColor);
                        lastBx = x; lastBy = y;
                        editItem.recolorPreview();
                        invalidate();
                    } else if (editTool == 3) {
                        double z = editor.pickZ(e.getX(), e.getY());
                        if (!Double.isNaN(z)) bandZ1 = z;
                        if (!Double.isNaN(bandZ0)) info.setText(String.format(Locale.ROOT, "Пояс: %.1f – %.1f мм", Math.min(bandZ0, bandZ1), Math.max(bandZ0, bandZ1)));
                    } else if (editTool == 2 || editTool == 4) { lasso.lineTo(e.getX(), e.getY()); lassoPts.add(e.getX()); lassoPts.add(e.getY()); invalidate(); }
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    if (!twoEdit) {
                        int n = 0;
                        if (editTool == 1) { ensureColor(); n = editor.wand(e.getX(), e.getY(), editColor, wandRelief); }
                        else if (editTool == 3) {
                            ensureColor();
                            if (!Double.isNaN(bandZ0)) {
                                double a = Math.min(bandZ0, bandZ1), b = Math.max(bandZ0, bandZ1);
                                if (b - a < 1.2) { double c = (a + b) / 2; a = c - 0.6; b = c + 0.6; }   // нажатие — тонкая полоса
                                n = editor.band(a, b, editColor);
                            }
                        }
                        else if (editTool == 2) { ensureColor(); lasso.close(); n = editor.lasso(lassoPts.toArray(), editColor); }
                        else if (editTool == 4) {                                     // удалить элементы: нажатие — один, контур — все задетые
                            float[] lp = lassoPts.toArray();
                            float bx0 = 1e9f, bx1 = -1e9f, by0 = 1e9f, by1 = -1e9f;
                            for (int i = 0; i < lp.length; i += 2) { bx0 = Math.min(bx0, lp[i]); bx1 = Math.max(bx1, lp[i]); by0 = Math.min(by0, lp[i + 1]); by1 = Math.max(by1, lp[i + 1]); }
                            List<Integer> seeds = new ArrayList<>();
                            if (bx1 - bx0 < 20 * dp && by1 - by0 < 20 * dp) { int v = editor.pickAt(e.getX(), e.getY()); if (v >= 0) seeds.add(v); }
                            else seeds = editor.inLasso(lp);
                            if (savedTc != null) for (int p = 0; p < savedTc.length && p < editItem.parts.size(); p++) editItem.parts.get(p).tc = savedTc[p];
                            lasso.reset();
                            twoEdit = false;
                            deleteShells(editItem, seeds);
                            return true;
                        }
                        else n = strokeN;
                        if (n == 0) {                                                 // ничего не поменялось — цвета прежние, шаг не нужен
                            if (savedTc != null) for (int p = 0; p < savedTc.length && p < editItem.parts.size(); p++) editItem.parts.get(p).tc = savedTc[p];
                        } else {
                            if (strokeBefore != null) pushSnap(strokeBefore);
                            boolean known = false;                                    // новый цвет — пересобрать цвета детали
                            for (ColorPlan.Group g : editItem.plan.groups) if (g.rgb == editColor) known = true;
                            if (!known) editItem.plan = ColorPlan.build(editItem.parts);
                            editItem.recolorPreview();
                        }
                    }
                    lasso.reset();
                    if (twoEdit) prepareView();                                         // вид повернули — пересчитать заранее, в фоне
                    twoEdit = false;
                    invalidate();
                    return true;
                default:
                    return true;
            }
        }

        Item downHit;

        Item hit(float fx, float fy) {
            Item best = null;
            double bestA = 1e18;
            float m = 10 * dp;
            for (Item it : items) {
                if (fx >= it.sx0 - m && fx <= it.sx1 + m && fy >= it.sy0 - m && fy <= it.sy1 + m) {
                    double a = (double) (it.sx1 - it.sx0) * (it.sy1 - it.sy0);
                    if (a < bestA) { bestA = a; best = it; }                   // маленькая поверх большой
                }
            }
            return best;
        }

        @Override
        public boolean onTouchEvent(MotionEvent e) {
            if (editor != null) return editTouch(e);
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    drag = hit(e.getX(), e.getY());
                    downHit = drag;
                    Item was = sel;
                    if (drag != null && !multiMode) sel = drag;
                    boolean selChanged = was != sel;
                    if (locked()) drag = null;                          // продолжение: детали не двигаются
                    movedItem = false;
                    if (drag != null) pushHistory();                    // перенос можно отменить
                    orbit = drag == null && !top;
                    two = false;
                    lx = e.getX(); ly = e.getY();
                    if (selChanged) changed(); else invalidate();          // панель кнопок — только если выбрали другую деталь
                    getParent().requestDisallowInterceptTouchEvent(true);
                    return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (sel != null && e.getPointerCount() == 2 && !locked()) {
                        if (drag == null) pushHistory();
                        two = true;
                        orbit = false;
                        drag = sel;
                        startDist = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        startAng = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        startScale = sel.scale; startRot = sel.rot;
                    }
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float ddx = e.getX() - lx, ddy = e.getY() - ly;
                    lx = e.getX(); ly = e.getY();
                    if (orbit) {
                        az = (az - ddx * 0.4) % 360;
                        el = Math.max(12, Math.min(90, el + ddy * 0.3));
                        invalidate();
                        return true;
                    }
                    if (drag == null) return true;
                    if (two && e.getPointerCount() >= 2) {
                        double dd = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        double a = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        drag.scale = Math.max(0.05, Math.min(50, startScale * dd / Math.max(1, startDist)));
                        double r = startRot - Math.toDegrees(a - startAng);                       // экран: y вниз
                        r = ((r % 360) + 360) % 360;
                        for (int k = 0; k <= 360; k += 45) if (Math.abs(r - k) < 4) r = k % 360;  // «прилипает» к 45°
                        drag.rot = r;
                        movedItem = true;
                    } else if (!two) {                                                           // палец по плоскости стола
                        movedItem = true;
                        double dx1 = ddx / s, dy1 = -ddy / (s * Math.max(0.2, se));
                        double mx = ca * dx1 - sa * dy1, my = sa * dx1 + ca * dy1;
                        if (multiMode && multi.contains(drag)) for (Item g : multi) { g.x += mx; g.y += my; }   // отмеченные — вместе
                        else { drag.x += mx; drag.y += my; }
                    }
                    invalidate();
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    boolean moved = drag != null;
                    if (moved && !movedItem) dropHistory();             // просто нажали — шаг истории не нужен
                    if (multiMode && downHit != null && !movedItem && e.getActionMasked() == MotionEvent.ACTION_UP) {   // нажатие — отметить / снять
                        if (!multi.remove(downHit)) multi.add(downHit);
                        downHit = null;
                        drag = null; two = false; orbit = false;
                        changed();
                        return true;
                    }
                    downHit = null;
                    drag = null;
                    two = false;
                    orbit = false;
                    if (moved) changed(); else invalidate();
                    return true;
                default:
                    return true;
            }
        }
    }
}
