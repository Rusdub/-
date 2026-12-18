package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.text.InputType;
import android.text.SpannableStringBuilder;
import android.text.style.ForegroundColorSpan;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Склад катушек: что есть, сколько ушло и осталось, температуры производителя.
 * Катушка со склада привязывается к слоту — остаток слота ведётся по ней (расход печати вычитается),
 * а температура сопла этого слота: первые 10 минут печати — максимум катушки, дальше — середина диапазона.
 */
final class Stock {
    private Stock() { }

    static final class Item {
        String id, name, brand, material; int color, tMin, tMax; float full, left;
        JSONObject json() throws Exception {
            return new JSONObject().put("id", id).put("name", name).put("brand", brand).put("material", material).put("color", color)
                    .put("tMin", tMin).put("tMax", tMax).put("full", full).put("left", left);
        }
        static Item of(JSONObject o) {
            Item i = new Item();
            i.id = o.optString("id"); i.name = o.optString("name"); i.brand = o.optString("brand"); i.material = o.optString("material", "PLA");
            i.color = o.optInt("color", 0xFF888888); i.tMin = o.optInt("tMin", 0); i.tMax = o.optInt("tMax", 0);
            i.full = (float) o.optDouble("full", 1000); i.left = (float) o.optDouble("left", i.full);
            return i;
        }
        int mid() { return Math.round((tMin + tMax) / 2f); }
    }

    static List<Item> load(SharedPreferences p) {
        seed(p);
        List<Item> r = new ArrayList<>();
        try { JSONArray a = new JSONArray(p.getString("stock", "[]")); for (int i = 0; i < a.length(); i++) r.add(Item.of(a.getJSONObject(i))); } catch (Exception ignored) { }
        return r;
    }

    static void save(SharedPreferences p, List<Item> l) {
        try { JSONArray a = new JSONArray(); for (Item i : l) a.put(i.json()); p.edit().putString("stock", a.toString()).apply(); } catch (Exception ignored) { }
    }

    static Item find(List<Item> l, String id) { for (Item i : l) if (i.id.equals(id)) return i; return null; }

    /** Первые катушки — те, что пришли (CC3D Silk PLA, 195–225 °C). */
    private static void seed(SharedPreferences p) {
        if (p.getBoolean("stockSeeded", false)) return;
        String[] nm = {"Зелёный", "Жемчужно-белый", "Золотой", "Фиолетовый", "Красный", "Синий", "Розовый", "Серебристый", "Медный"};
        int[] col = {0xFF3CC84A, 0xFFEDEAE0, 0xFFD4AF37, 0xFF8E44AD, 0xFFD02020, 0xFF2050D0, 0xFFF06EAA, 0xFFC0C0C8, 0xFFB87333};
        try {
            JSONArray a = new JSONArray(p.getString("stock", "[]"));
            for (int i = 0; i < nm.length; i++) {
                Item it = new Item(); it.id = "s" + System.currentTimeMillis() + i; it.name = nm[i]; it.brand = "CC3D Silk"; it.material = "PLA";
                it.color = col[i]; it.tMin = 195; it.tMax = 225; it.full = 1000; it.left = 1000;
                a.put(it.json());
            }
            p.edit().putString("stock", a.toString()).putBoolean("stockSeeded", true).apply();
        } catch (Exception ignored) { }
    }

    static String linkOf(SharedPreferences p, int slot) { return p.getString("stockSlot_" + slot, ""); }

    static int slotOfItem(SharedPreferences p, String id) { for (int s = 1; s <= 4; s++) if (id.equals(linkOf(p, s))) return s; return 0; }

    /** Остаток слота → в катушку склада (после печати, при снятии). */
    static void sync(SharedPreferences p) {
        List<Item> l = load(p); boolean ch = false;
        for (int s = 1; s <= 4; s++) {
            Item it = find(l, linkOf(p, s));
            float g = p.getFloat("spoolG_" + s, -1);
            if (it != null && g >= 0 && Math.abs(it.left - g) > 0.05f) { it.left = g; ch = true; }
        }
        if (ch) save(p, l);
    }

