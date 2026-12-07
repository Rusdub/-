#!/bin/bash
# Нарезка на обычной Java с Linux-сборкой того же движка CuraEngine (что и в телефоне).
set -euo pipefail
cd "$(dirname "$0")"
T=$(mktemp -d)
ENGINE=${ENGINE:-/home/user/slicer_src/build_linux/CuraEngine}
javac -encoding UTF-8 -nowarn -cp json.jar -d $T ../src/app/c5print/MeshIO.java ../src/app/c5print/SliceJob.java ../src/app/c5print/ColorPlan.java ../src/app/c5print/Cavity.java ../src/app/c5print/Painter.java ../src/app/c5print/Colors.java ../src/app/c5print/ColorModels.java ../src/app/c5print/Meshopt.java ../src/app/c5print/Topo.java ../src/app/c5print/Subdiv.java ../src/app/c5print/Decimate.java ../src/app/c5print/MeshCut.java ../src/app/c5print/Split.java ../src/app/c5print/PaintEditor.java ../src/app/c5print/PrintPreview.java ../src/app/c5print/Agent.java ../src/app/c5print/AiWatch.java ../src/app/c5print/Item.java ../src/app/c5print/Scene.java ../src/app/c5print/Resume.java ../src/app/c5print/SliceInfo.java ../src/app/c5print/Gcode.java ../src/app/c5print/Insert.java ../src/app/c5print/Spectrum.java SpectrumTest.java SliceTest.java ColorTest.java PotTest.java ResumeTest.java GlbTest.java FineTest.java
java -Dstdout.encoding=UTF-8 -cp $T:json.jar SliceTest $ENGINE "$@"
if [ -n "${COLOR:-}" ]; then java -Dstdout.encoding=UTF-8 -cp $T:json.jar ColorTest $ENGINE $COLOR; fi
if [ -n "${POT:-}" ]; then java -Dstdout.encoding=UTF-8 -cp $T:json.jar PotTest $ENGINE $POT; fi
if [ -n "${RESUME:-}" ]; then java -Dstdout.encoding=UTF-8 -cp $T:json.jar ResumeTest $ENGINE $RESUME; fi
if [ -n "${GLB:-}" ]; then for g in $GLB; do java -Dstdout.encoding=UTF-8 -cp $T:json.jar GlbTest $g; done; fi
if [ -n "${SPECTRUM:-}" ]; then java -Dstdout.encoding=UTF-8 -cp $T:json.jar app.c5print.SpectrumTest $ENGINE; fi
if [ -n "${FINE:-}" ]; then java -Dstdout.encoding=UTF-8 -cp $T:json.jar FineTest $ENGINE $FINE; fi
