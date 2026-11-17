package app.c5print;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Нарезка на телефоне: модели STL/3MF на столе 256×256 (двигать пальцем, двумя пальцами — размер и поворот),
 * копии, раскладка, головка (цвет) для каждой детали, настройки печати — и движок CuraEngine прямо в телефоне.
 * Готовый .gcode возвращается на главный экран, там обычное окно «Печатать».
 */
public class SliceActivity extends Activity {
    static final String EXTRA_FILE = "sliceFile", EXTRA_NAME = "sliceName", EXTRA_MATS = "sliceMats", EXTRA_COLORS = "sliceColors";
    static final String RES_FILE = "slicedFile", RES_NAME = "slicedName", RES_RESUME = "slicedResume";
    static final String EXTRA_RESUME_Z = "resumeZ", EXTRA_NO_TOWER = "resumeNoTower", EXTRA_RESUME_LAYER = "resumeLayer";
    static final double BED = 256, MAX_H = 250;
    private static final int ADD = 1, PAINT = 2;
    private double resumeZ = -1;                       // «супер-старт»: продолжить с этой высоты; детали не двигаются
    private int resumeLayer;
    private Item paintItem;

    boolean locked() { return resumeZ >= 0; }

    static final String[] LAYERS = {"0.12", "0.16", "0.2", "0.28"};
    static final String[] LAYER_NAMES = {"0.12 детально", "0.16 тонко", "0.2 обычно", "0.28 быстро"};
    static final int[] INFILL = {0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100};
    static final String[] PATTERNS = {"grid", "gyroid", "lines", "triangles", "cubic", "zigzag"};
    static final String[] PATTERN_NAMES = {"сетка", "гироид", "линии", "треугольники", "кубы", "зигзаг"};
    static final String[] SUPPORTS = {"none", "tree", "normal"}, SUPPORT_NAMES = {"нет", "деревом", "обычные"};
    static final String[] ADHESIONS = {"skirt", "brim", "none"}, ADHESION_NAMES = {"юбка", "кайма", "ничего"};
    static final String[] MATS = {"PETG", "PLA", "ABS", "ASA", "TPU"};

    /** Деталь на столе: одна или несколько частей (из 3MF), двигаются вместе, у каждой части своя головка. */
    static final class Item {
        String name;
        List<MeshIO.Mesh> parts = new ArrayList<>();
        ColorPlan plan;                              // цвета детали и их головки
        double[] pre = MeshIO.ident();               // повороты «на бок»
        double x = BED / 2, y = BED / 2, rot, scale = 1;
        float[][] hull;                              // контур каждой части сверху, мм от центра детали (до масштаба)
        double cx, cy, zmin, w, d, h;                // габариты после pre, до масштаба
        float[] pv;                                  // упрощённая сетка для показа: от центра детали, низ z = 0, до масштаба
        int[] pt;                                    // треугольники упрощённой сетки
        float[] pn;                                  // сглаженные нормали вершин (плавные тени)
        byte[] pp;                                   // цветовая группа каждого треугольника
        float sx0, sy0, sx1, sy1;                    // где деталь на экране (для нажатия)
        Cavity cav;                                  // объём для вычитания (горшок), null — нет
        byte[] photo;                                // фото, по которому красили (для ИИ-агента)
        Cavity.Shape cavShow;                        // полость для показа (в осях детали с масштабом)
        boolean[] hide;                              // треугольники показа над полостью (крышка) — не рисовать
        String cavKey = "";                          // для чего посчитан показ полости
        boolean cavBusy;

        Item copy() {
            Item c = new Item();
            c.name = name; c.parts = parts; c.plan = plan.copy(); c.pre = pre.clone();
            c.x = x; c.y = y; c.rot = rot; c.scale = scale; c.hull = hull; c.cx = cx; c.cy = cy; c.zmin = zmin; c.w = w; c.d = d; c.h = h;
            c.pv = pv; c.pt = pt; c.pp = pp; c.pn = pn;
            c.cav = cav == null ? null : cav.copy();
            c.photo = photo;
            return c;
        }

        /** Матрица части на столе: сдвиг · поворот · масштаб · к центру · pre. */
        double[] matrix() { return MeshIO.mul(placeMatrix(), localMatrix()); }

        /** В осях детали: к центру, низ на 0, с масштабом (без поворота и сдвига по столу). */
        double[] localMatrix() {
            double[] center = {1, 0, 0, -cx, 0, 1, 0, -cy, 0, 0, 1, -zmin};
            double[] sc = {scale, 0, 0, 0, 0, scale, 0, 0, 0, 0, scale, 0};
            return MeshIO.mul(sc, MeshIO.mul(center, pre));
        }

        double[] placeMatrix() {
            double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
            return new double[]{c, -s, 0, x, s, c, 0, y, 0, 0, 1, 0};
        }

        String cavKeyNow() {
            return cav == null ? "" : cav.mode + "/" + cav.wall + "/" + cav.bottom + "/" + cav.drain + "/" + cav.diam + "/" + cav.depth + "/" + scale + "/" + pv.length + "/" + pre[2] + pre[6];
        }

        /** Полость для показа — по упрощённой сетке (быстро); режется всегда по полной. */
        void cavPreview() {
            String key = cavKeyNow();
            if (cav == null) { cavShow = null; hide = null; cavKey = key; return; }
            MeshIO.Mesh m = new MeshIO.Mesh();
            m.v = new float[pv.length];
            for (int i = 0; i < pv.length; i++) m.v[i] = (float) (pv[i] * scale);
            m.t = pt;
            List<MeshIO.Mesh> one = new ArrayList<>();
            one.add(m);
            Cavity.Shape sh = cav.build(one);
            boolean[] hd = new boolean[pt.length / 3];
            if (sh.z != null) for (int j = 0; j < pt.length; j += 3) {
                double x = 0, y = 0, z = 0;
                for (int q = 0; q < 3; q++) { x += m.v[pt[j + q] * 3]; y += m.v[pt[j + q] * 3 + 1]; z += m.v[pt[j + q] * 3 + 2]; }
                hd[j / 3] = sh.inside(x / 3, y / 3, z / 3);
            }
            cavShow = sh; hide = hd; cavKey = key;
        }

        /** Габарит сверху на столе: minX, minY, maxX, maxY. */
        double[] box() {
            double c = Math.cos(Math.toRadians(rot)), s = Math.sin(Math.toRadians(rot));
            double[] b = {1e9, 1e9, -1e9, -1e9};
            for (float[] hl : hull) for (int i = 0; i < hl.length; i += 2) {
                double px = hl[i] * scale, py = hl[i + 1] * scale;
                double X = x + px * c - py * s, Y = y + px * s + py * c;
                b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y);
            }
            return b;
        }

