#!/bin/bash
# ИИ-агент, доп. камера (RTSP, QR) — на обычной Java с имитациями Claude и камеры.
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d); J=${ANDROID_HOME:-/home/user/android-sdk}/platforms/android-34/android.jar
ENGINE=${ENGINE:-/home/user/slicer_src/build_linux/CuraEngine}
mkdir -p build/gen/app/c5print
[ -f build/gen/app/c5print/Defaults.java ] || echo 'package app.c5print; final class Defaults { static final String IP = ""; static final String SERIAL = ""; static final boolean BRIDGE = false; }' > build/gen/app/c5print/Defaults.java
javac -encoding UTF-8 -nowarn -cp $J:test/json.jar:libs/zxing-core-3.5.3.jar -d $T src/app/c5print/*.java build/gen/app/c5print/Defaults.java src_main/app/c5print/*.java test/app/c5print/*.java test/RtspTest.java 2>&1 | grep -v "^Note" || true
CP=$T:test/json.jar:libs/zxing-core-3.5.3.jar:$J
java -Dstdout.encoding=UTF-8 -cp $CP app.c5print.QrTest
python3 test/mock_rtsp.py 18554 & R=$!; python3 test/mock_claude.py 18777 & C=$!; trap "kill $R $C" EXIT; sleep 1
java -Dstdout.encoding=UTF-8 -cp $CP RtspTest 18554
java -Dstdout.encoding=UTF-8 -cp $CP app.c5print.AgentTest $ENGINE "$1" "$2" 18777
# редактор покраски и доводка — на модели с рельефной лентой
java -Dstdout.encoding=UTF-8 -cp $CP app.c5print.EditTest test/relief_test.3mf
java -Dstdout.encoding=UTF-8 -cp $CP app.c5print.V53Test test/relief_test.3mf
