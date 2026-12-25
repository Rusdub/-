package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.DashPathEffect;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.File;
import java.util.Locale;

/**
 * «Стол и нарезка»: вид сверху на стол 256×256 с деталью — двигать пальцем, двумя пальцами менять размер и поворачивать;
 * просмотр нарезки по слоям в объёме. «Готово» пересчитывает файл (перенос, поворот, размер 70–130 %) и возвращает его.
 */
public class PlateActivity extends Activity {
    static final String EXTRA_FILE = "plateFile", EXTRA_NAME = "plateName";
    static final double MIN_S = 0.7, MAX_S = 1.3, BED = 256, MAX_H = 250, KRAI = 0.5;   // стол печатает 0,5–255,5

    private Theme T;
    private float dp;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private Gcode.Model model;
    private double dx, dy, rot, scale = 1;
    private PlateView plate;
    private LayersView layers;
    private TextView info, segPlate, segLayers, layerLbl;
    private SeekBar seek;
    private LinearLayout plateCtl, layerCtl;
    private File src;
    private String name;

    private int px(float v) { return Math.round(v * dp); }

    private GradientDrawable shape(int c, float r) { GradientDrawable g = new HudFrame(); g.setColor(c); g.setCornerRadius(px(r)); return g; }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private Button btn(String s, int color, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextSize(14); b.setTextColor(T.on(color));
        b.setBackground(shape(color, 14)); b.setStateListAnimator(null);
        b.setMinHeight(px(46)); b.setMinimumHeight(px(46)); b.setMinWidth(0); b.setMinimumWidth(0); b.setPadding(px(6), 0, px(6), 0);
        b.setOnClickListener(l);
        return b;
    }

