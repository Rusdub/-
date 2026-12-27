package app.c5print;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** После перезагрузки и после обновления мост запускается сам. */
public class MostBoot extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        if (!MostService.prefs(c).getBoolean("on", false)) return;
        try { c.startForegroundService(new Intent(c, MostService.class)); } catch (Throwable ignored) { }
    }
}
