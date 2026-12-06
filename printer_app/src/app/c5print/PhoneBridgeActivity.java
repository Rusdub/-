package app.c5print;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.Locale;

/** Экран телефона-моста: адрес и QR для основного телефона, живое состояние, фонарик, стоп. */
public class PhoneBridgeActivity extends Activity {
    private TextView st, addr;
    private ImageView qr;
    private ImageView preview;
    private Button torchB;
    private String shownAddr = "";
    private final Handler h = new Handler(Looper.getMainLooper());
    private float dp;
    private int px(float v) { return Math.round(v * dp); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(0xFF0A0B10);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(18), px(18), px(18), px(18));
        l.setBackgroundColor(0xFF0A0B10);
        TextView t = new TextView(this);
        t.setText("📱 Телефон-мост");
        t.setTextSize(24); t.setTextColor(0xFF7CFF6B); t.setTypeface(Typeface.DEFAULT_BOLD);
        l.addView(t);
        TextView hint = new TextView(this);
        hint.setText("Поставьте этот телефон у принтера, камерой на стол, на зарядку. На основном телефоне: ⚙ → «📱 Телефон-мост» → «Подключиться» и наведите на QR (или введите адрес).");
        hint.setTextColor(0xFFB0B6C3); hint.setTextSize(13.5f); hint.setPadding(0, px(6), 0, px(10));
        l.addView(hint);
        addr = new TextView(this);
        addr.setTextColor(Color.WHITE); addr.setTextSize(17); addr.setTypeface(Typeface.MONOSPACE);
        addr.setTextIsSelectable(true);
        l.addView(addr);
        qr = new ImageView(this);
        LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(px(220), px(220));
        ql.gravity = Gravity.CENTER_HORIZONTAL; ql.setMargins(0, px(10), 0, px(10));
        l.addView(qr, ql);
        preview = new ImageView(this);
        preview.setScaleType(ImageView.ScaleType.FIT_CENTER);
        preview.setBackgroundColor(0xFF000000);
        l.addView(preview, new LinearLayout.LayoutParams(-1, px(260)));
        st = new TextView(this);
        st.setTextColor(0xFFDDE2EA); st.setTextSize(14); st.setPadding(0, px(10), 0, px(10));
        l.addView(st);
        LinearLayout r = new LinearLayout(this);
        torchB = new Button(this); torchB.setAllCaps(false);
        torchB.setOnClickListener(v -> { if (svc() != null) svc().setTorch(!PhoneBridgeService.torch); });
        Button stop = new Button(this); stop.setAllCaps(false); stop.setText("⏹ Остановить мост");
        stop.setOnClickListener(v -> { startService(new Intent(this, PhoneBridgeService.class).setAction("stop")); getSharedPreferences("printer", MODE_PRIVATE).edit().putBoolean("bridgeServe", false).apply(); PhoneBridge.save(this, "", ""); finish(); });
        r.addView(torchB, new LinearLayout.LayoutParams(0, -2, 1));
        r.addView(stop, new LinearLayout.LayoutParams(0, -2, 1));
        l.addView(r);
        LinearLayout r2 = new LinearLayout(this);
        Button set = new Button(this); set.setAllCaps(false); set.setText("⚙ Настройки моста");
        set.setOnClickListener(v -> settings());
        Button app = new Button(this); app.setAllCaps(false); app.setText("🖨 Приложение");
        app.setOnClickListener(v -> startActivity(new Intent(this, MainActivity.class)));
        r2.addView(set, new LinearLayout.LayoutParams(0, -2, 1));
        r2.addView(app, new LinearLayout.LayoutParams(0, -2, 1));
        l.addView(r2);
        Button dim = new Button(this); dim.setAllCaps(false); dim.setText("🌙 Затемнить экран (мост работает)");
        dim.setOnClickListener(v -> { WindowManager.LayoutParams lp = getWindow().getAttributes(); lp.screenBrightness = lp.screenBrightness == 0.01f ? -1f : 0.01f; getWindow().setAttributes(lp); });
        l.addView(dim);
        ScrollView sv = new ScrollView(this); sv.addView(l); sv.setBackgroundColor(0xFF0A0B10);
        setContentView(sv);
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{android.Manifest.permission.CAMERA, android.Manifest.permission.RECORD_AUDIO, "android.permission.POST_NOTIFICATIONS"}, 5);
        else start();
    }

    private static PhoneBridgeService inst;
    static void attach(PhoneBridgeService s) { inst = s; }
    private PhoneBridgeService svc() { return inst; }

    @Override public void onRequestPermissionsResult(int rc, String[] p, int[] g) {
        if (checkSelfPermission(android.Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) start();
        else st.setText("Нужно разрешение на камеру (и микрофон для звука) — без них мост не работает.");
    }

    private void start() {
        getSharedPreferences("printer", MODE_PRIVATE).edit().putBoolean("bridgeServe", true).apply();
        startForegroundService(new Intent(this, PhoneBridgeService.class));
        PhoneBridge.save(this, "127.0.0.1:" + PhoneBridgeService.PORT, PhoneBridgeService.key(this));   // этот телефон сам тоже следит своей камерой
        tick();
        frameLoop();
    }

    private int shownFrame = -1; private boolean decoding; private Bitmap pv;
    /** Превью ~10 к/с: декодирование в фоне, только свежий кадр. */
    private void frameLoop() {
        if (isFinishing()) return;
        byte[] j = PhoneBridgeService.jpeg; int n = PhoneBridgeService.frameNo;
        if (j != null && n != shownFrame && !decoding) {
            shownFrame = n; decoding = true;
            new Thread(() -> {
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inSampleSize = j.length > 200_000 ? 2 : 1;
                Bitmap b = android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length, o);
                h.post(() -> { decoding = false; if (b != null) { preview.setImageBitmap(b); if (pv != null && pv != b) pv.recycle(); pv = b; } });
            }).start();
        }
        h.postDelayed(this::frameLoop, 90);
    }

    /** Настройки моста: качество/частота кадров, поворот, принтер. */
    private void settings() {
        android.content.SharedPreferences p = getSharedPreferences("printer", MODE_PRIVATE);
        String[] items = {
                "Разрешение: " + p.getInt("bridgeRes", 640) + " (640 — плавно, 1280 — чётче)",
                "Кадров в секунду: " + p.getInt("bridgeFps", 12),
                "Качество JPEG: " + p.getInt("bridgeQ", 70),
                "Поворот картинки: " + p.getInt("bridgeRot", 0) + "°",
                "Принтер: " + (p.getString("ip", "").isEmpty() ? "не задан — задайте в приложении или подключите мост с основного телефона" : p.getString("ip", "") + (WatchService.running ? " · слежу" : " · слежение выкл")),
                "Новый ключ (старые подключения отвалятся)"};
        new android.app.AlertDialog.Builder(this).setTitle("⚙ Настройки моста").setItems(items, (d, w) -> {
            switch (w) {
                case 0: pick("bridgeRes", new int[]{480, 640, 800, 1280}, "Разрешение"); break;
                case 1: pick("bridgeFps", new int[]{5, 8, 12, 15}, "Кадров в секунду"); break;
                case 2: pick("bridgeQ", new int[]{50, 60, 70, 80, 90}, "Качество JPEG"); break;
                case 3: pick("bridgeRot", new int[]{0, 90, 180, 270}, "Поворот"); break;
                case 4: startActivity(new Intent(this, MainActivity.class)); break;
                case 5: p.edit().remove("bridgeServeKey").apply(); restartService(); shownAddr = ""; break;
            }
        }).show();
    }

    private void pick(String key, int[] vals, String title) {
        String[] s = new String[vals.length];
        for (int i = 0; i < vals.length; i++) s[i] = String.valueOf(vals[i]);
        new android.app.AlertDialog.Builder(this).setTitle(title).setItems(s, (d, w) -> {
            getSharedPreferences("printer", MODE_PRIVATE).edit().putInt(key, vals[w]).apply();
            restartService();
        }).show();
    }

    private void restartService() {
        startService(new Intent(this, PhoneBridgeService.class).setAction("stop"));
        h.postDelayed(() -> { startForegroundService(new Intent(this, PhoneBridgeService.class)); PhoneBridge.save(this, "127.0.0.1:" + PhoneBridgeService.PORT, PhoneBridgeService.key(this)); }, 1500);
    }

    private void tick() {
        String a = PhoneBridgeService.address(this);
        if (!a.equals(shownAddr)) {
            shownAddr = a;
            addr.setText(a.isEmpty() ? "Нет Wi-Fi — подключите этот телефон к той же сети, что и принтер" : a);
            qr.setImageBitmap(a.isEmpty() ? null : qr(a));
        }
        android.content.SharedPreferences pp = getSharedPreferences("printer", MODE_PRIVATE);
        st.setText(String.format(Locale.ROOT, "%s\nПринтер: %s\nКамера: %s · движение %.0f%% · свет %.0f\nСвой анализ (без интернета): %s\nЗвук: %s (%.0f дБ, норма %.0f)\nБатарея: %d%%%s, %.0f°C\nСобытий: %d%s",
                PhoneBridgeService.running ? "✓ Мост работает" : "Запускаю…",
                pp.getString("ip", "").isEmpty() ? "не задан — подключите мост с основного телефона, он передаст принтер сам" : pp.getString("ip", "") + (WatchService.running ? " · подключён, слежу" : " · слежение не запущено"),
                PhoneBridgeService.jpeg == null ? "нет кадра" : "идёт", PhoneBridgeService.motion * 100, PhoneBridgeService.luma,
                PhoneBridgeService.eyeState + (PhoneBridgeService.eyeScore > 0 ? String.format(Locale.ROOT, " (%.0f%%)", PhoneBridgeService.eyeScore * 100) : ""),
                PhoneBridgeService.sound, PhoneBridgeService.soundDb, PhoneBridgeService.baseDb,
                PhoneBridgeService.battery, PhoneBridgeService.charging ? "" : " — НЕ ЗАРЯЖАЕТСЯ, поставьте на зарядку", PhoneBridgeService.batTemp,
                PhoneBridgeService.events.size(), PhoneBridgeService.lastError.isEmpty() ? "" : "\n⚠ " + PhoneBridgeService.lastError));
        torchB.setText(PhoneBridgeService.torch ? "🔦 Фонарик: вкл" : "🔦 Фонарик: выкл");
        h.postDelayed(this::tick, 1000);
    }

    @Override protected void onDestroy() { h.removeCallbacksAndMessages(null); super.onDestroy(); }

    static Bitmap qr(String s) {
        try {
            com.google.zxing.common.BitMatrix m = new com.google.zxing.qrcode.QRCodeWriter().encode(s, com.google.zxing.BarcodeFormat.QR_CODE, 300, 300);
            Bitmap b = Bitmap.createBitmap(m.getWidth(), m.getHeight(), Bitmap.Config.ARGB_8888);
            for (int y = 0; y < m.getHeight(); y++) for (int x = 0; x < m.getWidth(); x++) b.setPixel(x, y, m.get(x, y) ? Color.BLACK : Color.WHITE);
            return b;
        } catch (Exception e) { return null; }
    }
}
