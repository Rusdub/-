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
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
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
    static final String EXTRA_FILE = "catalogFile", EXTRA_NAME = "catalogName";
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

    // ------------------------------------------------------------------ экран
    private int px(float v) { return Math.round(v * dp); }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private GradientDrawable shape(int color, float r) {
        GradientDrawable g = new GradientDrawable();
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
        root.setBackgroundColor(BG);
        root.setFitsSystemWindows(true);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(px(16), px(12), px(14), px(6));
        head.addView(text("Каталог моделей", 22, FG, true), new LinearLayout.LayoutParams(0, -2, 1));
        Button add = button("Добавить пакет", T.btn2);
        add.setOnClickListener(v -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
            startActivityForResult(i, PICK);
        });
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
        empty = text("Каталог пуст.\n\nОткройте файл пакета (PechatC5_katalog.zip) из чата через «Открыть с помощью → Печать C5» или нажмите «Добавить пакет».", 15, DIM, false);
        empty.setPadding(px(8), px(30), px(8), 0);
        body.addView(empty);
        grid = new LinearLayout(this);
        grid.setOrientation(LinearLayout.VERTICAL);
        body.addView(grid);
        sv.addView(body);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        reload();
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

    private void reload() {
        items.clear();
        items.addAll(load(this));
        Map<String, Integer> cats = new LinkedHashMap<>();
        cats.put("Все", items.size());
        int sellCount = 0;
        for (JSONObject it : items) if (it.optBoolean("sell_ok", true)) sellCount++;
        cats.put("Можно продавать", sellCount);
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
        LinearLayout row = null;
        int n = 0;
        for (JSONObject it : items) {
            if (category.equals("Можно продавать")) { if (!it.optBoolean("sell_ok", true)) continue; }
            else if (!category.equals("Все") && !category.equals(it.optString("category"))) continue;
            if (n % 2 == 0) {
                row = new LinearLayout(this);
                grid.addView(row);
            }
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
            lp.setMargins(px(4), px(4), px(4), px(4));
            row.addView(card(it), lp);
            n++;
        }
        if (n % 2 == 1 && row != null) row.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1));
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
            GradientDrawable g = new GradientDrawable();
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
        TextView d = text(it.optString("description"), 14.5f, 0xFF202124, false);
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
        l.addView(text(s.toString(), 13.5f, 0xFF5F6368, false));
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
