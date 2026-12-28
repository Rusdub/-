package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** Каталог готовых моделей: пакеты (zip с index.json, .gcode и картинками), разбитые по категориям. */
public class CatalogActivity extends Activity {
    static final String EXTRA_FILE = "catalogFile", EXTRA_NAME = "catalogName", EXTRA_FIL = "catalogFilaments", EXTRA_SLOTS = "catalogSlots";
    private Theme T;
    private int BG, CARD, FG, DIM, ACCENT;
    private static final int PICK = 2;

    private float dp;
    private LinearLayout chips, grid;
    private TextView empty;
    private String category = "Все";
    private final List<JSONObject> items = new ArrayList<>();

    // ------------------------------------------------------------------ пакеты на телефоне
    static File root(Context c) { File f = new File(c.getFilesDir(), "catalog"); f.mkdirs(); return f; }

    /** Все модели из всех пакетов; у каждой поле _dir — папка пакета. */
    static List<JSONObject> load(Context c) {
        List<JSONObject> out = new ArrayList<>();
        File[] packs = root(c).listFiles(File::isDirectory);
        if (packs == null) return out;
        for (File p : packs) {
            try {
                JSONObject idx = new JSONObject(readText(new File(p, "index.json")));
                JSONArray a = idx.optJSONArray("items");
                if (a != null) for (int i = 0; i < a.length(); i++) {
                    JSONObject it = a.getJSONObject(i);
                    if (new File(p, it.optString("file")).exists()) { it.put("_dir", p.getPath()); out.add(it); }
                }
            } catch (Exception ignored) { }
        }
        return out;
    }

