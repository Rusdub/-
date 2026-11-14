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
    private static final int BG = 0xFF14161A, CARD = 0xFF1F2329, FG = 0xFFE8EAED, DIM = 0xFF9AA0A6,
            ACCENT = 0xFF4C8DFF, OK = 0xFF46B36A, WARN = 0xFFE0A030, BAD = 0xFFE05252;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService net = Executors.newSingleThreadExecutor();    // команды и опрос — по очереди
    private final ExecutorService work = Executors.newSingleThreadExecutor();   // копирование и отправка файла
    private SharedPreferences prefs;
    private JSONObject last;                 // последнее состояние принтера
    private boolean resumed, polling;
    private float dp;

    private TextView tvState, tvFile, tvProg, tvTemps, tvErr;
    private ProgressBar bar;
    private LinearLayout slotsRow;
    private Button bPause, bStop, bLight, bCam, bSend, bFiles;
    private ImageView cam;
    private volatile Thread camThread;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        dp = getResources().getDisplayMetrics().density;
        buildUi();
        if (!configured()) settings();
        handleIntent(getIntent());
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
            if (displayName(u).toLowerCase(Locale.ROOT).endsWith(".zip"))          // пакет каталога
                CatalogActivity.doImport(this, u, () -> startActivityForResult(new Intent(this, CatalogActivity.class), CATALOG));
            else prepare(u);
        }
    }

    @Override protected void onResume() { super.onResume(); resumed = true; poll(); }
    @Override protected void onPause() { super.onPause(); resumed = false; stopCam(); }

    // ------------------------------------------------------------------ экран
    private int px(float v) { return Math.round(v * dp); }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private GradientDrawable shape(int color, float radius) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color); g.setCornerRadius(px(radius));
        return g;
    }

    private LinearLayout card(String title) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setBackground(shape(CARD, 20));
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
        b.setText(s); b.setAllCaps(false); b.setTextColor(Color.WHITE); b.setTextSize(15);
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

    private static final String[] MODES = {"quiet", "normal", "fast", "auto"};
    private static final String[] MODE_NAMES = {"Тихий", "Средний", "Быстрый", "Авто"};
    private static final int[] MODE_SPEED = {60, 100, 130, 0};
    private final Button[] bMode = new Button[4];
    private TextView tvPct, tvSpeedHint, tvDot;
    private LinearLayout speedCard, camHolder;
    private Button bWatch, bSharp, bLapse, bAi, bCatalog;

    private void buildUi() {
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(BG);
        sv.setFillViewport(true);
        sv.setFitsSystemWindows(true);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(px(14), px(10), px(14), px(28));
        sv.addView(root);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout hl = new LinearLayout(this);
        hl.setOrientation(LinearLayout.VERTICAL);
        hl.addView(text("Creator 5 Pro", 24, FG, true));
        tvSub = text("", 12.5f, DIM, false);
        hl.addView(tvSub);
        head.addView(hl, new LinearLayout.LayoutParams(0, -2, 1));
        Button set = button("Настройки", 0xFF262B33);
        set.setTextSize(13.5f);
        set.setMinHeight(px(40)); set.setMinimumHeight(px(40));
        set.setOnClickListener(v -> settings());
        head.addView(set);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(-1, -2);
        hp.setMargins(px(4), px(4), 0, px(14));
        root.addView(head, hp);

        // --- состояние
        LinearLayout st = card(null);
        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout tl = new LinearLayout(this);
        tl.setOrientation(LinearLayout.VERTICAL);
        LinearLayout sr = new LinearLayout(this);
        sr.setGravity(Gravity.CENTER_VERTICAL);
        tvDot = new TextView(this);
        tvDot.setBackground(shape(DIM, 6));
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(px(11), px(11));
        dl.setMargins(0, px(2), px(9), 0);
        sr.addView(tvDot, dl);
        tvState = text("Подключение…", 21, FG, true);
        sr.addView(tvState);
        tl.addView(sr);
        tvFile = text("", 13.5f, DIM, false);
        tvFile.setPadding(0, px(3), 0, 0);
        tl.addView(tvFile);
        top.addView(tl, new LinearLayout.LayoutParams(0, -2, 1));
        tvPct = text("", 38, FG, true);
        top.addView(tvPct);
        st.addView(top);
        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        android.graphics.drawable.ClipDrawable fill = new android.graphics.drawable.ClipDrawable(shape(ACCENT, 6), Gravity.START, android.graphics.drawable.ClipDrawable.HORIZONTAL);
        android.graphics.drawable.LayerDrawable ld = new android.graphics.drawable.LayerDrawable(new android.graphics.drawable.Drawable[]{shape(0xFF2C323B, 6), fill});
        ld.setId(0, android.R.id.background); ld.setId(1, android.R.id.progress);
        bar.setProgressDrawable(ld);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, px(10));
        bp.setMargins(0, px(14), 0, px(10));
        st.addView(bar, bp);
        tvProg = text("", 14.5f, FG, false);
        tvProg.setLineSpacing(px(3), 1f);
        tvErr = text("", 14, BAD, false);
        tvErr.setVisibility(View.GONE);
        st.addView(tvProg); st.addView(tvErr);
        bPause = button("Пауза", 0xFF333A46);
        bStop = button("Стоп", 0xFFC64545);
        bPause.setOnClickListener(v -> pauseResume());
        bStop.setOnClickListener(v -> confirmStop());
        st.addView(row(bPause, bStop));
        root.addView(st);

        bSend = button("Выбрать файл и напечатать", ACCENT);
        bSend.setTextSize(17);
        bSend.setMinHeight(px(60)); bSend.setMinimumHeight(px(60));
        bSend.setOnClickListener(v -> pick());
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.setMargins(0, 0, 0, px(12));
        root.addView(bSend, sp);
        bCatalog = button("Каталог моделей", 0xFF2F6E4F);
        bCatalog.setTextSize(16);
        bCatalog.setMinHeight(px(54)); bCatalog.setMinimumHeight(px(54));
        bCatalog.setOnClickListener(v -> startActivityForResult(new Intent(this, CatalogActivity.class), CATALOG));
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-1, -2);
        cp.setMargins(0, 0, 0, px(12));
        root.addView(bCatalog, cp);

        // --- скорость (видна только во время печати)
        speedCard = card("Режим печати");
        LinearLayout seg = new LinearLayout(this);
        seg.setBackground(shape(0xFF14171C, 14));
        seg.setPadding(px(4), px(4), px(4), px(4));
        for (int i = 0; i < 4; i++) {
            final int k = i;
            Button b = new Button(this);
            b.setText(MODE_NAMES[i]); b.setAllCaps(false); b.setTextSize(13.5f); b.setTextColor(FG);
            b.setPadding(0, 0, 0, 0); b.setStateListAnimator(null);
            b.setMinHeight(px(44)); b.setMinimumHeight(px(44)); b.setMinWidth(0); b.setMinimumWidth(0);
            b.setOnClickListener(v -> setMode(k));
            bMode[i] = b;
            seg.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        speedCard.addView(seg);
        tvSpeedHint = text("", 13, DIM, false);
        tvSpeedHint.setPadding(0, px(10), 0, 0);
        speedCard.addView(tvSpeedHint);
        speedCard.setVisibility(View.GONE);
        root.addView(speedCard);

        // --- камера и слежение
        LinearLayout cc = card("Камера и слежение");
        camHolder = new LinearLayout(this);
        camHolder.setBackground(shape(0xFF0E1013, 14));
        camHolder.setClipToOutline(true);
        cam = new ImageView(this);
        cam.setAdjustViewBounds(true);
        camHolder.addView(cam, new LinearLayout.LayoutParams(-1, -2));
        camHolder.setVisibility(View.GONE);
        cc.addView(camHolder, new LinearLayout.LayoutParams(-1, -2));
        bCam = button("Показать камеру", 0xFF333A46);
        bLight = button("Свет", 0xFF333A46);
        bCam.setOnClickListener(v -> { if (camThread == null) startCam(); else stopCam(); });
        bLight.setOnClickListener(v -> toggleLight());
        cc.addView(row(bCam, bLight));
        bSharp = button("", 0xFF333A46);
        bSharp.setOnClickListener(v -> { prefs.edit().putBoolean("sharp", !prefs.getBoolean("sharp", true)).apply(); applySharp(); });
        bLapse = button("", 0xFF333A46);
        bLapse.setOnClickListener(v -> { prefs.edit().putBoolean("lapse2", !prefs.getBoolean("lapse2", true)).apply(); renderExtras(); });
        cc.addView(row(bSharp, bLapse));
        bWatch = button("", 0xFF333A46);
        bWatch.setOnClickListener(v -> toggleWatch());
        cc.addView(row(bWatch));
        bAi = button("", 0xFF333A46);
        bAi.setOnClickListener(v -> aiSettings());
        cc.addView(row(bAi));
        TextView wh = text("Слежение работает в фоне: прогресс и кнопки в шторке, уведомления при ошибке, остановке и по окончании. Таймлапс снимается, пока слежение включено, и после печати появляется в галерее.", 12.5f, DIM, false);
        wh.setPadding(0, px(10), 0, 0);
        cc.addView(wh);
        root.addView(cc);

        LinearLayout sc = card("Катушки в слотах");
        slotsRow = new LinearLayout(this);
        slotsRow.setOrientation(LinearLayout.HORIZONTAL);
        sc.addView(slotsRow);
        root.addView(sc);

        LinearLayout tc = card("Температуры");
        tvTemps = text("—", 15, FG, false);
        tvTemps.setLineSpacing(px(4), 1f);
        tc.addView(tvTemps);
        root.addView(tc);

        bFiles = button("Файлы на принтере", 0xFF262B33);
        bFiles.setOnClickListener(v -> storedFiles());
        root.addView(bFiles, new LinearLayout.LayoutParams(-1, -2));
        TextView foot = text("Телефон и принтер должны быть в одной сети Wi-Fi.", 12, DIM, false);
        foot.setPadding(px(4), px(14), 0, 0);
        root.addView(foot);
        setContentView(sv);
        renderWatch();
        renderExtras();
        applySharp();
        render(null, null);
    }

    // ------------------------------------------------------------------ режим печати и слежение
    private void setMode(int k) {
        prefs.edit().putString("speedMode", MODES[k]).apply();
        if (MODE_SPEED[k] > 0) send(c -> c.speed(MODE_SPEED[k]), null);
        else if (!prefs.getBoolean("watch", true)) { prefs.edit().putBoolean("watch", true).apply(); renderWatch(); }
        ensureWatch();
        renderModes(last);
    }

    private void renderModes(JSONObject d) {
        String mode = prefs.getString("speedMode", "normal");
        int speed = d == null ? 100 : (int) Math.round(d.optDouble("printSpeedAdjust", 100));
        for (int i = 0; i < 4; i++) {
            boolean on = MODES[i].equals(mode);
            bMode[i].setBackground(on ? shape(ACCENT, 11) : null);
            bMode[i].setTextColor(on ? Color.WHITE : DIM);
        }
        String h;
        switch (mode) {
            case "quiet": h = "Тише и аккуратнее, печать дольше."; break;
            case "fast": h = "Быстрее, но шумнее; на тонких деталях качество может упасть."; break;
            case "auto": h = "Приложение само меняет скорость: мелкие быстрые слои печатает медленнее, чтобы успевали остыть, длинные — быстрее. Нужно включённое слежение."; break;
            default: h = "Скорости как заданы в файле при нарезке.";
        }
        tvSpeedHint.setText("Сейчас " + speed + "%. " + h);
    }

    private void renderWatch() {
        boolean on = prefs.getBoolean("watch", true);
        bWatch.setText(on ? "Слежение за печатью: включено" : "Слежение за печатью: выключено");
        bWatch.setBackground(shape(on ? 0xFF24523A : 0xFF333A46, 14));
    }

    private void toggleWatch() {
        boolean on = !prefs.getBoolean("watch", true);
        prefs.edit().putBoolean("watch", on).apply();
        renderWatch();
        if (on) ensureWatch();
        else if (WatchService.running) startService(new Intent(this, WatchService.class).setAction(WatchService.ACT_QUIT));
    }

    /** Запустить фоновое слежение, если идёт печать и оно разрешено. */
    private void ensureWatch() {
        if (!prefs.getBoolean("watch", true) || WatchService.running || last == null || !busy(last)) return;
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
        new AlertDialog.Builder(this).setTitle("Принтер").setView(l)
                .setPositiveButton("Сохранить", (d, w) -> {
                    prefs.edit().putString("ip", ip.getText().toString().trim())
                            .putString("sn", sn.getText().toString().trim())
                            .putString("code", code.getText().toString().trim()).apply();
                    last = null;
                    render(null, null);
                    poll();
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ опрос состояния
    private void poll() {
        if (!resumed || polling || !configured()) return;
        polling = true;
        final FfClient c = client();
        net.execute(() -> {
            JSONObject d = null;
            Throwable err = null;
            try { d = c.detail(); } catch (Throwable e) { err = e; }
            final JSONObject fd = d;
            final Throwable fe = err;
            ui.post(() -> {
                polling = false;
                if (fd != null) last = fd;
                render(fd, fe);
                ui.removeCallbacksAndMessages("poll");
                ui.postAtTime(this::poll, "poll", android.os.SystemClock.uptimeMillis() + (busy(last) ? 2500 : 5000));
            });
        });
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
        bPause.setAlpha(bPause.isEnabled() ? 1f : 0.35f);
        bStop.setAlpha(bStop.isEnabled() ? 1f : 0.35f);
        bPause.setVisibility(printing ? View.VISIBLE : View.GONE);
        bStop.setVisibility(printing ? View.VISIBLE : View.GONE);
        bSend.setVisibility(printing ? View.GONE : View.VISIBLE);
        bCatalog.setVisibility(printing ? View.GONE : View.VISIBLE);
        bLight.setEnabled(has); bCam.setEnabled(has); bFiles.setEnabled(has);
        if (!has) { bar.setProgress(0); bar.setVisibility(View.GONE); tvProg.setText(""); tvPct.setText(""); speedCard.setVisibility(View.GONE); return; }
        if (d == null) return;

        tvSub.setText(d.optString("ipAddr", prefs.getString("ip", Defaults.IP)) + (d.optString("firmwareVersion", "").isEmpty() ? "" : " · прошивка " + d.optString("firmwareVersion", "")));
        boolean bad = st.equals("error") || !d.optString("errorCode", "").isEmpty();
        int sc = bad ? BAD : paused ? WARN : st.equals("ready") || st.equals("completed") ? OK : printing ? ACCENT : FG;
        tvState.setText(stateRu(d));
        tvState.setTextColor(bad || paused ? sc : FG);
        tvDot.setBackground(shape(sc, 6));
        String file = d.optString("printFileName", "");
        String ec = d.optString("errorCode", "");
        tvFile.setText((file.isEmpty() ? (st.equals("ready") ? "Можно отправлять файл" : "") : file) + (ec.isEmpty() ? "" : "\nКод ошибки принтера: " + ec));
        if (st.equals("completed")) tvFile.setText((file.isEmpty() ? "" : file + "\n") + "Снимите деталь и подтвердите завершение на экране принтера — до этого он не примет новый файл.");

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
                t += "\nОсталось примерно " + SliceInfo.hms(left) + String.format(Locale.ROOT, " · закончит около %02d:%02d", c.get(java.util.Calendar.HOUR_OF_DAY), c.get(java.util.Calendar.MINUTE));
            }
            tvProg.setText(t);
        } else {
            bar.setVisibility(printing ? View.VISIBLE : View.GONE);
            bar.setProgress(0); tvPct.setText("");
            tvProg.setText(printing ? "Нагрев и подготовка — первый слой начнётся через несколько минут." : "");
        }
        speedCard.setVisibility(extruding || paused ? View.VISIBLE : View.GONE);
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
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(sl.has ? color(sl.color, 0xFF777777) : 0x00000000);
            g.setStroke(px(2), 0xFF4A5059);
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
            slotsRow.addView(c, new LinearLayout.LayoutParams(0, -2, 1));
        }
    }

    private static int color(String hex, int def) {
        try { return Color.parseColor(hex.length() == 9 ? "#" + hex.substring(1, 7) : hex); } catch (Exception e) { return def; }
    }

    static class Slot { int id; boolean has; String material = "", color = ""; }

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

    private void confirmStop() {
        new AlertDialog.Builder(this).setTitle("Остановить печать?")
                .setMessage("Печать будет отменена полностью, продолжить её не получится.")
                .setPositiveButton("Остановить", (d, w) -> send(c -> c.job("cancel"), "Команда «стоп» отправлена"))
                .setNegativeButton("Не останавливать", null).show();
    }

    private void toggleLight() {
        boolean on = last != null && last.optString("lightStatus", "").equals("open");
        send(c -> c.light(!on), null);
    }

    // ------------------------------------------------------------------ камера (MJPEG, принтер отдаёт её только одному зрителю)
    private void startCam() {
        String url = last == null ? "" : last.optString("cameraStreamUrl", "");
        if (url.isEmpty()) url = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        camHolder.setVisibility(View.VISIBLE);
        bCam.setText("Скрыть камеру");
        camOn = true;
        applySharp();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        final BitmapFactory.Options opt = new BitmapFactory.Options();
        CameraHub.watch(url, new CameraHub.Listener() {
            private volatile boolean busyDecode;
            @Override public void onFrame(byte[] jpg) {
                if (busyDecode) return;                       // экран не успевает — пропускаем кадр, а не копим задержку
                busyDecode = true;
                final Bitmap bm = BitmapFactory.decodeByteArray(jpg, 0, jpg.length, opt);
                ui.post(() -> { if (camOn && bm != null) cam.setImageBitmap(bm); busyDecode = false; });
            }
            @Override public void onError(Throwable e) {
                ui.post(() -> { if (camOn) { toast("Камера недоступна. Её может смотреть другое приложение — принтер показывает её только одному."); stopCam(); } });
            }
        });
        camThread = Thread.currentThread();                    // признак «камера включена» для кнопки
    }

    private boolean camOn;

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
        bSharp.setText(on ? "Чётче: вкл" : "Чётче: выкл");
    }

    private void stopCam() {
        camOn = false;
        camThread = null;
        CameraHub.unwatch();
        camHolder.setVisibility(View.GONE);
        cam.setImageBitmap(null);
        bCam.setText("Показать камеру");
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    // ------------------------------------------------------------------ таймлапс и слежение камерой
    private void renderExtras() {
        bLapse.setText(prefs.getBoolean("lapse2", true) ? "Таймлапс: вкл" : "Таймлапс: выкл");
        boolean ai = prefs.getBoolean("aiOn", false) && !prefs.getString("aiKey", "").isEmpty();
        bAi.setText(ai ? "Слежение камерой (ИИ): включено" : "Слежение камерой (ИИ): настроить");
        bAi.setBackground(shape(ai ? 0xFF24523A : 0xFF333A46, 14));
    }

    private void aiSettings() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text("Раз в несколько минут приложение отправляет кадр с камеры нейросети Claude. Если она дважды подряд видит явный брак, приходит уведомление с кнопкой «Остановить печать».\n\nНужен ключ Claude API (console.anthropic.com) — это отдельная платная услуга. Кадры уходят в интернет.", 13, DIM, false));
        final CheckBox on = new CheckBox(this);
        on.setText("Включить слежение камерой");
        on.setChecked(prefs.getBoolean("aiOn", false));
        l.addView(on);
        final EditText key = field(l, "Ключ Claude API", prefs.getString("aiKey", ""), "sk-ant-…");
        l.addView(text("Модель", 13, DIM, false));
        final Spinner model = new Spinner(this);
        ArrayAdapter<String> ad = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"Opus 5.5 — точнее, дороже", "Haiku 5.5 — дешевле, проще"});
        ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        model.setAdapter(ad);
        model.setSelection(AiWatch.HAIKU.equals(prefs.getString("aiModel", AiWatch.OPUS)) ? 1 : 0);
        l.addView(model);
        l.addView(text("Проверять каждые", 13, DIM, false));
        final Spinner every = new Spinner(this);
        final int[] mins = {2, 5, 10, 15};
        ArrayAdapter<String> ae = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, new String[]{"2 минуты", "5 минут", "10 минут", "15 минут"});
        ae.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        every.setAdapter(ae);
        int cur = prefs.getInt("aiMin", 5);
        for (int i = 0; i < mins.length; i++) if (mins[i] == cur) every.setSelection(i);
        l.addView(every);
        final CheckBox pause = new CheckBox(this);
        pause.setText("При браке сразу ставить печать на паузу");
        pause.setChecked(prefs.getBoolean("aiPause", false));
        l.addView(pause);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle("Слежение камерой").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    prefs.edit().putBoolean("aiOn", on.isChecked()).putString("aiKey", key.getText().toString().trim())
                            .putString("aiModel", model.getSelectedItemPosition() == 1 ? AiWatch.HAIKU : AiWatch.OPUS)
                            .putInt("aiMin", mins[every.getSelectedItemPosition()]).putBoolean("aiPause", pause.isChecked()).apply();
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
        if (rq == PICK && rc == RESULT_OK && data != null && data.getData() != null) {
            Uri u = data.getData();
            if (displayName(u).toLowerCase(Locale.ROOT).endsWith(".zip")) CatalogActivity.doImport(this, u, null);
            else prepare(u);
        }
        if (rq == CATALOG && rc == RESULT_OK && data != null) {
            File f = new File(data.getStringExtra(CatalogActivity.EXTRA_FILE));
            String name = data.getStringExtra(CatalogActivity.EXTRA_NAME);
            printDialog(f, name, SliceInfo.read(f, name), null);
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
    private void printDialog(File f, String name, SliceInfo si, JSONObject stored) {
        final boolean isStored = f == null;
        if (!isStored && !si.sliced) {
            new AlertDialog.Builder(this).setTitle("Файл не нарезан")
                    .setMessage("«" + name + "» — это модель или проект, а не задание для принтера.\n\nПринтер печатает только нарезанный файл (.gcode.3mf или .gcode). Попросите Claude прислать файл «для печати».")
                    .setPositiveButton("Понятно", null).show();
            return;
        }
        final List<Slot> sl = slots(last);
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
                GradientDrawable g = new GradientDrawable();
                g.setShape(GradientDrawable.OVAL); g.setColor(color(t.color, 0xFF777777)); g.setStroke(px(1), 0xFF5A6068);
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
        TextView sep = text("Проверьте сами — приложение этого не видит:", 13, DIM, false);
        sep.setPadding(0, px(10), 0, 0);
        l.addView(sep);
        l.addView(clean);

        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        final AlertDialog dlg = new AlertDialog.Builder(this).setTitle("Печать").setView(sv)
                .setPositiveButton("Печатать", null).setNegativeButton("Отмена", null).create();
        final Runnable check = () -> {
            StringBuilder w = new StringBuilder();
            boolean dup = false;
            for (int i = 0; i < spins.size(); i++) {
                Slot s = sl.get(spins.get(i).getSelectedItemPosition());
                SliceInfo.Filament t = tools.get(i);
                if (!s.has) w.append("Пластик ").append(t.id).append(": слот ").append(s.id).append(" пуст.\n");
                else if (!sameMaterial(t.type, s.material))
                    w.append("Пластик ").append(t.id).append(": файл нарезан под ").append(t.type).append(", а в слоте ").append(s.id).append(" — ")
                            .append(s.material).append(". Температуры будут от ").append(t.type).append(".\n");
                for (int j = 0; j < i; j++) if (spins.get(j).getSelectedItemPosition() == spins.get(i).getSelectedItemPosition()) dup = true;
            }
            if (dup) w.append("Два пластика назначены на один слот.\n");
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
                start(f, isStored ? name : SliceInfo.safeName(name), lev.isChecked(), flow.isChecked(), lapse.isChecked(), maps);
            });
        });
        dlg.show();
    }

    /** Загрузка (без запуска) → проверка, что файл на принтере → запуск с привязкой катушек. */
    private void start(File f, String name, boolean lev, boolean flow, boolean lapse, JSONArray maps) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(16), px(20), px(8));
        final TextView msg = text(f == null ? "Запускаю печать…" : "Отправляю файл на принтер…", 15, FG, false);
        final ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(1000);
        l.addView(msg); l.addView(pb);
        final AlertDialog dlg = new AlertDialog.Builder(this).setView(l).setCancelable(false).show();
        final FfClient c = client();
        work.execute(() -> {
            String stage = "проверка принтера";
            try {
                JSONObject d = c.detail();
                String st = status(d);
                if (!st.equals("ready"))
                    throw new FfClient.ApiException(2, "busy");
                if (f != null) {
                    stage = "отправка файла";
                    final long size = f.length();
                    try (InputStream in = new FileInputStream(f)) {
                        c.upload(in, size, name, (sent, total) -> ui.post(() -> pb.setProgress((int) (sent * 1000 / Math.max(total, 1)))));
                    }
                    stage = "проверка файла на принтере";
                    ui.post(() -> { msg.setText("Файл отправлен. Проверяю…"); pb.setIndeterminate(true); });
                    boolean found = false;
                    for (int k = 0; k < 6 && !found; k++) {
                        JSONArray list = c.gcodeList().optJSONArray("gcodeList");
                        if (list != null) for (int i = 0; i < list.length(); i++) {
                            Object o = list.opt(i);
                            String n = o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName", "") : String.valueOf(o);
                            if (n.equals(name)) found = true;
                        }
                        if (!found) Thread.sleep(1000);
                    }
                    if (!found) throw new java.io.IOException("файл загружен, но принтер не показывает его в списке. Печать не запущена.");
                }
                stage = "запуск печати";
                ui.post(() -> { msg.setText("Запускаю печать…"); pb.setIndeterminate(true); });
                c.printGcode(name, lev, flow, lapse, maps);
                prefs.edit().putString("speedMode", "normal").apply();
                ui.post(() -> { dlg.dismiss(); toast("Печать запущена"); poll(); });
            } catch (Throwable e) {
                final String s = stage;
                ui.post(() -> {
                    dlg.dismiss();
                    new AlertDialog.Builder(this).setTitle("Не получилось: " + s)
                            .setMessage(FfClient.explain(e) + (s.equals("запуск печати") ? "\n\nФайл уже лежит на принтере — его можно запустить с экрана принтера или из «Файлы на принтере»." : ""))
                            .setPositiveButton("Понятно", null).show();
                    poll();
                });
            }
        });
    }

    // ------------------------------------------------------------------ файлы на принтере
    private void storedFiles() {
        final FfClient c = client();
        net.execute(() -> {
            try {
                JSONObject r = c.gcodeList();
                JSONArray names = r.optJSONArray("gcodeList"), det = r.optJSONArray("gcodeListDetail");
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
                        items[i] = ns.get(i) + (t > 0 ? "\n" + SliceInfo.hms(t) + String.format(Locale.ROOT, " · %.0f г", g) : "");
                    }
                    new AlertDialog.Builder(this).setTitle("Файлы на принтере")
                            .setItems(items, (d, w) -> printDialog(null, ns.get(w), null, ds.get(w)))
                            .setNegativeButton("Закрыть", null).show();
                });
            } catch (Throwable e) { ui.post(() -> toast(FfClient.explain(e))); }
        });
    }
}
