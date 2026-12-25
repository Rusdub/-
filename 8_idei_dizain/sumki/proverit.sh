# все проверки сразу: sh proverit.sh файл.gcode папка_логов место_башни(x0,x1,y0,y1)
P=$(cd $(dirname $0)/../../0_proverka; pwd); F=$1; D=$2; T=$3; mkdir -p $D; rm -f $D/*.log
(python3 -I $P/proverka.py $F > $D/proverka.log 2>&1) &
(for c in vozduh opora davit golovki shcheli; do python3 -I $P/$c.py $F > $D/$c.log 2>&1; done) &
(python3 -I $P/skleika.py $F $T 14 все свой > $D/skleika.log 2>&1; python3 -I $P/spaika.py $F 0.44 1 $T > $D/spaika.log 2>&1; python3 -I $P/kuski.py $F > $D/kuski.log 2>&1; python3 -I $P/prilet.py $F $T > $D/prilet.log 2>&1) &
wait; echo готово > $D/konec.log
