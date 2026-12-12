package app.c5print;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Камера принтера во весь экран: щипок — зум (до 8×), двойное касание — приблизить/вернуть, перетаскивание — сдвиг.
 * Последние ~2 минуты кадров держатся в памяти: можно остановить, листать по кадру, перематывать и смотреть замедленно.
 * Запись в MP4 (галерея, Movies/PechatC5): обычная или слоумо (2×–8×) с плавными промежуточными кадрами.
 * Частота кадров регулируется (макс, 15, 10, 5, 2 к/с) — меньше кадров, дольше буфер и легче телефону.
 */
public class CamActivity extends Activity {
    private static final long MAX_BYTES = 80L << 20, MAX_MS = 180_000;
    private static final int[] FPS = {0, 15, 10, 5, 2};
    private static final float[] SPEED = {1f, 0.5f, 0.25f, 0.125f};
    private static final String[] SPEED_T = {"1×", "½×", "¼×", "⅛×"};
    private static final int[] SLOW = {1, 2, 4, 8};
    /** Гиперлапс: во сколько раз быстрее жизни. Кадры пишутся редко (раз в ускорение/30 с) — часы печати влезают в память. */
    private static final int[] HYPER = {1, 10, 30, 60, 120, 300, 600};
    private int hyperK;
    private long lastRecT;
    private TextView bHyper;

    private static final class Frame { final byte[] jpg; final long t; Frame(byte[] j, long t) { jpg = j; this.t = t; } }

    private final ArrayList<Frame> buf = new ArrayList<>();
    private long bufBytes;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService dec = Executors.newSingleThreadExecutor(), io = Executors.newSingleThreadExecutor();
    private SharedPreferences prefs;
    private float dp;
    private String url;
    private boolean resumed, live = true, playing, lightOn, bridge;
    private TextView bInfo;
    private int pos = -1, fpsK, speedK, slowK;
    private long lastAccepted, fpsAt;
    private int fpsCount;
    private float fpsShown;
    private volatile boolean decoding;

    // запись
    private boolean rec;
    private File recDir;
    private int recIdx;
    private final ArrayList<Long> recT = new ArrayList<>();
    private long recStart;