    private static String readText(File f) throws java.io.IOException {
        try (InputStream in = new FileInputStream(f)) {
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) bo.write(b, 0, n);
            return new String(bo.toByteArray(), "UTF-8");
        }
    }

    /** Распаковать пакет. Принимаются только index.json, .gcode, .png, .jpg без папок — чужие пути не пройдут. */
    static int importPack(Context c, Uri u) throws Exception {
        File tmp = new File(root(c), ".import");
        deleteDir(tmp);
        tmp.mkdirs();
        int files = 0;
        try (InputStream raw = c.getContentResolver().openInputStream(u); ZipInputStream z = new ZipInputStream(raw)) {
            ZipEntry e;
            byte[] b = new byte[65536];
            long total = 0;
            while ((e = z.getNextEntry()) != null) {
                String n = e.getName();
                if (e.isDirectory() || n.contains("/") || n.contains("\\") || n.startsWith(".")) continue;
                String low = n.toLowerCase(Locale.ROOT);
                if (!(low.equals("index.json") || low.endsWith(".gcode") || low.endsWith(".png") || low.endsWith(".jpg"))) continue;
                try (OutputStream os = new FileOutputStream(new File(tmp, n))) {
                    int k;
                    while ((k = z.read(b)) > 0) {
                        total += k;
                        if (total > 2_000_000_000L) throw new java.io.IOException("пакет слишком большой");
                        os.write(b, 0, k);
                    }
                }
                files++;
            }
        }
        File idx = new File(tmp, "index.json");
        if (!idx.exists()) { deleteDir(tmp); throw new java.io.IOException("это не пакет каталога (нет index.json)"); }
        JSONObject j = new JSONObject(readText(idx));
        String name = j.optString("pack", "pack").replaceAll("[^A-Za-zА-Яа-я0-9 _-]", "_");
        File dst = new File(root(c), name);
        deleteDir(dst);
        if (!tmp.renameTo(dst)) throw new java.io.IOException("не удалось сохранить пакет");
        JSONArray a = j.optJSONArray("items");
        return a == null ? 0 : a.length();
    }

    static void deleteDir(File f) {
        File[] fs = f.listFiles();
        if (fs != null) for (File x : fs) deleteDir(x);
        f.delete();
    }

    // ------------------------------------------------------------------ наши модели из сети
    static final String BYLO = "✅ Печатали";
    private final java.util.concurrent.ExecutorService set = java.util.concurrent.Executors.newFixedThreadPool(3);
    private TextView setTv;
    private android.content.SharedPreferences prefs() { return getSharedPreferences("printer", MODE_PRIVATE); }

    /** p — печатали, b — был брак, n — ещё нет; отметка владельца важнее записанной в списке. */
    private String bylo(JSONObject it) { return prefs().getString("nashi_" + it.optString("id"), it.optString("status", "n")); }

    /** Ключ к закрытому хранилищу моделей: вводится один раз, на экране не показывается. */
    private void klyuch() {
        final boolean est = !Nashi.klyuch(this).isEmpty();
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL); l.setPadding(px(20), px(8), px(20), 0);
        l.addView(text(est ? "Ключ сохранён. Чтобы заменить его, вставьте новый." : "Вставьте ключ GitHub с доступом только на чтение. Он останется на этом телефоне.", 14, FG, false));
        final EditText e = new EditText(this);
        e.setSingleLine(true); e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);      
        e.setHint("github_pat_…"); e.setTextColor(FG); e.setHintTextColor(DIM);
        l.addView(e);
        AlertDialog.Builder b = new AlertDialog.Builder(this).setTitle("🔑 Доступ к каталогу").setView(l).setNegativeButton("Отмена", null).setPositiveButton("Сохранить", (d, w) -> {
            String k = e.getText().toString().replaceAll("\\s", "");
            if (k.isEmpty()) return;
            if (!k.matches("[A-Za-z0-9_]{20,255}")) { Toast.makeText(this, "Это не похоже на ключ GitHub: он начинается с github_pat_", Toast.LENGTH_LONG).show(); return; }
            zapomni(k);
        });
        if (est) b.setNeutralButton("Убрать", (d, w) -> zapomni(""));
        b.show();
    }

    private void zapomni(String k) {
        try { Nashi.klyuch(this, k); } catch (Exception x) { Toast.makeText(this, "Не сохранилось: " + x.getMessage(), Toast.LENGTH_LONG).show(); return; }
        setTv.setVisibility(View.VISIBLE); izSeti();
    }

    private void izSeti() {
        setTv.setText("Обновляю список…");
        set.execute(() -> {
            String m;
            boolean nov = false;
            try { nov = Nashi.obnovit(this); m = ""; }
            catch (Nashi.Zakryto e) { m = Nashi.klyuch(this).isEmpty() ? "🔒 Каталог закрыт. Нажмите, чтобы ввести ключ доступа." : "🔒 Ключ не подходит или кончился его срок. Нажмите, чтобы ввести новый."; }
            catch (Throwable e) { m = Nashi.spisok(this).isEmpty() ? "Список не загрузился: нужен интернет. Нажмите, чтобы повторить." : "Нет связи — показываю сохранённый список."; }
            final String t = m; final boolean n = nov;
            runOnUiThread(() -> { if (isDestroyed()) return; setTv.setText(t); setTv.setVisibility(t.isEmpty() ? View.GONE : View.VISIBLE); if (n || grid.getChildCount() == 0) reload(); });
        });
    }

    private void kartinka(ImageView iv, String t, int mel) {
        if (t.isEmpty()) return;
        set.execute(() -> {
            if (isDestroyed() || !Nashi.estFoto(this, t)) return;
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inSampleSize = mel;
            Bitmap b = BitmapFactory.decodeFile(Nashi.foto(this, t).getPath(), o);
            if (b != null) runOnUiThread(() -> iv.setImageBitmap(b));
        });
    }

    @Override protected void onDestroy() { set.shutdownNow(); super.onDestroy(); }

    private static int vsego(JSONObject it, boolean sek) {
        JSONArray f = it.optJSONArray("files");
        double s = 0;
        for (int i = 0; f != null && i < f.length(); i++) if (!f.optJSONObject(i).optBoolean("extra")) s += f.optJSONObject(i).optDouble(sek ? "seconds" : "grams", 0);
        return (int) Math.round(s);
    }

    private static String vidy(JSONObject it) {
        java.util.TreeSet<String> k = new java.util.TreeSet<>(), m = new java.util.TreeSet<>();
        JSONArray f = it.optJSONArray("files");
        for (int i = 0; f != null && i < f.length(); i++) {
            k.add(f.optJSONObject(i).optString("kind"));
            JSONArray q = f.optJSONObject(i).optJSONArray("filaments");
            for (int j = 0; q != null && j < q.length(); j++) m.add(q.optJSONObject(j).optString("type"));
        }
        return android.text.TextUtils.join(" + ", k) + (m.isEmpty() ? "" : " · " + android.text.TextUtils.join(" и ", m));
    }

    private double cena(JSONObject f) {
        JSONArray q = f.optJSONArray("filaments");
        if (q == null || q.length() == 0) return 0;
        String[] m = new String[q.length()]; double[] g = new double[q.length()];
        for (int i = 0; i < m.length; i++) { m[i] = q.optJSONObject(i).optString("type"); g[i] = q.optJSONObject(i).optDouble("grams", 0); }
        return Cost.calc(prefs(), m, g, f.optInt("seconds"))[4];
    }

    private View znak(String s, int fg, int bg) {
        TextView t = text(s, 11.5f, fg, true);
        t.setPadding(px(8), px(3), px(8), px(3));
        t.setBackground(shape(bg, 10));
        return t;
    }

    private View znakBylo(String b) {
        return b.equals("p") ? znak("печатали", 0xFF7FD6A0, 0xFF1E3A2B) : b.equals("b") ? znak("был брак", 0xFFE0A030, 0xFF3A2E1A) : znak("ещё не печатали", 0xFFB8BEC6, 0xFF2A2F36);
    }

    private View kartochka(JSONObject it) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackground(shape(CARD, 18));
        c.setPadding(px(10), px(10), px(10), px(12));
        ImageView iv = new ImageView(this);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        iv.setBackground(shape(0xFFECE9E4, 12)); iv.setClipToOutline(true);
        kartinka(iv, it.optString("thumb"), 1);
        c.addView(iv, new LinearLayout.LayoutParams(-1, px(170)));
        TextView n = text(it.optString("name"), 14.5f, FG, true);
        n.setPadding(0, px(8), 0, px(2)); n.setMaxLines(2);
        c.addView(n);
        int s = vsego(it, true);
        c.addView(text(s == 0 ? "нарезать в приложении" : SliceInfo.hms(s) + " · " + vsego(it, false) + " г", 13, DIM, false));
        c.addView(text(vidy(it), 12.5f, DIM, false));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.setMargins(0, px(6), 0, 0);
        c.addView(znakBylo(bylo(it)), lp);
        c.setOnClickListener(v -> podrobno(it));
        return c;
    }

    /** Что не так с заправленным сейчас: пусто — всё совпадает или неизвестно. */
    private String sverka(JSONArray q) {
        try {
            JSONArray sl = new JSONArray(getIntent().getStringExtra(EXTRA_SLOTS));
            if (sl.length() == 0 || q == null) return "";
            StringBuilder o = new StringBuilder();
            boolean mozhno = true;
            int raz = 0; String para = null; boolean odna = true;      // во всех слотах одно и то же расхождение — сказать одной фразой
            for (int i = 0; i < q.length(); i++) {
                JSONObject f = q.getJSONObject(i);
                for (int j = 0; j < sl.length(); j++) {
                    JSONObject x = sl.getJSONObject(j);
                    if (x.optInt("id") != f.optInt("id")) continue;
                    String m = x.optString("material"), t = f.optString("type");
                    if (!x.optBoolean("has")) o.append("слот ").append(f.optInt("id")).append(" пуст; ");
                    else if (!Podgonka.sem(t).equals(Podgonka.sem(m))) { o.append("в слоте ").append(f.optInt("id")).append(" сейчас ").append(m).append(", а нужен ").append(t).append("; "); raz++; if (para == null) para = m + ", а нужен " + t; else odna &= para.equals(m + ", а нужен " + t); mozhno &= Podgonka.mozhno(t, m); }
                }
            }
            if (raz > 1 && raz == q.length() && odna) { o.setLength(0); o.append("сейчас везде ").append(para).append("; "); }
            return o.length() == 0 ? "" : "⚠ " + o.substring(0, o.length() - 2) + (mozhno ? ". Перед печатью подготовлю файл под заправленное." : ". Под этот пластик файл не перевести.");
        } catch (Exception e) { return ""; }
    }

    private void podrobno(JSONObject it) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(18), px(8), px(18), px(8));
        ImageView iv = new ImageView(this);
        iv.setScaleType(ImageView.ScaleType.FIT_CENTER); iv.setClipToOutline(true);
        kartinka(iv, it.optString("thumb"), 1);
        l.addView(iv, new LinearLayout.LayoutParams(-1, px(230)));
        TextView d = text(it.optString("description"), 14.5f, FG, false);
        d.setPadding(0, px(10), 0, px(6));
        if (!it.optString("description").isEmpty()) l.addView(d);
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        AlertDialog dlg = new AlertDialog.Builder(this).setTitle(it.optString("name")).setView(sv).setNegativeButton("Назад", null)
                .setNeutralButton(bylo(it).equals("p") ? "Снять «печатали»" : "Отметить: печатали", (dd, w) -> { prefs().edit().putString("nashi_" + it.optString("id"), bylo(it).equals("p") ? "n" : "p").apply(); reload(); }).create();
        JSONArray fs = it.optJSONArray("files");
        for (int i = 0; fs != null && i < fs.length(); i++) {
            final JSONObject f = fs.optJSONObject(i);
            LinearLayout c = new LinearLayout(this);
            c.setOrientation(LinearLayout.VERTICAL);
            c.setBackground(shape(T.btn2, 14));
            c.setPadding(px(12), px(10), px(12), px(12));
            c.addView(text(f.optString("label") + "  ·  " + f.optString("kind"), 15, FG, true));
            boolean g = f.optInt("seconds") > 0;
            c.addView(text(g ? String.format(Locale.ROOT, "%s · %.0f г · ≈ %.0f ₸", SliceInfo.hms(f.optInt("seconds")), f.optDouble("grams", 0), cena(f)) : "Модель: сначала нарезать", 13.5f, DIM, false));
            JSONArray q = f.optJSONArray("filaments");
            for (int j = 0; q != null && j < q.length(); j++) {
                JSONObject x = q.optJSONObject(j);
                LinearLayout r = new LinearLayout(this);
                r.setGravity(Gravity.CENTER_VERTICAL);
                View o = new View(this);
                GradientDrawable gd = new GradientDrawable();
                gd.setShape(GradientDrawable.OVAL); gd.setStroke(px(1), 0xFF5A6068);
                int col = 0;
                try { col = Color.parseColor(x.optString("color")); } catch (Exception ignored) { }
                gd.setColor(col); o.setBackground(gd);
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(px(14), px(14));
                lp.setMargins(0, 0, px(7), 0);
                r.addView(o, lp);
                r.addView(text(String.format(Locale.ROOT, "слот %d: %s %s, %.0f г", x.optInt("id"), x.optString("type"), x.optString("name"), x.optDouble("grams", 0)), 13, FG, false));
                c.addView(r);
            }
            String sv0 = sverka(q);
            if (!sv0.isEmpty()) c.addView(text(sv0, 13, 0xFFE0A030, false));
            Button b = button((g ? "Печатать" : "Открыть и нарезать") + (Nashi.skachan(this, f) ? "" : String.format(Locale.ROOT, "  (скачать %.0f МБ)", Math.max(1, f.optLong("bytes") / 1e6))), ACCENT);
            b.setOnClickListener(v -> vzyat(f, dlg));
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
            bp.setMargins(0, px(8), 0, 0);
            c.addView(b, bp);
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-1, -2);
            cp.setMargins(0, px(8), 0, 0);
            l.addView(c, cp);
        }
        dlg.show();
    }

    private void vzyat(JSONObject f, AlertDialog dlg) {
        final boolean[] stop = {false};
        final AlertDialog w = new AlertDialog.Builder(this).setMessage("Скачиваю…").setCancelable(false).setNegativeButton("Отмена", (d, k) -> stop[0] = true).show();
        final TextView mt = w.findViewById(android.R.id.message);
        final int[] was = {-1};
        new Thread(() -> {
            try {
                File g = Nashi.fail(this, f, (a, n) -> {
                    int p = n > 0 ? (int) (100 * a / n) : 0;
                    if (p != was[0]) { was[0] = p; runOnUiThread(() -> { if (mt != null) mt.setText("Скачиваю… " + p + " %"); }); }
                    return !stop[0] && !isDestroyed();
                });
                runOnUiThread(() -> {
                    if (isDestroyed()) return;
                    w.dismiss(); dlg.dismiss();
                    String p = f.optString("path");
                    setResult(RESULT_OK, new Intent().putExtra(EXTRA_FILE, g.getPath()).putExtra(EXTRA_NAME, p.substring(p.lastIndexOf('/') + 1)).putExtra(EXTRA_FIL, f.optJSONArray("filaments") == null ? "" : f.optJSONArray("filaments").toString()));
                    finish();
                });
            } catch (Throwable e) {
                runOnUiThread(() -> { if (isDestroyed()) return; w.dismiss(); Toast.makeText(this, e instanceof Nashi.Otmena ? "Отменено" : "Не скачалось: " + e.getMessage(), Toast.LENGTH_LONG).show(); });
            }
        }).start();
    }

    // ------------------------------------------------------------------ экран
    private int px(float v) { return Math.round(v * dp); }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private GradientDrawable shape(int color, float r) {
        GradientDrawable g = new HudFrame();
        g.setColor(color); g.setCornerRadius(px(r));
        return g;
    }

    private Button button(String s, int color) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextColor(T.on(color)); b.setTextSize(14);
        b.setBackground(shape(color, 14)); b.setStateListAnimator(null);
        b.setMinHeight(px(44)); b.setMinimumHeight(px(44));
        return b;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        T = Theme.current(this);
        BG = T.bg; CARD = T.card; FG = T.fg; DIM = T.dim; ACCENT = T.accent;
        if (T.light) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setFitsSystemWindows(true);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(px(16), px(12), px(14), px(6));
        head.addView(text("Каталог моделей", 22, FG, true), new LinearLayout.LayoutParams(0, -2, 1));
        Button add = button("Пакет", T.btn2);
        add.setOnClickListener(v -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
            startActivityForResult(i, PICK);
        });
        Button kl = button("🔑", T.btn2); kl.setContentDescription("Ключ доступа к каталогу"); kl.setOnClickListener(v -> klyuch());
        LinearLayout.LayoutParams kp = new LinearLayout.LayoutParams(px(52), -2); kp.setMargins(0, 0, px(6), 0);
        head.addView(kl, kp);
        head.addView(add);
        root.addView(head);

        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        chips = new LinearLayout(this);
        chips.setPadding(px(12), px(4), px(12), px(8));
        hs.addView(chips);
        root.addView(hs);

        ScrollView sv = new ScrollView(this);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(px(12), 0, px(12), px(24));
        setTv = text("", 13, DIM, false);
        setTv.setPadding(px(8), px(2), px(8), px(6)); setTv.setOnClickListener(v -> { if (setTv.getText().toString().startsWith("🔒")) klyuch(); else izSeti(); });
        body.addView(setTv);
        empty = text("Каталог пуст.\n\nОткройте файл пакета (PechatC5_katalog.zip) из чата через «Открыть с помощью → Печать C5» или нажмите «Пакет».", 15, DIM, false);
        empty.setPadding(px(8), px(30), px(8), 0);
        body.addView(empty);
        grid = new LinearLayout(this);
        grid.setOrientation(LinearLayout.VERTICAL);
        body.addView(grid);
        sv.addView(body);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(HoloView.under(this, root, 3)); HoloDeck3.tilt(sv, grid);
        sv.getViewTreeObserver().addOnScrollChangedListener(() -> {
            if (pokazano < vidno.size() && sv.getScrollY() + sv.getHeight() * 2 > body.getHeight()) grid.post(() -> { if (pokazano < vidno.size() && sv.getScrollY() + sv.getHeight() * 2 > body.getHeight()) eshche(); });
        });
        reload(); izSeti();
    }

    @Override
    protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rq == PICK && rc == RESULT_OK && data != null && data.getData() != null) doImport(this, data.getData(), this::reload);
    }

    /** Импорт с ожиданием и сообщением; done вызывается на экране после успеха. */
    static void doImport(Activity a, Uri u, Runnable done) {
        final AlertDialog wait = new AlertDialog.Builder(a).setMessage("Добавляю пакет в каталог…").setCancelable(false).show();
        new Thread(() -> {
            String msg;
            boolean ok = false;
            try { msg = "В каталоге " + importPack(a, u) + " моделей из пакета"; ok = true; }
            catch (Throwable e) { msg = "Пакет не добавлен: " + e.getMessage(); }
            final String m = msg;
            final boolean fine = ok;
            a.runOnUiThread(() -> {
                wait.dismiss();
                Toast.makeText(a, m, Toast.LENGTH_LONG).show();
                if (fine && done != null) done.run();
            });
        }).start();
    }

    private static final int PORCIYA = 12;

    private void reload() {
        items.clear();
        items.addAll(Nashi.spisok(this)); items.addAll(load(this));
        Map<String, Integer> cats = new LinkedHashMap<>();
        cats.put("Все", items.size());
        int sellCount = 0;
        int pech = 0;
        for (JSONObject it : items) if (it.has("_net")) { if (bylo(it).equals("p")) pech++; } else if (it.optBoolean("sell_ok", true)) sellCount++;
        if (pech > 0) cats.put(BYLO, pech);
        if (sellCount > 0) cats.put("Можно продавать", sellCount);
        for (JSONObject it : items) { String c = it.optString("category", "Разное"); cats.put(c, cats.getOrDefault(c, 0) + 1); }
        if (!cats.containsKey(category)) category = "Все";
        chips.removeAllViews();
        for (Map.Entry<String, Integer> e : cats.entrySet()) {
            TextView c = text(e.getKey() + "  " + e.getValue(), 14, e.getKey().equals(category) ? T.on(ACCENT) : FG, true);
            c.setPadding(px(14), px(8), px(14), px(8));
            c.setBackground(shape(e.getKey().equals(category) ? ACCENT : T.btn2, 18));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(px(4), 0, px(4), 0);
            final String k = e.getKey();
            c.setOnClickListener(v -> { category = k; reload(); });
            chips.addView(c, lp);
        }
        grid.removeAllViews();
        empty.setVisibility(items.isEmpty() ? View.VISIBLE : View.GONE);
        int bylo = category.equals(pokKat) ? pokazano : 0;      // обновление из сети не сбрасывает прокрутку
        vidno.clear(); pokazano = 0; pokKat = category;
        for (JSONObject it : items) {
            if (category.equals(BYLO)) { if (!it.has("_net") || !bylo(it).equals("p")) continue; }
            else if (category.equals("Можно продавать")) { if (it.has("_net") || !it.optBoolean("sell_ok", true)) continue; }
            else if (!category.equals("Все") && !category.equals(it.optString("category"))) continue;
            vidno.add(it);
        }
        do eshche(); while (pokazano < bylo && pokazano < vidno.size());
    }

    /** Карточки добавляются порциями: 76 сразу — тяжёлый первый кадр. */
    private final List<JSONObject> vidno = new ArrayList<>();
    private int pokazano;
    private String pokKat = "";

    private void eshche() {
        for (int k = 0; k < PORCIYA && pokazano < vidno.size(); k += 2) {
            LinearLayout row = new LinearLayout(this);
            for (int i = 0; i < 2; i++) {
                if (pokazano >= vidno.size()) { row.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1)); break; }
                JSONObject it = vidno.get(pokazano++);
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
                lp.setMargins(px(4), px(4), px(4), px(4));
                row.addView(it.has("_net") ? kartochka(it) : card(it), lp);
            }
            grid.addView(row);
        }
    }

    private Bitmap thumb(JSONObject it) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inSampleSize = 1;
        return BitmapFactory.decodeFile(new File(it.optString("_dir"), it.optString("thumb")).getPath(), o);
    }

    private View dots(JSONObject it) {
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        JSONArray f = it.optJSONArray("filaments");
        if (f != null) for (int i = 0; i < f.length(); i++) {
            JSONObject x = f.optJSONObject(i);
            View d = new View(this);
            GradientDrawable g = new HudFrame();
            g.setShape(GradientDrawable.OVAL);
            int col;
            try { col = Color.parseColor(x.optString("color", "#888888")); } catch (Exception e) { col = 0xFF888888; }
            g.setColor(col); g.setStroke(px(1), 0xFF5A6068);
            d.setBackground(g);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(px(12), px(12));
            lp.setMargins(0, 0, px(4), 0);
            r.addView(d, lp);
            TextView t = text(x.optString("type", ""), 12, DIM, false);
            t.setPadding(0, 0, px(8), 0);
            r.addView(t);
        }
        return r;
    }

    private View card(JSONObject it) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackground(shape(CARD, 18));
        c.setPadding(px(10), px(10), px(10), px(12));
        ImageView iv = new ImageView(this);
        iv.setAdjustViewBounds(true);
        iv.setBackground(shape(0xFFECE9E4, 12));
        iv.setClipToOutline(true);
        Bitmap bm = thumb(it);
        if (bm != null) iv.setImageBitmap(bm);
        c.addView(iv, new LinearLayout.LayoutParams(-1, -2));
        TextView name = text(it.optString("name"), 14.5f, FG, true);
        name.setPadding(0, px(8), 0, px(2));
        name.setMaxLines(2);
        c.addView(name);
        c.addView(text(SliceInfo.hms(it.optInt("seconds")) + String.format(Locale.ROOT, " · %.0f г", it.optDouble("grams", 0)), 13, DIM, false));
        c.addView(dots(it));
        boolean sell = it.optBoolean("sell_ok", true);
        TextView lic = text(sell ? "можно продавать" : "только для себя", 11.5f, sell ? 0xFF7FD6A0 : 0xFFE0A030, true);
        lic.setPadding(px(8), px(3), px(8), px(3));
        lic.setBackground(shape(sell ? 0xFF1E3A2B : 0xFF3A2E1A, 10));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.setMargins(0, px(6), 0, 0);
        c.addView(lic, lp);
        c.setOnClickListener(v -> details(it));
        return c;
    }

    private void details(JSONObject it) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(10), px(20), 0);
        ImageView iv = new ImageView(this);
        iv.setAdjustViewBounds(true);
        Bitmap bm = thumb(it);
        if (bm != null) iv.setImageBitmap(bm);
        l.addView(iv, new LinearLayout.LayoutParams(-1, -2));
        TextView d = text(it.optString("description"), 14.5f, T.fg, false);
        d.setPadding(0, px(10), 0, px(6));
        l.addView(d);
        StringBuilder s = new StringBuilder();
        s.append("Время печати: ").append(SliceInfo.hms(it.optInt("seconds"))).append('\n');
        s.append(String.format(Locale.ROOT, "Пластик: %.0f г", it.optDouble("grams", 0)));
        JSONArray f = it.optJSONArray("filaments");
        if (f != null) for (int i = 0; i < f.length(); i++) {
            JSONObject x = f.optJSONObject(i);
            s.append(String.format(Locale.ROOT, "\n  пластик %d: %s, %.0f г — из слота %d", x.optInt("id"), x.optString("type"), x.optDouble("grams"), x.optInt("id")));
        }
        if (it.optInt("tool_changes") > 0) s.append("\nСмен головки: ").append(it.optInt("tool_changes"));
        s.append("\nЛицензия: ").append(it.optString("license", "—"));
        l.addView(text(s.toString(), 13.5f, T.dim, false));
        ScrollView sv = new ScrollView(this);
        sv.addView(l);
        new AlertDialog.Builder(this).setTitle(it.optString("name")).setView(sv)
                .setPositiveButton("Печатать", (dd, w) -> {
                    File g = new File(it.optString("_dir"), it.optString("file"));
                    setResult(RESULT_OK, new Intent().putExtra(EXTRA_FILE, g.getPath()).putExtra(EXTRA_NAME, it.optString("file")));
                    finish();
                })
                .setNegativeButton("Назад", null).show();
    }
}
