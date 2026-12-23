#!/bin/bash
# m23_machette.sh : reconstruit le combattant du M23 à la machette (23/12) : data/m23_machette{,_moyen,_loin}.mkm
# Le modèle est m23_v10 (même tenue) avec la machette du jeu à la place du fusil ; animations : clips_machette.py. Les m23*.mkm d'origine ne changent pas.
# Prérequis : m23_v10.glb (dossier SOURCES_V10, hors dépôt, lourd), node_modules (gltf-transform, meshoptimizer) dans /tmp/gt
set -e
O=$(cd "$(dirname "$0")" && pwd); D=$O/../data; S=${SOURCES_V10:-/mnt/project-files/psp/sources_v10}; GT=${GT:-/tmp/gt}; T=$(mktemp -d)
cp $S/m23_v10.glb $T/m.glb; cp $O/greffer_arme.mjs $O/simplifier_glb.mjs $GT/; cd $GT
node greffer_arme.mjs $T/m.glb $O/../../ASSETS/models/armes/machette/machette_legere.glb $T/mm.glb machette 0.4
python3 $O/clips_machette.py $T/mm.glb $T/c.glb
node simplifier_glb.mjs $T/c.glb $T/c_moyen.glb 0.5 0.01 non & node simplifier_glb.mjs $T/c.glb $T/c_loin.glb 0.25 0.04 non & wait
for v in "" _moyen _loin; do python3 $O/glb_vers_psp.py $T/c$v.glb $D/m23_machette$v.mkm --tex-psp 128 --ips 15 --clips mach_attente,mach_marche,mach_course,mach_coup,HitReaction,Death; done
rm -rf $T
