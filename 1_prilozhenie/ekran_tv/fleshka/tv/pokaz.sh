#!/bin/sh
# Работает из оперативной памяти: дождаться заводского экрана, показать ролик, потом ждать картинку по Wi-Fi.
T=$1; cd $T || exit 1
n=0; while [ $n -lt 60 ]; do ps | grep -v grep | grep -q firmwareExe && break; sleep 2; n=$((n+1)); done
sleep ${TV_WAIT:-45}
./c5-tv -f video.mjpeg -r 15
rm -f video.mjpeg
# отчёт на флешку, если она ещё вставлена
mkdir -p m
for d in /dev/sda1 /dev/sda; do
    [ -e $d ] && mount -t vfat -o codepage=936,iocharset=utf8 $d m 2>/dev/null && { cat log.txt >> m/tv/otchet.txt; sync; umount m; break; }
done
exec ./c5-tv -l 8099
