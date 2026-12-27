#!/bin/bash
# Связь телефон ↔ мост: bash run.sh [файл.gcode]. Три части идут разом, около 1,5 минуты.
cd "$(dirname "$0")"; export TD=${TD:-$(mktemp -d)}; R=../../src/app/c5print; J=$PWD/../json.jar; unset JAVA_TOOL_OPTIONS
mkdir -p $TD/{new,old,os,a/server,a/client,b/server,b/client,c/server,c/client,d/server,d/client,e/server,e/client}
javac -encoding UTF-8 -nowarn -cp $J -d $TD/new $R/{Relay,CameraHub,FfClient}.java Side.java Chaos.java Test.java 2>&1 | grep -v "^Note" 
git show 6c9564d:../../src/app/c5print/Relay.java > $TD/os/Relay.java && javac -encoding UTF-8 -nowarn -cp $J -d $TD/old $TD/os/Relay.java $R/{CameraHub,FfClient}.java Side.java 2>&1 | grep -v "^Note"
for x in a b c d e; do if [ -n "$1" ]; then cp "$1" $TD/$x/f.gcode; else head -c 2500000 /dev/urandom | od -An -tx1 | head -c 5000000 > $TD/$x/f.gcode; fi; head -c 300000 $TD/$x/f.gcode > $TD/$x/m.gcode; done
i=0; for x in a:svyaz b:fail c:sovmest e:kamera ${STARYI:+d:staryi}; do TD=$TD/${x%%:*} java -Dstdout.encoding=UTF-8 -Dfile.encoding=UTF-8 -cp $TD/new:$J Test $TD/new:$J $TD/old:$J ${x#*:} $((19000 + i)) > $TD/$x.log 2>&1 & i=$((i + 11)); done; wait
cat $TD/*.log; [ -n "$KEEP" ] || rm -rf $TD
