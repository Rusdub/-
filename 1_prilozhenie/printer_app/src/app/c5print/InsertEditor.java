package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.drawable.GradientDrawable;
import android.text.InputType;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Закладные в редакторе: выбрать магнит или утяжелитель и размер, нажать на виде сверху — куда положить, на виде сбоку
 * (там видны слои) — на какой высоте. Срез детали на высоте гнезда подсвечен; гнездо, вылезающее из детали, — красное.
 * Внизу — где принтер остановится и сколько будет ждать (по умолчанию 3 мин, можно менять).
 */
final class InsertEditor {
    private static final int HFG = 0xFFDDEBFA, HDIM = 0xFF9DB9D2;
    private final Activity a;
    private final Item it;
    private final double L, L0;                    // высота слоя и первого слоя
    private final SharedPreferences prefs;
    private final float dp;
    private final Runnable onChange;
    private final List<Insert> list;
    private int cur;
    private int kind;
    private float[] v;                             // вершины показа в осях детали (с масштабом)
    private int[] t;
    private double x0, y0, x1, y1, ztop;
    private PlanView plan;
    private SideView side;
    private TextView info, zText;
    private LinearLayout sizes;
    private final java.util.IdentityHashMap<Insert, String> probs = new java.util.IdentityHashMap<>();
    private double sliceZ = -1;
    private float[] sliceSeg = new float[0];
    private static final int ACC = 0xFF00B8D4, MAG = 0xFFE0218A, BAD = 0xFFE5484D;

