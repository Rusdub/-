#!/bin/bash
# Сборка APK без Gradle: aapt2 → javac → d8 → zipalign → apksigner.
# Нужны: JDK 17+, Android SDK (ANDROID_HOME) с platforms;android-34 и build-tools;35.0.0.
# VARIANT=main (по умолчанию) — приложение для телефона; VARIANT=bridge — «Печать C5 Мост» для домашнего устройства.
# Необязательный файл local.properties (в git не попадает): ip=..., serial=... — подставятся в настройки по умолчанию.
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-$HOME/android-sdk}"
BT="$SDK/build-tools/35.0.0"; JAR="$SDK/platforms/android-34/android.jar"
B=build; rm -rf $B; mkdir -p $B/gen/app/c5print $B/classes $B/dex out
IP=""; SERIAL=""
if [ -f local.properties ]; then
  IP=$(grep -E '^ip=' local.properties | cut -d= -f2- || true); SERIAL=$(grep -E '^serial=' local.properties | cut -d= -f2- || true)
fi
VARIANT="${VARIANT:-main}"
MANIFEST=AndroidManifest.xml; OUTNAME=PechatC5.apk; BRIDGE=false
if [ "$VARIANT" = bridge ]; then MANIFEST=AndroidManifest.bridge.xml; OUTNAME=PechatC5_Most.apk; BRIDGE=true; fi
# VARIANT=most — «C5 Мост»: лёгкое отдельное приложение для старого телефона у принтера (камера, микрофон, фонарик, связь вне дома).
SRCS="src/app/c5print/*.java src_$VARIANT/app/c5print/*.java"; ASSETS="-A assets"
if [ "$VARIANT" = most ]; then MANIFEST=AndroidManifest.most.xml; OUTNAME=C5_Most.apk; SRCS="src/app/c5print/Relay.java src/app/c5print/CameraHub.java src/app/c5print/FfClient.java src_most/app/c5print/*.java"; ASSETS=""; fi
cat > $B/gen/app/c5print/Defaults.java <<J
package app.c5print;
final class Defaults { static final String IP = "$IP"; static final String SERIAL = "$SERIAL"; static final boolean BRIDGE = $BRIDGE; }
J
"$BT/aapt2" compile --dir res -o $B/res.zip
"$BT/aapt2" link -o $B/base.apk -I "$JAR" --manifest $MANIFEST $ASSETS $B/res.zip
LIBS=$(ls libs/*.jar 2>/dev/null | tr '\n' ':')
javac -encoding UTF-8 -nowarn -source 11 -target 11 -classpath "$JAR:$LIBS" -d $B/classes $SRCS $B/gen/app/c5print/*.java
"$BT/d8" --release --min-api 24 --lib "$JAR" --output $B/dex $(find $B/classes -name '*.class') libs/*.jar
cp $B/base.apk $B/unsigned.apk
(cd $B/dex && zip -q ../unsigned.apk classes.dex)
# Движок нарезки CuraEngine (arm64) — как «библиотека», чтобы Android распаковал его в папку, откуда разрешён запуск.
if [ "$VARIANT" != most ] && [ -f native/arm64-v8a/libcuraengine.so ]; then mkdir -p $B/apklib/lib && cp -r native/arm64-v8a $B/apklib/lib/ && (cd $B/apklib && zip -q ../unsigned.apk lib/arm64-v8a/libcuraengine.so); fi
"$BT/zipalign" -f 4 $B/unsigned.apk $B/aligned.apk
KS="${KEYSTORE:-$(pwd)/keys/c5print.keystore}"   # ключ хранится в репозитории — не теряется при смене сервера
[ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass c5print -keypass c5print -alias c5 -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=c5print" >/dev/null 2>&1
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:c5print --key-pass pass:c5print --out out/$OUTNAME $B/aligned.apk
"$BT/apksigner" verify out/$OUTNAME && ls -la out/$OUTNAME
