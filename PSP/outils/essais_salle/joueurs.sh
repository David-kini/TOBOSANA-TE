#!/bin/bash
# Un joueur en ligne dans PPSSPP, sur la machine virtuelle mkN de reseau_local.sh : joueurs.sh N DOSSIER_CAPTURES "appuis" "captures" durée
# EBOOT = version à essayer (make DEFS=-DTEST_LIGNE pour le pilote automatique). La carte mémoire /tmp/ms_ligne/N est gardée ; mesures dans son fichier ligne.txt.
set -e
N=$1; PSP=$(cd "$(dirname "$0")/../.." && pwd); MS=/tmp/ms_ligne/$N; JEU=$MS/PSP/GAME/MAKILA
mkdir -p $JEU "$2"; [ -d $JEU/data ] && [ ! -L $JEU/data ] || ln -sfn $PSP/data $JEU/data;   # un vrai dossier data déjà là (jeu sans les villes) est gardé
cp --remove-destination ${EBOOT:-$PSP/src/EBOOT.PBP} $JEU/EBOOT.PBP; rm -f $MS/ligne.txt
MK_TEMPS_REEL=1 timeout ${MUR:-110} ip netns exec mk$N /tmp/ppsspp/build/PPSSPPHeadless --memstick=$MS --press="$3" --screenshot-at="$4" --timeout-emulated=$5 --timeout-wall=550 $JEU/EBOOT.PBP 2>&1 | grep -v "^Screenshot" | tail -${LIGNES:-4}
