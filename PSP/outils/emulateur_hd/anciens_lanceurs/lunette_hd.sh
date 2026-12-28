#!/bin/bash
B="4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2"
cap(){ C=""; for t in ${1//,/ }; do C="$C,$t:$t.png"; done; echo "${C#,}"; }
un(){ FILS=2 ANISO=3 MUR=400 /tmp/w/jeu/lancer_hd.sh $1 /tmp/w/hd/$2 "$B$3" "$(cap $4)" $5 4; echo "FINI $2 $(date +%T)"; }
un lu l_svd ",13.30:0x10:0.06,13.6:0x100:4" 14.2,14.5,14.8,15.1 16
un lu l_vss ",13.30:0x10:0.06,13.42:0x10:0.06,13.7:0x100:4" 14.4,14.8 16
