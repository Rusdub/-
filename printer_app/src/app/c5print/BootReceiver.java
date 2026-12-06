package app.c5print;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** После перезагрузки телефона — снова следить за принтером (если слежение включено и принтер настроен). */
public final class BootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        if (!Intent.ACTION_BOOT_COMPLETED.equals(i.getAction()) && !"android.intent.action.MY_PACKAGE_REPLACED".equals(i.getAction())) return;
        android.content.SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        if (p.getBoolean("bridgeServe", false))                         // телефон-мост — снова мостом после перезагрузки
            try { c.startForegroundService(new Intent(c, PhoneBridgeService.class)); } catch (Throwable ignored) { }
        if (!p.getBoolean("watch", true) || p.getString("ip", "").isEmpty()) return;
        try { WatchService.start(c); } catch (Throwable ignored) { }
    }
}
