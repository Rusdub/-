package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.Locale;

/** Экран «C5 Мост»: адрес и QR для основного телефона, состояние, фонарик, микрофон, камера по кнопке. */
public class MostActivity extends Activity {
    private static final int BG = 0xFF0A0B10, ACC = 0xFF7CFF6B, CARD = 0xFF151821;
    private TextView st, addr, torchB, listenB, camB;
    private ImageView qr, preview;
    private String shownAddr = "";
    private boolean showCam;
    private final Handler h = new Handler(Looper.getMainLooper());
    private float dp;
    private int px(float v) { return Math.round(v * dp); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        getWindow().setStatusBarColor(BG);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(18), px(18), px(18), px(18));
        TextView t = tv("🌉 C5 Мост", 26, ACC, true);
        t.setShadowLayer(px(8), 0, 0, ACC);
        l.addView(t);
        l.addView(tv("Этот телефон стоит у принтера на зарядке, камерой на стол. Он ничего не считает сам — отдаёт камеру, микрофон и фонарик "
                + "приложению «Печать C5» на вашем телефоне и передаёт ему управление принтером, когда вы не дома.\n\n"
                + "Дома, в одной Wi-Fi: на основном телефоне ⚙ → «📱 Телефон-мост» → «Снять QR».", 13.5f, 0xFFB0B6C3, false));
        addr = tv("", 15, Color.WHITE, false);
        addr.setTypeface(Typeface.MONOSPACE);
        addr.setTextIsSelectable(true);
        addr.setPadding(0, px(10), 0, 0);
        l.addView(addr);
        qr = new ImageView(this);
        LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(px(230), px(230));
        ql.gravity = Gravity.CENTER_HORIZONTAL; ql.setMargins(0, px(10), 0, px(10));
        l.addView(qr, ql);
        st = tv("", 14, 0xFFDDE2EA, false);
        st.setPadding(px(14), px(12), px(14), px(12));
        st.setBackground(round(CARD, 16, 0x337CFF6B));
        l.addView(st);
        torchB = btn(l, "", v -> svcCmd(() -> { MostService s = MostService.inst; if (s != null) s.setTorch(!MostService.torch); }));
        listenB = btn(l, "", v -> {
            boolean on = !MostService.prefs(this).getBoolean("listen", false);
            MostService.prefs(this).edit().putBoolean("listen", on).apply();
            startService(new Intent(this, MostService.class).setAction("listen"));
        });
        camB = btn(l, "📷 Показать камеру здесь", v -> { showCam = !showCam; preview.setVisibility(showCam ? android.view.View.VISIBLE : android.view.View.GONE); });
        preview = new ImageView(this);
        preview.setScaleType(ImageView.ScaleType.FIT_CENTER);
        preview.setBackgroundColor(Color.BLACK);
        preview.setVisibility(android.view.View.GONE);
        l.addView(preview, new LinearLayout.LayoutParams(-1, px(260)));
        btn(l, "⚙ Настройки камеры", v -> settings());
        btn(l, "🔋 Не усыплять мост (рекомендую)", v -> {
            try { startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, android.net.Uri.parse("package:" + getPackageName()))); }
            catch (Exception e) { startActivity(new Intent(android.provider.Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)); }
        });
        btn(l, "🌙 Затемнить экран (мост работает)", v -> { WindowManager.LayoutParams lp = getWindow().getAttributes(); lp.screenBrightness = lp.screenBrightness == 0.01f ? -1f : 0.01f; getWindow().setAttributes(lp); });
        btn(l, "⏹ Остановить мост", v -> {
            MostService.prefs(this).edit().putBoolean("on", false).apply();
            startService(new Intent(this, MostService.class).setAction("stop"));
            finish();
        });
        ScrollView sv = new ScrollView(this); sv.addView(l); sv.setBackgroundColor(BG);
        setContentView(sv);
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{android.Manifest.permission.CAMERA, android.Manifest.permission.RECORD_AUDIO, "android.permission.POST_NOTIFICATIONS"}, 5);
        else start();
    }

    @Override public void onRequestPermissionsResult(int rc, String[] p, int[] g) {
        if (checkSelfPermission(android.Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) start();
        else st.setText("Нужно разрешение на камеру (и микрофон) — без них мост не работает.");
    }

    private void start() {
        MostService.prefs(this).edit().putBoolean("on", true).apply();
        startForegroundService(new Intent(this, MostService.class));
        tick();
    }

    private interface Cmd { void run(); }
    private void svcCmd(Cmd c) { c.run(); h.postDelayed(this::refresh, 400); }

    private int shownFrame = -1;
    private void tick() {
        refresh();
        if (showCam && MostService.running) {
            MostService s = MostService.inst;
            if (s != null) s.want();
            byte[] j = MostService.jpeg; int n = MostService.frameNo;
            if (j != null && n != shownFrame) { shownFrame = n; Bitmap b = android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length); if (b != null) preview.setImageBitmap(b); }
        }
        h.postDelayed(this::tick, showCam ? 120 : 1500);
    }

    private String ver() { try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception e) { return "?"; } }
    private void refresh() {
        String a = MostService.address(this);
        if (!a.equals(shownAddr)) {
            shownAddr = a;
            addr.setText(a.isEmpty() ? "Нет Wi-Fi — подключите этот телефон к домашней сети (той же, что и принтер)" : a);
            qr.setImageBitmap(a.isEmpty() ? null : qr(a));
        }
        Relay r = MostService.relay;
        st.setText(String.format(Locale.ROOT, "%s\nВне дома (интернет): %s\nКамера: %s\nСвет: %s · Звук: %s\nБатарея: %d%%%s, %.0f°C%s",
                MostService.running ? "✓ Мост работает" : "Запускаю…",
                r == null ? "—" : r.ready() || r.state.startsWith("подключено") ? "✓ " + r.state : r.state,
                MostService.camOn ? "включена (смотрят)" : "спит — включится сама, когда смотрят",
                MostService.torch ? "фонарик горит" : "фонарик выкл",
                MostService.prefs(this).getBoolean("listen", false) ? MostService.sound : "микрофон по запросу",
                MostService.battery, MostService.charging ? "" : " — НЕ ЗАРЯЖАЕТСЯ", MostService.batTemp,
                (MostService.lastError.isEmpty() ? "" : "\n⚠ " + MostService.lastError)
                        + (getSystemService(android.os.PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()) ? "" : "\n⚠ Android может усыплять мост — нажмите «🔋 Не усыплять мост»")
                        + "\nВерсия " + ver()));
        torchB.setText(MostService.torch ? "🔦 Фонарик: горит — выключить" : "🔦 Фонарик: включить");
        listenB.setText(MostService.prefs(this).getBoolean("listen", false) ? "🎙 Слушать принтер: вкл (тревога при стуке/скрежете)" : "🎙 Слушать принтер: выкл (экономия)");
        camB.setText(showCam ? "📷 Скрыть камеру" : "📷 Показать камеру здесь");
    }

    private void settings() {
        SharedPreferences p = MostService.prefs(this);
        String[] items = {"Разрешение: " + p.getInt("res", 640), "Кадров в секунду: " + p.getInt("fps", 10), "Качество: " + p.getInt("q", 65), "Поворот: " + p.getInt("rot", 0) + "°", "Новый ключ (переподключить основной телефон)"};
        new AlertDialog.Builder(this).setTitle("⚙ Камера моста").setItems(items, (d, w) -> {
            switch (w) {
                case 0: pick("res", new int[]{480, 640, 800, 1280}); break;
                case 1: pick("fps", new int[]{5, 8, 10, 15}); break;
                case 2: pick("q", new int[]{50, 65, 80, 90}); break;
                case 3: pick("rot", new int[]{0, 90, 180, 270}); break;
                default: p.edit().remove("key").remove("secret").apply(); restart();
            }
        }).show();
    }

    private void pick(String key, int[] vals) {
        String[] s = new String[vals.length];
        for (int i = 0; i < vals.length; i++) s[i] = String.valueOf(vals[i]);
        new AlertDialog.Builder(this).setItems(s, (d, w) -> { MostService.prefs(this).edit().putInt(key, vals[w]).apply(); restart(); }).show();
    }

    private void restart() {
        startService(new Intent(this, MostService.class).setAction("stop"));
        h.postDelayed(() -> startForegroundService(new Intent(this, MostService.class)), 1500);
        shownAddr = "";
    }

    @Override protected void onDestroy() { h.removeCallbacksAndMessages(null); super.onDestroy(); }

    private TextView tv(String s, float size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(size); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private TextView btn(LinearLayout l, String s, android.view.View.OnClickListener c) {
        TextView b = tv(s, 15, Color.WHITE, true);
        b.setGravity(Gravity.CENTER);
        b.setPadding(px(14), px(13), px(14), px(13));
        b.setBackground(round(CARD, 14, 0x667CFF6B));
        b.setOnClickListener(c);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, px(8), 0, 0);
        l.addView(b, lp);
        return b;
    }

    private GradientDrawable round(int color, int r, int stroke) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color); g.setCornerRadius(px(r)); g.setStroke(px(1), stroke);
        return g;
    }

    static Bitmap qr(String s) {
        try {
            com.google.zxing.common.BitMatrix m = new com.google.zxing.qrcode.QRCodeWriter().encode(s, com.google.zxing.BarcodeFormat.QR_CODE, 320, 320);
            Bitmap b = Bitmap.createBitmap(m.getWidth(), m.getHeight(), Bitmap.Config.ARGB_8888);
            for (int y = 0; y < m.getHeight(); y++) for (int x = 0; x < m.getWidth(); x++) b.setPixel(x, y, m.get(x, y) ? Color.BLACK : Color.WHITE);
            return b;
        } catch (Exception e) { return null; }
    }
}
