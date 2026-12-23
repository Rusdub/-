for q in "sloi 8" "kapli_3 14" "kapli_4 14"; do set -- $q
./r.sh $1.bin f_$1_p.ppm 760 1120 $2 poln; ./r.sh $1.bin f_$1_g.ppm 760 470 $2 glaz; ./r.sh $1.bin f_$1_b.ppm 760 470 $2 bok; done; echo gotovo