    /** Поставить катушку склада в слот (id пустой — катушка не со склада). */
    static void link(SharedPreferences p, int slot, String id) {
        sync(p);
        SharedPreferences.Editor e = p.edit();
        for (int s = 1; s <= 4; s++) if (s != slot && !id.isEmpty() && id.equals(linkOf(p, s))) e.remove("stockSlot_" + s);   // катушка одна — из старого слота убрать
        if (id.isEmpty()) { e.remove("stockSlot_" + slot).apply(); return; }
        Item it = find(load(p), id);
        if (it == null) { e.apply(); return; }
        e.putString("stockSlot_" + slot, id).putFloat("spoolG_" + slot, it.left).putFloat("spoolFull_" + slot, it.full).remove("spoolUse_" + slot).apply();
    }

    static void unlink(SharedPreferences p, int slot) { sync(p); p.edit().remove("stockSlot_" + slot).apply(); }

    /** Температура по катушке: 10 мин — максимум, дальше середина. Только для греющегося в работу сопла (дежурное не трогается). В фоне. */
    private static final long[] sentAt = new long[4];
    static void enforce(SharedPreferences p, JSONObject d, boolean active, FfClient c) {
        if (!active || d == null) return;
        JSONArray ntt = d.optJSONArray("nozzleTargetTemps");
        if (ntt == null) return;
        double dur = d.optDouble("printDuration", 0);
        List<Item> l = null;
        int[] n = {-200, -200, -200, -200}; boolean send = false; long now = System.currentTimeMillis();
        int act = -1; double best = 0;                                          // печатает то сопло, у которого цель выше всех
        for (int i = 0; i < Math.min(4, ntt.length()); i++) if (ntt.optDouble(i) > best) { best = ntt.optDouble(i); act = i; }
        for (int s = 1; s <= 4; s++) {
            if (s - 1 != act) continue;
            String id = linkOf(p, s);
            if (id.isEmpty() || TempHold.get(p, s - 1) > 0) continue;            // ручная температура важнее
            if (l == null) l = load(p);
            Item it = find(l, id);
            if (it == null || it.tMax <= 0) continue;
            int want = dur < 600 ? it.tMax : it.mid();
            int tgt = (int) Math.round(ntt.optDouble(s - 1, 0));
            if (tgt >= it.tMin - 15 && tgt != want && now - sentAt[s - 1] > 3000) { n[s - 1] = want; sentAt[s - 1] = now; send = true; }
        }
        if (send) try { c.temperature(n, -200, -200); } catch (Throwable ignored) { }
    }

    // ---------- окна ----------
    static CharSequence line(SharedPreferences p, Item it) {
        SpannableStringBuilder sb = new SpannableStringBuilder("■■ ");
        sb.setSpan(new ForegroundColorSpan(it.color), 0, 2, 0);
        int sl = slotOfItem(p, it.id);
        float g = it.left;
        if (sl > 0) { float g0 = p.getFloat("spoolG_" + sl, -1); if (g0 >= 0) g = g0; }
        sb.append(it.name + " · " + it.brand + " " + it.material + (it.tMax > 0 ? " · " + it.tMin + "–" + it.tMax + "°" : "")
                + String.format(Locale.ROOT, "\n    ушло %.0f г · осталось %.0f г из %.0f", Math.max(0, it.full - g), Math.max(0, g), it.full)
                + (sl > 0 ? " · в слоте " + sl : ""));
        return sb;
    }

    static void show(Activity a, SharedPreferences p, Runnable changed) {
        sync(p);
        List<Item> l = load(p);
        CharSequence[] rows = new CharSequence[l.size() + 1];
        for (int i = 0; i < l.size(); i++) rows[i] = line(p, l.get(i));
        rows[l.size()] = "＋ Добавить катушку";
        new AlertDialog.Builder(a).setTitle("📦 Склад катушек").setItems(rows, (dl, w) -> edit(a, p, w < l.size() ? l.get(w) : null, () -> { if (changed != null) changed.run(); show(a, p, changed); }))
                .setNegativeButton("Закрыть", null).show();
    }