    private LinearLayout row(View... vs) {
        LinearLayout r = new LinearLayout(this);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(i == 0 ? 0 : px(8), px(8), 0, 0);
            r.addView(vs[i], p);
        }
        return r;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        T = Theme.current(this);
        src = new File(getIntent().getStringExtra(EXTRA_FILE));
        name = getIntent().getStringExtra(EXTRA_NAME);
        getWindow().setStatusBarColor(T.bg);
        getWindow().setNavigationBarColor(T.bg2);
        if (T.light) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new HudFrame(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{T.bg, T.bg2}));
        root.setFitsSystemWindows(true);
        root.setPadding(px(14), px(8), px(14), px(14));

        TextView title = text("Стол и нарезка", 24, T.fg, true);
        title.setTypeface(T.head());
        root.addView(title);
        root.addView(text(name, 13, T.dim, false));

        LinearLayout seg = new LinearLayout(this);
        seg.setBackground(shape(T.seg, 14));
        seg.setPadding(px(4), px(4), px(4), px(4));
        segPlate = text("Стол", 14, T.fg, true);
        segLayers = text("Нарезка по слоям", 14, T.fg, true);
        for (TextView t : new TextView[]{segPlate, segLayers}) {
            t.setGravity(Gravity.CENTER);
            t.setPadding(0, px(10), 0, px(10));
            seg.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
        }
        segPlate.setOnClickListener(v -> mode(true));
        segLayers.setOnClickListener(v -> mode(false));
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.setMargins(0, px(10), 0, px(10));
        root.addView(seg, sp);

        android.widget.FrameLayout views = new android.widget.FrameLayout(this);
        plate = new PlateView(this);
        layers = new LayersView(this);
        views.addView(plate, new android.widget.FrameLayout.LayoutParams(-1, -1));
        views.addView(layers, new android.widget.FrameLayout.LayoutParams(-1, -1));
        root.addView(views, new LinearLayout.LayoutParams(-1, 0, 1));

        info = text("Читаю нарезку…", 14, T.fg, false);
        info.setPadding(0, px(10), 0, 0);
        root.addView(info);

        plateCtl = new LinearLayout(this);
        plateCtl.setOrientation(LinearLayout.VERTICAL);
        plateCtl.addView(row(btn("По центру", T.btn, v -> center()), btn("↻ 90°", T.btn, v -> { rot = (rot + 90) % 360; changed(); }),
                btn("Сброс", T.btn, v -> { dx = dy = rot = 0; scale = 1; changed(); })));
        plateCtl.addView(row(btn("− 5 %", T.btn, v -> { scale = Math.max(MIN_S, scale - 0.05); changed(); }),
                btn("100 %", T.btn, v -> { scale = 1; changed(); }), btn("+ 5 %", T.btn, v -> { scale = Math.min(MAX_S, scale + 0.05); changed(); })));
        root.addView(plateCtl);

        layerCtl = new LinearLayout(this);
        layerCtl.setOrientation(LinearLayout.VERTICAL);
        layerLbl = text("", 13.5f, T.dim, false);
        seek = new SeekBar(this);
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int v, boolean u) { layers.setLayer(v); layerText(); }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });
        layerCtl.addView(layerLbl);
        layerCtl.addView(seek);
        root.addView(layerCtl);

        Button done = btn("Готово — печатать так", T.accent, v -> apply());
        done.setMinHeight(px(54)); done.setMinimumHeight(px(54)); done.setTextSize(16);
        LinearLayout.LayoutParams dp2 = new LinearLayout.LayoutParams(-1, -2);
        dp2.setMargins(0, px(12), 0, 0);
        root.addView(done, dp2);
        setContentView(HoloView.under(this, root, 3));
        mode(true);

        new Thread(() -> {
            try {
                Gcode.Model m = Gcode.parse(src, Runtime.getRuntime().maxMemory() >= 384L << 20 ? 600_000 : 300_000);
                ui.post(() -> {
                    model = m;
                    plate.setModel(m);
                    layers.setModel(m);
                    seek.setMax(Math.max(0, m.layers.size() - 1));
                    seek.setProgress(m.layers.size() - 1);
                    changed();
                });
            } catch (Throwable e) { ui.post(() -> info.setText("Не удалось прочитать нарезку: " + e.getMessage())); }
        }).start();
    }

    private void mode(boolean plateMode) {
        plate.setVisibility(plateMode ? View.VISIBLE : View.GONE);
        layers.setVisibility(plateMode ? View.GONE : View.VISIBLE);
        plateCtl.setVisibility(plateMode ? View.VISIBLE : View.GONE);
        layerCtl.setVisibility(plateMode ? View.GONE : View.VISIBLE);
        segPlate.setBackground(plateMode ? shape(T.accent, 11) : null);
        segLayers.setBackground(plateMode ? null : shape(T.accent, 11));
        segPlate.setTextColor(plateMode ? T.on(T.accent) : T.dim);
        segLayers.setTextColor(plateMode ? T.dim : T.on(T.accent));
    }

    private void center() {
        if (model == null) return;
        dx = BED / 2 - model.cx();
        dy = BED / 2 - model.cy();
        changed();
    }

    boolean fits() {
        if (model == null) return false;
        return beda() == null;
    }

    /** Что мешает печатать так; null — всё хорошо. */
    private String beda() {
        double[] b = Gcode.transformedBox(model, dx, dy, rot, scale);
        if (model.zmax * scale > MAX_H) return "Деталь выше " + (int) MAX_H + " мм";
        if (b[0] < KRAI || b[1] < KRAI || b[2] > BED - KRAI || b[3] > BED - KRAI) return "Деталь выходит за стол";
        if (b[2] > 206 && b[1] < 14 && Gcode.hits(model, dx, dy, rot, scale, 206, 0, 256, 14)) return "Деталь задевает линию прочистки (правый передний угол)";
        return null;
    }

    void changed() {
        if (model == null) return;
        double[] b = Gcode.transformedBox(model, dx, dy, rot, scale);
        String bd = beda(), warn = bd == null ? "" : "\n⚠️ " + bd;
        info.setText(String.format(Locale.ROOT, "Размер %.0f×%.0f×%.0f мм · %.0f%% · поворот %.0f°\nЦентр X %.0f, Y %.0f мм%s",
                b[2] - b[0], b[3] - b[1], model.zmax * scale, scale * 100, rot, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, warn));
        info.setTextColor(bd == null ? T.fg : 0xFFE05252);
        plate.invalidate();
        layerText();
    }

    private void layerText() {
        if (model == null || model.z.isEmpty()) return;
        int k = Math.min(seek.getProgress(), model.z.size() - 1);
        layerLbl.setText(String.format(Locale.ROOT, "Слой %d из %d · высота %.2f мм", k + 1, model.z.size(), model.z.get(k) * scale));
    }

    private void apply() {
        if (model == null) return;
        String bd = beda();
        if (bd != null) { new AlertDialog.Builder(this).setMessage(bd + ". Подвиньте её или уменьшите.").setPositiveButton("Понятно", null).show(); return; }
        if (dx == 0 && dy == 0 && rot == 0 && scale == 1) {        // ничего не меняли — печатать тот же файл
            setResult(RESULT_OK, new Intent().putExtra(EXTRA_FILE, src.getPath()).putExtra(EXTRA_NAME, name)); finish(); return;
        }
        final AlertDialog wait = new AlertDialog.Builder(this).setMessage("Пересчитываю нарезку…").setCancelable(false).show();
        new Thread(() -> {
            try {
                File out = new File(getCacheDir(), "plate_" + System.currentTimeMillis() + ".gcode");
                Gcode.transform(src, out, model.cx(), model.cy(), dx, dy, rot, scale);
                String nm = name.replaceAll("(\\.gcode)?(\\.3mf)?$", "") + (scale != 1 ? String.format(Locale.ROOT, "_%d", Math.round(scale * 100)) : "") + "_stol.gcode";
                ui.post(() -> {
                    wait.dismiss();
                    setResult(RESULT_OK, new Intent().putExtra(EXTRA_FILE, out.getPath()).putExtra(EXTRA_NAME, nm));
                    finish();
                });
            } catch (Throwable e) { ui.post(() -> { wait.dismiss(); info.setText("Ошибка: " + e.getMessage()); }); }
        }).start();
    }

    // ------------------------------------------------------------------ вид сверху на стол
    class PlateView extends View {
        private final Paint pBed = new Paint(Paint.ANTI_ALIAS_FLAG), pGrid = new Paint(), pPurge = new Paint(Paint.ANTI_ALIAS_FLAG),
                pBox = new Paint(Paint.ANTI_ALIAS_FLAG), pTxt = new Paint(Paint.ANTI_ALIAS_FLAG), pBmp = new Paint(Paint.FILTER_BITMAP_FLAG);
        private Bitmap shape;
        private double bmpK;                                     // пикселей картинки детали на мм
        private float k, ox, oy;                                 // экранных пикселей на мм, левый верхний угол стола
        private float lastX, lastY, lastDist, lastAng;
        private boolean two;

        PlateView(Context c) {
            super(c);
            pBed.setColor(T.light ? 0xFFDCDFE4 : 0xFF2B2E33);
            pGrid.setColor(T.light ? 0xFFC9CDD4 : 0xFF3A3E45); pGrid.setStrokeWidth(1);
            pPurge.setColor(0x66E0A030); pPurge.setStyle(Paint.Style.FILL);
            pBox.setStyle(Paint.Style.STROKE); pBox.setStrokeWidth(2 * dp); pBox.setPathEffect(new DashPathEffect(new float[]{8 * dp, 6 * dp}, 0));
            pTxt.setColor(T.dim); pTxt.setTextSize(11 * dp);
        }

        void setModel(Gcode.Model m) {
            double w = m.x1 - m.x0, h = m.y1 - m.y0;
            bmpK = Math.min(6, 1400 / Math.max(w, h));
            Bitmap b = Bitmap.createBitmap(Math.max(1, (int) (w * bmpK) + 4), Math.max(1, (int) (h * bmpK) + 4), Bitmap.Config.ARGB_8888);
            Canvas c = new Canvas(b);
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            p.setStrokeWidth((float) Math.max(1, 0.45 * bmpK));
            int n = m.layers.size(), step = Math.max(1, n / 120);
            for (int i = 0; i < n; i += step) {
                float t = (float) i / Math.max(1, n - 1);
                p.setColor(mix(T.accent2, T.accent, t) & 0x55FFFFFF | 0x55000000);
                float[] s = m.layers.get(i).clone();
                for (int j = 0; j < s.length; j += 2) { s[j] = (float) ((s[j] - m.x0) * bmpK + 2); s[j + 1] = (float) ((m.y1 - s[j + 1]) * bmpK + 2); }
                c.drawLines(s, p);
            }
            shape = b;
            invalidate();
        }

        private int mix(int a, int b, float t) {
            int r = (int) (((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t), g = (int) (((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t),
                    bl = (int) ((a & 255) * (1 - t) + (b & 255) * t);
            return 0xFF000000 | r << 16 | g << 8 | bl;
        }

        @Override protected void onDraw(Canvas c) {
            float size = Math.min(getWidth(), getHeight()) - 4 * dp;
            k = (float) (size / BED);
            ox = (getWidth() - size) / 2; oy = (getHeight() - size) / 2;
            c.drawRoundRect(new RectF(ox, oy, ox + size, oy + size), 10 * dp, 10 * dp, pBed);
            for (int i = 1; i < 8; i++) {
                float v = (float) (i * 32 * k);
                c.drawLine(ox + v, oy, ox + v, oy + size, pGrid);
                c.drawLine(ox, oy + v, ox + size, oy + v, pGrid);
            }
            c.drawRect(sx(206), sy(14), sx(256), sy(0), pPurge);
            c.drawText("перед стола", ox + size / 2 - 30 * dp, oy + size - 6 * dp, pTxt);
            if (model == null || shape == null) return;
            Matrix mt = new Matrix();
            float s = (float) (k / bmpK * scale);
            mt.postTranslate((float) (-(model.cx() - model.x0) * bmpK - 2), (float) (-(model.y1 - model.cy()) * bmpK - 2));
            mt.postScale(s, s);
            mt.postRotate((float) -rot);
            mt.postTranslate(sx(model.cx() + dx), sy(model.cy() + dy));
            c.drawBitmap(shape, mt, pBmp);
            double[] b = Gcode.transformedBox(model, dx, dy, rot, scale);
            pBox.setColor(fits() ? T.accent : 0xFFE05252);
            c.drawRect(sx(b[0]), sy(b[3]), sx(b[2]), sy(b[1]), pBox);
        }

        private float sx(double x) { return (float) (ox + x * k); }

        private float sy(double y) { return (float) (oy + (BED - y) * k); }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (model == null) return true;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    lastX = e.getX(); lastY = e.getY(); two = false;
                    getParent().requestDisallowInterceptTouchEvent(true);
                    return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (e.getPointerCount() == 2) { two = true; lastDist = dist(e); lastAng = ang(e); }
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (two && e.getPointerCount() >= 2) {
                        float d = dist(e), a = ang(e);
                        scale = Math.max(MIN_S, Math.min(MAX_S, scale * d / Math.max(1, lastDist)));
                        rot = (rot - Math.toDegrees(a - lastAng) + 360) % 360;
                        lastDist = d; lastAng = a;
                    } else if (!two) {
                        dx += (e.getX() - lastX) / k;
                        dy -= (e.getY() - lastY) / k;
                        lastX = e.getX(); lastY = e.getY();
                    }
                    changed();
                    return true;
                case MotionEvent.ACTION_POINTER_UP:
                    return true;
                case MotionEvent.ACTION_UP:
                    double r15 = Math.round(rot / 15) * 15.0;              // поворот прилипает к 15°
                    if (Math.abs(rot - r15) < 4) rot = r15 % 360;
                    scale = Math.round(scale * 100) / 100.0;
                    changed();
                    return true;
                default:
                    return true;
            }
        }

        private float dist(MotionEvent e) { return (float) Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1)); }

        private float ang(MotionEvent e) { return (float) Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0)); }
    }

    // ------------------------------------------------------------------ нарезка по слоям (объёмный вид)
    class LayersView extends View {
        private float[][] proj;                                  // слои в экранной проекции (до масштаба)
        private int layer;
        private float yaw = (float) Math.toRadians(35), lastX;
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), top = new Paint(Paint.ANTI_ALIAS_FLAG), bed = new Paint(Paint.ANTI_ALIAS_FLAG);
        private float minX, maxX, minY, maxY;

        LayersView(Context c) {
            super(c);
            setLayerType(LAYER_TYPE_HARDWARE, null);                  // фон движется — линии заново не рисуются
            top.setColor(T.accent); top.setStrokeWidth(2.2f * dp);
            bed.setColor(T.light ? 0xFFDCDFE4 : 0xFF2B2E33);
        }

        void setModel(Gcode.Model m) { project(m); layer = m.layers.size() - 1; invalidate(); }

        void setLayer(int k) { layer = k; invalidate(); }

        private void project(Gcode.Model m) {
            double cx = m.cx(), cy = m.cy(), cs = Math.cos(yaw), sn = Math.sin(yaw), el = Math.toRadians(30);
            double ce = Math.cos(el), se = Math.sin(el);
            proj = new float[m.layers.size()][];
            minX = minY = Float.MAX_VALUE; maxX = maxY = -Float.MAX_VALUE;
            for (int i = 0; i < m.layers.size(); i++) {
                float[] s = m.layers.get(i), o = new float[s.length];
                double z = m.z.get(i);
                for (int j = 0; j < s.length; j += 2) {
                    double x = s[j] - cx, y = s[j + 1] - cy;
                    double rx = x * cs - y * sn, ry = x * sn + y * cs;
                    o[j] = (float) rx;
                    o[j + 1] = (float) (-z * ce - ry * se);
                    minX = Math.min(minX, o[j]); maxX = Math.max(maxX, o[j]); minY = Math.min(minY, o[j + 1]); maxY = Math.max(maxY, o[j + 1]);
                }
                proj[i] = o;
            }
        }

        @Override protected void onDraw(Canvas c) {
            if (proj == null || model == null) return;
            float w = getWidth(), h = getHeight();
            float k = Math.min((w - 30 * dp) / (maxX - minX), (h - 30 * dp) / (maxY - minY));
            float ox = w / 2 - (minX + maxX) / 2 * k, oy = h / 2 - (minY + maxY) / 2 * k;
            c.save();
            c.translate(ox, oy);
            c.scale(k, k);
            p.setStrokeWidth(Math.max(0.6f, 0.45f * k) / k * 1.0f);
            int n = Math.min(layer, proj.length - 1);
            int step = Math.max(1, (int) Math.ceil(Math.max(n / 220.0, model.segments / 200000.0)));   // на кадр не больше ~200 тыс. линий
            for (int i = 0; i <= n; i += step) {
                float t = (float) i / Math.max(1, proj.length - 1);
                p.setColor(blend(T.accent2, T.accent, t));
                c.drawLines(proj[i], p);
            }
            top.setStrokeWidth(2.2f * dp / k);
            c.drawLines(proj[n], top);
            c.restore();
        }

        private int blend(int a, int b, float t) {
            int r = (int) (((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t), g = (int) (((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t),
                    bl = (int) ((a & 255) * (1 - t) + (b & 255) * t);
            return 0xB0000000 | r << 16 | g << 8 | bl;
        }

        @Override public boolean onTouchEvent(MotionEvent e) {                // пальцем — вращать вид
            if (model == null) return true;
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) { lastX = e.getX(); getParent().requestDisallowInterceptTouchEvent(true); }
            else if (e.getActionMasked() == MotionEvent.ACTION_MOVE) {
                yaw += (e.getX() - lastX) / getWidth() * 3.2f;
                lastX = e.getX();
                project(model);
                invalidate();
            }
            return true;
        }
    }
}
