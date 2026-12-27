#!/bin/bash
# livrer_leger.sh DOSSIER [ADRESSE ...] : prépare le jeu sans les villes téléchargeables, et les fichiers à mettre en ligne.
#   DOSSIER/MAKILA            le jeu : tout data/ sauf les fichiers des contenus « ville_... » et les cartes d'essai
#   DOSSIER/MAKILA_PSP.zip    le même, compressé
#   DOSSIER/MAKILA_PSP_complet.zip   la version complète, même jeu : toutes les villes, et tous les contenus en ligne déjà fournis (data/livre/)
#   DOSSIER/en_ligne          à déposer dans la Release « contenus » : catalog.json et tous les fichiers
# ADRESSE : serveur des contenus (deux au plus), écrit dans data/contenus.cfg. Ne met rien en ligne.
set -e
D=$(realpath -m "$1"); shift; cd "$(dirname "$0")/.."; [ -f src/EBOOT.PBP ] || { echo "compiler d'abord src/"; exit 1; }
python3 outils/contenus.py construire "$D/en_ligne"
rm -rf "$D/MAKILA" "$D/MAKILA_PSP.zip"; mkdir -p "$D/MAKILA/data"; cp src/EBOOT.PBP LICENCE.txt CREDITS.txt "$D/MAKILA/"; cp outils/sons_libres/CREDITS_SONS.md "$D/MAKILA/CREDITS_SONS.txt"; cp data/* "$D/MAKILA/data/"
rm -f "$D"/MAKILA/data/{essai_maison,pack01,pack02,pack03,kibati}.mkw "$D"/MAKILA/data/kibati_feux.bin   # kibati : ancienne carte de la bataille, gardée dans le dépôt
if [ -f data/soldats.bin ] && [ -f data/visages.bin ]; then rm -f "$D"/MAKILA/data/{fardc,m23,pilote_m23}*.mkm "$D/MAKILA/data/mwamba_fin.mkm"; fi   # soldats d'avant : remplacés par ces deux fichiers, gardés dans le dépôt
for v in contenus/sources/cartes/ville_*; do v=${v##*/ville_}; rm -f "$D/MAKILA/data/$v.mkw" "$D/MAKILA/data/${v}_feux.bin" "$D/MAKILA/data/${v}_voies.bin"; done
cp "$D/en_ligne/catalog.json" "$D/MAKILA/data/catalogue_depart.json"
for a in "$@"; do echo "serveur=$a" >> "$D/MAKILA/data/contenus.cfg"; done
(cd "$D" && zip -q -9 -r MAKILA_PSP.zip MAKILA && unzip -tq MAKILA_PSP.zip); ls -l "$D/MAKILA_PSP.zip"

# version complète : la légère, plus les villes dans data/ et les autres contenus dans data/livre/ (lecture seule ; les nouveautés se téléchargent comme dans la légère)
C="$D/complet"; rm -rf "$C" "$D/MAKILA_PSP_complet.zip"; mkdir -p "$C"; cp -r "$D/MAKILA" "$C/"
for v in contenus/sources/cartes/ville_*; do v=${v##*/ville_}; for f in "$v.mkw" "${v}_feux.bin" "${v}_voies.bin"; do if [ -f "data/$f" ]; then cp "data/$f" "$C/MAKILA/data/"; fi; done; done
python3 - "$D/en_ligne" "$C/MAKILA/data/livre" <<'P'
import hashlib, json, os, sys, zlib
src, dst = sys.argv[1:]; os.makedirs(dst); liste = []
for c in json.load(open(src + '/catalog.json'))['contenus']:
    if c['id'].startswith('ville_') or not c.get('actif', True): continue
    a, b = map(int, c['version'].split('.')); v = a * 1000 + b
    brut = open(src + '/' + c['manifeste']['url'], 'rb').read(); m = json.loads(brut); liste.append({'id': c['id'], 'version': v, 'precedent': 0, 'active': 0})
    open(f"{dst}/{c['id']}@{v}.json", 'wb').write(brut)
    for f in m['fichiers']:
        o = open(src + '/' + f['url'], 'rb').read()
        if hashlib.sha256(o).hexdigest() != f['sha256']: o = zlib.decompress(o)
        assert hashlib.sha256(o).hexdigest() == f['sha256'], f; open(dst + '/' + f['sha256'], 'wb').write(o)
json.dump({'contenus': liste, 'format': 1}, open(dst + '/installes.json', 'w')); print(len(liste), 'contenus fournis')
P
(cd "$C" && zip -q -9 -r ../MAKILA_PSP_complet.zip MAKILA && unzip -tq ../MAKILA_PSP_complet.zip); ls -l "$D/MAKILA_PSP_complet.zip"
