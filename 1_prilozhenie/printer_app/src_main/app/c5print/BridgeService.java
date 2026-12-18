package app.c5print;

import android.content.Context;

/** Заглушка: мост — отдельное приложение «Печать C5 Мост» для домашнего устройства. */
final class BridgeService {
    static final String ACT_STOP = "";
    static volatile boolean running;
    static volatile String lastError = "";

    private BridgeService() { }

    static void start(Context c) { }
}
