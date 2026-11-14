#!/bin/bash
# Сборка APK без Gradle: aapt2 → javac → d8 → zipalign → apksigner.
# Нужны: JDK 17+, Android SDK (ANDROID_HOME) с platforms;android-34 и build-tools;35.0.0.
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
cat > $B/gen/app/c5print/Defaults.java <<J
package app.c5print;
final class Defaults { static final String IP = "$IP"; static final String SERIAL = "$SERIAL"; }
J
"$BT/aapt2" compile --dir res -o $B/res.zip
"$BT/aapt2" link -o $B/base.apk -I "$JAR" --manifest AndroidManifest.xml $B/res.zip
javac -encoding UTF-8 -nowarn -source 11 -target 11 -classpath "$JAR" -d $B/classes src/app/c5print/*.java $B/gen/app/c5print/*.java
"$BT/d8" --release --min-api 24 --lib "$JAR" --output $B/dex $(find $B/classes -name '*.class')
cp $B/base.apk $B/unsigned.apk
(cd $B/dex && zip -q ../unsigned.apk classes.dex)
"$BT/zipalign" -f 4 $B/unsigned.apk $B/aligned.apk
KS="${KEYSTORE:-$HOME/.c5print.keystore}"
[ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass c5print -keypass c5print -alias c5 -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=c5print" >/dev/null 2>&1
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:c5print --key-pass pass:c5print --out out/PechatC5.apk $B/aligned.apk
"$BT/apksigner" verify out/PechatC5.apk && ls -la out/PechatC5.apk
