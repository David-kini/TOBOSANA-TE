#!/bin/bash
# livrer_leger.sh DOSSIER [ADRESSE ...] : prépare le jeu sans les villes téléchargeables, et les fichiers à mettre en ligne.
#   DOSSIER/MAKILA            le jeu : tout data/ sauf les fichiers des contenus « ville_... » et les cartes d'essai
#   DOSSIER/MAKILA_PSP.zip    le même, compressé
#   DOSSIER/en_ligne          à déposer dans la Release « contenus » : catalog.json et tous les fichiers
# ADRESSE : serveur des contenus (deux au plus), écrit dans data/contenus.cfg. Ne met rien en ligne.
set -e
D=$(realpath -m "$1"); shift; cd "$(dirname "$0")/.."; [ -f src/EBOOT.PBP ] || { echo "compiler d'abord src/"; exit 1; }
python3 outils/contenus.py construire "$D/en_ligne"
rm -rf "$D/MAKILA" "$D/MAKILA_PSP.zip"; mkdir -p "$D/MAKILA/data"; cp src/EBOOT.PBP LICENCE.txt CREDITS.txt "$D/MAKILA/"; cp outils/sons_libres/CREDITS_SONS.md "$D/MAKILA/CREDITS_SONS.txt"; cp data/* "$D/MAKILA/data/"
rm -f "$D"/MAKILA/data/{essai_maison,pack01,pack02,pack03}.mkw
for v in contenus/sources/cartes/ville_*; do v=${v##*/ville_}; rm -f "$D/MAKILA/data/$v.mkw" "$D/MAKILA/data/${v}_feux.bin" "$D/MAKILA/data/${v}_voies.bin"; done
cp "$D/en_ligne/catalog.json" "$D/MAKILA/data/catalogue_depart.json"
for a in "$@"; do echo "serveur=$a" >> "$D/MAKILA/data/contenus.cfg"; done
(cd "$D" && zip -q -9 -r MAKILA_PSP.zip MAKILA && unzip -tq MAKILA_PSP.zip); ls -l "$D/MAKILA_PSP.zip"
