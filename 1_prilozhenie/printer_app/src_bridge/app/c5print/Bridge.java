package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

/** Отправка в Telegram из любого места приложения (уведомления о печати, брак, планы). Ничего не делает, если бот не настроен. */
public final class Bridge {
    private Bridge() { }

    static boolean ready(Context c) {
        if (!Defaults.BRIDGE) return false;
        SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        return !p.getString("tgToken", "").isEmpty() && p.getLong("tgChat", 0) != 0;
    }

    public static void say(Context c, String html, JSONObject markup) {
        if (!Defaults.BRIDGE) return;                                        // на телефоне Telegram нет — только в «Мосте»
        SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        String token = p.getString("tgToken", "");
        long chat = p.getLong("tgChat", 0);
        if (token.isEmpty() || chat == 0) return;
        new Thread(() -> { try { new Telegram(token).send(chat, html, markup); } catch (Throwable ignored) { } }).start();
    }

    public static void file(Context c, java.io.File f, String caption) {
        if (!Defaults.BRIDGE) return;
        SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        String token = p.getString("tgToken", "");
        long chat = p.getLong("tgChat", 0);
        if (token.isEmpty() || chat == 0 || f == null) return;
        new Thread(() -> { try { new Telegram(token).document(chat, java.nio.file.Files.readAllBytes(f.toPath()), f.getName(), caption); } catch (Throwable ignored) { } }).start();
    }

    public static void photo(Context c, byte[] jpg, String caption) {
        if (!Defaults.BRIDGE) return;
        SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        String token = p.getString("tgToken", "");
        long chat = p.getLong("tgChat", 0);
        if (token.isEmpty() || chat == 0 || jpg == null) return;
        new Thread(() -> { try { new Telegram(token).photo(chat, jpg, caption, null); } catch (Throwable ignored) { } }).start();
    }
}
