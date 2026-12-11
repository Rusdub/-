package app.c5print;

import android.content.Context;
import android.graphics.Typeface;

/** Шесть стилей оформления (как на макетах). Выбор хранится в настройках, применяется при открытии экрана. */
public final class Theme {
    public String id, name, hint, layout;                // layout: ring | bar | bento | camera
    public int bg, bg2, card, stroke, fg, dim, accent, accent2, accentSoft, btn, btn2, seg, camBg, danger, dangerSoft,
            okBg, warnBg, badBg, infoBg, nav, navOn, navOnFg, plan, catalog, remote, warm, cool, stroke2, track;
    public float radius = 22;
    public boolean light, ornament, serif, mono, bmw;

    public Typeface head() { return serif ? Typeface.create(Typeface.SERIF, Typeface.BOLD) : Typeface.create("sans-serif-medium", Typeface.NORMAL); }

    public Typeface nums() { return mono ? Typeface.create(Typeface.MONOSPACE, Typeface.BOLD) : serif ? Typeface.create(Typeface.SERIF, Typeface.BOLD) : Typeface.create("sans-serif-medium", Typeface.NORMAL); }

    private static Theme dark(String id, String name, String hint) {
        Theme t = new Theme();
        t.id = id; t.name = name; t.hint = hint; t.layout = "ring";
        t.bg = t.bg2 = 0xFF0E1014; t.card = 0xFF171A20; t.stroke = 0; t.fg = 0xFFE8EAED; t.dim = 0xFF8A9099;
        t.accent = 0xFF4C8DFF; t.accent2 = 0xFF9B6BFF; t.accentSoft = 0xFF8AB4F8; t.btn = 0xFF262B34; t.btn2 = 0xFF20242B;
        t.seg = 0xFF101317; t.camBg = 0xFF0A0B0D; t.danger = 0xFFC64545; t.dangerSoft = 0xFF4A2A2A; t.okBg = 0xFF1F3D2B;
        t.warnBg = 0xFF5A4520; t.badBg = 0xFF5A2323; t.infoBg = 0xFF22365A; t.nav = 0xFF0B0D10; t.navOn = 0xFF232937; t.navOnFg = 0xFFFFFFFF;
        t.plan = 0xFF6B4BD6; t.catalog = 0xFF2F6E4F; t.remote = 0xFF1F5F8B; t.warm = 0xFF3A2E2A; t.cool = 0xFF1F4E6B;
        t.stroke2 = 0xFF4A5059; t.track = 0xFF262A31;
        return t;
    }

    /** Пока оставлен один стиль — «Неон» (как на макете); палитра меняет только акцент. */
    public static final String[] IDS = {"neon"};
    public static final String[] ACCENTS = {"Циан (HUD)", "Маджента", "Лайм", "Янтарь", "Фиалка", "BMW M"};
    public static final int[][] ACCENT_RGB = {{0xFF00E5FF, 0xFF2E8BFF}, {0xFFFF3DCB, 0xFF00E5FF}, {0xFF7CFF4F, 0xFF00E5FF}, {0xFFFFB238, 0xFFFF3D6E}, {0xFFB26BFF, 0xFF00E5FF}, {0xFF3FA9F5, 0xFFE4002B}};

