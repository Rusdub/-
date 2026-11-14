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
    private static final int PICK = 1;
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
        Uri u = null;
        if (Intent.ACTION_VIEW.equals(i.getAction())) u = i.getData();
        else if (Intent.ACTION_SEND.equals(i.getAction())) u = i.getParcelableExtra(Intent.EXTRA_STREAM);
        if (u != null) { i.setAction(null); prepare(u); }
    }

    @Override protected void onResume() { super.onResume(); resumed = true; poll(); }
    @Override protected void onPause() { super.onPause(); resumed = false; stopCam(); }

    // ------------------------------------------------------------------ экран
    private int px(float v) { return Math.round(v * dp); }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private LinearLayout card() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable g = new GradientDrawable();
        g.setColor(CARD); g.setCornerRadius(px(14));
        l.setBackground(g);
        l.setPadding(px(16), px(14), px(16), px(14));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.setMargins(0, 0, 0, px(12));
        l.setLayoutParams(p);
        return l;
    }

    private Button button(String s, int color) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextColor(Color.WHITE); b.setTextSize(15);
        GradientDrawable g = new GradientDrawable();
        g.setColor(color); g.setCornerRadius(px(10));
        b.setBackground(g);
        b.setMinHeight(px(48)); b.setMinimumHeight(px(48));
        return b;
    }

    private LinearLayout row(View... vs) {
        LinearLayout r = new LinearLayout(this);
        r.setOrientation(LinearLayout.HORIZONTAL);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(i == 0 ? 0 : px(8), px(8), 0, 0);
            r.addView(vs[i], p);
        }
        return r;
    }

    private void buildUi() {
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(BG);
        sv.setFillViewport(true);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(px(14), px(14), px(14), px(24));
        sv.addView(root);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = text("Creator 5 Pro", 22, FG, true);
        head.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        Button set = button("Настройки", 0xFF2C313A);
        set.setOnClickListener(v -> settings());
        head.addView(set);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(-1, -2);
        hp.setMargins(0, 0, 0, px(12));
        root.addView(head, hp);

        LinearLayout st = card();
        tvState = text("Подключение…", 20, FG, true);
        tvFile = text("", 14, DIM, false);
        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        tvProg = text("", 14, FG, false);
        tvErr = text("", 14, BAD, false);
        tvErr.setVisibility(View.GONE);
        st.addView(tvState); st.addView(tvFile);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
        bp.setMargins(0, px(8), 0, px(4));
        st.addView(bar, bp);
        st.addView(tvProg); st.addView(tvErr);
        bPause = button("Пауза", 0xFF3A4150);
        bStop = button("Стоп", BAD);
        bPause.setOnClickListener(v -> pauseResume());
        bStop.setOnClickListener(v -> confirmStop());
        st.addView(row(bPause, bStop));
        root.addView(st);

        bSend = button("Выбрать файл и напечатать", ACCENT);
        bSend.setTextSize(17);
        bSend.setMinHeight(px(58)); bSend.setMinimumHeight(px(58));
        bSend.setOnClickListener(v -> pick());
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.setMargins(0, 0, 0, px(12));
        root.addView(bSend, sp);

        LinearLayout tc = card();
        tc.addView(text("Температуры", 13, DIM, false));
        tvTemps = text("—", 15, FG, false);
        tc.addView(tvTemps);
        root.addView(tc);

        LinearLayout sc = card();
        sc.addView(text("Катушки в слотах", 13, DIM, false));
        slotsRow = new LinearLayout(this);
        slotsRow.setOrientation(LinearLayout.HORIZONTAL);
        sc.addView(slotsRow);
        root.addView(sc);

        LinearLayout cc = card();
        cam = new ImageView(this);
        cam.setAdjustViewBounds(true);
        cam.setVisibility(View.GONE);
        cc.addView(cam, new LinearLayout.LayoutParams(-1, -2));
        bCam = button("Камера", 0xFF3A4150);
        bLight = button("Свет", 0xFF3A4150);
        bFiles = button("Файлы на принтере", 0xFF3A4150);
        bCam.setOnClickListener(v -> { if (camThread == null) startCam(); else stopCam(); });
        bLight.setOnClickListener(v -> toggleLight());
        bFiles.setOnClickListener(v -> storedFiles());
        cc.addView(row(bCam, bLight));
        cc.addView(row(bFiles));
        root.addView(cc);

        root.addView(text("Работает только в одной сети Wi-Fi с принтером, режим LAN на принтере включён.", 12, DIM, false));
        setContentView(sv);
        render(null, null);
    }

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

    private static String stateRu(JSONObject d) {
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
            if (last == null) { tvState.setText("Нет связи"); tvState.setTextColor(BAD); }
        } else if (d != null) tvErr.setVisibility(View.GONE);
        JSONObject s = d != null ? d : last;
        boolean has = s != null;
        String st = status(s);
        boolean printing = has && busy(s);
        boolean paused = st.equals("pause") || st.equals("paused");
        bPause.setEnabled(has && (paused || st.equals("printing")));
        bPause.setText(paused ? "Продолжить" : "Пауза");
        bStop.setEnabled(printing);
        bPause.setAlpha(bPause.isEnabled() ? 1f : 0.4f);
        bStop.setAlpha(bStop.isEnabled() ? 1f : 0.4f);
        bLight.setEnabled(has); bCam.setEnabled(has); bFiles.setEnabled(has);
        if (!has) { bar.setProgress(0); tvProg.setText(""); return; }
        if (d == null) return;

        tvState.setText(stateRu(d));
        tvState.setTextColor(st.equals("error") || !d.optString("errorCode", "").isEmpty() ? BAD
                : paused ? WARN : st.equals("ready") || st.equals("completed") ? OK : FG);
        String file = d.optString("printFileName", "");
        String ec = d.optString("errorCode", "");
        tvFile.setText((file.isEmpty() ? "" : file) + (ec.isEmpty() ? "" : (file.isEmpty() ? "" : "\n") + "Код ошибки принтера: " + ec));
        if (st.equals("completed")) tvFile.setText((file.isEmpty() ? "" : file + "\n") + "Снимите деталь и подтвердите завершение на экране принтера — до этого он не примет новый файл.");

        if (printing && sane(d)) {
            double p = d.optDouble("printProgress", 0);
            bar.setProgress((int) Math.round(p * 1000));
            int dur = (int) d.optDouble("printDuration", 0);
            String left = p >= 0.02 && dur > 0 ? " · осталось примерно " + SliceInfo.hms((int) (dur * (1 - p) / p)) : "";
            tvProg.setText(String.format(Locale.ROOT, "%.0f%%", p * 100) + " · слой " + d.optInt("printLayer", 0) + " из "
                    + d.optInt("targetPrintLayer", 0) + " · идёт " + SliceInfo.hms(dur) + left);
        } else { bar.setProgress(0); tvProg.setText(""); }

        StringBuilder t = new StringBuilder();
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        if (nt != null) for (int i = 0; i < nt.length(); i++) {
            t.append("Сопло ").append(i + 1).append(": ").append(Math.round(nt.optDouble(i, 0))).append("°");
            int tg = ntt == null ? 0 : (int) Math.round(ntt.optDouble(i, 0));
            if (tg > 0) t.append(" → ").append(tg).append("°");
            t.append(i % 2 == 0 ? "     " : "\n");
        }
        t.append("Стол: ").append(Math.round(d.optDouble("platTemp", 0))).append("°");
        if (d.optDouble("platTargetTemp", 0) > 0) t.append(" → ").append(Math.round(d.optDouble("platTargetTemp", 0))).append("°");
        t.append("     Камера: ").append(Math.round(d.optDouble("chamberTemp", 0))).append("°");
        if (d.optString("doorStatus", "").equals("open")) t.append("\nДверца открыта");
        tvTemps.setText(t);
        bLight.setText(d.optString("lightStatus", "").equals("open") ? "Свет: вкл" : "Свет: выкл");

        slotsRow.removeAllViews();
        for (Slot sl : slots(d)) {
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setGravity(Gravity.CENTER_HORIZONTAL);
            View dot = new View(this);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(sl.has ? color(sl.color, 0xFF777777) : 0x00000000);
            g.setStroke(px(2), 0xFF5A6068);
            dot.setBackground(g);
            LinearLayout.LayoutParams dpn = new LinearLayout.LayoutParams(px(34), px(34));
            dpn.setMargins(0, px(8), 0, px(4));
            c.addView(dot, dpn);
            TextView n = text(sl.id + ": " + (sl.has ? (sl.material.isEmpty() ? "?" : sl.material) : "пусто"), 13, sl.has ? FG : DIM, false);
            n.setGravity(Gravity.CENTER);
            c.addView(n);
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
        final String u = url;
        cam.setVisibility(View.VISIBLE);
        bCam.setText("Камера: выключить");
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Thread t = new Thread(() -> {
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) new URL(u).openConnection();
                c.setConnectTimeout(6000); c.setReadTimeout(15000);
                InputStream in = new java.io.BufferedInputStream(c.getInputStream(), 65536);
                java.io.ByteArrayOutputStream frame = new java.io.ByteArrayOutputStream(200000);
                int prev = -1, b;
                boolean inside = false;
                long shown = 0;
                while (camThread == Thread.currentThread() && (b = in.read()) >= 0) {
                    if (!inside) {
                        if (prev == 0xFF && b == 0xD8) { inside = true; frame.reset(); frame.write(0xFF); frame.write(0xD8); }
                    } else {
                        frame.write(b);
                        if (prev == 0xFF && b == 0xD9) {
                            inside = false;
                            long now = System.currentTimeMillis();
                            if (now - shown >= 150) {
                                shown = now;
                                byte[] jpg = frame.toByteArray();
                                Bitmap bm = BitmapFactory.decodeByteArray(jpg, 0, jpg.length);
                                if (bm != null) ui.post(() -> { if (camThread != null) cam.setImageBitmap(bm); });
                            }
                        } else if (frame.size() > 4_000_000) inside = false;
                    }
                    prev = b;
                }
            } catch (Throwable e) {
                if (camThread == Thread.currentThread())
                    ui.post(() -> { toast("Камера недоступна. Её может смотреть другое приложение — принтер показывает её только одному."); stopCam(); });
            } finally { if (c != null) c.disconnect(); }
        });
        camThread = t;
        t.start();
    }

    private void stopCam() {
        Thread t = camThread;
        camThread = null;
        if (t != null) t.interrupt();
        cam.setVisibility(View.GONE);
        cam.setImageBitmap(null);
        bCam.setText("Камера");
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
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
        if (rq == PICK && rc == RESULT_OK && data != null && data.getData() != null) prepare(data.getData());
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
        if (!tools.isEmpty() && !sl.isEmpty()) {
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
            warn.setText(w.toString().trim());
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
