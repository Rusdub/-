package app.c5print;

/** Кто виноват, когда принтера не видно: все сочетания ответов роутера и принтера. */
public final class NetCheckTest {
    static int bad;
    static void is(String what, String got, String want) { boolean ok = got.startsWith(want) && got.indexOf('\n') > 0 && got.indexOf('\n') <= 34; if (!ok) bad++; System.out.println((ok ? "  ok  " : "  ПЛОХО  ") + what + ": " + got.replace("\n", " | ")); }
    public static void main(String[] a) {
        String p = "192.168.0.149", me = "192.168.0.23";
        is("без Wi-Fi", NetCheck.verdict(false, "", p, 0, 3, 3), "Телефон не в Wi-Fi");
        is("другая сеть", NetCheck.verdict(true, "192.168.1.5", p, -50, 3, 3), "Телефон в другой сети");
        is("далеко от роутера", NetCheck.verdict(true, me, p, -84, NetCheck.SILENT, NetCheck.SILENT), "Телефон не достаёт");
        is("пропал принтер", NetCheck.verdict(true, me, p, -58, NetCheck.OPEN, NetCheck.SILENT), "Пропал сам принтер");
        is("роутер закрыт, но жив", NetCheck.verdict(true, me, p, -70, NetCheck.REFUSED, NetCheck.SILENT), "Пропал сам принтер");
        is("программа зависла", NetCheck.verdict(true, me, p, -58, NetCheck.UNKNOWN, NetCheck.OPEN), "Программа принтера не отвечает");
        is("программа упала", NetCheck.verdict(true, me, p, 0, NetCheck.UNKNOWN, NetCheck.REFUSED), "Программа принтера не работает");
        is("роутер неизвестен", NetCheck.verdict(true, me, p, 0, NetCheck.UNKNOWN, NetCheck.SILENT), "Принтер в сети не виден");
        if (bad > 0) { System.out.println("ОШИБОК: " + bad); System.exit(1); }
        System.out.println("NetCheck: ВСЁ ОК");
    }
}
