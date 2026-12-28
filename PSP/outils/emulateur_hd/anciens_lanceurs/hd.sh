#!/bin/bash
# hd.sh VARIANTE t1,t2,... [appuis en plus] : captures 1920x1088
C=""; m=0; for t in ${2//,/ }; do C="$C,$t:$t.png"; m=$t; done
FILS=2 ANISO=3 MUR=280 /tmp/w/jeu/lancer_hd.sh $1 /tmp/w/hd/$1 "4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2$3" "${C#,}" $(python3 -c "print(int($m+1.2))") 4
echo "FINI $1"