    static void edit(Activity a, SharedPreferences p, Item src, Runnable done) {
        LinearLayout v = new LinearLayout(a); v.setOrientation(LinearLayout.VERTICAL); v.setPadding(48, 16, 48, 0);
        Item it = src != null ? src : new Item();
        if (src == null) { it.id = "s" + System.currentTimeMillis(); it.name = ""; it.brand = ""; it.material = "PLA"; it.color = 0xFF888888; it.tMin = 195; it.tMax = 225; it.full = 1000; it.left = 1000; }
        EditText nm = field(a, v, "цвет / название", it.name, false), br = field(a, v, "марка", it.brand, false), mt = field(a, v, "пластик (PLA, PETG…)", it.material, false);
        EditText cl = field(a, v, "цвет, #RRGGBB", String.format("#%06X", it.color & 0xFFFFFF), false);
        EditText t1 = field(a, v, "температура от, °C", String.valueOf(it.tMin), true), t2 = field(a, v, "температура до, °C", String.valueOf(it.tMax), true);
        EditText fu = field(a, v, "полная катушка, г", String.valueOf(Math.round(it.full)), true), lf = field(a, v, "осталось, г", String.valueOf(Math.round(it.left)), true);
        AlertDialog.Builder b = new AlertDialog.Builder(a).setTitle(src == null ? "Новая катушка" : "Катушка").setView(v)
                .setPositiveButton("Сохранить", (d, w) -> {
                    List<Item> l = load(p);
                    Item x = find(l, it.id); if (x == null) { x = it; l.add(x); }
                    try {
                        x.name = nm.getText().toString().trim(); x.brand = br.getText().toString().trim(); x.material = mt.getText().toString().trim();
                        try { x.color = Color.parseColor(cl.getText().toString().trim()); } catch (Exception ignored) { }
                        x.tMin = Integer.parseInt(t1.getText().toString().trim()); x.tMax = Integer.parseInt(t2.getText().toString().trim());
                        x.full = Float.parseFloat(fu.getText().toString().trim()); x.left = Float.parseFloat(lf.getText().toString().trim());
                    } catch (Exception ignored) { }
                    save(p, l);
                    int sl = slotOfItem(p, x.id);
                    if (sl > 0) p.edit().putFloat("spoolG_" + sl, x.left).putFloat("spoolFull_" + sl, x.full).remove("spoolUse_" + sl).apply();
                    if (done != null) done.run();
                })
                .setNegativeButton("Отмена", null);
        if (src != null) b.setNeutralButton("Удалить", (d, w) -> {
            int sl = slotOfItem(p, src.id); if (sl > 0) p.edit().remove("stockSlot_" + sl).apply();
            List<Item> l = load(p); l.remove(find(l, src.id)); save(p, l);
            if (done != null) done.run();
        });
        b.show();
    }

    private static EditText field(Activity a, LinearLayout v, String hint, String val, boolean num) {
        TextView t = new TextView(a); t.setText(hint); t.setTextSize(12); v.addView(t);
        EditText e = new EditText(a); e.setText(val); if (num) e.setInputType(InputType.TYPE_CLASS_NUMBER);
        v.addView(e); return e;
    }

    /** В слот поставили другую катушку — спросить, какая это со склада. */
    static void askSlot(Activity a, SharedPreferences p, int slot, int slotColor, Runnable changed) {
        List<Item> l = load(p);
        final List<Item> sorted = new ArrayList<>(l);
        sorted.sort((x, y) -> Double.compare(dist(x.color, slotColor), dist(y.color, slotColor)));   // похожие по цвету — первыми
        CharSequence[] rows = new CharSequence[sorted.size() + 1];
        for (int i = 0; i < sorted.size(); i++) rows[i] = line(p, sorted.get(i));
        rows[sorted.size()] = "Не со склада";
        SpannableStringBuilder title = new SpannableStringBuilder("В слот " + slot + " поставили катушку ■■ — какую со склада?");
        int k = title.toString().indexOf('■'); title.setSpan(new ForegroundColorSpan(slotColor), k, k + 2, 0);
        new AlertDialog.Builder(a).setTitle(title).setItems(rows, (d, w) -> {
            link(p, slot, w < sorted.size() ? sorted.get(w).id : "");
            if (changed != null) changed.run();
        }).setNegativeButton("Позже", null).show();
    }

    static double dist(int a, int b) {
        int r = ((a >> 16) & 255) - ((b >> 16) & 255), g = ((a >> 8) & 255) - ((b >> 8) & 255), bl = (a & 255) - (b & 255);
        return 2 * r * r + 4 * g * g + 3 * bl * bl;
    }
}
