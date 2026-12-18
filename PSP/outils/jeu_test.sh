#!/bin/bash
# jeu_test.sh DOSSIER : partie lancée (titre, intro), vue de départ, puis compteurs (START, SELECT, START)
D=$1; X="1:0x8:0.2"; for t in 5 6 7 8 9 10; do X="$X,$t:0x4000:0.15"; done
bash "$(dirname "$0")/tester.sh" $D "$X,14:0x8:0.2,14.6:0x1:0.2,15.2:0x8:0.2" "12:$D/depart.png,16.5:$D/compteurs.png" 17 >/dev/null
