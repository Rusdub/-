#!/bin/sh
# Экран-телевизор для Creator 5 Pro. НЕ прошивка: на принтер ничего не записывает.
# Заводской app_startup.sh сам запускает этот файл с флешки. Мы копируем программу в ОПЕРАТИВНУЮ
# память и отвечаем «1» — это значит «ничего не ставили», и принтер дальше включается как обычно.
# Выключил питание — от программы не осталось ничего.
[ "$(uname -m)" = mips ] || exit 1
[ "$1" = Creator5Pro ] || exit 1
SRC=${TV_SRC:-/mnt/tv}
T=
for d in /tmp /dev/shm /run; do
    grep -q "^[^ ]* $d tmpfs" /proc/mounts && { T=$d/c5tv; break; }
done
{ uname -r; grep -E "MemTotal|MemFree|MemAvailable" /proc/meminfo; grep tmpfs /proc/mounts; echo "память: ${T:-НЕТ}"; } > $SRC/otchet.txt 2>&1
[ -n "$T" ] || exit 1
FREE=$(sed -n 's/^MemAvailable: *\([0-9]*\).*/\1/p' /proc/meminfo)
[ "${FREE:-0}" -gt 60000 ] || { echo "мало памяти: $FREE" >> $SRC/otchet.txt; exit 1; }
rm -rf $T; mkdir -p $T || exit 1
cp $SRC/c5-tv $SRC/video.mjpeg $SRC/pokaz.sh $T/ || { rm -rf $T; exit 1; }
chmod a+x $T/c5-tv
sync
/bin/sh $T/pokaz.sh $T < /dev/null > $T/log.txt 2>&1 &
exit 1
