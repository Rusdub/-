package app.c5print;

import org.json.JSONObject;

/** Заглушка для приложения на телефоне: Telegram есть только в «Печать C5 Мост». */
final class Telegram {
    Telegram(String token) { }

    String botName() throws java.io.IOException { throw new java.io.IOException("Telegram — в приложении «Печать C5 Мост»"); }

    static String esc(String s) { return s == null ? "" : s; }

    static JSONObject keyboard(String[][][] rows) { return null; }
}
