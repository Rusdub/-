package app.c5print;

import android.content.Context;

import org.json.JSONObject;

/** Заглушка: в приложении для телефона сообщений в Telegram нет — их шлёт «Печать C5 Мост». */
final class Bridge {
    private Bridge() { }

    static boolean ready(Context c) { return false; }

    static void say(Context c, String html, JSONObject markup) { }

    static void photo(Context c, byte[] jpg, String caption) { }

    static void file(Context c, java.io.File f, String caption) { }
}
