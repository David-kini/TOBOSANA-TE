#!/bin/bash
# Un essai du menu de téléchargement dans PPSSPP : essai.sh DOSSIER_CAPTURES "appuis" "captures" durée
# MS = carte mémoire d'essai (gardée d'un essai à l'autre : « redémarrage du jeu »), EBOOT = version à essayer, SERVEURS = adresses séparées par des espaces.
set -e
PSP=$(cd "$(dirname "$0")/../.." && pwd); MS=${MS:-/tmp/ms_dl}; JEU=$MS/PSP/GAME/MAKILA
mkdir -p $JEU "$1"; [ -d $JEU/data ] || cp -r $PSP/data $JEU/data
cp --remove-destination ${EBOOT:-$PSP/src/EBOOT.PBP} $JEU/EBOOT.PBP
rm -f $JEU/data/contenus.cfg; for s in ${SERVEURS-http://127.0.0.1:8123}; do echo "serveur=$s" >> $JEU/data/contenus.cfg; done
timeout ${MUR:-85} /tmp/ppsspp/build/PPSSPPHeadless --memstick=$MS --press="$2" --screenshot-at="$3" --timeout-emulated=$4 --timeout-wall=550 $JEU/EBOOT.PBP 2>&1 | grep -v "^Screenshot" | tail -${LIGNES:-3}
