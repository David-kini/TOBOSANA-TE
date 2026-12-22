#!/bin/bash
# personnages_v12.sh : v1.6, comme personnages_v11.sh, épaules détendues et veste ramenée à la peau (options --epaules et --carrure) ; les _v11 restent à côté
# Entrées : patrick_v10.glb (dossier SOURCES_V10, hors dépôt, lourd), modeles_sources/soldat.glb ; outils : python3, gltf-transform (/tmp/gt)
set -e
cd "$(dirname "$(readlink -f "$0")")"; PSP=$(readlink -f ..); D=$PSP/data; T=$(mktemp -d); GT=${GT:-/tmp/gt}; S=${SOURCES_V10:-/mnt/project-files/psp/sources_v10}
CL="--col --epaules 0.9 --carrure --tex-psp 128 --clips debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death"; PAT="--variante patrick --textures-dir $PSP/../ASSETS/textures/soldats --ips 10"
cp $S/patrick_v10.glb $T/p.glb; python3 fardc_glb.py $PSP/modeles_sources/soldat.glb $T/f.glb --textures-dir $PSP/../ASSETS/textures/soldats
cp simplifier_glb.mjs $GT/; cd $GT
node simplifier_glb.mjs $T/p.glb $T/pm.glb 0.5 0.01 non & node simplifier_glb.mjs $T/p.glb $T/pl.glb 0.25 0.04 non & node simplifier_glb.mjs $T/f.glb $T/fl.glb 0.3 0.04 & wait
cd $PSP/outils
python3 glb_vers_psp.py $T/p.glb $D/patrick_v12.mkm $CL $PAT & python3 glb_vers_psp.py $T/pm.glb $D/patrick_v12_moyen.mkm $CL $PAT & python3 glb_vers_psp.py $T/pl.glb $D/patrick_v12_loin.mkm $CL $PAT & wait
python3 glb_vers_psp.py $T/f.glb $D/fardc_v12.mkm $CL & python3 glb_vers_psp.py $T/fl.glb $D/fardc_v12_loin.mkm $CL & wait
rm -rf $T
