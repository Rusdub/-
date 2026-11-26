package ru.tenimeni.app;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.OutputStream;

/**
 * Сохраняет файл в общую папку «Загрузки» (Download/<folder>) через MediaStore.
 * Работает на Android 10+ без разрешений. На Android 7–9 возвращает ошибку,
 * и приложение использует Capacitor Filesystem (Directory.ExternalStorage).
 */
@CapacitorPlugin(name = "Downloads")
public class DownloadsPlugin extends Plugin {

    @PluginMethod
    public void save(PluginCall call) {
        String filename = call.getString("filename");
        String data = call.getString("data");
        String mime = call.getString("mime", "application/octet-stream");
        String folder = call.getString("folder", "TenImeni");
        if (filename == null || data == null) { call.reject("filename и data обязательны"); return; }
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) { call.reject("MediaStore Downloads требует Android 10+", "UNSUPPORTED"); return; }
        try {
            byte[] bytes = Base64.decode(data, Base64.DEFAULT);
            ContentResolver resolver = getContext().getContentResolver();
            ContentValues values = new ContentValues();
            values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
            values.put(MediaStore.MediaColumns.MIME_TYPE, mime);
            values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/" + folder);
            values.put(MediaStore.MediaColumns.IS_PENDING, 1);
            Uri uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
            if (uri == null) { call.reject("Не удалось создать файл в «Загрузках»"); return; }
            try (OutputStream os = resolver.openOutputStream(uri)) {
                if (os == null) throw new Exception("Нет доступа к файлу");
                os.write(bytes);
            }
            values.clear();
            values.put(MediaStore.MediaColumns.IS_PENDING, 0);
            resolver.update(uri, values, null, null);
            JSObject ret = new JSObject();
            ret.put("uri", uri.toString());
            ret.put("path", Environment.DIRECTORY_DOWNLOADS + "/" + folder + "/" + filename);
            call.resolve(ret);
        } catch (Exception e) {
            call.reject("Ошибка записи: " + e.getMessage(), e);
        }
    }
}
