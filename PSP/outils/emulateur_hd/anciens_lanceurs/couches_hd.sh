#!/bin/bash
# couches_hd.sh : décor sans arme, et armes seules sur fond magenta
B="4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2"
cap(){ C=""; for t in ${1//,/ }; do C="$C,$t:$t.png"; done; echo "${C#,}"; }
un(){ FILS=2 ANISO=3 MUR=400 /tmp/w/jeu/lancer_hd.sh $1 /tmp/w/hd/$2 "$B$3" "$(cap $4)" $5 4; echo "FINI $2 $(date +%T)"; }
P=$(python3 - <<'P'
l=[]
for n in range(7):
    b=14.0+1.5*n
    if n: l.append('%.2f:0x10:0.06'%(b-.5))
    if n<6: l.append('%.2f:0x100:0.8'%(b+.1))
print(','+','.join(l))
P
)
( un sb c_marche "" 13.8,14.0,14.2,14.4,14.6,14.8,15.0,15.2,15.4 17; un sv c_vide "" 14.4 15 ) &
( un sk c_tombe "" 14.6,15.6,15.9,16.1,16.3,16.5,16.7,17.0,17.4 18 ) &
wait
un bs c_armes "$P" 14.0,14.8,15.5,16.3,17.0,17.8,18.5,19.3,20.0,20.8,21.5,22.3,23.0 24
echo TOUT_FINI
