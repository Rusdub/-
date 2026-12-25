# все проверки: sh prov2.sh файл папка башня; proverka отдельно, она самая долгая
P=/home/user/-/0_proverka; F=$1; C=$2; T=$3; mkdir -p $C; rm -f $C/*
r() { n=$1; shift; python3 -I $P/$n.py "$@" > $C/$n.t 2>&1; mv $C/$n.t $C/$n.log; }
(r proverka $F) &
(r vozduh $F; r opora $F; r golovki $F; r shcheli $F) &
(r davit $F; r spaika $F fakt 1 $T; r skleika $F $T 14 все свой; r prilet $F $T; r kuski $F) &
wait; echo ok > $C/konec
