package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.MediaController;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.VideoView;

import java.io.File;
import java.util.Arrays;
import java.util.Locale;

/** «🎬 Видео»: все записи камеры из своей папки приложения — смотреть, удалить, собрать снова несобранные. */
public class VideosActivity extends Activity {
    private LinearLayout list;
    private final Handler ui = new Handler(Looper.getMainLooper());

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); Theme.current(this);
        ScrollView sv = new ScrollView(this);
        sv.setBackground(new HudSky(this));
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(px(16), px(20), px(16), px(24));
        TextView h = new TextView(this);
        h.setText("🎬 Записи камеры");
        h.setTextColor(0xFF7CFF4F); h.setTextSize(22);
        root.addView(h);
        TextView where = new TextView(this);
        where.setText("Папка: " + Timelapse.recDir(this).getPath() + "\nКопия каждого видео — в Галерее → Movies/PechatC5.");
        where.setTextColor(0xFF8FA3B8); where.setTextSize(12);
        where.setPadding(0, px(4), 0, px(12));
        root.addView(where);
        list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        root.addView(list);
        sv.addView(root);
        setContentView(sv);
    }

    @Override protected void onResume() { super.onResume(); fill(); }

    private void fill() {
        list.removeAllViews();
        File[] fs = Timelapse.recDir(this).listFiles();
        if (fs == null) fs = new File[0];
        Arrays.sort(fs, (a, c) -> Long.compare(c.lastModified(), a.lastModified()));
        int shown = 0;
        for (File f : fs) {
            if (f.isDirectory() && new File(f, "pts.txt").exists()) { list.addView(failedRow(f)); shown++; }
            else if (f.getName().endsWith(".mp4")) { list.addView(videoRow(f)); shown++; }
        }
        if (shown == 0) {
            TextView t = new TextView(this);
            t.setText("Записей пока нет. Нажмите «● Запись» или «💾 буфер» на экране камеры — видео появится здесь.");
            t.setTextColor(0xFFCFE8FF); t.setTextSize(15);
            list.addView(t);
        }
    }

    private LinearLayout card() {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setPadding(px(14), px(12), px(14), px(12));
        GradientDrawable g = new GradientDrawable();
        g.setColor(0xFF141E2E); g.setCornerRadius(px(12)); g.setStroke(px(1), 0x553DDC84);
        c.setBackground(g);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = px(10);
        c.setLayoutParams(lp);
        return c;
    }

    private TextView chip(String s, int color) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextColor(Color.WHITE); t.setTextSize(14); t.setGravity(Gravity.CENTER);
        t.setPadding(px(10), px(9), px(10), px(9));
        GradientDrawable g = new GradientDrawable();
        g.setColor(color); g.setCornerRadius(px(10));
        t.setBackground(g);
        return t;
    }

    private LinearLayout row(TextView... b) {
        LinearLayout r = new LinearLayout(this);
        r.setPadding(0, px(8), 0, 0);
        for (TextView t : b) {
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
            lp.rightMargin = px(6);
            r.addView(t, lp);
        }
        return r;
    }

    private android.view.View videoRow(File f) {
        LinearLayout c = card();
        TextView name = new TextView(this);
        name.setText(f.getName().replace(".mp4", ""));
        name.setTextColor(0xFFEAF2FF); name.setTextSize(15);
        c.addView(name);
        TextView info = new TextView(this);
        info.setText(String.format(Locale.ROOT, "%.1f МБ · %s", f.length() / 1048576.0, dur(f)));
        info.setTextColor(0xFF8FA3B8); info.setTextSize(12.5f);
        c.addView(info);
        TextView play = chip("▶ Смотреть", 0xFF1F7A45), del = chip("🗑 Удалить", 0xFF5A2330);
        play.setOnClickListener(v -> play(f));
        del.setOnClickListener(v -> new AlertDialog.Builder(this).setTitle("Удалить запись?").setMessage(f.getName() + "\n\nКопия в Галерее останется.")
                .setPositiveButton("Удалить", (d, w) -> { f.delete(); fill(); }).setNegativeButton("Нет", null).show());
        c.addView(row(play, del));
        return c;
    }

    private android.view.View failedRow(File d) {
        LinearLayout c = card();
        File[] fr = d.listFiles((x, n) -> n.endsWith(".jpg"));
        TextView name = new TextView(this);
        name.setText("⚠ Не собрано: " + d.getName().replace("_кадры ", ""));
        name.setTextColor(0xFFFFC857); name.setTextSize(15);
        c.addView(name);
        TextView info = new TextView(this);
        info.setText((fr == null ? 0 : fr.length) + " кадров сохранено — видео можно собрать снова");
        info.setTextColor(0xFF8FA3B8); info.setTextSize(12.5f);
        c.addView(info);
        TextView again = chip("🔁 Собрать снова", 0xFF1F5F7A), del = chip("🗑 Удалить", 0xFF5A2330);
        again.setOnClickListener(v -> {
            Toast.makeText(this, "Собираю видео…", Toast.LENGTH_SHORT).show();
            final android.content.Context app = getApplicationContext();
            new Thread(() -> {
                String m;
                try { m = Timelapse.retry(app, d) != null ? "Видео собрано" : "Мало кадров"; }
                catch (Throwable e) { m = "Не собралось: " + e.getMessage(); }
                final String mm = m;
                ui.post(() -> { Toast.makeText(app, mm, Toast.LENGTH_LONG).show(); if (!isFinishing()) fill(); });
            }).start();
        });
        del.setOnClickListener(v -> new AlertDialog.Builder(this).setTitle("Удалить кадры?")
                .setPositiveButton("Удалить", (dd, w) -> { File[] all = d.listFiles(); if (all != null) for (File x : all) x.delete(); d.delete(); fill(); })
                .setNegativeButton("Нет", null).show());
        c.addView(row(again, del));
        return c;
    }

    private static String dur(File f) {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(f.getPath());
            long ms = Long.parseLong(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));
            return String.format(Locale.ROOT, "%d:%02d", ms / 60000, ms / 1000 % 60);
        } catch (Throwable e) { return "—"; }
        finally { try { r.release(); } catch (Throwable ignored) { } }
    }

    private void play(File f) {
        FrameLayout box = new FrameLayout(this);
        box.setBackgroundColor(Color.BLACK);
        VideoView vv = new VideoView(this);
        box.addView(vv, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        AlertDialog dlg = new AlertDialog.Builder(this, android.R.style.Theme_Black_NoTitleBar_Fullscreen).setView(box).create();
        MediaController mc = new MediaController(this);
        mc.setAnchorView(vv);
        vv.setMediaController(mc);
        vv.setVideoPath(f.getPath());
        vv.setOnPreparedListener(mp -> { mp.setLooping(true); vv.start(); });
        vv.setOnErrorListener((mp, w, e) -> { Toast.makeText(this, "Видео не открывается", Toast.LENGTH_SHORT).show(); dlg.dismiss(); return true; });
        dlg.show();
        if (dlg.getWindow() != null) dlg.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
    }

    private int px(float dp) { return Math.round(dp * getResources().getDisplayMetrics().density); }
}