        /** Пересчитать контур и габариты после поворота «на бок» (тяжёлая часть — в фоне). */
        void measure() {
            double[] mn = {1e18, 1e18, 1e18}, mx = {-1e18, -1e18, -1e18};
            List<float[]> pts = new ArrayList<>();
            for (MeshIO.Mesh m : parts) {
                float[] v = m.v;
                int n = v.length / 3, step = Math.max(1, n / 60000);
                float[] p = new float[(n / step + 1) * 2];
                int k = 0;
                for (int i = 0; i < n; i++) {
                    double X = pre[0] * v[i * 3] + pre[1] * v[i * 3 + 1] + pre[2] * v[i * 3 + 2] + pre[3];
                    double Y = pre[4] * v[i * 3] + pre[5] * v[i * 3 + 1] + pre[6] * v[i * 3 + 2] + pre[7];
                    double Z = pre[8] * v[i * 3] + pre[9] * v[i * 3 + 1] + pre[10] * v[i * 3 + 2] + pre[11];
                    mn[0] = Math.min(mn[0], X); mn[1] = Math.min(mn[1], Y); mn[2] = Math.min(mn[2], Z);
                    mx[0] = Math.max(mx[0], X); mx[1] = Math.max(mx[1], Y); mx[2] = Math.max(mx[2], Z);
                    if (i % step == 0 && k + 2 <= p.length) { p[k++] = (float) X; p[k++] = (float) Y; }
                }
                pts.add(Arrays.copyOf(p, k));
            }
            cx = (mn[0] + mx[0]) / 2; cy = (mn[1] + mx[1]) / 2; zmin = mn[2];
            w = mx[0] - mn[0]; d = mx[1] - mn[1]; h = mx[2] - mn[2];
            hull = new float[pts.size()][];
            for (int i = 0; i < pts.size(); i++) hull[i] = convexHull(pts.get(i), (float) cx, (float) cy);
            // упрощённая сетка для экрана (~24 тыс. треугольников на деталь)
            long total = 0;
            for (MeshIO.Mesh m : parts) total += m.tris();
            FloatList_ fv = new FloatList_();
            List<int[]> tl = new ArrayList<>();
            List<Integer> partOf = new ArrayList<>();
            int ntri = 0;
            for (int pi = 0; pi < parts.size(); pi++) {
                MeshIO.Mesh m = parts.get(pi);
                float[] v = m.v;
                float[] lv = new float[v.length];
                for (int i = 0; i < v.length / 3; i++) {
                    double X = v[i * 3], Y = v[i * 3 + 1], Z = v[i * 3 + 2];
                    lv[i * 3] = (float) (pre[0] * X + pre[1] * Y + pre[2] * Z + pre[3] - cx);
                    lv[i * 3 + 1] = (float) (pre[4] * X + pre[5] * Y + pre[6] * Z + pre[7] - cy);
                    lv[i * 3 + 2] = (float) (pre[8] * X + pre[9] * Y + pre[10] * Z + pre[11] - zmin);
                }
                int target = (int) Math.max(400, 60000L * m.tris() / Math.max(1, total));
                Object[] r = simplify(lv, m.t, target);
                float[] sv = (float[]) r[0];
                int[] st = (int[]) r[1];
                int base = fv.n / 3;
                fv.add(sv);
                int[] shifted = new int[st.length];
                for (int i = 0; i < st.length; i++) shifted[i] = st[i] + base;
                tl.add(shifted);
                int[] keep = (int[]) r[2];
                int[] tg = plan.triGroup[pi];
                for (int i = 0; i < st.length / 3; i++) partOf.add(tg == null ? plan.partGroup[pi] : tg[keep == null ? i : keep[i]]);
                ntri += st.length / 3;
            }
            pv = Arrays.copyOf(fv.a, fv.n);
            pt = new int[ntri * 3];
            int o = 0;
            for (int[] a : tl) { System.arraycopy(a, 0, pt, o, a.length); o += a.length; }
            pp = new byte[ntri];
            for (int i = 0; i < ntri; i++) pp[i] = (byte) (int) partOf.get(i);
            pn = new float[pv.length];
            for (int j = 0; j < pt.length; j += 3) {
                int a = pt[j] * 3, b = pt[j + 1] * 3, c = pt[j + 2] * 3;
                float ux = pv[b] - pv[a], uy = pv[b + 1] - pv[a + 1], uz = pv[b + 2] - pv[a + 2], wx = pv[c] - pv[a], wy = pv[c + 1] - pv[a + 1], wz = pv[c + 2] - pv[a + 2];
                float nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
                for (int q : new int[]{a, b, c}) { pn[q] += nx; pn[q + 1] += ny; pn[q + 2] += nz; }
            }
            for (int i = 0; i < pn.length; i += 3) {
                float l = (float) Math.sqrt(pn[i] * pn[i] + pn[i + 1] * pn[i + 1] + pn[i + 2] * pn[i + 2]);
                if (l > 0) { pn[i] /= l; pn[i + 1] /= l; pn[i + 2] /= l; }
            }
        }
    }

    static final class FloatList_ {
        float[] a = new float[3 * 4096];
        int n;
        void add(float[] b) { if (n + b.length > a.length) a = Arrays.copyOf(a, Math.max(a.length * 2, n + b.length)); System.arraycopy(b, 0, a, n, b.length); n += b.length; }
    }

    /** Упрощение сетки слиянием вершин по ячейкам (только для показа; режется всегда полная модель). */
    static Object[] simplify(float[] v, int[] t, int target) {
        if (t.length / 3 <= target) return new Object[]{v, t, null};
        float[] mn = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, mx = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        int nv = v.length / 3;
        for (int i = 0; i < nv; i++) for (int k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], v[i * 3 + k]); mx[k] = Math.max(mx[k], v[i * 3 + k]); }
        double ext = Math.max(1e-3, Math.max(mx[0] - mn[0], Math.max(mx[1] - mn[1], mx[2] - mn[2])));
        double N = Math.sqrt(target / 6.0) * 1.6;
        Object[] best = null;
        for (int attempt = 0; attempt < 5; attempt++) {
            double cell = ext / N;
            int G = (int) Math.ceil(N) + 2;
            java.util.HashMap<Long, Integer> map = new java.util.HashMap<>(nv / 4);
            int[] cl = new int[nv];
            float[] sum = new float[Math.min(nv, 1 << 20) * 3 + 3];
            int[] cnt = new int[sum.length / 3];
            int nc = 0;
            for (int i = 0; i < nv; i++) {
                long ix = (long) ((v[i * 3] - mn[0]) / cell), iy = (long) ((v[i * 3 + 1] - mn[1]) / cell), iz = (long) ((v[i * 3 + 2] - mn[2]) / cell);
                long key = ix + iy * G + iz * (long) G * G;
                Integer c = map.get(key);
                if (c == null) {
                    c = nc++;
                    map.put(key, c);
                    if (c >= cnt.length) { sum = Arrays.copyOf(sum, sum.length * 2); cnt = Arrays.copyOf(cnt, cnt.length * 2); }
                }
                cl[i] = c;
                sum[c * 3] += v[i * 3]; sum[c * 3 + 1] += v[i * 3 + 1]; sum[c * 3 + 2] += v[i * 3 + 2]; cnt[c]++;
            }
            int[] out = new int[t.length], keep = new int[t.length / 3];
            int k = 0;
            for (int i = 0; i < t.length; i += 3) {
                int a = cl[t[i]], b = cl[t[i + 1]], c = cl[t[i + 2]];
                if (a == b || b == c || a == c) continue;
                keep[k / 3] = i / 3;
                out[k++] = a; out[k++] = b; out[k++] = c;
            }
            float[] nvv = new float[nc * 3];
            for (int c = 0; c < nc; c++) { nvv[c * 3] = sum[c * 3] / cnt[c]; nvv[c * 3 + 1] = sum[c * 3 + 1] / cnt[c]; nvv[c * 3 + 2] = sum[c * 3 + 2] / cnt[c]; }
            best = new Object[]{nvv, Arrays.copyOf(out, k), Arrays.copyOf(keep, k / 3)};
            if (k / 3 <= target * 1.4) break;
            N *= 0.75;
        }
        return best;
    }


    /** Части для движка: детали на столе, цвета → сопла (доп. цвета — оболочками), полости горшков. */
    static List<SliceJob.Part> partsFor(List<Item> items) {
        List<SliceJob.Part> parts = new ArrayList<>();
        for (Item it : items) {
            double[] m = it.matrix();
            List<MeshIO.Mesh> placed = new ArrayList<>();
            for (MeshIO.Mesh pm : it.parts) placed.add(pm.transformed(m));
            parts.addAll(it.plan.sliceParts(placed));
            if (it.cav != null) {                                    // полость горшка — по полной сетке, в осях детали
                List<MeshIO.Mesh> local = new ArrayList<>();
                for (MeshIO.Mesh pm : it.parts) local.add(pm.transformed(it.localMatrix()));
                Cavity.Shape sh = it.cav.build(local);
                int body = it.plan.groups.get(it.plan.partGroup[0]).ext;
                for (MeshIO.Mesh hm : sh.meshes) { SliceJob.Part hp = new SliceJob.Part(hm.transformed(it.placeMatrix()), body); hp.hole = true; parts.add(hp); }
            }
        }
        return parts;
    }

    /** Выпуклая оболочка (монотонная цепь), точки сдвигаются к центру. */
    static float[] convexHull(float[] p, float ox, float oy) {
        int n = p.length / 2;
        if (n < 3) return new float[0];
        Integer[] idx = new Integer[n];
        for (int i = 0; i < n; i++) idx[i] = i;
        Arrays.sort(idx, (a, b) -> p[a * 2] != p[b * 2] ? Float.compare(p[a * 2], p[b * 2]) : Float.compare(p[a * 2 + 1], p[b * 2 + 1]));
        int[] h = new int[2 * n];
        int k = 0;
        for (int t = 0; t < 2; t++) {
            int start = k;
            for (int j = 0; j < n; j++) {
                int i = idx[t == 0 ? j : n - 1 - j];
                while (k >= start + 2 && cross(p, h[k - 2], h[k - 1], i) <= 0) k--;
                h[k++] = i;
            }
            k--;
        }
        float[] r = new float[k * 2];
        for (int i = 0; i < k; i++) { r[i * 2] = p[h[i] * 2] - ox; r[i * 2 + 1] = p[h[i] * 2 + 1] - oy; }
        return r;
    }

    private static double cross(float[] p, int o, int a, int b) {
        return (double) (p[a * 2] - p[o * 2]) * (p[b * 2 + 1] - p[o * 2 + 1]) - (double) (p[a * 2 + 1] - p[o * 2 + 1]) * (p[b * 2] - p[o * 2]);
    }

    private Theme T;
    private float dp;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private SharedPreferences prefs;
    private final List<Item> items = new ArrayList<>();
    private Item sel;
    private BedView bed;
    private TextView info, settingsLine;
    private LinearLayout selPanel, addRow;
    private TextView title;
    private final SliceJob.Options opt = new SliceJob.Options();
    private final String[] slotColor = {"#3E7CB1", "#E0E0E0", "#C0392B", "#2E2E2E"};
    private final boolean[] slotHas = new boolean[4];
    private JSONObject pack;
    private int fileNo;

    private int px(float v) { return Math.round(v * dp); }

    private GradientDrawable shape(int c, float r) { GradientDrawable g = new GradientDrawable(); g.setColor(c); g.setCornerRadius(px(r)); return g; }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(sp); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private Button btn(String s, int color, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(s); b.setAllCaps(false); b.setTextSize(13.5f); b.setTextColor(T.on(color));
        b.setBackground(shape(color, 14)); b.setStateListAnimator(null);
        b.setMinHeight(px(44)); b.setMinimumHeight(px(44)); b.setMinWidth(0); b.setMinimumWidth(0); b.setPadding(px(4), 0, px(4), 0);
        b.setOnClickListener(l);
        return b;
    }

    private LinearLayout row(View... vs) {
        LinearLayout r = new LinearLayout(this);
        for (int i = 0; i < vs.length; i++) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(i == 0 ? 0 : px(6), px(6), 0, 0);
            r.addView(vs[i], p);
        }
        return r;
    }

    static int color(String s, int def) {
        try { return Color.parseColor(s.length() == 9 ? "#" + s.substring(1, 7) : s); } catch (Exception e) { return def; }
    }

    static String matOf(String slotMaterial) {
        String m = slotMaterial == null ? "" : slotMaterial.toUpperCase(Locale.ROOT).trim();
        for (String k : MATS) if (m.startsWith(k)) return k;
        return null;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        T = Theme.current(this);
        prefs = getSharedPreferences("printer", Context.MODE_PRIVATE);
        loadOptions();
        String[] mats = getIntent().getStringArrayExtra(EXTRA_MATS), cols = getIntent().getStringArrayExtra(EXTRA_COLORS);
        for (int i = 0; i < 4; i++) {
            if (mats != null && i < mats.length && matOf(mats[i]) != null) { opt.mats[i] = matOf(mats[i]); slotHas[i] = true; }
            if (cols != null && i < cols.length && cols[i] != null && !cols[i].isEmpty()) slotColor[i] = cols[i].length() == 9 ? cols[i].substring(0, 7) : cols[i];
            opt.colors[i] = slotColor[i];
        }

        getWindow().setStatusBarColor(T.bg);
        getWindow().setNavigationBarColor(T.bg2);
        if (T.light) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{T.bg, T.bg2}));
        root.setFitsSystemWindows(true);
        root.setPadding(px(14), px(8), px(14), px(12));

        title = text("Нарезка", 24, T.fg, true);
        title.setTypeface(T.head());
        root.addView(title);
        info = text("Добавьте модель STL или 3MF", 13, T.dim, false);
        info.setMaxLines(2);
        root.addView(info);

        bed = new BedView(this);
        android.widget.FrameLayout bedBox = new android.widget.FrameLayout(this);
        bedBox.addView(bed, new android.widget.FrameLayout.LayoutParams(-1, -1));
        LinearLayout vt = new LinearLayout(this);                 // переключатель вида в углу
        vt.setBackground(shape(T.seg, 12));
        vt.setPadding(px(3), px(3), px(3), px(3));
        TextView v3 = text("Объём", 12.5f, T.fg, true), vTop = text("Сверху", 12.5f, T.fg, true);
        for (TextView t : new TextView[]{v3, vTop}) { t.setPadding(px(10), px(5), px(10), px(5)); vt.addView(t); }
        Runnable paintView = () -> {
            v3.setBackground(bed.top ? null : shape(T.accent, 10)); v3.setTextColor(bed.top ? T.dim : T.on(T.accent));
            vTop.setBackground(bed.top ? shape(T.accent, 10) : null); vTop.setTextColor(bed.top ? T.on(T.accent) : T.dim);
        };
        v3.setOnClickListener(x -> { bed.setTop(false); paintView.run(); });
        vTop.setOnClickListener(x -> { bed.setTop(true); paintView.run(); });
        paintView.run();
        bedBox.addView(vt, new android.widget.FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END));
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, 0, 1);
        bp.setMargins(0, px(8), 0, 0);
        root.addView(bedBox, bp);

        selPanel = new LinearLayout(this);
        selPanel.setOrientation(LinearLayout.VERTICAL);
        root.addView(selPanel);

        addRow = row(btn("＋ Модель", T.btn, v -> addModel()), btn("Разложить", T.btn, v -> arrange(true)));
        root.addView(addRow);
        root.addView(row(btn("⚙ Настройки", T.btn, v -> settings())));
        settingsLine = text("", 12.5f, T.dim, false);
        settingsLine.setPadding(0, px(8), 0, 0);
        settingsLine.setOnClickListener(v -> settings());
        root.addView(settingsLine);
        Button go = btn("✂ Нарезать", T.accent, v -> slice());
        go.setMinHeight(px(52)); go.setMinimumHeight(px(52)); go.setTextSize(16);
        LinearLayout.LayoutParams gp = new LinearLayout.LayoutParams(-1, -2);
        gp.setMargins(0, px(8), 0, 0);
        root.addView(go, gp);
        setContentView(root);
        renderSel();
        renderSettings();

        work.execute(() -> {                                   // пакет профилей (~0,3 МБ) — один раз
            try (InputStream in = getAssets().open("slicer/pack.json")) {
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                JSONObject p = new JSONObject(new String(bo.toByteArray(), StandardCharsets.UTF_8));
                ui.post(() -> pack = p);
            } catch (Throwable e) { ui.post(() -> toast("Нет профилей нарезки: " + e.getMessage())); }
        });
        resumeZ = getIntent().getDoubleExtra(EXTRA_RESUME_Z, -1);
        resumeLayer = getIntent().getIntExtra(EXTRA_RESUME_LAYER, 0);
        if (locked()) {
            opt.noTower = getIntent().getBooleanExtra(EXTRA_NO_TOWER, false);
            title.setText("Продолжение");
            info.setText("Читаю сохранённый стол…");
            addRow.setVisibility(View.GONE);
            work.execute(() -> {
                try {
                    List<Item> got = Scene.load(new File(getFilesDir(), "scene"), opt);
                    ui.post(() -> {
                        items.addAll(got);
                        sel = items.isEmpty() ? null : items.get(0);
                        info.setText(String.format(Locale.ROOT, "Продолжение со слоя %d (%.2f мм). Детали стоят там же, где печатались — их не сдвинуть. "
                                + "Можно перекрасить и поменять настройки.", resumeLayer, resumeZ));
                        renderSettings();
                        changed();
                    });
                } catch (Throwable e) { ui.post(() -> info.setText("Сохранённый стол не читается: " + e.getMessage())); }
            });
            return;
        }
        String f = getIntent().getStringExtra(EXTRA_FILE);
        if (f != null) {                                       // копия: файл главного экрана может замениться
            File src = new File(f), dst = new File(inDir(), "in" + (fileNo++));
            work.execute(() -> {
                try { copy(new java.io.FileInputStream(src), dst); } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); return; }
                ui.post(() -> load(dst, getIntent().getStringExtra(EXTRA_NAME)));
            });
        }
    }

    @Override protected void onDestroy() { super.onDestroy(); work.shutdownNow(); }

    private File inDir() { File d = new File(getCacheDir(), "slice_in"); d.mkdirs(); return d; }

    private static void copy(InputStream in, File dst) throws java.io.IOException {
        try (InputStream i = in; OutputStream os = new FileOutputStream(dst)) {
            if (i == null) throw new java.io.IOException("файл не открывается");
            byte[] b = new byte[65536];
            int n;
            while ((n = i.read(b)) > 0) os.write(b, 0, n);
        }
    }

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    // ------------------------------------------------------------------ модели
    private void addModel() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, ADD);
    }

    @Override
    protected void onActivityResult(int rq, int rc, Intent data) {
        super.onActivityResult(rq, rc, data);
        if (rq == PAINT && rc == RESULT_OK && data != null && data.getData() != null && paintItem != null) { paintFrom(paintItem, data.getData()); return; }
        if (rq != ADD || rc != RESULT_OK || data == null || data.getData() == null) return;
        Uri u = data.getData();
        String name = "модель";
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && c.getString(0) != null) name = c.getString(0);
        } catch (Exception ignored) { }
        final String nm = name;
        File dst = new File(inDir(), "in" + (fileNo++));
        info.setText("Читаю «" + nm + "»…");
        work.execute(() -> {
            try { copy(getContentResolver().openInputStream(u), dst); } catch (Throwable e) { ui.post(() -> toast("Не удалось прочитать файл: " + e.getMessage())); return; }
            ui.post(() -> load(dst, nm));
        });
    }

    private void load(File f, String name) {
        String nm = name == null ? "модель" : name;
        info.setText("Читаю «" + nm + "»…");
        work.execute(() -> {
            try {
                List<MeshIO.Mesh> ms = MeshIO.read(f, nm);
                if (ms.isEmpty()) throw new java.io.IOException("в файле нет моделей");
                List<Item> got = new ArrayList<>();
                int g = -1;
                Item cur = null;
                for (MeshIO.Mesh m : ms) {                         // части одной детали 3MF — вместе
                    if (cur == null || m.group != g) {
                        cur = new Item();
                        cur.name = m.name.contains(" · ") ? m.name.substring(0, m.name.indexOf(" · ")) : m.name;
                        got.add(cur);
                        g = m.group;
                    }
                    cur.parts.add(m);
                }
                int[] rr = {0};
                for (Item it : got) {
                    it.plan = ColorPlan.build(it.parts);
                    it.measure();
                    rr[0] += it.parts.size();
                }
                boolean is3mf = nm.toLowerCase(Locale.ROOT).endsWith(".3mf");
                String fileBase = nm.replaceAll("(?i)\\.(stl|3mf)$", "");
                for (int gi = 0; gi < got.size(); gi++) {
                    Item it = got.get(gi);
                    boolean junk = it.name == null || it.name.isEmpty() || it.name.matches("(?i).*[0-9a-f]{8}-[0-9a-f]{4}.*") || it.name.length() > 40;
                    if (got.size() == 1 || junk) it.name = got.size() == 1 ? fileBase : fileBase + " " + (gi + 1);
                }
                ui.post(() -> {
                    boolean keepPos = is3mf;                    // в проекте 3MF детали уже расставлены
                    for (Item it : got) {
                        if (keepPos) {
                            double[] m0 = null;
                            for (MeshIO.Mesh m : it.parts) { float[] bb = m.bounds(); m0 = m0 == null ? new double[]{bb[0], bb[1], bb[3], bb[4]}
                                    : new double[]{Math.min(m0[0], bb[0]), Math.min(m0[1], bb[1]), Math.max(m0[2], bb[3]), Math.max(m0[3], bb[4])}; }
                            it.x = (m0[0] + m0[2]) / 2; it.y = (m0[1] + m0[3]) / 2;
                        }
                        items.add(it);
                        if (!keepPos || !fits(it)) place(it);
                        if (it.w > BED * 1.5 || it.d > BED * 1.5) { it.scale = Math.min(1, (BED - 20) / Math.max(it.w, it.d)); place(it); }
                    }
                    sel = got.get(got.size() - 1);
                    autoNozzles();
                    info.setText("«" + nm + "»: деталей " + got.size() + (rr[0] > got.size() ? ", частей " + rr[0] : "") + ". Двигайте пальцем, двумя — размер и поворот.");
                    changed();
                });
            } catch (Throwable e) {
                ui.post(() -> { info.setText("Не получилось: " + e.getMessage()); toast("Это не модель STL/3MF: " + e.getMessage()); });
            }
        });
    }

    /** Одинаковые цвета разных деталей — в одно сопло; больше пластика — меньший номер сопла (не больше 4 сопел). */
    private void autoNozzles() {
        List<ColorPlan.Group> all = new ArrayList<>();
        for (Item it : items) all.addAll(it.plan.groups);
        List<int[]> keys = new ArrayList<>();                 // {цвет, индекс первой группы}
        List<Double> amt = new ArrayList<>();
        int[] keyOf = new int[all.size()];
        for (int i = 0; i < all.size(); i++) {
            ColorPlan.Group g = all.get(i);
            int found = -1;
            if (g.rgb != 0) for (int k = 0; k < keys.size(); k++) if (keys.get(k)[0] == g.rgb) found = k;
            if (found < 0) { keys.add(new int[]{g.rgb, i}); amt.add(0.0); found = keys.size() - 1; }
            keyOf[i] = found;
            amt.set(found, amt.get(found) + g.amount * Math.pow(itemOf(g).scale, 3));
        }
        Integer[] ord = new Integer[keys.size()];
        for (int i = 0; i < ord.length; i++) ord[i] = i;
        Arrays.sort(ord, (a, b) -> Double.compare(amt.get(b), amt.get(a)));
        int[] nozzle = new int[keys.size()];
        for (int r = 0; r < ord.length; r++) {
            int k = ord[r];
            if (r < 4) { nozzle[k] = r; continue; }
            int best = 0; double bd = 1e18;                    // пятый цвет и дальше — в сопло с самым похожим цветом
            for (int q = 0; q < 4; q++) {
                int c1 = keys.get(k)[0], c2 = keys.get(ord[q])[0];
                double d = ColorPlan.dist(ColorPlan.rgb(c1), ColorPlan.rgb(c2));
                if (d < bd) { bd = d; best = q; }
            }
            nozzle[k] = best;
        }
        for (int i = 0; i < all.size(); i++) all.get(i).ext = nozzle[keyOf[i]];
    }

    private Item itemOf(ColorPlan.Group g) {
        for (Item it : items) if (it.plan.groups.contains(g)) return it;
        return items.get(0);
    }

    private int firstSlot() {
        for (int i = 0; i < 4; i++) if (slotHas[i]) return i;
        return 0;
    }

    boolean fits(Item it) {
        double[] b = it.box();
        boolean purge = b[2] > 206 && b[1] < 14;               // линия прочистки сопла в правом переднем углу
        return b[0] >= 2 && b[1] >= 2 && b[2] <= BED - 2 && b[3] <= BED - 2 && it.h * it.scale <= MAX_H && !purge;
    }

    private boolean overlaps(double[] a, double[] b, double gap) {
        return a[0] < b[2] + gap && b[0] < a[2] + gap && a[1] < b[3] + gap && b[1] < a[3] + gap;
    }

    /** Найти свободное место для детали (по сетке, от центра наружу). */
    private void place(Item it) {
        double best = 1e18, bx = BED / 2, by = BED / 2;
        for (double y = 10; y <= BED - 10; y += 4) for (double x = 10; x <= BED - 10; x += 4) {
            it.x = x; it.y = y;
            if (!fits(it)) continue;
            double[] a = it.box();
            boolean free = true;
            for (Item o : items) if (o != it && overlaps(a, o.box(), 5)) { free = false; break; }
            if (!free) continue;
            double dd = Math.hypot(x - BED / 2, y - BED / 2);
            if (dd < best) { best = dd; bx = x; by = y; }
        }
        it.x = bx; it.y = by;
    }

    /** Раскладка «полками» по габаритам сверху, всё вместе — по центру стола. Не влезает — пробует повернуть детали. */
    private void arrange(boolean tell) {
        if (items.isEmpty()) { if (tell) toast("На столе нет деталей"); return; }
        if (items.size() == 1) {
            Item it = items.get(0);
            double[] b = it.box();
            it.x += BED / 2 - (b[0] + b[2]) / 2; it.y += BED / 2 - (b[1] + b[3]) / 2;
            if (tell) toast(fits(it) ? "Одна деталь — поставил в центр стола" : "Деталь больше стола — уменьшите её");
            changed();
            return;
        }
        boolean ok = shelves();
        if (!ok) {                                             // длинной стороной вдоль X и ещё раз
            for (Item it : items) { double[] b = it.box(); if (b[3] - b[1] > b[2] - b[0]) it.rot = (it.rot + 90) % 360; }
            ok = shelves();
        }
        if (tell) toast(ok ? "Разложил деталей: " + items.size() : "Всё на один стол не помещается — уменьшите или уберите детали");
        changed();
    }

    private boolean shelves() {
        List<Item> l = new ArrayList<>(items);
        l.sort((a, b) -> Double.compare(b.box()[3] - b.box()[1], a.box()[3] - a.box()[1]));
        double gap = 6, x = 4, y = 18, rowH = 0, maxX = 0;
        boolean ok = true;
        double[][] at = new double[l.size()][];
        for (int i = 0; i < l.size(); i++) {
            double[] b = l.get(i).box();
            double w = b[2] - b[0], d = b[3] - b[1];
            if (x + w > BED - 4 && x > 4) { x = 4; y += rowH + gap; rowH = 0; }
            if (y + d > BED - 4 || w > BED - 8) ok = false;
            at[i] = new double[]{x + w / 2, y + d / 2};
            x += w + gap; rowH = Math.max(rowH, d); maxX = Math.max(maxX, x - gap);
        }
        double maxY = y + rowH;
        double sx = (BED - maxX - 4) / 2, sy = Math.max(0, (BED - maxY - 4) / 2 - 7);
        for (int i = 0; i < l.size(); i++) {
            Item it = l.get(i);
            double[] b = it.box();
            double ox = it.x - (b[0] + b[2]) / 2, oy = it.y - (b[1] + b[3]) / 2;   // центр вращения ≠ центр габарита
            it.x = at[i][0] + sx + ox; it.y = at[i][1] + sy + oy;
        }
        return ok;
    }

    void changed() {
        bed.invalidate();
        renderSel();
    }

    private void renderSel() {
        selPanel.removeAllViews();
        if (sel == null || !items.contains(sel)) {
            sel = null;
            if (!items.isEmpty()) selPanel.addView(text("Нажмите на деталь, чтобы выбрать её", 13, T.dim, false));
            return;
        }
        Item it = sel;
        String size = String.format(Locale.ROOT, "%.0f × %.0f × %.0f мм · %.0f %%", it.w * it.scale, it.d * it.scale, it.h * it.scale, it.scale * 100);
        TextView t = text(it.name + "  ·  " + size + (fits(it) ? "" : "  · ⚠ не на столе"), 13.5f, fits(it) ? T.fg : T.danger, true);
        t.setPadding(0, px(6), 0, 0);
        t.setMaxLines(2);
        t.setOnClickListener(v -> sizeDialog(it));
        selPanel.addView(t);
        TextView hd = text(it.plan.groups.size() > 1 ? "Цвета модели → сопла (больше пластика — сопло 1):" : "Сопло:", 12.5f, T.dim, false);
        hd.setPadding(0, px(4), 0, 0);
        selPanel.addView(hd);
        for (int gi = 0; gi < it.plan.groups.size(); gi++) {
            ColorPlan.Group grp = it.plan.groups.get(gi);
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            View dot = new View(this);                           // цвет из модели (или пластика сопла, если в файле цвета нет)
            GradientDrawable dg = shape(grp.rgb != 0 ? grp.rgb : color(slotColor[grp.ext], Color.GRAY), 12);
            dg.setStroke(Math.max(1, px(1)), T.fg);
            dot.setBackground(dg);
            LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(px(24), px(24));
            dl.setMargins(0, px(4), px(6), 0);
            r.addView(dot, dl);
            TextView lbl = text(String.format(Locale.ROOT, "%.0f %%", grp.amount / Math.max(1e-9, it.plan.total) * 100), 12.5f, T.fg, false);
            r.addView(lbl, new LinearLayout.LayoutParams(px(40), -2));
            r.addView(text("→", 15, T.dim, true), new LinearLayout.LayoutParams(px(18), -2));
            for (int e = 0; e < 4; e++) {
                final int ex = e;
                boolean on = grp.ext == e;
                TextView c = text((on ? "✓ " : "") + (e + 1), 14, on ? T.on(T.accent) : T.fg, true);
                c.setGravity(Gravity.CENTER);
                c.setPadding(px(4), px(7), px(4), px(7));
                c.setCompoundDrawablePadding(px(5));
                GradientDrawable sw = shape(color(slotColor[e], Color.GRAY), 6);   // цвет пластика в сопле
                sw.setSize(px(12), px(12));
                sw.setStroke(1, 0xFF888888);
                c.setCompoundDrawablesRelativeWithIntrinsicBounds(sw, null, null, null);
                c.setBackground(shape(on ? T.accent : T.seg, 10));
                c.setOnClickListener(v -> { grp.ext = ex; changed(); });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
                lp.setMargins(px(4), px(4), 0, 0);
                r.addView(c, lp);
            }
            selPanel.addView(r);
        }
        selPanel.addView(row(btn("🎨 Покрасить по фото", T.accent2, v -> {
            paintItem = it;
            Intent pi = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            pi.addCategory(Intent.CATEGORY_OPENABLE);
            pi.setType("image/*");
            startActivityForResult(pi, PAINT);
        }), btn("Цвета авто", T.btn, v -> { autoNozzles(); changed(); toast("Сопла назначены: больше пластика — сопло 1"); })));
        if (locked()) return;                                    // продолжение печати: место и размер не меняются
        LinearLayout sr = row(btn("−10%", T.btn, v -> scaleBy(it, -0.10)), btn("−1%", T.btn, v -> scaleBy(it, -0.01)),
                btn("100%", T.btn, v -> { it.scale = 1; keepOn(it); }), btn("+1%", T.btn, v -> scaleBy(it, 0.01)), btn("+10%", T.btn, v -> scaleBy(it, 0.10)));
        selPanel.addView(sr);
        selPanel.addView(row(btn("↻ 90°", T.btn, v -> { it.rot = (it.rot + 90) % 360; keepOn(it); }),
                btn("⤵ На бок", T.btn, v -> layDown(it)),
                btn("📏 Размер, мм", T.btn, v -> sizeDialog(it))));
        selPanel.addView(row(btn(it.cav == null ? "🪴 Горшок" : "🪴 Полость ✓", it.cav == null ? T.btn : T.accent2, v -> potDialog(it))));
        selPanel.addView(row(btn("Копия", T.btn, v -> { Item c = it.copy(); items.add(c); place(c); sel = c; if (!fits(c)) toast("Копия не влезает — разложите или уменьшите"); changed(); }),
                btn("По центру", T.btn, v -> { it.x = BED / 2; it.y = BED / 2; changed(); }),
                btn("Удалить", T.danger, v -> { items.remove(it); sel = null; changed(); })));
    }

    private void scaleBy(Item it, double d) {
        it.scale = Math.max(0.05, Math.min(50, Math.round((it.scale + d) * 100) / 100.0));
        keepOn(it);
    }

    private void keepOn(Item it) {
        if (!fits(it)) {
            double[] b = it.box();
            if (b[0] < 2) it.x += 2 - b[0];
            if (b[2] > BED - 2) it.x -= b[2] - (BED - 2);
            if (b[1] < 2) it.y += 2 - b[1];
            if (b[3] > BED - 2) it.y -= b[3] - (BED - 2);
        }
        changed();
    }

    /** Повернуть на 90° вокруг оси X (следующее нажатие — следующая грань). */
    /** «Покрасить по фото»: проекция картинки на модель с той стороны, откуда смотрим, цвета → сопла. */
    private void paintFrom(Item it, Uri u) {
        String[] labels = {"2 цвета", "3 цвета", "4 цвета"};
        final int[] n = {2};
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(4), px(20), 0);
        l.addView(head("Сколько цветов (= сколько сопел)"));
        l.addView(chips(labels, 2, i -> n[0] = i + 2));
        TextView hint = text("Рисунок ложится с той стороны, откуда вы сейчас смотрите на модель (сзади — такой же). "
                + "Фото лучше на светлом однотонном фоне. Тёмные тени на фото станут отдельным цветом — тогда выберите на один цвет меньше.", 12.5f, 0xFF5F6368, false);
        hint.setPadding(0, px(8), 0, 0);
        l.addView(hint);
        new AlertDialog.Builder(this).setTitle("🎨 Покрасить по фото").setView(l)
                .setPositiveButton("Покрасить", (d, w) -> {
                    info.setText("Крашу…");
                    final double az = bed.top ? 0 : bed.az;
                    work.execute(() -> {
                        try {
                            android.graphics.BitmapFactory.Options bo = new android.graphics.BitmapFactory.Options();
                            bo.inJustDecodeBounds = true;
                            try (InputStream in = getContentResolver().openInputStream(u)) { android.graphics.BitmapFactory.decodeStream(in, null, bo); }
                            int smp = 1;
                            while (Math.max(bo.outWidth, bo.outHeight) / smp > 900) smp *= 2;
                            bo = new android.graphics.BitmapFactory.Options();
                            bo.inSampleSize = smp;
                            android.graphics.Bitmap bm;
                            try (InputStream in = getContentResolver().openInputStream(u)) { bm = android.graphics.BitmapFactory.decodeStream(in, null, bo); }
                            if (bm == null) throw new java.io.IOException("картинка не открывается");
                            int bw = 400, bh = Math.max(1, bm.getHeight() * 400 / bm.getWidth());
                            java.io.ByteArrayOutputStream pj = new java.io.ByteArrayOutputStream();
                            android.graphics.Bitmap.createScaledBitmap(bm, Math.min(800, bm.getWidth()), Math.max(1, bm.getHeight() * Math.min(800, bm.getWidth()) / bm.getWidth()), true)
                                    .compress(android.graphics.Bitmap.CompressFormat.JPEG, 85, pj);
                            it.photo = pj.toByteArray();
                            android.graphics.Bitmap sm = android.graphics.Bitmap.createScaledBitmap(bm, bw, bh, true);
                            int[] px = new int[bw * bh];
                            sm.getPixels(px, 0, bw, 0, 0, bw, bh);
                            List<MeshIO.Mesh> world = new ArrayList<>();
                            double[] m = it.matrix();
                            for (MeshIO.Mesh pm : it.parts) world.add(pm.transformed(m));
                            Painter.Result pr = Painter.paint(world, az, px, bw, bh, n[0]);
                            for (int i = 0; i < it.parts.size(); i++) { it.parts.get(i).tc = world.get(i).tc; it.parts.get(i).color = 0; }
                            ColorPlan np = ColorPlan.build(it.parts);          // новый показ считаем отдельно — экран рисует старый
                            Item tmp = it.copy();
                            tmp.plan = np;
                            tmp.measure();
                            StringBuilder sb = new StringBuilder();
                            for (int c : pr.palette) sb.append(String.format(Locale.ROOT, " #%06X", c & 0xFFFFFF));
                            ui.post(() -> {
                                for (Item o : items) if (o.parts == it.parts) {
                                    o.plan = o == it ? np : np.copy();
                                    o.pv = tmp.pv; o.pt = tmp.pt; o.pp = tmp.pp; o.pn = tmp.pn; o.hull = tmp.hull; o.cavKey = "";
                                }
                                autoNozzles(); info.setText(it.name + ": покрашено по фото —" + sb + ". Больше всего пластика — сопло 1."); changed(); });
                        } catch (Throwable e) { ui.post(() -> { info.setText("Не получилось покрасить: " + e.getMessage()); }); }
                    });
                })
                .setNegativeButton("Отмена", null).show();
    }

    /** Объём для вычитания: полость горшка по форме детали (ровная стенка) или цилиндр; дренаж в дне. */
    private void potDialog(Item it) {
        Cavity c = it.cav != null ? it.cav.copy() : new Cavity();
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(4), px(20), 0);
        l.addView(head("Форма полости"));
        LinearLayout cylBox = new LinearLayout(this);
        cylBox.setOrientation(LinearLayout.VERTICAL);
        LinearLayout shapeBox = new LinearLayout(this);
        shapeBox.setOrientation(LinearLayout.VERTICAL);
        l.addView(chips(new String[]{"по форме (ровные стенки)", "цилиндр"}, c.mode, i -> {
            c.mode = i;
            cylBox.setVisibility(i == Cavity.CYLINDER ? View.VISIBLE : View.GONE);
            shapeBox.setVisibility(i == Cavity.SHAPE ? View.VISIBLE : View.GONE);
        }));
        EditText wall = num(shapeBox, "Толщина стенки, мм", c.wall);
        EditText diam = num(cylBox, "Диаметр отверстия, мм", c.diam);
        EditText depth = num(cylBox, "Глубина, мм", Math.min(c.depth, it.h * it.scale - c.bottom));
        l.addView(shapeBox);
        l.addView(cylBox);
        cylBox.setVisibility(c.mode == Cavity.CYLINDER ? View.VISIBLE : View.GONE);
        shapeBox.setVisibility(c.mode == Cavity.SHAPE ? View.VISIBLE : View.GONE);
        EditText bottom = num(l, "Толщина дна, мм", c.bottom);
        EditText drain = num(l, "Дренаж в дне, Ø мм (0 — без)", c.drain);
        TextView hint = text("Полость открыта сверху. Стенка 2,5–4 мм — крепкий горшок; для цветной модели не тоньше 2 мм.", 12.5f, 0xFF5F6368, false);
        hint.setPadding(0, px(8), 0, 0);
        l.addView(hint);
        AlertDialog.Builder bd = new AlertDialog.Builder(this).setTitle("🪴 Горшок — объём для вычитания").setView(l)
                .setPositiveButton("Применить", (d, w) -> {
                    try {
                        c.wall = Math.max(1.2, val(wall)); c.bottom = Math.max(0.8, val(bottom)); c.drain = Math.max(0, val(drain));
                        c.diam = Math.max(2, val(diam)); c.depth = Math.max(1, val(depth));
                    } catch (Exception e) { toast("Введите числа"); return; }
                    it.cav = c;
                    info.setText(it.name + ": полость считается…");
                    work.execute(() -> {
                        it.cavPreview();
                        boolean empty = it.cavShow == null || it.cavShow.z == null || it.cavShow.z.length == 0;
                        ui.post(() -> {
                            if (empty) { it.cav = null; toast("Полость не помещается: горловина уже стенки — уменьшите стенку или выберите «цилиндр»"); }
                            else info.setText(String.format(Locale.ROOT, "%s: горшок, полость глубиной %.0f мм", it.name, it.cavShow.top - 1 - it.cavShow.z[0]));
                            changed();
                        });
                    });
                })
                .setNegativeButton("Отмена", null);
        if (it.cav != null) bd.setNeutralButton("Убрать полость", (d, w) -> { it.cav = null; changed(); });
        bd.show();
    }

    private EditText num(LinearLayout parent, String label, double v) {
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.addView(text(label, 15, 0xFF3C4043, false), new LinearLayout.LayoutParams(0, -2, 1));
        EditText e = new EditText(this);
        e.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        e.setTextSize(18);
        e.setSelectAllOnFocus(true);
        e.setText(String.format(Locale.ROOT, v == Math.rint(v) ? "%.0f" : "%.1f", v));
        r.addView(e, new LinearLayout.LayoutParams(px(90), -2));
        parent.addView(r);
        return e;
    }

    private static double val(EditText e) { return Double.parseDouble(e.getText().toString().trim().replace(',', '.')); }

    private void layDown(Item it) {
        double[] rx = {1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0};
        it.pre = MeshIO.mul(rx, it.pre);
        info.setText("Поворачиваю…");
        work.execute(() -> { it.measure(); ui.post(() -> { info.setText(it.name + ": повёрнута на бок"); keepOn(it); }); });
    }

    /** Размер: ширина, глубина, высота в мм или %; меняется одно — остальные пересчитываются (пропорции сохраняются). */
    private void sizeDialog(Item it) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), px(8), px(20), 0);
        String[] names = {"Ширина, мм", "Глубина, мм", "Высота, мм", "Размер, %"};
        double[] base = {it.w, it.d, it.h, 1};
        EditText[] f = new EditText[4];
        final double[] cur = {it.scale};
        final boolean[] busy = {false};
        for (int i = 0; i < 4; i++) {
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.addView(text(names[i], 15, 0xFF3C4043, false), new LinearLayout.LayoutParams(0, -2, 1));
            f[i] = new EditText(this);
            f[i].setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
            f[i].setTextSize(20);
            f[i].setSelectAllOnFocus(true);
            r.addView(f[i], new LinearLayout.LayoutParams(px(120), -2));
            l.addView(r);
        }
        Runnable fill = () -> {
            busy[0] = true;
            for (int i = 0; i < 4; i++) if (!f[i].hasFocus())
                f[i].setText(String.format(Locale.ROOT, i == 3 ? "%.0f" : "%.1f", i == 3 ? cur[0] * 100 : base[i] * cur[0]));
            busy[0] = false;
        };
        for (int i = 0; i < 4; i++) {
            final int k = i;
            f[i].addTextChangedListener(new android.text.TextWatcher() {
                @Override public void beforeTextChanged(CharSequence c, int a, int b, int d) { }
                @Override public void onTextChanged(CharSequence c, int a, int b, int d) { }
                @Override public void afterTextChanged(android.text.Editable e) {
                    if (busy[0] || !f[k].hasFocus()) return;
                    try {
                        double v = Double.parseDouble(e.toString().trim().replace(',', '.'));
                        double sc = k == 3 ? v / 100 : v / Math.max(0.01, base[k]);
                        if (sc > 0.01 && sc <= 50) { cur[0] = sc; fill.run(); }
                    } catch (NumberFormatException ignored) { }
                }
            });
        }
        fill.run();
        LinearLayout q = new LinearLayout(this);
        for (int v : new int[]{50, 75, 100, 150, 200}) {
            Button b = new Button(this);
            b.setText(v + "%"); b.setAllCaps(false);
            b.setOnClickListener(x -> { for (EditText e : f) e.clearFocus(); cur[0] = v / 100.0; fill.run(); });
            q.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
        }
        l.addView(q);
        TextView hint = text("Наибольший размер стола 256 × 256 мм, высота до 250 мм.", 12.5f, 0xFF5F6368, false);
        hint.setPadding(0, px(6), 0, 0);
        l.addView(hint);
        new AlertDialog.Builder(this).setTitle("Размер детали").setView(l)
                .setPositiveButton("Применить", (dd, w) -> { it.scale = cur[0]; keepOn(it); })
                .setNeutralButton("Во весь стол", (dd, w) -> {
                    it.scale = Math.min((BED - 20) / Math.max(it.w, it.d), MAX_H / it.h);
                    it.x = BED / 2; it.y = BED / 2;
                    keepOn(it);
                })
                .setNegativeButton("Отмена", null).show();
    }

    // ------------------------------------------------------------------ настройки
    private void loadOptions() {
        opt.layer = prefs.getString("sl_layer", "0.2");
        opt.infill = prefs.getInt("sl_infill", 15);
        opt.pattern = prefs.getString("sl_pattern", "grid");
        opt.walls = prefs.getInt("sl_walls", 2);
        opt.support = prefs.getString("sl_support", "none");
        opt.adhesion = prefs.getString("sl_adhesion", "skirt");
        opt.spiral = prefs.getBoolean("sl_spiral", false);
    }

    private void saveOptions() {
        prefs.edit().putString("sl_layer", opt.layer).putInt("sl_infill", opt.infill).putString("sl_pattern", opt.pattern).putInt("sl_walls", opt.walls)
                .putString("sl_support", opt.support).putString("sl_adhesion", opt.adhesion).putBoolean("sl_spiral", opt.spiral).apply();
    }

    private static int indexOf(String[] a, String v) { for (int i = 0; i < a.length; i++) if (a[i].equals(v)) return i; return 0; }

    private void renderSettings() {
        String s = "⚙ слой " + opt.layer + " мм · заполнение " + opt.infill + " % " + PATTERN_NAMES[indexOf(PATTERNS, opt.pattern)] + " · стенок " + opt.walls
                + " · поддержки " + SUPPORT_NAMES[indexOf(SUPPORTS, opt.support)] + " · " + ADHESION_NAMES[indexOf(ADHESIONS, opt.adhesion)]
                + (opt.spiral ? " · ваза спиралью" : "") + "\nголовки: ";
        for (int i = 0; i < 4; i++) s += (i + 1) + " " + opt.mats[i] + (i < 3 ? ", " : "");
        settingsLine.setText(s);
    }

    interface Pick { void on(int i); }

    /** Строка «чипов» с одним выбранным. */
    private View chips(String[] labels, int selected, Pick p) {
        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout r = new LinearLayout(this);
        TextView[] tv = new TextView[labels.length];
        for (int i = 0; i < labels.length; i++) {
            final int k = i;
            tv[i] = text(labels[i], 13.5f, 0xFF202124, false);
            tv[i].setPadding(px(12), px(8), px(12), px(8));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, px(6), 0);
            r.addView(tv[i], lp);
            tv[i].setOnClickListener(v -> {
                for (int j = 0; j < tv.length; j++) paintChip(tv[j], j == k);
                p.on(k);
            });
            paintChip(tv[i], i == selected);
        }
        hs.addView(r);
        return hs;
    }

    private void paintChip(TextView t, boolean on) {
        t.setBackground(shape(on ? T.accent : 0xFFE8EAED, 16));
        t.setTextColor(on ? T.on(T.accent) : 0xFF202124);
    }

    private TextView head(String s) {
        TextView t = text(s, 13, 0xFF5F6368, true);
        t.setPadding(0, px(14), 0, px(6));
        return t;
    }

    private void settings() {
        ScrollView sv = new ScrollView(this);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(20), 0, px(20), px(8));
        sv.addView(l);
        l.addView(head("Качество (высота слоя)"));
        l.addView(chips(LAYER_NAMES, indexOf(LAYERS, opt.layer), i -> opt.layer = LAYERS[i]));
        l.addView(head("Заполнение внутри"));
        String[] inf = new String[INFILL.length];
        int si = 0;
        for (int i = 0; i < INFILL.length; i++) { inf[i] = INFILL[i] + " %"; if (INFILL[i] == opt.infill) si = i; }
        l.addView(chips(inf, si, i -> opt.infill = INFILL[i]));
        l.addView(chips(PATTERN_NAMES, indexOf(PATTERNS, opt.pattern), i -> opt.pattern = PATTERNS[i]));
        l.addView(head("Стенки (сколько линий по краю)"));
        l.addView(chips(new String[]{"1", "2", "3", "4", "5"}, opt.walls - 1, i -> opt.walls = i + 1));
        l.addView(head("Поддержки под нависаниями"));
        l.addView(chips(SUPPORT_NAMES, indexOf(SUPPORTS, opt.support), i -> opt.support = SUPPORTS[i]));
        l.addView(head("Прилипание к столу"));
        l.addView(chips(new String[]{"юбка (обводка рядом)", "кайма (поля вокруг)", "ничего"}, indexOf(ADHESIONS, opt.adhesion), i -> opt.adhesion = ADHESIONS[i]));
        Switch sp = new Switch(this);
        sp.setText("Ваза спиралью — одна стенка без шва, без крышки (быстро и мало пластика)");
        sp.setTextSize(14);
        sp.setChecked(opt.spiral);
        sp.setPadding(0, px(14), 0, 0);
        sp.setOnCheckedChangeListener((v, on) -> opt.spiral = on);
        l.addView(sp);
        l.addView(head("Пластик в головках"));
        for (int e = 0; e < 4; e++) {
            final int ex = e;
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            View dot = new View(this);
            GradientDrawable g = shape(color(slotColor[e], Color.GRAY), 10);
            g.setStroke(1, 0xFF9AA0A6);
            dot.setBackground(g);
            LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(px(20), px(20));
            dl.setMargins(0, 0, px(8), 0);
            r.addView(dot, dl);
            r.addView(text((e + 1) + (slotHas[e] ? "" : " (пусто)"), 14, 0xFF202124, true), new LinearLayout.LayoutParams(px(78), -2));
            r.addView(chips(MATS, indexOf(MATS, opt.mats[e]), i -> opt.mats[ex] = MATS[i]), new LinearLayout.LayoutParams(0, -2, 1));
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(-1, -2);
            rp.setMargins(0, 0, 0, px(6));
            l.addView(r, rp);
        }
        new AlertDialog.Builder(this).setTitle("Настройки печати").setView(sv)
                .setPositiveButton("Готово", (d, w) -> { saveOptions(); renderSettings(); changed(); })
                .setOnDismissListener(d -> { saveOptions(); renderSettings(); changed(); })
                .show();
    }

    // ------------------------------------------------------------------ нарезка
    private void slice() {
        if (items.isEmpty()) { toast("Сначала добавьте модель"); return; }
        if (pack == null) { toast("Профили ещё загружаются, секунду…"); return; }
        for (Item it : items) if (!fits(it)) { sel = it; changed(); toast("«" + it.name + "» не помещается на столе (или заходит на угол прочистки справа спереди)"); return; }
        for (int i = 0; i < items.size(); i++) for (int j = i + 1; j < items.size(); j++)
            if (overlaps(items.get(i).box(), items.get(j).box(), -1)) { toast("Детали наезжают друг на друга — нажмите «Разложить»"); return; }
        File engine = new File(getApplicationInfo().nativeLibraryDir, "libcuraengine.so");
        if (!engine.exists()) { toast("Движок нарезки не найден в приложении"); return; }
        int[] usedCheck = new int[4];
        for (Item it : items) for (ColorPlan.Group g : it.plan.groups) usedCheck[g.ext]++;
        StringBuilder empty = new StringBuilder();
        boolean anySlot = false;
        for (boolean h : slotHas) anySlot |= h;
        if (anySlot) for (int e = 0; e < 4; e++) if (usedCheck[e] > 0 && !slotHas[e]) empty.append(e + 1).append(' ');
        if (empty.length() > 0) {
            new AlertDialog.Builder(this).setTitle("Пустая головка")
                    .setMessage("В головке " + empty.toString().trim() + " сейчас нет пластика, а деталь назначена на неё. Всё равно нарезать?")
                    .setPositiveButton("Нарезать", (d, w) -> runSlice(engine)).setNegativeButton("Исправить", null).show();
            return;
        }
        runSlice(engine);
    }

    private void runSlice(File engine) {
        final List<SliceJob.Part> parts = new ArrayList<>();
        final List<Item> snapshot = new ArrayList<>();
        for (Item it : items) snapshot.add(it.copy());
        String base = items.size() == 1 ? items.get(0).name : items.get(0).name + "_i_eshche_" + (items.size() - 1);
        base = base.replaceAll("(?i)\\.(stl|3mf)$", "");
        final String outName = SliceInfo.safeName(base + "_" + opt.layer.replace(".", "") + (locked() ? "_prodolzhenie" : "") + ".gcode");
        byte[] expected = null;                                // как должно выглядеть — картинка стола для ИИ-агента
        try {
            android.graphics.Bitmap eb = android.graphics.Bitmap.createBitmap(Math.max(1, bed.getWidth()), Math.max(1, bed.getHeight()), android.graphics.Bitmap.Config.ARGB_8888);
            bed.draw(new Canvas(eb));
            java.io.ByteArrayOutputStream eo = new java.io.ByteArrayOutputStream();
            eb.compress(android.graphics.Bitmap.CompressFormat.JPEG, 85, eo);
            expected = eo.toByteArray();
        } catch (Throwable ignored) { }
        final byte[] expectedJpg = expected;
        int[] slotInts = new int[4];
        for (int e = 0; e < 4; e++) slotInts[e] = slotHas[e] ? color(slotColor[e], 0xFF808080) : 0;
        final String colorsTxt = Agent.colorsInfo(items, slotInts, opt.mats);

        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(px(22), px(14), px(22), px(4));
        TextView stage = text("Готовлю модели…", 15, 0xFF202124, false);
        ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(6);
        pb.setProgress(0);
        TextView clock = text("", 13, 0xFF5F6368, false);
        l.addView(stage);
        l.addView(pb, new LinearLayout.LayoutParams(-1, -2));
        l.addView(clock);
        AtomicReference<Process> proc = new AtomicReference<>();
        final boolean[] cancelled = {false};
        AlertDialog dlg = new AlertDialog.Builder(this).setTitle("Нарезка").setView(l).setCancelable(false)
                .setNegativeButton("Отмена", (d, w) -> { cancelled[0] = true; Process p = proc.get(); if (p != null) p.destroy(); }).show();
        long t0 = System.currentTimeMillis();
        Runnable tick = new Runnable() {
            @Override public void run() {
                if (!dlg.isShowing()) return;
                long s = (System.currentTimeMillis() - t0) / 1000;
                clock.setText(String.format(Locale.ROOT, "%d:%02d — большие модели режутся до нескольких минут", s / 60, s % 60));
                ui.postDelayed(this, 1000);
            }
        };
        ui.post(tick);
        new Thread(() -> {
            try {
                parts.addAll(partsFor(snapshot));
                File sceneDir = new File(getFilesDir(), "scene");
                Scene.save(sceneDir, snapshot, opt, outName);        // для «супер-старта» и ИИ-агента
                Scene.putFile(sceneDir, "expected.jpg", expectedJpg);
                for (Item it : snapshot) if (it.photo != null) { Scene.putFile(sceneDir, "photo.jpg", it.photo); break; }
                Scene.putFile(sceneDir, "colors.txt", colorsTxt.getBytes(StandardCharsets.UTF_8));
                File workDir = new File(getCacheDir(), "slice_work");
                File[] old = workDir.listFiles();
                if (old != null) for (File o : old) o.delete();
                ui.post(() -> { pb.setProgress(1); stage.setText("Запускаю движок…"); });
                SliceJob.Result r = SliceJob.run(engine, pack, opt, parts, workDir, outName,
                        (s, n, name) -> ui.post(() -> { pb.setProgress(1 + s); stage.setText(name + "…"); }), proc);
                File outDir = new File(getFilesDir(), "sliced");
                outDir.mkdirs();
                File[] prev = outDir.listFiles();                  // хранить только последние файлы
                if (prev != null && prev.length > 5) {
                    Arrays.sort(prev, (a, b) -> Long.compare(a.lastModified(), b.lastModified()));
                    for (int i = 0; i < prev.length - 5; i++) prev[i].delete();
                }
                File dst = new File(outDir, outName);
                if (locked()) {                                    // оставить только слои выше места остановки
                    ui.post(() -> stage.setText("Отрезаю уже напечатанное…"));
                    Resume.Info ri = Resume.cut(r.gcode, dst, resumeZ, 1.27);
                    r.gcode.delete();
                    r.seconds = (int) ri.seconds;
                    r.grams = ri.grams;
                    r.totalGrams = ri.grams[0] + ri.grams[1] + ri.grams[2] + ri.grams[3];
                } else if (!r.gcode.renameTo(dst)) { copy(new java.io.FileInputStream(r.gcode), dst); r.gcode.delete(); }
                ui.post(() -> { dlg.dismiss(); done(dst, outName, r, System.currentTimeMillis() - t0); });
            } catch (Throwable e) {
                ui.post(() -> {
                    dlg.dismiss();
                    if (cancelled[0]) { toast("Нарезка отменена"); return; }
                    new AlertDialog.Builder(this).setTitle("Не получилось нарезать").setMessage(String.valueOf(e.getMessage()))
                            .setPositiveButton("Понятно", null).show();
                });
            }
        }).start();
    }

    private void done(File f, String name, SliceJob.Result r, long ms) {
        StringBuilder s = new StringBuilder();
        s.append(String.format(Locale.ROOT, "Печать: %d ч %02d мин\nПластик: %.1f г", r.seconds / 3600, r.seconds % 3600 / 60, r.totalGrams));
        for (int e = 0; e < 4; e++) if (r.grams[e] > 0.05) s.append(String.format(Locale.ROOT, "\n   головка %d (%s): %.1f г", e + 1, opt.mats[e], r.grams[e]));
        s.append(String.format(Locale.ROOT, "\n\nНарезано за %d с. Время — оценка: принтер может печатать немного быстрее или медленнее.", ms / 1000));
        if (locked()) s.insert(0, String.format(Locale.ROOT, "Продолжение со слоя %d (%.2f мм).\n", resumeLayer, resumeZ));
        int changes = 0;
        try (java.io.BufferedReader br = new java.io.BufferedReader(new java.io.FileReader(f))) {
            String l;
            while ((l = br.readLine()) != null) if (l.length() == 2 && l.charAt(0) == 'T' && Character.isDigit(l.charAt(1))) changes++;
        } catch (Exception ignored) { }
        if (changes > 0) s.append(String.format(Locale.ROOT, "\n\nСмен сопла: %d (каждая ~10–20 с — уже учтено во времени только частично).", changes));
        new AlertDialog.Builder(this).setTitle("Готово ✂").setMessage(s.toString())
                .setPositiveButton("Печатать…", (d, w) -> {
                    setResult(RESULT_OK, new Intent().putExtra(RES_FILE, f.getPath()).putExtra(RES_NAME, name).putExtra(RES_RESUME, locked()));
                    finish();
                })
                .setNegativeButton("Изменить", null).show();
    }

    // ------------------------------------------------------------------ стол
    /** Стол и модели в объёме (или сверху): настоящая форма модели с тенями. Пальцем — двигать деталь или вращать вид. */
    final class BedView extends View {
        final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG), txt = new Paint(Paint.ANTI_ALIAS_FLAG), tri = new Paint();
        final Path path = new Path();
        double az = 25, el = 38;                          // вид: поворот вокруг стола и наклон (90 — строго сверху)
        boolean top;
        float s, ox, oy;
        double ca, sa, ce, se;
        Item drag;
        boolean orbit, two;
        float lx, ly;
        double startDist, startAng, startScale, startRot;
        float[] vbuf = new float[0], dbuf = new float[0];
        int[] cbuf = new int[0];
        long[] keys = new long[0];

        BedView(Context c) {
            super(c);
            txt.setTextSize(11 * dp);
            txt.setTextAlign(Paint.Align.CENTER);
            if (android.os.Build.VERSION.SDK_INT < 29) setLayerType(LAYER_TYPE_SOFTWARE, null);   // drawVertices
        }

        void setTop(boolean t) { top = t; invalidate(); }

        // мир (мм стола) → экран; up — вверх по экрану, depth — к зрителю
        float[] proj(double wx, double wy, double wz, float[] o) {
            double px = wx - BED / 2, py = wy - BED / 2;
            double x1 = ca * px + sa * py, y1 = -sa * px + ca * py;
            double up = y1 * se + wz * ce;
            o[0] = (float) (ox + s * x1);
            o[1] = (float) (oy - s * up);
            o[2] = (float) (-y1 * ce + wz * se);
            return o;
        }

        void camera() {
            double a = top ? 0 : az, e = top ? 90 : el;
            ca = Math.cos(Math.toRadians(a)); sa = Math.sin(Math.toRadians(a));
            ce = Math.cos(Math.toRadians(e)); se = Math.sin(Math.toRadians(e));
            List<double[]> pts = new ArrayList<>();                      // углы стола + верх каждой детали
            for (double[] c : new double[][]{{0, 0}, {BED, 0}, {0, BED}, {BED, BED}}) pts.add(new double[]{c[0], c[1], 0});
            for (Item it : items) {
                double[] b = it.box();
                double hz = it.h * it.scale;
                for (double[] c : new double[][]{{b[0], b[1]}, {b[2], b[1]}, {b[0], b[3]}, {b[2], b[3]}}) pts.add(new double[]{c[0], c[1], hz});
            }
            double minX = 1e9, maxX = -1e9, minU = 1e9, maxU = -1e9;
            for (double[] c : pts)
                for (double z : new double[]{c[2]}) {
                    double px = c[0] - BED / 2, py = c[1] - BED / 2;
                    double x1 = ca * px + sa * py, y1 = -sa * px + ca * py, up = y1 * se + z * ce;
                    minX = Math.min(minX, x1); maxX = Math.max(maxX, x1); minU = Math.min(minU, up); maxU = Math.max(maxU, up);
                }
            float W = getWidth(), H = getHeight() - 16 * dp;
            s = (float) Math.min(W / (maxX - minX), H / (maxU - minU)) * 0.96f;
            ox = (float) (W / 2 - s * (minX + maxX) / 2);
            oy = (float) (8 * dp + H / 2 + s * (minU + maxU) / 2);
        }

        @Override
        protected void onDraw(Canvas cv) {
            camera();
            float[] q = new float[3];
            // стол
            path.reset();
            double[][] cor = {{0, 0}, {BED, 0}, {BED, BED}, {0, BED}};
            for (int i = 0; i < 4; i++) { proj(cor[i][0], cor[i][1], 0, q); if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]); }
            path.close();
            fill.setStyle(Paint.Style.FILL);
            fill.setColor(T.card);
            cv.drawPath(path, fill);
            line.setStyle(Paint.Style.STROKE);
            line.setPathEffect(null);
            line.setStrokeWidth(1);
            line.setColor(T.stroke2 != 0 ? T.stroke2 : 0x33888888);
            float[] q2 = new float[3];
            for (int g = 32; g < BED; g += 32) {
                proj(g, 0, 0, q); proj(g, BED, 0, q2); cv.drawLine(q[0], q[1], q2[0], q2[1], line);
                proj(0, g, 0, q); proj(BED, g, 0, q2); cv.drawLine(q[0], q[1], q2[0], q2[1], line);
            }
            line.setColor(T.dim);
            line.setStrokeWidth(1.5f * dp);
            cv.drawPath(path, line);
            line.setPathEffect(new DashPathEffect(new float[]{6 * dp, 4 * dp}, 0));          // угол прочистки сопла
            path.reset();
            double[][] pz = {{206, 0}, {BED, 0}, {BED, 14}, {206, 14}};
            for (int i = 0; i < 4; i++) { proj(pz[i][0], pz[i][1], 0, q); if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]); }
            path.close();
            cv.drawPath(path, line);
            line.setPathEffect(null);
            txt.setColor(T.dim);
            proj(BED / 2, 0, 0, q);
            cv.drawText("перед", q[0], q[1] + 13 * dp, txt);
            if (items.isEmpty()) {
                txt.setTextSize(15 * dp);
                proj(BED / 2, BED / 2, 0, q);
                cv.drawText("Нажмите «＋ Модель»", q[0], q[1], txt);
                txt.setTextSize(11 * dp);
                return;
            }
            // следы деталей на столе (выбранная — цветом выделения, не влезающая — красным)
            for (Item it : items) {
                boolean ok = fits(it);
                double c = Math.cos(Math.toRadians(it.rot)), sn = Math.sin(Math.toRadians(it.rot));
                for (float[] h : it.hull) {
                    if (h.length < 6) continue;
                    path.reset();
                    for (int i = 0; i < h.length; i += 2) {
                        double px = h[i] * it.scale, py = h[i + 1] * it.scale;
                        proj(it.x + px * c - py * sn, it.y + px * sn + py * c, 0, q);
                        if (i == 0) path.moveTo(q[0], q[1]); else path.lineTo(q[0], q[1]);
                    }
                    path.close();
                    line.setStrokeWidth((it == sel ? 3 : 1.5f) * dp);
                    line.setColor(!ok ? T.danger : it == sel ? T.accent : 0x66FFFFFF & T.dim);
                    cv.drawPath(path, line);
                }
            }
            drawModels(cv);
            for (Item it : items) {
                txt.setColor(fits(it) ? T.fg : T.danger);
                proj(it.x, it.y, it.h * it.scale, q);
                cv.drawText(String.format(Locale.ROOT, "%.0f мм", it.h * it.scale), q[0], Math.min(it.sy0, q[1]) - 5 * dp, txt);
            }
        }

        /** Все треугольники всех деталей: проекция, свет, сортировка по глубине (дальние рисуются первыми). */
        void drawModels(Canvas cv) {
            int n = 0;
            for (Item it : items) {
                n += it.pt.length / 3;
                if (it.cav != null && !it.cavKeyNow().equals(it.cavKey) && !it.cavBusy) {   // полость пересчитать в фоне
                    it.cavBusy = true;
                    work.execute(() -> { it.cavPreview(); ui.post(() -> { it.cavBusy = false; invalidate(); }); });
                }
                if (it.cav == null) { it.cavShow = null; it.hide = null; }
                if (it.cavShow != null) for (MeshIO.Mesh cm : it.cavShow.meshes) n += cm.t.length / 3;
            }
            if (vbuf.length < n * 6) { vbuf = new float[n * 6]; cbuf = new int[n * 3]; dbuf = new float[n]; keys = new long[n]; }
            float[] sxy = new float[n * 6];
            int[] col = new int[n * 3];
            float[] depth = dbuf;
            int k = 0;
            // свет — слева сверху от зрителя
            double lx0 = -0.45, ly0 = 0.65, lz0 = 0.62;
            for (Item it : items) {
                double c = Math.cos(Math.toRadians(it.rot)), sn = Math.sin(Math.toRadians(it.rot)), sc = it.scale;
                boolean ok = fits(it);
                int[] base = new int[it.plan.groups.size()];
                for (int gi = 0; gi < base.length; gi++) { ColorPlan.Group grp = it.plan.groups.get(gi); base[gi] = grp.rgb != 0 ? grp.rgb : color(slotColor[grp.ext], Color.GRAY); }
                float[] v = it.pv;
                int[] t = it.pt;
                int nv = v.length / 3;
                float[] sv = new float[nv * 3];
                float x0 = Float.MAX_VALUE, y0 = Float.MAX_VALUE, x1 = -Float.MAX_VALUE, y1 = -Float.MAX_VALUE;
                for (int i = 0; i < nv; i++) {
                    double px = v[i * 3] * sc, py = v[i * 3 + 1] * sc, pz = v[i * 3 + 2] * sc;
                    double wx = it.x + px * c - py * sn - BED / 2, wy = it.y + px * sn + py * c - BED / 2;
                    double a1 = ca * wx + sa * wy, b1 = -sa * wx + ca * wy;
                    sv[i * 3] = (float) (ox + s * a1);
                    sv[i * 3 + 1] = (float) (oy - s * (b1 * se + pz * ce));
                    sv[i * 3 + 2] = (float) (-b1 * ce + pz * se);
                    x0 = Math.min(x0, sv[i * 3]); x1 = Math.max(x1, sv[i * 3]); y0 = Math.min(y0, sv[i * 3 + 1]); y1 = Math.max(y1, sv[i * 3 + 1]);
                }
                it.sx0 = x0; it.sy0 = y0; it.sx1 = x1; it.sy1 = y1;
                boolean[] hd = it.hide != null && it.hide.length == t.length / 3 ? it.hide : null;
                for (int j = 0; j < t.length; j += 3) {
                    if (hd != null && hd[j / 3]) continue;                    // крышка над полостью — видно внутрь
                    int a = t[j], b = t[j + 1], d = t[j + 2];
                    int bc = ok ? base[it.pp[j / 3]] : 0xFFE05050;
                    int[] vi = {a, b, d};
                    for (int q = 0; q < 3; q++) {                // плавная тень по нормали вершины
                        int w = vi[q] * 3;
                        double nx = it.pn[w], ny = it.pn[w + 1], nz = it.pn[w + 2];
                        double bx = nx * c - ny * sn, by = nx * sn + ny * c;
                        double r1 = ca * bx + sa * by, f1 = -sa * bx + ca * by;
                        double lam = Math.abs(r1 * lx0 + (f1 * se + nz * ce) * ly0 + (-f1 * ce + nz * se) * lz0);
                        double shade = 0.28 + 0.72 * lam;
                        int rr = (int) Math.min(255, Color.red(bc) * shade + 18 * lam), gg = (int) Math.min(255, Color.green(bc) * shade + 18 * lam),
                                bb = (int) Math.min(255, Color.blue(bc) * shade + 18 * lam);
                        col[k * 3 + q] = 0xFF000000 | (rr << 16) | (gg << 8) | bb;
                    }
                    sxy[k * 6] = sv[a * 3]; sxy[k * 6 + 1] = sv[a * 3 + 1];
                    sxy[k * 6 + 2] = sv[b * 3]; sxy[k * 6 + 3] = sv[b * 3 + 1];
                    sxy[k * 6 + 4] = sv[d * 3]; sxy[k * 6 + 5] = sv[d * 3 + 1];
                    depth[k] = (sv[a * 3 + 2] + sv[b * 3 + 2] + sv[d * 3 + 2]) / 3f;
                    k++;
                }
                if (it.cavShow != null) {                                     // стенки полости изнутри: только дальние
                    int inner = base[it.plan.partGroup[0]];
                    inner = Color.rgb(Color.red(inner) / 2, Color.green(inner) / 2, Color.blue(inner) / 2);
                    for (MeshIO.Mesh cm : it.cavShow.meshes) {
                        float[] cvv = cm.v;
                        int[] ct = cm.t;
                        for (int j = 0; j < ct.length; j += 3) {
                            float[][] P = new float[3][];
                            for (int q = 0; q < 3; q++) {
                                int w = ct[j + q] * 3;
                                double px = cvv[w], py = cvv[w + 1], pz = cvv[w + 2];
                                double wx = it.x + px * c - py * sn - BED / 2, wy = it.y + px * sn + py * c - BED / 2;
                                double a1 = ca * wx + sa * wy, b1 = -sa * wx + ca * wy;
                                P[q] = new float[]{(float) (ox + s * a1), (float) (oy - s * (b1 * se + pz * ce)), (float) (-b1 * ce + pz * se)};
                            }
                            double cross = (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]);
                            if (cross < 0) continue;                         // смотрит на нас — это наружная сторона полости
                            if (k >= n) break;
                            int i0 = ct[j] * 3, i1 = ct[j + 1] * 3, i2 = ct[j + 2] * 3;   // дно светлее, стенки темнее
                            double ux = cvv[i1] - cvv[i0], uy = cvv[i1 + 1] - cvv[i0 + 1], uz = cvv[i1 + 2] - cvv[i0 + 2];
                            double vx = cvv[i2] - cvv[i0], vy = cvv[i2 + 1] - cvv[i0 + 1], vz = cvv[i2 + 2] - cvv[i0 + 2];
                            double nz = ux * vy - uy * vx, nl = Math.sqrt(Math.pow(uy * vz - uz * vy, 2) + Math.pow(uz * vx - ux * vz, 2) + nz * nz);
                            double lam = 0.55 + 0.45 * (nl > 0 ? Math.abs(nz / nl) : 0);
                            int cc = Color.rgb((int) (Color.red(inner) * lam), (int) (Color.green(inner) * lam), (int) (Color.blue(inner) * lam));
                            col[k * 3] = col[k * 3 + 1] = col[k * 3 + 2] = cc;
                            for (int q = 0; q < 3; q++) { sxy[k * 6 + q * 2] = P[q][0]; sxy[k * 6 + q * 2 + 1] = P[q][1]; }
                            depth[k] = (P[0][2] + P[1][2] + P[2][2]) / 3f;
                            k++;
                        }
                    }
                }
            }
            if (k == 0) return;
            float dmin = Float.MAX_VALUE, dmax = -Float.MAX_VALUE;
            for (int i = 0; i < k; i++) { dmin = Math.min(dmin, depth[i]); dmax = Math.max(dmax, depth[i]); }
            double kq = 1e6 / Math.max(1e-6, dmax - dmin);
            for (int i = 0; i < k; i++) keys[i] = ((long) ((depth[i] - dmin) * kq) << 32) | i;
            Arrays.sort(keys, 0, k);
            for (int o = 0; o < k; o++) {
                int i = (int) (keys[o] & 0xFFFFFFFFL);
                System.arraycopy(sxy, i * 6, vbuf, o * 6, 6);
                cbuf[o * 3] = col[i * 3]; cbuf[o * 3 + 1] = col[i * 3 + 1]; cbuf[o * 3 + 2] = col[i * 3 + 2];
            }
            cv.drawVertices(Canvas.VertexMode.TRIANGLES, k * 6, vbuf, 0, null, 0, cbuf, 0, null, 0, 0, tri);
        }

        Item hit(float fx, float fy) {
            Item best = null;
            double bestA = 1e18;
            float m = 10 * dp;
            for (Item it : items) {
                if (fx >= it.sx0 - m && fx <= it.sx1 + m && fy >= it.sy0 - m && fy <= it.sy1 + m) {
                    double a = (double) (it.sx1 - it.sx0) * (it.sy1 - it.sy0);
                    if (a < bestA) { bestA = a; best = it; }                   // маленькая поверх большой
                }
            }
            return best;
        }

        @Override
        public boolean onTouchEvent(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    drag = hit(e.getX(), e.getY());
                    if (drag != null) sel = drag;
                    if (locked()) drag = null;                          // продолжение: детали не двигаются
                    orbit = drag == null && !top;
                    two = false;
                    lx = e.getX(); ly = e.getY();
                    changed();
                    getParent().requestDisallowInterceptTouchEvent(true);
                    return true;
                case MotionEvent.ACTION_POINTER_DOWN:
                    if (sel != null && e.getPointerCount() == 2 && !locked()) {
                        two = true;
                        orbit = false;
                        drag = sel;
                        startDist = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        startAng = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        startScale = sel.scale; startRot = sel.rot;
                    }
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float ddx = e.getX() - lx, ddy = e.getY() - ly;
                    lx = e.getX(); ly = e.getY();
                    if (orbit) {
                        az = (az - ddx * 0.4) % 360;
                        el = Math.max(12, Math.min(90, el + ddy * 0.3));
                        invalidate();
                        return true;
                    }
                    if (drag == null) return true;
                    if (two && e.getPointerCount() >= 2) {
                        double dd = Math.hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1));
                        double a = Math.atan2(e.getY(1) - e.getY(0), e.getX(1) - e.getX(0));
                        drag.scale = Math.max(0.05, Math.min(50, startScale * dd / Math.max(1, startDist)));
                        double r = startRot - Math.toDegrees(a - startAng);                       // экран: y вниз
                        r = ((r % 360) + 360) % 360;
                        for (int k = 0; k <= 360; k += 45) if (Math.abs(r - k) < 4) r = k % 360;  // «прилипает» к 45°
                        drag.rot = r;
                    } else if (!two) {                                                           // палец по плоскости стола
                        double dx1 = ddx / s, dy1 = -ddy / (s * Math.max(0.2, se));
                        drag.x += ca * dx1 - sa * dy1;
                        drag.y += sa * dx1 + ca * dy1;
                    }
                    invalidate();
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    drag = null;
                    two = false;
                    orbit = false;
                    changed();
                    return true;
                default:
                    return true;
            }
        }
    }
}
