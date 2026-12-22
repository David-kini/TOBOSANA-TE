#!/bin/bash
# Lance le jeu dans PPSSPP (sans écran) avec des appuis de touches programmés et prend des captures.
# tester.sh DOSSIER_CAPTURES "appuis" "captures" duree
set -e
PSP=$(cd "$(dirname "$0")/.." && pwd)
MS=${MS:-/tmp/ms};   # MS=dossier : plusieurs essais en parallèle
JEU=$MS/PSP/GAME/MAKILA
mkdir -p $JEU/data "$1"
[ -n "$KEEP_SAVE" ] || rm -rf $MS/PSP/SAVEDATA/MAKILA00000   # v1.2 : chaque test repart sans sauvegarde (KEEP_SAVE=1 pour la garder)
rm -rf $JEU/data; mkdir -p $JEU/data; cp ${EBOOT:-$PSP/src/EBOOT.PBP} $JEU/; cp ${DATA:-$PSP/data}/* $JEU/data/   # DATA=dossier : autre jeu de données (comparaisons avant/après)
timeout 600 /tmp/ppsspp/build/PPSSPPHeadless --memstick=$MS --press="$2" --screenshot-at="$3" --timeout-emulated=$4 --timeout-wall=550 $JEU/EBOOT.PBP 2>&1 | grep -v "^Screenshot" | tail -5
