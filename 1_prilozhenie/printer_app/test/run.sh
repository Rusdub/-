#!/bin/bash
# Проверка клиента на обычной Java против имитации принтера (без телефона и без принтера).
set -euo pipefail
cd "$(dirname "$0")"
T=$(mktemp -d); PORT=18898
[ -f json.jar ] || curl -sSL -o json.jar https://repo.maven.apache.org/maven2/org/json/json/20240303/json-20240303.jar
javac -encoding UTF-8 -nowarn -cp json.jar -sourcepath ../src -d $T ../src/app/c5print/FfClient.java ../src/app/c5print/SliceInfo.java ../src/app/c5print/CameraHub.java ../src/app/c5print/Relay.java ../src/app/c5print/AiWatch.java ../src/app/c5print/Gcode.java ../src_bridge/app/c5print/Telegram.java ../src/app/c5print/BedCheck.java ../src/app/c5print/{PrintJob,CopyCheck,ToolTimeline}.java ../src/app/c5print/Materials.java ClientTest.java KopiyaTest.java KonecTest.java
python3 mock_printer.py $PORT & M=$!; trap "kill $M" EXIT; sleep 1
java -Dstdout.encoding=UTF-8 -cp $T:json.jar ClientTest $PORT ${GCODE:-}
curl -s -X POST -d '{"serialNumber":"SNTEST0000001","checkCode":"AbCd1234"}' http://127.0.0.1:$PORT/_state | python3 -c "
import sys,json; s=json.load(sys.stdin); up=[l for l in s['log'] if l[0]=='upload']; pr=[l for l in s['log'] if l[0]=='print']
print('  нагрев на принтере:', s.get('temps')); print('  сервер: загрузка printNow =',up[0][1],'| привязки в загрузке =',up[0][2],'| запуск с привязками =',[(m['toolId'],m['slotId']) for m in pr[0][1]['materialMappings']], '| выравнивание =',pr[0][1]['levelingBeforePrint'])"
# Кто виноват в обрыве связи (02.01.2027): только слова, сеть проверяет сам телефон
if [ -f "${ANDROID_HOME:-$HOME/android-sdk}/platforms/android-34/android.jar" ]; then
  javac -encoding UTF-8 -nowarn -cp "${ANDROID_HOME:-$HOME/android-sdk}/platforms/android-34/android.jar" -d $T ../src/app/c5print/NetCheck.java NetCheckTest.java
  java -Dstdout.encoding=UTF-8 -cp $T app.c5print.NetCheckTest
fi
# Концовка нарезки (02.01.2027): «втянуть 1,2 мм», а не всю нить
java -Dstdout.encoding=UTF-8 -cp $T:json.jar app.c5print.KonecTest ../assets/slicer/pack.json "$(ls ../../../9_instrumenty/kryuchok_truba/Veshalka_2_kryuchka*.gcode | head -1)" "$(ls ../../../2_svetilniki/lampy_10/*Balbal*legkii_v2_3zhelt*.gcode | head -1)"
# Обрезанная копия на принтере (02.01.2027): файлы печати можно перечислить через пробел в KOPIYA
java -Dstdout.encoding=UTF-8 -cp $T:json.jar app.c5print.KopiyaTest ${KOPIYA:-$(ls -S ../../../2_svetilniki/lampy_10/*Balbal*legkii_v2_3zhelt*.gcode | head -1)} | cut -c1-330
