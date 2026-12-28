#!/bin/bash
# serie.sh VARIANTE debut fin pas [appuis en plus] : une capture tous les « pas » secondes
C=""; for t in $(seq $2 $4 $3); do C="$C,$t:$(printf %05.1f $t).png"; done
MUR=230 /tmp/w/jeu/lancer.sh $1 /tmp/w/vues/$1$6 "4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2$5" "${C#,}" $(($(printf %.0f $3)+1)) software