    InsertEditor(Activity a, Item it, double layer, double layer0, Runnable onChange) {
        this.a = a; this.it = it; this.L = layer; this.L0 = layer0; this.onChange = onChange;
        prefs = a.getSharedPreferences("printer", Activity.MODE_PRIVATE);
        dp = a.getResources().getDisplayMetrics().density;
        list = new ArrayList<>();
        for (Insert in : it.inserts) list.add(in.copy());
        v = new float[it.pv.length];
        for (int i = 0; i < v.length; i++) v[i] = (float) (it.pv[i] * it.scale);
        t = it.pt;
        x0 = y0 = 1e9; x1 = y1 = -1e9; ztop = 0;
        for (int i = 0; i < v.length; i += 3) {
            x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); ztop = Math.max(ztop, v[i + 2]);
        }
    }

    private int px(float d) { return Math.round(d * dp); }

    /** Верх слоя i (с 0). */
    double layerTop(int i) { return L0 + i * L; }

    int layerOf(double z) { return (int) Math.max(0, Math.round((z - L0) / L)); }

    double snap(double z) { return z <= L0 + 1e-6 ? L0 : layerTop(layerOf(z)); }

    /** Номер слоя (с 1), перед которым остановка: первый, чья середина выше верха гнезда. */
    int pauseLayer(Insert in) {
        double zt = in.pocketTop();
        for (int i = 1; i < 100000; i++) if ((layerTop(i) + layerTop(i - 1)) / 2 >= zt - 1e-6) return i + 1;
        return -1;
    }

    // ------------------------------------------------------------------ срез детали на высоте z: отрезки
    float[] slice(double z) {
        float[] seg = new float[4096];
        int n = 0;
        for (int i = 0; i < t.length; i += 3) {
            int ia = t[i] * 3, ib = t[i + 1] * 3, ic = t[i + 2] * 3;
            float za = v[ia + 2], zb = v[ib + 2], zc = v[ic + 2];
            if ((za < z && zb < z && zc < z) || (za > z && zb > z && zc > z)) continue;
            float[] p = new float[6];
            int k = 0;
            int[][] ed = {{ia, ib}, {ib, ic}, {ic, ia}};
            for (int[] e : ed) {
                float z1 = v[e[0] + 2], z2 = v[e[1] + 2];
                if ((z1 < z) == (z2 < z) || z1 == z2) continue;
                float f = (float) ((z - z1) / (z2 - z1));
                if (k < 6) { p[k++] = v[e[0]] + (v[e[1]] - v[e[0]]) * f; p[k++] = v[e[0] + 1] + (v[e[1] + 1] - v[e[0] + 1]) * f; }
            }
            if (k < 4) continue;
            if (n + 4 > seg.length) seg = java.util.Arrays.copyOf(seg, seg.length * 2);
            seg[n++] = p[0]; seg[n++] = p[1]; seg[n++] = p[2]; seg[n++] = p[3];
        }
        return java.util.Arrays.copyOf(seg, n);
    }

    /** Точка внутри среза: число пересечений луча вправо с отрезками нечётное. */
    static boolean inside(float[] seg, double x, double y) {
        boolean in = false;
        for (int i = 0; i < seg.length; i += 4) {
            double ax = seg[i], ay = seg[i + 1], bx = seg[i + 2], by = seg[i + 3];
            if ((ay > y) == (by > y)) continue;
            double xi = ax + (y - ay) / (by - ay) * (bx - ax);
            if (xi > x) in = !in;
        }
        return in;
    }

    /** Гнездо целиком в детали (по низу, середине и над крышкой) и сверху есть хотя бы 0,8 мм пластика. */
    String problem(Insert in) {
        if (in.pocketTop() + 0.8 > ztop) return "над закладной меньше 0,8 мм — не закроется";
        if (in.z < L0 + 0.39) return "под закладной меньше 0,4 мм — поставьте выше";
        double[] zs = {in.z + 0.05, (in.z + in.pocketTop()) / 2, in.pocketTop() + 0.4};
        double[][] ol = in.outline();
        for (double z : zs) {
            float[] seg = slice(z);
            if (!inside(seg, in.x, in.y)) return "центр гнезда вне детали";
            int step = Math.max(1, ol.length / 12);
            for (int i = 0; i < ol.length; i += step) {
                double dx = ol[i][0] - in.x, dy = ol[i][1] - in.y, r = Math.hypot(dx, dy);
                double ex = in.x + dx * (r + 0.8) / Math.max(r, 1e-6), ey = in.y + dy * (r + 0.8) / Math.max(r, 1e-6);   // + стенка 0,8 мм
                if (!inside(seg, ex, ey)) return "гнездо выходит из детали — стенка тоньше 0,8 мм";
            }
        }
        return null;
    }

    /** Центр среза на высоте z (средняя точка отрезков) — куда поставить новую закладную. */
    double[] center(double z) {
        float[] s = slice(z);
        if (s.length == 0) return new double[]{(x0 + x1) / 2, (y0 + y1) / 2};
        double sx = 0, sy = 0, w = 0;
        for (int i = 0; i < s.length; i += 4) { double l = Math.hypot(s[i + 2] - s[i], s[i + 3] - s[i + 1]); sx += (s[i] + s[i + 2]) / 2 * l; sy += (s[i + 1] + s[i + 3]) / 2 * l; w += l; }
        return w > 0 ? new double[]{sx / w, sy / w} : new double[]{(x0 + x1) / 2, (y0 + y1) / 2};
    }

    // ------------------------------------------------------------------ окно
    void show() {
        ScrollView sv = new ScrollView(a);
        LinearLayout l = new LinearLayout(a);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(16), px(6), px(16), px(8));
        sv.addView(l);
        l.addView(txt("Выберите закладную и размер. Сверху нажмите, куда положить; сбоку (там слои) — тяните вверх-вниз, на какой высоте. "
                + "В детали вырежется гнездо, а принтер перед слоем над ним отъедет, опустит стол и подождёт — положите закладную, печать продолжится сама.", 12.5f, HDIM));
        kind = list.isEmpty() ? Insert.MAGNET : list.get(0).kind;
        LinearLayout kinds = new LinearLayout(a);
        TextView km = chip("🧲 Магнит"), kw = chip("⚖ Утяжелитель");
        kinds.addView(km); kinds.addView(kw);
        l.addView(kinds);
        HorizontalScrollView hs = new HorizontalScrollView(a);
        hs.setHorizontalScrollBarEnabled(false);
        sizes = new LinearLayout(a);
        hs.addView(sizes);
        l.addView(hs);
        Runnable[] paintKinds = new Runnable[1];
        paintKinds[0] = () -> { mark(km, kind == Insert.MAGNET); mark(kw, kind == Insert.WEIGHT); fillSizes(); };
        km.setOnClickListener(x -> { kind = Insert.MAGNET; paintKinds[0].run(); });
        kw.setOnClickListener(x -> { kind = Insert.WEIGHT; paintKinds[0].run(); });

        l.addView(head("Вид сверху · нажмите, куда положить"));
        plan = new PlanView();
        l.addView(plan, new LinearLayout.LayoutParams(-1, px(260)));
        l.addView(head("Вид сбоку · слои · тяните, чтобы выбрать высоту"));
        side = new SideView();
        l.addView(side, new LinearLayout.LayoutParams(-1, px(200)));
        LinearLayout zr = new LinearLayout(a);
        zr.setGravity(Gravity.CENTER_VERTICAL);
        TextView dn = chip("▼ слой"), up = chip("▲ слой");
        zText = txt("", 13, HFG);
        zText.setPadding(px(8), 0, px(8), 0);
        dn.setOnClickListener(x -> moveZ(-1));
        up.setOnClickListener(x -> moveZ(1));
        zr.addView(dn);
        zr.addView(zText, new LinearLayout.LayoutParams(0, -2, 1));
        zr.addView(up);
        l.addView(zr);
        LinearLayout acts = new LinearLayout(a);
        TextView add = chip("+ Ещё одна"), del = chip("Удалить"), next = chip("Следующая ›");
        add.setOnClickListener(x -> { Insert n = list.isEmpty() ? Insert.preset(kind == Insert.MAGNET ? 2 : 11) : list.get(cur).copy(); if (list.isEmpty()) autoPlace(n); else { n.x += n.halfSize()[0] * 2 + 2; } list.add(n); cur = list.size() - 1; refresh(); });
        del.setOnClickListener(x -> { if (list.isEmpty()) return; list.remove(cur); cur = Math.max(0, Math.min(cur, list.size() - 1)); refresh(); });
        next.setOnClickListener(x -> { if (!list.isEmpty()) { cur = (cur + 1) % list.size(); refresh(); } });
        acts.addView(add); acts.addView(del); acts.addView(next);
        l.addView(acts);

        l.addView(head("Сколько ждать на остановке"));
        LinearLayout tr = new LinearLayout(a);
        int[] mins = {60, 120, 180, 300, 600};
        TextView[] tc = new TextView[mins.length + 1];
        Runnable[] paintT = new Runnable[1];
        for (int i = 0; i < mins.length; i++) {
            final int s = mins[i];
            tc[i] = chip(s / 60 + " мин");
            tc[i].setOnClickListener(x -> { prefs.edit().putInt("insPauseSec", s).apply(); paintT[0].run(); refresh(); });
            tr.addView(tc[i]);
        }
        tc[mins.length] = chip("своё…");
        tc[mins.length].setOnClickListener(x -> {
            EditText e = new EditText(a);
            e.setInputType(InputType.TYPE_CLASS_NUMBER);
            e.setHint("секунд (30…1800)");
            e.setText(String.valueOf(prefs.getInt("insPauseSec", 180)));
            new AlertDialog.Builder(a).setTitle("Пауза, секунд").setView(e).setPositiveButton("OK", (d, w) -> {
                try { prefs.edit().putInt("insPauseSec", Math.max(30, Math.min(1800, Integer.parseInt(e.getText().toString().trim())))).apply(); } catch (Exception ignored) { }
                paintT[0].run(); refresh();
            }).show();
        });
        tr.addView(tc[mins.length]);
        HorizontalScrollView ths = new HorizontalScrollView(a);
        ths.setHorizontalScrollBarEnabled(false);
        ths.addView(tr);
        l.addView(ths);
        paintT[0] = () -> { int s = prefs.getInt("insPauseSec", 180); boolean any = false; for (int i = 0; i < mins.length; i++) { mark(tc[i], mins[i] == s); any |= mins[i] == s; } mark(tc[mins.length], !any); if (!any) tc[mins.length].setText(s + " с"); };
        paintT[0].run();
        info = txt("", 13, HFG);
        info.setPadding(0, px(10), 0, 0);
        l.addView(info);
        if (list.isEmpty()) { Insert n = Insert.preset(2); autoPlace(n); list.add(n); }
        paintKinds[0].run();
        refresh();
        new AlertDialog.Builder(a).setTitle("🧲 Закладные: магниты и утяжелители").setView(sv)
                .setPositiveButton("Готово", (d, w) -> { it.inserts = new ArrayList<>(list); onChange.run(); })
                .setNeutralButton("Убрать все", (d, w) -> { it.inserts = new ArrayList<>(); onChange.run(); })
                .setNegativeButton("Отмена", null).show();
    }

    private void autoPlace(Insert n) {
        n.z = snap(Math.max(1.0, L0 + 2 * L));
        double[] c = center(n.z + n.height() / 2);
        n.x = c[0]; n.y = c[1];
    }

    private void fillSizes() {
        sizes.removeAllViews();
        Insert sel = list.isEmpty() ? null : list.get(cur);
        for (int i = 0; i < Insert.PRESETS.length; i++) {
            if ((int) Insert.PRESETS[i][1] != kind) continue;
            final int k = i;
            TextView c = chip((String) Insert.PRESETS[i][0]);
            Insert p = Insert.preset(i);
            mark(c, sel != null && sel.kind == p.kind && sel.label().equals(p.label()));
            c.setOnClickListener(x -> applyPreset(Insert.preset(k)));
            sizes.addView(c);
        }
        TextView own = chip("свой размер…");
        own.setOnClickListener(x -> customSize());
        sizes.addView(own);
    }

    private void applyPreset(Insert p) {
        if (list.isEmpty()) { autoPlace(p); list.add(p); cur = 0; }
        else { Insert o = list.get(cur); p.x = o.x; p.y = o.y; p.z = o.z; list.set(cur, p); }
        refresh();
    }

    private void customSize() {
        LinearLayout l = new LinearLayout(a);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(6), px(20), 0);
        EditText d = num("диаметр (или ширина бруска), мм"), w = num("длина бруска, мм (пусто — круглый)"), h = num("высота, мм"), c = num("зазор по кругу, мм (магнит 0.1–0.15, груз 0.2)");
        Insert s = list.isEmpty() ? Insert.preset(2) : list.get(cur);
        d.setText(fmt(s.shape == Insert.BOX ? s.w : s.d)); if (s.shape == Insert.BOX) w.setText(fmt(s.l)); h.setText(fmt(s.height())); c.setText(fmt(s.clear));
        l.addView(d); l.addView(w); l.addView(h); l.addView(c);
        new AlertDialog.Builder(a).setTitle("Свой размер").setView(l).setPositiveButton("OK", (dd, ww) -> {
            try {
                Insert n = new Insert();
                n.kind = kind;
                double dv = Double.parseDouble(d.getText().toString().replace(',', '.')), hv = Double.parseDouble(h.getText().toString().replace(',', '.'));
                String ws = w.getText().toString().trim().replace(',', '.');
                if (ws.isEmpty()) { n.shape = Insert.CYL; n.d = dv; } else { n.shape = Insert.BOX; n.w = dv; n.l = Double.parseDouble(ws); }
                n.h = hv;
                n.clear = Math.max(0, Math.min(1, Double.parseDouble(c.getText().toString().replace(',', '.'))));
                applyPreset(n);
            } catch (Exception e) { android.widget.Toast.makeText(a, "Нужны числа в мм", android.widget.Toast.LENGTH_SHORT).show(); }
        }).show();
    }

    private EditText num(String hint) {
        EditText e = new EditText(a);
        e.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        e.setHint(hint);
        return e;
    }

    private static String fmt(double v) { return v == Math.rint(v) ? String.valueOf((long) v) : String.format(Locale.ROOT, "%.2f", v); }

    private void moveZ(int d) {
        if (list.isEmpty()) return;
        Insert in = list.get(cur);
        in.z = Math.max(L0, snap(in.z + d * L));
        refresh();
    }

    private void refresh() {
        fillSizes();
        if (list.isEmpty()) { plan.invalidate(); side.invalidate(); zText.setText("закладных нет"); info.setText("Нажмите «+ Ещё одна»."); return; }
        Insert in = list.get(cur);
        zText.setText(String.format(Locale.ROOT, "№%d · низ гнезда %.2f мм (слой %d) · верх %.2f", cur + 1, in.z, layerOf(in.z) + 1, in.pocketTop()));
        StringBuilder b = new StringBuilder();
        int sec = prefs.getInt("insPauseSec", 180);
        java.util.TreeMap<Integer, StringBuilder> stops = new java.util.TreeMap<>();
        probs.clear();
        for (int i = 0; i < list.size(); i++) {
            Insert q = list.get(i);
            String pr = problem(q);
            probs.put(q, pr);
            b.append(String.format(Locale.ROOT, "%s №%d %s — %s\n", pr == null ? "✓" : "⚠", i + 1, q.label(), pr == null ? "внутри детали" : pr));
            stops.computeIfAbsent(pauseLayer(q), k -> new StringBuilder()).append(stops.containsKey(pauseLayer(q)) && stops.get(pauseLayer(q)).length() > 0 ? ", " : "").append("№").append(i + 1);
        }
        for (java.util.Map.Entry<Integer, StringBuilder> e : stops.entrySet())
            b.append(String.format(Locale.ROOT, "⏸ Остановка перед слоем %d (Z %.2f): положите %s · ждать %s\n", e.getKey(), layerTop(e.getKey() - 1), e.getValue(),
                    sec % 60 == 0 ? sec / 60 + " мин" : sec + " с"));
        b.append("Голова уедет назад, стол опустится на 10 мм — кладите спереди. После паузы печать продолжится сама.");
        info.setText(b.toString().trim());
        plan.invalidate();
        side.invalidate();
    }

    // ------------------------------------------------------------------ элементы окна
    private TextView txt(String s, float sp, int c) { TextView t = new TextView(a); t.setText(s); t.setTextSize(sp); t.setTextColor(c); return t; }

    private TextView head(String s) {
        TextView t = txt(s, 13, HDIM);
        t.setPadding(0, px(12), 0, px(6));
        return t;
    }

    private TextView chip(String s) {
        TextView c = txt(s, 13.5f, HFG);
        c.setPadding(px(12), px(8), px(12), px(8));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.setMargins(0, px(4), px(6), px(4));
        c.setLayoutParams(lp);
        mark(c, false);
        return c;
    }

    private void mark(TextView c, boolean on) {
        GradientDrawable g = new HudFrame();
        g.setCornerRadius(px(16));
        g.setColor(on ? ACC : 0xFF16283C);
        c.setBackground(g);
        c.setTextColor(on ? Color.WHITE : HFG);
    }

    // ------------------------------------------------------------------ вид сверху: силуэт, срез на высоте гнезда, гнёзда
    final class PlanView extends View {
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        Bitmap sil;
        float sc, ox, oy;
        PlanView() { super(a); }

        private void layout() {
            float w = getWidth(), h = getHeight(), pad = 14 * dp;
            sc = (float) Math.min((w - 2 * pad) / Math.max(1, x1 - x0), (h - 2 * pad) / Math.max(1, y1 - y0));
            ox = (float) (w / 2 - (x0 + x1) / 2 * sc); oy = (float) (h / 2 + (y0 + y1) / 2 * sc);
        }

        float X(double x) { return (float) (ox + x * sc); }
        float Y(double y) { return (float) (oy - y * sc); }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) { sil = null; }

        @Override protected void onDraw(Canvas c) {
            layout();
            GradientDrawable bg = new HudFrame();
            bg.setColor(0xFF10131F); bg.setCornerRadius(14 * dp); bg.setBounds(0, 0, getWidth(), getHeight()); bg.draw(c);
            if (sil == null && getWidth() > 0) {                      // силуэт сверху — один раз
                sil = Bitmap.createBitmap(getWidth(), getHeight(), Bitmap.Config.ARGB_8888);
                Canvas sc2 = new Canvas(sil);
                Paint q = new Paint(Paint.ANTI_ALIAS_FLAG);
                q.setColor(0x33FFFFFF);
                Path path = new Path();
                for (int i = 0; i < t.length; i += 3) {
                    int ia = t[i] * 3, ib = t[i + 1] * 3, ic = t[i + 2] * 3;
                    path.moveTo(X(v[ia]), Y(v[ia + 1])); path.lineTo(X(v[ib]), Y(v[ib + 1])); path.lineTo(X(v[ic]), Y(v[ic + 1])); path.close();
                    if (i % 30000 == 29997) { sc2.drawPath(path, q); path.reset(); }
                }
                sc2.drawPath(path, q);
            }
            if (sil != null) c.drawBitmap(sil, 0, 0, null);
            if (list.isEmpty()) return;
            Insert in = list.get(cur);
            double mz = (in.z + in.pocketTop()) / 2;
            if (Math.abs(mz - sliceZ) > 1e-6) { sliceZ = mz; sliceSeg = slice(mz); }
            float[] seg = sliceSeg;                                        // срез детали на высоте гнезда
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2 * dp);
            p.setColor(ACC);
            for (int i = 0; i < seg.length; i += 4) c.drawLine(X(seg[i]), Y(seg[i + 1]), X(seg[i + 2]), Y(seg[i + 3]), p);
            for (int i = 0; i < list.size(); i++) {
                Insert q = list.get(i);
                double[][] ol = q.outline();
                Path path = new Path();
                for (int k = 0; k < ol.length; k++) { if (k == 0) path.moveTo(X(ol[k][0]), Y(ol[k][1])); else path.lineTo(X(ol[k][0]), Y(ol[k][1])); }
                path.close();
                boolean bad = probs.get(q) != null;
                int col = bad ? BAD : i == cur ? MAG : 0xFFB0BEC5;
                p.setStyle(Paint.Style.FILL); p.setColor((col & 0x00FFFFFF) | (i == cur ? 0x66000000 : 0x33000000)); c.drawPath(path, p);
                p.setStyle(Paint.Style.STROKE); p.setColor(col); p.setStrokeWidth((i == cur ? 2.4f : 1.4f) * dp); c.drawPath(path, p);
                p.setStyle(Paint.Style.FILL); p.setColor(Color.WHITE); p.setTextSize(11 * dp); p.setTextAlign(Paint.Align.CENTER);
                c.drawText(String.valueOf(i + 1), X(q.x), Y(q.y) + 4 * dp, p);
            }
            p.setTextAlign(Paint.Align.LEFT); p.setTextSize(11 * dp); p.setColor(0xAAFFFFFF);
            c.drawText(String.format(Locale.ROOT, "срез на %.1f мм", (in.z + in.pocketTop()) / 2), 10 * dp, getHeight() - 10 * dp, p);
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (list.isEmpty()) return true;
            getParent().requestDisallowInterceptTouchEvent(true);
            double x = (e.getX() - ox) / sc, y = (oy - e.getY()) / sc;
            if (e.getAction() == MotionEvent.ACTION_DOWN)                     // нажали на другое гнездо — выбрать его
                for (int i = 0; i < list.size(); i++) { Insert q = list.get(i); if (Math.hypot(q.x - x, q.y - y) < q.halfSize()[0] && i != cur) { cur = i; refresh(); return true; } }
            Insert in = list.get(cur);
            in.x = Math.round(x * 10) / 10.0; in.y = Math.round(y * 10) / 10.0;
            if (e.getAction() == MotionEvent.ACTION_UP) refresh(); else { invalidate(); side.invalidate(); }
            return true;
        }
    }

    // ------------------------------------------------------------------ вид сбоку: силуэт по X–Z, линии слоёв, гнёзда, остановка
    final class SideView extends View {
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        Bitmap sil;
        float sc, ox, oy;
        SideView() { super(a); }

        private void layout() {
            float w = getWidth(), h = getHeight(), padX = 46 * dp, padY = 12 * dp;
            sc = (float) Math.min((w - padX - 12 * dp) / Math.max(1, x1 - x0), (h - 2 * padY) / Math.max(1, ztop));
            ox = (float) (padX + (w - padX - 12 * dp) / 2 - (x0 + x1) / 2 * sc); oy = h - padY;
        }

        float X(double x) { return (float) (ox + x * sc); }
        float Z(double z) { return (float) (oy - z * sc); }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) { sil = null; }

        @Override protected void onDraw(Canvas c) {
            layout();
            GradientDrawable bg = new HudFrame();
            bg.setColor(0xFF10131F); bg.setCornerRadius(14 * dp); bg.setBounds(0, 0, getWidth(), getHeight()); bg.draw(c);
            if (sil == null && getWidth() > 0) {
                sil = Bitmap.createBitmap(getWidth(), getHeight(), Bitmap.Config.ARGB_8888);
                Canvas sc2 = new Canvas(sil);
                Paint q = new Paint(Paint.ANTI_ALIAS_FLAG);
                q.setColor(0x33FFFFFF);
                Path path = new Path();
                for (int i = 0; i < t.length; i += 3) {
                    int ia = t[i] * 3, ib = t[i + 1] * 3, ic = t[i + 2] * 3;
                    path.moveTo(X(v[ia]), Z(v[ia + 2])); path.lineTo(X(v[ib]), Z(v[ib + 2])); path.lineTo(X(v[ic]), Z(v[ic + 2])); path.close();
                    if (i % 30000 == 29997) { sc2.drawPath(path, q); path.reset(); }
                }
                sc2.drawPath(path, q);
            }
            if (sil != null) c.drawBitmap(sil, 0, 0, null);
            // линии слоёв: каждая (если видно), каждая 10-я ярче с номером
            float step = (float) (L * sc);
            int every = step >= 4 * dp ? 1 : step * 5 >= 4 * dp ? 5 : 10;
            p.setTextSize(9.5f * dp);
            p.setTextAlign(Paint.Align.RIGHT);
            for (int i = 0; layerTop(i) <= ztop + 1e-6; i++) {
                boolean major = (i + 1) % 10 == 0;
                if (!major && i % every != 0) continue;
                float y = Z(layerTop(i));
                p.setStrokeWidth(major ? 1.2f * dp : 0.6f * dp);
                p.setColor(major ? 0x5500E5FF : 0x2200E5FF);
                c.drawLine(44 * dp, y, getWidth() - 8 * dp, y, p);
                if (major) { p.setColor(0xAA8FB8FF); c.drawText(String.valueOf(i + 1), 40 * dp, y + 3 * dp, p); }
            }
            int sec = prefs.getInt("insPauseSec", 180);
            for (int i = 0; i < list.size(); i++) {
                Insert q = list.get(i);
                double[] hs = q.halfSize();
                boolean bad = probs.get(q) != null;
                int col = bad ? BAD : i == cur ? MAG : 0xFFB0BEC5;
                p.setStyle(Paint.Style.FILL); p.setColor((col & 0x00FFFFFF) | 0x55000000);
                c.drawRect(X(q.x - hs[0]), Z(q.pocketTop()), X(q.x + hs[0]), Z(q.z), p);
                p.setStyle(Paint.Style.STROKE); p.setColor(col); p.setStrokeWidth(1.6f * dp);
                c.drawRect(X(q.x - hs[0]), Z(q.pocketTop()), X(q.x + hs[0]), Z(q.z), p);
                p.setStyle(Paint.Style.FILL);
            }
            if (!list.isEmpty()) {                                         // остановка выбранной
                Insert in = list.get(cur);
                int pl = pauseLayer(in);
                float y = Z(layerTop(pl - 2));
                p.setColor(MAG); p.setStrokeWidth(2 * dp);
                c.drawLine(44 * dp, y, getWidth() - 8 * dp, y, p);
                p.setTextAlign(Paint.Align.LEFT); p.setTextSize(11 * dp); p.setColor(Color.WHITE);
                c.drawText(String.format(Locale.ROOT, "⏸ пауза перед слоем %d · %s", pl, sec % 60 == 0 ? sec / 60 + " мин" : sec + " с"), 50 * dp, Math.max(14 * dp, y - 5 * dp), p);
            }
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (list.isEmpty()) return true;
            getParent().requestDisallowInterceptTouchEvent(true);
            Insert in = list.get(cur);
            double z = (oy - e.getY()) / sc - in.height() / 2;
            in.z = Math.max(L0, Math.min(Math.max(L0, ztop - in.height() - 1), snap(z)));
            if (e.getAction() == MotionEvent.ACTION_UP) refresh(); else { invalidate(); plan.invalidate(); zText.setText(String.format(Locale.ROOT, "низ гнезда %.2f мм (слой %d)", in.z, layerOf(in.z) + 1)); }
            return true;
        }
    }
}
