#!/bin/bash
# armes_hd.sh : toutes les vues de la maquette qui réagit (deux à la fois)
B="4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2"
cap(){ C=""; for t in ${1//,/ }; do C="$C,$t:$t.png"; done; echo "${C#,}"; }
un(){ # variante dossier appuis_en_plus instants duree
  FILS=2 ANISO=3 MUR=280 /tmp/w/jeu/lancer_hd.sh $1 /tmp/w/hd/$2 "$B$3" "$(cap $4)" $5 4; echo "FINI $2 $(date +%T)"; }
( un vh2 i_ak "" 13.8,14.0,14.2,14.4,14.6,14.8,15.0,15.2,15.4 17
  un vh2 i_vise ",13.4:0x100:4" 14.2,14.4,14.6,14.8 16
  P=""; for n in 1 2 3 4 5 6; do t=$(python3 -c "print(round(13.3+0.12*$n,2))"); P="$P,$t:0x10:0.06"; [ $((n%2)) = 1 ] && un vh2 i_arme$n "$P" 14.4 15; done ) &
( un vk2 i_tue "" 14.5,14.6,14.7,14.8,14.9,15.0,15.2,15.5,15.9 17
  P=""; for n in 1 2 3 4 5 6; do t=$(python3 -c "print(round(13.3+0.12*$n,2))"); P="$P,$t:0x10:0.06"; [ $((n%2)) = 0 ] && un vh2 i_arme$n "$P" 14.4 15; done ) &
wait; echo TOUT_FINI
