package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.text.InputType;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.Locale;

/**
 * «Копилка»: пластик очистки в обычной многоцветной печати копится в детали большой вещи (дом, абажур…).
 * Этап 1: человек выбирает форму, размер детали и цель; приложение даёт прогноз — сколько деталей даст печать и сколько осталось.
 */
public final class Kopilka {
    static final String[] SHAPES = {"Куб", "Кирпичик (плоский)", "Шестигранник"};
    static final double DENS = 1.24;                    // г/см³ (PLA/PETG ~1,24–1,27)

    static SharedPreferences p(Context c) { return c.getSharedPreferences("printer", Context.MODE_PRIVATE); }
    static int shape(Context c) { return p(c).getInt("kopShape", 1); }
    static double size(Context c) { return p(c).getFloat("kopSize", 20f); }
    static String goalName(Context c) { return p(c).getString("kopGoalName", "Дом"); }
    static int goal(Context c) { return p(c).getInt("kopGoal", 400); }
    static int done(Context c) { return p(c).getInt("kopDone", 0); }

    /** Объём одной детали, см³ (деталь сплошная — очистка заполняет её целиком). */
    static double volume(int shape, double s) {
        switch (shape) {
            case 0: return s * s * s / 1000;
            case 2: { double a = s / 2, h = s * 0.5; return 3 * Math.sqrt(3) / 2 * a * a * h / 1000; }
            default: return s * s * (s * 0.3) / 1000;
        }
    }
    static double grams(Context c) { return volume(shape(c), size(c)) * DENS; }

    static String summary(Context c) {
        return String.format(Locale.ROOT, "%s %d/%d", goalName(c), done(c), goal(c));
    }

    /** Прогноз для итога нарезки: towerBy — граммы очистки по головкам 1..4. */
    static String forecast(Context c, double[] towerBy) {
        double g = grams(c);
        int n = 0; StringBuilder by = new StringBuilder();
        for (int e = 0; e < 4; e++) {
            int k = (int) Math.floor(towerBy[e] / g);
            if (k > 0) { n += k; by.append(by.length() > 0 ? ", " : "").append("головка ").append(e + 1).append(": ").append(k); }
        }
        int left = Math.max(0, goal(c) - done(c));
        double tot = 0; for (double v : towerBy) tot += v;
        String head = String.format(Locale.ROOT, "♻ Копилка — %s, деталь %s %.0f мм (%.1f г)\n", goalName(c), SHAPES[shape(c)].toLowerCase(Locale.ROOT), size(c), g);
        if (n == 0) return head + String.format(Locale.ROOT, "Из очистки (%.1f г) не хватит даже на одну деталь — уменьшите размер детали.", tot);
        String s = head + String.format(Locale.ROOT, "Из очистки этой печати выйдет ~%d шт. (%s)\n%s: %d из %d → после печати %d · осталось %d",
                n, by, goalName(c), done(c), goal(c), Math.min(goal(c), done(c) + n), Math.max(0, left - n));
        if (left > n) s += String.format(Locale.ROOT, "\nПримерно ещё %d таких печатей", (int) Math.ceil((left - n) / (double) n));
        else s += "\n🎉 Этой печатью цель будет набрана!";
        return s;
    }

    /** Экран настройки: форма, размер, цель, сколько уже набрано. */
    static void settings(Activity a) {
        LinearLayout l = new LinearLayout(a);
        l.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (20 * a.getResources().getDisplayMetrics().density);
        l.setPadding(pad, pad / 2, pad, 0);
        final int[] sh = {shape(a)};
        TextView info = new TextView(a);
        LinearLayout row = new LinearLayout(a);
        Button[] bs = new Button[SHAPES.length];
        EditText sz = num(a, l, "Размер детали, мм (сторона)", String.format(Locale.ROOT, "%.0f", size(a)), true);
        EditText gn = new EditText(a); gn.setHint("Что строим (дом, абажур…)"); gn.setText(goalName(a));
        EditText gc = num(a, null, "Сколько деталей нужно всего", String.valueOf(goal(a)), false);
        EditText dn = num(a, null, "Сколько уже готово", String.valueOf(done(a)), false);
        Runnable upd = () -> {
            double s; try { s = Double.parseDouble(sz.getText().toString().replace(',', '.')); } catch (Exception e) { s = size(a); }
            int g; try { g = Integer.parseInt(gc.getText().toString()); } catch (Exception e) { g = goal(a); }
            double one = volume(sh[0], s) * DENS;
            info.setText(String.format(Locale.ROOT, "Одна деталь: %.1f см³ ≈ %.1f г\nНа всю цель (%d шт.): ≈ %.0f г пластика из очистки", volume(sh[0], s), one, g, one * g));
            for (int i = 0; i < bs.length; i++) bs[i].setAlpha(i == sh[0] ? 1f : 0.45f);
        };
        for (int i = 0; i < SHAPES.length; i++) {
            final int k = i;
            bs[i] = new Button(a); bs[i].setText(SHAPES[i]); bs[i].setAllCaps(false);
            bs[i].setOnClickListener(v -> { sh[0] = k; upd.run(); });
            row.addView(bs[i], new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        }
        l.addView(row, 0);
        l.addView(gn); l.addView(gc); l.addView(dn); l.addView(info);
        TextView note = new TextView(a);
        note.setText("Прогноз показывается в итоге нарезки обычной многоцветной печати. Детали пока печатаются башней очистки — печать самих деталей вместо башни будет следующим шагом.");
        note.setAlpha(0.7f); l.addView(note);
        android.text.TextWatcher w = new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st, int c, int af) { }
            public void onTextChanged(CharSequence s, int st, int b, int c) { upd.run(); }
            public void afterTextChanged(android.text.Editable e) { }
        };
        sz.addTextChangedListener(w); gc.addTextChangedListener(w);
        upd.run();
        new AlertDialog.Builder(a).setTitle("♻ Копилка").setView(new android.widget.ScrollView(a) {{ addView(l); }})
                .setPositiveButton("Сохранить", (d, x) -> {
                    SharedPreferences.Editor e = p(a).edit().putInt("kopShape", sh[0]);
                    try { e.putFloat("kopSize", (float) Math.max(5, Math.min(80, Double.parseDouble(sz.getText().toString().replace(',', '.'))))); } catch (Exception ignored) { }
                    String n = gn.getText().toString().trim(); if (!n.isEmpty()) e.putString("kopGoalName", n);
                    try { e.putInt("kopGoal", Math.max(1, Integer.parseInt(gc.getText().toString()))); } catch (Exception ignored) { }
                    try { e.putInt("kopDone", Math.max(0, Integer.parseInt(dn.getText().toString()))); } catch (Exception ignored) { }
                    e.apply();
                })
                .setNegativeButton("Отмена", null).show();
    }

    private static EditText num(Activity a, LinearLayout l, String hint, String val, boolean dec) {
        EditText t = new EditText(a); t.setHint(hint); t.setText(val);
        t.setInputType(InputType.TYPE_CLASS_NUMBER | (dec ? InputType.TYPE_NUMBER_FLAG_DECIMAL : 0));
        if (l != null) l.addView(t);
        return t;
    }
}
