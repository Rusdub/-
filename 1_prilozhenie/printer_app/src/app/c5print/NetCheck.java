package app.c5print;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.LinkAddress;
import android.net.LinkProperties;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.RouteInfo;
import android.net.wifi.WifiManager;

import java.net.Inet4Address;
import java.net.InetSocketAddress;
import java.net.Socket;

/**
 * Связь с принтером пропала — кто виноват: Wi-Fi телефона, роутер или сам принтер. Стучимся по очереди в принтер и в роутер:
 * роутер отвечает, а принтер нет — дело в принтере; молчат оба — телефон не достаёт до сети.
 */
public final class NetCheck {
    static final int OPEN = 0, REFUSED = 1, SILENT = 2, UNKNOWN = 3;

    /** Первая строка — кто виноват, вторая — почему так решили. rssi 0 — сила сигнала неизвестна. Без Android — проверяет test/NetCheckTest. */
    static String verdict(boolean wifi, String me, String printer, int rssi, int gate, int door) {
        if (!wifi) return "Телефон не в Wi-Fi\nПринтер виден только из домашней сети.";
        String sig = rssi == 0 ? "" : " Сигнал Wi-Fi у телефона " + (rssi >= -62 ? "хороший" : rssi >= -74 ? "средний" : "слабый") + " (" + rssi + ").";
        int a = me.lastIndexOf('.'), b = printer.lastIndexOf('.');
        if (a > 0 && b > 0 && !me.substring(0, a).equals(printer.substring(0, b)))
            return "Телефон в другой сети\nУ него адрес " + me + ", а у принтера " + printer + ": похоже, он подключился к другому роутеру или усилителю." + sig;
        if (door == OPEN) return "Программа принтера не отвечает\nПринтер в сети и подключение принимает, но на вопросы молчит: занят или завис. Wi-Fi ни при чём." + sig;
        if (door == REFUSED) return "Программа принтера не работает\nПринтер в сети, но управление закрыто: программа упала или выключен режим LAN. Wi-Fi ни при чём." + sig;
        if (gate == OPEN || gate == REFUSED) return "Пропал сам принтер\nРоутер телефону отвечает, а принтера в сети нет. Телефон ни при чём." + sig;
        if (gate == SILENT) return "Телефон не достаёт до роутера\nWi-Fi включён, но роутер не отвечает: дело в Wi-Fi телефона, не в принтере." + sig;
        return "Принтер в сети не виден\n" + sig.trim();
    }

    /** Открыт ли порт: OPEN — да, REFUSED — устройство живо, но порт закрыт, SILENT — тишина. */
    private static int knock(Network n, String host, int port, int ms) {
        try (Socket s = new Socket()) {
            if (n != null) n.bindSocket(s);
            s.connect(new InetSocketAddress(host, port), ms);
            return OPEN;
        } catch (Throwable e) { return String.valueOf(e.getMessage()).toLowerCase(java.util.Locale.ROOT).contains("refused") ? REFUSED : SILENT; }
    }

    /** Проверить сейчас (до 5 секунд, не на экранном потоке). */
    static String now(Context c, String printer) {
        try {
            ConnectivityManager cm = c.getSystemService(ConnectivityManager.class);
            Network wifi = null; String me = "", gw = ""; int rssi = 0;
            String pre = printer.substring(0, printer.lastIndexOf('.') + 1);
            for (Network n : cm.getAllNetworks()) {
                NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                LinkProperties lp = cm.getLinkProperties(n);
                if (nc == null || lp == null || !nc.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) continue;
                for (LinkAddress la : lp.getLinkAddresses()) {
                    if (!(la.getAddress() instanceof Inet4Address) || me.startsWith(pre)) continue;
                    me = la.getAddress().getHostAddress(); wifi = n; gw = "";
                    for (RouteInfo r : lp.getRoutes()) if (r.isDefaultRoute() && r.getGateway() instanceof Inet4Address) gw = r.getGateway().getHostAddress();
                }
            }
            if (wifi == null) return verdict(false, "", printer, 0, UNKNOWN, UNKNOWN);
            try { rssi = ((WifiManager) c.getApplicationContext().getSystemService(Context.WIFI_SERVICE)).getConnectionInfo().getRssi(); } catch (Throwable ignored) { }
            if (rssi >= 0 || rssi < -120) rssi = 0;
            if (!me.startsWith(pre)) return verdict(true, me, printer, rssi, UNKNOWN, UNKNOWN);
            int door = knock(wifi, printer, 8898, 2000);
            if (door == SILENT) door = knock(wifi, printer, 8080, 1000);                 // камера: вдруг молчит только управление
            int gate = UNKNOWN;
            if (door == SILENT && !gw.isEmpty() && !gw.equals("0.0.0.0")) { gate = knock(wifi, gw, 80, 1000); if (gate == SILENT) gate = knock(wifi, gw, 53, 1000); }
            return verdict(true, me, printer, rssi, gate, door);
        } catch (Throwable e) { return ""; }
    }

    private NetCheck() { }
}
