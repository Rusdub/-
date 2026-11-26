/* Сохранение в «Загрузки» и «Поделиться». На Android — Capacitor; в браузере — обычное скачивание. */
import { Capacitor, registerPlugin } from '@capacitor/core';
import { Filesystem, Directory } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';

// Маленький нативный плагин (android/app/src/main/java/.../DownloadsPlugin.java):
// Android 10+ пишет в общую папку «Загрузки» через MediaStore.
const Downloads = registerPlugin('Downloads');
export const isNative = () => Capacitor.isNativePlatform();

export function toBase64(u8) {
  let s = '';
  const CH = 0x8000;
  for (let i = 0; i < u8.length; i += CH) s += String.fromCharCode.apply(null, u8.subarray(i, i + CH));
  return btoa(s);
}

const FOLDER = 'TenImeni';

/** files: [{name, data: Uint8Array, mime}] → { where, uris } */
export async function saveToDownloads(files) {
  if (!isNative()) {
    for (const f of files) {
      const url = URL.createObjectURL(new Blob([f.data], { type: f.mime || 'application/octet-stream' }));
      const a = document.createElement('a'); a.href = url; a.download = f.name; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    }
    return { where: 'папку загрузок браузера', uris: [] };
  }
  const uris = [];
  // 1) Android 10+: MediaStore → Загрузки/TenImeni
  try {
    for (const f of files) {
      const r = await Downloads.save({ filename: f.name, data: toBase64(f.data), mime: f.mime || 'application/octet-stream', folder: FOLDER });
      uris.push(r.uri);
    }
    return { where: `Загрузки/${FOLDER}`, uris };
  } catch (e) { console.warn('MediaStore:', e); }
  // 2) Android 7–9: Capacitor Filesystem → /Download/TenImeni (нужно разрешение на запись)
  try {
    try { const st = await Filesystem.checkPermissions(); if (st.publicStorage !== 'granted') await Filesystem.requestPermissions(); } catch (e) { /* */ }
    for (const f of files) {
      const r = await Filesystem.writeFile({ path: `Download/${FOLDER}/${f.name}`, data: toBase64(f.data), directory: Directory.ExternalStorage, recursive: true });
      uris.push(r.uri);
    }
    return { where: `Загрузки/${FOLDER}`, uris };
  } catch (e) { console.warn('ExternalStorage:', e); }
  // 3) запасной путь: файл в кэше + системное «Поделиться» (можно выбрать «Сохранить в Загрузки»)
  const cached = await writeCache(files);
  await Share.share({ title: 'Сохранить STL', files: cached, dialogTitle: 'Сохранить STL' });
  return { where: 'выбранное место', uris: cached };
}

async function writeCache(files) {
  const out = [];
  for (const f of files) {
    const r = await Filesystem.writeFile({ path: `share/${f.name}`, data: toBase64(f.data), directory: Directory.Cache, recursive: true });
    out.push(r.uri);
  }
  return out;
}

/** Поделиться: картинка тени + STL */
export async function shareFiles(files, text) {
  if (!isNative()) {
    const fl = files.map(f => new File([f.data], f.name, { type: f.mime }));
    if (navigator.canShare && navigator.canShare({ files: fl })) { await navigator.share({ files: fl, title: 'Тень Имени', text }); return true; }
    await saveToDownloads(files); return false;
  }
  const uris = await writeCache(files);
  await Share.share({ title: 'Тень Имени', text, files: uris, dialogTitle: 'Поделиться' });
  return true;
}

export function dataUrlToBytes(url) {
  const b = atob(url.split(',')[1]); const u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
  return u;
}