    public static Theme get(String id) {
        Theme t;
        switch (id == null ? "" : id) {
            case "neon":
                t = dark("neon", "Неон", "стекло и свечение");
                // HUD «Джарвис»: глубокий графитово-синий фон, циановые линии, без лишнего шума
                t.bg = 0xFF0C1626; t.bg2 = 0xFF05090F; t.card = 0x0F7FD8FF; t.stroke = 0x3300E5FF; t.fg = 0xFFDDEBFA; t.dim = 0xFF7FA3C4;
                t.accent = 0xFF00E5FF; t.accent2 = 0xFF2E8BFF; t.accentSoft = 0xFF00E5FF; t.btn = 0x1A00E5FF; t.btn2 = 0x14FFFFFF;
                t.seg = 0x22000000; t.nav = 0xE6080A19; t.navOn = 0x2200E5FF; t.navOnFg = 0xFF00E5FF; t.track = 0x14FFFFFF;
                t.camBg = 0xFF04050C; t.okBg = 0x3329E39B; t.warnBg = 0x40FFB238; t.badBg = 0x55FF3D6E; t.infoBg = 0x3300E5FF; t.warm = 0x30FF8A3D; t.cool = 0x3000A2FF; t.stroke2 = 0x40FFFFFF;
                t.danger = 0x40FF5C8A; t.plan = 0x40B04CFF; t.catalog = 0x403DFFB2; t.remote = 0x4000A2FF; t.mono = true; t.radius = 24;
                return t;
            case "light":
                t = dark("light", "Светлый", "белые карточки, камера сверху");
                t.layout = "bar"; t.light = true;
                t.bg = t.bg2 = 0xFFF3F5F9; t.card = 0xFFFFFFFF; t.stroke = 0xFFE6E9EF; t.fg = 0xFF1B1F27; t.dim = 0xFF8A93A5;
                t.accent = 0xFF2F6BFF; t.accent2 = 0xFF7C5CFF; t.accentSoft = 0xFF2F6BFF; t.btn = 0xFFEEF3FF; t.btn2 = 0xFFF0F2F6;
                t.seg = 0xFFF0F2F6; t.camBg = 0xFF1B1F27; t.danger = 0xFFE5484D; t.dangerSoft = 0xFFFDEEEE; t.okBg = 0xFFE5F6EC; t.warnBg = 0xFFFFF2DD;
                t.badBg = 0xFFFDE8E8; t.infoBg = 0xFFE8EEFF; t.nav = 0xFFFFFFFF; t.navOn = 0xFFE8EEFF; t.navOnFg = 0xFF2F6BFF;
                t.plan = 0xFF6B4BD6; t.catalog = 0xFF2E9E62; t.remote = 0xFF1F7AC0; t.warm = 0xFFFFEBDD; t.cool = 0xFFE3F1FA;
                t.stroke2 = 0xFFD0D5DE; t.track = 0xFFEEF1F6;
                return t;
            case "oyu":
                t = dark("oyu", "Ою", "синий с золотом, казахский орнамент");
                t.ornament = true; t.serif = true;
                t.bg = 0xFF0E2752; t.bg2 = 0xFF081633; t.card = 0x0AFFFFFF; t.stroke = 0x48D4A84A; t.fg = 0xFFF4EBD6; t.dim = 0xFFC9B88F;
                t.accent = 0xFFF0CC74; t.accent2 = 0xFFB8862E; t.accentSoft = 0xFFF0CC74; t.btn = 0x18D4A84A; t.btn2 = 0x10FFFFFF;
                t.seg = 0x22000000; t.danger = 0xFFC9973B; t.nav = 0xFF081633; t.navOn = 0x29D4A84A; t.navOnFg = 0xFFF0CC74;
                t.plan = 0x40D4A84A; t.catalog = 0x302F6E4F; t.remote = 0x301F5F8B; t.track = 0x26D4A84A; t.stroke2 = 0xFF8C7A52;
                return t;
            case "bento":
                t = dark("bento", "Плитки", "панель приборов, оранжевый акцент");
                t.layout = "bento";
                t.bg = t.bg2 = 0xFF0F0E0D; t.card = 0xFF1C1A18; t.fg = 0xFFF2F2F2; t.dim = 0xFFA39C94; t.accent = 0xFFFF8A2A; t.accent2 = 0xFFFFC24A;
                t.accentSoft = 0xFFFF9A3D; t.btn = 0xFF2A2622; t.btn2 = 0xFF24211E; t.seg = 0xFF2A2622; t.danger = 0xFF5A2420; t.nav = 0xFF121110;
                t.navOn = 0xFF2A2622; t.navOnFg = 0xFFFF9A3D; t.track = 0xFF2A2622; t.plan = 0xFF4A3A70; t.catalog = 0xFF2F5A3F; t.remote = 0xFF24485F;
                return t;
            case "camera":
                t = get("light");
                t.id = "camera"; t.name = "Камера"; t.hint = "живая картинка сверху, шторка снизу"; t.layout = "camera";
                t.accent = 0xFF1B1F27; t.accent2 = 0xFF4C5566; t.navOnFg = 0xFF1B1F27; t.navOn = 0xFFEEF1F6;
                return t;
            default:
                return dark("grafit", "Графит", "спокойный тёмный минимализм");
        }
    }

    public static Theme current(Context c) {
        Theme t = get("neon");
        int a = c.getSharedPreferences("printer", Context.MODE_PRIVATE).getInt("neonAccent", 0);
        if (a > 0 && a < ACCENT_RGB.length) { t.accent = t.accentSoft = t.navOnFg = ACCENT_RGB[a][0]; t.accent2 = ACCENT_RGB[a][1]; t.btn = (t.accent & 0x00FFFFFF) | 0x1A000000; t.navOn = (t.accent & 0x00FFFFFF) | 0x22000000; }
        if (a == 5) {                                   // BMW M: карбон, M-синий, пульс рамок, трёхцветные полосы
            t.bmw = true;
            t.bg = 0xFF0A0C10; t.bg2 = 0xFF000000; t.card = 0x0DFFFFFF; t.stroke = 0x333FA9F5; t.fg = 0xFFEAF1F8; t.dim = 0xFF93A1B3;
            t.accent2 = 0xFF1C69D4; t.danger = 0x40E4002B; t.badBg = 0x55E4002B;
        }
        HudFrame.ACC = t.accent; HudFrame.PULSE = t.bmw;
        return t;
    }

    /** Белый или тёмный текст поверх цвета (с учётом прозрачности — на фоне стиля). */
    public int on(int color) {
        int a = (color >>> 24) & 255;
        int r = mix((color >> 16) & 255, (bg >> 16) & 255, a), g = mix((color >> 8) & 255, (bg >> 8) & 255, a), b = mix(color & 255, bg & 255, a);
        double lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
        return lum > 0.62 ? 0xFF1B1F27 : 0xFFFFFFFF;
    }

    private static int mix(int c, int base, int a) { return (c * a + base * (255 - a)) / 255; }
}
