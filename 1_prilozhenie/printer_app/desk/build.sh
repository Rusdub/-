#!/bin/bash
# Сборка «Печать C5 Мост» для ноутбука с Windows: Java-программа + своя маленькая Java (jlink) + CuraEngine.exe + профили.
# Нужны: JDK 21, Windows-JDK 21 (папка с jmods) в WINJDK, CuraEngine.exe в ENGINE_EXE.
set -euo pipefail
cd "$(dirname "$0")"
WINJDK=${WINJDK:-/home/user/win/jdk-21.0.5+11}
ENGINE_EXE=${ENGINE_EXE:-/home/user/slicer_src/build_win/CuraEngine.stripped.exe}
B=build; rm -rf $B; mkdir -p $B/classes $B/pkg/app
S=../src/app/c5print
javac -encoding UTF-8 -nowarn --release 21 -cp ../test/json.jar -d $B/classes \
  $S/Agent.java $S/AiWatch.java $S/CameraHub.java $S/Relay.java $S/Cavity.java $S/Colors.java $S/ColorModels.java $S/Meshopt.java $S/Topo.java $S/Subdiv.java $S/Decimate.java $S/MeshCut.java $S/Split.java $S/TempFix.java $S/ToolTimeline.java $S/ColorPlan.java $S/FfClient.java $S/Gcode.java $S/Item.java $S/Insert.java \
  $S/Materials.java $S/MeshIO.java $S/Painter.java $S/PrintJob.java $S/Resume.java $S/Rtsp.java $S/Scene.java $S/SliceInfo.java $S/SliceJob.java \
  ../src_bridge/app/c5print/Telegram.java src/app/c5print/DeskBridge.java
(cd $B/classes && unzip -q -o ../../../test/json.jar -x 'META-INF/*')
printf 'Main-Class: app.c5print.DeskBridge\n' > $B/manifest.txt
jar cfm $B/pkg/app/most.jar $B/manifest.txt -C $B/classes .
cp ../assets/slicer/pack.json $B/pkg/app/pack.json
cp "$ENGINE_EXE" $B/pkg/app/CuraEngine.exe
jlink --module-path "$WINJDK/jmods" --add-modules java.base,java.net.http,java.xml,java.logging,jdk.httpserver,jdk.crypto.ec,java.naming \
  --strip-debug --no-header-files --no-man-pages --compress=zip-6 --output $B/pkg/app/runtime 2>&1 | grep -v JAVA_TOOL || true
cp win/most.ps1 win/Start_Most.cmd win/README.txt $B/pkg/
mkdir -p out && rm -f out/PechatC5_Most_Windows.zip
(cd $B/pkg && zip -qr -9 ../../out/PechatC5_Most_Windows.zip .)
ls -la out/PechatC5_Most_Windows.zip