    private ZoomView zv;
    private TextView tvTop, tvTime, tvRec, bPlay, bLive, bSpeed, bFps, bSlow, bRec, bLight;
    private SeekBar seek;
    private boolean seeking;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        dp = getResources().getDisplayMetrics().density;
        url = getIntent().getStringExtra("url");
        if (url == null || url.isEmpty()) url = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        lightOn = getIntent().getBooleanExtra("light", false);
        bridge = getIntent().getBooleanExtra("bridge", false);
        fpsK = Math.max(0, Math.min(FPS.length - 1, prefs.getInt("camFpsK", 0)));
        slowK = Math.max(0, Math.min(SLOW.length - 1, prefs.getInt("camSlowK", 0)));
        hyperK = Math.max(0, Math.min(HYPER.length - 1, prefs.getInt("camHyperK", 0)));
        if (hyperK > 0) slowK = 0;
        Theme T = Theme.current(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(Color.BLACK);
        getWindow().setNavigationBarColor(Color.BLACK);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        zv = new ZoomView(this);
        if (prefs.getBoolean("sharp", true)) {
            float c = 1.35f, t = (1 - c) * 128 + 12;
            android.graphics.ColorMatrix m = new android.graphics.ColorMatrix(new float[]{c, 0, 0, 0, t, 0, c, 0, 0, t, 0, 0, c, 0, t, 0, 0, 0, 1, 0});
            android.graphics.ColorMatrix sat = new android.graphics.ColorMatrix();
            sat.setSaturation(1.25f);
            m.preConcat(sat);
            zv.paint.setColorFilter(new android.graphics.ColorMatrixColorFilter(m));
        }
        root.addView(zv, new FrameLayout.LayoutParams(-1, -1));

        // верх: назад, состояние, свет
        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setPadding(px(10), px(10), px(10), px(10));
        top.setBackground(new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xAA000000, 0x00000000}));
        TextView back = chip("←  Назад", 0x55000000);
        back.setOnClickListener(v -> finish());
        top.addView(back);
        tvTop = txt("", 13, 0xFFFFFFFF);
        tvTop.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        tvTop.setPadding(px(12), 0, 0, 0);
        top.addView(tvTop, new LinearLayout.LayoutParams(0, -2, 1));
        tvRec = txt("", 13, 0xFFFF4D6D);
        tvRec.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        tvRec.setPadding(0, 0, px(10), 0);
        top.addView(tvRec);
        bLight = chip("", 0x55000000);
        bLight.setOnClickListener(v -> toggleLight());
        top.addView(bLight);
        root.addView(top, new FrameLayout.LayoutParams(-1, -2, Gravity.TOP));

        // низ: шкала буфера, кнопки
        LinearLayout bot = new LinearLayout(this);
        bot.setOrientation(LinearLayout.VERTICAL);
        bot.setPadding(px(12), px(16), px(12), px(14));
        bot.setBackground(new HudFrame(GradientDrawable.Orientation.BOTTOM_TOP, new int[]{0xDD000000, 0x00000000}));
        LinearLayout sr = new LinearLayout(this);
        sr.setGravity(Gravity.CENTER_VERTICAL);
        seek = new SeekBar(this);
        seek.setMax(1000);
        seek.getProgressDrawable().setTint(T.accent);
        seek.getThumb().setTint(T.accent);
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean user) {
                if (!user) return;
                synchronized (buf) { if (buf.isEmpty()) return; pos = Math.round(p / 1000f * (buf.size() - 1)); }
                live = false; playing = false; showPos();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { seeking = true; }
            @Override public void onStopTrackingTouch(SeekBar s) { seeking = false; }
        });
        sr.addView(seek, new LinearLayout.LayoutParams(0, -2, 1));
        tvTime = txt("", 12, 0xFFCFE8FF);
        tvTime.setTypeface(Typeface.MONOSPACE);
        sr.addView(tvTime);
        bot.addView(sr);

        LinearLayout r1 = new LinearLayout(this);
        r1.setGravity(Gravity.CENTER);
        TextView bBack5 = btn("⏪ 5с"), bPrev = btn("⏮ кадр"), bNext = btn("кадр ⏭"), bFwd5 = btn("5с ⏩");
        bPlay = btn("⏸");
        bLive = btn("● LIVE");
        bBack5.setOnClickListener(v -> jump(-5000));
        bFwd5.setOnClickListener(v -> jump(5000));
        bPrev.setOnClickListener(v -> step(-1));
        bNext.setOnClickListener(v -> step(1));
        bPlay.setOnClickListener(v -> togglePlay());
        bLive.setOnClickListener(v -> goLive());
        for (TextView t : new TextView[]{bBack5, bPrev, bPlay, bNext, bFwd5}) r1.addView(t, lp());
        bot.addView(r1);
        LinearLayout r2 = new LinearLayout(this);
        r2.setGravity(Gravity.CENTER);
        bSpeed = btn("");
        bSpeed.setOnClickListener(v -> { speedK = (speedK + 1) % SPEED.length; if (live && SPEED[speedK] < 1) startSlowView(); updateUi(); });
        bFps = btn("");
        bFps.setOnClickListener(v -> { fpsK = (fpsK + 1) % FPS.length; prefs.edit().putInt("camFpsK", fpsK).apply(); updateUi(); });
        bSlow = btn("");
        bSlow.setOnClickListener(v -> {
            if (rec) return;
            slowK = (slowK + 1) % SLOW.length;
            if (slowK > 0) hyperK = 0;                                 // слоумо и гиперлапс — что-то одно
            prefs.edit().putInt("camSlowK", slowK).putInt("camHyperK", hyperK).apply(); updateUi();
        });
        bHyper = btn("");
        bHyper.setOnClickListener(v -> pickHyper());
        bRec = btn("");
        bRec.setOnClickListener(v -> { if (HyperService.running) { HyperService.stop(this); Toast.makeText(this, "Гиперлапс останавливается и собирается — придёт уведомление", Toast.LENGTH_LONG).show(); } else if (rec) stopRec(); else startRec(); });
        TextView bSave = btn("💾 буфер");
        bSave.setOnClickListener(v -> saveBuffer());
        TextView bVid = btn("🎬 Видео");
        bVid.setOnClickListener(v -> startActivity(new android.content.Intent(this, VideosActivity.class)));
        for (TextView t : new TextView[]{bLive, bSpeed, bFps}) r2.addView(t, lp());
        bot.addView(r2);
        LinearLayout r3 = new LinearLayout(this);
        r3.setGravity(Gravity.CENTER);
        for (TextView t : new TextView[]{bRec, bSlow, bHyper, bSave, bVid}) r3.addView(t, lp());
        bot.addView(r3);
        if (bridge) bot.addView(bridgePanel(), 0);
        root.addView(bot, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
        setContentView(root);
        updateUi();
    }

    private LinearLayout.LayoutParams lp() {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
        p.setMargins(px(3), px(6), px(3), 0);
        return p;
    }

    private int px(float v) { return Math.round(v * dp); }

    private TextView txt(String s, float sp, int c) { TextView t = new TextView(this); t.setText(s); t.setTextSize(sp); t.setTextColor(c); return t; }

    private TextView chip(String s, int bg) {
        TextView t = txt(s, 13, 0xFFFFFFFF);
        t.setPadding(px(12), px(7), px(12), px(7));
        GradientDrawable g = new HudFrame();
        g.setColor(bg); g.setCornerRadius(px(14)); g.setStroke(px(1), 0x33FFFFFF);
        t.setBackground(g);
        return t;
    }

    private TextView btn(String s) {
        TextView t = chip(s, 0x33FFFFFF);
        t.setGravity(Gravity.CENTER);
        t.setTextSize(12.5f);
        t.setSingleLine(true);
        t.setPadding(px(4), px(10), px(4), px(10));
        return t;
    }

    private void setBg(TextView t, int fill, int stroke) {
        GradientDrawable g = new HudFrame();
        g.setColor(fill); g.setCornerRadius(px(14)); g.setStroke(px(1), stroke);
        t.setBackground(g);
    }

    // ------------------------------------------------------------------ поток
    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        connect();
        ui.post(tick);
    }

    @Override protected void onPause() {
        super.onPause();
        resumed = false;
        CameraHub.unwatch();
        ui.removeCallbacksAndMessages(null);
        if (rec) {
            if (HYPER[hyperK] > 1 && !isChangingConfigurations()) {          // гиперлапс не прерываем — пишет фоновый сервис до конца печати
                rec = false;
                long[] t = new long[recT.size()];
                for (int i = 0; i < t.length; i++) t[i] = recT.get(i);
                HyperService.start(getApplicationContext(), url, HYPER[hyperK], recDir, t, recStart);
            } else stopRec();
        }
    }

    @Override protected void onDestroy() { super.onDestroy(); dec.shutdown(); io.shutdown(); }

    private void connect() {
        tvTop.setText("подключение…");
        CameraHub.watch(url, new CameraHub.Listener() {
            @Override public void onFrame(byte[] jpg) { ui.post(() -> onJpeg(jpg)); }
            @Override public void onError(Throwable e) {
                ui.post(() -> {
                    tvTop.setText("камера недоступна — повтор…");
                    if (resumed) ui.postDelayed(() -> { if (resumed) connect(); }, 2500);
                });
            }
        });
    }

    private void onJpeg(byte[] jpg) {
        long now = SystemClock.uptimeMillis();
        int cap = FPS[fpsK];
        if (cap > 0 && now - lastAccepted < 1000 / cap - 8) return;   // частота кадров: лишние пропускаем
        lastAccepted = now;
        fpsCount++;
        if (now - fpsAt >= 1000) { fpsShown = fpsCount * 1000f / (now - fpsAt); fpsCount = 0; fpsAt = now; }
        synchronized (buf) {
            buf.add(new Frame(jpg, now));
            bufBytes += jpg.length;
            int drop = 0;
            while (buf.size() - drop > 2 && (bufBytes > MAX_BYTES || now - buf.get(drop).t > MAX_MS)) { bufBytes -= buf.get(drop).jpg.length; drop++; }
            if (drop > 0) { buf.subList(0, drop).clear(); if (!live) pos = Math.max(0, pos - drop); }
        }
        if (rec && HYPER[hyperK] > 1 && now - lastRecT < HYPER[hyperK] * 1000L / 30 - 15) { if (live) show(jpg); return; }
        if (rec) {
            lastRecT = now;
            if (HYPER[hyperK] > 1 && recIdx % 50 == 0 && getCacheDir().getUsableSpace() < (300L << 20)) {   // память кончается — сохраняем, что есть
                ui.post(() -> { if (rec) { Toast.makeText(this, "Мало места в телефоне — гиперлапс остановлен и сохраняется", Toast.LENGTH_LONG).show(); stopRec(); } });
            }
            final int idx = recIdx++;
            recT.add(now);
            final File dir = recDir;
            io.execute(() -> { try { Timelapse.save(dir, idx, jpg); } catch (Exception ignored) { } });
        }
        if (live) show(jpg);
    }

    private void show(byte[] jpg) {
        if (decoding) return;
        decoding = true;
        dec.execute(() -> {
            Bitmap bm = BitmapFactory.decodeByteArray(jpg, 0, jpg.length);
            ui.post(() -> { if (bm != null) zv.setBitmap(bm); decoding = false; });
        });
    }

    /** Таймер интерфейса: подписи и проигрывание буфера с выбранной скоростью. */
    private long playClock, playBase;
    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (!resumed) return;
            if (!live && playing) advance();
            updateUi();
            ui.postDelayed(this, 30);
        }
    };

    private void advance() {
        synchronized (buf) {
            if (buf.isEmpty()) return;
            pos = Math.max(0, Math.min(buf.size() - 1, pos));
            long elapsed = (long) ((SystemClock.uptimeMillis() - playClock) * SPEED[speedK]);
            long want = playBase + elapsed;
            int p = pos;
            while (p + 1 < buf.size() && buf.get(p + 1).t <= want) p++;
            if (p != pos) { pos = p; showPos(); }
            if (pos >= buf.size() - 1 && SPEED[speedK] >= 1) { goLive(); }
        }
    }

    private void showPos() {
        byte[] j;
        synchronized (buf) { if (buf.isEmpty()) return; pos = Math.max(0, Math.min(buf.size() - 1, pos)); j = buf.get(pos).jpg; }
        show(j);
    }

    private void startPlayClock() {
        synchronized (buf) { if (buf.isEmpty()) return; playBase = buf.get(Math.max(0, Math.min(buf.size() - 1, pos))).t; }
        playClock = SystemClock.uptimeMillis();
    }

    private void togglePlay() {
        if (live) { freeze(); return; }
        playing = !playing;
        if (playing) startPlayClock();
    }

    private void freeze() {
        synchronized (buf) { if (buf.isEmpty()) return; pos = buf.size() - 1; }
        live = false; playing = false;
    }

    /** Слоумо «вживую»: отступаем на 3 с назад и смотрим замедленно (отставание растёт — «● LIVE» вернёт к живому). */
    private void startSlowView() {
        synchronized (buf) {
            if (buf.isEmpty()) return;
            long t = buf.get(buf.size() - 1).t - 3000;
            int p = buf.size() - 1;
            while (p > 0 && buf.get(p - 1).t >= t) p--;
            pos = p;
        }
        live = false; playing = true;
        startPlayClock();
        showPos();
    }

    private void goLive() { live = true; playing = false; synchronized (buf) { pos = buf.size() - 1; } }

    private void step(int d) {
        if (live) freeze();
        playing = false;
        pos += d;
        showPos();
    }

    private void jump(long ms) {
        if (live) freeze();
        synchronized (buf) {
            if (buf.isEmpty()) return;
            long t = buf.get(Math.max(0, Math.min(buf.size() - 1, pos))).t + ms;
            int p = 0;
            while (p + 1 < buf.size() && buf.get(p + 1).t <= t) p++;
            pos = p;
        }
        if (playing) startPlayClock();
        showPos();
        if (ms > 0) synchronized (buf) { if (pos >= buf.size() - 1) goLive(); }
    }

    private void updateUi() {
        int n; long span, back;
        synchronized (buf) {
            n = buf.size();
            span = n < 2 ? 0 : buf.get(n - 1).t - buf.get(0).t;
            back = n == 0 || live ? 0 : buf.get(n - 1).t - buf.get(Math.max(0, Math.min(n - 1, pos))).t;
            if (!seeking) seek.setProgress(live || n < 2 ? 1000 : Math.round(pos * 1000f / (n - 1)));
        }
        String zoom = zv.zoom() > 1.05f ? String.format(Locale.ROOT, " · %.1f×", zv.zoom()) : "";
        tvTop.setText((live ? "● LIVE" : playing ? "▶ " + SPEED_T[speedK] : "❚❚ стоп-кадр") + String.format(Locale.ROOT, " · %.0f к/с", fpsShown) + zoom);
        tvTime.setText(String.format(Locale.ROOT, "  −%.1f с / %d с", back / 1000f, span / 1000));
        bPlay.setText(live ? "❚❚" : playing ? "❚❚" : "▶");
        bLive.setText("● LIVE");
        setBg(bLive, live ? 0x55FF3D6E : 0x33FFFFFF, live ? 0xFFFF3D6E : 0x33FFFFFF);
        bSpeed.setText("Скорость " + SPEED_T[speedK]);
        setBg(bSpeed, speedK > 0 ? 0x4400E5FF : 0x33FFFFFF, speedK > 0 ? 0xFF00E5FF : 0x33FFFFFF);
        bFps.setText("К/с: " + (FPS[fpsK] == 0 ? "макс" : FPS[fpsK]));
        bSlow.setText("Слоумо-запись: " + (SLOW[slowK] == 1 ? "выкл" : SLOW[slowK] + "×"));
        setBg(bSlow, slowK > 0 ? 0x44FF3DCB : 0x33FFFFFF, slowK > 0 ? 0xFFFF3DCB : 0x33FFFFFF);
        bHyper.setText(HYPER[hyperK] == 1 ? "⏩ Гиперлапс" : "⏩ Гипер " + HYPER[hyperK] + "×");
        setBg(bHyper, hyperK > 0 ? 0x44FFC83D : 0x33FFFFFF, hyperK > 0 ? 0xFFFFC83D : 0x33FFFFFF);
        bRec.setText(rec ? "■ Стоп записи" : "● Запись");
        setBg(bRec, rec ? 0x66FF3D6E : 0x33FFFFFF, rec ? 0xFFFF3D6E : 0x33FFFFFF);
        long el = SystemClock.uptimeMillis() - recStart;
        if (!rec && HyperService.running) {                                          // пишет в фоне (камера: та, с которой начали)
            int hk = HyperService.hyperNow; long e2 = SystemClock.uptimeMillis() - HyperService.startedAt, v2 = e2 / hk / 1000;
            bRec.setText("■ Стоп гиперлапса"); setBg(bRec, 0x66FF3D6E, 0xFFFF3D6E);
            tvRec.setText(String.format(Locale.ROOT, "● HYPER %d× в фоне %d:%02d:%02d → %d:%02d", hk, e2 / 3600000, e2 / 60000 % 60, e2 / 1000 % 60, v2 / 60, v2 % 60));
        } else if (rec && HYPER[hyperK] > 1) {
            long vs = el / HYPER[hyperK] / 1000;                                       // сколько уже выйдет видео
            tvRec.setText(String.format(Locale.ROOT, "● HYPER %d× %d:%02d:%02d → %d:%02d", HYPER[hyperK], el / 3600000, el / 60000 % 60, el / 1000 % 60, vs / 60, vs % 60));
        } else tvRec.setText(rec ? String.format(Locale.ROOT, "● REC %02d:%02d", el / 60000, el / 1000 % 60) : "");
        bLight.setText(bridge ? (lightOn ? "🔦 Фонарик ●" : "🔦 Фонарик ○") : lightOn ? "💡 Свет ●" : "💡 Свет ○");
    }

    // ------------------------------------------------------------------ управление камерой телефона-моста
    /** Ряд кнопок: настоящий зум камеры моста, яркость, фокус, передняя/задняя, качество. */
    private View bridgePanel() {
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        bInfo = txt("📱 Камера моста", 12, 0xFFB8F5A8);
        bInfo.setPadding(px(4), 0, 0, px(6));
        col.addView(bInfo);
        android.widget.HorizontalScrollView hs = new android.widget.HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout r = new LinearLayout(this);
        Object[][] bs = {
                {"🔍−", "dzoom=-5"}, {"🔍+", "dzoom=5"}, {"☀−", "dexp=-1"}, {"☀+", "dexp=1"},
                {"🎯 Фокус", "focus=1"}, {"🔄 Перед/зад", null}, {"⚙ Качество", null}, {"↺ Сброс", "reset=1"}};
        for (Object[] b : bs) {
            TextView t = chip((String) b[0], 0x55000000);
            final String q = (String) b[1], name = (String) b[0];
            t.setOnClickListener(v -> {
                if (name.startsWith("🔄")) bridgeCam("front=" + (bFront ? 0 : 1));
                else if (name.startsWith("⚙")) bridgeQuality();
                else bridgeCam(q);
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(8), 0);
            r.addView(t, lp);
        }
        hs.addView(r);
        col.addView(hs);
        col.setPadding(0, 0, 0, px(10));
        bridgeCam("");
        return col;
    }

    private boolean bFront;

    private void bridgeCam(String q) {
        io.execute(() -> {
            try {
                org.json.JSONObject j = PhoneBridge.cam(this, q);
                bFront = j.optBoolean("front");
                String s = String.format(Locale.ROOT, "📱 Камера моста · %s · зум %s · яркость %+d · %dp %d к/с",
                        bFront ? "передняя" : "задняя", j.optInt("zoom_max") > 0 ? (j.optInt("zoom") * 100 / Math.max(1, j.optInt("zoom_max"))) + "%" : "нет",
                        j.optInt("exp"), j.optInt("res"), j.optInt("fps"));
                ui.post(() -> bInfo.setText(s));
            } catch (Exception e) { ui.post(() -> bInfo.setText("📱 Мост не ответил: " + e.getMessage())); }
        });
    }

    private void bridgeQuality() {
        String[] items = {"Плавно: 480p, 12 к/с", "Обычно: 640p, 10 к/с", "Чётко: 800p, 8 к/с", "Максимум: 1280p, 5 к/с", "Повернуть на 90°"};
        String[] qs = {"res=480&fps=12&q=60", "res=640&fps=10&q=65", "res=800&fps=8&q=75", "res=1280&fps=5&q=80", null};
        new android.app.AlertDialog.Builder(this).setTitle("Качество камеры моста").setItems(items, (d, w) -> {
            if (qs[w] != null) bridgeCam(qs[w]);
            else io.execute(() -> { try { int rot = PhoneBridge.cam(this, "").optInt("rot"); ui.post(() -> bridgeCam("rot=" + (rot + 90) % 360)); } catch (Exception ignored) { } });
        }).show();
    }

    private void toggleLight() {
        if (bridge) {                                            // у моста «свет» — его фонарик
            final boolean on = !lightOn;
            lightOn = on;
            io.execute(() -> {
                try { boolean r = PhoneBridge.torch(this, on); ui.post(() -> lightOn = r); }
                catch (Exception e) { ui.post(() -> { lightOn = !on; Toast.makeText(this, "Фонарик моста: " + e.getMessage(), Toast.LENGTH_LONG).show(); }); }
            });
            return;
        }
        final boolean on = !lightOn;
        lightOn = on;
        final FfClient c = new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
        io.execute(() -> {
            try { c.light(on); } catch (Exception e) { ui.post(() -> { lightOn = !on; Toast.makeText(this, "Свет: " + FfClient.explain(e), Toast.LENGTH_LONG).show(); }); }
        });
    }

    // ------------------------------------------------------------------ запись
    private void startRec() {
        if (HYPER[hyperK] > 1) {                                   // гиперлапс — сразу в фоновом сервисе, обе камеры, до конца печати
            File d = new File(getCacheDir(), "hyperbg");
            deleteDir(d); d.mkdirs();
            HyperService.start(getApplicationContext(), url, HYPER[hyperK], d, new long[0], SystemClock.uptimeMillis());
            Toast.makeText(this, "Гиперлапс пишется в фоне с обеих камер (сверху и снизу) до конца печати — можно выйти", Toast.LENGTH_LONG).show();
            ui.postDelayed(this::updateUi, 300);
            return;
        }
        try { recDir = new File(getCacheDir(), "camrec"); deleteDir(recDir); recDir.mkdirs(); } catch (Exception e) { return; }
        recIdx = 0; recT.clear(); lastRecT = 0;
        recStart = SystemClock.uptimeMillis();
        rec = true;
        if (!live) goLive();
        updateUi();
    }

    private void stopRec() {
        rec = false;
        final File dir = recDir;
        final long[] t = new long[recT.size()];
        for (int i = 0; i < t.length; i++) t[i] = recT.get(i);
        final int slow = SLOW[slowK], hyper = HYPER[hyperK];
        updateUi();
        if (t.length < 2) { Toast.makeText(this, hyper > 1 ? "Слишком коротко для гиперлапса " + hyper + "× — нужно хотя бы " + Math.max(1, hyper * 2 / 30) + " с" : "Слишком коротко — нет кадров", Toast.LENGTH_LONG).show(); return; }
        if (hyper > 1) encode(dir, t, 1.0 / hyper, "гиперлапс " + hyper + "x");
        else encode(dir, t, slow, slow > 1 ? "слоумо " + slow + "x" : "камера");
    }

    /** Сохранить буфер (от начала до текущего кадра) — с выбранной скоростью просмотра как слоумо. */
    private void saveBuffer() {
        final ArrayList<Frame> part = new ArrayList<>();
        synchronized (buf) {
            int end = live ? buf.size() - 1 : Math.max(0, Math.min(buf.size() - 1, pos));
            for (int i = 0; i <= end; i++) part.add(buf.get(i));
        }
        if (part.size() < 2) { Toast.makeText(this, "В буфере пока нет кадров", Toast.LENGTH_SHORT).show(); return; }
        final int slow = Math.round(1 / SPEED[speedK]);
        final File dir = new File(getCacheDir(), "cambuf");
        final long[] t = new long[part.size()];
        Toast.makeText(this, "Сохраняю " + String.format(Locale.ROOT, "%.0f", (part.get(part.size() - 1).t - part.get(0).t) / 1000f) + " с буфера" + (slow > 1 ? ", слоумо " + slow + "×" : "") + "…", Toast.LENGTH_SHORT).show();
        io.execute(() -> {
            try {
                deleteDir(dir); dir.mkdirs();
                for (int i = 0; i < part.size(); i++) { Timelapse.save(dir, i, part.get(i).jpg); t[i] = part.get(i).t; }
                ui.post(() -> encode(dir, t, slow, slow > 1 ? "буфер слоумо " + slow + "x" : "буфер"));
            } catch (Exception e) { ui.post(() -> Toast.makeText(this, "Не сохранилось: " + e.getMessage(), Toast.LENGTH_LONG).show()); }
        });
    }

    /** k — растяжение времени: 2…8 — слоумо, 1/10…1/600 — гиперлапс. */
    private void encode(File dir, long[] tMs, double k, String title) {
        Toast.makeText(this, "Собираю видео" + (k > 1 ? " (слоумо " + Math.round(k) + "×, плавные кадры)" : k < 1 ? " (гиперлапс " + Math.round(1 / k) + "×)" : "") + "…", Toast.LENGTH_SHORT).show();
        final android.content.Context app = getApplicationContext();
        io.execute(() -> {
            String msg;
            try {
                File[] fr = dir.listFiles((d, n) -> n.endsWith(".jpg"));
                java.util.Arrays.sort(fr);
                int n = Math.min(fr.length, tMs.length);
                long[] pts = new long[n];
                for (int i = 0; i < n; i++) pts[i] = Math.round((tMs[i] - tMs[0]) * 1000.0 * k);
                android.net.Uri u;
                try { u = Timelapse.encode(app, java.util.Arrays.copyOf(fr, n), pts, 30, title); }
                catch (Throwable e) {
                    File kept = Timelapse.keepFailed(app, dir, pts, title);
                    throw new java.io.IOException(e.getMessage() + (kept != null ? ". Кадры сохранены — «🎬 Видео» → «Собрать снова»" : ""));
                }
                msg = u == null ? "Видео не собралось: мало кадров" : "Видео сохранено: «🎬 Видео» на экране камеры (и Галерея → Movies/PechatC5)";
            } catch (Throwable e) { msg = "Видео не собралось: " + e.getMessage(); }
            deleteDir(dir);
            final String m = msg;
            ui.post(() -> Toast.makeText(app, m, Toast.LENGTH_LONG).show());
        });
    }

    /** Выбор ускорения гиперлапса: сразу видно, сколько выйдет видео с часа печати и как часто пишется кадр. */
    private void pickHyper() {
        if (rec) { Toast.makeText(this, "Ускорение меняется до начала записи", Toast.LENGTH_SHORT).show(); return; }
        String[] items = new String[HYPER.length];
        for (int i = 0; i < HYPER.length; i++) {
            if (HYPER[i] == 1) { items[i] = "Выкл — обычная запись"; continue; }
            double perHourS = 3600.0 / HYPER[i], every = HYPER[i] / 30.0;
            items[i] = HYPER[i] + "×  ·  1 ч печати → " + (perHourS >= 60 ? String.format(Locale.ROOT, "%.0f мин", perHourS / 60) : String.format(Locale.ROOT, "%.0f с", perHourS))
                    + "  ·  кадр раз в " + (every < 1 ? String.format(Locale.ROOT, "%.1f с", every) : String.format(Locale.ROOT, "%.0f с", every));
        }
        new android.app.AlertDialog.Builder(this)
                .setTitle("Гиперлапс — ускорение")
                .setSingleChoiceItems(items, hyperK, (d, w) -> {
                    hyperK = w;
                    if (hyperK > 0) slowK = 0;
                    prefs.edit().putInt("camHyperK", hyperK).putInt("camSlowK", slowK).apply();
                    updateUi();
                    d.dismiss();
                    if (hyperK > 0) Toast.makeText(this, "Нажмите «● Запись». Можно выйти из приложения — гиперлапс пишется в фоне до конца печати", Toast.LENGTH_LONG).show();
                })
                .show();
    }

    private static void deleteDir(File d) {
        File[] fs = d.listFiles();
        if (fs != null) for (File f : fs) f.delete();
        d.delete();
    }

    // ------------------------------------------------------------------ зум и сдвиг
    final class ZoomView extends View {
        final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
        private Bitmap bm;
        private float s = 1, tx, ty;            // масштаб поверх «вписать», сдвиг в пикселях экрана
        private final Matrix m = new Matrix();
        private final ScaleGestureDetector sg;
        private final GestureDetector gd;

        ZoomView(android.content.Context c) {
            super(c);
            sg = new ScaleGestureDetector(c, new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                @Override public boolean onScale(ScaleGestureDetector d) { zoomAt(s * d.getScaleFactor(), d.getFocusX(), d.getFocusY()); return true; }
            });
            gd = new GestureDetector(c, new GestureDetector.SimpleOnGestureListener() {
                @Override public boolean onDown(MotionEvent e) { return true; }
                @Override public boolean onScroll(MotionEvent a, MotionEvent b, float dx, float dy) { tx -= dx; ty -= dy; clamp(); invalidate(); return true; }
                @Override public boolean onDoubleTap(MotionEvent e) { zoomAt(s > 1.5f ? 1 : 3, e.getX(), e.getY()); return true; }
            });
        }

        float zoom() { return s; }

        void setBitmap(Bitmap b) { bm = b; invalidate(); }

        private void zoomAt(float ns, float fx, float fy) {
            ns = Math.max(1, Math.min(8, ns));
            float cx = getWidth() / 2f + tx, cy = getHeight() / 2f + ty;       // центр картинки на экране
            tx += (fx - cx) * (1 - ns / s);
            ty += (fy - cy) * (1 - ns / s);
            s = ns;
            clamp();
            invalidate();
        }

        private void clamp() {
            if (bm == null) return;
            float fit = Math.min(getWidth() / (float) bm.getWidth(), getHeight() / (float) bm.getHeight());
            float w = bm.getWidth() * fit * s, h = bm.getHeight() * fit * s;
            float mx = Math.max(0, (w - getWidth()) / 2), my = Math.max(0, (h - getHeight()) / 2);
            tx = Math.max(-mx, Math.min(mx, tx));
            ty = Math.max(-my, Math.min(my, ty));
        }

        @Override public boolean onTouchEvent(MotionEvent e) { sg.onTouchEvent(e); if (!sg.isInProgress()) gd.onTouchEvent(e); return true; }

        @Override protected void onDraw(Canvas c) {
            if (bm == null || bm.isRecycled()) return;
            float fit = Math.min(getWidth() / (float) bm.getWidth(), getHeight() / (float) bm.getHeight()) * s;
            m.reset();
            m.postTranslate(-bm.getWidth() / 2f, -bm.getHeight() / 2f);
            m.postScale(fit, fit);
            m.postTranslate(getWidth() / 2f + tx, getHeight() / 2f + ty);
            c.drawBitmap(bm, m, paint);
        }
    }
}
