package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Один экран: состояние принтера, управление печатью, камера, отправка нарезанного файла. */
public class MainActivity extends Activity {
    private static final int PICK = 1, CATALOG = 3;
    private Theme T = Theme.get("grafit");
    private int BG = T.bg, CARD = T.card, FG = T.fg, DIM = T.dim, ACCENT = T.accent;
    private static final int OK = 0xFF46B36A, WARN = 0xFFE0A030, BAD = 0xFFE05252;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService brNet = Executors.newSingleThreadExecutor();   // мост — отдельно: если он молчит, опрос принтера не ждёт
    private volatile boolean brBusy;
    private final ExecutorService net = Executors.newSingleThreadExecutor();    // команды принтеру — по очереди
    private volatile ExecutorService opros = Executors.newSingleThreadExecutor();   // опрос принтера — отдельно: зависший ноутбук или долгий «стоп» не гасят экран (31.12.2026)
    private final ExecutorService side = Executors.newCachedThreadPool();       // ноутбук, поиск принтера, проверка сети
    private final ExecutorService work = Executors.newSingleThreadExecutor();   // копирование и отправка файла
    private SharedPreferences prefs;
    private JSONObject last;                 // последнее состояние принтера
    private Button bLive;
    private String verName() { try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Throwable e) { return "?"; } } private android.widget.FrameLayout liveBox; private TextView liveInfo;

    /** Файл для 3D: тот, что печатается, иначе — последний отправленный. */
    private java.io.File liveFile(JSONObject d) {
        String fn = d == null ? "" : d.optString("printFileName", "");
        java.io.File f = SmartPrint.printedFile(this, prefs, fn);
        if (f != null) return f;
        if (!fn.isEmpty() && d != null && busy(d)) return null;      // печатается файл, которого в телефоне нет: чужую деталь не показываем
        java.io.File a = new java.io.File(getFilesDir(), "printfile.bin"), b = new java.io.File(getFilesDir(), "lastprint.gcode");
        if (a.exists() && (!b.exists() || a.lastModified() >= b.lastModified())) return a;
        return b.exists() ? b : null;
    }

    private Object[] liveColors(JSONObject d) {
        int[] cols = {0xFFE0B040, 0xFFF2F2F2, 0xFF9A9EA6, 0xFFD8E6F0}; String[] nm = {"", "", "", ""}; int[] sn = new int[4];
        for (int t = 0; t < 4; t++) {
            int sl = SmartPrint.slotOf(prefs, t); sn[t] = sl;
            if (d != null) for (Slot s : slots(d)) if (s.id == sl && s.has) { if (!s.color.isEmpty()) cols[t] = color(s.color, cols[t]); nm[t] = s.material; }
        }
        return new Object[]{cols, nm, sn};
    }

    private void refreshLive(JSONObject d, boolean printing) {
        if (liveBox == null) return;
        try {
            Object[] c = liveColors(d);
            LivePrint.inline(this, liveBox, liveInfo, liveFile(d), (int[]) c[0], (String[]) c[1], (int[]) c[2], d, printing);
            holoModel();
        } catch (Throwable ignored) { }
        try { LivePrint w = LivePrint.cur; if (w != null && printing && d != null) w.update(d); } catch (Throwable ignored) { }   // окно на весь экран тоже живое
    }

    /** «Печать вживую»: объём из файла, который печатается, по слою и времени с принтера. */
    private void openLive() {
        JSONObject d = last;
        java.io.File f = liveFile(d);
        if (f == null) { toast("Файла печати нет в телефоне — показать можно только то, что запускали из приложения."); return; }
        Object[] c = liveColors(d);
        LivePrint.open(this, f, (int[]) c[0], (String[]) c[1], (int[]) c[2], d);
    }
    private boolean resumed, polling;
    private float dp;

    private TextView tvState, tvFile, tvProg, tvTemps, tvErr;
    private ProgressBar bar;
    private LinearLayout slotsRow;
    private Button bPause, bStop, bLight, bCam, bSend, bFiles, bSuper, bSuperPause;
    private ImageView cam;
    private volatile Thread camThread;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        LivePrint.kritAsk = (a, z, nL) -> askKrit(a, z, nL);
        final Thread.UncaughtExceptionHandler prev = Thread.getDefaultUncaughtExceptionHandler();
        final java.io.File crashF = new java.io.File(getFilesDir(), "crash.txt");
        Thread.setDefaultUncaughtExceptionHandler((th, ex) -> {                // причину падения — в файл, показать при следующем запуске
            try (java.io.PrintWriter w = new java.io.PrintWriter(crashF)) { w.println("версия " + verName() + " · поток " + th.getName()); ex.printStackTrace(w); } catch (Throwable ignored) { }
            if (prev != null) prev.uncaughtException(th, ex);
        });
        if (crashF.exists()) {
            try {
                String txt = new String(java.nio.file.Files.readAllBytes(crashF.toPath()), java.nio.charset.StandardCharsets.UTF_8);
                crashF.delete();
                final String tx = txt.length() > 3000 ? txt.substring(0, 3000) : txt;
                new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> new AlertDialog.Builder(this).setTitle("Приложение падало — причина")
                        .setMessage(tx).setPositiveButton("Скопировать", (d, w) -> {
                            ((android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(android.content.ClipData.newPlainText("crash", tx));
                            toast("Скопировано — пришлите в чат");
                        }).setNegativeButton("Закрыть", null).show(), 1200);
            } catch (Throwable ignored) { }
        }
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        sp = prefs;
        cleanupAfterUpdate();
        dp = getResources().getDisplayMetrics().density;
        T = Theme.current(this);
        BG = T.bg; CARD = T.card; FG = T.fg; DIM = T.dim; ACCENT = T.accent;
        buildUi();
        if (!configured()) settings();
        Plans.rearm(this);                                                   // будильники планов после перезагрузки телефона
        ensureWatch();                                                       // слежение — всегда, само ждёт начала печати
        handleIntent(getIntent());
    }

    /** После обновления: старые незаконченные задачи (супер-пауза, «чёрный ящик», ожидание света) — стереть, уведомления — убрать. */
    private void cleanupAfterUpdate() {
        int ver = 0;
        try { ver = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode; } catch (Exception ignored) { }
        if (prefs.getInt("cleanedFor", 0) == ver) return;
        SharedPreferences.Editor e = prefs.edit();
        for (String k : new String[]{"superZ", "superLayer", "superName", "superEst", "superTower", "superAt",
                "runAt", "runFile", "runLayer", "runProg", "runProgS", "runTemps", "runPt", "runLayerAt", "runLayerAtSure", "runPrevDur", "runPrevLayer", "boxCamAt"})
            e.remove(k);
        e.putInt("cleanedFor", ver).apply();
        new File(getFilesDir(), "superprint.gcode").delete();
        new File(getFilesDir(), "box_cam.jpg").delete();
        try { ((android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE)).cancelAll(); } catch (Throwable ignored) { }
    }

    @Override
    protected void onNewIntent(Intent i) { super.onNewIntent(i); handleIntent(i); }

    /** Файл, открытый из чата или «Поделиться». */
    private void handleIntent(Intent i) {
        if (i == null) return;
        if (i.getBooleanExtra("askStop", false)) { i.removeExtra("askStop"); confirmStop(); return; }
        Uri u = null;
        if (Intent.ACTION_VIEW.equals(i.getAction())) u = i.getData();
        else if (Intent.ACTION_SEND.equals(i.getAction())) u = i.getParcelableExtra(Intent.EXTRA_STREAM);
        if (u != null) {
            i.setAction(null);
            if (displayName(u).toLowerCase(Locale.ROOT).endsWith(".zip")) zipOpen(u, true);   // пакет каталога или модель в архиве
            else prepare(u);
        }
    }

    @Override protected void onResume() {
        super.onResume(); resumed = true; if (holo != null) holo.onResume(); cam2At = 0; cam2Play(); PhoneBridge.link(this); poll();
        ui.postDelayed(this::showSendResult, 600);
        if (bridgeView != null && PhoneBridge.on(this)) bridgeView.play(PhoneBridge.url(this, "/stream.mjpg"));
        if (!prefs.getBoolean("aiMig1", false))                                // 8.9: слежение и пауза при браке — включены у всех
            prefs.edit().putBoolean("aiMig1", true).putBoolean("aiOn", true).putBoolean("aiPause", true).apply();
        if (prefs.getBoolean("aiOn", true) && prefs.getString("aiKey", "").isEmpty() && !prefs.getBoolean("aiAsked", false) && configured()) {
            prefs.edit().putBoolean("aiAsked", true).apply(); ui.postDelayed(this::aiSettings, 600);      // ИИ-слежение включено сразу — нужен только ключ
        }
        if (prefs.getBoolean("camAuto", true) && configured()) { camWanted = true; ui.removeCallbacks(camRetry); ui.postDelayed(camRetry, 350); }   // камера — сразу при открытии
    }
    @Override protected void onPause() { super.onPause(); resumed = false; if (holo != null) holo.onPause(); SettingsBackup.save(this); ui.removeCallbacks(camRetry); stopCam(); if (cam2View != null) cam2View.stop(); if (bridgeView != null) bridgeView.stop(); if (cam2Http != null) cam2Http.stop(); }

    // ------------------------------------------------------------------ экран
    private int px(float v) { return Math.round(v * dp); }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private GradientDrawable shape(int color, float radius) {
        GradientDrawable g = new HudFrame();
        g.setColor(color); g.setCornerRadius(px(radius));
        return g;
    }

    private LinearLayout card(String title) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable cg = shape(CARD, T.radius);
        if (T.stroke != 0) cg.setStroke(Math.max(1, px(1)), T.stroke);
        l.setBackground(cg);
        l.setPadding(px(18), px(16), px(18), px(18));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.setMargins(0, 0, 0, px(12));
        l.setLayoutParams(p);
        if (title != null) {
            TextView t = text(title.toUpperCase(Locale.ROOT), 11.5f, DIM, true);
            t.setLetterSpacing(0.08f);
            t.setPadding(0, 0, 0, px(8));
            l.addView(t);
        }
        return l;
    }

    private Button button(String s, int color) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextColor(T.on(color)); b.setTextSize(15);
        b.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        b.setBackground(shape(color, 14));
        b.setStateListAnimator(null);
        b.setMinHeight(px(50)); b.setMinimumHeight(px(50));
        return b;
    }

    private LinearLayout row(View... vs) {
        LinearLayout r = new LinearLayout(this);
        r.setOrientation(LinearLayout.HORIZONTAL);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(i == 0 ? 0 : px(8), px(10), 0, 0);
            r.addView(vs[i], p);
        }
        return r;
    }

    private static final String[] MODES = {"quiet", "normal", "fast", "auto", "smart"};
    private static final String[] MODE_NAMES = {"Тихий", "Стандартный", "Быстрый", "Авто", "🧠 Умный"};
    private static final int[] MODE_SPEED = {60, 100, 130, 0, 0};
    private final Button[] bMode = new Button[5];
    private TextView tvPct, tvSpeedHint, tvDot;
    private LinearLayout speedCard, camHolder;
    private Button bWatch, bSharp, bLapse, bAi, bCatalog, bCam2, bAgent, bDesk;
    private Cam2.View cam2View;
    private BridgeCamView bridgeView;
    private static final int QR_PICK = 9, QR_SHOT = 10;

    // ------------------------------------------------------------------ новый экран: 4 вкладки
    private static final int NTAB = 4;
    private final LinearLayout[] pages = new LinearLayout[NTAB];
    private final ScrollView[] scrolls = new ScrollView[NTAB];
    private final TextView[] tabs = new TextView[NTAB];
    private final TextView[] tempCur = new TextView[6], tempTgt = new TextView[6];
    private Button bPlanTile, bTheme, bPrinter;
    private NeonViews.HeroRing ring;
    private TextView tvChip, tvTempsMini, tvPlans, tvBridge, tvAiLast;
    private LinearLayout heatRows, nozzleSel, plansBox;
    private final int[] heatTarget = {-1, -1, -1, -1, -1, -1};   // сопла 1–4, стол, камера: что выставить (−1 — не трогать)
    private int heatNozzle = 0;
    private Button bBridge, bRef;

    private LinearLayout page(int k) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(14), px(8), px(14), px(24));
        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);
        sv.addView(l);
        pages[k] = l; scrolls[k] = sv;
        return l;
    }

    private TextView title(String t, String sub) {
        TextView v = text(t, 26, FG, true);
        v.setTypeface(T.head());
        v.setPadding(px(4), px(10), 0, sub == null ? px(12) : 0);
        return v;
    }

    private Button big(String label, String sub, int color, View.OnClickListener l) {
        Button b = button(label + (sub == null ? "" : "\n" + sub), color);
        b.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        b.setPadding(px(18), px(12), px(18), px(12));
        b.setTextSize(16);
        b.setLineSpacing(px(2), 1f);
        b.setMinHeight(px(64)); b.setMinimumHeight(px(64));
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, 0, 0, px(10));
        b.setLayoutParams(lp);
        return b;
    }

    private final android.widget.ImageView[] navIco = new android.widget.ImageView[NTAB];

    private void showTab(int k) {
        if (tabs[0] == null) { renderPlans(); renderMore(); renderExtras(); renderWatch(); renderCamAuto(); return; }
        if (k < 0 || k >= NTAB) k = 0;
        for (int i = 0; i < NTAB; i++) {
            scrolls[i].setVisibility(i == k ? View.VISIBLE : View.GONE);
            tabs[i].setTextColor(i == k ? T.accent : DIM);
            navIco[i].setImageDrawable(new NeonViews.Ico(NAV_ICO[i], i == k ? T.accent : DIM));
            ((View) tabs[i].getParent()).setBackground(i == k ? navGlow() : null);
        }
        prefs.edit().putInt("tab", k).apply();
        if (k > 0) { renderPlans(); renderMore(); renderExtras(); renderWatch(); renderCamAuto(); }
    }

    private static final String[] NAV_ICO = {"home", "device", "control", "gear"};

    private android.graphics.drawable.Drawable navGlow() {
        GradientDrawable g = new HudFrame(GradientDrawable.Orientation.BOTTOM_TOP, new int[]{NeonViews.alpha(T.accent, 0.22f), 0x00000000});
        g.setCornerRadius(px(16));
        return g;
    }

    /** Неоновая карточка: стекло, тонкая рамка, заголовок со значком. */
    private LinearLayout ncard(String title, String icon) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable g = new HudFrame(GradientDrawable.Orientation.TL_BR, new int[]{0x1CFFFFFF, 0x08FFFFFF});
        g.setCornerRadius(px(22));
        g.setStroke(Math.max(1, px(1)), 0x26FFFFFF);
        l.setBackground(g);
        l.setPadding(px(16), px(14), px(16), px(16));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.setMargins(0, 0, 0, px(12));
        l.setLayoutParams(p);
        if (title != null) {
            LinearLayout h = new LinearLayout(this);
            h.setGravity(Gravity.CENTER_VERTICAL);
            if (icon != null) {
                android.widget.ImageView iv = new android.widget.ImageView(this);
                iv.setImageDrawable(new NeonViews.Ico(icon, T.accent));
                LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(px(16), px(16));
                ip.setMargins(0, 0, px(8), 0);
                h.addView(iv, ip);
            }
            TextView t = text(title.toUpperCase(Locale.ROOT), 11.5f, DIM, true);
            t.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
            t.setLetterSpacing(0.12f);
            h.addView(t);
            h.setPadding(0, 0, 0, px(10));
            l.addView(h);
        }
        return l;
    }

    /** Кнопка с неоновой обводкой и значком. */
    private Button obtn(String label, String icon, int color) {
        Button b = new Button(this);
        b.setText(label); b.setAllCaps(false); b.setTextSize(14.5f); b.setTextColor(color);
        b.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        GradientDrawable g = new HudFrame();
        g.setColor(NeonViews.alpha(color, 0.08f));
        g.setStroke(px(1.5f), NeonViews.alpha(color, 0.85f));
        g.setCornerRadius(px(14));
        b.setBackground(g);
        b.setStateListAnimator(null);
        b.setShadowLayer(px(6), 0, 0, NeonViews.alpha(color, 0.6f));
        if (icon != null) {
            NeonViews.Ico d = new NeonViews.Ico(icon, color);
            d.setBounds(0, 0, px(18), px(18));
            b.setCompoundDrawables(d, null, null, null);
            b.setCompoundDrawablePadding(px(6));
        }
        b.setPadding(px(12), 0, px(12), 0);
        b.setMinHeight(px(46)); b.setMinimumHeight(px(46));
        return b;
    }

    private void buildUi() {
        getWindow().setStatusBarColor(T.bg);
        getWindow().setNavigationBarColor(0xFF05060E);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{T.bg, 0xFF0A1424, T.bg2}));
        root.setFitsSystemWindows(true);
        android.widget.FrameLayout content = new android.widget.FrameLayout(this);
        root.addView(content, new LinearLayout.LayoutParams(-1, 0, 1));

        buildHome(page(0));
        buildDevice(page(1));
        buildControl(page(2));
        buildSettings(page(3));
        if (oneMode) {                                           // всё в одном окне: старые вкладки собраны, но не показаны (их кнопки живут в окне и меню)
            content.addView(buildOne(), new android.widget.FrameLayout.LayoutParams(-1, -1));
            setContentView(root);
            renderPlans(); renderMore(); renderWatch(); renderExtras(); renderCamAuto(); applySharp();
            render(null, null); renderOne(null);
            return;
        }
        for (ScrollView sv : scrolls) content.addView(sv, new android.widget.FrameLayout.LayoutParams(-1, -1));

        // нижняя панель: значки линиями
        LinearLayout nav = new LinearLayout(this);
        GradientDrawable ng = new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xF20A0B1C, 0xFF05060E});
        nav.setBackground(ng);
        nav.setPadding(px(8), px(6), px(8), px(6));
        View line = new View(this);
        line.setBackground(new HudFrame(GradientDrawable.Orientation.LEFT_RIGHT, new int[]{0x0000E5FF, NeonViews.alpha(T.accent, 0.5f), NeonViews.alpha(T.accent2, 0.5f), 0x00FF3DCB}));
        root.addView(line, new LinearLayout.LayoutParams(-1, Math.max(1, px(1))));
        String[] labels = {"Главная", "Устройство", "Контроль", "Настройки"};
        for (int i = 0; i < NTAB; i++) {
            final int k = i;
            LinearLayout it = new LinearLayout(this);
            it.setOrientation(LinearLayout.VERTICAL);
            it.setGravity(Gravity.CENTER);
            it.setPadding(0, px(6), 0, px(6));
            navIco[i] = new android.widget.ImageView(this);
            it.addView(navIco[i], new LinearLayout.LayoutParams(px(24), px(24)));
            TextView t = text(labels[i], 11, DIM, true);
            t.setGravity(Gravity.CENTER);
            t.setPadding(0, px(3), 0, 0);
            it.addView(t);
            it.setOnClickListener(v -> showTab(k));
            tabs[i] = t;
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
            lp.setMargins(px(4), 0, px(4), 0);
            nav.addView(it, lp);
        }
        root.addView(nav, new LinearLayout.LayoutParams(-1, -2));
        setContentView(root);
        showTab(prefs.getInt("tab", 0));
        renderPlans();
        renderMore();
        renderWatch();
        renderExtras();
        renderCamAuto();
        applySharp();
        render(null, null);
    }

    // ------------------------------------------------------------------ вкладки «Устройство», «Контроль», «Настройки»
    private Button bCamAuto, bCamFull;

    private void buildDevice(LinearLayout pg) {
        pg.addView(title("Устройство", null));
        LinearLayout pc = ncard("Ход печати", "layers");
        pc.addView(tvState);
        pc.addView(tvFile);
        bar = themedBar(6);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, px(8));
        bl.setMargins(0, px(10), 0, px(8));
        pc.addView(bar, bl);
        pc.addView(tvProg);
        liveBox = new android.widget.FrameLayout(this); liveBox.setBackgroundColor(0xFF15171B);
        LinearLayout.LayoutParams lbp = new LinearLayout.LayoutParams(-1, px(300)); lbp.setMargins(0, px(10), 0, 0);
        pc.addView(liveBox, lbp);
        liveInfo = text("", 13.5f, FG, false);
        pc.addView(liveInfo);
        bLive = button("⛶  3D на весь экран", T.btn);
        bLive.setOnClickListener(v -> openLive());
        LinearLayout.LayoutParams lvp = new LinearLayout.LayoutParams(-1, -2); lvp.setMargins(0, px(8), 0, 0);
        pc.addView(bLive, lvp);
        Button bOnP = button("🖨  Файлы на принтере — печать снова", T.btn);   // что уже лежит на принтере: запустить без новой отправки
        bOnP.setOnClickListener(v -> storedFiles());
        pc.addView(bOnP, new LinearLayout.LayoutParams(lvp));
        pg.addView(pc);
        tempWidget(pg);
        LinearLayout sc = ncard("Катушки и расход", "layers");
        slotsRow = new LinearLayout(this);
        slotsRow.setOrientation(LinearLayout.HORIZONTAL);
        sc.addView(slotsRow);
        tvTempsMini = text("", 13, DIM, false);
        tvTempsMini.setPadding(0, px(10), 0, 0);
        sc.addView(tvTempsMini);
        Button bStock = button("📦  Склад катушек", T.btn);
        bStock.setOnClickListener(v -> Stock.show(this, prefs, () -> { if (last != null) render(last, null); }));
        LinearLayout.LayoutParams skp = new LinearLayout.LayoutParams(-1, -2); skp.setMargins(0, px(8), 0, 0);
        sc.addView(bStock, skp);
        pg.addView(sc);
        LinearLayout lc = ncard("Свет и камера", "bulb");
        lc.addView(row(bLight, bSharp, bCam));
        pg.addView(lc);
        actionWidget(pg);
        LinearLayout ic = ncard("Сведения", "info");
        tvTemps.setTextColor(FG); tvTemps.setTextSize(13.5f); tvTemps.setLineSpacing(px(3), 1f);
        ic.addView(tvTemps);
        pg.addView(ic);
    }

    private void buildControl(LinearLayout pg) {
        pg.addView(title("Контроль", null));
        LinearLayout cc = ncard("Камера", "cam");
        bCamFull = obtn("Во весь экран: зум, запись, перемотка, слоумо", "full", T.accent);
        bCamFull.setOnClickListener(v -> openCam());
        cc.addView(bCamFull, new LinearLayout.LayoutParams(-1, -2));
        bCamAuto = gtile("📷", "Камера при запуске", "", T.btn, v -> { prefs.edit().putBoolean("camAuto", !prefs.getBoolean("camAuto", true)).apply(); renderCamAuto(); });
        LinearLayout r = hrow(10, bCamAuto);
        ((LinearLayout.LayoutParams) r.getLayoutParams()).setMargins(0, px(10), 0, 0);
        cc.addView(r);
        pg.addView(cc);
        bWatch = gtile("🔔", "Слежение", "", T.btn, v -> watchDialog());
        bLapse = gtile("🎞", "Таймлапс", "", T.btn, v -> { prefs.edit().putBoolean("lapse2", !prefs.getBoolean("lapse2", true)).apply(); renderExtras(); });
        pg.addView(hrow(10, bWatch, bLapse));
        bAi = gtile("🤖", "ИИ-слежение", "", T.btn, v -> aiSettings());
        bAgent = gtile("🧠", "ИИ-агент", "", T.btn, v -> agentSettings());
        pg.addView(hrow(10, bAi, bAgent));
        bRef = gtile("📸", "Пустой стол", "", T.btn, v -> rememberBed());
        bCam2 = gtile("📹", "Доп. камера", "", T.btn, v -> cam2Settings());
        pg.addView(hrow(10, bRef, bCam2));
        LinearLayout pc = ncard("Запланированная печать", "calendar");
        plansBox = new LinearLayout(this);
        plansBox.setOrientation(LinearLayout.VERTICAL);
        pc.addView(plansBox);
        tvPlans = text("", 12.5f, DIM, false);
        tvPlans.setPadding(0, px(8), 0, 0);
        pc.addView(tvPlans);
        Button addPlan = obtn("Запланировать печать", "clock", T.accent2);
        addPlan.setOnClickListener(v -> planSource());
        pc.addView(row(addPlan));
        pg.addView(pc);
    }

    private void buildSettings(LinearLayout pg) {
        pg.addView(title("Настройки", null));
        bTheme = gtile("🎨", "Подсветка", Theme.ACCENTS[Math.max(0, Math.min(Theme.ACCENTS.length - 1, prefs.getInt("neonAccent", 2)))], T.btn, v -> pickTheme());
        bPrinter = gtile("🔌", "Принтер", prefs.getString("ip", Defaults.IP), T.btn, v -> settings());
        pg.addView(hrow(10, bTheme, bPrinter));
        bBridge = gtile("🌍", "Telegram", "", T.remote, v -> bridgeSettings());
        bDesk = gtile("💻", "Ноутбук-мост", "", T.remote, v -> deskSettings());
        pg.addView(hrow(10, bBridge, bDesk));
        Button bAbout = gtile("ℹ", "Версия", "7.7 · неон, камера с перемоткой, закладные", T.btn2, v -> toast("«Печать C5» 7.7"));
        pg.addView(hrow(10, bAbout));
        tvBridge = text("", 12.5f, DIM, false);
        pg.addView(tvBridge);
    }

    private void renderCamAuto() {
        if (bCamAuto == null) return;
        boolean on = prefs.getBoolean("camAuto", true);
        setTile(bCamAuto, "📷", "Камера при запуске", on ? "включается сама" : "по нажатию");
        bCamAuto.setBackground(shape(on ? T.okBg : T.btn, 14));
    }

    // ------------------------------------------------------------------ главная (неон)
    private ProgressBar hBar;
    private TextView tvBig, tvTNoz, tvTBed, tvTCh, camHint;
    private TextView tvHeroFile, tvEta, tvHeroInfo, tvLive, tvLightPill;
    private final NeonViews.Gauge[] gauges = new NeonViews.Gauge[4];
    private final int[] gaugeIdx = {1, 0, 2, 4};
    private final NeonViews.Spool[] spools = new NeonViews.Spool[4];
    private final TextView[] spBadge = new TextView[4], spMat = new TextView[4], spCol = new TextView[4], spLeft = new TextView[4];
    private final LiveBar[] spBar = new LiveBar[4];

    private TextView tileValue;

    /** Плитка «подпись / значение»; значение — в tileValue. */
    private LinearLayout tile(String label, String value) {
        LinearLayout t = new LinearLayout(this);
        t.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable g = shape(CARD, T.radius - 4);
        if (T.stroke != 0) g.setStroke(Math.max(1, px(1)), T.stroke);
        t.setBackground(g);
        t.setPadding(px(14), px(12), px(14), px(12));
        TextView l = text(label, 12, DIM, false);
        tileValue = text(value, 22, FG, true);
        tileValue.setTypeface(T.nums());
        t.addView(tileValue);
        t.addView(l);
        return t;
    }

    private LinearLayout hrow(int gap, View... vs) {
        LinearLayout r = new LinearLayout(this);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -1, 1);
            p.setMargins(i == 0 ? 0 : px(gap), 0, 0, 0);
            r.addView(vs[i], p);
        }
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, 0, 0, px(12));
        r.setLayoutParams(lp);
        return r;
    }

    private ProgressBar themedBar(int h) {
        ProgressBar b = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        b.setMax(1000);
        GradientDrawable fillD = new HudFrame(GradientDrawable.Orientation.LEFT_RIGHT, new int[]{T.accent, T.accent2});
        fillD.setCornerRadius(px(h));
        android.graphics.drawable.ClipDrawable fill = new android.graphics.drawable.ClipDrawable(fillD, Gravity.START, android.graphics.drawable.ClipDrawable.HORIZONTAL);
        android.graphics.drawable.LayerDrawable ld = new android.graphics.drawable.LayerDrawable(new android.graphics.drawable.Drawable[]{shape(T.track, h), fill});
        ld.setId(0, android.R.id.background); ld.setId(1, android.R.id.progress);
        b.setProgressDrawable(ld);
        return b;
    }

    /** Полоска остатка, которую можно менять. */
    static final class LiveBar extends View {
        float f; int col, bg;
        final android.graphics.Paint pt = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
        LiveBar(android.content.Context c, int bg) { super(c); this.bg = bg; }
        void set(float f, int col) { this.f = f; this.col = col; invalidate(); }
        @Override protected void onDraw(android.graphics.Canvas cv) {
            float h = getHeight(), w = getWidth(), r = h / 2;
            pt.setShader(null); pt.setColor(bg); cv.drawRoundRect(0, 0, w, h, r, r, pt);
            if (f <= 0) return;
            pt.setShader(new android.graphics.LinearGradient(0, 0, w, 0, NeonViews.alpha(col, 0.6f), col, android.graphics.Shader.TileMode.CLAMP));
            cv.drawRoundRect(0, 0, Math.max(h, w * Math.min(1, f)), h, r, r, pt);
        }
    }

    private View camBlock(int heightDp) {
        android.widget.FrameLayout f = new android.widget.FrameLayout(this);
        GradientDrawable fb = shape(T.camBg, 18);
        fb.setStroke(px(1), NeonViews.alpha(T.accent, 0.35f));
        f.setBackground(fb);
        f.setClipToOutline(true);
        cam = new ImageView(this);
        cam.setScaleType(ImageView.ScaleType.CENTER_CROP);
        f.addView(cam, new android.widget.FrameLayout.LayoutParams(-1, -1));
        camHint = text("Камера подключается…", 13.5f, 0xFFCFD3DA, true);
        camHint.setGravity(Gravity.CENTER);
        f.addView(camHint, new android.widget.FrameLayout.LayoutParams(-1, -1));
        tvLive = text("○ КАМЕРА", 11, 0xFFFFFFFF, true);
        tvLive.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        tvLive.setPadding(px(9), px(4), px(9), px(4));
        tvLive.setBackground(shape(0x88000000, 10));
        android.widget.FrameLayout.LayoutParams lp = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.START | Gravity.TOP);
        lp.setMargins(px(10), px(10), 0, 0);
        f.addView(tvLive, lp);
        tvLightPill = text("💡 Свет", 12.5f, 0xFFFFFFFF, true);
        tvLightPill.setPadding(px(12), px(6), px(12), px(6));
        tvLightPill.setBackground(shape(0x88000000, 14));
        tvLightPill.setOnClickListener(v -> toggleLight());
        android.widget.FrameLayout.LayoutParams lp2 = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.TOP);
        lp2.setMargins(0, px(8), px(8), 0);
        f.addView(tvLightPill, lp2);
        TextView hint = text("⛶  дважды — во весь экран", 11, 0xCCFFFFFF, false);
        hint.setPadding(px(9), px(4), px(9), px(4));
        hint.setBackground(shape(0x66000000, 10));
        android.widget.FrameLayout.LayoutParams lp3 = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
        lp3.setMargins(0, 0, px(8), px(8));
        if (!oneMode) f.addView(hint, lp3);
        camFrame = f;
        android.view.GestureDetector gd = new android.view.GestureDetector(this, new android.view.GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDown(android.view.MotionEvent e) { return true; }
            @Override public boolean onSingleTapConfirmed(android.view.MotionEvent e) { if (!camOn) { camWanted = true; startCam(); } return true; }
            @Override public boolean onDoubleTap(android.view.MotionEvent e) { openCam(); return true; }
        });
        f.setOnTouchListener((v, e) -> gd.onTouchEvent(e));
        camHolder = new LinearLayout(this);
        camHolder.setOrientation(LinearLayout.VERTICAL);
        camHolder.addView(f, new LinearLayout.LayoutParams(-1, px(heightDp)));
        bridgeView = null;
        if (PhoneBridge.on(this)) {                               // камера телефона-моста — живьём, рядом с основной
            android.widget.FrameLayout fb2 = new android.widget.FrameLayout(this);
            GradientDrawable bb = shape(T.camBg, 18);
            bb.setStroke(px(1), NeonViews.alpha(T.accent, 0.35f));
            fb2.setBackground(bb);
            fb2.setClipToOutline(true);
            bridgeView = new BridgeCamView(this);
            fb2.addView(bridgeView, new android.widget.FrameLayout.LayoutParams(-1, -1));
            TextView bt = text("🔦", 18, Color.WHITE, false);
            bt.setPadding(px(12), px(6), px(12), px(6));
            bt.setBackground(shape(0x88000000, 14));
            bt.setOnClickListener(v -> bridgeTorch());
            android.widget.FrameLayout.LayoutParams btp = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.TOP);
            btp.setMargins(0, px(8), px(8), 0);
            fb2.addView(bt, btp);
            TextView fs = text("⛶", 18, Color.WHITE, false);
            fs.setPadding(px(12), px(6), px(12), px(6));
            fs.setBackground(shape(0x88000000, 14));
            fs.setOnClickListener(v -> bridgeFull());
            android.widget.FrameLayout.LayoutParams fsp = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
            fsp.setMargins(0, 0, px(8), px(8));
            fb2.addView(fs, fsp);
            bridgeView.setOnClickListener(v -> bridgeFull());     // нажатие — во весь экран: зум, запись, перемотка, управление камерой моста
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, px(Math.max(170, heightDp * 3 / 4)));
            bp.setMargins(0, px(8), 0, 0);
            camHolder.addView(fb2, bp);
            if (resumed) bridgeView.play(PhoneBridge.url(this, "/stream.mjpg"));
        }
        String c2 = Cam2.url(this);
        if (PhoneBridge.on(this) && c2.contains("k=" + PhoneBridge.key(this))) c2 = "";   // мост уже показан выше
        final String c2f = c2;
        if (!c2.isEmpty()) {                                      // доп. камера: по нажатию — видео, 🔊 — звук
            android.widget.FrameLayout f2 = new android.widget.FrameLayout(this);
            f2.setBackground(shape(T.camBg, 18));
            f2.setClipToOutline(true);
            cam2View = new Cam2.View(this);
            f2.addView(cam2View, new android.widget.FrameLayout.LayoutParams(-1, -1));
            TextView lbl = text("📹 Доп. камера — нажмите, чтобы смотреть", 13, 0xFFCFD3DA, true);
            lbl.setGravity(Gravity.CENTER);
            f2.addView(lbl, new android.widget.FrameLayout.LayoutParams(-1, -1));
            TextView snd = text("🔇", 22, Color.WHITE, false);
            snd.setPadding(px(12), px(8), px(12), px(8));
            snd.setBackground(shape(0x66000000, 14));
            android.widget.FrameLayout.LayoutParams sp = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
            sp.setMargins(0, 0, px(8), px(8));
            f2.addView(snd, sp);
            cam2View.onState = () -> lbl.setText(cam2View.playing() && cam2View.state.equals("идёт") ? "" : cam2View.state.isEmpty() ? "📹 Доп. камера — нажмите, чтобы смотреть" : "📹 " + cam2View.state);
            f2.setOnClickListener(v -> { if (cam2View.playing()) cam2View.stop(); else cam2View.play(c2f); });
            snd.setOnClickListener(v -> {
                boolean on = !cam2View.sound();
                cam2View.setSound(on);
                snd.setText(on ? "🔊" : "🔇");
                if (on && !cam2View.playing()) cam2View.play(c2f);
            });
            LinearLayout.LayoutParams p2 = new LinearLayout.LayoutParams(-1, px(Math.max(150, heightDp * 3 / 4)));
            p2.setMargins(0, px(8), 0, 0);
            camHolder.addView(f2, p2);
        }
        return camHolder;
    }

    private void buildHome(LinearLayout home) {
        // общие элементы (часть живёт на вкладке «Устройство»)
        tvDot = new TextView(this);
        tvPct = new TextView(this);
        tvTemps = text("", 13.5f, FG, false);
        tvState = text("Подключение…", 18, FG, true);
        tvFile = text("", 13.5f, DIM, false);
        tvProg = text("", 13.5f, FG, false);
        tvProg.setLineSpacing(px(2), 1f);
        tvErr = text("", 13.5f, BAD, false);
        tvErr.setVisibility(View.GONE);
        bPause = obtn("Пауза", "pause", T.accent);
        bStop = obtn("Стоп", "stop", T.accent2);
        bPause.setOnClickListener(v -> pauseResume());
        bSuperPause = button("⏸⏸  Супер-пауза · сменить цвет", T.btn);
        bSuperPause.setOnClickListener(v -> superPause());
        bStop.setOnClickListener(v -> confirmStop());
        bLight = button("💡", T.btn);
        bSharp = button("✨", T.btn);
        bCam = button("📷", T.btn);
        bLight.setOnClickListener(v -> toggleLight());
        bSharp.setOnClickListener(v -> { prefs.edit().putBoolean("sharp", !prefs.getBoolean("sharp", true)).apply(); applySharp(); });
        bCam.setOnClickListener(v -> { if (camOn) { camWanted = false; stopCam(); } else { camWanted = true; startCam(); } });

        // шапка: CREATOR 5 PRO, IP · прошивка, палитра, состояние
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout hl = new LinearLayout(this);
        hl.setOrientation(LinearLayout.VERTICAL);
        android.text.SpannableString ts = new android.text.SpannableString("CREATOR 5 PRO");
        ts.setSpan(new android.text.style.ForegroundColorSpan(T.accent), 8, 9, 0);
        ts.setSpan(new android.text.style.ForegroundColorSpan(T.accent2), 10, 13, 0);
        TextView title = text("", 22, FG, true);
        title.setText(ts);
        title.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        title.setLetterSpacing(0.10f);
        title.setShadowLayer(px(9), 0, 0, NeonViews.alpha(T.accent, 0.55f));
        hl.addView(title);
        tvSub = text("", 12, DIM, false);
        tvSub.setTypeface(Typeface.MONOSPACE);
        hl.addView(tvSub);
        head.addView(hl, new LinearLayout.LayoutParams(0, -2, 1));
        android.widget.ImageView pal = new android.widget.ImageView(this);
        pal.setImageDrawable(new NeonViews.Ico("palette", T.accent));
        pal.setPadding(px(9), px(9), px(9), px(9));
        GradientDrawable pg = shape(0x14FFFFFF, 14);
        pg.setStroke(px(1), 0x26FFFFFF);
        pal.setBackground(pg);
        pal.setOnClickListener(v -> pickTheme());
        LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(px(40), px(40));
        pp.setMargins(0, 0, px(8), 0);
        head.addView(pal, pp);
        tvChip = text("● …", 12.5f, FG, true);
        tvChip.setPadding(px(12), px(8), px(12), px(8));
        tvChip.setBackground(shape(0x14FFFFFF, 14));
        head.addView(tvChip);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(-1, -2);
        hp.setMargins(px(2), px(8), 0, px(14));
        home.addView(head, hp);

        // кольцо прогресса
        ring = new NeonViews.HeroRing(this);
        ring.style(0x16FFFFFF, FG, DIM, Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        hBar = themedBar(6);
        LinearLayout hero = ncard(null, null);
        LinearLayout hr = new LinearLayout(this);
        hr.setGravity(Gravity.CENTER_VERTICAL);
        hr.addView(ring, new LinearLayout.LayoutParams(px(168), px(168)));
        LinearLayout info = new LinearLayout(this);
        info.setOrientation(LinearLayout.VERTICAL);
        info.setPadding(px(12), 0, 0, 0);
        tvHeroFile = text("", 15, FG, true);
        tvHeroFile.setMaxLines(3);
        tvHeroFile.setEllipsize(android.text.TextUtils.TruncateAt.END);
        info.addView(tvHeroFile);
        tvEta = text("", 12.5f, T.accent, false);
        tvEta.setPadding(0, px(6), 0, 0);
        info.addView(tvEta);
        tvHeroInfo = text("", 12, DIM, false);
        tvHeroInfo.setPadding(0, px(4), 0, 0);
        tvHeroInfo.setLineSpacing(px(2), 1f);
        info.addView(tvHeroInfo);
        hr.addView(info, new LinearLayout.LayoutParams(0, -2, 1));
        hero.addView(hr);
        hero.addView(tvErr);
        hero.addView(row(bPause, bStop));
        home.addView(hero);

        // температуры: кольца со шкалой
        LinearLayout tc = ncard("Температура · нажмите, чтобы задать", "flame");
        LinearLayout gr = new LinearLayout(this);
        for (int i = 0; i < 4; i++) {
            final int k = i;
            gauges[i] = new NeonViews.Gauge(this, i < 3 ? "Сопло " + (i + 1) : "Стол", i < 3 ? T.accent : 0xFFFF8A3D, i < 3 ? 300 : 120);
            gauges[i].fg = FG; gauges[i].dim = DIM;
            gauges[i].setOnClickListener(v -> editTemp(gaugeIdx[k]));
            LinearLayout.LayoutParams gp = new LinearLayout.LayoutParams(0, -2, 1);
            gp.setMargins(i == 0 ? 0 : px(4), 0, 0, 0);
            gr.addView(gauges[i], gp);
        }
        tc.addView(gr);
        home.addView(tc);

        // камера: сразу при запуске
        LinearLayout cc = ncard("Камера", "cam");
        cc.addView(camBlock(206));
        home.addView(cc);

        // прутки
        LinearLayout sc = ncard("Прутки · нажмите, чтобы указать остаток", "layers");
        LinearLayout sr = new LinearLayout(this);
        for (int i = 0; i < 4; i++) {
            final int id = i + 1;
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setGravity(Gravity.CENTER_HORIZONTAL);
            spools[i] = new NeonViews.Spool(this);
            c.addView(spools[i], new LinearLayout.LayoutParams(-1, -2));
            spBadge[i] = text("слот " + id, 10.5f, DIM, true);
            spBadge[i].setPadding(px(7), px(2), px(7), px(2));
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-2, -2);
            bp.setMargins(0, px(4), 0, px(2));
            c.addView(spBadge[i], bp);
            spMat[i] = text("—", 13.5f, FG, true);
            spMat[i].setGravity(Gravity.CENTER);
            c.addView(spMat[i]);
            spCol[i] = text("", 11, DIM, false);
            spCol[i].setGravity(Gravity.CENTER);
            c.addView(spCol[i]);
            spBar[i] = new LiveBar(this, 0x1AFFFFFF);
            LinearLayout.LayoutParams lb = new LinearLayout.LayoutParams(-1, px(5));
            lb.setMargins(px(6), px(6), px(6), px(3));
            c.addView(spBar[i], lb);
            spLeft[i] = text("", 10.5f, DIM, false);
            spLeft[i].setGravity(Gravity.CENTER);
            c.addView(spLeft[i]);
            c.setOnClickListener(v -> spoolDialog(id));
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(0, -2, 1);
            cp.setMargins(i == 0 ? 0 : px(6), 0, 0, 0);
            sr.addView(c, cp);
        }
        sc.addView(sr);
        home.addView(sc);

        // режим печати
        speedCard = ncard("Режим печати", "control");
        LinearLayout seg = new LinearLayout(this);
        seg.setBackground(shape(0x26000000, 14));
        seg.setPadding(px(4), px(4), px(4), px(4));
        for (int i = 0; i < 4; i++) {
            final int k = i;
            Button b = new Button(this);
            b.setText(MODE_NAMES[i]); b.setAllCaps(false); b.setTextSize(13); b.setTextColor(FG);
            b.setPadding(0, 0, 0, 0); b.setStateListAnimator(null); b.setBackground(null);
            b.setMinHeight(px(42)); b.setMinimumHeight(px(42)); b.setMinWidth(0); b.setMinimumWidth(0);
            b.setOnClickListener(v -> setMode(k));
            bMode[i] = b;
            seg.addView(b, new LinearLayout.LayoutParams(0, -2, i == 1 ? 1.5f : 1));
        }
        speedCard.addView(seg);
        Button sm = new Button(this);
        sm.setText(MODE_NAMES[4] + " — подогрев, спячка и скорость по сменам сопел"); sm.setAllCaps(false); sm.setTextSize(13); sm.setTextColor(FG);
        sm.setStateListAnimator(null); sm.setBackground(null); sm.setMinHeight(px(42)); sm.setMinimumHeight(px(42));
        sm.setOnClickListener(v -> setMode(4));
        bMode[4] = sm;
        Button smSet = new Button(this);
        smSet.setText("⚙"); smSet.setTextSize(18); smSet.setTextColor(FG); smSet.setStateListAnimator(null);
        smSet.setBackground(shape(0x26000000, 14)); smSet.setMinHeight(px(42)); smSet.setMinimumHeight(px(42)); smSet.setMinWidth(0); smSet.setMinimumWidth(0);
        smSet.setOnClickListener(v -> smartDialog());
        LinearLayout smRow = new LinearLayout(this);
        smRow.addView(sm, new LinearLayout.LayoutParams(0, -2, 1));
        LinearLayout.LayoutParams ssp = new LinearLayout.LayoutParams(px(50), -2);
        ssp.setMargins(px(6), 0, 0, 0);
        smRow.addView(smSet, ssp);
        LinearLayout.LayoutParams smp = new LinearLayout.LayoutParams(-1, -2);
        smp.setMargins(0, px(6), 0, 0);
        speedCard.addView(smRow, smp);
        tvSpeedHint = text("", 12.5f, DIM, false);
        tvSpeedHint.setPadding(0, px(8), 0, 0);
        speedCard.addView(tvSpeedHint);
        tvAiLast = text("", 12.5f, T.accentSoft, false);
        speedCard.addView(tvAiLast);
        Button bSl = obtn("Нарезка", "scissors", T.accent2), bPl = obtn("План", "calendar", T.accent), bFi = obtn("Файл", "folder", T.accent);
        bSl.setOnClickListener(v -> openSlicer(null, null));
        bPl.setOnClickListener(v -> planSource());
        bFi.setOnClickListener(v -> pick());
        speedCard.addView(row(bSl, bPl, bFi));
        home.addView(speedCard);
    }

    private LinearLayout.LayoutParams lpBottom(int m) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.setMargins(0, 0, 0, px(m));
        return p;
    }

    /** Оставлен один стиль — «Неон»; палитра меняет цвет подсветки. */
    private void pickTheme() {
        int cur = Math.max(0, Math.min(Theme.ACCENTS.length - 1, prefs.getInt("neonAccent", 2)));
        new AlertDialog.Builder(this).setTitle("Цвет подсветки").setSingleChoiceItems(Theme.ACCENTS, cur, (d, w) -> {
            prefs.edit().putInt("neonAccent", w).putString("theme", "neon").apply();
            d.dismiss();
            stopCam();
            recreate();
        }).show();
    }

    // ------------------------------------------------------------------ всё в одном окне (вид 1 — карточки, вид 2 — пробирки)
    private boolean oneMode = true;
    private android.widget.FrameLayout camFrame;
    private int oneVar;
    private Button oPause, oStop, oSuper;
    private TextView oSub, oDot, oFile, oPct, oInfoL, oInfoR, oErr, oQueue, oBed, oCh, oMat, oSpeedHint, oAiLast, oPlans, oChipTg, oChipDesk, oChipTheme, oChipPhone, oTorchChip;
    private long brPollAt; private org.json.JSONObject brSt;
    private LiveViews.Progress oBar;
    private LiveViews.Gauge oGauge;
    private LiveViews.Dial oDial;
    private LinearLayout oSpdRow;
    private TextView oSpdMode, oSpdSlice, oSpdLayer;
    private boolean spdParsing;
    private LiveViews.Heat oBedBar, oChBar;
    private final LiveViews.Heat[] oNozBar = new LiveViews.Heat[4];
    private final LiveViews.Tube[] oTube = new LiveViews.Tube[4];
    private final LinearLayout[] oNoz = new LinearLayout[4];
    private final TextView[] oNozName = new TextView[4], oNozT = new TextView[4], oNozTg = new TextView[4], oNozFoot = new TextView[4], oNozBadge = new TextView[4];
    private final View[] oNozDot = new View[4];
    private final Button[] oMode = new Button[4];
    private final TextView[] oMatChip = new TextView[5];
    private LinearLayout oTSmart, oTAgent, oTWatch, oTLapse;
    private final java.util.Map<LinearLayout, TextView[]> oTileText = new java.util.HashMap<>();
    private final TextView[] oCamChip = new TextView[4];
    private android.widget.Switch oCamSw;
    private Button oPlanBtn;

    /** Неоновая карточка без заголовка, плотнее. */
    /** Заголовок HUD-блока: «◤ КАМЕРА И МОСТ» — мелко, разрядкой, циановым. */
    private TextView hudTitle(String s) {
        TextView t = text("◤ " + s.toUpperCase(new Locale("ru")), 11.5f, NeonViews.alpha(T.accent, 0.85f), true);
        t.setLetterSpacing(0.12f);
        t.setPadding(px(2), 0, 0, px(8));
        return t;
    }

    private LinearLayout ocard() {
        LinearLayout l = ncard(null, null);
        l.setPadding(px(12), px(12), px(12), px(12));
        return l;
    }

    /** Таблетка-кнопка: тёмное стекло, обводка цветом. */
    private TextView pill(String s, int col, View.OnClickListener l) {
        TextView t = text(s, 12.5f, FG, true);
        t.setPadding(px(10), px(6), px(10), px(6));
        GradientDrawable g = shape(0xAA06070F, 14);
        g.setStroke(px(1), NeonViews.alpha(col, 0.55f));
        t.setBackground(g);
        t.setSingleLine(true);
        if (l != null) t.setOnClickListener(l);
        return t;
    }

    /** Кнопка-обводка для шапки и низа. */
    private Button oBtn(String label, String icon, int col, View.OnClickListener l) {
        Button b = obtn(label, icon, col);
        b.setOnClickListener(l);
        return b;
    }

    // ---------- всплывающие подсказки в стиле окна: удержание → пузырь с пояснением и действиями
    /** Пузырь над видом: текст и (по желанию) кнопки действий. */
    private void bubble(View anchor, String msg, Object... acts) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(14), px(12), px(14), px(12));
        GradientDrawable g = new HudFrame(GradientDrawable.Orientation.TL_BR, new int[]{0xF2121530, 0xF20A0B1C});
        g.setCornerRadius(px(16));
        g.setStroke(px(1.2f), NeonViews.alpha(T.accent, 0.8f));
        l.setBackground(g);
        l.setElevation(px(12));
        TextView t = text(msg, 13.5f, FG, false);
        t.setLineSpacing(px(2), 1f);
        l.addView(t);
        ScrollView box = new ScrollView(this);
        box.addView(l);
        final android.widget.PopupWindow pw = new android.widget.PopupWindow(box, Math.min(getResources().getDisplayMetrics().widthPixels - px(32), px(340)), -2, true);
        for (int i = 0; i + 1 < acts.length; i += 2) {
            final Runnable r = (Runnable) acts[i + 1];
            TextView a = pill((String) acts[i], T.accent, v -> { pw.dismiss(); r.run(); });
            a.setTextColor(T.accent);
            a.setPadding(px(12), px(9), px(12), px(9));
            LinearLayout.LayoutParams ap = new LinearLayout.LayoutParams(-1, -2);
            ap.setMargins(0, px(8), 0, 0);
            l.addView(a, ap);
        }
        pw.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0));
        pw.setOutsideTouchable(true);
        pw.setAnimationStyle(android.R.style.Animation_Dialog);
        // место: под элементом, а если внизу экрана не помещается — над ним (раньше меню у нижних кнопок обрезалось в полоску)
        int pwW = pw.getWidth();
        l.measure(View.MeasureSpec.makeMeasureSpec(pwW, View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED));
        int h = l.getMeasuredHeight();
        android.graphics.Rect vis = new android.graphics.Rect();
        anchor.getWindowVisibleDisplayFrame(vis);
        int[] at = new int[2];
        anchor.getLocationOnScreen(at);
        int x = Math.max(vis.left + px(8), Math.min(at[0] + anchor.getWidth() / 2 - pwW / 2, vis.right - pwW - px(8)));
        int below = at[1] + anchor.getHeight() + px(4), above = at[1] - h - px(4);
        int y = below + h <= vis.bottom - px(8) ? below : above >= vis.top + px(8) ? above : Math.max(vis.top + px(8), vis.bottom - h - px(8));
        if (h > vis.height() - px(16)) pw.setHeight(vis.height() - px(16));
        pw.showAtLocation(anchor, Gravity.TOP | Gravity.START, x, y);
    }

    /** Удержание вида — подсказка. */
    private <V extends View> V tip(V v, String msg, Object... acts) {
        v.setOnLongClickListener(x -> { bubble(x, msg, acts); return true; });
        return v;
    }

    /** Меню-пузырь: список действий. */
    private void menu(View anchor, String title, Object... acts) { bubble(anchor, title, acts); }

    private View buildOne() {
        oneVar = holoOn() ? 3 : prefs.getInt("homeVar", 2);        // 3 — голограмма (главный вид), 1 и 2 — прежние, запасные
        boolean v2 = oneVar != 1, v3 = oneVar == 3;
        LinearLayout pg = new LinearLayout(this);
        pg.setOrientation(LinearLayout.VERTICAL);
        pg.setPadding(px(12), px(6), px(12), px(20));
        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);
        sv.addView(pg);

        // шапка
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout hl = new LinearLayout(this);
        hl.setOrientation(LinearLayout.VERTICAL);
        TextView title = text("CREATOR 5 PRO", 25, T.accent, true);
        title.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
        title.setShadowLayer(px(12), 0, 0, NeonViews.alpha(T.accent, 0.85f));
        tip(title, "Главный экран — всё в одном окне. Удерживайте любой элемент, чтобы узнать, что он делает.",
                v2 ? "Вид 1 — карточки" : "Вид 2 — пробирки", (Runnable) () -> { prefs.edit().putInt("homeVar", v2 ? 1 : 2).apply(); stopCam(); recreate(); });
        hl.addView(title);
        LinearLayout subRow = new LinearLayout(this);
        subRow.setGravity(Gravity.CENTER_VERTICAL);
        oDot = text("●", 12, OK, true);
        if (!v2) subRow.addView(oDot);
        oSub = text("", 12.5f, DIM, false);
        oSub.setPadding(v2 ? 0 : px(6), 0, 0, 0);
        oSub.setOnClickListener(v -> settings());
        tip(oSub, "Адрес принтера в сети и прошивка. Нажмите — IP, серийный номер и код доступа.");
        subRow.addView(oSub);
        hl.addView(subRow);
        head.addView(hl, new LinearLayout.LayoutParams(0, -2, 1));
        oPause = oBtn("Пауза", v2 ? null : "pause", T.accent, v -> pauseResume());
        tip(oPause, "Пауза — сопло отъезжает, нагрев держится. Супер-пауза останавливает печать на слое, чтобы сменить пластик, и потом продолжает с этого места.",
                "⏸⏸ Супер-пауза — сменить цвет", (Runnable) this::superPause);
        oStop = oBtn("Стоп", null, 0xFFFF4D6D, v -> confirmStop());
        tip(oStop, "Отменить печать (спросит подтверждение).");
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-2, px(40));
        bp.setMargins(px(6), 0, 0, 0);
        head.addView(oPause, bp);
        head.addView(oStop, new LinearLayout.LayoutParams(bp));
        android.widget.ImageView gear = new android.widget.ImageView(this);
        gear.setImageDrawable(new NeonViews.Ico("gear", DIM));
        gear.setPadding(px(8), px(8), px(4), px(8));
        gear.setOnClickListener(this::settingsMenu);
        tip(gear, "Настройки: принтер, подсветка, Telegram, ноутбук-мост, ИИ, камеры, вид главной.");
        head.addView(gear, new LinearLayout.LayoutParams(px(38), px(40)));
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(-1, -2);
        hp.setMargins(px(2), px(4), 0, px(8));
        pg.addView(head, hp);

        if (v2 && !v3) {                                       // строка состояний: Telegram · ноутбук · подсветка
            android.widget.HorizontalScrollView hs = new android.widget.HorizontalScrollView(this);
            hs.setHorizontalScrollBarEnabled(false);
            LinearLayout chips = new LinearLayout(this);
            oChipTg = pill("", T.accent, v -> bridgeSettings());
            tip(oChipTg, "Telegram через «Мост» — управление и уведомления из любого места.");
            oChipDesk = pill("", T.accent, v -> deskSettings());
            tip(oChipDesk, "Ноутбук-мост: агент и нарезка на компьютере дома, если телефон вне сети.");
            oChipTheme = pill("", T.accent, v -> pickTheme());
            tip(oChipTheme, "Цвет подсветки приложения.");
            oChipPhone = pill("", T.accent, v -> phoneBridgeSettings());
            tip(oChipPhone, "Телефон-мост у принтера: его камера, фонарик и микрофон — для слежения и ИИ.");
            for (TextView c : new TextView[]{oChipTg, oChipPhone, oChipDesk, oChipTheme}) {
                LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-2, -2);
                cp.setMargins(0, 0, px(6), 0);
                chips.addView(c, cp);
            }
            hs.addView(chips);
            LinearLayout.LayoutParams hsp = new LinearLayout.LayoutParams(-1, -2);
            hsp.setMargins(0, 0, 0, px(10));
            pg.addView(hs, hsp);
        }

        // камера + ход печати
        LinearLayout hero = ocard();
        GradientDrawable hg = new HudFrame(GradientDrawable.Orientation.TL_BR, new int[]{0x1CFFFFFF, 0x08FFFFFF});
        hg.setCornerRadius(px(22));
        hg.setStroke(px(1.2f), NeonViews.alpha(T.accent, v2 ? 0.25f : 0.6f));
        hero.setBackground(hg);
        LinearLayout camCard = null;
        if (v2) {                                                  // HUD: камера — свой блок с заголовком, ход печати и крутилка — отдельно
            camCard = ocard();
            if (!v3) camCard.addView(hudTitle("Камера и мост"));
            camCard.addView(camBlock(250));
            pg.addView(camCard);
        } else hero.addView(camBlock(220));
        camOverlay(v2);
        if (!v2) {
            LinearLayout fr = new LinearLayout(this);
            fr.setGravity(Gravity.CENTER_VERTICAL);
            fr.setPadding(px(4), px(12), px(4), 0);
            oFile = text("", 16, FG, true);
            oFile.setSingleLine(true);
            oFile.setEllipsize(android.text.TextUtils.TruncateAt.MIDDLE);
            fr.addView(oFile, new LinearLayout.LayoutParams(0, -2, 1));
            oPct = text("", 34, T.accent, true);
            oPct.setShadowLayer(px(10), 0, 0, NeonViews.alpha(T.accent, 0.8f));
            fr.addView(oPct);
            hero.addView(fr);
            oBar = new LiveViews.Progress(this, false, T.accent, T.accent2);
            LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, px(22));
            bl.setMargins(px(2), px(4), px(2), px(4));
            hero.addView(oBar, bl);
            LinearLayout ir = new LinearLayout(this);
            ir.setPadding(px(4), 0, px(4), 0);
            oInfoL = text("", 12.5f, DIM, false);
            oInfoR = text("", 12.5f, DIM, false);
            ir.addView(oInfoL, new LinearLayout.LayoutParams(0, -2, 1));
            ir.addView(oInfoR);
            hero.addView(ir);
        } else {
            oFile = text("", 13.5f, DIM, false);
            oFile.setGravity(Gravity.CENTER);
            oFile.setSingleLine(true);
            oFile.setEllipsize(android.text.TextUtils.TruncateAt.MIDDLE);
            oFile.setPadding(0, px(10), 0, px(6));
            hero.addView(oFile);
            oBar = new LiveViews.Progress(this, true, T.accent, T.accent2);
            hero.addView(oBar, new LinearLayout.LayoutParams(-1, px(44)));
            oInfoL = text("", 12, DIM, false);
            oInfoL.setGravity(Gravity.CENTER);
            oInfoL.setPadding(0, px(8), 0, 0);
            hero.addView(oInfoL);
        }
        tip(oBar, "Ход печати. Время до конца считается по уже напечатанному; «закончит около» — по часам телефона.");
        oSpdRow = new LinearLayout(this);                          // спидометр: скорость сейчас и режимы
        oSpdRow.setGravity(Gravity.CENTER_VERTICAL);
        oSpdRow.setPadding(0, px(8), 0, 0);
        oGauge = new LiveViews.Gauge(this, T.accent, T.accent2);
        oGauge.fg = FG; oGauge.dim = NeonViews.alpha(FG, 0.55f);
        oSpdRow.addView(oGauge, new LinearLayout.LayoutParams(px(132), px(104)));
        LinearLayout sc = new LinearLayout(this);
        sc.setOrientation(LinearLayout.VERTICAL);
        sc.setPadding(px(8), 0, 0, 0);
        oSpdMode = text("", 13.5f, FG, true);
        oSpdSlice = text("", 12.5f, DIM, false);
        oSpdLayer = text("", 12, DIM, false);
        oSpdSlice.setPadding(0, px(3), 0, 0);
        oSpdLayer.setPadding(0, px(3), 0, 0);
        sc.addView(oSpdMode); sc.addView(oSpdSlice); sc.addView(oSpdLayer);
        oSpdRow.addView(sc, new LinearLayout.LayoutParams(0, -2, 1));
        if (v2) {                                                  // одна крутилка: скорость пальцем по кругу, режимы на кольце, остальное в центре
            oSpdRow.removeAllViews();
            oDial = new LiveViews.Dial(this, T.accent, T.accent2);
            oDial.names = !v3;
            oDial.fg = FG; oDial.dim = NeonViews.alpha(FG, 0.6f);
            oDial.on = new LiveViews.Dial.On() {
                @Override public void pct(int pc) {
                    prefs.edit().putString("speedMode", "normal").remove("critEnd").apply();
                    send(c -> c.speed(pc), "Скорость " + pc + "%");
                    renderModes(last);
                }
                @Override public void mode(int k) { setMode(k); }
            };
            oSpdRow.setGravity(Gravity.CENTER);
            oSpdRow.addView(oDial, new LinearLayout.LayoutParams(v3 ? px(290) : -1, -2));
        }
        hero.addView(oSpdRow);
        oSpdRow.setVisibility(View.GONE);
        tip(oSpdRow, "Спидометр: средняя скорость печати текущего слоя по файлу (длина линий / время), умноженная на «скорость %» принтера. "
                + "Принтер сам мм/с не сообщает — поэтому по слою, а не по каждой линии. Режим принтера меняется ниже («Тихий / Стандартный / Быстрый / Авто»), "
                + "режим нарезки — при нарезке: ⚡ Быстро (топперы) или 🐢 Супер-медленно.");
        oErr = text("", 13, BAD, false);
        oErr.setPadding(px(4), px(8), px(4), 0);
        oErr.setVisibility(View.GONE);
        hero.addView(oErr);
        oQueue = text("", 12.5f, T.accent, true);
        oQueue.setPadding(px(4), px(6), px(4), 0);
        oQueue.setOnClickListener(v -> queueAsk(true));
        oQueue.setVisibility(View.GONE);
        hero.addView(oQueue);
        oSuper = oBtn("▶▶ Супер-старт", "play", T.accent2, v -> superStart());
        tip(oSuper, "Продолжить печать с места супер-паузы: откроется тот же стол, печать начнётся с нужного слоя.");
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.setMargins(0, px(8), 0, 0);
        hero.addView(oSuper, sp);
        liveBox = new android.widget.FrameLayout(this); liveBox.setBackgroundColor(0xFF15171B);
        LinearLayout.LayoutParams olb = new LinearLayout.LayoutParams(-1, px(300)); olb.setMargins(0, px(10), 0, 0);
        hero.addView(liveBox, olb);
        liveInfo = text("", 13.5f, FG, false); liveInfo.setPadding(px(4), px(6), px(4), 0);
        hero.addView(liveInfo);
        bLive = button("⛶  3D на весь экран", T.btn);
        bLive.setOnClickListener(v -> openLive());
        LinearLayout.LayoutParams olv = new LinearLayout.LayoutParams(-1, -2); olv.setMargins(0, px(8), 0, 0);
        hero.addView(bLive, olv);
        Button bOnP = button("🖨  Файлы на принтере — печать снова", T.btn);   // что уже лежит на принтере: запустить без новой отправки
        bOnP.setOnClickListener(v -> storedFiles());
        hero.addView(bOnP, new LinearLayout.LayoutParams(olv));
        LivePrint.inlKey = "";                                    // экран пересобран — объём заново в новое место
        pg.addView(hero);

        // сопла
        LinearLayout nr = new LinearLayout(this);
        for (int i = 0; i < 4; i++) {
            final int k = i;
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setGravity(v2 ? Gravity.CENTER_HORIZONTAL : Gravity.START);
            c.setPadding(px(v2 ? 6 : 10), px(10), px(v2 ? 6 : 8), px(10));
            if (!v2) {
                LinearLayout top = new LinearLayout(this);
                top.setGravity(Gravity.CENTER_VERTICAL);
                oNozDot[i] = new View(this);
                top.addView(oNozDot[i], new LinearLayout.LayoutParams(px(10), px(10)));
                oNozName[i] = text("Сопло " + (i + 1), 13, FG, true);
                oNozName[i].setPadding(px(6), 0, 0, 0);
                top.addView(oNozName[i]);
                c.addView(top);
                oNozT[i] = text("—", 26, FG, true);
                oNozT[i].setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
                oNozT[i].setPadding(0, px(6), 0, 0);
                c.addView(oNozT[i]);
                oNozTg[i] = text("", 12.5f, DIM, false);
                c.addView(oNozTg[i]);
                oNozBar[i] = new LiveViews.Heat(this, T.accent, T.accent2);
                LinearLayout.LayoutParams hb = new LinearLayout.LayoutParams(-1, px(7));
                hb.setMargins(0, px(10), 0, px(8));
                c.addView(oNozBar[i], hb);
                oNozFoot[i] = text("", 11.5f, 0xFFFFB238, true);
                oNozFoot[i].setSingleLine(true);
                c.addView(oNozFoot[i]);
            } else {
                oNozBadge[i] = text("слот " + (i + 1), 11, FG, true);
                oNozBadge[i].setPadding(px(8), px(3), px(8), px(3));
                oNozBadge[i].setSingleLine(true);
                c.addView(oNozBadge[i]);
                oTube[i] = new LiveViews.Tube(this);
                LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(-1, -2);
                tp.setMargins(0, px(4), 0, px(2));
                c.addView(oTube[i], tp);
                oNozName[i] = text("", 12.5f, FG, true);
                oNozName[i].setGravity(Gravity.CENTER);
                oNozName[i].setMaxLines(2);
                c.addView(oNozName[i]);
                oNozT[i] = text("", 12.5f, FG, false);
                oNozT[i].setGravity(Gravity.CENTER);
                oNozT[i].setSingleLine(true);
                c.addView(oNozT[i]);
                oNozFoot[i] = text("", 12.5f, DIM, false);
                oNozFoot[i].setGravity(Gravity.CENTER);
                c.addView(oNozFoot[i]);
            }
            c.setOnClickListener(v -> slotMenu(k));
            tip(c, "Сопло " + (i + 1) + " и пластик слота " + (i + 1) + ". Нажмите — задать температуру. "
                    + (v2 ? "Уровень в пробирке — остаток на катушке (укажите его кнопкой ниже); «ещё N г» — сколько этого пластика нужно до конца печати; пузырьки — сопло сейчас печатает. " : "Полоска — нагрев до цели. ")
                    + "Метка сверху — когда это сопло снова в работе.", "Указать остаток катушки", (Runnable) () -> spoolDialog(k + 1));
            oNoz[i] = c;
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(0, -1, 1);
            cp.setMargins(i == 0 ? 0 : px(7), 0, 0, 0);
            nr.addView(c, cp);
        }
        LinearLayout.LayoutParams np = new LinearLayout.LayoutParams(-1, -2);
        np.setMargins(0, 0, 0, px(12));
        if (!v2) pg.addView(nr, np);

        // стол, воздух, пластик
        if (!v2) {
            LinearLayout br = new LinearLayout(this);
            br.setGravity(Gravity.CENTER_VERTICAL);
            br.setPadding(px(4), 0, 0, 0);
            oBed = text("", 14, FG, false);
            oBed.setOnClickListener(v -> editTemp(4));
            tip(oBed, "Стол: сейчас / цель. Нажмите — задать.");
            oCh = text("", 14, FG, false);
            oCh.setPadding(px(16), 0, 0, 0);
            oCh.setOnClickListener(v -> editTemp(5));
            tip(oCh, "Воздух внутри принтера. Нажмите — включить подогрев камеры.");
            br.addView(oBed); br.addView(oCh, new LinearLayout.LayoutParams(0, -2, 1));
            oMat = pill("PETG ▾", T.accent, this::matMenu);
            oMat.setTextColor(0xFF05060E);
            oMat.setBackground(shape(T.accent, 16));
            tip(oMat, "Подогрев под пластик: сопло со слотом этого пластика и стол. ❄ — остудить всё.");
            br.addView(oMat);
            LinearLayout.LayoutParams brp = new LinearLayout.LayoutParams(-1, -2);
            brp.setMargins(0, 0, 0, px(12));
            pg.addView(br, brp);
        } else {
            LinearLayout hc = heatCard = ocard();                                // всё тепло в одной карточке: сопла-пробирки, стол, камера, нагрев под пластик
            if (!v3) { hc.addView(hudTitle("Филамент и терморежим")); hc.addView(nr, new LinearLayout.LayoutParams(-1, -2)); }
            else { oPlast = text("", 13.5f, FG, false); oPlast.setLineSpacing(px(3), 1f); hc.addView(oPlast); }
            LinearLayout r = new LinearLayout(this);
            r.setPadding(0, px(12), 0, 0);
            LinearLayout a = new LinearLayout(this), b = new LinearLayout(this);
            a.setOrientation(LinearLayout.VERTICAL); b.setOrientation(LinearLayout.VERTICAL);
            oBed = text("", 14, 0xFFFF8A3D, true);
            oBedBar = new LiveViews.Heat(this, 0xFFFF3D3D, 0xFFFFB238);
            a.addView(oBed);
            LinearLayout.LayoutParams hb = new LinearLayout.LayoutParams(-1, px(12));
            hb.setMargins(0, px(8), 0, 0);
            a.addView(oBedBar, hb);
            a.setOnClickListener(v -> editTemp(4));
            tip(a, "Стол: сейчас → цель. Нажмите — задать.");
            oCh = text("", 14, FG, true);
            oChBar = new LiveViews.Heat(this, 0xFF6B7AFF, 0xFFB46BFF);
            b.addView(oCh);
            b.addView(oChBar, new LinearLayout.LayoutParams(hb));
            b.setOnClickListener(v -> editTemp(5));
            tip(b, "Воздух внутри принтера. Нажмите — подогрев камеры.");
            r.addView(a, new LinearLayout.LayoutParams(0, -2, 1));
            LinearLayout.LayoutParams bp2 = new LinearLayout.LayoutParams(0, -2, 1);
            bp2.setMargins(px(14), 0, 0, 0);
            r.addView(b, bp2);
            hc.addView(r);
            LinearLayout mr = new LinearLayout(this);
            mr.setPadding(0, px(12), 0, 0);
            for (int k = 0; k < 5; k++) {
                final int mk = k;
                oMatChip[k] = text("♨ " + Materials.NAMES[k], 12, FG, true);
                oMatChip[k].setGravity(Gravity.CENTER);
                oMatChip[k].setPadding(0, px(7), 0, px(7));
                oMatChip[k].setOnClickListener(v -> preheat(mk));
                tip(oMatChip[k], "Нагреть под " + Materials.NAMES[k] + ": сопло " + Materials.NOZZLE[mk] + "°, стол " + Materials.BED[mk] + "°.",
                        "❄ Остудить всё", (Runnable) () -> send(c -> c.temperature(new int[]{0, 0, 0, 0}, 0, 0), "Нагрев выключен"));
                LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(0, -2, 1);
                mp.setMargins(k == 0 ? 0 : px(4), 0, 0, 0);
                mr.addView(oMatChip[k], mp);
            }
            hc.addView(mr);
            TextView dry = text(DryService.on ? "🔥 Сушка идёт — посмотреть" : "🔥 Сушка пластика", 13, FG, true);
            dry.setGravity(Gravity.CENTER);
            dry.setPadding(0, px(8), 0, px(8));
            dry.setBackground(shape(0x26FF9A3C, 14));
            dry.setOnClickListener(v -> dryDialog());
            LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(-1, -2);
            dlp.setMargins(0, px(10), 0, 0);
            hc.addView(dry, dlp);
            TextView stk = text("📦 Склад катушек", 13, FG, true);
            stk.setGravity(Gravity.CENTER);
            stk.setPadding(0, px(8), 0, px(8));
            stk.setBackground(shape(0x2640C8FF, 14));
            stk.setOnClickListener(v -> Stock.show(this, prefs, () -> { if (last != null) render(last, null); }));
            LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(-1, -2);
            slp.setMargins(0, px(10), 0, 0);
            hc.addView(stk, slp);
            String[] fl = {"🌀 Обдув модели", "🌬 Вентилятор камеры"};
            for (int k = 0; k < 2; k++) {
                final int fk = k;
                LinearLayout fr = new LinearLayout(this);
                fr.setOrientation(LinearLayout.HORIZONTAL);
                fr.setGravity(Gravity.CENTER_VERTICAL);
                fr.setPadding(0, px(k == 0 ? 10 : 2), 0, 0);
                TextView ft = text(fl[k], 13, FG, false);
                fr.addView(ft, new LinearLayout.LayoutParams(px(150), -2));
                android.widget.SeekBar sb = new android.widget.SeekBar(this);
                sb.setMax(20);                                            // шаг 5 %
                oFanSb[k] = sb;
                oFanTv[k] = text("—", 13, DIM, true);
                oFanTv[k].setGravity(Gravity.END);
                sb.setOnSeekBarChangeListener(new android.widget.SeekBar.OnSeekBarChangeListener() {
                    @Override public void onProgressChanged(android.widget.SeekBar b, int pr, boolean u) { if (u) oFanTv[fk].setText(pr * 5 + "%"); }
                    @Override public void onStartTrackingTouch(android.widget.SeekBar b) { fanTouch[fk] = true; }
                    @Override public void onStopTrackingTouch(android.widget.SeekBar b) {
                        int pc = b.getProgress() * 5;
                        fanSetAt[fk] = System.currentTimeMillis(); fanTouch[fk] = false;
                        send(c -> c.fans(fk == 0 ? pc : -200, fk == 1 ? pc : -200), (fk == 0 ? "Обдув модели: " : "Вентилятор камеры: ") + pc + "%"
                                + (fk == 0 ? ". Если в файле есть свои команды обдува, на следующем слое или смене сопла он может вернуть своё." : ""));
                    }
                });
                fr.addView(sb, new LinearLayout.LayoutParams(0, -2, 1));
                fr.addView(oFanTv[k], new LinearLayout.LayoutParams(px(48), -2));
                hc.addView(fr);
            }
            pg.addView(hc);
        }

        // режим печати и помощники
        LinearLayout mc = ocard();
        if (v2 && !v3) mc.addView(hudTitle("Автоматизация"));
        LinearLayout seg = new LinearLayout(this);
        seg.setBackground(shape(0x26000000, 14));
        seg.setPadding(px(3), px(3), px(3), px(3));
        String[] mn = {"Тихий", v2 ? "Стандартный" : "Стандарт", "Быстрый", "Авто"};
        String[] mt = {"Тише и аккуратнее, печать дольше.", "Скорости как заданы в файле при нарезке.", "Быстрее, но шумнее; на тонких деталях качество может упасть.",
                "Скорость по слоям: мелкие — медленнее, чтобы остыли; длинные — быстрее. С ИИ — ещё и по камере."};
        for (int i = 0; i < 4; i++) {
            final int k = i;
            Button b = new Button(this);
            b.setText(mn[i]); b.setAllCaps(false); b.setTextSize(14); b.setTextColor(FG);
            b.setPadding(0, 0, 0, 0); b.setStateListAnimator(null); b.setBackground(null);
            b.setMinHeight(px(40)); b.setMinimumHeight(px(40)); b.setMinWidth(0); b.setMinimumWidth(0);
            b.setOnClickListener(v -> setMode(k));
            tip(b, mt[i]);
            oMode[i] = b;
            seg.addView(b, new LinearLayout.LayoutParams(0, -2, i == 1 ? 1.5f : 1));
        }
        if (v2) { LinearLayout.LayoutParams sg = new LinearLayout.LayoutParams(-1, -2); sg.setMargins(0, px(6), 0, 0); hero.addView(seg, hero.indexOfChild(oSpdRow) + 1, sg); }
        else mc.addView(seg);
        oSpeedHint = text("", 12.5f, DIM, false);
        oSpeedHint.setGravity(v2 ? Gravity.CENTER : Gravity.START);
        oSpeedHint.setPadding(px(4), px(8), px(4), px(4));
        oSpeedHint.setVisibility(v2 ? View.VISIBLE : View.GONE);
        if (v2) hero.addView(oSpeedHint, hero.indexOfChild(seg) + 1); else mc.addView(oSpeedHint);
        oAiLast = text("", 12, T.accentSoft, false);
        oAiLast.setPadding(px(4), 0, px(4), px(4));
        mc.addView(oAiLast);
        oTSmart = feat("brain", "Умный", v -> setMode(4));
        tip(oTSmart, "Умный режим: заранее греет следующее сопло, усыпляет ненужные и подбирает скорость по сменам сопел.", "⚙ Настроить", (Runnable) this::smartDialog);
        oTAgent = feat("robot", "ИИ-агент", v -> agentSettings());
        tip(oTAgent, "ИИ-агент смотрит в камеры и сверяет с задуманным. Брак — ставит паузу. Не тот цвет — сообщает, через 5 минут меняет сам, если нужный пластик заправлен.");
        oTWatch = feat("bell", "Слежение", v -> watchDialog());
        tip(oTWatch, "Фоновое слежение: уведомит о паузе, ошибке, конце печати; держит ваши температуры. ИИ проверяет кадр с камеры через заданный интервал.",
                "🤖 Настроить ИИ-слежение", (Runnable) this::aiSettings);
        oTLapse = feat("film", "Таймлапс", v -> { prefs.edit().putBoolean("lapse2", !prefs.getBoolean("lapse2", true)).apply(); renderExtras(); });
        tip(oTLapse, "Своё видео печати: кадр раз в несколько слоёв, ролик собирается в конце и сохраняется в галерею.");
        if (!v2) {
            LinearLayout fr = new LinearLayout(this);
            LinearLayout[] ts = {oTSmart, oTAgent, oTWatch, oTLapse};
            for (int i = 0; i < 4; i++) {
                LinearLayout.LayoutParams fp = new LinearLayout.LayoutParams(0, px(84), 1);
                fp.setMargins(i == 0 ? 0 : px(8), px(10), 0, 0);
                fr.addView(ts[i], fp);
            }
            mc.addView(fr);
        } else {
            mc.addView(hrow(8, oTSmart, oTAgent));
            mc.addView(hrow(8, oTWatch, oTLapse));
        }
        if (v3) return buildHolo(camCard, hero, heatCard, mc);
        pg.addView(mc);

        if (v2) {
            oPlans = text("", 13.5f, FG, false);
            oPlans.setGravity(Gravity.CENTER);
            oPlans.setPadding(px(10), px(12), px(10), px(12));
            GradientDrawable pgd = shape(0x10FFFFFF, 16);
            pgd.setStroke(px(1), 0x26FFFFFF);
            oPlans.setBackground(pgd);
            oPlans.setOnClickListener(v -> plansMenu(v));
            tip(oPlans, "Печать по времени: начнёт сама в заданный час. За 5 минут — напоминание с кнопкой «Отменить».");
            LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(-1, -2);
            pp.setMargins(0, 0, 0, px(12));
            pg.addView(oPlans, pp);
        }
        Button bSl = oBtn("Нарезка", "scissors", 0xFFFF4D6D, v -> openSlicer(null, null));
        tip(bSl, "Нарезка в телефоне: STL, 3MF, GLB — цвета, сопла, поддержки, несколько столов.");
        oPlanBtn = oBtn("План", "calendar", T.accent, this::plansMenu);
        tip(oPlanBtn, "Запланировать печать на время или посмотреть планы.");
        Button bFi = oBtn("Файл", "folder", T.accent, this::fileMenu);
        tip(bFi, "Отправить файл с телефона, запустить снова с принтера или выбрать модель в каталоге.");
        pg.addView(row(bSl, oPlanBtn, bFi));
        return sv;
    }

    /** Плитка помощника: значок, название, состояние. */
    private LinearLayout feat(String ico, String name, View.OnClickListener l) {
        LinearLayout t = new LinearLayout(this);
        boolean v2 = oneVar != 1;
        t.setOrientation(v2 ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        t.setGravity(v2 ? Gravity.CENTER_VERTICAL : Gravity.CENTER);
        t.setPadding(px(10), px(10), px(10), px(10));
        android.widget.ImageView iv = new android.widget.ImageView(this);
        iv.setImageDrawable(new NeonViews.Ico(ico, T.accent));
        t.addView(iv, new LinearLayout.LayoutParams(px(v2 ? 24 : 28), px(v2 ? 24 : 28)));
        TextView n = text(name, 13.5f, FG, true), s = text("", 12, DIM, false);
        if (v2) {
            LinearLayout tx = new LinearLayout(this);
            tx.setOrientation(LinearLayout.VERTICAL);
            tx.setPadding(px(8), 0, 0, 0);
            tx.addView(n); tx.addView(s);
            t.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
        } else {
            n.setGravity(Gravity.CENTER); n.setPadding(0, px(6), 0, 0);
            t.addView(n);
        }
        t.setOnClickListener(l);
        oTileText.put(t, new TextView[]{n, s});
        return t;
    }

    private void featState(LinearLayout t, boolean on, String status) {
        if (t == null) return;
        GradientDrawable g = shape(on ? NeonViews.alpha(T.accent, 0.10f) : 0x10FFFFFF, 16);
        g.setStroke(px(on ? 1.5f : 1), on ? NeonViews.alpha(T.accent, 0.9f) : 0x26FFFFFF);
        t.setBackground(g);
        TextView[] tv = oTileText.get(t);
        if (tv != null) { tv[1].setText(status); tv[0].setTextColor(on ? FG : DIM); }
    }

    /** Наложения на камеру: вид 1 — «Камера и стол ▾» и «Весь экран», вид 2 — строки состояния и выключатель. */
    private void camOverlay(boolean v2) {
        if (camFrame == null) return;
        if (!v2) {
            TextView menu = pill("📷 Камера и стол ▾", T.accent, this::camMenu);
            tip(menu, "Доп. камера, снимок пустого стола, резкость, включение камеры при запуске.");
            android.widget.FrameLayout.LayoutParams a = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.START | Gravity.BOTTOM);
            a.setMargins(px(10), 0, 0, px(10));
            camFrame.addView(menu, a);
            TextView full = pill("⛶ Весь экран", T.accent, v -> openCam());
            tip(full, "Во весь экран: зум, запись, перемотка, слоумо. Ещё — двойное касание по камере.");
            android.widget.FrameLayout.LayoutParams b = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
            b.setMargins(0, 0, px(10), px(10));
            camFrame.addView(full, b);
            return;
        }
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        oCamChip[0] = pill("", T.accent, v -> cam2Settings());
        tip(oCamChip[0], "Дополнительная камера (RTSP/телефон): второй вид и звук; агент смотрит в обе.");
        oCamChip[1] = pill("", T.accent, v -> rememberBed());
        tip(oCamChip[1], "Снимок пустого стола: по нему приложение понимает, что деталь сняли, и запускает очередь.");
        oCamChip[2] = pill("⛶ Во весь экран: зум, запись, перемотка, слоумо", T.accent, v -> openCam());
        oCamChip[3] = pill("", T.accent, v -> { prefs.edit().putBoolean("camAuto", !prefs.getBoolean("camAuto", true)).apply(); renderCamAuto(); renderOne(null); });
        tip(oCamChip[3], "Включать камеру сразу при открытии приложения или только по нажатию.");
        oTorchChip = pill("🔦 Фонарик моста", T.accent, v -> {
            if (!PhoneBridge.on(this)) { phoneBridgeSettings(); return; }
            boolean to = brSt == null || !brSt.optBoolean("torch", false);
            brNet.execute(() -> { try { boolean r = PhoneBridge.torch(this, to); ui.post(() -> { try { if (brSt != null) brSt.put("torch", r); } catch (Exception ignored) { } renderOne(null); }); }
                catch (Exception e) { ui.post(() -> toast("Мост не ответил: " + e.getMessage())); } });
        });
        tip(oTorchChip, "Фонарик телефона-моста: подсветить стол камере и ИИ. В темноте ИИ включает его сам на время снимка.");
        oTorchChip.setTextSize(11.5f);
        LinearLayout.LayoutParams tcp = new LinearLayout.LayoutParams(-2, -2);
        tcp.setMargins(0, px(4), 0, 0);
        col.addView(oTorchChip, tcp);
        for (TextView c : oCamChip) {
            c.setTextSize(11.5f);
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-2, -2);
            cp.setMargins(0, px(4), 0, 0);
            col.addView(c, cp);
        }
        android.widget.FrameLayout.LayoutParams a = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.START | Gravity.BOTTOM);
        a.setMargins(px(8), 0, 0, px(8));
        if (oneVar != 3) camFrame.addView(col, a);               // в «голограмме» эти кнопки — под кадром, без повторов
        oCamSw = new android.widget.Switch(this);
        oCamSw.setChecked(true);
        oCamSw.setOnCheckedChangeListener((v, on) -> { if (on == camOn) return; if (on) { camWanted = true; startCam(); } else { camWanted = false; stopCam(); } });
        tip(oCamSw, "Камера вкл/выкл (выключенная не тратит трафик и батарею).");
        android.widget.FrameLayout.LayoutParams b = new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.BOTTOM);
        b.setMargins(0, 0, px(8), px(8));
        camFrame.addView(oCamSw, b);
    }

    private void camMenu(View v) {
        if (oneVar == 3) {
            boolean au = prefs.getBoolean("camAuto", true), sh = prefs.getBoolean("sharp", true), br = PhoneBridge.on(this);
            Object[] a = {"📹 Доп. камера: " + (Cam2.url(this).isEmpty() ? "нет" : "подключена"), (Runnable) this::cam2Settings,
                    "📸 Пустой стол: " + (prefs.getString("bedRef", "").isEmpty() ? "сделать снимок" : "снимок есть — обновить"), (Runnable) this::rememberBed,
                    "📷 Включать камеру: " + (au ? "сама" : "по нажатию"), (Runnable) () -> { prefs.edit().putBoolean("camAuto", !au).apply(); renderCamAuto(); },
                    "✨ Резкость картинки: " + (sh ? "вкл" : "выкл"), (Runnable) () -> { prefs.edit().putBoolean("sharp", !sh).apply(); applySharp(); },
                    "🔦 Фонарик моста: " + (brSt != null && brSt.optBoolean("torch") ? "вкл" : "выкл"), (Runnable) () -> oTorchChip.performClick()};
            menu(v, "Камера и стол", br ? a : java.util.Arrays.copyOf(a, 8));
            return;
        }
        boolean auto = prefs.getBoolean("camAuto", true), sharp = prefs.getBoolean("sharp", true);
        menu(v, "Камера и стол",
                "📹 Доп. камера: " + (Cam2.url(this).isEmpty() ? "нет" : "подключена"), (Runnable) this::cam2Settings,
                "📸 Пустой стол: " + (prefs.getString("bedRef", "").isEmpty() ? "сделать снимок" : "снимок сохранён — обновить"), (Runnable) this::rememberBed,
                "📷 Камера при запуске: " + (auto ? "сама" : "по нажатию"), (Runnable) () -> { prefs.edit().putBoolean("camAuto", !auto).apply(); renderCamAuto(); },
                "✨ Резкость картинки: " + (sharp ? "вкл" : "выкл"), (Runnable) () -> { prefs.edit().putBoolean("sharp", !sharp).apply(); applySharp(); },
                camOn ? "⏹ Выключить камеру" : "▶ Включить камеру", (Runnable) () -> { if (camOn) { camWanted = false; stopCam(); } else { camWanted = true; startCam(); } });
    }

    private void matMenu(View v) {
        Object[] a = new Object[(Materials.NAMES.length + 1) * 2];
        for (int k = 0; k < Materials.NAMES.length; k++) {
            final int mk = k;
            a[k * 2] = "🔥 " + Materials.NAMES[k] + " — сопло " + Materials.NOZZLE[k] + "°, стол " + Materials.BED[k] + "°";
            a[k * 2 + 1] = (Runnable) () -> preheat(mk);
        }
        a[a.length - 2] = "❄ Остудить всё";
        a[a.length - 1] = (Runnable) () -> send(c -> c.temperature(new int[]{0, 0, 0, 0}, 0, 0), "Нагрев выключен");
        menu(v, "Подогрев под пластик", a);
    }

    private void fileMenu(View v) {
        menu(v, "Печать",
                "📂 Файл с телефона", (Runnable) this::pick,
                "🖨 На принтере — запустить снова", (Runnable) this::storedFiles,
                "🗂 Каталог моделей", (Runnable) () -> startActivityForResult(katalog(), CATALOG),
                "🎨 Художественная печать", (Runnable) this::artOpen);
    }

    private static final int ART = 21;

    /** Плетение, бисер, капли, узоры — отдельный экран с живым предпросмотром и автонастройкой под размер. */
    private void artOpen() {
        String[] mats = new String[4], cols = new String[4];
        boolean[] has = new boolean[4];
        for (int i = 0; i < 4; i++) { mats[i] = prefs.getString("slotMat" + i, ""); cols[i] = prefs.getString("slotOv" + i, ""); }
        for (Slot s0 : slots(last)) if (s0.id >= 1 && s0.id <= 4) {
            int e = s0.id - 1;
            has[e] = s0.has;
            if (!s0.material.isEmpty()) mats[e] = Materials.NAMES[Materials.index(s0.material)];
            if (s0.color.startsWith("#")) cols[e] = s0.color.length() > 7 ? s0.color.substring(0, 7) : s0.color;
        }
        if (last == null) for (int i = 0; i < 4; i++) has[i] = !cols[i].isEmpty();
        startActivityForResult(new Intent(this, ArtActivity.class).putExtra(ArtActivity.EXTRA_MATS, mats).putExtra(ArtActivity.EXTRA_COLS, cols)
                .putExtra(ArtActivity.EXTRA_HAS, has), ART);
    }

    /** «Плетёная» печать: форма, размер, слот, петля → G-code сразу (без нарезки) → обычное окно печати. */
    private void wovenDialog() {
        Woven.Params p = new Woven.Params();
        p.shape = prefs.getInt("wvShape", 0); p.height = prefs.getInt("wvH", 110); p.diameter = prefs.getInt("wvD", 90);
        p.slot = prefs.getInt("wvSlot", 0);
        final int[] loop = {prefs.getInt("wvLoop", 1)};
        p.mode = prefs.getInt("wvMode", 0);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(18), px(8), px(18), px(8));
        TextView info = text("", 13, T.dim, false);
        java.util.function.Function<String[], android.widget.GridLayout> grid = names -> { android.widget.GridLayout g = new android.widget.GridLayout(this); g.setColumnCount(Math.min(3, names.length)); return g; };
        l.addView(text("Техника", 14, T.fg, true));
        android.widget.GridLayout gm = new android.widget.GridLayout(this); gm.setColumnCount(2);
        Button[] bm = new Button[Woven.MODES.length];
        for (int i = 0; i < bm.length; i++) { final int k = i; bm[i] = new Button(this); bm[i].setText(Woven.MODES[i]); bm[i].setAllCaps(false); bm[i].setTextSize(12);
            bm[i].setOnClickListener(v -> { p.mode = k; for (int j = 0; j < bm.length; j++) bm[j].setAlpha(j == k ? 1f : 0.45f); }); gm.addView(bm[i]); }
        for (int j = 0; j < bm.length; j++) bm[j].setAlpha(j == p.mode ? 1f : 0.45f);
        l.addView(gm);
        l.addView(text("Форма", 14, T.fg, true));
        android.widget.GridLayout gs = grid.apply(Woven.SHAPES);
        Button[] bs = new Button[Woven.SHAPES.length];
        Button[] bl = new Button[3];
        Button[] bt = new Button[4];
        List<Slot> sl = slots(last);
        Runnable upd = () -> {
            for (int i = 0; i < bs.length; i++) bs[i].setAlpha(i == p.shape ? 1f : 0.45f);
            for (int i = 0; i < 3; i++) bl[i].setAlpha(i == loop[0] ? 1f : 0.45f);
            for (int i = 0; i < 4; i++) bt[i].setAlpha(i == p.slot ? 1f : 0.45f);
        };
        for (int i = 0; i < bs.length; i++) { final int k = i; bs[i] = new Button(this); bs[i].setText(Woven.SHAPES[i]); bs[i].setAllCaps(false); bs[i].setTextSize(12);
            bs[i].setOnClickListener(v -> { p.shape = k; upd.run(); }); gs.addView(bs[i]); }
        l.addView(gs);
        l.addView(text("Высота и диаметр, мм", 14, T.fg, true));
        android.widget.EditText eh = new android.widget.EditText(this), ed = new android.widget.EditText(this);
        eh.setInputType(android.text.InputType.TYPE_CLASS_NUMBER); ed.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        eh.setText(String.valueOf((int) p.height)); ed.setText(String.valueOf((int) p.diameter));
        eh.setHint("высота"); ed.setHint("диаметр");
        l.addView(row(eh, ed));
        android.widget.EditText emax = new android.widget.EditText(this);
        emax.setInputType(android.text.InputType.TYPE_CLASS_NUMBER); emax.setText(String.valueOf(prefs.getInt("wvMax", 12)));
        l.addView(text("Не дольше, часов (уменьшит размер, если не влезает; 0 — без ограничения)", 13, T.fg, true));
        l.addView(emax);
        l.addView(text("Петля (для плетения)", 14, T.fg, true));
        android.widget.GridLayout gl = grid.apply(new String[3]);
        String[] ln = {"мелкая", "средняя", "крупная"};
        for (int i = 0; i < 3; i++) { final int k = i; bl[i] = new Button(this); bl[i].setText(ln[i]); bl[i].setAllCaps(false); bl[i].setTextSize(12);
            bl[i].setOnClickListener(v -> { loop[0] = k; upd.run(); }); gl.addView(bl[i]); }
        l.addView(gl);
        l.addView(text("Слот с пластиком (для узора — фон; остальные заправленные слоты дадут узор)", 14, T.fg, true));
        android.widget.GridLayout gt = new android.widget.GridLayout(this); gt.setColumnCount(4);
        for (int i = 0; i < 4; i++) {
            final int k = i; String m = "", c = "";
            for (Slot s0 : sl) if (s0.id == i + 1 && s0.has) { m = s0.material; c = s0.color; }
            bt[i] = new Button(this); bt[i].setText((i + 1) + (m.isEmpty() ? "" : "\n" + m)); bt[i].setAllCaps(false); bt[i].setTextSize(12);
            try { if (!c.isEmpty()) { int col = android.graphics.Color.parseColor(c); bt[i].setBackgroundColor(col); bt[i].setTextColor(((col >> 16) & 0xFF) + ((col >> 8) & 0xFF) > 300 ? 0xFF202124 : 0xFFFFFFFF); } } catch (Exception ignored) { }
            bt[i].setOnClickListener(v -> { p.slot = k; upd.run(); }); gt.addView(bt[i]);
        }
        l.addView(gt);
        info.setText("🧶 Плетение: стенка — одна нить, которая идёт волной; соседние витки перекрещиваются и держат друг друга. Печать медленная, без опор и без нарезки. Лучше всего — PETG или PLA одного цвета.\n🔮 Бисер: сопло ставит капли рядами со сдвигом, как бисер.\n💧 Капли столбиками: капли стопками с просветами, снизу и сверху — сплошные кольца.\n🌸 Бисер узором: рамки и ромбы из всех заправленных слотов, головка меняется по рядам.\n🌈 Тканьё: красный (слот-фон) поясами и цветные диагонали из остальных слотов — как плетёная ваза.");
        info.setPadding(0, px(10), 0, 0);
        android.widget.CheckBox cal = new android.widget.CheckBox(this);
        cal.setText("Тест-калибровка: 4 пояса снизу вверх — капля/петля ×0.8, ×0.95, ×1.1, ×1.25");
        l.addView(cal);
        l.addView(info);
        upd.run();
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🧶 Плетёная ваза").setView(sv)
                .setPositiveButton("Создать", (d, w) -> {
                    try { p.height = Math.max(30, Math.min(220, Integer.parseInt(eh.getText().toString().trim()))); } catch (Exception ignored) { }
                    try { p.diameter = Math.max(30, Math.min(200, Integer.parseInt(ed.getText().toString().trim()))); } catch (Exception ignored) { }
                    p.calib = cal.isChecked();
                    int mx; try { mx = Integer.parseInt(emax.getText().toString().trim()); } catch (Exception e) { mx = 12; }
                    final int maxH = mx;
                    prefs.edit().putInt("wvMax", mx).apply();
                    p.amp = new double[]{1.8, 2.4, 3.2}[loop[0]]; p.cell = new double[]{6.0, 8.0, 11.0}[loop[0]];
                    java.util.List<Integer> used = new java.util.ArrayList<>();
                    used.add(p.slot);
                    for (Slot s0 : sl) if (s0.has && s0.id >= 1 && s0.id <= 4) {
                        int e = s0.id - 1;
                        if (!s0.material.isEmpty()) p.mats[e] = Materials.NAMES[Materials.index(s0.material)];
                        if (s0.color.startsWith("#")) p.cols[e] = s0.color.length() > 7 ? s0.color.substring(0, 7) : s0.color;
                        if (e != p.slot) used.add(e);
                    }
                    p.mat = p.mats[p.slot]; p.color = p.cols[p.slot];
                    p.slots = new int[used.size()];
                    for (int k = 0; k < p.slots.length; k++) p.slots[k] = used.get(k);
                    if (p.mode >= 3 && p.slots.length < 2) { toast("Для узора нужны хотя бы 2 заправленных слота"); return; }
                    prefs.edit().putInt("wvShape", p.shape).putInt("wvH", (int) p.height).putInt("wvD", (int) p.diameter).putInt("wvSlot", p.slot).putInt("wvLoop", loop[0]).putInt("wvMode", p.mode).apply();
                    toast("Строю плетение…");
                    work.execute(() -> {
                        try {
                            JSONObject pack;
                            try (InputStream in = getAssets().open("slicer/pack.json")) {
                                java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream(); byte[] b = new byte[65536]; int n;
                                while ((n = in.read(b)) > 0) bo.write(b, 0, n);
                                pack = new JSONObject(bo.toString("UTF-8"));
                            }
                            String name = (p.mode < 5 ? new String[]{"woven_", "biser_", "kapli_", "uzor_", "tkanyo_"}[p.mode] : "art" + p.mode + "_") + Woven.SHAPES[p.shape].split(" ")[0] + "_" + (int) p.height + ".gcode";
                            File f = new File(getCacheDir(), SliceInfo.safeName(name));
                            Woven.Result r = Woven.makeFit(pack, p, f, maxH);
                            ui.post(() -> {
                                if (!r.warn.isEmpty()) toast(r.warn);
                                else if (r.beads > 0) toast("Капель: " + r.beads + (r.changes > 0 ? ", смен головки: " + r.changes : ""));
                                printDialog(f, f.getName(), SliceInfo.read(f, f.getName()), null);
                            });
                        } catch (Throwable e) { ui.post(() -> toast("Не получилось: " + e.getMessage())); }
                    });
                })
                .setNegativeButton("Отмена", null).show();
    }

    private void plansMenu(View v) {
        List<JSONObject> l = Plans.list(this);
        Object[] a = new Object[2 + l.size() * 2];
        a[0] = "⏰ Запланировать печать"; a[1] = (Runnable) this::planSource;
        for (int i = 0; i < l.size(); i++) {
            JSONObject p = l.get(i);
            a[2 + i * 2] = String.format(Locale.ROOT, "✕ %td.%<tm %<tH:%<tM — ", p.optLong("at")) + p.optString("name") + " (отменить)";
            a[3 + i * 2] = (Runnable) () -> { Plans.remove(this, p.optString("id")); renderPlans(); };
        }
        menu(v, l.isEmpty() ? "Планов нет. План выполняет устройство, которое в это время дома в одной сети с принтером." : "Запланировано: " + l.size(), a);
    }

    private void settingsMenu(View v) {
        if (oneVar == 3) { settingsHolo(v); return; }
        boolean v2 = oneVar != 1;
        menu(v, "Настройки",
                "🔌 Принтер: " + prefs.getString("ip", Defaults.IP), (Runnable) this::settings,
                "🎨 Подсветка: " + Theme.ACCENTS[Math.max(0, Math.min(Theme.ACCENTS.length - 1, prefs.getInt("neonAccent", 2)))], (Runnable) this::pickTheme,
                "🌍 Telegram", (Runnable) this::bridgeSettings,
                "💻 Ноутбук-мост", (Runnable) this::deskSettings,
                "📱 Телефон-мост" + (PhoneBridge.on(this) ? ": подключён" : ""), (Runnable) this::phoneBridgeSettings,
                "🤖 ИИ-слежение и ключ", (Runnable) this::aiSettings,
                "🧠 ИИ-агент", (Runnable) this::agentSettings,
                "📹 Доп. камера", (Runnable) this::cam2Settings,
                "♻ Копилка: " + Kopilka.summary(this), (Runnable) () -> Kopilka.settings(this),
                "ℹ Сведения о принтере", (Runnable) () -> new AlertDialog.Builder(this).setTitle("Сведения").setMessage(tvTemps.getText() + "\n\n" + tvFile.getText()).setPositiveButton("OK", null).show(),
                "🖼 Вид главной: " + (v2 ? "пробирки → карточки" : "карточки → пробирки"), (Runnable) () -> { prefs.edit().putInt("homeVar", v2 ? 1 : 2).apply(); stopCam(); recreate(); },
                "✨ Включить 3D-голограмму", (Runnable) () -> { prefs.edit().putBoolean("homeHolo", true).apply(); stopCam(); recreate(); });
    }

    // ================================================================== «голограмма»: 3D-сцена на весь экран, разделы снизу
    private HoloView holo; private HoloHud holoHud; private LinearLayout heatCard, holoActs; private HoloDeck deck; private TextView oPlast, holoNote;
    private String holoKey = ""; private volatile boolean holoLoading;

    private boolean holoOn() { return prefs.getBoolean("homeHolo", true); }

    private static void unhook(View v) { if (v != null && v.getParent() instanceof android.view.ViewGroup) ((android.view.ViewGroup) v.getParent()).removeView(v); }

    private View buildHolo(LinearLayout camCard, LinearLayout hero, LinearLayout heat, LinearLayout auto) {
        android.widget.FrameLayout root = new android.widget.FrameLayout(this);
        holoKey = ""; holoLoading = false;
        holo = new HoloView(this, T.accent, T.accent2);
        holo.calm = prefs.getBoolean("holoCalm", false);
        holo.onFail = () -> {                                     // телефон не потянул 3D — прежний экран, без падения
            prefs.edit().putBoolean("homeHolo", false).apply(); toast("3D на этом телефоне не запустилось — включён прежний вид."); stopCam(); recreate(); };
        root.addView(holo, new android.widget.FrameLayout.LayoutParams(-1, -1));
        holoHud = new HoloHud(this, holo, FG, DIM, T.accent);
        holoHud.tap = (k, r) -> { if (k < 4) deck.open(wNz[k], r); else if (k == HoloHud.BED || k == HoloHud.AIR) deck.open(wHeat, r); else if (k == HoloHud.PART) deck.open(wPart, r); else inspect(k == HoloHud.TWICE); };
        root.addView(holoHud, new android.widget.FrameLayout.LayoutParams(-1, -1));

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        // шапка: имя и состояние, шестерёнка
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL); head.setPadding(px(6), px(4), px(8), 0);
        LinearLayout hl = new LinearLayout(this); hl.setOrientation(LinearLayout.VERTICAL);
        TextView title = text("CREATOR 5 PRO", 17, T.accent, true);
        title.setLetterSpacing(0.14f); title.setShadowLayer(px(10), 0, 0, NeonViews.alpha(T.accent, 0.8f)); title.setSingleLine(true); title.setPadding(px(10), px(6), px(10), px(2));
        hl.addView(title);
        LinearLayout sr = new LinearLayout(this); sr.setGravity(Gravity.CENTER_VERTICAL); sr.setPadding(px(10), 0, 0, 0);
        unhook(oDot); unhook(oSub);
        oDot = text("●", 11, OK, true); sr.addView(oDot);
        oSub.setPadding(px(6), 0, 0, 0); oSub.setSingleLine(true); oSub.setEllipsize(android.text.TextUtils.TruncateAt.END); sr.addView(oSub);
        hl.addView(sr);
        head.addView(hl, new LinearLayout.LayoutParams(0, -2, 1));
        android.widget.ImageView gear = new android.widget.ImageView(this);
        gear.setImageDrawable(new NeonViews.Ico("gear", T.accent)); gear.setPadding(px(11), px(11), px(11), px(11));
        gear.setContentDescription("Настройки"); gear.setOnClickListener(this::settingsMenu);
        head.addView(gear, new LinearLayout.LayoutParams(px(48), px(48)));
        col.addView(head);

        // содержимое виджетов: у каждой функции одно место
        for (View v : new View[]{oFile, oBar, oInfoL, liveBox, bLive}) unhook(v);
        for (int i = hero.getChildCount() - 1; i >= 0; i--) if (hero.getChildAt(i) instanceof Button) hero.removeViewAt(i);   // «файлы на принтере» — в разделе «Файлы»
        unhook(liveInfo); oFile.setPadding(0, 0, 0, px(4)); hero.addView(oFile, 0);
        oInfoL.setGravity(Gravity.CENTER); hero.addView(oInfoL, 1); unhook(oPlast);
        LinearLayout files = ocard();
        String[] fn = {"Нарезка", "Файл с телефона", "На принтере", "Каталог моделей", "Художественная", "План печати"}, fs = {"STL, 3MF, GLB", "готовый G-code", "запустить снова", "выбрать модель", "вязка, бисер, чешуя", ""},
                fi = {"scissors", "folder", "printer", "grid", "spark", "calendar"};
        View.OnClickListener[] fa = {v -> openSlicer(null, null), v -> pick(), v -> storedFiles(), v -> startActivityForResult(katalog(), CATALOG), v -> artOpen(), this::plansMenu};
        LinearLayout[] ft = new LinearLayout[6];
        for (int i = 0; i < 6; i++) { ft[i] = feat(fi[i], fn[i], fa[i]); featState(ft[i], true, fs[i]); }
        holoPlan = ft[5];
        files.addView(hrow(8, ft[4], ft[0])); files.addView(hrow(8, ft[1], ft[2])); files.addView(hrow(8, ft[3], ft[5]));
        for (View v : new View[]{hero, heat, auto, files}) { unhook(v); v.setBackground(null); v.setPadding(px(14), px(4), px(14), px(14)); }

        // подписи — на самой сцене; подробности вырастают из нажатой подписи. Внизу — только то, чего на сцене нет
        deck = new HoloDeck(this, T, holo.calm); HoloDeck.Mini no = (c, r, d, t) -> { };
        wPart = deck.add("Печать", "sliders", hero, no); wHeat = deck.add("Стол, воздух, обдув", "flame", heat, no);
        for (int i = 0; i < 4; i++) {
            final int k = i;
            LinearLayout b = new LinearLayout(this); b.setOrientation(LinearLayout.VERTICAL); b.setPadding(px(14), px(4), px(14), px(14));
            nzFull[i] = text("", 14.5f, FG, false); nzFull[i].setLineSpacing(px(4), 1f); b.addView(nzFull[i]);
            LinearLayout br = new LinearLayout(this); br.setPadding(0, px(12), 0, 0);
            br.addView(oBtn("Температура", "flame", T.accent, v -> editTemp(k)), new LinearLayout.LayoutParams(0, px(46), 1));
            LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(0, px(46), 1); bl.setMargins(px(8), 0, 0, 0); br.addView(oBtn("Пластик, катушка", "palette", T.accent, v -> slotMenu(k)), bl); b.addView(br);
            wNz[i] = deck.add("Сопло " + (i + 1), "target", b, no);
        }
        HoloDeck.W wa = deck.add("Помощь", "robot", auto, (c, r, d, t) -> {
            boolean[] on = {hSmart, prefs.getBoolean("agentOn", false), prefs.getBoolean("watch", true), prefs.getBoolean("lapse2", true)}; String[] n = {"Умный", "Агент", "Слежение", "Видео"};
            float cw = r.width() / 2, rh = r.height() / 2;
            for (int i = 0; i < 4; i++) { float x = r.left + (i & 1) * cw, y = r.top + (i >> 1) * rh + rh / 2; d.pp.setStyle(android.graphics.Paint.Style.FILL); d.pp.setColor(on[i] ? NeonViews.alpha(OK, 0.65f + 0.35f * (float) Math.sin(t * 2.5 + i)) : 0x40FFFFFF); c.drawCircle(x + 3 * dp, y, 3 * dp, d.pp);
                d.line(c, n[i], x + 10 * dp, y + 4 * dp, cw - 14 * dp, 12, on[i] ? FG : DIM, false); }
        });
        HoloDeck.W wf = deck.add("Новая печать", "folder", files, (c, r, d, t) -> {
            String[] ic = {"spark", "scissors", "grid", "calendar"}; float cw = r.width() / 4, s = Math.min(cw * 0.72f, 21 * dp);
            for (int i = 0; i < 4; i++) { float k = 1 + 0.07f * (float) Math.sin(t * 2.2 - i * 0.8), cx = r.left + cw * (i + 0.5f), cy = r.centerY(); hIco[i] = hIco[i] == null ? new NeonViews.Ico(ic[i], T.accent) : hIco[i]; int q = Math.round(s * k / 2); hIco[i].setBounds((int) cx - q, (int) cy - q, (int) cx + q, (int) cy + q); hIco[i].draw(c); }
        });
        // камеры: живые окна в ряд, видео не прерывается, когда окно вырастает
        cam2Http = null; cams = new HoloCams(this, T.accent, holo.calm); LinearLayout cs = new LinearLayout(this); cs.setPadding(px(8), px(6), px(8), 0);
        java.util.List<android.widget.FrameLayout> cf = new java.util.ArrayList<>(); for (int i = 0; i < camHolder.getChildCount(); i++) cf.add((android.widget.FrameLayout) camHolder.getChildAt(i));
        boolean add = cf.size() < 2; int cn = add ? 2 : cf.size(), ch = Math.round((getResources().getDisplayMetrics().widthPixels - px(16) - px(8) * (cn - 1)) / (float) cn * 9 / 16);
        for (int i = 0; i < cn; i++) {
            View slot = new View(this); LinearLayout.LayoutParams q = new LinearLayout.LayoutParams(0, ch, 1); q.setMargins(i == 0 ? 0 : px(8), 0, 0, 0); cs.addView(slot, q);
            if (i >= cf.size()) { TextView pl = text("＋ вторая камера", 13, DIM, false); pl.setGravity(Gravity.CENTER); android.widget.FrameLayout e = new android.widget.FrameLayout(this); e.addView(pl, new android.widget.FrameLayout.LayoutParams(-1, -1)); HoloCams.Tile tl = cams.add("Не подключена", e, 1, slot, null); tl.setOnClickListener(v -> cam2Settings()); break; }
            boolean br = i == 1 && bridgeView != null, main = i == 0; LinearLayout bar = new LinearLayout(this); bar.setPadding(px(6), px(6), px(6), px(6)); bar.setBackground(shape(0xE6060D18, 14));
            if (main || br) bar.addView(oBtn("Во весь экран, запись", "full", T.accent, v -> { if (main) openCam(); else bridgeFull(); }), new LinearLayout.LayoutParams(0, px(46), 1.5f));
            LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(0, px(46), 1); mp.setMargins(main || br ? px(8) : 0, 0, 0, 0); bar.addView(oBtn("Настройка", "gear", T.accent, this::camMenu), mp);
            android.widget.FrameLayout f = cf.get(i); unhook(f); if (main && f.getChildCount() > 4) f.removeViews(4, f.getChildCount() - 4);      // то же самое есть в «Настройка»
            if (!main && !br) f.setOnClickListener(null);
            if (!main && !br && Cam2.url(this).startsWith("http")) { cam2View = null; f = cam2Http = new BridgeCamView(this); cam2Http.label.setVisibility(View.GONE); cam2Http.img.setScaleType(ImageView.ScaleType.CENTER_CROP); }      // сетевая камера с картинкой по http — тоже живьём
            cams.add(main ? "Принтер" : br ? "Телефон-мост" : "Вторая камера", f, f == cam2Http ? 9 : br ? 1 : 2, slot, bar);
        }
        cams.onChange = () -> deck.close(); deck.onChange = () -> { if (deck.opened != null) cams.close(); };
        col.addView(cs); cam2Play();
        View gap = new View(this); col.addView(gap, new LinearLayout.LayoutParams(-1, 0, 1));       // здесь видна сцена

        // сообщения и действия — всегда на виду, только когда нужны
        LinearLayout low = new LinearLayout(this); low.setOrientation(LinearLayout.VERTICAL);
        low.setPadding(px(12), 0, px(12), 0);
        holoNote = text("", 13.5f, FG, false); holoNote.setGravity(Gravity.CENTER); holoNote.setPadding(px(8), px(4), px(8), px(6)); low.addView(holoNote);
        for (View v : new View[]{oErr, oQueue, oSuper}) unhook(v);
        low.addView(oErr); low.addView(oQueue);
        LinearLayout.LayoutParams sup = new LinearLayout.LayoutParams(-1, -2); sup.setMargins(0, px(4), 0, px(6)); low.addView(oSuper, sup);
        unhook(oPause); unhook(oStop);
        holoActs = new LinearLayout(this);
        holoActs.addView(oPause, new LinearLayout.LayoutParams(0, px(44), 2));
        LinearLayout.LayoutParams stp = new LinearLayout.LayoutParams(0, px(44), 1); stp.setMargins(px(8), 0, 0, 0); holoActs.addView(oStop, stp);

        col.setClipChildren(false); col.addView(low);
        LinearLayout r2 = deck.row(68, wa, wf); r2.setPadding(px(10), px(4), px(10), px(8)); col.addView(r2);
        holoActs.setPadding(px(8), px(6), px(8), 0); col.addView(holoActs, 1);      // управление печатью — сверху, под шапкой
        oErr.setMaxLines(2); oErr.setEllipsize(android.text.TextUtils.TruncateAt.END); oErr.setOnClickListener(v -> new AlertDialog.Builder(this).setMessage(oErr.getText()).setPositiveButton("ОК", null).show());
        root.addView(col, new android.widget.FrameLayout.LayoutParams(-1, -1)); holoCol = col;
        root.addView(cams, new android.widget.FrameLayout.LayoutParams(-1, -1));
        root.addView(deck, new android.widget.FrameLayout.LayoutParams(-1, -1));
        // сцена на весь экран, принтер — между верхними и нижними виджетами
        android.view.View.OnLayoutChangeListener ol = (v, l, t, r, b, x0, x1, x2, x3) -> {
            float h = holo.getHeight(); if (h <= 0) return;
deck.safeTop = cams.safeTop = cs.getTop() + px(6); cams.post(cams::place); holoHud.labTop = cs.getBottom() + px(8); holoHud.bottom = low.getTop(); holo.stageTop = (holoHud.labTop + px(46)) / h; holo.stageBottom = Math.max(holo.stageTop + 0.15f, (low.getTop() - px(72)) / h); holoHud.invalidate();
        };
        col.addOnLayoutChangeListener(ol); low.addOnLayoutChangeListener(ol);
        return root;
    }
    private final HoloDeck.W[] wNz = new HoloDeck.W[4]; private final TextView[] nzFull = new TextView[4];
    private LinearLayout holoPlan; private boolean hSmart; private final NeonViews.Ico[] hIco = new NeonViews.Ico[4];

    private HoloDeck.W wPart, wHeat; private HoloCams cams; private View holoCol; private long cam2At; private BridgeCamView cam2Http;
    @Override public void onBackPressed() { if (oneVar == 3 && deck != null) { if (deck.close() || cams.close()) return; if (holo.full) { inspect(false); return; } } super.onBackPressed(); }

    /** Та же деталь — на весь экран и обратно: виджеты гаснут, сцена вырастает. */
    private void inspect(boolean on) {
        if (holo.full == on) return; deck.close(); cams.close(); holo.inspect(on);
        for (View v : new View[]{holoCol, cams}) { v.animate().cancel(); v.setVisibility(View.VISIBLE); v.animate().alpha(on ? 0 : 1).setDuration(260).withEndAction(on ? () -> v.setVisibility(View.INVISIBLE) : () -> { }).start(); }
    }

    /** Вторая камера показывает сама, а если связь пропала — подключается снова. */
    private void cam2Play() {
        CameraHub.second = Cam2.url(this);
        if (cam2Http != null && resumed && !cam2Http.playing()) cam2Http.play(Cam2.url(this));
        if (holo == null || !resumed || cam2View == null || cam2View.playing()) return; String u = Cam2.url(this); long t = android.os.SystemClock.uptimeMillis();
        if (u.isEmpty() || u.startsWith("http") || cam2At > 0 && t - cam2At < 8000) return; cam2At = t; cam2View.play(u);
    }

    /** Данные принтера → сцена и подписи. */
    private void renderHolo(JSONObject d, boolean printing, boolean paused, boolean bad, double p, String l1, List<Slot> sl, int act) {
        HoloView.State s = holo.st;
        boolean has = d != null, going = printing && sane(d) && (d.optDouble("printDuration", 0) > 0 || paused);
        s.printing = printing; s.paused = paused; s.bad = bad; s.lost = !has || stale(); s.heating = printing && !going; s.progress = (float) p;
        s.bedHeat = has && d.optDouble("platTargetTemp", 0) > 0 ? (float) Math.min(1, d.optDouble("platTemp", 0) / d.optDouble("platTargetTemp")) : 0;
        JSONArray nt = has ? d.optJSONArray("nozzleTemps") : null, ntt = has ? d.optJSONArray("nozzleTargetTemps") : null;
        double[] tc = new double[4], tt = new double[4]; for (int i = 0; i < 4; i++) { tc[i] = nt == null ? 0 : nt.optDouble(i, 0); tt[i] = ntt == null ? 0 : ntt.optDouble(i, 0); }
        s.cur = tc; s.tg = tt; LivePrint lp = LivePrint.inl; File pf = has ? liveFile(d) : null;
        s.known = pf != null && lp != null && pf.getPath().equals(LivePrint.inlPath) && holoKey.startsWith(LivePrint.inlKey) && !holoKey.isEmpty();
        s.zGuess = has ? d.optInt("printLayer") * 0.2f : 0;
        HeadNow hn = going ? HeadNow.of(tc, tt, s.known && lp.live ? lp.target() : -1, s.known ? lp.tool : null, s.known ? lp.lay : null, s.known ? lp.slotNo : null) : null;
        int now = hn == null ? -1 : hn.slot;
        for (int i = 0; i < 4; i++) {
            int id = i + 1; Slot x0 = null; for (Slot x : sl) if (x.id == id) x0 = x;
            boolean hs = x0 != null && x0.has; int col = hs ? color(x0.color, 0xFF888888) : 0xFF556070;
            int cur = nt == null ? 0 : (int) Math.round(nt.optDouble(i, 0)), tg = ntt == null ? 0 : (int) Math.round(ntt.optDouble(i, 0));
            ToolTimeline.Info ti = has ? toolInfo(d, id) : null;
            double[] gr = hs ? filamentGrams(d, id, x0.material) : null;
            float g0 = prefs.getFloat("spoolG_" + id, -1), full = prefs.getFloat("spoolFull_" + id, 1000), left = g0 < 0 ? -1 : (float) Math.max(0, g0 - (printing && gr != null ? gr[0] : 0));
            s.col[i] = col; s.has[i] = hs; s.hot[i] = tg > 0; s.level[i] = left < 0 ? 0.7f : left / Math.max(1, full);
            String mat = hs ? (x0.material.isEmpty() ? "?" : x0.material) : "пусто";
                        boolean on = i == now, used = ti != null; double nd = gr == null ? 0 : Math.max(0, gr[1] - gr[0]); holoHud.low[i] = left >= 0 && nd > left;
            boolean rd = printing && pf != null && SmartPrint.timeline(this, prefs, d.optString("printFileName", "")) == null; String st = !has ? "" : on ? (paused ? "на паузе" : "печатает") : printing && used && ti.left > 0 && ti.nextMin >= 0 ? "через " + (ti.nextMin < 1 ? "минуту" : ToolTimeline.shortText(ti.nextMin)) : tg > 0 && cur < tg - 5 ? "греется" : tg > 0 ? "держит тепло" : cur > 50 ? "остывает" : printing && used ? nd > 0.5 ? "ждёт очереди" : "своё отпечатало" : rd ? "читаю файл…" : printing ? "не участвует" : "холодное";
            holoHud.nz[i][0] = !has ? "—" : cur + "°" + (tg > 0 ? " → " + tg + "°" : ""); holoHud.nz[i][1] = on && !paused && oDial != null && !oDial.mms.isEmpty() && !"0".equals(oDial.mms) && Character.isDigit(oDial.mms.charAt(0)) ? st + " " + oDial.mms + " мм/с" : st;
            holoHud.sp[i][0] = has ? mat : ""; holoHud.sp[i][1] = !has || !hs || left < 0 ? "" : String.format(Locale.ROOT, "есть %.0f г", left); holoHud.sp[i][2] = holoHud.low[i] ? String.format(Locale.ROOT, "⚠ надо %.0f г", nd) : nd > 0.5 ? String.format(Locale.ROOT, "надо %.0f г", nd) : "";
            holoHud.gram[id & 3] = gr != null && gr[1] > 0.05 ? String.format(Locale.ROOT, "%.0f г", gr[1]) : "";
            StringBuilder f = new StringBuilder(!has ? "Нет связи с принтером" : "Состояние: " + st);
            if (has) {
                f.append("\nТемпература: ").append(cur).append("°").append(tg > 0 ? ", цель " + tg + "°" : ", нагрев выключен");
                f.append("\nПластик: ").append(hs ? mat + " " + LivePrint.colorName(col) : "не заправлен");
                if (gr != null && gr[1] > 0.05) f.append(String.format(Locale.ROOT, "\nВ этой печати: ушло %.0f г, осталось %.0f г из %.0f г", gr[0], nd, gr[1]));
                f.append(left < 0 ? "\nКатушка: остаток не указан" : String.format(Locale.ROOT, "\nКатушка: %.0f г", left)); if (holoHud.low[i]) f.append(" ⚠ до конца печати не хватит");
                if (used) f.append("\nВключений: было ").append(ti.done).append(", ещё ").append(ti.left);
                if (on && s.known && hn != null && hn.seg >= 0) f.append(String.format(Locale.ROOT, "\nМесто по файлу: X %.0f, Y %.0f, высота %.1f мм", lp.seg[hn.seg * 6 + 2], lp.seg[hn.seg * 6 + 3], lp.seg[hn.seg * 6 + 4]));
                else if (on) f.append(pf != null ? "\nМесто: читаю файл печати…" : "\nМесто неизвестно: этого файла нет в телефоне");
            }
            nzFull[i].setText(f);
        }
        s.active = now;
        cam2Play(); holoHud.file = has ? d.optString("printFileName", "") : "";
        holoHud.state = bad ? 0xFFFF4D6D : paused ? 0xFFFFB238 : T.accent;
        holoHud.big = !has ? "" : going ? String.format(Locale.ROOT, "%.0f%%", p * 100) : printing ? "Нагрев" : bad ? "Ошибка" : "Готов";
        holoHud.bigSub = !has ? "" : going ? (paused ? "пауза · " : "") + "слой " + d.optInt("printLayer") + " из " + d.optInt("targetPrintLayer") : printing ? "первый слой скоро" : "";
        int dur = has ? (int) d.optDouble("printDuration", 0) : 0; holoHud.right = holoHud.rightSub = "";
        if (going && p >= 0.02 && dur > 0) {
            int lf = (int) (dur * (1 - p) / p); java.util.Calendar c = java.util.Calendar.getInstance(); c.add(java.util.Calendar.SECOND, lf);
            holoHud.right = "ещё " + SliceInfo.hms(lf); holoHud.rightSub = String.format(Locale.ROOT, "готово в %02d:%02d", c.get(java.util.Calendar.HOUR_OF_DAY), c.get(java.util.Calendar.MINUTE));
        }
        int bt = has ? (int) Math.round(d.optDouble("platTemp", 0)) : 0, btg = has ? (int) Math.round(d.optDouble("platTargetTemp", 0)) : 0;
        int at = has ? (int) Math.round(d.optDouble("chamberTemp", 0)) : 0, atg = has ? (int) Math.round(d.optDouble("chamberTargetTemp", 0)) : 0;
        holoHud.air = has ? "Воздух " + at + "°" + (atg > 0 ? " → " + atg + "°" : "") : "";
        holoHud.bed = has ? "Стол " + bt + "°" + (btg > 0 ? " → " + btg + "°" : "") : "";
        float zn = !going ? 0 : s.known && hn != null && hn.seg >= 0 ? lp.seg[hn.seg * 6 + 4] : s.zGuess;
        holoHud.bedSub = !going ? "" : s.known ? String.format(Locale.ROOT, "опущен на %.1f мм", zn) : pf != null ? "читаю файл…" : "≈ " + Math.round(zn) + " мм по слою";
        holoHud.warn = ""; if (going && s.known && lp.zones != null) for (int[] z : lp.zones) if (lp.lastLayer <= z[1] && lp.lastLayer >= z[0] - 3) { holoHud.warn = "⚠ " + (lp.lastLayer >= z[0] ? "сейчас" : "скоро") + " нити без опоры: слои " + (z[0] + 1) + "–" + (z[1] + 1); break; }
        boolean cutNow = going && !cutLine.isEmpty() && !CopyWatch.brief().isEmpty();
        if (cutNow) holoHud.warn = "⚠ " + CopyWatch.brief() + (stale() ? " · нет связи" : "");      // это важнее, чем «нет связи»
        else if (stale() && !who.isEmpty()) holoHud.warn = "⚠ Нет связи. " + who.split("\n")[0];
        holoNote.setText(going ? "" : l1); holoNote.setVisibility(going || l1.isEmpty() ? View.GONE : View.VISIBLE);
        String pl = printing ? (plasticLine(d) + (CopyWatch.copy() > 0 ? "\n✓ Копия файла на принтере целая" : "")).trim() : ""; oInfoL.setText(pl); oInfoL.setVisibility(pl.isEmpty() ? View.GONE : View.VISIBLE);
        holoActs.setVisibility(printing || paused ? View.VISIBLE : View.GONE);
        int np = Plans.list(this).size(); featState(holoPlan, true, np == 0 ? "на заданное время" : "запланировано: " + np);
    }

    /** Деталь сцены — из того же файла, что и «печать вживую». */
    private void holoModel() {
        LivePrint lp = LivePrint.inl;
        if (holo == null || holoLoading || lp == null || LivePrint.inlKey.isEmpty() || lp.colors == null) return;
        String key = LivePrint.inlKey + java.util.Arrays.toString(lp.colors);
        if (key.equals(holoKey)) return;
        holoLoading = true; final HoloView h = holo; final int[] cols = lp.colors.clone();
        new Thread(() -> {
            try { h.setModel(lp, cols, Runtime.getRuntime().maxMemory() >= 384L << 20 ? 90_000 : 40_000); } catch (Throwable ignored) { }   // не хватило памяти — сцена без детали
            ui.post(() -> { holoKey = key; holoLoading = false; });
        }).start();
    }

    private void settingsHolo(View v) {
        boolean calm = prefs.getBoolean("holoCalm", false);
        menu(v, "Настройки",
                "🔌 Принтер: " + prefs.getString("ip", Defaults.IP), (Runnable) this::settings,
                "✈ Telegram: " + (prefs.getBoolean("bridge", false) || !prefs.getString("tgToken", "").isEmpty() ? "включён" : "выключен"), (Runnable) this::bridgeSettings,
                "📱 Телефон-мост: " + (!PhoneBridge.on(this) ? "нет" : brSt == null ? "нет связи" : "подключён"), (Runnable) this::phoneBridgeSettings,
                "💻 Ноутбук-мост: " + (prefs.getString("deskIp", "").isEmpty() ? "нет" : prefs.getString("deskName", "подключён")), (Runnable) this::deskSettings,
                "🤖 Ключ и камера ИИ", (Runnable) this::aiSettings,
                "♻ Копилка: " + Kopilka.summary(this), (Runnable) () -> Kopilka.settings(this),
                "🎨 Цвет: " + Theme.ACCENTS[Math.max(0, Math.min(Theme.ACCENTS.length - 1, prefs.getInt("neonAccent", 2)))], (Runnable) this::pickTheme,
                "🔋 Анимация: " + (calm ? "спокойная, бережёт батарею" : "полная"), (Runnable) () -> { prefs.edit().putBoolean("holoCalm", !calm).apply(); holo.calm = !calm; deck.calm = !calm; },
                "🖼 Вернуть прежний экран", (Runnable) () -> { prefs.edit().putBoolean("homeHolo", false).apply(); stopCam(); recreate(); },
                "ℹ Сведения о принтере", (Runnable) () -> new AlertDialog.Builder(this).setTitle("Сведения").setMessage("Приложение " + appVersion() + "\n\n" + tvTemps.getText() + "\n\n" + tvFile.getText()).setPositiveButton("OK", null).show());
    }

    private String appVersion() {
        try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception e) { return ""; }
    }

    /** Обновить окно по последнему ответу принтера и настройкам. */
    /** Спидометр: мм/с текущего слоя из файла × скорость %, режим принтера и режим нарезки. */
    private void renderSpeedo(JSONObject d, String fn, int speed, boolean paused) {
        if (oGauge == null) return;
        oSpdRow.setVisibility(View.VISIBLE);
        File lp = new File(getFilesDir(), "lastprint.gcode");
        if (!lp.exists() || !fn.equals(prefs.getString("lastPrintName", ""))) lp = new File(new File(getFilesDir(), "sliced"), fn);
        SpeedMap sm = SpeedMap.cached(lp);
        if (sm == null && lp.exists() && !spdParsing) {
            spdParsing = true;
            final File f = lp;
            work.execute(() -> { SpeedMap.of(f); spdParsing = false; });
        }
        int layer = d.optInt("printLayer", 0);
        double[] L = sm == null ? null : sm.at(layer);
        float v = L == null || L[0] <= 0 ? -1 : (float) (L[0] * speed / 100.0);
        oGauge.set(paused ? 0 : v, speed + "%", !paused && v > 0);
        String mode = prefs.getString("speedMode", "normal");
        int mi = 1;
        for (int i = 0; i < MODES.length; i++) if (MODES[i].equals(mode)) mi = i;
        oSpdMode.setText((paused ? "⏸ Пауза · " : "") + "Принтер: " + MODE_NAMES[mi] + " · " + speed + "%");
        String sr = sm == null ? "" : SpeedMap.modeRu(sm.mode);
        oSpdSlice.setText(sm == null ? (lp.exists() ? "Читаю файл…" : "Файл не из приложения — мм/с неизвестны")
                : "Нарезка: " + (sr.isEmpty() ? "режим не записан в файле" : sr) + (sm.layerH.isEmpty() ? "" : " · слой " + sm.layerH + " мм"));
        oSpdLayer.setText(L == null ? "" : String.format(Locale.ROOT, "Слой %d: пик %.0f мм/с · пластик %.1f мм³/с", layer, L[1] * speed / 100.0, L[2] * speed / 100.0));
        if (oDial != null) {
            oDial.mode = mi; oDial.auto = mi >= 3; oDial.flow = L == null ? 0 : (float) (L[2] * speed / 100.0);
            oDial.set(paused ? 0 : v, speed, !paused && v > 0);
            oDial.lines(L == null ? (paused ? "⏸ пауза" : "") : String.format(Locale.ROOT, "пик %.0f мм/с", L[1] * speed / 100.0),
                    L == null ? "" : String.format(Locale.ROOT, "пластик %.1f мм³/с", L[2] * speed / 100.0),
                    sm == null ? "" : "Нарезка: " + (sr.isEmpty() ? "—" : sr) + (sm.layerH.isEmpty() ? "" : " · слой " + sm.layerH + " мм"));
        }
    }

    private void renderOne(JSONObject dd) {
        if (oSub == null) return;
        JSONObject d = dd != null ? dd : last;
        boolean v2 = oneVar != 1;
        String st = status(d);
        boolean has = d != null, printing = has && busy(d), paused = st.equals("pause") || st.equals("paused");
        boolean bad = st.equals("error") || (has && !d.optString("errorCode", "").isEmpty());
        // шапка
        boolean canPause = has && (paused || st.equals("printing"));
        oPause.setText(paused ? "Продолжить" : "Пауза");
        oPause.setEnabled(canPause); oPause.setAlpha(canPause ? 1f : 0.35f);
        oStop.setEnabled(printing); oStop.setAlpha(printing ? 1f : 0.35f);
        String ip = has ? d.optString("ipAddr", prefs.getString("ip", Defaults.IP)) : prefs.getString("ip", Defaults.IP);
        String fw = has ? d.optString("firmwareVersion", "") : "";
        boolean tgOn = prefs.getBoolean("bridge", false) || !prefs.getString("tgToken", "").isEmpty();
        if (v2) oSub.setText(ip + (fw.isEmpty() ? "" : " • прошивка " + fw) + " • v" + appVersion());
        else oSub.setText(ip + " • Мост: " + (prefs.getString("deskIp", "").isEmpty() ? (tgOn ? "Telegram" : "нет") : prefs.getString("deskName", "ноутбук")) + " ▾");
        int sc = !has || tvErr.getVisibility() == View.VISIBLE ? BAD : bad ? BAD : paused ? WARN : printing ? T.accent : OK;
        oDot.setTextColor(sc);
        if (oChipTg != null) {
            boolean paired = prefs.getLong("tgChat", 0) != 0;
            oChipTg.setText("✈ Telegram: " + (!Defaults.BRIDGE ? "«Мост» дома" : prefs.getBoolean("bridge", false) ? (paired ? "работает" : "ждёт привязки") : tgOn ? "уведомления" : "выкл"));
            if (oChipPhone != null) oChipPhone.setText(!PhoneBridge.on(this) ? "○ Телефон-мост: нет" : (brSt == null ? "○ Телефон-мост: нет связи" : "● Телефон-мост: звук " + brSt.optString("sound", "норма") + " · 🔋" + brSt.optInt("battery") + "%")
                    + (Relay.link != null && Relay.away ? (Relay.link.ready() ? " · 🌍 вне дома, через мост" : " · 🌍 подключаюсь через интернет…") : ""));
            oChipDesk.setText((prefs.getString("deskIp", "").isEmpty() ? "○ " : "● ") + "Ноутбук-мост: " + (prefs.getString("deskIp", "").isEmpty() ? "не подключён" : prefs.getString("deskName", "подключён")));
            oChipTheme.setText("● Подсветка: " + Theme.ACCENTS[Math.max(0, Math.min(Theme.ACCENTS.length - 1, prefs.getInt("neonAccent", 2)))]);
            oChipTheme.setTextColor(T.accent);
        }
        // ход печати
        oErr.setText(tvErr.getText());
        oErr.setVisibility(tvErr.getVisibility());
        Object[] qn = has ? queueNext() : null;
        oQueue.setVisibility(qn != null ? View.VISIBLE : View.GONE);
        if (qn != null) oQueue.setText("В очереди: стол " + ((int) qn[1] + 1) + " из " + qn[0] + (printing ? " — после этой печати" : " — нажмите, чтобы начать"));
        oSuper.setVisibility(hasSuper() && !printing ? View.VISIBLE : View.GONE);
        if (hasSuper()) oSuper.setText(String.format(Locale.ROOT, "▶▶ Супер-старт с %.1f мм", prefs.getFloat("superZ", 0)));
        String file = has ? d.optString("printFileName", "") : "";
        boolean extruding = st.equals("printing") && has && d.optDouble("printDuration", 0) > 0;
        double p = has ? d.optDouble("printProgress", 0) : 0;
        int from = bad ? 0xFFFF3D6E : paused ? 0xFFFFB238 : T.accent, to = bad ? 0xFFFF8A80 : paused ? 0xFFFFE08A : T.accent2;
        String l1 = "", l2 = "";
        if (printing && sane(d) && (extruding || paused)) {
            int dur = (int) d.optDouble("printDuration", 0);
            l1 = v2 ? "Слой " + d.optInt("printLayer") + " из " + d.optInt("targetPrintLayer") : "Слой " + d.optInt("printLayer") + "/" + d.optInt("targetPrintLayer") + " • идёт " + SliceInfo.hms(dur);
            if (p >= 0.02 && dur > 0) {
                int left = (int) (dur * (1 - p) / p);
                java.util.Calendar c = java.util.Calendar.getInstance();
                c.add(java.util.Calendar.SECOND, left);
                String at = String.format(Locale.ROOT, "%02d:%02d", c.get(java.util.Calendar.HOUR_OF_DAY), c.get(java.util.Calendar.MINUTE));
                l2 = v2 ? SliceInfo.hms(dur) + " прошло / " + SliceInfo.hms(left) + " осталось · готово ≈ " + at : "Осталось " + SliceInfo.hms(left) + " (" + at + ")";
                if (!CopyWatch.at().isEmpty()) l2 = SliceInfo.hms(dur) + " прошло · оборвётся ≈ " + CopyWatch.at();      // копия на принтере обрезана: «готово» врало бы
            }
            int speed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));
            if (speed != 100 && oGauge == null) l1 += " • скорость " + speed + "%";
            if (paused) l1 = "На паузе • " + l1;
            renderSpeedo(d, file, speed, paused);
            oBar.set((float) p, String.format(Locale.ROOT, "%.0f%%", p * 100), !paused, from, to);
            if (oPct != null) { oPct.setText(String.format(Locale.ROOT, "%.0f%%", p * 100)); oPct.setTextColor(from); }
        } else {
            if (oSpdRow != null) oSpdRow.setVisibility(View.GONE);
            oBar.set(0, printing ? "нагрев" : "", printing, from, to);
            if (oPct != null) oPct.setText(printing ? "♨" : "");
            l1 = !has ? (configured() ? (pollFails == 0 ? "Спрашиваю принтер…\n" : "Нет связи с принтером\n" + (who.isEmpty() ? "" : who + "\n")) + netDiag() : "Принтер не настроен — нажмите ⚙") : printing ? "Нагрев и подготовка — первый слой через несколько минут"
                    : st.equals("completed") ? "Снимите деталь и подтвердите завершение на экране принтера" : bad ? "Код ошибки: " + d.optString("errorCode", "") + (CopyCheck.code(d.optString("errorCode", "")).isEmpty() ? "" : "\n" + cap(CopyCheck.code(d.optString("errorCode", "")))) : "Можно отправлять файл";
        }
        if (has && d.optString("doorStatus", "").equals("open")) l1 += " • дверца открыта";
        if (has && !cutLine.isEmpty()) l1 = printing ? "⚠ " + CopyWatch.brief() + "\n" + l1 : "⚠ " + cap(cutLine).split("\n")[0];
        if (stale() && !who.isEmpty()) l1 = "⚠ Нет связи. " + who + "\n" + l1;
        oFile.setText(file.isEmpty() ? (!has ? "—" : st.equals("ready") ? "Принтер свободен" : stateRu(d)) : file);
        String pl = printing ? (plasticLine(d) + (CopyWatch.copy() > 0 ? "\n✓ Копия файла на принтере целая" : "")).trim() : "";
        if (v2) oInfoL.setText((l2.isEmpty() ? l1 : l1 + "\n" + l2) + (pl.isEmpty() ? "" : "\n" + pl));
        else { oInfoL.setText(l1); oInfoR.setText(l2); }
        if (oneVar == 3) oSub.setText(stale() ? String.format(Locale.ROOT, "нет связи · данные на %tH:%<tM", lastOkAt) : (!has ? pollFails == 0 ? "связываюсь…" : "нет связи" : stateRu(d)) + " · " + ip);
        if (stale()) oDot.setTextColor(BAD);
        // камера: состояния
        if (oCamChip[0] != null) {
            oCamChip[0].setText("📹 Доп. камера: " + (Cam2.url(this).isEmpty() ? "нет" : "есть"));
            oCamChip[1].setText("📸 Пустой стол: " + (prefs.getString("bedRef", "").isEmpty() ? "нет снимка" : "снимок сохранён"));
            if (oTorchChip != null) {
                oTorchChip.setVisibility(PhoneBridge.on(this) ? View.VISIBLE : View.GONE);
                oTorchChip.setText(brSt != null && brSt.optBoolean("torch") ? "🔦 Фонарик моста: вкл" : "🔦 Фонарик моста: выкл");
            }
            long nowB = System.currentTimeMillis();
            if (PhoneBridge.on(this) && nowB - brPollAt > 8000 && !brBusy) {
                brPollAt = nowB; brBusy = true;
                brNet.execute(() -> {
                    org.json.JSONObject s = null;
                    try {
                        s = PhoneBridge.status(this);
                        if (PhoneBridge.secret(this).isEmpty()) pairSecret();
                        if (!s.optBoolean("watch", true) && !PhoneBridge.host(this).startsWith("127.") && configured())   // мост не следит — передать принтер
                            PhoneBridge.config(this, prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
                    } catch (Exception ignored) { }
                    final org.json.JSONObject fs = s; brBusy = false; ui.post(() -> brSt = fs);
                });
            }
            oCamChip[3].setText("📷 Камера при запуске: " + (prefs.getBoolean("camAuto", true) ? "сама" : "по нажатию"));
            if (oCamSw.isChecked() != camOn) oCamSw.setChecked(camOn);
        }
        // сопла
        JSONArray nt = has ? d.optJSONArray("nozzleTemps") : null, ntt = has ? d.optJSONArray("nozzleTargetTemps") : null;
        int act = -1; double best = 0;
        if (ntt != null) for (int i = 0; i < Math.min(4, ntt.length()); i++) if (ntt.optDouble(i) > best) { best = ntt.optDouble(i); act = i; }
        List<Slot> sl = slots(d);
        for (int i = 0; i < 4; i++) {
            int id = i + 1;
            Slot s0 = null;
            for (Slot x : sl) if (x.id == id) s0 = x;
            boolean hs = s0 != null && s0.has;
            int col = hs ? color(s0.color, 0xFF888888) : 0xFF555A66;
            float cur = nt == null ? 0 : (float) nt.optDouble(i, 0), tg = ntt == null ? 0 : (float) ntt.optDouble(i, 0);
            ToolTimeline.Info ti = has ? toolInfo(d, id) : null;
            boolean active = printing && (ti != null ? ti.active : act == i);
            double[] gr = hs ? filamentGrams(d, id, s0.material) : null;
            float g0 = prefs.getFloat("spoolG_" + id, -1), full = prefs.getFloat("spoolFull_" + id, 1000);
            float left = g0 < 0 ? -1 : (float) Math.max(0, g0 - (printing && gr != null ? gr[0] : 0));
            String badge; int bcol;
            if (active) { badge = "✓ сейчас"; bcol = 0xFF29E39B; }
            else if (ti != null && ti.left > 0) { badge = ti.nextMin < 1 ? "⏳ вот-вот" : "⏳ " + ToolTimeline.shortText(ti.nextMin); bcol = ti.nextMin < 3 ? 0xFFFF6B6B : 0xFFB46BFF; }
            else { badge = "слот " + id; bcol = DIM; }
            boolean done = gr != null && gr[1] > 0.05 && gr[1] - gr[0] < 0.5 && !active;      // этот цвет в печати больше не нужен
            String need = done ? "" : gr != null && gr[1] > 0.05 ? String.format(Locale.ROOT, "%.0fг", Math.max(0, gr[1] - gr[0])) : left >= 0 ? String.format(Locale.ROOT, "%.0fг", left) : "";
            if (done && badge.startsWith("слот")) { badge = "✓ готово"; bcol = DIM; }
            String mat = hs ? (s0.material.isEmpty() ? "?" : s0.material) : "пусто";
            GradientDrawable cg = new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{active ? NeonViews.alpha(col, 0.14f) : 0x14FFFFFF, 0x08FFFFFF});
            cg.setCornerRadius(px(18));
            cg.setStroke(px(active ? 1.6f : 1), active ? NeonViews.alpha(v2 ? col : T.accent, 0.95f) : 0x26FFFFFF);
            oNoz[i].setBackground(cg);
            if (!v2) {
                GradientDrawable dg = new HudFrame(); dg.setShape(GradientDrawable.OVAL); dg.setColor(col);
                if (hs) dg.setStroke(px(1), 0x55FFFFFF);
                oNozDot[i].setBackground(dg);
                oNozT[i].setText(Math.round(cur) + "°");
                oNozT[i].setTextColor(tg > 0 && Math.abs(cur - tg) > 3 ? 0xFFFFB067 : FG);
                oNozTg[i].setText(tg > 0 ? "→ " + Math.round(tg) + "°" : "выкл");
                oNozBar[i].set(tg > 0 ? Math.min(1, cur / tg) : Math.min(1, cur / 300f), tg > 0 && cur < tg - 2, NeonViews.alpha(col, 0.55f), col);
                oNozFoot[i].setText(done ? "не нужен" : (need.isEmpty() ? "" : need + " • ") + (active ? "сейчас" : badge.replace("⏳ ", "")));
                oNozFoot[i].setTextColor(active ? 0xFF29E39B : ti != null && ti.left > 0 ? 0xFFFFB238 : DIM);
            } else {
                oNozBadge[i].setText(badge);
                oNozBadge[i].setTextColor(bcol == DIM ? FG : bcol);
                GradientDrawable bg = shape(NeonViews.alpha(bcol, 0.10f), 12);
                bg.setStroke(px(1), NeonViews.alpha(bcol == DIM ? 0xFFFFFFFF : bcol, bcol == DIM ? 0.25f : 0.8f));
                oNozBadge[i].setBackground(bg);
                float level = left >= 0 ? left / Math.max(1, full) : hs ? 0.7f : 0;   // остаток катушки; не указан — просто «пластик есть»
                oTube[i].set(col, hs, active, level, tg > 0 ? cur / Math.max(tg, 1) : cur / 300f);
                oNozName[i].setText(hs ? mat + " " + NeonViews.colorName(col) : mat);
                int lum = (((col >> 16) & 255) * 3 + ((col >> 8) & 255) * 6 + (col & 255)) / 10;
                oNozName[i].setTextColor(hs ? LiveViews.blend(col, 0xFFFFFFFF, lum < 90 ? 0.6f : 0.25f) : DIM);
                oNozT[i].setText(Math.round(cur) + "°" + (tg > 0 ? "→" + Math.round(tg) + "°" : " выкл"));
                String spent = gr != null && gr[0] >= 0.5 ? String.format(Locale.ROOT, "ушло %.0f", gr[0]) : "";
                oNozFoot[i].setText(done ? (spent.isEmpty() ? "в печати не нужен" : spent + " г · всё") : need.isEmpty() ? (hs ? "остаток? — удержите" : "") : gr != null ? (spent.isEmpty() ? "ещё " + need.replace("г", " г") : spent + " · ещё " + need.replace("г", " г")) : "ост. " + need.replace("г", " г"));
            }
        }
        if (oneVar == 3 && holo != null) renderHolo(d, printing, paused, bad, p, l1, sl, act);
        // вентиляторы: что отдаёт принтер (ключи у прошивок разные)
        for (int k = 0; k < 2 && oFanSb[k] != null; k++) {
            if (fanTouch[k] || System.currentTimeMillis() - fanSetAt[k] < 8000) continue;
            double v = -1;
            for (String key : k == 0 ? new String[]{"coolingFanSpeed", "coolingFan", "fanSpeed", "coolingFanLeftSpeed"} : new String[]{"chamberFanSpeed", "chamberFan", "externalFanSpeed"})
                if (has && d.has(key)) { v = d.optDouble(key, -1); break; }
            if (v < 0) { if (fanSetAt[k] == 0) oFanTv[k].setText("—"); continue; }
            if (v > 100) v = v / 2.55;                                     // прошивка в 0–255
            oFanSb[k].setProgress((int) Math.round(v / 5));
            oFanTv[k].setText(Math.round(v) + "%");
        }
        // стол и воздух
        float bt = has ? (float) d.optDouble("platTemp", 0) : 0, btg = has ? (float) d.optDouble("platTargetTemp", 0) : 0;
        float ct = has ? (float) d.optDouble("chamberTemp", 0) : 0, ctg = has ? (float) d.optDouble("chamberTargetTemp", 0) : 0;
        if (!v2) {
            oBed.setText("🔥 Стол: " + Math.round(bt) + "°/" + (btg > 0 ? Math.round(btg) + "°" : "выкл"));
            oCh.setText("🌬 Воздух: " + Math.round(ct) + "° " + (ctg > 0 ? "→ " + Math.round(ctg) + "°" : "выкл"));
        } else {
            oBed.setText("🌡 Стол: " + Math.round(bt) + "° " + (btg > 0 ? "→ " + Math.round(btg) + "°" : "выкл"));
            oCh.setText("🌬 Воздух: " + Math.round(ct) + "° " + (ctg > 0 ? "→ " + Math.round(ctg) + "°" : "выкл"));
            oBedBar.set(btg > 0 ? Math.min(1, bt / btg) : bt / 120f, btg > 0 && bt < btg - 1, 0xFFFF3D3D, 0xFFFFB238);
            oChBar.set(ctg > 0 ? Math.min(1, ct / ctg) : ct / 65f, ctg > 0 && ct < ctg - 1, 0xFF6B7AFF, 0xFFB46BFF);
        }
        String cm = "";
        if (act >= 0) for (Slot x : sl) if (x.id == act + 1 && x.has) cm = x.material;
        if (cm.isEmpty()) for (Slot x : sl) if (x.has && !x.material.isEmpty()) { cm = x.material; break; }
        int mk = Materials.index(cm);
        if (oMat != null) oMat.setText((mk >= 0 ? Materials.NAMES[mk] : "Пластик") + " ▾");
        for (int k = 0; k < 5; k++) if (oMatChip[k] != null) {
            boolean on = k == mk;
            GradientDrawable g = shape(on ? T.accent : 0x10FFFFFF, 14);
            if (!on) g.setStroke(px(1), 0x26FFFFFF);
            oMatChip[k].setBackground(g);
            oMatChip[k].setTextColor(on ? 0xFF05060E : FG);
        }
        // режим
        String mode = prefs.getString("speedMode", "normal");
        for (int i = 0; i < 4; i++) {
            boolean on = MODES[i].equals(mode);
            GradientDrawable mg = shape(on ? T.accent : 0x00000000, 12);
            oMode[i].setBackground(mg);
            oMode[i].setTextColor(on ? 0xFF05060E : FG);
            oMode[i].setShadowLayer(on ? px(8) : 0, 0, 0, NeonViews.alpha(T.accent, 0.8f));
        }
        oSpeedHint.setText(tvSpeedHint.getText());
        oAiLast.setText(tvAiLast.getText());
        oAiLast.setVisibility(tvAiLast.getText().length() > 0 ? View.VISIBLE : View.GONE);
        boolean smart = "smart".equals(mode);
        hSmart = smart;
        featState(oTSmart, smart, smart ? "подогрев, спячка и скорость по сменам сопел ⚙" : "выкл — нажмите");
        boolean ag = prefs.getBoolean("agentOn", false);
        featState(oTAgent, ag, ag ? "брак — пауза, цвет — сам" : "выключен");
        boolean w = prefs.getBoolean("watch", true), ai = prefs.getBoolean("aiOn", true) && !prefs.getString("aiKey", "").isEmpty();
        int aiSec = prefs.getInt("aiSec", AiWatch.isGoogle(prefs.getString("aiKey", "")) ? 120 : 60);
        String aiTxt = aiSec < 60 ? aiSec + " с" : aiSec / 60 + " мин";
        featState(oTWatch, w, (w ? "вкл" : "выкл") + (ai ? " • ИИ каждые " + aiTxt : prefs.getBoolean("aiOn", true) ? " • ИИ: нужен ключ" : ""));
        if (!v2 && oTileText.get(oTWatch) != null) oTileText.get(oTWatch)[0].setText(ai ? aiTxt : "Слежение");
        boolean lp = prefs.getBoolean("lapse2", true);
        featState(oTLapse, lp, lp ? "включён" : "выключен");
        int np = Plans.list(this).size();
        if (oPlans != null) oPlans.setText("📅 Запланированная печать: " + (np == 0 ? "планов нет" : np + " — нажмите, чтобы посмотреть"));
        if (oPlanBtn != null) oPlanBtn.setText(v2 ? "План" : "План (" + np + ")");
    }

    // ------------------------------------------------------------------ нагрев
    private void preheat(int k) {
        int[] n = {-200, -200, -200, -200};
        heatNozzle = 0;
        for (Slot s0 : slots(last)) if (s0.has && Materials.index(s0.material) == k) { heatNozzle = Math.max(0, Math.min(3, s0.id - 1)); break; }
        n[heatNozzle] = Materials.NOZZLE[k];
        send(c -> c.temperature(n, Materials.BED[k], -200),
                "Грею под " + Materials.NAMES[k] + ": сопло " + (heatNozzle + 1) + " → " + Materials.NOZZLE[k] + "°, стол → " + Materials.BED[k] + "°");
    }

    private void applyHeat() {
        int[] n = new int[4];
        for (int i = 0; i < 4; i++) n[i] = heatTarget[i] < 0 ? -200 : heatTarget[i];
        int bed = heatTarget[4] < 0 ? -200 : heatTarget[4], ch = heatTarget[5] < 0 ? -200 : heatTarget[5];
        java.util.Arrays.fill(heatTarget, -1);
        send(c -> c.temperature(n, bed, ch), "Температуры отправлены");
    }

    private void renderHeat(JSONObject d) {
        if (d == null || tempCur[0] == null) return;
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        for (int i = 0; i < 6; i++) {
            double cur = i < 4 ? (nt == null ? 0 : nt.optDouble(i)) : i == 4 ? d.optDouble("platTemp") : d.optDouble("chamberTemp");
            int tgt = i < 4 ? (ntt == null ? 0 : (int) Math.round(ntt.optDouble(i))) : i == 4 ? (int) Math.round(d.optDouble("platTargetTemp")) : (int) Math.round(d.optDouble("chamberTargetTemp"));
            tempCur[i].setText(Math.round(cur) + "°");
            tempCur[i].setTextColor(tgt > 0 && Math.abs(cur - tgt) > 3 ? 0xFFFFB067 : FG);
            int hold = TempHold.get(prefs, i);
            tempTgt[i].setText((tgt > 0 ? "→ " + tgt + "°" : "выкл") + (hold > 0 ? "  🔒" + hold + "°" : ""));
            tempTgt[i].setTextColor(tgt > 0 ? T.accentSoft : DIM);
        }
    }

    // ------------------------------------------------------------------ виджеты главного экрана
    /** Плитка-кнопка: значок, заголовок, строка состояния. */
    private Button gtile(String icon, String title, String status, int color, View.OnClickListener l) {
        Button b = button(icon + "  " + title + "\n" + status, color);
        b.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        b.setPadding(px(14), px(10), px(12), px(10));
        b.setTextSize(14);
        b.setMaxLines(3);
        b.setLineSpacing(px(2), 1f);
        b.setMinHeight(px(72)); b.setMinimumHeight(px(72));
        b.setOnClickListener(l);
        return b;
    }

    static void setTile(Button b, String icon, String title, String status) { if (b != null) b.setText(icon + "  " + title + "\n" + status); }

    private void tempWidget(LinearLayout home) {
        LinearLayout tc = card("Температура · нажмите, чтобы задать");
        String[] names = {"Сопло 1", "Сопло 2", "Сопло 3", "Сопло 4", "Стол", "Камера"};
        LinearLayout r1 = new LinearLayout(this), r2 = new LinearLayout(this);
        for (int i = 0; i < 6; i++) {
            final int k = i;
            LinearLayout t = new LinearLayout(this);
            t.setOrientation(LinearLayout.VERTICAL);
            t.setBackground(shape(T.btn2, 16));
            t.setPadding(px(12), px(10), px(10), px(10));
            TextView n = text(names[i], 12, DIM, false);
            tempCur[i] = text("—", 22, FG, true);
            tempCur[i].setTypeface(T.nums());
            tempTgt[i] = text("", 12.5f, DIM, false);
            t.addView(n); t.addView(tempCur[i]); t.addView(tempTgt[i]);
            t.setOnClickListener(v -> editTemp(k));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
            lp.setMargins(i % 3 == 0 ? 0 : px(8), 0, 0, 0);
            (i < 3 ? r1 : r2).addView(t, lp);
        }
        tc.addView(r1);
        LinearLayout.LayoutParams l2 = new LinearLayout.LayoutParams(-1, -2);
        l2.setMargins(0, px(8), 0, 0);
        tc.addView(r2, l2);
        android.widget.HorizontalScrollView hs = new android.widget.HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout chips = new LinearLayout(this);
        for (int k = 0; k < Materials.NAMES.length; k++) {
            final int mk = k;
            TextView c = text("🔥 " + Materials.NAMES[k], 13.5f, T.on(T.warm), true);
            c.setPadding(px(14), px(9), px(14), px(9));
            c.setBackground(shape(T.warm, 14));
            c.setOnClickListener(v -> preheat(mk));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(8), 0);
            chips.addView(c, lp);
        }
        TextView cool = text("❄ Остудить", 13.5f, T.on(T.cool), true);
        cool.setPadding(px(14), px(9), px(14), px(9));
        cool.setBackground(shape(T.cool, 14));
        cool.setOnClickListener(v -> send(c -> c.temperature(new int[]{0, 0, 0, 0}, 0, 0), "Нагрев выключен"));
        chips.addView(cool);
        hs.addView(chips);
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(-1, -2);
        hl.setMargins(0, px(12), 0, 0);
        tc.addView(hs, hl);
        home.addView(tc);
    }

    private void actionWidget(LinearLayout home) {
        LinearLayout ac = card("Печать");
        bSend = gtile("📂", "Файл", "с телефона", ACCENT, v -> pick());
        bCatalog = gtile("🗂", "Каталог", "модели по категориям", T.catalog, v -> startActivityForResult(katalog(), CATALOG));
        bFiles = gtile("🖨", "На принтере", "запустить снова", T.btn, v -> storedFiles());
        bPlanTile = gtile("⏰", "План", "печать по времени", T.plan, v -> planSource());
        Button bSlice = gtile("✂", "Нарезка", "STL / 3MF в телефоне", T.accent2, v -> openSlicer(null, null));
        bSuper = gtile("▶▶", "Супер-старт", "продолжить с места паузы", T.accent2, v -> superStart());
        LinearLayout r1 = hrow(8, bSend, bSlice), r2 = hrow(8, bCatalog, bFiles), r3 = hrow(8, bPlanTile);
        bSuper.setVisibility(View.GONE);
        updateSuper();
        ((LinearLayout.LayoutParams) r3.getLayoutParams()).setMargins(0, 0, 0, 0);
        ac.addView(r1); ac.addView(r2); ac.addView(r3);
        home.addView(ac);
    }

    /** Ручной ввод температуры: сейчас → цель, число с клавиатуры или быстрый выбор. */
    private void editTemp(int i) {
        String[] names = {"Сопло 1", "Сопло 2", "Сопло 3", "Сопло 4", "Стол", "Воздух внутри"};
        int[][] presets = {{0, 210, 230, 255, 260, 280}, {0, 210, 230, 255, 260, 280}, {0, 210, 230, 255, 260, 280}, {0, 210, 230, 255, 260, 280},
                {0, 55, 60, 85, 100, 110}, {0, 35, 45, 60}};
        int max = i < 4 ? 300 : i == 4 ? 120 : 65;
        String mat = "";
        if (i < 4) for (Slot s0 : slots(last)) if (s0.id == i + 1 && s0.has) mat = s0.material;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        String now = tempCur[i] == null ? "—" : tempCur[i].getText().toString(), tg = tempTgt[i] == null ? "" : tempTgt[i].getText().toString();
        l.addView(text("Сейчас " + now + (tg.isEmpty() ? "" : ", цель " + tg.replace("→ ", "")) + (mat.isEmpty() ? "" : " · в слоте " + mat)
                + (i < 4 && Materials.index(mat) >= 0 ? " (рекомендуется " + Materials.NOZZLE[Materials.index(mat)] + "°)" : ""), 14, T.fg, false));
        final EditText e = new EditText(this);
        e.setInputType(InputType.TYPE_CLASS_NUMBER);
        e.setHint("градусы, 0 — выключить (до " + max + "°)");
        e.setTextSize(22);
        l.addView(e);
        android.widget.GridLayout g = new android.widget.GridLayout(this);
        g.setColumnCount(3);
        for (int v : presets[i]) {
            Button b = new Button(this);
            b.setText(v == 0 ? "выкл" : v + "°"); b.setAllCaps(false);
            b.setOnClickListener(x -> e.setText(String.valueOf(v)));
            g.addView(b);
        }
        l.addView(g);
        new AlertDialog.Builder(this).setTitle(names[i]).setView(l)
                .setPositiveButton("Установить", (d, w) -> {
                    int v;
                    try { v = Integer.parseInt(e.getText().toString().trim()); } catch (Exception ex) { toast("Введите число"); return; }
                    if (v < 0 || v > max) { toast("Допустимо 0–" + max + "°"); return; }
                    int[] n = {-200, -200, -200, -200};
                    int bed = -200, ch = -200;
                    if (i < 4) n[i] = v; else if (i == 4) bed = v; else ch = v;
                    final int fb = bed, fc = ch;
                    boolean printing = busy(last);
                    if (printing) TempHold.set(prefs, last.optString("printFileName", ""), i, v);   // держать до конца печати
                    send(c -> c.temperature(n, fb, fc), names[i] + ": " + (v == 0 ? "выключено" : "цель " + v + "°")
                            + (printing && v > 0 ? " — держу до конца печати, и после смены сопла тоже" : ""));
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ планы
    private static final int PICK_PLAN = 5, CATALOG_PLAN = 6, PLATE = 7, SLICE = 8;

    /** Нарезка на телефоне; file — модель STL/3MF (или null — пустой стол). Пластики и цвета берём из слотов принтера. */
    private void openSlicer(File file, String name) {
        Intent i = new Intent(this, SliceActivity.class);
        if (file != null) i.putExtra(SliceActivity.EXTRA_FILE, file.getPath()).putExtra(SliceActivity.EXTRA_NAME, name);
        List<Slot> sl = slots(last);
        String[] mats = new String[4], cols = new String[4];
        for (Slot s : sl) if (s.id >= 1 && s.id <= 4) { mats[s.id - 1] = s.has ? s.material : null; cols[s.id - 1] = s.has ? s.color : null; }
        i.putExtra(SliceActivity.EXTRA_MATS, mats).putExtra(SliceActivity.EXTRA_COLORS, cols);
        startActivityForResult(i, SLICE);
    }

    private void planSource() {
        new AlertDialog.Builder(this).setTitle("Что напечатать по плану?")
                .setItems(new String[]{"Файл с телефона", "Из каталога", "Файл на принтере"}, (d, w) -> {
                    if (w == 0) {
                        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                        startActivityForResult(i, PICK_PLAN);
                    } else if (w == 1) startActivityForResult(katalog(), CATALOG_PLAN);
                    else planStored();
                }).show();
    }

    private void planStored() {
        final FfClient c = client();
        net.execute(() -> {
            try {
                JSONArray names = c.gcodeList().optJSONArray("gcodeList");
                final List<String> ns = new ArrayList<>();
                if (names != null) for (int i = 0; i < names.length(); i++) {
                    Object o = names.opt(i);
                    ns.add(o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName", "") : String.valueOf(o));
                }
                ui.post(() -> new AlertDialog.Builder(this).setTitle("Файл на принтере")
                        .setItems(ns.toArray(new String[0]), (d, w) -> planWhen(ns.get(w), null, ns.get(w))).show());
            } catch (Throwable e) { ui.post(() -> toast(FfClient.explain(e))); }
        });
    }

    /** Файл для плана копируется к себе, чтобы он был на месте и через сутки. */
    private void planFromFile(File src, String name) {
        File dir = new File(getFilesDir(), "plans");
        dir.mkdirs();
        File dst = new File(dir, System.currentTimeMillis() + "_" + SliceInfo.safeName(name));
        work.execute(() -> {
            try (InputStream in = new FileInputStream(src); OutputStream os = new FileOutputStream(dst)) {
                byte[] b = new byte[65536];
                int n;
                while ((n = in.read(b)) > 0) os.write(b, 0, n);
                ui.post(() -> planWhen(name, dst, null));
            } catch (Throwable e) { ui.post(() -> toast("Не удалось подготовить файл: " + e.getMessage())); }
        });
    }

    private void planWhen(String name, File file, String stored) {
        final String[] opts = {"Через 30 минут", "Через 1 час", "Через 2 часа", "Через 4 часа", "Завтра в 8:00", "Выбрать время…"};
        new AlertDialog.Builder(this).setTitle("Когда печатать «" + name + "»?").setItems(opts, (d, w) -> {
            java.util.Calendar cal = java.util.Calendar.getInstance();
            if (w <= 3) { cal.add(java.util.Calendar.MINUTE, new int[]{30, 60, 120, 240}[w]); planOptions(name, file, stored, cal.getTimeInMillis()); }
            else if (w == 4) {
                cal.add(java.util.Calendar.DAY_OF_YEAR, 1);
                cal.set(java.util.Calendar.HOUR_OF_DAY, 8); cal.set(java.util.Calendar.MINUTE, 0); cal.set(java.util.Calendar.SECOND, 0);
                planOptions(name, file, stored, cal.getTimeInMillis());
            } else new android.app.TimePickerDialog(this, (tp, h, m) -> {
                java.util.Calendar c2 = java.util.Calendar.getInstance();
                c2.set(java.util.Calendar.HOUR_OF_DAY, h); c2.set(java.util.Calendar.MINUTE, m); c2.set(java.util.Calendar.SECOND, 0);
                if (c2.getTimeInMillis() < System.currentTimeMillis() + 60000) c2.add(java.util.Calendar.DAY_OF_YEAR, 1);
                planOptions(name, file, stored, c2.getTimeInMillis());
            }, cal.get(java.util.Calendar.HOUR_OF_DAY), cal.get(java.util.Calendar.MINUTE), true).show();
        }).show();
    }

    private void planOptions(String name, File file, String stored, long at) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(String.format(Locale.ROOT, "Начало: %td.%<tm в %<tH:%<tM. За 5 минут придёт напоминание с кнопкой «Отменить».", at), 14, T.fg, false));
        final CheckBox lev = new CheckBox(this), beside = new CheckBox(this);
        lev.setText("Выровнять стол перед печатью");
        lev.setChecked(prefs.getBoolean("lev", true));
        beside.setText("Если стол занят — печатать рядом с предметом, если влезает (нужен ключ нейросети; выравнивание тогда отключится)");
        beside.setChecked(false);
        beside.setEnabled(file != null && !prefs.getString("aiKey", "").isEmpty());
        l.addView(lev); l.addView(beside);
        TextView hint = text(prefs.getString("aiKey", "").isEmpty()
                ? (prefs.getString("bedRef", "").isEmpty() ? "Внимание: нет ключа нейросети и снимка пустого стола — без проверки стола печать не начнётся. Ещё → «Запомнить пустой стол»."
                : "Стол будет проверен по снимку пустого стола.") : "Стол проверит нейросеть по кадру камеры.", 12.5f, T.dim, false);
        l.addView(hint);
        new AlertDialog.Builder(this).setTitle("Запланировать").setView(l)
                .setPositiveButton("Запланировать", (d, w) -> {
                    if (Build.VERSION.SDK_INT >= 31 && !((android.app.AlarmManager) getSystemService(ALARM_SERVICE)).canScheduleExactAlarms())
                        toast("Разрешите приложению точные будильники — иначе печать может начаться с опозданием до 10 минут.");
                    Plans.add(this, at, name, file == null ? "" : file.getPath(), stored, lev.isChecked(), beside.isChecked() && beside.isEnabled());
                    renderPlans();
                    toast("Запланировано");
                }).setNegativeButton("Отмена", null).show();
    }

    private void renderPlans() {
        ui.post(() -> renderOne(null));
        if (plansBox == null) return;
        plansBox.removeAllViews();
        List<JSONObject> l = Plans.list(this);
        for (JSONObject p : l) {
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.setPadding(0, px(6), 0, px(6));
            LinearLayout lv = new LinearLayout(this);
            lv.setOrientation(LinearLayout.VERTICAL);
            lv.addView(text(String.format(Locale.ROOT, "%td.%<tm  %<tH:%<tM", p.optLong("at")), 16, FG, true));
            lv.addView(text(p.optString("name"), 13, DIM, false));
            r.addView(lv, new LinearLayout.LayoutParams(0, -2, 1));
            Button del = button("Отменить", T.dangerSoft);
            del.setOnClickListener(v -> { Plans.remove(this, p.optString("id")); renderPlans(); });
            r.addView(del);
            plansBox.addView(r);
        }
        setTile(bPlanTile, "⏰", "План", l.isEmpty() ? "печать по времени" : l.size() + " запланировано");
        tvPlans.setText(l.isEmpty() ? "Планов нет." : "План выполняет устройство, которое в это время дома в одной сети с принтером"
                + (prefs.getBoolean("bridge", false) ? " (это устройство — мост)." : "."));
    }

    // ------------------------------------------------------------------ снимок пустого стола
    private void rememberBed() {
        String url = last == null ? "" : last.optString("cameraStreamUrl", "");
        if (url.isEmpty()) url = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        final String u = url;
        work.execute(() -> {
            byte[] j = CameraHub.grab(u, 8000);
            int[] g = j == null ? null : PlanService.gray(j);
            ui.post(() -> {
                if (g == null) { toast("Камера не дала кадр"); return; }
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < g.length; i++) { if (i > 0) sb.append(','); sb.append(g[i]); }
                prefs.edit().putString("bedRef", sb.toString()).apply();
                toast("Снимок пустого стола сохранён. Стол на снимке должен быть пустым и в нижнем положении, как после печати.");
            });
        });
    }

    // ------------------------------------------------------------------ мост (Telegram)
    private void renderMore() {
        ui.post(() -> renderOne(null));
        if (bBridge == null) return;
        boolean on = prefs.getBoolean("bridge", false);
        boolean paired = prefs.getLong("tgChat", 0) != 0;
        setTile(bBridge, "🌍", "Telegram", !Defaults.BRIDGE ? "через «Мост» дома" : on ? (paired ? "работает" : "ждёт привязки") : "выключено");
        setTile(bPrinter, "🔌", "Принтер", prefs.getString("ip", Defaults.IP));
        tvBridge.setText(BridgeService.lastError.isEmpty() ? "" : "Мост: " + BridgeService.lastError);
    }

    private void bridgeSettings() {
        if (!Defaults.BRIDGE) {
            new AlertDialog.Builder(this).setTitle("Удалённое управление")
                    .setMessage("Принтер виден только из домашней сети. Для управления из любого места нужно второе устройство дома — "
                            + "старый Android-телефон или планшет на зарядке в Wi-Fi — с приложением «Печать C5 Мост». "
                            + "Оно связывается с вашим Telegram-ботом: статус, фото, пауза, стоп, нагрев, планы печати и уведомления — прямо в Telegram.\n\n"
                            + "В это приложение Telegram не встроен: так оно остаётся простым и не тревожит защиту телефона.")
                    .setPositiveButton("Понятно", null).show();
            return;
        }
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("Принтер виден только из домашней сети. Чтобы управлять им из любого места, дома должно остаться устройство-мост: старый Android-телефон или планшет на зарядке в Wi-Fi с этим приложением. Мост связывается с вашим Telegram-ботом — им вы и управляете.\n\n"
                + "1. В Telegram откройте @BotFather → /newbot → получите токен.\n2. Вставьте токен ниже на устройстве-мосте и включите «Это устройство — мост».\n3. Напишите своему боту код привязки.\n\n"
                + "На основном телефоне можно ввести тот же токен без галочки моста — тогда уведомления о браке будут приходить и в Telegram.", 13, T.fg, false));
        final EditText token = field(l, "Токен бота", prefs.getString("tgToken", ""), "123456:ABC…");
        final CheckBox isBridge = new CheckBox(this);
        isBridge.setText("Это устройство — мост (оставлю дома)");
        isBridge.setChecked(prefs.getBoolean("bridge", false));
        l.addView(isBridge);
        String code = prefs.getString("tgCode", "");
        if (code.isEmpty()) { code = String.format(Locale.ROOT, "%06d", new java.util.Random().nextInt(1000000)); prefs.edit().putString("tgCode", code).apply(); }
        final TextView info = text((prefs.getLong("tgChat", 0) != 0 ? "Чат привязан. " : "") + "Код привязки: " + code, 15, 0xFF1A73E8, true);
        info.setPadding(0, px(8), 0, 0);
        l.addView(info);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("Удалённое управление").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    String t = token.getText().toString().trim();
                    boolean changed = !t.equals(prefs.getString("tgToken", ""));
                    SharedPreferences.Editor e = prefs.edit().putString("tgToken", t).putBoolean("bridge", isBridge.isChecked() && !t.isEmpty());
                    if (changed) e.putLong("tgChat", 0).putLong("tgOffset", 0);
                    e.apply();
                    if (isBridge.isChecked() && !t.isEmpty()) {
                        BridgeService.start(this);
                        askBattery();
                        work.execute(() -> {
                            try {
                                String bot = new Telegram(t).botName();
                                ui.post(() -> toast("Мост включён. Напишите боту @" + bot + " код " + prefs.getString("tgCode", "")));
                            } catch (Throwable ex) { ui.post(() -> toast(String.valueOf(ex.getMessage()))); }
                        });
                    } else if (BridgeService.running) startService(new Intent(this, BridgeService.class).setAction(BridgeService.ACT_STOP));
                    renderMore();
                })
                .setNeutralButton("Отвязать чат", (d, w) -> { prefs.edit().putLong("tgChat", 0).apply(); renderMore(); })
                .setNegativeButton("Отмена", null).show();
    }

    /** Мост должен работать круглосуточно — просим не усыплять приложение. */
    private void askBattery() {
        try {
            android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
            if (!pm.isIgnoringBatteryOptimizations(getPackageName()))
                startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())));
        } catch (Throwable ignored) { }
    }

    /** Впереди критичное место (мост, паутинка): предложить 50 % до его конца, потом скорость вернётся сама. */
    private void askKrit(int a, int z, int nL) {
        if (isFinishing() || prefs.getInt("critEnd", -1) >= 0) return;
        int cur = last == null ? 100 : (int) Math.round(last.optDouble("printSpeedAdjust", 100));
        if (cur <= 50) return;
        new AlertDialog.Builder(this).setTitle("⚠ Впереди критичное место")
                .setMessage("Слои " + (a + 1) + (z > a ? "–" + (z + 1) : "") + ": нити без опоры (мост, паутинка) — красным на 3D.\n\n"
                        + "Снизить скорость до минимума (50 %) на этом участке? После него вернётся " + cur + " %.")
                .setPositiveButton("ОК", (dd, w) -> {
                    prefs.edit().putInt("critEnd", z).putInt("critNL", nL).putInt("critPrev", cur).apply();
                    send(c -> c.speed(50), "Скорость 50 % до конца слоя " + (z + 1));
                })
                .setNegativeButton("Не надо", null).show();
    }

    // ------------------------------------------------------------------ режим печати и слежение
    private void setMode(int k) {
        prefs.edit().putString("speedMode", MODES[k]).remove("critEnd").apply();   // выбрали сами — своё снижение отменяем
        if (MODE_SPEED[k] > 0) send(c -> c.speed(MODE_SPEED[k]), null);
        else if (!prefs.getBoolean("watch", true)) { prefs.edit().putBoolean("watch", true).apply(); renderWatch(); }
        ensureWatch();
        renderModes(last);
    }

    /** Коротко, как сейчас настроен умный режим. */
    private String smartSummary() {
        StringBuilder b = new StringBuilder("🧠 ");
        if (SmartPrint.on(prefs, "sm_workOn")) b.append("сопла ").append(SmartPrint.v(prefs, "sm_work")).append("° · ");
        if (SmartPrint.on(prefs, "sm_bedOn")) b.append("стол ").append(SmartPrint.v(prefs, "sm_bedAll")).append("° · ");
        if (SmartPrint.on(prefs, "sm_heat")) b.append("подогрев за ").append(SmartPrint.v(prefs, "sm_lead")).append(" с · ");
        if (SmartPrint.on(prefs, "sm_sleep")) b.append("спячка ").append(SmartPrint.v(prefs, "sm_standby")).append("° / выкл > ").append(SmartPrint.v(prefs, "sm_off")).append(" мин · ");
        if (SmartPrint.on(prefs, "sm_boost")) b.append(SmartPrint.v(prefs, "sm_fast")).append(" % после ").append(SmartPrint.v(prefs, "sm_on")).append(" мин, если до смены > ").append(SmartPrint.v(prefs, "sm_need"))
                .append(" мин; ").append(SmartPrint.v(prefs, "sm_mid")).append(" % за ").append(SmartPrint.v(prefs, "sm_down")).append(" мин · ");
        if (SmartPrint.on(prefs, "sm_start")) b.append("старт ").append(SmartPrint.v(prefs, "sm_startMin")).append(" мин: ").append(SmartPrint.v(prefs, "sm_slow")).append(" %, стол ")
                .append(SmartPrint.v(prefs, "sm_bed")).append("°, сопло ").append(SmartPrint.v(prefs, "sm_nozzle")).append("°");
        return b.toString().replaceAll(" · $", "");
    }

    /** «⚙ Умный режим»: каждая функция — карточка с переключателем и ползунками; итог и «как это работает» — вживую. */
    private void smartDialog() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(16), px(8), px(16), px(8));
        TextView how = text("", 13, T.fg, false);
        how.setPadding(px(14), px(12), px(14), px(12));
        GradientDrawable hb = new HudFrame(GradientDrawable.Orientation.LEFT_RIGHT, new int[]{0xFFE8F0FE, 0xFFF3E8FD});
        hb.setCornerRadius(px(16));
        how.setBackground(hb);
        Runnable[] upd = new Runnable[1];
        upd[0] = () -> {
            StringBuilder b = new StringBuilder("Как будет:\n");
            if (SmartPrint.on(prefs, "sm_workOn")) b.append("▸ Сопла печатают на ").append(SmartPrint.v(prefs, "sm_work")).append("° (не по файлу); после спячки греются до ").append(SmartPrint.v(prefs, "sm_work")).append("°.\n");
            if (SmartPrint.on(prefs, "sm_bedOn")) b.append("▸ Стол ").append(SmartPrint.v(prefs, "sm_bedAll")).append("° от начала до конца печати.\n");
            if (SmartPrint.on(prefs, "sm_start")) b.append("▸ Первые ").append(SmartPrint.v(prefs, "sm_startMin")).append(" мин — ").append(SmartPrint.v(prefs, "sm_slow"))
                    .append(" %, стол ").append(SmartPrint.v(prefs, "sm_bed")).append("°, сопло в очереди ").append(SmartPrint.v(prefs, "sm_nozzle")).append("°.\n");
            if (SmartPrint.on(prefs, "sm_boost")) b.append("▸ Сопло печатает ").append(SmartPrint.v(prefs, "sm_on")).append(" мин и до смены больше ").append(SmartPrint.v(prefs, "sm_need"))
                    .append(" мин → ").append(SmartPrint.v(prefs, "sm_fast")).append(" %. За ").append(SmartPrint.v(prefs, "sm_down")).append(" мин до смены → ").append(SmartPrint.v(prefs, "sm_mid")).append(" %.\n");
            if (SmartPrint.on(prefs, "sm_heat")) b.append("▸ За ").append(SmartPrint.v(prefs, "sm_lead")).append(" с до своей очереди сопло уже горячее — без ожидания нагрева.\n");
            if (SmartPrint.on(prefs, "sm_sleep")) b.append("▸ Отработало → ").append(SmartPrint.v(prefs, "sm_standby")).append("°; нужно позже чем через ")
                    .append(SmartPrint.v(prefs, "sm_off")).append(" мин → выключается.");
            how.setText(b.toString().trim());
        };
        l.addView(how);
        smartCard(l, "🔥 Сопла при печати", "sm_workOn", upd, new Object[][]{{"Температура (и после спячки)", "sm_work", 200, 280, 5, "°"}});
        smartCard(l, "🛏 Стол весь процесс", "sm_bedOn", upd, new Object[][]{{"Температура стола", "sm_bedAll", 40, 110, 1, "°"}});
        smartCard(l, "🌡 Подогрев заранее", "sm_heat", upd, new Object[][]{{"За сколько до очереди", "sm_lead", 20, 180, 10, " с"}});
        smartCard(l, "😴 Спячка сопел", "sm_sleep", upd, new Object[][]{{"Дежурная температура", "sm_standby", 0, 200, 10, "°"}, {"Выключать, если нужно позже чем через", "sm_off", 1, 30, 1, " мин"}});
        smartCard(l, "⚡ Ускорение", "sm_boost", upd, new Object[][]{{"Скорость разгона", "sm_fast", 100, 160, 5, " %"}, {"Разгон, когда сопло печатает уже", "sm_on", 0, 10, 1, " мин"},
                {"…и до смены больше", "sm_need", 1, 30, 1, " мин"}, {"Средняя за сколько до смены", "sm_down", 1, 10, 1, " мин"}, {"Средняя скорость", "sm_mid", 60, 130, 5, " %"}});
        smartCard(l, "🐢 Медленный старт", "sm_start", upd, new Object[][]{{"Длится", "sm_startMin", 0, 90, 5, " мин"}, {"Скорость", "sm_slow", 30, 100, 5, " %"},
                {"Стол", "sm_bed", 50, 110, 1, "°"}, {"Сопло в очереди", "sm_nozzle", 180, 300, 5, "°"}});
        upd[0].run();
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🧠 Умный режим").setView(sv)
                .setPositiveButton(MODES[4].equals(prefs.getString("speedMode", "")) ? "Готово" : "Включить", (d, w) -> { if (!"smart".equals(prefs.getString("speedMode", ""))) setMode(4); else renderModes(last); })
                .setNeutralButton("Как было", (d, w) -> {
                    SharedPreferences.Editor e = prefs.edit();
                    for (String[] x : SmartPrint.DEF) e.remove(x[0]);
                    e.apply();
                    renderModes(last);
                    toast("Умный режим — настройки по умолчанию");
                })
                .setNegativeButton("Закрыть", (d, w) -> renderModes(last)).show();
    }

    /** Карточка функции: заголовок с переключателем и ползунки (подпись, ключ, мин, макс, шаг, единица). */
    private void smartCard(LinearLayout parent, String title, String flag, Runnable[] upd, Object[][] sliders) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setPadding(px(14), px(10), px(14), px(12));
        GradientDrawable bg = new HudFrame();
        bg.setCornerRadius(px(16));
        bg.setColor(0x12FFFFFF);
        bg.setStroke(px(1), NeonViews.alpha(T.accent, 0.35f));
        c.setBackground(bg);
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.addView(text(title, 16, T.fg, true), new LinearLayout.LayoutParams(0, -2, 1));
        android.widget.Switch sw = new android.widget.Switch(this);
        sw.setChecked(SmartPrint.on(prefs, flag));
        head.addView(sw);
        c.addView(head);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        for (Object[] sd : sliders) {
            String label = (String) sd[0], key = (String) sd[1], unit = (String) sd[5];
            int min = (int) sd[2], max = (int) sd[3], step = (int) sd[4];
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.setPadding(0, px(8), 0, 0);
            r.addView(text(label, 13, T.dim, false), new LinearLayout.LayoutParams(0, -2, 1));
            TextView val = text(SmartPrint.v(prefs, key) + unit, 14, T.accent, true);
            r.addView(val);
            body.addView(r);
            android.widget.SeekBar sb = new android.widget.SeekBar(this);
            sb.setMax((max - min) / step);
            sb.setProgress(Math.max(0, Math.min(sb.getMax(), (SmartPrint.v(prefs, key) - min) / step)));
            sb.setOnSeekBarChangeListener(new android.widget.SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(android.widget.SeekBar b, int pr, boolean u) {
                    int v = min + pr * step;
                    val.setText(v + unit);
                    prefs.edit().putInt(key, v).apply();
                    upd[0].run();
                }
                @Override public void onStartTrackingTouch(android.widget.SeekBar b) { }
                @Override public void onStopTrackingTouch(android.widget.SeekBar b) { }
            });
            body.addView(sb);
        }
        body.setAlpha(sw.isChecked() ? 1f : 0.4f);
        sw.setOnCheckedChangeListener((b, on) -> { prefs.edit().putInt(flag, on ? 1 : 0).apply(); body.setAlpha(on ? 1f : 0.4f); upd[0].run(); });
        c.addView(body);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, px(10), 0, 0);
        parent.addView(c, lp);
    }

    private void renderModes(JSONObject d) {
        String mode = prefs.getString("speedMode", "normal");
        int speed = d == null ? 100 : (int) Math.round(d.optDouble("printSpeedAdjust", 100));
        for (int i = 0; i < bMode.length; i++) {
            if (bMode[i] == null) continue;
            boolean on = MODES[i].equals(mode);
            GradientDrawable mg = shape(on ? NeonViews.alpha(ACCENT, 0.16f) : i == 4 ? 0x26000000 : 0x00000000, 11);
            if (on) mg.setStroke(px(1.5f), ACCENT);
            bMode[i].setBackground(mg);
            bMode[i].setTextColor(on ? ACCENT : DIM);
            bMode[i].setShadowLayer(on ? px(6) : 0, 0, 0, NeonViews.alpha(ACCENT, 0.7f));
        }
        String h;
        switch (mode) {
            case "quiet": h = "Тише и аккуратнее, печать дольше."; break;
            case "fast": h = "Быстрее, но шумнее; на тонких деталях качество может упасть."; break;
            case "auto": h = "Приложение само меняет скорость: мелкие быстрые слои печатает медленнее, чтобы успевали остыть, длинные — быстрее. Нужно включённое слежение."; break;
            case "smart": h = smartSummary() + " ⚙ — настроить."
                    + (SmartPrint.status.isEmpty() ? "" : "\n" + SmartPrint.status); break;
            default: h = "Скорости как заданы в файле при нарезке.";
        }
        tvSpeedHint.setText("Сейчас " + speed + "%. " + h);
    }

    private void renderWatch() {
        ui.post(() -> renderOne(null));
        boolean on = prefs.getBoolean("watch", true);
        setTile(bWatch, "🔔", "Слежение", on ? "включено" : "выключено");
        bWatch.setBackground(shape(on ? T.okBg : T.btn, 14));
        bWatch.setTextColor(T.on(on ? T.okBg : T.btn));
    }

    private void toggleWatch() {
        boolean on = !prefs.getBoolean("watch", true);
        prefs.edit().putBoolean("watch", on).apply();
        renderWatch();
        if (on) ensureWatch();
        else if (WatchService.running) startService(new Intent(this, WatchService.class).setAction(WatchService.ACT_QUIT));
    }

    /** Что мешает слежению: служба, уведомления, экономия батареи, последний ответ принтера — и как исправить. */
    private void watchDialog() {
        boolean on = prefs.getBoolean("watch", true);
        boolean notif = android.os.Build.VERSION.SDK_INT < 33 || checkSelfPermission("android.permission.POST_NOTIFICATIONS") == android.content.pm.PackageManager.PERMISSION_GRANTED;
        android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
        boolean battery = android.os.Build.VERSION.SDK_INT < 23 || pm.isIgnoringBatteryOptimizations(getPackageName());
        long ok = prefs.getLong("watchOk", 0);
        String err = prefs.getString("watchErr", "");
        String when = ok == 0 ? "ещё не было" : new java.text.SimpleDateFormat("d MMM HH:mm:ss", new Locale("ru")).format(new java.util.Date(ok));
        StringBuilder m = new StringBuilder();
        m.append(on ? "✓ Включено" : "✗ Выключено").append("\n");
        m.append(WatchService.running ? "✓ Работает в фоне" : "✗ Сейчас не работает").append("\n");
        m.append(notif ? "✓ Уведомления разрешены" : "✗ Уведомления запрещены — вы ничего не увидите").append("\n");
        m.append(battery ? "✓ Батарея: без ограничений" : "✗ Телефон может усыплять слежение (экономия батареи)").append("\n");
        m.append("Последний ответ принтера: ").append(when);
        if (!err.isEmpty() && prefs.getLong("watchErrAt", 0) > ok) m.append("\nОшибка связи: ").append(err);
        m.append("\n\nСлежение работает всё время: ждёт начала печати (даже начатой с принтера), сообщает о паузе, ошибке и окончании, держит ваши температуры.");
        AlertDialog.Builder b = new AlertDialog.Builder(this).setTitle("🔔 Слежение").setMessage(m.toString())
                .setNegativeButton(on ? "Выключить" : "Включить", (d, w) -> toggleWatch());
        if (on && (!notif || !battery)) b.setPositiveButton("Исправить", (d, w) -> fixWatch(notif, battery));
        else if (on) b.setPositiveButton("Перезапустить", (d, w) -> { try { WatchService.start(this); toast("Слежение перезапущено"); } catch (Throwable e) { toast("Не запустилось: " + e.getMessage()); } });
        b.show();
    }

    private void fixWatch(boolean notif, boolean battery) {
        if (!notif && android.os.Build.VERSION.SDK_INT >= 33) {
            if (shouldShowRequestPermissionRationale("android.permission.POST_NOTIFICATIONS") || !askedNotif) { askedNotif = true; requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7); }
            else startActivity(new Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, getPackageName()));
        }
        if (!battery && android.os.Build.VERSION.SDK_INT >= 23) {
            try { startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName()))); }
            catch (Throwable e) { startActivity(new Intent(android.provider.Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)); }
            toast("Выберите «Разрешить». На Samsung ещё: Настройки → Батарея → Ограничения фона → убрать «Печать C5» из спящих");
        }
        try { WatchService.start(this); } catch (Throwable ignored) { }
    }

    /** Запустить фоновое слежение (оно само ждёт начала печати). */
    private void ensureWatch() {
        if (!prefs.getBoolean("watch", true) || WatchService.running || !configured()) return;
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            if (!askedNotif) { askedNotif = true; requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7); }
        }
        try { WatchService.start(this); } catch (Throwable ignored) { }
    }

    private boolean askedNotif;
    private TextView tvSub;

    // ------------------------------------------------------------------ настройки
    private boolean configured() {
        return !prefs.getString("ip", Defaults.IP).isEmpty() && !prefs.getString("sn", Defaults.SERIAL).isEmpty()
                && !prefs.getString("code", "").isEmpty();
    }

    private FfClient client() {
        return new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
    }

    private EditText field(LinearLayout l, String label, String value, String hint) {
        l.addView(text(label, 13, DIM, false));
        EditText e = new EditText(this);
        e.setText(value); e.setHint(hint); e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
        l.addView(e);
        return e;
    }

    private void settings() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        EditText ip = field(l, "IP-адрес принтера", prefs.getString("ip", Defaults.IP), "192.168.0.148");
        EditText sn = field(l, "Серийный номер", prefs.getString("sn", Defaults.SERIAL), "SN…");
        EditText code = field(l, "Код доступа (на экране принтера, режим LAN)", prefs.getString("code", ""), "8 символов");
        l.addView(text("Код вводится точно как на экране: большие и маленькие буквы различаются.", 12, DIM, false));
        l.addView(text("Настройки сами сохраняются копией в «Загрузки» (" + SettingsBackup.NAME + "). После переустановки нажмите «Восстановить» и выберите этот файл — вернутся принтер, код, мост, Telegram и остальное.", 12, DIM, false));
        new AlertDialog.Builder(this).setTitle("Принтер").setView(l)
                .setPositiveButton("Сохранить", (d, w) -> {
                    prefs.edit().putString("ip", ip.getText().toString().trim())
                            .putString("sn", sn.getText().toString().trim())
                            .putString("code", code.getText().toString().trim()).apply();
                    SettingsBackup.save(this);
                    last = null;
                    render(null, null);
                    poll();
                })
                .setNeutralButton("📂 Восстановить", (d, w) -> {
                    Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                    try { startActivityForResult(pick, RESTORE); } catch (Exception e) { toast("Нет приложения для выбора файла"); }
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ опрос состояния
    private volatile String lastErr = "", myIp = "?", portOk = "?", who = "";      // who — кто виноват в обрыве связи
    private volatile long whoAt;
    /** Связь пропала: Wi-Fi телефона, роутер или принтер? Отдельно от опроса — проверка идёт до 5 секунд. */
    private void askWho() {
        long now = android.os.SystemClock.uptimeMillis();
        if (now - whoAt < 12000) return;
        whoAt = now;
        final String ip = prefs.getString("ip", Defaults.IP).trim();
        side.execute(() -> {
            final String w = NetCheck.now(this, ip);
            ui.post(() -> { if (pollFails > 0) { who = w; render(null, null); } });
        });
    }
    private void probeNet() {
        android.net.Network wifi = null;
        try {
            android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
            String me = "нет Wi-Fi"; final String pr0 = prefs.getString("ip", Defaults.IP).trim(), pre0 = pr0.substring(0, pr0.lastIndexOf('.') + 1); boolean same = false;
            for (android.net.Network n : cm.getAllNetworks()) {
                android.net.NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                android.net.LinkProperties lp = cm.getLinkProperties(n);
                if (nc == null || lp == null || !nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)) continue;
                for (android.net.LinkAddress la : lp.getLinkAddresses()) if (la.getAddress() instanceof java.net.Inet4Address && !same) { me = la.getAddress().getHostAddress(); same = me.startsWith(pre0); wifi = n; }
            }
            myIp = me;
        } catch (Throwable e) { myIp = "?"; }
        try (java.net.Socket so = new java.net.Socket()) { if (wifi != null) wifi.bindSocket(so); so.connect(new java.net.InetSocketAddress(prefs.getString("ip", Defaults.IP).trim(), 8898), 2000); portOk = "открыт"; }
        catch (Throwable e) { portOk = "закрыт (" + e.getClass().getSimpleName() + ")"; }
    }
    /** Почему нет связи: где телефон, что с мостом через интернет, последняя ошибка. */
    private String netDiag() {
        Relay r = Relay.link;
        String where = Relay.away ? "вне дома" : "дома (" + (PhoneBridge.onWifi(this) ? "Wi-Fi" : "моб.") + ")";
        String rel = r == null ? "мост через интернет: не настроен (нет секрета из QR)" : "мост через интернет: " + r.state + (r.ready() ? (r.modern() ? ", готов" : ", готов, но мост старый — обновите «C5 Мост»") : ", мост не слышен");
        return where + " · " + rel + "\nпринтер " + prefs.getString("ip", Defaults.IP) + " · телефон " + myIp + " · порт 8898: " + portOk
                + (lastErr.isEmpty() ? "" : "\nошибка: " + lastErr);
    }
    private volatile int pollFails;
    private long findAt;
    /** Принтер не отвечает по сохранённому адресу (роутер выдал новый) — ищем его в домашней сети по порту 8898
     *  и проверяем серийным номером и кодом. Нашли — сохраняем новый адрес сами, ничего вводить не надо. */
    private void findPrinter() {
        long now = android.os.SystemClock.uptimeMillis();
        if (now - findAt < 120000) return;
        findAt = now;
        String sn = prefs.getString("sn", Defaults.SERIAL), code = prefs.getString("code", ""), old = prefs.getString("ip", Defaults.IP).trim();
        String me = null;
        try {
            android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
            for (android.net.Network n : cm.getAllNetworks()) {
                android.net.NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                if (nc == null || !nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)) continue;
                for (android.net.LinkAddress a : cm.getLinkProperties(n).getLinkAddresses())
                    if (a.getAddress() instanceof java.net.Inet4Address) me = a.getAddress().getHostAddress();
            }
        } catch (Throwable ignored) { }
        if (me == null) return;
        final String pre = me.substring(0, me.lastIndexOf('.') + 1);
        final String[] found = {null};
        java.util.concurrent.ExecutorService ex = java.util.concurrent.Executors.newFixedThreadPool(48);
        for (int i = 1; i < 255; i++) {
            final String ip = pre + i;
            if (ip.equals(old) || ip.equals(me)) continue;
            ex.execute(() -> {
                if (found[0] != null) return;
                try (java.net.Socket so = new java.net.Socket()) { so.connect(new java.net.InetSocketAddress(ip, 8898), 400); }
                catch (Throwable e) { return; }
                try { if (new FfClient(ip, sn, code).detail() != null) synchronized (found) { if (found[0] == null) found[0] = ip; } }
                catch (Throwable ignored) { }
            });
        }
        ex.shutdown();
        try { ex.awaitTermination(25, java.util.concurrent.TimeUnit.SECONDS); } catch (InterruptedException ignored) { }
        final String ip = found[0];
        if (ip == null) return;
        prefs.edit().putString("ip", ip).apply();
        try { PhoneBridge.config(this, ip, sn, code); } catch (Throwable ignored) { }
        pollFails = 0;
        ui.post(() -> { toast("Принтер нашёлся по новому адресу " + ip + " — сохранил"); if (bPrinter != null) recreate(); });
    }
    private volatile long lastOkAt;
    /** Связь пропала (два опроса подряд без ответа) — на экране старые данные. */
    private boolean stale() { return last != null && pollFails >= 2; }

    private int pollNo;
    private void poll() {
        if (!resumed || polling || !configured()) return;
        polling = true;
        final int no = ++pollNo;
        PhoneBridge.link(this);
        final FfClient c = client();
        if (last == null && pollFails == 0) side.execute(() -> { probeNet(); ui.post(() -> { if (last == null) render(null, null); }); });   // первый ответ ещё в пути — показать, что с сетью
        ui.postAtTime(() -> {                                     // ответа нет 40 с — бросить этот запрос и спросить заново
            if (no != pollNo || !polling) return;
            opros.shutdownNow(); opros = Executors.newSingleThreadExecutor();
            lastErr = "принтер молчал 40 с — спрашиваю заново"; pollFails++; polling = false; render(null, null); poll();
        }, "poll", android.os.SystemClock.uptimeMillis() + 40000);
        opros.execute(() -> {
            JSONObject d = null;
            Throwable err = null;
            String le = "";
            try { d = c.detail(10000); } catch (Throwable e) { err = e; le = e.getClass().getSimpleName() + ": " + e.getMessage(); }
            if (no != pollNo) return;
            lastErr = le;
            if (d == null) probeNet();
            final JSONObject fd = d;
            final Throwable fe = err;
            ui.post(() -> {
                if (no != pollNo || !polling) return;              // этот запрос уже бросили
                if (fd != null) { pollFails = 0; who = ""; lastOkAt = System.currentTimeMillis(); } else { pollFails++; askWho(); }
                if (fd == null && pollFails >= 3 && PhoneBridge.onWifi(this) && !Relay.away) side.execute(() -> { try { findPrinter(); } catch (Throwable ignored) { } });
                polling = false;
                if (fd != null) last = fd;
                render(fd, fe);
                ui.removeCallbacksAndMessages("poll");
                ui.postAtTime(this::poll, "poll", android.os.SystemClock.uptimeMillis() + (busy(last) ? 2500 : 5000));
            });
        });
    }

    /** Сушка пластика: выбор пластика и часов → инструкция → нагрев стола и камеры в фоне с таймером. */
    private void dryDialog() {
        if (DryService.on) {
            new AlertDialog.Builder(this).setTitle("🔥 Сушка идёт").setMessage(DryService.line.isEmpty() ? "Греется…" : DryService.line)
                    .setPositiveButton("Ок", null).setNegativeButton("Остановить", (d, w) -> { DryService.stop(this); toast("Сушка остановлена, нагрев выключен"); recreate(); }).show();
            return;
        }
        String[] items = new String[DryService.MODES.length];
        for (int i = 0; i < items.length; i++) {
            Object[] m = DryService.MODES[i];
            items[i] = m[0] + " — стол " + m[1] + "°, камера " + m[2] + "°, " + m[3] + " ч\n   " + m[4];
        }
        new AlertDialog.Builder(this).setTitle("🔥 Что сушим?").setItems(items, (d, w) -> {
            Object[] m = DryService.MODES[w];
            int def = (Integer) m[3];
            String[] hs = {def - 2 + " ч", def + " ч (обычно)", def + 3 + " ч (очень сырой: трещит, пузыри)"};
            int[] hv = {def - 2, def, def + 3};
            new AlertDialog.Builder(this).setTitle("Сколько сушить " + m[0] + "?").setItems(hs, (d2, w2) ->
                    new AlertDialog.Builder(this).setTitle("Перед стартом")
                            .setMessage("1. Опустите стол (Z вниз) — катушка до 7 см, не должна упираться в головки.\n"
                                    + "2. Под катушку — картон или сложенное полотенце (стол горячий, катушку может повести).\n"
                                    + "3. Влезет: лёжа — 1 катушка, стоя на ребре — 2–3.\n"
                                    + "4. Закройте дверцу и крышку. Ещё лучше — накрыть катушки картонной коробкой: внутри станет ~60°.\n"
                                    + "5. На середине переверните катушку.\n\n"
                                    + "Приложение держит нагрев (повторяет каждые 2 мин), показывает температуры в уведомлении и само всё выключит через "
                                    + hv[w2] + " ч. Если начнётся печать — нагрев не трогает.\n\nПосле: катушки сразу в пакет с застёжкой и силикагелем — PETG снова сыреет за 1–2 дня.")
                            .setPositiveButton("🔥 Начать", (d3, w3) -> { DryService.start(this, w, hv[w2]); toast("Сушка началась — ход в уведомлении"); recreate(); })
                            .setNegativeButton("Отмена", null).show()).show();
        }).show();
    }

    private static String status(JSONObject d) { return d == null ? "" : d.optString("status", "").toLowerCase(Locale.ROOT); }

    private static boolean busy(JSONObject d) {
        String s = status(d);
        return !(s.isEmpty() || s.equals("ready") || s.equals("completed") || s.equals("cancel") || s.equals("error"));
    }

    static String stateRu(JSONObject d) {
        String s = status(d);
        boolean job = !d.optString("printFileName", "").isEmpty();
        switch (s) {
            case "ready": return "Готов";
            case "printing": return d.optDouble("printDuration", 0) > 0 || d.optInt("printLayer", 0) > 0 ? "Печатает" : "Подготовка к печати";
            case "pause": case "paused": return "Пауза";
            case "pausing": return "Ставится на паузу…";
            case "cancel": case "cancelled": return "Печать отменена";
            case "canceling": return "Отменяется…";
            case "completed": return "Печать завершена";
            case "heating": return job ? "Нагрев перед печатью" : "Нагрев";
            case "downloading": return "Принимает файл…";
            case "unzipping": return "Распаковывает файл…";
            case "loading": return "Загрузка пластика";
            case "calibrate_doing": return "Калибровка";
            case "busy": return "Занят";
            case "error": return "Ошибка принтера";
            default: return s.isEmpty() ? "Нет данных" : s;
        }
    }

    /** Значения из отчёта можно показывать? (в момент приёма файла принтер отдаёт мусор) */
    private static boolean sane(JSONObject d) {
        double p = d.optDouble("printProgress", 0);
        return p >= 0 && p <= 1 && !(p != 0 && Math.abs(p) < 1e-12) && d.optDouble("printLayer", 0) < 100000
                && d.optDouble("printDuration", 0) < 30 * 86400.0;
    }

    private int queuePrompted = -1;                            // для какого стола очереди уже спросили

    /** Очередь столов: {всего, следующий номер (с 0), имя следующего}; null — очереди нет. */
    private Object[] queueNext() {
        try {
            JSONArray q = new JSONArray(prefs.getString("queue", "[]"));
            int i = prefs.getInt("queueIdx", 0);
            if (i >= q.length()) return null;
            return new Object[]{q.length(), i, q.getJSONObject(i).optString("name"), q.getJSONObject(i).optString("file")};
        } catch (Exception e) { return null; }
    }

    /** Печать запущена не из приложения (или до обновления) — взять граммы из файла, чтобы в конце была себестоимость. */
    private void costAdopt(JSONObject d) {
        String file = d.optString("printFileName", "");
        if (file.isEmpty() || file.equals(costSeen)) return;
        try {
            JSONObject o = new JSONObject(prefs.getString("costJob", "{}"));
            String f = o.optString("file", "").toLowerCase(Locale.ROOT), g = file.toLowerCase(Locale.ROOT);
            if (!f.isEmpty() && (f.startsWith(g) || g.startsWith(f))) { costSeen = file; return; }
        } catch (Exception ignored) { }
        List<String> m = new ArrayList<>(); List<Double> gr = new ArrayList<>();
        for (Slot x : slots(d)) {
            if (!x.has) continue;
            double[] g = filamentGrams(d, x.id, x.material);
            if (g != null && g[1] > 0.3) { m.add(x.material); gr.add(g[1]); }
        }
        if (m.isEmpty()) return;                                  // графика смен ещё нет — попробуем позже
        costSeen = file;
        double[] ga = new double[gr.size()]; for (int i = 0; i < ga.length; i++) ga[i] = gr.get(i);
        double p = d.optDouble("printProgress", 0); int du = (int) d.optDouble("printDuration", 0);
        int est = p > 0.02 ? (int) (du / p) : 0;
        Cost.remember(prefs, file, m.toArray(new String[0]), ga, est);
        prefs.edit().putInt("costDur", du).apply();
    }
    private String costSeen = "";
    private static final int RESTORE = 7311;
    private final android.widget.SeekBar[] oFanSb = new android.widget.SeekBar[2];
    private final TextView[] oFanTv = new TextView[2];
    private final boolean[] fanTouch = new boolean[2];
    private final long[] fanSetAt = new long[2];

    /** Печать завершена — показать себестоимость модели (один раз). */
    private void costDone(JSONObject d) {
        Cost.finish(prefs, d.optString("printFileName", ""), Math.max(prefs.getInt("costDur", 0), (int) d.optDouble("printDuration", 0)));
        if (!prefs.getBoolean("costShow", false)) return;
        prefs.edit().putBoolean("costShow", false).apply();
        new AlertDialog.Builder(this).setTitle("Готово — себестоимость").setMessage(prefs.getString("costLast", ""))
                .setPositiveButton("OK", null).setNeutralButton("Цены / история", (dd, w) -> Cost.edit(this, prefs, null)).show();
    }

    /** Прошлый стол допечатан — спросить про следующий (печать только после подтверждения: стол должен быть пустым). */
    private void queueAsk(boolean force) {
        Object[] n = queueNext();
        if (n == null) return;
        int idx = (int) n[1];
        if (!force && queuePrompted == idx) return;
        queuePrompted = idx;
        File f = new File((String) n[3]);
        if (!f.exists()) { prefs.edit().remove("queue").apply(); toast("Файлы очереди пропали — нарежьте столы заново"); return; }
        new AlertDialog.Builder(this).setTitle("Следующий стол: " + (idx + 1) + " из " + n[0])
                .setMessage("«" + n[2] + "»\n\nСнимите готовые детали со стола и подтвердите завершение на экране принтера. Потом нажмите «Печатать».")
                .setPositiveButton("▶ Печатать стол " + (idx + 1), (dd, w) -> {
                    prefs.edit().putInt("queueIdx", idx + 1).apply();
                    printDialog(f, (String) n[2], SliceInfo.read(f, (String) n[2]), null);
                })
                .setNeutralButton("Отменить очередь", (dd, w) -> { prefs.edit().remove("queue").remove("queueIdx").apply(); toast("Очередь отменена"); })
                .setNegativeButton("Позже", null).show();
    }

    private void render(JSONObject d, Throwable err) {
        if (!configured()) {
            tvState.setText("Принтер не настроен");
            tvState.setTextColor(WARN);
            tvFile.setText("Нажмите «Настройки» и введите IP, серийный номер и код доступа.");
        }
        if (err != null) {
            tvErr.setText(FfClient.explain(err));
            tvErr.setVisibility(View.VISIBLE);
            if (last == null) { tvState.setText("Нет связи"); tvState.setTextColor(BAD); tvDot.setBackground(shape(BAD, 6)); }
        } else if (d != null) tvErr.setVisibility(View.GONE);
        JSONObject s = d != null ? d : last;
        boolean has = s != null;
        String st = status(s);
        boolean printing = has && busy(s);
        boolean paused = st.equals("pause") || st.equals("paused");
        bPause.setEnabled(has && (paused || st.equals("printing")));
        bPause.setText(paused ? "Продолжить" : "Пауза");
        bStop.setEnabled(printing);
        if (bSuperPause != null) bSuperPause.setVisibility(View.GONE);
        bPause.setAlpha(bPause.isEnabled() ? 1f : 0.35f);
        bStop.setAlpha(bStop.isEnabled() ? 1f : 0.35f);
        bPause.setVisibility(printing ? View.VISIBLE : View.GONE);
        bStop.setVisibility(printing ? View.VISIBLE : View.GONE);
        bSend.setVisibility(printing ? View.GONE : View.VISIBLE);
        bCatalog.setVisibility(printing ? View.GONE : View.VISIBLE);
        bLight.setEnabled(has); bCam.setEnabled(has); bFiles.setEnabled(has);
        if (!has) { bar.setProgress(0); bar.setVisibility(View.GONE); tvProg.setText(""); tvPct.setText(""); if (oneMode) renderOne(null); return; }
        if (d == null) { if (oneMode) renderOne(null); return; }                 // связи нет — главный экран должен это показать
        int back = LivePrint.critDone(prefs, d, printing);                      // критичное место пройдено — прежняя скорость
        if (back > 0) send(c -> c.speed(back), "Критичное место пройдено — скорость " + back + "%");
        refreshLive(d, printing);

        tvSub.setText(d.optString("ipAddr", prefs.getString("ip", Defaults.IP)) + (d.optString("firmwareVersion", "").isEmpty() ? "" : " · прошивка " + d.optString("firmwareVersion", "")));
        boolean bad = st.equals("error") || !d.optString("errorCode", "").isEmpty();
        int sc = bad ? BAD : paused ? WARN : st.equals("ready") || st.equals("completed") ? OK : printing ? ACCENT : FG;
        tvState.setText(stateRu(d));
        tvState.setTextColor(bad || paused ? sc : FG);
        tvDot.setBackground(shape(sc, 6));
        String file = d.optString("printFileName", "");
        String ec = d.optString("errorCode", "");
        tvFile.setText((file.isEmpty() ? (st.equals("ready") ? "Можно отправлять файл" : "") : file) + (ec.isEmpty() ? "" : "\nКод ошибки принтера: " + ec + (CopyCheck.code(ec).isEmpty() ? "" : " — " + CopyCheck.code(ec)))
                + (printing && CopyWatch.copy() > 0 ? "\n✓ Копия на принтере целая" : ""));
        if (st.equals("completed")) tvFile.setText((file.isEmpty() ? "" : file + "\n") + "Снимите деталь и подтвердите завершение на экране принтера — до этого он не примет новый файл.");
        final String cw = cutLine = CopyWatch.step(this, prefs, d);             // на принтере бывает обрезанная копия файла
        if (!cw.isEmpty()) {
            tvState.setText(printing ? "Копия файла обрезана" : "Кончилась раньше времени"); tvState.setTextColor(BAD);
            tvFile.setText((file.isEmpty() ? "" : file + "\n") + "⚠ " + cap(cw));
            if (!cw.equals(cutShown) && alive()) {
                cutShown = cw;
                AlertDialog.Builder ab = new AlertDialog.Builder(this).setTitle(printing ? "⚠ " + CopyWatch.brief().split(":")[0] : "⚠ Печать кончилась раньше времени")
                        .setMessage(cap(cw)).setPositiveButton(printing ? "Остановить печать" : "Понятно", printing ? (dd, w) -> confirmStop() : null);
                if (printing) ab.setNegativeButton("Печатать этот кусок", null);
                ab.show();
            }
        }
        if (has && d != null && TempHold.any(prefs)) {                          // ваши температуры — держать до конца печати
            final JSONObject fd = d; final boolean act = printing; final FfClient fc = client();
            net.execute(() -> TempHold.enforce(prefs, fd, act, fc));
        }
        if (has && d != null && printing) {                                     // температура по катушке со склада: 10 мин максимум, дальше середина
            final JSONObject fd = d; final FfClient fc = client();
            net.execute(() -> Stock.enforce(prefs, fd, true, fc));
        }
        if (printing) artWasPrinting = true;
        else if (artWasPrinting && (st.equals("completed") || st.startsWith("cancel") || st.equals("error") || st.equals("ready"))) {
            artWasPrinting = false; ArtLog.finished(prefs, d.optString("printFileName", ""), st.equals("completed") && cw.isEmpty()); }
        Object[] qn = queueNext();
        if (qn != null) {
            tvFile.setText(tvFile.getText() + "\nВ очереди: стол " + ((int) qn[1] + 1) + " из " + qn[0] + (printing ? " — после этого" : " — нажмите сюда"));
            tvFile.setOnClickListener(v -> queueAsk(true));
            if (printing) { int du = (int) d.optDouble("printDuration", 0); if (du > prefs.getInt("costDur", 0)) prefs.edit().putInt("costDur", du).apply(); costAdopt(d); }
            if (!printing && st.equals("completed")) costDone(d);
            if (!printing && (st.equals("completed") || st.equals("ready"))) queueAsk(false);
        }

        boolean extruding = st.equals("printing") && d.optDouble("printDuration", 0) > 0;
        if (printing && sane(d) && (extruding || paused)) {
            double p = d.optDouble("printProgress", 0);
            bar.setVisibility(View.VISIBLE);
            bar.setProgress((int) Math.round(p * 1000));
            tvPct.setText(String.format(Locale.ROOT, "%.0f%%", p * 100));
            int dur = (int) d.optDouble("printDuration", 0);
            String t = "Слой " + d.optInt("printLayer", 0) + " из " + d.optInt("targetPrintLayer", 0) + " · идёт " + SliceInfo.hms(dur);
            if (p >= 0.02 && dur > 0) {
                int left = (int) (dur * (1 - p) / p);
                java.util.Calendar c = java.util.Calendar.getInstance();
                c.add(java.util.Calendar.SECOND, left);
                if (!CopyWatch.at().isEmpty()) t += "\n⚠ Оборвётся около " + CopyWatch.at();
                else t += "\nОсталось примерно " + SliceInfo.hms(left) + String.format(Locale.ROOT, " · закончит около %02d:%02d", c.get(java.util.Calendar.HOUR_OF_DAY), c.get(java.util.Calendar.MINUTE));
            }
            tvProg.setText(t);
            if (LivePrint.cur != null) LivePrint.cur.update(d);
        } else {
            bar.setVisibility(printing ? View.VISIBLE : View.GONE);
            bar.setProgress(0); tvPct.setText("");
            tvProg.setText(printing ? "Нагрев и подготовка — первый слой начнётся через несколько минут." : "");
        }
        renderModes(d);
        if (printing) ensureWatch();

        StringBuilder t = new StringBuilder();
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        if (nt != null) for (int i = 0; i < nt.length(); i++) {
            t.append("Сопло ").append(i + 1).append(":  ").append(Math.round(nt.optDouble(i, 0))).append("°");
            int tg = ntt == null ? 0 : (int) Math.round(ntt.optDouble(i, 0));
            if (tg > 0) t.append(" → ").append(tg).append("°");
            t.append("\n");
        }
        t.append("Стол:  ").append(Math.round(d.optDouble("platTemp", 0))).append("°");
        if (d.optDouble("platTargetTemp", 0) > 0) t.append(" → ").append(Math.round(d.optDouble("platTargetTemp", 0))).append("°");
        t.append("\nВоздух внутри:  ").append(Math.round(d.optDouble("chamberTemp", 0))).append("°");
        if (d.optString("doorStatus", "").equals("open")) t.append("\nДверца открыта");
        tvTemps.setText(t);
        bLight.setText(d.optString("lightStatus", "").equals("open") ? "Свет: включён" : "Свет: выключен");

        slotsRow.removeAllViews();
        for (Slot sl : slots(d)) {
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setGravity(Gravity.CENTER_HORIZONTAL);
            View dot = new View(this);
            GradientDrawable g = new HudFrame();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(sl.has ? color(sl.color, 0xFF777777) : 0x00000000);
            g.setStroke(px(2), T.stroke2);
            dot.setBackground(g);
            LinearLayout.LayoutParams dpn = new LinearLayout.LayoutParams(px(38), px(38));
            dpn.setMargins(0, px(4), 0, px(6));
            c.addView(dot, dpn);
            TextView n = text(sl.has ? (sl.material.isEmpty() ? "?" : sl.material) : "пусто", 13.5f, sl.has ? FG : DIM, sl.has);
            n.setGravity(Gravity.CENTER);
            c.addView(n);
            TextView k = text("слот " + sl.id, 11.5f, DIM, false);
            k.setGravity(Gravity.CENTER);
            c.addView(k);
            ToolTimeline.Info ti = toolInfo(d, sl.id);
            if (ti != null) {                                              // смены этого цвета: когда снова в работу и сколько осталось
                String pill;
                int bg, fg;
                if (ti.active) { pill = "▶ сейчас"; bg = 0xFF1E8E3E; fg = 0xFFFFFFFF; }
                else if (ti.left == 0) { pill = "✓ всё"; bg = T.seg; fg = DIM; }
                else { pill = ti.nextMin < 1 ? "⏱ вот-вот" : "⏱ " + ToolTimeline.shortText(ti.nextMin); bg = ti.nextMin < 3 ? 0xFFE8A33D : T.seg; fg = ti.nextMin < 3 ? 0xFF1A1A1A : FG; }
                TextView pv = text(pill, 11.5f, fg, true);
                pv.setGravity(Gravity.CENTER);
                pv.setPadding(px(8), px(3), px(8), px(3));
                pv.setBackground(shape(bg, 10));
                LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(-2, -2);
                pl.setMargins(0, px(6), 0, px(2));
                pl.gravity = Gravity.CENTER_HORIZONTAL;
                c.addView(pv, pl);
                TextView cnt = text("вкл. " + ti.done + " · ещё " + ti.left, 11, DIM, false);
                cnt.setGravity(Gravity.CENTER);
                c.addView(cnt);
                double[] gr = filamentGrams(d, sl.id, sl.material);                // пластик этого цвета: напечатано / ещё нужно
                if (gr != null && gr[1] > 0.05) {
                    FrameLayoutBar bar = new FrameLayoutBar(this, (float) Math.min(1, gr[0] / gr[1]), sl.has ? color(sl.color, 0xFF888888) : 0xFF888888, T.seg);
                    LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(px(64), px(6));
                    bl.setMargins(0, px(6), 0, px(2));
                    bl.gravity = Gravity.CENTER_HORIZONTAL;
                    c.addView(bar, bl);
                    TextView gt = text(String.format(Locale.ROOT, "%.0f г · ещё %.0f г", gr[0], Math.max(0, gr[1] - gr[0])), 11, FG, false);
                    gt.setGravity(Gravity.CENTER);
                    c.addView(gt);
                }
            } else if (busy(d) && sl.has && toolReady(d)) {
                TextView nu = text("не нужен", 11, DIM, false);
                nu.setGravity(Gravity.CENTER);
                nu.setPadding(0, px(6), 0, 0);
                c.addView(nu);
            }
            slotsRow.addView(c, new LinearLayout.LayoutParams(0, -2, 1));
        }
        renderHero(d);
        renderHeat(d);
        renderNeon(d);
        renderOne(d);
    }

    /** Смены сопла для слота: по копии печатаемого файла и привязке «пластик файла → слот». null — неизвестно. */
    private ToolTimeline.Info toolInfo(JSONObject d, int slotId) {
        if (d == null || !busy(d) || d.optDouble("printDuration", 0) <= 0) return null;
        ToolTimeline t = SmartPrint.timeline(this, prefs, d.optString("printFileName", ""));
        if (t == null) return null;
        int tool = -1;
        for (int k = 0; k < 4; k++) if (SmartPrint.slotOf(prefs, k) == slotId) tool = k;
        if (tool < 0) return null;
        ToolTimeline.Info[] all = t.at(d.optDouble("printProgress", 0), d.optDouble("printDuration", 0));
        return all[tool].used ? all[tool] : null;
    }

    /** Граммы пластика слота: {напечатано, всего по файлу}; null — неизвестно. */
    /** Пластик всей печати: сколько уже ушло и сколько ещё уйдёт (по всем слотам). */
    private String plasticLine(JSONObject d) {
        double used = 0, total = 0; boolean any = false;
        for (Slot x : slots(d)) {
            if (!x.has) continue;
            double[] g = filamentGrams(d, x.id, x.material);
            if (g == null) continue;
            used += g[0]; total += g[1]; any = true;
        }
        if (!any || total < 0.5) return "";
        return String.format(Locale.ROOT, "Пластик: потрачено %.0f г / осталось %.0f г (всего %.0f г)", used, Math.max(0, total - used), total);
    }

    private double[] filamentGrams(JSONObject d, int slotId, String mat) {
        if (d == null || !busy(d)) return null;
        ToolTimeline t = SmartPrint.timeline(this, prefs, d.optString("printFileName", ""));
        if (t == null) return null;
        int tool = -1;
        for (int k = 0; k < 4; k++) if (SmartPrint.slotOf(prefs, k) == slotId) tool = k;
        if (tool < 0) return null;
        float done = t.extruded(d.optDouble("printProgress", 0))[tool];
        return new double[]{ToolTimeline.grams(done, mat), ToolTimeline.grams(t.eTotal[tool], mat)};
    }

    /** Тонкая полоска «сколько из скольких» цветом катушки. */
    static final class FrameLayoutBar extends View {
        final float f; final int col, bg;
        final android.graphics.Paint pt = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
        FrameLayoutBar(android.content.Context c, float f, int col, int bg) { super(c); this.f = f; this.col = col; this.bg = bg; }
        @Override protected void onDraw(android.graphics.Canvas cv) {
            float h = getHeight(), w = getWidth(), r = h / 2;
            pt.setColor(bg); cv.drawRoundRect(0, 0, w, h, r, r, pt);
            pt.setColor(col); cv.drawRoundRect(0, 0, Math.max(h, w * f), h, r, r, pt);
        }
    }

    private boolean toolReady(JSONObject d) { return d != null && SmartPrint.timeline(this, prefs, d.optString("printFileName", "")) != null; }

    private static String hm(int sec) { return String.format(Locale.ROOT, "%02dч %02dм", sec / 3600, sec / 60 % 60); }

    /** Кольцо прогресса, время окончания, значок состояния. */
    private void renderHero(JSONObject d) {
        String st = status(d);
        boolean printing = busy(d), paused = st.equals("pause") || st.equals("paused");
        boolean bad = st.equals("error") || !d.optString("errorCode", "").isEmpty();
        boolean extruding = st.equals("printing") && d.optDouble("printDuration", 0) > 0;
        double p = d.optDouble("printProgress", 0);
        int dur = (int) d.optDouble("printDuration", 0);
        int from = bad ? 0xFFFF3D6E : paused ? 0xFFFFB238 : T.accent, to = bad ? 0xFFFF8A80 : paused ? 0xFFFFE08A : T.accent2;
        String file = d.optString("printFileName", "");
        int speed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));
        String eta = "", infoT;
        if (printing && sane(d) && (extruding || paused)) {
            String lay = d.optInt("printLayer") + " / " + d.optInt("targetPrintLayer") + " слой";
            String left = "считаю время…";
            if (p >= 0.02 && dur > 0) {
                int l = (int) (dur * (1 - p) / p);
                left = hm(l) + " осталось";
                java.util.Calendar c = java.util.Calendar.getInstance(), now = java.util.Calendar.getInstance();
                c.add(java.util.Calendar.SECOND, l);
                int dd = c.get(java.util.Calendar.DAY_OF_YEAR) - now.get(java.util.Calendar.DAY_OF_YEAR) + (c.get(java.util.Calendar.YEAR) - now.get(java.util.Calendar.YEAR)) * 365;
                String day = dd == 0 ? "сегодня" : dd == 1 ? "завтра" : String.format(Locale.ROOT, "%02d.%02d", c.get(java.util.Calendar.DAY_OF_MONTH), c.get(java.util.Calendar.MONTH) + 1);
                eta = String.format(Locale.ROOT, "Завершение: %s, %02d:%02d", day, c.get(java.util.Calendar.HOUR_OF_DAY), c.get(java.util.Calendar.MINUTE));
            }
            ring.set((float) p, String.format(Locale.ROOT, "%.0f%%", p * 100), lay, left, from, to, !paused);
            infoT = "Идёт " + hm(dur) + " · скорость " + speed + "%" + (paused ? "\nНа паузе" : "");
        } else if (printing) {
            ring.set(0.0f, "♨", "нагрев", "подготовка", from, to, true);
            infoT = "Первый слой начнётся через несколько минут";
        } else {
            ring.set(-1, bad ? "!" : "✓", stateRu(d), "", 0xFF29E39B, 0xFF29E39B, false);
            infoT = st.equals("completed") ? "Снимите деталь и подтвердите на экране принтера" : bad ? "Код ошибки: " + d.optString("errorCode", "") + (CopyCheck.code(d.optString("errorCode", "")).isEmpty() ? "" : "\n" + cap(CopyCheck.code(d.optString("errorCode", "")))) : "Можно отправлять файл";
        }
        tvHeroFile.setText(file.isEmpty() ? (st.equals("ready") ? "Принтер свободен" : stateRu(d)) : file.replaceAll("\\.(gcode|gx|3mf)$", ""));
        tvEta.setText(eta);
        tvEta.setVisibility(eta.isEmpty() ? View.GONE : View.VISIBLE);
        tvHeroInfo.setText(infoT);
        if (hBar != null) hBar.setProgress(printing && sane(d) ? (int) Math.round(p * 1000) : 0);
        int chip = bad ? 0xFFFF3D6E : paused ? 0xFFFFB238 : printing ? T.accent : 0xFF29E39B;
        tvChip.setText("● " + stateRu(d));
        tvChip.setTextColor(chip);
        GradientDrawable cg = shape(NeonViews.alpha(chip, 0.12f), 14);
        cg.setStroke(px(1), NeonViews.alpha(chip, 0.6f));
        tvChip.setBackground(cg);
        JSONArray nt = d.optJSONArray("nozzleTemps");
        StringBuilder t = new StringBuilder();
        if (nt != null) for (int i = 0; i < nt.length(); i++) t.append("С").append(i + 1).append(' ').append(Math.round(nt.optDouble(i))).append("°   ");
        t.append("Стол ").append(Math.round(d.optDouble("platTemp"))).append('°');
        tvTempsMini.setText(t);
        String ai = prefs.getString("aiLast", "");
        tvAiLast.setText("auto".equals(prefs.getString("speedMode", "")) && !ai.isEmpty() ? "Нейросеть: " + ai : "");
    }

    /** Термометры-кольца, катушки, свет на плитке камеры. */
    private void renderNeon(JSONObject d) {
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        int act = -1;
        double best = 0;
        if (ntt != null) for (int i = 0; i < Math.min(4, ntt.length()); i++) if (ntt.optDouble(i) > best) { best = ntt.optDouble(i); act = i; }
        boolean printing = busy(d);
        List<Integer> order = new ArrayList<>();
        if (act >= 0) order.add(act);
        for (int i = 0; i < 4 && order.size() < 3; i++) if (i != act) order.add(i);
        for (int g = 0; g < 3; g++) {
            int i = order.get(g);
            gaugeIdx[g] = i;
            float cur = nt == null ? 0 : (float) nt.optDouble(i, 0), tg = ntt == null ? 0 : (float) ntt.optDouble(i, 0);
            gauges[g].set("Сопло " + (i + 1), cur, tg, i == act && (printing || tg > 0));
        }
        gaugeIdx[3] = 4;
        float bt = (float) d.optDouble("platTargetTemp", 0);
        gauges[3].set("Стол", (float) d.optDouble("platTemp", 0), bt, bt > 0);

        boolean lightOn = d.optString("lightStatus", "").equals("open");
        tvLightPill.setText(lightOn ? "💡 Свет ●" : "💡 Свет ○");
        GradientDrawable lg = shape(lightOn ? NeonViews.alpha(T.accent, 0.30f) : 0x88000000, 14);
        if (lightOn) lg.setStroke(px(1), T.accent);
        tvLightPill.setBackground(lg);

        // расход катушек: остаток задаёт пользователь, израсходованное за печать вычитается по её окончании
        Stock.sync(prefs);
        String job = prefs.getString("spoolJob", "");
        SharedPreferences.Editor e = prefs.edit();
        if (!printing && !job.isEmpty()) {
            for (int id = 1; id <= 4; id++) {
                float used = prefs.getFloat("spoolUse_" + id, 0), g0 = prefs.getFloat("spoolG_" + id, -1);
                if (g0 >= 0 && used > 0) e.putFloat("spoolG_" + id, Math.max(0, g0 - used));
                e.remove("spoolUse_" + id);
            }
            e.remove("spoolJob");
        }
        List<Slot> sl = slots(d);
        for (int i = 0; i < 4; i++) {
            int id = i + 1;
            Slot s0 = null;
            for (Slot x : sl) if (x.id == id) s0 = x;
            boolean has = s0 != null && s0.has;
            int col = has ? color(s0.color, 0xFF888888) : 0xFF555555;
            String sig = has ? s0.material + "|" + s0.color : "-";               // катушку сменили — спросить, какая со склада
            String sig0 = prefs.getString("slotSig_" + id, "");
            if (!sig.equals(sig0)) {
                prefs.edit().putString("slotSig_" + id, sig).apply();
                if (!has) Stock.unlink(prefs, id);
                else if (!sig0.isEmpty() && resumed) { final int sid = id, sc = col; slotsRow.post(() -> Stock.askSlot(this, prefs, sid, sc, () -> { if (last != null) render(last, null); })); }
            }
            ToolTimeline.Info ti = toolInfo(d, id);
            boolean active = printing && (ti != null ? ti.active : act >= 0 && SmartPrint.slotOf(prefs, act) == id);
            double[] gr = has ? filamentGrams(d, id, s0.material) : null;
            if (printing && gr != null) { e.putFloat("spoolUse_" + id, (float) gr[0]); e.putString("spoolJob", d.optString("printFileName", "")); }
            float g0 = prefs.getFloat("spoolG_" + id, -1), full = prefs.getFloat("spoolFull_" + id, 1000);
            float left = g0 < 0 ? -1 : (float) Math.max(0, g0 - (printing && gr != null ? gr[0] : 0));
            float frac = left < 0 ? -1 : left / Math.max(1, full);
            spools[i].set(col, has, active, frac, T.accent);
            spMat[i].setText(has ? (s0.material.isEmpty() ? "?" : s0.material) : "пусто");
            spMat[i].setTextColor(has ? FG : DIM);
            spCol[i].setText(has ? NeonViews.colorName(col) : "слот " + id);
            if (active) {
                spBadge[i].setText("✓ сейчас");
                spBadge[i].setTextColor(0xFF05060E);
                spBadge[i].setBackground(shape(T.accent, 9));
            } else if (ti != null && ti.left > 0) {
                spBadge[i].setText(ti.nextMin < 1 ? "⏱ вот-вот" : "⏱ " + ToolTimeline.shortText(ti.nextMin));
                spBadge[i].setTextColor(ti.nextMin < 3 ? 0xFF05060E : FG);
                spBadge[i].setBackground(shape(ti.nextMin < 3 ? 0xFFFFB238 : 0x1AFFFFFF, 9));
            } else {
                spBadge[i].setText("слот " + id);
                spBadge[i].setTextColor(DIM);
                spBadge[i].setBackground(shape(0x10FFFFFF, 9));
            }
            if (left >= 0) {
                spBar[i].set(frac, has ? col : DIM);
                spLeft[i].setText(String.format(Locale.ROOT, "%.0f%% · %.0fм", frac * 100, left * metersPerGram(has ? s0.material : "")));
            } else if (gr != null && gr[1] > 0.05) {
                spBar[i].set((float) (gr[0] / gr[1]), has ? col : DIM);
                spLeft[i].setText(String.format(Locale.ROOT, "ещё %.0f г", Math.max(0, gr[1] - gr[0])));
            } else {
                spBar[i].set(0, col);
                spLeft[i].setText(has ? "остаток?" : "");
            }
            spLeft[i].setTextColor(active ? T.accent : DIM);
        }
        e.apply();
    }

    /** Метров прутка 1,75 мм в грамме: сечение 2,405 мм² × плотность. */
    private static double metersPerGram(String mat) {
        String m = mat.toUpperCase(Locale.ROOT);
        double rho = m.contains("PETG") ? 1.27 : m.contains("ABS") ? 1.04 : m.contains("ASA") ? 1.07 : m.contains("TPU") ? 1.21 : m.contains("PC") ? 1.20 : m.contains("PA") ? 1.14 : 1.24;
        return 1.0 / (2.405 * rho);
    }

    /** Остаток на катушке: вручную или «новая катушка». Израсходованное в печати вычитается само. */
    private void spoolDialog(int id) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        float g0 = prefs.getFloat("spoolG_" + id, -1), full = prefs.getFloat("spoolFull_" + id, 1000);
        l.addView(text("Слот " + id + ". Укажите, сколько пластика на катушке. После каждой печати приложение вычтет израсходованное (по файлу нарезки).", 13.5f, T.fg, false));
        EditText left = new EditText(this);
        left.setInputType(InputType.TYPE_CLASS_NUMBER);
        left.setHint("остаток, г");
        if (g0 >= 0) left.setText(String.valueOf(Math.round(g0)));
        l.addView(left);
        EditText fu = new EditText(this);
        fu.setInputType(InputType.TYPE_CLASS_NUMBER);
        fu.setHint("полная катушка, г (обычно 1000)");
        fu.setText(String.valueOf(Math.round(full)));
        l.addView(fu);
        new AlertDialog.Builder(this).setTitle("Катушка · слот " + id).setView(l)
                .setPositiveButton("Сохранить", (d, w) -> {
                    try {
                        float f = Float.parseFloat(fu.getText().toString().trim());
                        String ls = left.getText().toString().trim();
                        SharedPreferences.Editor e = prefs.edit().putFloat("spoolFull_" + id, Math.max(1, f));
                        if (ls.isEmpty()) e.remove("spoolG_" + id); else e.putFloat("spoolG_" + id, Float.parseFloat(ls));
                        e.remove("spoolUse_" + id).apply();
                    } catch (Exception ex) { toast("Нужны числа в граммах"); }
                    if (last != null) render(last, null);
                })
                .setNeutralButton("Новая катушка", (d, w) -> {
                    float f = prefs.getFloat("spoolFull_" + id, 1000);
                    prefs.edit().putFloat("spoolG_" + id, f).remove("spoolUse_" + id).apply();
                    if (last != null) render(last, null);
                })
                .setNegativeButton("Отмена", null).show();
    }

    private static int color(String hex, int def) {
        try { return Color.parseColor(hex.length() == 9 ? "#" + hex.substring(1, 7) : hex); } catch (Exception e) { return def; }
    }

    static class Slot { int id; boolean has; String material = "", color = ""; }
    private static SharedPreferences sp;

    /** Ручная замена пластика и цвета слота (то же, что в нарезке): поверх того, что сообщил принтер. */
    private static void override(Slot s) {
        if (sp == null) return;
        String oc = sp.getString("slotOv" + (s.id - 1), ""), om = sp.getString("slotMat" + (s.id - 1), "");
        if (!oc.isEmpty()) { s.color = oc; s.has = true; }
        if (!om.isEmpty()) { s.material = om; s.has = true; }
    }

    private void slotMenu(int i) {
        new AlertDialog.Builder(this).setTitle("Слот " + (i + 1))
                .setItems(new String[]{"🎨 Пластик и цвет", "🌡 Температура сопла", "⚖ Остаток катушки"}, (d, w) -> {
                    if (w == 0) slotEdit(i); else if (w == 1) editTemp(i); else spoolDialog(i + 1);
                }).show();
    }

    /** Какой пластик и цвет стоит в слоте — сразу с главного экрана; запоминается и идёт в нарезку. */
    private void slotEdit(int i) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(18), px(8), px(18), px(8));
        String pm = "PETG", pc = "";                                           // по умолчанию — то, что принтер сообщает о слоте (TPU, Silk и т.д.)
        try { for (Slot q : slots(last)) if (q.id == i + 1) { String m0 = q.material.toUpperCase(java.util.Locale.ROOT);
            for (String m : new String[]{"TPU", "PETG", "ABS", "ASA", "PLA"}) if (m0.contains(m)) { pm = m; break; }
            if (q.color != null && q.color.startsWith("#")) pc = q.color; } } catch (Throwable ignored) { }
        final String[] mat = {prefs.getString("slotMat" + i, pm)}, col = {prefs.getString("slotOv" + i, pc)};
        if (mat[0].isEmpty()) mat[0] = pm;
        TextView cur = text("", 15, T.fg, true);
        l.addView(cur);
        Runnable upd = () -> cur.setText("Сейчас: " + mat[0] + (col[0].isEmpty() ? "" : " · " + col[0]));
        android.widget.GridLayout mg = new android.widget.GridLayout(this);
        mg.setColumnCount(3);
        for (String m : new String[]{"PLA", "PETG", "ABS", "ASA", "TPU"}) {
            Button b = new Button(this); b.setText(m); b.setAllCaps(false); b.setTextSize(12);
            b.setOnClickListener(v -> { mat[0] = m; upd.run(); });
            android.widget.GridLayout.LayoutParams bl = new android.widget.GridLayout.LayoutParams(); bl.width = px(100); bl.height = px(46);
            mg.addView(b, bl);
        }
        l.addView(mg);
        android.widget.GridLayout cg = new android.widget.GridLayout(this);
        cg.setColumnCount(4);
        for (int k = 0; k < Spectrum.SPOOL_RGB.length; k++) {
            final String hex = String.format("#%06X", Spectrum.SPOOL_RGB[k] & 0xFFFFFF), name = Spectrum.SPOOL_NAMES[k];
            TextView c = text(name, 12, (Spectrum.SPOOL_RGB[k] & 0xFF) + ((Spectrum.SPOOL_RGB[k] >> 8) & 0xFF) > 300 ? 0xFF202124 : 0xFFFFFFFF, true);
            c.setGravity(Gravity.CENTER);
            GradientDrawable g = new HudFrame(); g.setColor(Spectrum.SPOOL_RGB[k]); g.setCornerRadius(px(10)); g.setStroke(px(1), 0x33000000);
            c.setBackground(g);
            c.setOnClickListener(v -> { col[0] = hex; upd.run(); });
            android.widget.GridLayout.LayoutParams lp = new android.widget.GridLayout.LayoutParams();
            lp.width = px(70); lp.height = px(40); lp.setMargins(px(3), px(3), px(3), px(3));
            cg.addView(c, lp);
        }
        l.addView(cg);
        upd.run();
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("Слот " + (i + 1) + " — что заправлено").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    SharedPreferences.Editor e = prefs.edit().putString("slotMat" + i, mat[0]);
                    if (!col[0].isEmpty()) e.putString("slotOv" + i, col[0]);
                    e.apply(); toast("Слот " + (i + 1) + ": " + mat[0] + " — запомнил, нарезка возьмёт это"); poll();
                })
                .setNeutralButton("Как в принтере", (d, w) -> { prefs.edit().remove("slotOv" + i).remove("slotMat" + i).remove("slotBrand" + i).apply(); poll(); })
                .setNegativeButton("Отмена", null).show();
    }

    /** Каталог, которому сказано, что сейчас заправлено. */
    private Intent katalog() {
        JSONArray a = new JSONArray();
        try { for (Slot s : slots(last)) a.put(new JSONObject().put("id", s.id).put("has", s.has).put("material", s.material).put("color", s.color)); } catch (Exception ignored) { }
        return new Intent(this, CatalogActivity.class).putExtra(CatalogActivity.EXTRA_SLOTS, a.toString());
    }

    private static List<Slot> slots(JSONObject d) {
        List<Slot> r = new ArrayList<>();
        JSONObject ms = d == null ? null : d.optJSONObject("matlStationInfo");
        JSONArray a = ms == null ? null : ms.optJSONArray("slotInfos");
        if (a != null) for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o == null) continue;
            Slot s = new Slot();
            Integer id = FfClient.asInt(o.opt("slotId"));
            s.id = id == null ? i + 1 : id;
            s.has = o.optBoolean("hasFilament", false);
            s.material = o.optString("materialName", "");
            s.color = o.optString("materialColor", "");
            override(s);
            r.add(s);
        }
        return r;
    }

    // ------------------------------------------------------------------ команды
    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    private interface Call { void run(FfClient c) throws Exception; }

    private void send(Call call, String done) {
        final FfClient c = client();
        net.execute(() -> {
            try {
                call.run(c);
                ui.post(() -> { if (done != null) toast(done); poll(); });
            } catch (Throwable e) { ui.post(() -> toast(FfClient.explain(e))); }
        });
    }

    private void pauseResume() {
        String st = status(last);
        boolean paused = st.equals("pause") || st.equals("paused");
        if (!paused && last != null && last.optDouble("printDuration", 0) <= 0 && last.optInt("printLayer", 0) <= 0) {
            toast("Пока идёт нагрев и калибровка, принтер паузу не выполняет. Нажмите ещё раз, когда начнётся печать.");
            return;
        }
        if (!paused) prefs.edit().putLong("pauseAsked", System.currentTimeMillis()).apply();
        send(c -> c.job(paused ? "continue" : "pause"), paused ? "Команда «продолжить» отправлена" : "Команда «пауза» отправлена — принтер остановится через несколько секунд");
    }

    // ------------------------------------------------------------------ супер-пауза и супер-старт
    /** Запомнить высоту, на которой стоит печать (по своему файлу), и остановить печать. */
    private void superPause() {
        JSONObject d = last;
        if (d == null || !busy(d)) { toast("Сейчас ничего не печатается"); return; }
        final int reported = d.optInt("printLayer", 0);
        final double progress = d.optDouble("printProgress", 0);
        final String fn = d.optString("printFileName", "");
        File lp0 = new File(getFilesDir(), "lastprint.gcode");
        if (!lp0.exists() || !fn.equals(prefs.getString("lastPrintName", ""))) lp0 = new File(new File(getFilesDir(), "sliced"), fn);   // нарезано здесь
        final File lp = lp0;
        boolean sceneOk = SliceInfo.safeName(Scene.output(new File(getFilesDir(), "scene"))).equals(fn);
        if (!lp.exists() || !sceneOk) {
            new AlertDialog.Builder(this).setTitle("Супер-пауза для этой печати недоступна")
                    .setMessage("Для продолжения нужен сохранённый стол нарезки (деталь, место, цвета). Он сохраняется при нарезке в версии 4.4 и новее — "
                            + "«" + fn + "» нарезан раньше" + (lp.exists() ? "" : " или не на телефоне") + ".\n\nПечать не останавливаю — пусть допечатается. "
                            + "Следующие файлы, нарезанные в приложении, можно будет ставить на супер-паузу.")
                    .setPositiveButton("Понятно", null).show();
            return;
        }
        work.execute(() -> {
            try {
                List<Double> zs = Resume.layerZ(lp);
                // слой: как сообщает принтер; если не сообщает (старые файлы) — по доле пройденного файла
                boolean est = reported < 1;
                int layer = est ? Resume.layerAt(lp, progress) + 1 : reported;
                if (layer < 2) { ui.post(() -> toast("Печать только началась — проще остановить и начать заново")); return; }
                int idx = Math.min(layer, zs.size()) - 1;                 // слой, на котором стоим, печатается заново
                double z = zs.get(idx);
                try { java.nio.file.Files.copy(lp.toPath(), new File(getFilesDir(), "superprint.gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING); }
                catch (Exception ignored) { }
                boolean tower = Resume.towerBelow(lp, z);
                ui.post(() -> new AlertDialog.Builder(this).setTitle("⏸⏸ Супер-пауза")
                        .setMessage(String.format(Locale.ROOT, "Печать остановится на слое %s%d из %d (высота %.2f мм). Модель останется на столе.\n\n"
                                + "Не снимайте и не сдвигайте её. Потом: «Супер-старт» → выбрать головку (другой цвет) или перекрасить → нарезать → печатать.%s", est ? "≈" : "", layer, zs.size(), z,
                                est ? "\n\nПринтер не сообщает номер слоя для этого файла — слой посчитан по пройденной части файла. "
                                        + "Перед супер-стартом можно поправить на ±слой: измерьте высоту модели линейкой." : ""))
                        .setPositiveButton("Остановить и запомнить", (dd, w) -> {
                            prefs.edit().putFloat("superZ", (float) z).putInt("superLayer", layer).putString("superName", fn).putBoolean("superEst", est)
                                    .putBoolean("superTower", tower).putLong("superAt", System.currentTimeMillis()).apply();
                            send(c -> c.job("cancel"), String.format(Locale.ROOT, "Супер-пауза: остановлено на %.2f мм. Продолжить — «▶▶ Супер-старт» на главном экране", z));
                            updateSuper();
                        })
                        .setNegativeButton("Отмена", null).show());
            } catch (Throwable e) { ui.post(() -> toast("Не получилось прочитать файл печати: " + e.getMessage())); }
        });
    }

    private void updateSuper() {
        if (bSuper == null) return;
        bSuper.setText(hasSuper() ? String.format(Locale.ROOT, "▶▶  Супер-старт\nс %.1f мм — готово", prefs.getFloat("superZ", 0)) : "▶▶  Супер-старт\nнет паузы");
        bSuper.setAlpha(hasSuper() ? 1f : 0.55f);
    }

    private boolean hasSuper() { return prefs.getFloat("superZ", -1) >= 0; }

    private void superStart() {
        if (!hasSuper()) {
            new AlertDialog.Builder(this).setTitle("▶▶ Супер-старт").setMessage("Сохранённой паузы нет.\n\nВо время печати нажмите «⏸⏸ Супер-пауза» (под кнопками «Пауза» и «Стоп») — "
                    + "приложение запомнит высоту и остановит печать. Потом здесь можно продолжить с того же места, перекрасив или поменяв настройки.").setPositiveButton("Понятно", null).show();
            return;
        }
        final float z = prefs.getFloat("superZ", -1);
        final int layer = prefs.getInt("superLayer", 0);
        String name = prefs.getString("superName", "");
        String scene = Scene.output(new File(getFilesDir(), "scene"));
        boolean match = !scene.isEmpty() && SliceInfo.safeName(scene).equals(name);
        AlertDialog.Builder b = new AlertDialog.Builder(this).setTitle("▶▶ Супер-старт")
                .setNegativeButton("Забыть паузу", (d, w) -> { prefs.edit().remove("superZ").apply(); updateSuper(); toast("Супер-пауза забыта"); });
        if (!match) {
            b.setMessage(String.format(Locale.ROOT, "Остановлено на слое %d (%.2f мм), файл «%s».\n\nНо этот файл нарезан не на телефоне (или стол с тех пор нарезали заново), "
                    + "поэтому продолжение не собрать: нужна та же деталь на том же месте.", layer, z, name)).setPositiveButton("Понятно", null).show();
            return;
        }
        final int[] L = {layer};
        final double[] Z = {z};
        List<Double> zs0 = new ArrayList<>();
        try { zs0 = Resume.layerZ(new File(getFilesDir(), "superprint.gcode")); } catch (Exception ignored) { }
        final List<Double> zs = zs0;
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(px(20), px(8), px(20), 0);
        TextView msg = text("", 14.5f, T.fg, false);
        Runnable upd = () -> msg.setText(String.format(Locale.ROOT, "Продолжить «%s» со слоя %d (%.2f мм).\n\nОткроется нарезка того же стола: детали стоят на месте, "
                + "можно перекрасить по фото, поменять цвета и настройки. Ниже %.2f мм ничего печататься не будет.%s", name, L[0], Z[0], Z[0],
                prefs.getBoolean("superEst", false) ? "\n\nСлой посчитан примерно. Измерьте высоту модели и поправьте кнопками." : ""));
        upd.run();
        box.addView(msg);
        if (!zs.isEmpty()) {
            LinearLayout adj = new LinearLayout(this);
            for (int dl : new int[]{-5, -1, 1, 5}) {
                Button bb = new Button(this);
                bb.setText((dl > 0 ? "+" : "−") + Math.abs(dl) + " сл.");
                bb.setAllCaps(false);
                bb.setOnClickListener(v -> {
                    L[0] = Math.max(1, Math.min(zs.size(), L[0] + dl));
                    Z[0] = zs.get(L[0] - 1);
                    prefs.edit().putFloat("superZ", (float) Z[0]).putInt("superLayer", L[0]).apply();
                    upd.run();
                });
                adj.addView(bb, new LinearLayout.LayoutParams(0, -2, 1));
            }
            box.addView(adj);
        }
        box.addView(text("Дальше печатать:", 14, T.dim, true));
        final int[] tool = {-1};
        android.widget.RadioGroup rg = new android.widget.RadioGroup(this);
        String[] tn = {"как было (те же головки)", "головкой 1", "головкой 2", "головкой 3", "головкой 4"};
        List<Slot> sl0 = slots(last);
        for (int k = 0; k < tn.length; k++) {
            android.widget.RadioButton rb = new android.widget.RadioButton(this);
            String extra = "";
            if (k > 0) for (Slot s0 : sl0) if (s0.id == k && s0.has) extra = " · " + s0.material;
            rb.setText(tn[k] + extra);
            rb.setId(1000 + k);
            final int kk = k;
            rb.setOnClickListener(v -> tool[0] = kk - 1);
            rg.addView(rb);
        }
        rg.check(1000);
        box.addView(rg);
        b.setView(box)
                .setPositiveButton("Открыть нарезку", (d, w) -> {
                    Intent i = new Intent(this, SliceActivity.class).putExtra(SliceActivity.EXTRA_RESUME_Z, Z[0]).putExtra(SliceActivity.EXTRA_RESUME_TOOL, tool[0])
                            .putExtra(SliceActivity.EXTRA_RESUME_LAYER, L[0]).putExtra(SliceActivity.EXTRA_NO_TOWER, !prefs.getBoolean("superTower", false));
                    List<Slot> sl = slots(last);
                    String[] mats = new String[4], cols = new String[4];
                    for (Slot s0 : sl) if (s0.id >= 1 && s0.id <= 4) { mats[s0.id - 1] = s0.has ? s0.material : null; cols[s0.id - 1] = s0.has ? s0.color : null; }
                    i.putExtra(SliceActivity.EXTRA_MATS, mats).putExtra(SliceActivity.EXTRA_COLORS, cols);
                    startActivityForResult(i, SLICE);
                }).show();
    }

    private void confirmStop() {
        new AlertDialog.Builder(this).setTitle("Остановить печать?")
                .setMessage("Печать отменится полностью.")
                .setPositiveButton("Остановить", (d, w) -> send(c -> c.job("cancel"), "Команда «стоп» отправлена"))
                .setNeutralButton("🏁 Закончить с ободом", (d, w) -> finishRim())
                .setNegativeButton("Не останавливать", null).show();
    }

    /** «Закончить с ободом»: остановить и сразу допечатать сверху гладкий крепкий обод (4 слоя) тем же цветом. */
    private void finishRim() {
        JSONObject d = last;
        if (d == null || !busy(d)) { toast("Сейчас ничего не печатается"); return; }
        final int reported = d.optInt("printLayer", 0);
        final double progress = d.optDouble("printProgress", 0);
        final String fn = d.optString("printFileName", "");
        File lp0 = new File(getFilesDir(), "lastprint.gcode");
        if (!lp0.exists() || !fn.equals(prefs.getString("lastPrintName", ""))) lp0 = new File(new File(getFilesDir(), "sliced"), fn);
        final File lp = lp0;
        if (!lp.exists()) {
            new AlertDialog.Builder(this).setTitle("Обод для этой печати недоступен")
                    .setMessage("Файл «" + fn + "» отправлен не с этого телефона — не знаю форму края. Печать не останавливаю.")
                    .setPositiveButton("Понятно", null).show();
            return;
        }
        final File rim = new File(getFilesDir(), "obod.gcode");
        final String rimName = SliceInfo.safeName(fn.replaceAll("(_obod)?\\.gcode(\\.3mf)?$", "") + "_obod.gcode");
        work.execute(() -> {
            try {
                List<Double> zs = Resume.layerZ(lp);
                boolean est = reported < 1;
                int layer = est ? Resume.layerAt(lp, progress) + 1 : reported;
                if (layer < 3) { ui.post(() -> toast("Печать только началась — обод ставить не на что")); return; }
                double z = zs.get(Math.min(layer, zs.size()) - 1);
                double sec = Resume.rim(lp, rim, z, 4);
                ui.post(() -> new AlertDialog.Builder(this).setTitle("🏁 Закончить с ободом")
                        .setMessage(String.format(Locale.ROOT, "Остановлю на слое %s%d из %d (%.1f мм) и сразу допечатаю сверху гладкий обод: 4 слоя, "
                                + "кольца от внутренней стороны стенки до середины зубцов, тем же цветом. Около %d мин вместе с нагревом.\n\n"
                                + "Деталь не трогайте. Если принтер после остановки попросит подтверждение на экране — нажмите его, обод запустится сам.",
                                est ? "≈" : "", layer, zs.size(), z, Math.max(1, Math.round(sec / 60))))
                        .setPositiveButton("Остановить и сделать обод", (dd, w) -> rimRun(rim, rimName))
                        .setNegativeButton("Отмена", null).show());
            } catch (Throwable e) { ui.post(() -> toast("Обод не построить: " + e.getMessage())); }
        });
    }

    private void rimRun(File rim, String rimName) {
        final FfClient c = client();
        toast("Останавливаю печать — потом сразу обод");
        net.execute(() -> {
            try { c.job("cancel"); } catch (Throwable e) { ui.post(() -> toast("Стоп не дошёл: " + FfClient.explain(e))); return; }
            long until = System.currentTimeMillis() + 180_000;
            boolean ready = false;
            while (System.currentTimeMillis() < until && !ready) {
                try { Thread.sleep(3000); } catch (InterruptedException e) { return; }
                try { ready = c.detail().optString("status", "").toLowerCase(Locale.ROOT).equals("ready"); } catch (Throwable ignored) { }
            }
            JSONArray maps = null;
            try { maps = new JSONArray(prefs.getString("printMaps", "[]")); } catch (Throwable ignored) { }
            final JSONArray m = maps;
            final boolean ok = ready;
            ui.post(() -> {
                if (ok) start(rim, rimName, false, false, false, m);
                else new AlertDialog.Builder(this).setTitle("Принтер ещё не готов")
                        .setMessage("Печать остановлена, но принтер не перешёл в «готов». Подтвердите остановку на его экране и нажмите «Допечатать обод». Деталь не снимайте.")
                        .setPositiveButton("Допечатать обод", (d, w) -> start(rim, rimName, false, false, false, m))
                        .setNegativeButton("Без обода", null).show();
            });
        });
    }

    private void toggleLight() {
        boolean on = last != null && last.optString("lightStatus", "").equals("open");
        send(c -> c.light(!on), null);
    }

    // ------------------------------------------------------------------ камера (MJPEG, принтер отдаёт её только одному зрителю)
    private String camUrl() {
        String url = last == null ? "" : last.optString("cameraStreamUrl", "");
        return url.isEmpty() ? "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream" : url;
    }

    private boolean camOn, camWanted = true;
    private int camFrames;
    private long camFpsAt;
    private final Runnable camRetry = () -> { if (resumed && camWanted && !camOn) startCam(); };

    private void startCam() {
        if (cam == null) return;
        String url = camUrl();
        camHolder.setVisibility(View.VISIBLE);
        if (camHint != null) { camHint.setText("Камера подключается…"); camHint.setVisibility(View.VISIBLE); }
        bCam.setText("📷 выкл");
        camOn = true;
        ui.removeCallbacks(camRetry);
        applySharp();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        final BitmapFactory.Options opt = new BitmapFactory.Options();
        camFrames = 0; camFpsAt = android.os.SystemClock.uptimeMillis();
        CameraHub.watch(url, new CameraHub.Listener() {
            private volatile boolean busyDecode;
            @Override public void onFrame(byte[] jpg) {
                camFrames++;
                if (busyDecode) return;                       // экран не успевает — пропускаем кадр, а не копим задержку
                busyDecode = true;
                final Bitmap bm = BitmapFactory.decodeByteArray(jpg, 0, jpg.length, opt);
                ui.post(() -> {
                    if (camOn && bm != null) {
                        cam.setImageBitmap(bm);
                        if (camHint != null) camHint.setVisibility(View.GONE);
                        long now = android.os.SystemClock.uptimeMillis();
                        if (now - camFpsAt >= 1000) {
                            if (tvLive != null) tvLive.setText(String.format(Locale.ROOT, "● LIVE · %.0f к/с", camFrames * 1000.0 / (now - camFpsAt)));
                            camFrames = 0; camFpsAt = now;
                        }
                    }
                    busyDecode = false;
                });
            }
            @Override public void onError(Throwable e) {
                ui.post(() -> {
                    if (!camOn) return;
                    stopCam();
                    if (camHint != null) camHint.setText("Камера недоступна — пробую снова…\n(её может держать другое приложение)");
                    if (resumed && camWanted) ui.postDelayed(camRetry, 5000);
                });
            }
        });
        camThread = Thread.currentThread();                    // признак «камера включена» для кнопки
        if (tvLive != null) tvLive.setText("● LIVE");
    }

    /** Двойное нажатие: камера на весь экран (зум, запись, перемотка кадров, слоумо). */
    private void openCam() {
        Intent i = new Intent(this, CamActivity.class).putExtra("url", camUrl())
                .putExtra("light", last != null && last.optString("lightStatus", "").equals("open"));
        startActivity(i);
    }


    /** «Чётче»: больше контраста и насыщенности — деталь лучше видно на тёмном кадре. Сам кадр камеры лучше не станет. */
    private void applySharp() {
        boolean on = prefs.getBoolean("sharp", true);
        if (on) {
            float c = 1.35f, t = (1 - c) * 128 + 12;
            android.graphics.ColorMatrix m = new android.graphics.ColorMatrix(new float[]{c, 0, 0, 0, t, 0, c, 0, 0, t, 0, 0, c, 0, t, 0, 0, 0, 1, 0});
            android.graphics.ColorMatrix sat = new android.graphics.ColorMatrix();
            sat.setSaturation(1.25f);
            m.preConcat(sat);
            cam.setColorFilter(new android.graphics.ColorMatrixColorFilter(m));
        } else cam.clearColorFilter();
        bSharp.setText(on ? "✨ вкл" : "✨ выкл");
    }

    private void stopCam() {
        camOn = false;
        camThread = null;
        CameraHub.unwatch();
        if (camHint != null) { camHint.setText(camWanted ? "Камера подключается…" : "📷  Нажмите, чтобы включить камеру"); camHint.setVisibility(View.VISIBLE); }
        if (tvLive != null) tvLive.setText("○ КАМЕРА");
        cam.setImageBitmap(null);
        bCam.setText("📷");
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    // ------------------------------------------------------------------ таймлапс и слежение камерой
    private void renderExtras() {
        ui.post(() -> renderOne(null));
        setTile(bLapse, "🎞", "Таймлапс", prefs.getBoolean("lapse2", true) ? "включён" : "выключен");
        bLapse.setBackground(shape(prefs.getBoolean("lapse2", true) ? T.okBg : T.btn, 14));
        bLapse.setTextColor(T.on(prefs.getBoolean("lapse2", true) ? T.okBg : T.btn));
        setTile(bRef, "📸", "Пустой стол", prefs.getString("bedRef", "").isEmpty() ? "снимок не сделан" : "снимок сохранён");
        boolean ai = prefs.getBoolean("aiOn", true) && !prefs.getString("aiKey", "").isEmpty();
        boolean noKey = prefs.getBoolean("aiOn", true) && prefs.getString("aiKey", "").isEmpty();
        setTile(bAi, "🤖", "ИИ-слежение", noKey ? "нужен ключ — нажмите" : ai ? "каждые " + (prefs.getInt("aiSec", 60) < 60 ? prefs.getInt("aiSec", 60) + " с" : prefs.getInt("aiSec", 60) / 60 + " мин") : "выключено");
        bAi.setBackground(shape(ai ? T.okBg : T.btn, 14));
        bAi.setTextColor(T.on(ai ? T.okBg : T.btn));
        setTile(bDesk, "💻", "Ноутбук-мост", prefs.getString("deskIp", "").isEmpty() ? "не подключён" : prefs.getString("deskName", "подключён"));
        String c2 = Cam2.url(this);
        setTile(bCam2, "📹", "Доп. камера", c2.isEmpty() ? "не подключена" : "подключена");
        boolean ag = prefs.getBoolean("agentOn", false);
        setTile(bAgent, "🧠", "ИИ-агент", !ag ? "выключен" : "брак — пауза, цвет — сам");
        bAgent.setBackground(shape(ag ? T.okBg : T.btn, 14));
        bAgent.setTextColor(T.on(ag ? T.okBg : T.btn));
    }

    // ------------------------------------------------------------------ ИИ-агент
    private void agentSettings() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        boolean verified = prefs.getBoolean("superVerified", false);
        l.addView(text("Агент смотрит в камеры (принтера и дополнительную) и сверяет печать с задуманным: с картинкой нарезки и фото, "
                + "по которому красили. Ищет брак и не тот цвет или рисунок. Следит за параметрами: если стол или сопла "
                + "без вас остыли или нагрелись не так, как в файле, — возвращает как надо и сообщает.\n\n"
                + "Как решает:\n"
                + "• Брак (лапша, отрыв, ком, печать в воздухе) — критично: сразу пауза и уведомление с кнопками «Продолжить», «Стоп».\n"
                + "• Цвет не тот — не критично: только уведомление, печать идёт. Кнопки «Исправить сейчас» и «Оставить так». "
                + "Если 5 минут нет ответа: нужный пластик заправлен в другое сопло — сам ставит супер-паузу, перекладывает цвета по соплам, "
                + "перенарезает и продолжает с того же слоя; нужного пластика нет — ещё одно уведомление, печать не трогает, "
                + "цвет на этой печати больше не проверяет.\n\n"
                + "Нужен ключ ИИ (тот же, что для «ИИ-слежения»). Каждая проверка тратит запрос из лимита.", 13, T.fg, false));
        final CheckBox on = new CheckBox(this);
        on.setText("Включить агента");
        on.setChecked(prefs.getBoolean("agentOn", false));
        l.addView(on);
        final CheckBox guard = new CheckBox(this);
        guard.setText("Следить за температурами и возвращать как в файле");
        guard.setChecked(prefs.getBoolean("agentGuard", true));
        l.addView(guard);
        l.addView(text("Смотреть каждые", 13, DIM, false));
        final Spinner every = new Spinner(this);
        final int[] secs = {60, 120, 300};
        ArrayAdapter<String> ae = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"1 минуту", "2 минуты", "5 минут"});
        ae.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        every.setAdapter(ae);
        for (int i = 0; i < secs.length; i++) if (secs[i] == prefs.getInt("agentSec", 120)) every.setSelection(i);
        l.addView(every);
        final CheckBox auto = new CheckBox(this);
        auto.setText("Если я не отвечаю — исправлять самому (супер-пауза, перенарезка, продолжение)");
        auto.setChecked(verified && prefs.getBoolean("agentAuto", false));
        auto.setEnabled(verified);            // цвет теперь исправляется сам всегда (см. текст выше) — флажок не показываю
        l.addView(text("При браке напомнить, если не отвечаю, через", 13, DIM, false));
        final Spinner wait = new Spinner(this);
        final int[] mins = {5, 10, 20, 30};
        ArrayAdapter<String> aw = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"5 минут", "10 минут", "20 минут", "30 минут"});
        aw.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        wait.setAdapter(aw);
        for (int i = 0; i < mins.length; i++) if (mins[i] == prefs.getInt("agentWait", 10)) wait.setSelection(i);
        l.addView(wait);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("🧠 ИИ-агент").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    if (on.isChecked() && prefs.getString("aiKey", "").isEmpty()) { toast("Сначала введите ключ ИИ (Google или Claude) в «ИИ-слежение»"); aiSettings(); return; }
                    prefs.edit().putBoolean("agentOn", on.isChecked()).putBoolean("agentGuard", guard.isChecked())
                            .putInt("agentSec", secs[every.getSelectedItemPosition()]).putBoolean("agentAuto", auto.isChecked() && auto.isEnabled())
                            .putInt("agentWait", mins[wait.getSelectedItemPosition()]).apply();
                    deskSync();
                    if (on.isChecked() && !prefs.getBoolean("watch", true)) { prefs.edit().putBoolean("watch", true).apply(); renderWatch(); }
                    renderExtras();
                    ensureWatch();
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ ноутбук-мост
    /** Всё, что нужно мосту: принтер, Telegram, Claude, агент, доп. камера. */
    private JSONObject deskSettingsJson(String tgToken) {
        JSONObject o = new JSONObject();
        try {
            o.put("ip", prefs.getString("ip", Defaults.IP).trim()).put("sn", prefs.getString("sn", Defaults.SERIAL)).put("code", prefs.getString("code", ""))
                    .put("aiKey", prefs.getString("aiKey", "")).put("aiModel", AiWatch.model(prefs.getString("aiModel", ""), prefs.getString("aiKey", "")))
                    .put("agentOn", prefs.getBoolean("agentOn", false)).put("agentGuard", prefs.getBoolean("agentGuard", true))
                    .put("agentSec", prefs.getInt("agentSec", 120)).put("agentAuto", prefs.getBoolean("agentAuto", false))
                    .put("agentWait", prefs.getInt("agentWait", 10)).put("superVerified", prefs.getBoolean("superVerified", false))
                    .put("cam2Url", Cam2.url(this));
            if (tgToken != null && !tgToken.isEmpty()) o.put("tgToken", tgToken).put("tgChat", 0);
        } catch (Exception ignored) { }
        return o;
    }

    /** Отправить текущие настройки на уже привязанный ноутбук (после изменения агента, камеры и т.п.). */
    private void deskSync() {
        String ip = prefs.getString("deskIp", ""), tok = prefs.getString("deskToken", "");
        if (ip.isEmpty()) return;
        side.execute(() -> { try { Desk.pair(ip, "", tok, deskSettingsJson(null)); } catch (Throwable ignored) { } });
    }

    private void deskSettings() {
        String ip = prefs.getString("ip", Defaults.IP).trim();
        int dot = ip.lastIndexOf('.');
        if (dot < 0) { toast("Сначала укажите адрес принтера — по нему найду домашнюю сеть"); return; }
        String prefix = ip.substring(0, dot + 1);
        final AlertDialog wait = new AlertDialog.Builder(this).setMessage("Ищу ноутбук-мост в сети " + prefix + "*…\n(на ноутбуке должен быть запущен Start_Most.cmd)").setCancelable(false).show();
        side.execute(() -> {
            List<Desk.Found> fs = Desk.find(prefix);
            ui.post(() -> {
                wait.dismiss();
                if (fs.isEmpty()) {
                    new AlertDialog.Builder(this).setTitle("💻 Ноутбук-мост не найден")
                            .setMessage("1. На ноутбуке распакуйте «PechatC5_Most_Windows.zip» и запустите Start_Most.cmd.\n"
                                    + "2. Если Windows спросит про доступ в сеть для Java — «Разрешить».\n"
                                    + "3. Ноутбук и телефон — в одной сети Wi-Fi с принтером. Потом нажмите здесь снова.")
                            .setPositiveButton("Понятно", null).show();
                    return;
                }
                String[] names = new String[fs.size()];
                for (int i = 0; i < names.length; i++) names[i] = fs.get(i).name + " · " + fs.get(i).ip + (fs.get(i).paired ? " (настроен)" : "");
                new AlertDialog.Builder(this).setTitle("💻 Найден ноутбук").setItems(names, (d, w) -> deskPair(fs.get(w))).show();
            });
        });
    }

    private void deskPair(Desk.Found f) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("На экране ноутбука 4 цифры — введите их. Все настройки (принтер, ключ ИИ, ИИ-агент, доп. камера) уйдут на ноутбук.\n\n"
                + "Telegram: создайте бота у @BotFather (команда /newbot) и вставьте его токен — ноутбук будет присылать туда тревоги и фото, "
                + "а кнопками можно управлять печатью. Можно пропустить.", 13, T.fg, false));
        final EditText code = field(l, "Код с экрана ноутбука", "", "1234");
        code.setInputType(InputType.TYPE_CLASS_NUMBER);
        final EditText tg = field(l, "Токен Telegram-бота (необязательно)", "", "123456:ABC…");
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle(f.name).setView(sv)
                .setPositiveButton("Подключить", (d, w) -> side.execute(() -> {
                    try {
                        JSONObject r = Desk.pair(f.ip, code.getText().toString().trim(), prefs.getString("deskToken", ""), deskSettingsJson(tg.getText().toString().trim()));
                        prefs.edit().putString("deskIp", f.ip).putString("deskToken", r.getString("token")).putString("deskName", r.optString("name", f.name)).apply();
                        java.io.File sc = new java.io.File(getFilesDir(), "scene");
                        if (sc.exists()) try { Desk.pushScene(f.ip, r.getString("token"), sc); } catch (Throwable ignored) { }
                        String tgCode = r.optString("tgCode", "");
                        ui.post(() -> {
                            renderExtras();
                            new AlertDialog.Builder(this).setTitle("✅ Ноутбук-мост подключён")
                                    .setMessage("Ноутбук «" + r.optString("name") + "» теперь следит за печатью и сам исправляет по правилам ИИ-агента. "
                                            + "Телефон больше не обязан быть дома: после нарезки он сам отправляет на ноутбук стол и файл."
                                            + (tg.getText().toString().trim().isEmpty() ? "" : "\n\nTelegram: откройте своего бота и отправьте ему код " + tgCode + " — после этого он ваш."))
                                    .setPositiveButton("Хорошо", null).show();
                        });
                    } catch (Throwable e) { ui.post(() -> toast("Не подключился: " + e.getMessage())); }
                }))
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ дополнительная камера (RTSP)
    private void cam2Settings() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("IP-камера с RTSP рядом с принтером: нейросеть смотрит и в неё, а со звуком можно послушать принтер.\n\n"
                + "• QR-код с камеры (наклейка или коробка): Ezviz/Hikvision — подключу сам по коду с наклейки. "
                + "Tapo — сначала в приложении Tapo: Настройки камеры → Учётная запись камеры (логин и пароль), затем введите их ниже.\n"
                + "• Или QR/адрес вида rtsp://логин:пароль@адрес:554/…", 13, T.fg, false));
        final EditText user = field(l, "Логин камеры (если нет в QR)", prefs.getString("cam2User", "admin"), "admin");
        final EditText pass = field(l, "Пароль камеры", prefs.getString("cam2Pass", ""), "");
        final EditText url = field(l, "Адрес (если знаете)", Cam2.url(this), "rtsp://…");
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        AlertDialog d = new AlertDialog.Builder(this).setTitle("📹 Дополнительная камера").setView(sv)
                .setPositiveButton("Сохранить / найти", (dd, w) -> {
                    prefs.edit().putString("cam2User", user.getText().toString().trim()).putString("cam2Pass", pass.getText().toString()).apply();
                    String u = url.getText().toString().trim();
                    if (!u.isEmpty()) cam2Check(u); else cam2Find(user.getText().toString().trim(), pass.getText().toString());
                })
                .setNeutralButton("QR из галереи", (dd, w) -> {
                    Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
                    startActivityForResult(i, QR_PICK);
                })
                .setNegativeButton("Снять QR", (dd, w) -> {
                    startActivityForResult(new Intent(this, QrScanActivity.class), QR_SHOT);
                }).create();
        d.show();
    }

    /** Дома: взять у моста секрет связи через интернет (для старых подключений без «&s=» в QR). */
    private void pairSecret() {
        if (!PhoneBridge.secret(this).isEmpty() || PhoneBridge.host(this).startsWith("127.")) return;
        try { String sec = new org.json.JSONObject(PhoneBridge.get(this, "/pair", 5000)).optString("s", ""); if (sec.matches("[0-9a-f]{32}")) PhoneBridge.saveSecret(this, sec); }
        catch (Exception ignored) { }
    }

    private void bridgeTorch() {
        if (!PhoneBridge.on(this)) { phoneBridgeSettings(); return; }
        boolean to = brSt == null || !brSt.optBoolean("torch", false);
        brNet.execute(() -> { try { boolean r = PhoneBridge.torch(this, to); ui.post(() -> { try { if (brSt != null) brSt.put("torch", r); } catch (Exception ignored) { } toast(r ? "🔦 Фонарик моста включён" : "Фонарик моста выключен"); renderOne(null); }); }
                catch (Exception e) { ui.post(() -> toast("Мост не ответил: " + e.getMessage())); } });
    }

    /** Камера моста во весь экран. */
    private void bridgeFull() {
        startActivity(new Intent(this, CamActivity.class).putExtra("url", PhoneBridge.url(this, "/stream.mjpg")).putExtra("bridge", true)
                .putExtra("light", brSt != null && brSt.optBoolean("torch")));
    }

    /** «📱 Телефон-мост»: этот телефон — мост, или подключиться к мосту (QR / адрес). */
    private void phoneBridgeSettings() {
        String cur = PhoneBridge.on(this) ? (PhoneBridge.host(this).startsWith("127.0.0.1") ? "Этот телефон сам работает мостом." : "Подключён: " + PhoneBridge.host(this)) : "Не подключён.";
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(cur + "\n\nСтарый телефон у принтера отдаёт камеру, фонарик и микрофон: ИИ смотрит в его камеру (в темноте включает фонарик), "
                + "микрофон ловит стук, скрежет и тишину — придёт уведомление. Работает и с приложением «КВ Мост».\n\n"
                + "На старый телефон у принтера ставится отдельное лёгкое приложение «C5 Мост» (файл C5_Most.apk). Дома в одной Wi-Fi: «Снять QR» с его экрана — "
                + "и дальше этот телефон из любого места управляет принтером и смотрит камеры через мост.", 13, T.fg, false));
        final EditText a = field(l, "Адрес моста (с экрана моста)", PhoneBridge.on(this) && !PhoneBridge.host(this).startsWith("127.") ? "http://" + PhoneBridge.host(this) + "/?k=" + PhoneBridge.key(this) : "", "http://192.168.0.50:8080/?k=123456");
        AlertDialog d = new AlertDialog.Builder(this).setTitle("📱 Телефон-мост").setView(l)
                .setPositiveButton("Подключиться", (x, w) -> {
                    String[] br = PhoneBridge.parse(a.getText().toString());
                    if (br == null) { toast("Не вижу адрес — нужен вид http://192.168.0.50:8080/?k=123456"); return; }
                    connectBridge(br[0], br[1], PhoneBridge.parseSecret(a.getText().toString()));
                })
                .setNeutralButton("Снять QR", (x, w) -> startActivityForResult(new Intent(this, QrScanActivity.class), QR_SHOT))
                .setNegativeButton(PhoneBridge.on(this) ? "Отключить" : "Отмена", (x, w) -> {
                    if (PhoneBridge.on(this)) { PhoneBridge.save(this, "", ""); prefs.edit().remove("phoneBridgeSecret").apply(); PhoneBridge.link(this); brSt = null; toast("Телефон-мост отключён"); recreate(); }
                }).show();
    }

    private void connectBridge(String host, String key, String secret) {
        if (!secret.isEmpty()) PhoneBridge.saveSecret(this, secret);
        toast("Проверяю мост " + host + "…");
        String oh = PhoneBridge.host(this), ok = PhoneBridge.key(this);
        PhoneBridge.save(this, host, key);
        side.execute(() -> {
            try {
                org.json.JSONObject st = PhoneBridge.status(this);
                pairSecret();
                boolean pushed = false;
                if (!host.startsWith("127.") && configured())
                    try { PhoneBridge.config(this, prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", "")); pushed = true; } catch (Exception ignored) { }
                final boolean pu = pushed;
                ui.post(() -> {
                    brSt = st;
                    new AlertDialog.Builder(this).setTitle("✓ Телефон-мост подключён").setOnDismissListener(x -> recreate())
                            .setMessage("Камера моста — на главном экране под основной, её видит ИИ-слежение и агент.\n"
                                    + (pu ? "Мосту передан принтер " + prefs.getString("ip", Defaults.IP) + " — он сам подключился и следит: свой анализ кадров без интернета, звук, уведомления.\n" : "")
                                    + PhoneBridge.line(st)
                                    + (st.optBoolean("charging", true) ? "" : "\n\n⚠ Мост не на зарядке — поставьте, иначе сядет."))
                            .setPositiveButton("OK", null)
                            .setNeutralButton("🗣 Проверить голос", (x, w) -> side.execute(() -> { try { PhoneBridge.speak(this, "Связь с принтером есть"); } catch (Exception ignored) { } }))
                            .show();
                });
            } catch (Exception e) {
                ui.post(() -> {
                    boolean wifi = PhoneBridge.onWifi(this);
                    if (wifi) PhoneBridge.save(this, oh, ok);
                    new AlertDialog.Builder(this).setOnDismissListener(x -> { if (!wifi) recreate(); }).setTitle("Мост не отвечает")
                            .setMessage(!PhoneBridge.onWifi(this) ? "📵 " + PhoneBridge.NO_WIFI + "\n\nАдрес моста сохранён: как только телефон будет в домашнем Wi-Fi, камера моста на главном подключится сама."
                                    : host + " не отвечает.\n\nПроверьте: оба телефона в одной Wi-Fi сети; на экране моста «✓ Мост работает» и тот же адрес; роутер не изолирует устройства (гостевая сеть).")
                            .setPositiveButton("OK", null).show();
                });
            }
        });
    }

    private void cam2Qr(android.graphics.Bitmap bm) {
        work.execute(() -> {
            String t = Cam2.qr(bm);
            ui.post(() -> {
                if (t == null) { toast("QR-код не прочитался — снимите ближе и ровнее, или выберите фото из галереи"); return; }
                qrText(t);
            });
        });
    }

    /** Текст QR: мост → подключить; камера → найти поток. */
    private void qrText(String t) {
        {
            {
                String[] br = t.contains("k=") ? PhoneBridge.parse(t) : null;
                if (br != null) { connectBridge(br[0], br[1], PhoneBridge.parseSecret(t)); return; }
                if (t.startsWith("ez_shareQr") || t.contains("ezviz") && t.contains("share")) { ezvizCode(t.replaceAll(".*name=([^&]*).*", "$1")); return; }
                Rtsp.Qr q = Rtsp.parseQr(t);
                if (!q.url.isEmpty()) { cam2Check(q.url); return; }
                if (q.brand.equals("Ezviz") && !q.pass.isEmpty()) {
                    toast("Ezviz " + q.serial + ": ищу камеру в сети… (в приложении Ezviz должен быть включён RTSP / «локальный просмотр»)");
                    prefs.edit().putString("cam2User", "admin").putString("cam2Pass", q.pass).apply();
                    cam2Find("admin", q.pass);
                    return;
                }
                new AlertDialog.Builder(this).setTitle("QR прочитан").setMessage((q.brand.isEmpty() ? "" : q.brand + ". ")
                        + "В этом QR нет адреса камеры, он для фирменного облака:\n" + t + "\n\nВведите логин и пароль камеры — найду её в сети сам.")
                        .setPositiveButton("Ввести", (d, w) -> cam2Settings()).show();
            }
        }
    }

    /** QR «Совместный доступ» EZVIZ — облачный, адреса в нём нет: нужен код проверки с наклейки камеры (он же пароль RTSP). */
    private void ezvizCode(String name) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("Это QR «Совместный доступ» EZVIZ" + (name.isEmpty() || name.equals("ez_shareQr") ? "" : " («" + name + "»)")
                + " — он только для приложения EZVIZ, адреса камеры в нём нет.\n\n"
                + "Подключу камеру напрямую по Wi-Fi:\n"
                + "1. В EZVIZ: камера → ⚙ → Настройки → «Локальная сеть» / «RTSP» — включить.\n"
                + "2. Введите код проверки — 6 заглавных букв на наклейке снизу камеры (Verification Code). "
                + "Или нажмите «Снять QR» и снимите QR с самой наклейки — код возьму сам.", 13, T.fg, false));
        final EditText code = field(l, "Код с наклейки (6 букв)", prefs.getString("cam2Pass", ""), "ABCDEF");
        new AlertDialog.Builder(this).setTitle("📹 EZVIZ — третья камера").setView(l)
                .setPositiveButton("Найти камеру", (d, w) -> {
                    String c = code.getText().toString().trim().toUpperCase(java.util.Locale.ROOT);
                    if (c.isEmpty()) { toast("Нужен код с наклейки"); return; }
                    prefs.edit().putString("cam2User", "admin").putString("cam2Pass", c).apply();
                    cam2Find("admin", c);
                })
                .setNeutralButton("Снять QR", (d, w) -> startActivityForResult(new Intent(this, QrScanActivity.class), QR_SHOT))
                .setNegativeButton("Отмена", null).show();
    }

    /** Найти камеру в домашней сети (порт 554) и подобрать адрес потока. */
    private void cam2Find(String user, String pass) {
        String ip = prefs.getString("ip", Defaults.IP).trim();
        int dot = ip.lastIndexOf('.');
        if (dot < 0) { toast("Сначала укажите адрес принтера — по нему найду домашнюю сеть"); return; }
        String prefix = ip.substring(0, dot + 1);
        final AlertDialog wait = new AlertDialog.Builder(this).setMessage("Ищу камеры в сети " + prefix + "*…").setCancelable(false).show();
        work.execute(() -> {
            List<String> hosts = Rtsp.scan(prefix, 400);
            StringBuilder why = new StringBuilder();
            String found = null;
            for (String h : hosts) { if (h.equals(ip)) continue; found = Rtsp.findStream(h, 554, user, pass, why); if (found != null) break; }
            final String f = found;
            ui.post(() -> {
                wait.dismiss();
                if (f != null) { prefs.edit().putString("cam2Url", f).apply(); deskSync(); renderExtras(); rebuildForCam2(); toast("Камера подключена: " + f.replaceAll("//[^@]*@", "//")); }
                else new AlertDialog.Builder(this).setTitle("Камера не найдена")
                        .setMessage(hosts.isEmpty() ? "В сети нет устройств с RTSP (порт 554). Включите RTSP в приложении камеры." :
                                "Камеры с RTSP: " + hosts + ".\n" + (why.length() > 0 ? "Ответ: " + why + "." : "") + " Проверьте логин и пароль камеры.")
                        .setPositiveButton("Понятно", null).show();
            });
        });
    }

    private void cam2Check(String u) {
        final AlertDialog wait = new AlertDialog.Builder(this).setMessage("Проверяю камеру…").setCancelable(false).show();
        work.execute(() -> {
            String err = null;
            if (u.startsWith("rtsp://")) { try (Rtsp r = new Rtsp(u)) { r.describe(5000); } catch (Throwable e) { err = e.getMessage(); } }
            else if (CameraHub.grab(u, 6000) == null) err = "по адресу нет картинки";
            final String e2 = err;
            ui.post(() -> {
                wait.dismiss();
                if (e2 != null) { toast("Камера не отвечает: " + e2); return; }
                prefs.edit().putString("cam2Url", u).apply();
                deskSync();
                renderExtras();
                rebuildForCam2();
                toast("Доп. камера подключена");
            });
        });
    }

    private void rebuildForCam2() { recreate(); }

    private void aiSettings() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("Приложение отправляет кадр с камеры нейросети. Она ищет брак — «лапшу», отрыв детали, ком на сопле (тревога, только если брак виден два раза подряд) — и сразу ставит печать на паузу. В режиме «Авто» подсказывает скорость, перед печатью по плану проверяет, пуст ли стол.\n\n"
                + "Ключ — любой из двух:\n• Google Gemini: aistudio.google.com → «Get API key» (ключ AIza…). Есть бесплатный лимит запросов в сутки, но небольшой и Google его меняет — ставьте проверку раз в 2–5 минут. Кончится лимит — проверки отложатся, печать не остановится.\n"
                + "• Claude: console.anthropic.com (ключ sk-ant-…), платно: Haiku ≈ 3–5 центов в час при проверке каждые 20 с.\nКадры уходят в интернет.", 13, T.fg, false));
        final CheckBox on = new CheckBox(this);
        on.setText("Включить слежение камерой");
        on.setChecked(prefs.getBoolean("aiOn", true));
        l.addView(on);
        final EditText key = field(l, "Ключ Google AI или Claude", prefs.getString("aiKey", ""), "AIza… или sk-ant-…");
        l.addView(text("Модель", 13, DIM, false));
        final Spinner model = new Spinner(this);
        ArrayAdapter<String> ad = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"Gemini Flash-Lite — бесплатный лимит больше", "Gemini Flash — точнее", "Claude Opus 5.5 — точнее всех, платно", "Claude Haiku 5.5 — дешевле, платно"});
        ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        model.setAdapter(ad);
        final String[] models = {AiWatch.GEMINI_LITE, AiWatch.GEMINI, AiWatch.OPUS, AiWatch.HAIKU};
        String curM = AiWatch.model(prefs.getString("aiModel", ""), prefs.getString("aiKey", ""));
        for (int i = 0; i < models.length; i++) if (models[i].equals(curM)) model.setSelection(i);
        l.addView(model);
        l.addView(text("Проверять каждые", 13, DIM, false));
        final Spinner every = new Spinner(this);
        final int[] mins = {20, 60, 120, 300, 600};
        ArrayAdapter<String> ae = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"20 секунд", "1 минуту", "2 минуты", "5 минут", "10 минут"});
        ae.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        every.setAdapter(ae);
        int cur = prefs.getInt("aiSec", AiWatch.isGoogle(prefs.getString("aiKey", "")) ? 120 : 60);
        for (int i = 0; i < mins.length; i++) if (mins[i] == cur) every.setSelection(i);
        l.addView(every);
        final CheckBox pause = new CheckBox(this);
        pause.setText("При браке сразу ставить печать на паузу");
        pause.setChecked(prefs.getBoolean("aiPause", true));
        l.addView(pause);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("Слежение камерой").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    prefs.edit().putBoolean("aiOn", on.isChecked()).putString("aiKey", key.getText().toString().trim())
                            .putString("aiModel", AiWatch.model(models[model.getSelectedItemPosition()], key.getText().toString()))
                            .putInt("aiSec", mins[every.getSelectedItemPosition()]).putBoolean("aiPause", pause.isChecked()).apply();
                    if (on.isChecked() && !prefs.getBoolean("watch", true)) { prefs.edit().putBoolean("watch", true).apply(); renderWatch(); }
                    renderExtras();
                    ensureWatch();
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ выбор и проверка файла
    private void pick() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, PICK);
    }

    @Override
    protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rq == RESTORE) {
            if (rc != RESULT_OK || data == null || data.getData() == null) return;
            try {
                int k = SettingsBackup.restore(this, data.getData());
                toast("Настройки восстановлены (" + k + "). Перезапускаю…");
                ui.postDelayed(this::recreate, 600);
            } catch (Exception e) { toast("Не получилось: " + e.getMessage()); }
            return;
        }
        if (rq == PICK && rc == RESULT_OK && data != null && data.getData() != null) {
            Uri u = data.getData();
            if (displayName(u).toLowerCase(Locale.ROOT).endsWith(".zip")) zipOpen(u, false);
            else prepare(u);
        }
        if (rq == PICK_PLAN && rc == RESULT_OK && data != null && data.getData() != null) {
            Uri u = data.getData();
            String nm = displayName(u);
            File tmp = new File(getCacheDir(), "plan_src");
            work.execute(() -> {
                try (InputStream in = getContentResolver().openInputStream(u); OutputStream os = new FileOutputStream(tmp)) {
                    byte[] b = new byte[65536];
                    int n;
                    while ((n = in.read(b)) > 0) os.write(b, 0, n);
                    SliceInfo si = SliceInfo.read(tmp, nm);
                    ui.post(() -> {
                        if (!si.sliced) toast("Это не нарезанный файл — принтер его не напечатает.");
                        else planFromFile(tmp, nm);
                    });
                } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); }
            });
        }
        if (rq == CATALOG_PLAN && rc == RESULT_OK && data != null)
            planWhen(data.getStringExtra(CatalogActivity.EXTRA_NAME), new File(data.getStringExtra(CatalogActivity.EXTRA_FILE)), null);
        if (rq == QR_SHOT && rc == RESULT_OK && data != null && data.getStringExtra(QrScanActivity.EXTRA_TEXT) != null)
            qrText(data.getStringExtra(QrScanActivity.EXTRA_TEXT));
        if (rq == QR_PICK && rc == RESULT_OK && data != null && data.getData() != null) {
            Uri u = data.getData();
            work.execute(() -> {
                try (InputStream in = getContentResolver().openInputStream(u)) {
                    BitmapFactory.Options o = new BitmapFactory.Options();
                    o.inSampleSize = 2;
                    android.graphics.Bitmap bm = BitmapFactory.decodeStream(in, null, o);
                    ui.post(() -> cam2Qr(bm));
                } catch (Throwable e) { ui.post(() -> toast("Картинка не открылась")); }
            });
        }
        if (rq == SLICE && rc == RESULT_OK && data != null && data.getStringArrayExtra(SliceActivity.RES_QUEUE) != null) {
            String[] fs = data.getStringArrayExtra(SliceActivity.RES_QUEUE), ns = data.getStringArrayExtra(SliceActivity.RES_QUEUE_NAMES);
            JSONArray q = new JSONArray();
            try { for (int i = 0; i < fs.length; i++) q.put(new JSONObject().put("file", fs[i]).put("name", ns[i])); } catch (Exception ignored) { }
            prefs.edit().putString("queue", q.toString()).putInt("queueIdx", 1).apply();
            queuePrompted = -1;
            toast("Очередь: столов " + fs.length + ". Печатаю стол 1 — следующий спрошу, когда этот закончится.");
            File f = new File(fs[0]);
            printDialog(f, ns[0], SliceInfo.read(f, ns[0]), null);
            return;
        }
        if (rq == SLICE && rc == RESULT_OK && data != null) {
            resumeNext = data.getBooleanExtra(SliceActivity.RES_RESUME, false);
            File f = new File(data.getStringExtra(SliceActivity.RES_FILE));
            String name = data.getStringExtra(SliceActivity.RES_NAME);
            printDialog(f, name, SliceInfo.read(f, name), null);
        }
        if (rq == PLATE && rc == RESULT_OK && data != null) {
            File f = new File(data.getStringExtra(PlateActivity.EXTRA_FILE));
            String name = data.getStringExtra(PlateActivity.EXTRA_NAME);
            printDialog(f, name, SliceInfo.read(f, name), null);
        }
        if (rq == ART && rc == RESULT_OK && data != null) {
            File f = new File(data.getStringExtra(ArtActivity.RES_FILE));
            String name = data.getStringExtra(ArtActivity.RES_NAME);
            printDialog(f, name, SliceInfo.read(f, name), null);
        }
        if (rq == CATALOG && rc == RESULT_OK && data != null) {
            File f = new File(data.getStringExtra(CatalogActivity.EXTRA_FILE));
            String name = data.getStringExtra(CatalogActivity.EXTRA_NAME);
            SliceInfo si = SliceInfo.read(f, name);
            izKataloga(si, data.getStringExtra(CatalogActivity.EXTRA_FIL));
            printDialog(f, name, si, null);
        }
    }

    private String displayName(Uri u) {
        String n = null;
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) n = c.getString(0);
        } catch (Exception ignored) { }
        if (n == null) n = u.getLastPathSegment();
        return n == null ? "print.3mf" : n;
    }

    /** Zip: модель из генератора (OBJ/GLB с текстурой) — в нарезку, иначе — пакет каталога. */
    private void zipOpen(Uri u, boolean openCatalog) {
        work.execute(() -> {
            boolean model = false;
            try (java.util.zip.ZipInputStream z = new java.util.zip.ZipInputStream(getContentResolver().openInputStream(u))) {
                java.util.zip.ZipEntry e;
                boolean pack = false;                                 // пакет каталога: есть описание .json или готовый .gcode
                while ((e = z.getNextEntry()) != null) {
                    String n = e.getName().toLowerCase(Locale.ROOT);
                    if (n.contains("__macosx/")) continue;
                    if (n.endsWith(".json") || n.endsWith(".gcode") || n.endsWith(".gcode.3mf")) pack = true;
                    else if (n.endsWith(".obj") || n.endsWith(".glb") || n.endsWith(".stl") || n.endsWith(".3mf")) model = true;
                }
                if (pack) model = false;
            } catch (Throwable ignored) { }
            final boolean m = model;
            ui.post(() -> {
                if (m) prepare(u);
                else if (openCatalog) CatalogActivity.doImport(this, u, () -> startActivityForResult(katalog(), CATALOG));
                else CatalogActivity.doImport(this, u, null);
            });
        });
    }

    /** Копируем файл к себе: так известен точный размер и можно заглянуть внутрь. */
    private void prepare(Uri u) {
        final String name = displayName(u);
        final AlertDialog wait = new AlertDialog.Builder(this).setMessage("Читаю файл…").setCancelable(false).show();
        work.execute(() -> {
            File dir = new File(getCacheDir(), "job");
            dir.mkdirs();
            File[] old = dir.listFiles();
            if (old != null) for (File o : old) o.delete();
            File f = new File(dir, "job.bin");
            try (InputStream in = getContentResolver().openInputStream(u); OutputStream os = new FileOutputStream(f)) {
                if (in == null) throw new java.io.IOException("файл не открывается");
                byte[] b = new byte[65536];
                int n;
                while ((n = in.read(b)) > 0) os.write(b, 0, n);
            } catch (Throwable e) {
                ui.post(() -> { wait.dismiss(); toast("Не удалось прочитать файл: " + e.getMessage()); });
                return;
            }
            SliceInfo si = SliceInfo.read(f, name);
            ui.post(() -> { wait.dismiss(); printDialog(f, name, si, null); });
        });
    }

    private static int dist(String a, String b) {
        int x = color(a, 0xFF808080), y = color(b, 0xFF808080);
        int dr = Color.red(x) - Color.red(y), dg = Color.green(x) - Color.green(y), db = Color.blue(x) - Color.blue(y);
        return dr * dr + dg * dg + db * db;
    }

    private static boolean sameMaterial(String fileType, String slotName) {
        String a = fileType.toUpperCase(Locale.ROOT).trim(), b = slotName.toUpperCase(Locale.ROOT).trim();
        if (a.isEmpty() || b.isEmpty()) return false;
        String fa = a.split("[ \\-+_]")[0], fb = b.split("[ \\-+_]")[0];
        return fa.equals(fb);
    }

    /**
     * Окно перед печатью. Для нового файла — f и si; для файла, уже лежащего на принтере, — stored
     * (элемент gcodeListDetail) и f == null.
     */
    private boolean resumeNext;                         // следующий запуск — продолжение после супер-паузы

    private void printDialog(File f, String name, SliceInfo si, JSONObject stored) {
        final boolean isStored = f == null;
        final boolean resume = resumeNext && !isStored && name.contains("_prodolzhenie");
        resumeNext = false;
        if (!isStored && !si.sliced) {
            String low = name.toLowerCase(Locale.ROOT);
            boolean model = low.endsWith(".stl") || low.endsWith(".3mf") || si.is3mf || low.endsWith(".glb") || low.endsWith(".obj") || low.endsWith(".zip");
            if (model) {
                new AlertDialog.Builder(this).setTitle("Это модель — нарезать?")
                        .setMessage("«" + name + "» — модель, а принтер печатает только нарезанный файл.\n\nМожно нарезать прямо здесь, в телефоне. "
                                + "Если у модели свои цвета (GLB/OBJ с текстурой, цветной 3MF) — они сразу перейдут на соответствующие сопла по заправленному пластику.")
                        .setPositiveButton("✂ Нарезать", (d, w) -> openSlicer(f, name))
                        .setNegativeButton("Отмена", null).show();
                return;
            }
            new AlertDialog.Builder(this).setTitle("Файл не нарезан")
                    .setMessage("«" + name + "» — это не модель и не задание для принтера.\n\nОткройте модель STL или 3MF — её можно нарезать в приложении — или готовый файл .gcode / .gcode.3mf.")
                    .setPositiveButton("Понятно", null).show();
            return;
        }
        final List<Slot> sl = slots(last);
        boolean bez = bezPodgonki; bezPodgonki = false;
        if (!isStored && !si.is3mf && !resume && !bez && podgonka(f, name, si, sl)) return;
        final List<SliceInfo.Filament> tools = new ArrayList<>();
        int seconds = 0; double grams = 0;
        if (isStored) {
            seconds = (int) stored.optDouble("printingTime", 0);
            grams = stored.optDouble("totalFilamentWeight", 0);
            JSONArray td = stored.optJSONArray("gcodeToolDatas");
            if (td != null) for (int i = 0; i < td.length(); i++) {
                JSONObject o = td.optJSONObject(i);
                Integer id = o == null ? null : FfClient.asInt(o.opt("toolId"));
                if (id == null) continue;
                SliceInfo.Filament fl = new SliceInfo.Filament();
                fl.id = id + 1; fl.type = o.optString("materialName", ""); fl.color = o.optString("materialColor", "");
                fl.grams = o.optDouble("filamentWeight", 0);
                tools.add(fl);
            }
        } else { tools.addAll(si.filaments); seconds = si.seconds; grams = si.grams; }

        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(name, 15, FG, true));
        String sum = "Время: " + SliceInfo.hms(seconds) + (grams > 0 ? String.format(Locale.ROOT, " · пластик: %.0f г", grams) : "");
        l.addView(text(sum, 14, DIM, false));
        final String[] cMats = new String[Math.max(1, tools.size())]; final double[] cGr = new double[cMats.length];
        if (tools.isEmpty()) { cMats[0] = "Другой"; cGr[0] = grams; }
        else for (int i = 0; i < tools.size(); i++) { cMats[i] = tools.get(i).type; cGr[i] = tools.get(i).grams; }
        if (!tools.isEmpty() && grams > 0) { double sg = 0; for (double g : cGr) sg += g; if (sg < 0.5) for (int i = 0; i < cGr.length; i++) cGr[i] = grams / cGr.length; }
        final int cSec = seconds;
        final TextView costTv = text("", 14, FG, false);
        costTv.setPadding(0, px(10), 0, 0);
        final Runnable costUpd = () -> {
            double tg = 0; for (double g : cGr) tg += g;
            costTv.setText(Cost.text(Cost.calc(prefs, cMats, cGr, cSec), tg, cSec) + "\n  ⚙ изменить цены / история");
        };
        costUpd.run();
        costTv.setOnClickListener(v -> Cost.edit(this, prefs, costUpd));
        l.addView(costTv);
        if (cSec >= 3 * 3600 && !resume)                                         // 16.12, 22.12, 01.01: сбои копятся, после перезагрузки на несколько печатей пропадают
            l.addView(text("Печать долгая: сначала выключите принтер на 30 секунд и включите. Без этого у него бывают сбои: буквы на экране "
                    + "превращаются в иероглифы, файл пишется не целиком, печать обрывается.", 13, WARN, false));
        if (!isStored && si.plates > 1) {
            TextView w = text("В файле " + si.plates + " стола. По сети принтер напечатает только первый. Для остальных нужен отдельный файл.", 14, WARN, false);
            l.addView(w);
        }
        if (!isStored && !si.printerModel.isEmpty() && !si.printerModel.toLowerCase(Locale.ROOT).contains("creator 5"))
            l.addView(text("Файл нарезан для другого принтера: " + si.printerModel, 14, BAD, false));

        final List<Spinner> spins = new ArrayList<>();
        final TextView warn = text("", 14, WARN, false);
        final String fixedWarn[] = {""};
        final boolean fixed = !isStored && !si.is3mf;      // простой .gcode: принтер сам берёт пластик N из слота N
        if (fixed && !tools.isEmpty()) {
            TextView h = text("Пластик берётся из слота с тем же номером", 13, DIM, false);
            h.setPadding(0, px(12), 0, 0);
            l.addView(h);
            StringBuilder w = new StringBuilder();
            for (SliceInfo.Filament t : tools) {
                Slot s = null;
                for (Slot x : sl) if (x.id == t.id) s = x;
                l.addView(text("Пластик " + t.id + " (" + t.type + String.format(Locale.ROOT, ", %.0f г", t.grams) + ") ← слот " + t.id
                        + (s == null ? "" : ": " + (s.has ? s.material : "пусто")), 14, FG, false));
                if (s != null && !s.has) w.append("Слот ").append(t.id).append(" пуст — печать не пойдёт.\n");
                else if (s != null && !sameMaterial(t.type, s.material))
                    w.append("Файл нарезан под ").append(t.type).append(", а в слоте ").append(t.id).append(" — ").append(s.material).append(".\n");
            }
            fixedWarn[0] = w.toString().trim();
            warn.setText(fixedWarn[0]);
            l.addView(warn);
        } else if (!tools.isEmpty() && !sl.isEmpty()) {
            TextView h = text("Какой пластик из какого слота", 13, DIM, false);
            h.setPadding(0, px(12), 0, 0);
            l.addView(h);
            List<String> names = new ArrayList<>();
            for (Slot s : sl) names.add("Слот " + s.id + ": " + (s.has ? (s.material.isEmpty() ? "?" : s.material) + " " + s.color : "пусто"));
            for (SliceInfo.Filament t : tools) {
                LinearLayout r = new LinearLayout(this);
                r.setGravity(Gravity.CENTER_VERTICAL);
                View dot = new View(this);
                GradientDrawable g = new HudFrame();
                g.setShape(GradientDrawable.OVAL); g.setColor(color(t.color, 0xFF777777)); g.setStroke(px(1), T.stroke2);
                dot.setBackground(g);
                LinearLayout.LayoutParams dpn = new LinearLayout.LayoutParams(px(22), px(22));
                dpn.setMargins(0, 0, px(8), 0);
                r.addView(dot, dpn);
                r.addView(text(t.id + ": " + t.type + (t.grams > 0 ? String.format(Locale.ROOT, " %.0f г", t.grams) : ""), 14, FG, false),
                        new LinearLayout.LayoutParams(0, -2, 1));
                Spinner sp = new Spinner(this);
                ArrayAdapter<String> ad = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, names);
                ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
                sp.setAdapter(ad);
                // автоподбор: тот же материал и ближайший цвет; иначе слот с номером пластика
                int best = -1, bd = Integer.MAX_VALUE;
                for (int i = 0; i < sl.size(); i++) {
                    Slot s = sl.get(i);
                    if (!s.has || !sameMaterial(t.type, s.material)) continue;
                    int dd = dist(t.color, s.color);
                    if (dd < bd) { bd = dd; best = i; }
                }
                if (best < 0) for (int i = 0; i < sl.size(); i++) if (sl.get(i).id == t.id) best = i;
                sp.setSelection(Math.max(best, 0));
                spins.add(sp);
                r.addView(sp, new LinearLayout.LayoutParams(0, -2, 1.3f));
                l.addView(r);
            }
            l.addView(warn);
        } else if (!tools.isEmpty()) {
            l.addView(text("Нет данных о катушках с принтера: каждый пластик пойдёт из слота со своим номером.", 14, WARN, false));
        }

        final CheckBox lev = new CheckBox(this), flow = new CheckBox(this), lapse = new CheckBox(this), clean = new CheckBox(this);
        lev.setText("Выровнять стол перед печатью (+12 мин)");
        flow.setText("Калибровка потока (+3–4 мин на каждый пластик)");
        lapse.setText("Записать таймлапс");
        clean.setText("Стол пустой и чистый, дверца закрыта");
        lev.setChecked(prefs.getBoolean("lev", true));
        flow.setChecked(prefs.getBoolean("flow", false));
        lapse.setChecked(prefs.getBoolean("lapse", false));
        l.addView(lev); l.addView(flow); l.addView(lapse);
        final CheckBox fixT = new CheckBox(this);                         // файл под другой пластик — исправить температуры
        fixT.setText("Температуры — под заправленный пластик (исправлю в файле: и после каждой смены сопла)");
        fixT.setChecked(prefs.getBoolean("fixTemps", true));
        fixT.setVisibility(View.GONE);
        if (f != null) l.addView(fixT);
        if (resume) {                                       // на столе стоит недопечатанная модель
            lev.setChecked(false); lev.setEnabled(false); flow.setChecked(false); flow.setEnabled(false);
            clean.setText("Модель на месте, её не трогали; вокруг чисто; дверца закрыта");
            TextView rw = text("⚠ Продолжение печати. Выравнивание и калибровка выключены — сопло не будет ходить по столу. "
                    + "Но перед любой печатью принтер сам находит «ноль» по высоте: если при этом сопло касается стола там, где стоит модель, — будет удар. "
                    + "Один раз посмотрите на камеру в начале обычной печати, куда опускается сопло. Если в центр — сдвигайте модели от центра.", 13.5f, BAD, false);
            rw.setPadding(0, px(8), 0, 0);
            l.addView(rw);
        }
        TextView sep = text("Проверьте сами — приложение этого не видит:", 13, DIM, false);
        sep.setPadding(0, px(10), 0, 0);
        l.addView(sep);
        l.addView(clean);

        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        AlertDialog.Builder db = new AlertDialog.Builder(this).setTitle("Печать").setView(sv)
                .setPositiveButton("Печатать", null).setNegativeButton("Отмена", null);
        if (!isStored && !si.is3mf)                                          // простой G-code можно двигать по столу
            db.setNeutralButton("Стол и нарезка", (d0, w0) -> startActivityForResult(new Intent(this, PlateActivity.class)
                    .putExtra(PlateActivity.EXTRA_FILE, f.getPath()).putExtra(PlateActivity.EXTRA_NAME, name), PLATE));
        final AlertDialog dlg = db.create();
        final Runnable check = () -> {
            StringBuilder w = new StringBuilder();
            boolean dup = false, mism = spins.isEmpty() && fixedMismatch(tools, sl);
            for (int i = 0; i < spins.size(); i++) {
                Slot s = sl.get(spins.get(i).getSelectedItemPosition());
                SliceInfo.Filament t = tools.get(i);
                if (!s.has) w.append("Пластик ").append(t.id).append(": слот ").append(s.id).append(" пуст.\n");
                else if (!sameMaterial(t.type, s.material)) {
                    mism = true;
                    w.append("Пластик ").append(t.id).append(": файл нарезан под ").append(t.type).append(", а в слоте ").append(s.id).append(" — ")
                            .append(s.material).append(fixT.isChecked() && f != null && TempFix.nozzle(s.material) > 0
                                    ? String.format(Locale.ROOT, ". Температура будет под %s: %d°.\n", s.material, TempFix.nozzle(s.material))
                                    : ". Температуры будут от " + t.type + ".\n");
                }
                for (int j = 0; j < i; j++) if (spins.get(j).getSelectedItemPosition() == spins.get(i).getSelectedItemPosition()) dup = true;
            }
            if (dup) w.append("Два пластика назначены на один слот.\n");
            fixT.setVisibility(mism && f != null ? View.VISIBLE : View.GONE);
            warn.setText(spins.isEmpty() ? fixedWarn[0] : w.toString().trim());
            Button ok = dlg.getButton(AlertDialog.BUTTON_POSITIVE);
            if (ok != null) ok.setEnabled(clean.isChecked() && !dup);
        };
        android.widget.AdapterView.OnItemSelectedListener osl = new android.widget.AdapterView.OnItemSelectedListener() {
            @Override public void onItemSelected(android.widget.AdapterView<?> p, View v, int pos, long id) { check.run(); }
            @Override public void onNothingSelected(android.widget.AdapterView<?> p) { }
        };
        for (Spinner sp : spins) sp.setOnItemSelectedListener(osl);
        clean.setOnCheckedChangeListener((b, c) -> check.run());
        fixT.setOnCheckedChangeListener((b, c) -> { prefs.edit().putBoolean("fixTemps", c).apply(); check.run(); });
        dlg.setOnShowListener(d -> {
            check.run();
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
                JSONArray maps = new JSONArray();
                try {
                    for (int i = 0; i < spins.size(); i++) {
                        Slot s = sl.get(spins.get(i).getSelectedItemPosition());
                        SliceInfo.Filament t = tools.get(i);
                        maps.put(new JSONObject().put("toolId", t.id - 1).put("slotId", s.id)
                                .put("materialName", s.material.isEmpty() ? t.type : s.material)
                                .put("toolMaterialColor", t.color.isEmpty() ? "#FFFFFF" : t.color)
                                .put("slotMaterialColor", s.color.isEmpty() ? (t.color.isEmpty() ? "#FFFFFF" : t.color) : s.color));
                    }
                } catch (Exception ignored) { }
                prefs.edit().putBoolean("lev", lev.isChecked()).putBoolean("flow", flow.isChecked()).putBoolean("lapse", lapse.isChecked()).apply();
                dlg.dismiss();
                if (resume) { prefs.edit().remove("superZ").apply(); updateSuper(); }
                // сопло → нужная температура (только там, где пластик в слоте не тот, под который нарезан файл)
                java.util.Map<Integer, Integer> want = new java.util.HashMap<>();
                int bedT = 0;
                for (int i = 0; i < tools.size(); i++) {
                    SliceInfo.Filament t = tools.get(i);
                    Slot s = null;
                    if (!spins.isEmpty()) s = sl.get(spins.get(i).getSelectedItemPosition());
                    else for (Slot x : sl) if (x.id == t.id) s = x;
                    if (s == null || !s.has || sameMaterial(t.type, s.material) || TempFix.nozzle(s.material) == 0) continue;
                    want.put(t.id - 1, TempFix.nozzle(s.material));
                    bedT = Math.max(bedT, TempFix.bed(s.material));
                }
                final String sendName = isStored ? name : SliceInfo.safeName(name);
                Cost.remember(prefs, sendName, cMats, cGr, cSec);
                if (f == null || want.isEmpty() || !fixT.isChecked()) { start(f, sendName, lev.isChecked() && !resume, flow.isChecked() && !resume, lapse.isChecked(), maps); return; }
                final int fb = bedT;
                final AlertDialog wt = new AlertDialog.Builder(this).setMessage("Исправляю температуры под заправленный пластик…").setCancelable(false).show();
                work.execute(() -> {
                    try {
                        File out = new File(getCacheDir(), "fixed_" + sendName);
                        TempFix.Result r = TempFix.fix(f, out, want, fb);
                        ui.post(() -> {
                            wt.dismiss();
                            StringBuilder sb = new StringBuilder();
                            for (java.util.Map.Entry<Integer, int[]> e : r.tools.entrySet()) sb.append(String.format(Locale.ROOT, " сопло %d: %d°→%d°;", e.getKey() + 1, e.getValue()[0], e.getValue()[1]));
                            toast("Температуры исправлены:" + sb + (r.bedTo > 0 ? String.format(Locale.ROOT, " стол %d°→%d°", r.bedFrom, r.bedTo) : ""));
                            start(out, sendName, lev.isChecked() && !resume, flow.isChecked() && !resume, lapse.isChecked(), maps);
                        });
                    } catch (Throwable e) {
                        ui.post(() -> { wt.dismiss(); toast("Не получилось исправить температуры (" + e.getMessage() + ") — отправляю как есть"); start(f, sendName, lev.isChecked() && !resume, flow.isChecked() && !resume, lapse.isChecked(), maps); });
                    }
                });
            });
        });
        dlg.show();
    }

    /** Цвета, а у старых файлов и сами пластики — из списка каталога: в простом G-code их нет. */
    private static void izKataloga(SliceInfo si, String js) {
        if (js == null || js.isEmpty() || si.is3mf) return;
        try {
            JSONArray a = new JSONArray(js);
            if (si.filaments.isEmpty()) for (int i = 0; i < a.length(); i++) {
                SliceInfo.Filament f = new SliceInfo.Filament();
                f.id = a.getJSONObject(i).optInt("id"); f.type = a.getJSONObject(i).optString("type"); f.grams = a.getJSONObject(i).optDouble("grams", 0);
                si.filaments.add(f);
            }
            for (SliceInfo.Filament f : si.filaments) for (int i = 0; i < a.length(); i++) if (a.getJSONObject(i).optInt("id") == f.id && !a.getJSONObject(i).optString("color").isEmpty()) f.color = a.getJSONObject(i).optString("color");
        } catch (Exception ignored) { }
    }

    /**
     * Заправлено не то, под что сделан простой .gcode: показать и предложить подготовить файл (слоты, PLA ↔ PETG).
     * true — окно показано, обычное окно печати откроется из него.
     */
    private boolean podgonka(File f, String name, SliceInfo si, List<Slot> sl) {
        final List<SliceInfo.Filament> need = si.filaments;
        if (need.isEmpty() || sl.isEmpty()) return false;
        final int n = sl.size();
        int[] id = new int[n]; boolean[] has = new boolean[n]; String[] mat = new String[n], col = new String[n];
        for (int i = 0; i < n; i++) { Slot s = sl.get(i); id[i] = s.id; has[i] = s.has; mat[i] = s.material; col[i] = s.color; }
        boolean inoy = false, pust = false;
        double tek = 0, luch = 0;
        for (SliceInfo.Filament t : need) for (int i = 0; i < n; i++) if (id[i] == t.id) {
            if (!has[i]) pust = true; else if (!sameMaterial(t.type, mat[i])) inoy = true;
            tek += Podgonka.raznica(t.color, col[i]);
        }
        final int[] r = Podgonka.razlozhit(need, id, has, mat, col);
        if (r != null) for (int i = 0; i < r.length; i++) luch += Podgonka.raznica(need.get(i).color, col[r[i]]);
        boolean cvet = r != null && !inoy && !pust && tek - luch > 25 * need.size();                       // те же материалы, но цвета стоят в других слотах
        if (!inoy && !pust && !cvet) return false;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(cvet ? "Пластик тот, но цвета стоят в других слотах." : "Файл сделан под другой пластик, чем заправлен сейчас.", 15, WARN, true));
        final List<Spinner> sp = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Slot s : sl) names.add(s.id + ": " + (s.has ? (s.material.isEmpty() ? "?" : s.material) : "пусто"));
        final TextView w = text("", 14, WARN, false);
        for (int i = 0; i < need.size(); i++) {
            SliceInfo.Filament t = need.get(i);
            LinearLayout row = new LinearLayout(this);
            row.setGravity(Gravity.CENTER_VERTICAL);
            View dot = new View(this);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL); g.setColor(color(t.color, 0)); g.setStroke(px(1), T.stroke2);
            dot.setBackground(g);
            LinearLayout.LayoutParams dp0 = new LinearLayout.LayoutParams(px(20), px(20));
            dp0.setMargins(0, 0, px(8), 0);
            row.addView(dot, dp0);
            row.addView(text(String.format(Locale.ROOT, "%d: %s, %.0f г", t.id, t.type, t.grams), 14, FG, false), new LinearLayout.LayoutParams(0, -2, 1));
            Spinner s = new Spinner(this);
            final int no = i;
            ArrayAdapter<String> ad = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, names);
            ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
            s.setAdapter(ad);
            int q = r != null ? r[i] : 0;
            if (r == null) for (int j = 0; j < n; j++) if (id[j] == t.id) q = j;
            s.setSelection(q);
            final View kv = new View(this);
            s.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
                @Override public void onItemSelected(android.widget.AdapterView<?> p, View v, int pos, long x) { GradientDrawable gd = new GradientDrawable(); gd.setShape(GradientDrawable.OVAL); gd.setColor(color(sl.get(pos).color, 0)); gd.setStroke(px(1), T.stroke2); kv.setBackground(gd); if (sp.size() == need.size()) w.setText(podText(need, sl, sp)[0]); }
                @Override public void onNothingSelected(android.widget.AdapterView<?> p) { }
            });
            sp.add(s);
            row.addView(text("→ ", 14, DIM, false));
            row.addView(kv, new LinearLayout.LayoutParams(px(16), px(16)));
            row.addView(s, new LinearLayout.LayoutParams(0, -2, 1.3f));
            l.addView(row);
        }
        l.addView(w);
        w.setText(podText(need, sl, sp)[0]);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        final AlertDialog d = new AlertDialog.Builder(this).setTitle("Подготовить под заправленное?").setView(sv).setPositiveButton("Подготовить", null)
                .setNeutralButton("Как есть", (a, b) -> { bezPodgonki = true; printDialog(f, name, si, null); }).setNegativeButton("Отмена", null).create();
        d.setOnShowListener(a -> d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            String[] e = podText(need, sl, sp);
            if (e[1] != null) { toast(e[1]); return; }
            int[] slot = {-1, -1, -1, -1}; String[] to = new String[4];
            for (int i = 0; i < need.size(); i++) { Slot s = sl.get(sp.get(i).getSelectedItemPosition()); slot[need.get(i).id - 1] = s.id - 1; to[need.get(i).id - 1] = s.material; }
            d.dismiss();
            final AlertDialog wt = new AlertDialog.Builder(this).setMessage("Готовлю файл под заправленный пластик…").setCancelable(false).show();
            work.execute(() -> {
                try {
                    String nm = name.replaceAll("(?i)\\.gcode$", "") + "_podgotovlen.gcode";
                    File out = new File(getCacheDir(), "podgotovlen.gcode");
                    Podgonka.sdelat(f, out, si, slot, to);
                    SliceInfo ni = SliceInfo.read(out, nm);
                    for (SliceInfo.Filament t : ni.filaments) for (Slot s : sl) if (s.id == t.id) t.color = s.color;
                    ui.post(() -> { wt.dismiss(); bezPodgonki = true; printDialog(out, nm, ni, null); });
                } catch (Throwable x) { ui.post(() -> { wt.dismiss(); toast("Не подготовил: " + x.getMessage()); }); }
            });
        }));
        d.show();
        return true;
    }
    private boolean bezPodgonki;

    /** {что показать, почему нельзя (null — можно)} */
    private static String[] podText(List<SliceInfo.Filament> need, List<Slot> sl, List<Spinner> sp) {
        StringBuilder o = new StringBuilder();
        String net = null;
        boolean pla = false, petg = false;
        for (int i = 0; i < need.size(); i++) {
            SliceInfo.Filament t = need.get(i);
            Slot s = sl.get(sp.get(i).getSelectedItemPosition());
            for (int j = 0; j < i; j++) if (sp.get(j).getSelectedItemPosition() == sp.get(i).getSelectedItemPosition()) net = "Два пластика в одном слоте — выберите разные.";
            if (!s.has) net = "Слот " + s.id + " пуст: заправьте или выберите другой.";
            else if (t.id > 4 || s.id > 4) net = "Файл на пять и больше пластиков.";
            else if (!Podgonka.mozhno(t.type, s.material)) net = "Из " + t.type + " в " + s.material + " файл не перевести: другие скорости и форма нити. Нужна новая нарезка или " + t.type + ".";
            else if (!sameMaterial(t.type, s.material)) { String q = t.type + " → " + s.material + ": исправлю нагрев, стол, обдув и прижим нити.\n"; if (o.indexOf(q) < 0) o.append(q); }
            pla |= Podgonka.vid(s.material) == Podgonka.PLA; petg |= Podgonka.vid(s.material) == Podgonka.PETG;
        }
        if (net == null && pla && petg) o.append("⚠ В одной детали будут PLA и PETG: они плохо держатся друг за друга, деталь может расслоиться.\n");
        return new String[]{(net == null ? o.toString() : o + "⛔ " + net).trim(), net};
    }

    /** Простой .gcode: пластик N берётся из слота N — есть ли расхождение материала. */
    private boolean fixedMismatch(List<SliceInfo.Filament> tools, List<Slot> sl) {
        for (SliceInfo.Filament t : tools) for (Slot x : sl) if (x.id == t.id && x.has && !sameMaterial(t.type, x.material)) return true;
        return false;
    }

    /** Загрузка (без запуска) → проверка, что файл на принтере → запуск с привязкой катушек. */
    private boolean artWasPrinting;
    // ------------------------------------------------------------------ смена нарезки на ходу
    /** Новый файл отправлен, пока принтер печатает: пауза → стоп → продолжение новым файлом с того же слоя
     *  (слой, на котором стоим, печатается заново; та же деталь должна стоять на том же месте). */
    private void swapAsk(File f, String name, boolean lapse, JSONArray maps) {
        JSONObject d = last;
        final int reported = d == null ? 0 : d.optInt("printLayer", 0);
        final double progress = d == null ? 0 : d.optDouble("printProgress", 0);
        final String cur = d == null ? "" : d.optString("printFileName", "");
        File lp0 = new File(getFilesDir(), "lastprint.gcode");
        if (!lp0.exists() || !cur.equals(prefs.getString("lastPrintName", ""))) lp0 = new File(new File(getFilesDir(), "sliced"), cur);
        final File lp = lp0;
        final File out = new File(getFilesDir(), "swap.gcode");
        final String outName = SliceInfo.safeName(name.replaceAll("(_prod)?\\.gcode$", "") + "_prod.gcode");
        work.execute(() -> {
            try {
                List<Double> zsNew = Resume.layerZ(f);
                List<Double> zsCur = lp.exists() ? Resume.layerZ(lp) : zsNew;
                boolean est = reported < 1;
                int layer = est ? (lp.exists() ? Resume.layerAt(lp, progress) + 1 : 0) : reported;
                if (layer < 1 || zsCur.isEmpty() || zsNew.isEmpty()) {
                    ui.post(() -> new AlertDialog.Builder(this).setTitle("Принтер сейчас печатает")
                            .setMessage("Не знаю, на каком слое стоит печать «" + cur + "», — продолжить новым файлом с того же места не могу. "
                                    + "Дождитесь конца или остановите печать.").setPositiveButton("Понятно", null).show());
                    return;
                }
                double z = zsCur.get(Math.min(layer, zsCur.size()) - 1);
                Resume.Info ri = Resume.cut(f, out, z, 1.27);
                ui.post(() -> new AlertDialog.Builder(this).setTitle("🔁 Сменить нарезку на ходу")
                        .setMessage(String.format(Locale.ROOT, "Сейчас печатается «%s», слой %s%d (%.2f мм).\n\n"
                                + "Нажмёте «Продолжить новым» — принтер встанет на паузу, текущая печать остановится, и сразу продолжится «%s» "
                                + "с этого же слоя (%.2f мм, %d слоёв%s). Ниже ничего печататься не будет.\n\n"
                                + "Деталь не трогайте. Новый файл должен быть той же деталью на том же месте стола.", cur, est ? "≈" : "", layer, z,
                                name, z, ri.layers, ri.seconds > 200 ? String.format(Locale.ROOT, ", ≈%d мин", Math.round(ri.seconds / 60)) : ""))
                        .setPositiveButton("Продолжить новым", (dd, w) -> swapRun(out, outName, lapse, maps))
                        .setNegativeButton("Отмена", null).show());
            } catch (Throwable e) { ui.post(() -> toast("Не получилось собрать продолжение: " + e.getMessage())); }
        });
    }

    private void swapRun(File out, String outName, boolean lapse, JSONArray maps) {
        final FfClient c = client();
        toast("Пауза → стоп → продолжаю новым файлом");
        net.execute(() -> {
            try { c.job("pause"); Thread.sleep(8000); } catch (Throwable ignored) { }
            try { c.job("cancel"); } catch (Throwable e) { ui.post(() -> toast("Стоп не дошёл: " + FfClient.explain(e))); return; }
            long until = System.currentTimeMillis() + 180_000;
            boolean ready = false;
            while (System.currentTimeMillis() < until && !ready) {
                try { Thread.sleep(3000); } catch (InterruptedException e) { return; }
                try { ready = c.detail().optString("status", "").toLowerCase(Locale.ROOT).equals("ready"); } catch (Throwable ignored) { }
            }
            final boolean ok = ready;
            ui.post(() -> {
                swapping = true;
                if (ok) start(out, outName, false, false, lapse, maps);
                else new AlertDialog.Builder(this).setTitle("Принтер ещё не готов")
                        .setMessage("Печать остановлена, но принтер не перешёл в «готов». Подтвердите остановку на его экране и нажмите «Продолжить». Деталь не снимайте.")
                        .setPositiveButton("Продолжить", (d, w) -> { swapping = true; start(out, outName, false, false, lapse, maps); })
                        .setNegativeButton("Не продолжать", (d, w) -> swapping = false).show();
            });
        });
    }

    private boolean swapping;

    private boolean alive() { return !isFinishing() && !(android.os.Build.VERSION.SDK_INT >= 17 && isDestroyed()); }
    private static void safeDismiss(android.app.Dialog d) { try { if (d != null && d.isShowing()) d.dismiss(); } catch (Throwable ignored) { } }

    private String trustRoom = "";                             // «Отправить всё равно» — про место для этого файла больше не спорить
    private static String cutShown = "";                       // про какую обрезанную копию окно уже показали
    private String cutLine = "";                               // предупреждение про обрезанную копию для главного экрана
    private static String cap(String t) { return t == null || t.isEmpty() ? "" : t.substring(0, 1).toUpperCase(Locale.ROOT) + t.substring(1); }

    /** Итог отправки, который пришёл, пока приложение было закрыто. */
    private void showSendResult() {
        String r = prefs.getString("sendResult", "");
        if (r.isEmpty() || !alive()) return;
        prefs.edit().remove("sendResult").apply();
        new AlertDialog.Builder(this).setTitle("Отправка файла").setMessage(r).setPositiveButton("Понятно", null).show();
    }

    private void start(File f, String name, boolean lev, boolean flow, boolean lapse, JSONArray maps) {
        if (f != null && !swapping && last != null && busy(last) && name.toLowerCase(Locale.ROOT).endsWith(".gcode")) { swapAsk(f, name, lapse, maps); return; }
        swapping = false;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(16), px(20), px(8));
        final TextView msg = text(f == null ? "Запускаю печать…" : "Отправляю файл на принтер…", 15, T.fg, false);
        final ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(1000);
        l.addView(msg); l.addView(pb);
        final AlertDialog dlg = new AlertDialog.Builder(this).setView(l).setCancelable(false).show();
        final FfClient c = client();
        final String[] stage = {""};
        work.execute(() -> {
            try {
                if (f != null && name.toLowerCase(Locale.ROOT).endsWith(".gcode")) PrintJob.fixEnd(f);      // до копий: они должны совпасть с отправленным до байта
                if (f != null && name.toLowerCase(Locale.ROOT).endsWith(".gcode")) {      // для супер-паузы: высоты слоёв
                    File lp = new File(getFilesDir(), "lastprint.gcode");
                    try (InputStream in = new FileInputStream(f); OutputStream os = new FileOutputStream(lp)) {
                        byte[] b = new byte[65536]; int n;
                        while ((n = in.read(b)) > 0) os.write(b, 0, n);
                        prefs.edit().putString("lastPrintName", name).apply();
                        ArtLog.started(prefs, name, f);                                  // вид художественной печати — для галочек
                    } catch (Exception ignored) { }
                }
                if (f != null) {                                                    // копия файла и привязки — для «сколько смен и когда»
                    CopyWatch.keep(this, prefs, f, name, maps == null ? "[]" : maps.toString());
                }
                if (f != null) SendService.on(this, name);                          // экран погас или приложение свернули — отправка идёт дальше
                final long[] t0 = {0, 0, 0};
                PrintJob.run(c, f, name, lev, flow, lapse, maps,
                        (sent, total) -> {
                            long now = System.currentTimeMillis();
                            if (t0[0] == 0) { t0[0] = now; t0[1] = sent; }
                            if (now - t0[2] < 400 && sent < total) return;
                            t0[2] = now;
                            int pc = (int) (sent * 100 / Math.max(total, 1)); long left = sent > t0[1] && now - t0[0] > 4000 ? (now - t0[0]) * (total - sent) / (sent - t0[1]) / 1000 : -1;
                            boolean most = FfClient.route.startsWith("через"); double mbs = sent > t0[1] && now - t0[0] > 1500 ? (sent - t0[1]) / 1048.576 / (now - t0[0]) : 0;
                            String way = "\n" + (FfClient.route.isEmpty() ? "" : "Путь: " + FfClient.route) + String.format(Locale.ROOT, "\n%.1f из %.1f МБ", sent / 1048576.0, total / 1048576.0) + (mbs > 0 ? String.format(Locale.ROOT, ", %.2f МБ/с", mbs) : "");
                            String line = sent >= total ? (most ? "Файл на мосту — мост передаёт его принтеру…" : "Файл передан, жду ответа принтера…") : "Отправляю файл: " + pc + " %" + (left < 0 ? "" : left < 60 ? ", меньше минуты" : ", осталось " + (left / 60 + 1) + " мин") + way;
                            SendService.say(pc, line.replace("\n", " · "));
                            ui.post(() -> { pb.setProgress((int) (sent * 1000 / Math.max(total, 1))); msg.setText(line); });
                        },
                        st -> { stage[0] = st; ui.post(() -> { msg.setText(st.substring(0, 1).toUpperCase(Locale.ROOT) + st.substring(1) + "…"); pb.setIndeterminate(!st.startsWith("отправка файла")); }); }, name.equals(trustRoom));
                String dip = prefs.getString("deskIp", "");                          // ноутбуку-мосту (супер-пауза, агент) — после принтера: вместе они делили бы один Wi-Fi
                if (f != null && !dip.isEmpty() && name.toLowerCase(Locale.ROOT).endsWith(".gcode"))
                    side.execute(() -> { try { Desk.pushPrint(dip, prefs.getString("deskToken", ""), new File(getFilesDir(), "lastprint.gcode"), name); } catch (Throwable ignored) { } });
                prefs.edit().putString("speedMode", "normal").putString("sendResult", "✅ Печать «" + name + "» запущена").apply();
                ui.post(() -> { safeDismiss(dlg); if (!alive()) return; prefs.edit().remove("sendResult").apply(); toast(f != null && PrintJob.last.contains("записалось") ? "Файл на принтере целый, печать запущена" : "Печать запущена"); showTab(0); poll(); });
            } catch (Throwable e) {
                final String s0 = stage[0];
                final String why = "Не получилось: " + s0 + "\n\n" + FfClient.explain(e) + (s0.equals("запуск печати") ? "\n\nФайл уже лежит на принтере — его можно запустить с экрана принтера или из «Файлы на принтере»." : "");
                prefs.edit().putString("sendResult", why).apply();                    // приложение закрыли во время отправки — покажем, когда откроют
                ui.post(() -> {
                    safeDismiss(dlg);
                    if (!alive()) return;
                    prefs.edit().remove("sendResult").apply();
                    if (e instanceof CopyCheck.Cut) {                                   // обрезанная копия: печатать её незачем, но решает человек
                        new AlertDialog.Builder(this).setTitle("⚠ Файл на принтере не целый").setMessage(cap(e.getMessage()))
                                .setPositiveButton("Понятно", null)
                                .setNeutralButton("Запустить всё равно", (dd, w) -> start(null, name, lev, flow, lapse, maps)).show();
                        poll();
                        return;
                    }
                    if (e instanceof CopyCheck.Full) {
                        new AlertDialog.Builder(this).setTitle("⚠ На принтере нет места").setMessage(cap(e.getMessage()))
                                .setPositiveButton("Понятно", null)
                                .setNeutralButton("Отправить всё равно", (dd, w) -> { trustRoom = name; start(f, name, lev, flow, lapse, maps); }).show();
                        poll();
                        return;
                    }
                    new AlertDialog.Builder(this).setTitle("Не получилось: " + s0)
                            .setMessage(FfClient.explain(e) + (s0.equals("запуск печати") ? "\n\nФайл уже лежит на принтере — его можно запустить с экрана принтера или из «Файлы на принтере»." : ""))
                            .setPositiveButton("Понятно", null).show();
                    poll();
                });
                if (f != null && PrintJob.last.isEmpty()) PrintJob.last = "не отправлен на шаге «" + s0 + "»: " + String.valueOf(FfClient.explain(e)).split("\n")[0];
            } finally { if (f != null && !PrintJob.last.isEmpty()) CopyWatch.log(prefs, "«" + name + "»: " + PrintJob.last); SendService.off(this); }
        });
    }

    // ------------------------------------------------------------------ файлы на принтере
    private void sendLog() {
        String t = prefs.getString("sendLog", "");
        new AlertDialog.Builder(this).setTitle("Журнал отправок").setMessage(t.isEmpty() ? "Пока пусто. Здесь будет видно, сколько каждого файла записалось на принтер и сколько у него оставалось места." : t.replace("\n", "\n\n"))
                .setPositiveButton("Закрыть", null)
                .setNeutralButton("Скопировать", (d, w) -> { ((android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(android.content.ClipData.newPlainText("Журнал отправок", t)); toast("Скопировано"); }).show();
    }

    private void storedFiles() {
        final FfClient c = client();
        net.execute(() -> {
            try {
                JSONObject r = c.gcodeList();
                JSONArray names = r.optJSONArray("gcodeList"), det = r.optJSONArray("gcodeListDetail");
                double fr = -1;
                try { fr = CopyCheck.free(c.detail()); } catch (java.io.IOException ignored) { }
                final String title = "Файлы на принтере" + (fr < 0 ? "" : " · свободно " + CopyCheck.mem(fr) + (fr < 300 * CopyCheck.MB ? " ⚠ мало" : ""));
                final List<String> ns = new ArrayList<>();
                final List<JSONObject> ds = new ArrayList<>();
                if (names != null) for (int i = 0; i < names.length(); i++) {
                    Object o = names.opt(i);
                    String n = o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName", "") : String.valueOf(o);
                    if (n.isEmpty()) continue;
                    JSONObject dd = new JSONObject();
                    if (det != null) for (int j = 0; j < det.length(); j++) {
                        JSONObject x = det.optJSONObject(j);
                        if (x != null && n.equals(x.optString("gcodeFileName", ""))) dd = x;
                    }
                    ns.add(n); ds.add(dd);
                }
                ui.post(() -> {
                    if (ns.isEmpty()) { toast("На принтере нет файлов"); return; }
                    String[] items = new String[ns.size()];
                    for (int i = 0; i < items.length; i++) {
                        int t = (int) ds.get(i).optDouble("printingTime", 0);
                        double g = ds.get(i).optDouble("totalFilamentWeight", 0);
                        items[i] = ns.get(i) + (t > 0 ? "\n" + SliceInfo.hms(t) + (g > 0 ? String.format(Locale.ROOT, " · %.0f г", g) : "") : "");      // веса принтер часто не знает: ищет его только в начале файла
                    }
                    new AlertDialog.Builder(this).setTitle(title)
                            .setItems(items, (d, w) -> printDialog(null, ns.get(w), null, ds.get(w)))
                            .setNeutralButton("Журнал отправок", (d, w) -> sendLog())
                            .setNegativeButton("Закрыть", null).show();
                });
            } catch (Throwable e) { ui.post(() -> toast(FfClient.explain(e))); }
        });
    }
}
