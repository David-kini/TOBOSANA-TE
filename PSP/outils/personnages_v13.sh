#!/bin/bash
# personnages_v13.sh : reconstruit le nouveau Patrick (22/12/2026) : data/patrick_v13{,_moyen,_loin}.mkm et les bras à la 1re personne
# (data/bras_v13.mkm, bras_machette_v13.mkm, bras_grenade_v13.mkm). Les anciens fichiers restent : le jeu y revient si un _v13 manque.
# Prérequis : bpy dans /tmp/bpyenv, node_modules (gltf-transform, meshoptimizer) dans /tmp/gt ; sources RIG, SOLDAT, PEAU (voir patrick_v13.py)
set -e
O=$(cd "$(dirname "$0")" && pwd); D=$O/../data; A=$O/../../ASSETS/models/armes; T=${TRAVAIL:-/tmp/patrick_v13}; PY=${PY:-python3}; BPY=${BPY:-/tmp/bpyenv/bin/python}
mkdir -p $T/corps $T/bras; cp $O/simplifier_glb.mjs $O/greffer_ak.mjs $O/greffer_arme.mjs $O/grenade_glb.mjs /tmp/gt/
CORPS=debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death
# 1. corps entier, puis versions moyenne (9 à 16 m) et éloignée
TRAVAIL=$T/corps CLIPS=$CORPS $BPY $O/blender/patrick_v13.py -- $T/patrick.glb psp
cd /tmp/gt; node simplifier_glb.mjs $T/patrick.glb $T/patrick_moyen.glb 0.5 0.01 non; node simplifier_glb.mjs $T/patrick.glb $T/patrick_loin.glb 0.25 0.04 non
for v in "" _moyen _loin; do $PY $O/glb_vers_psp.py $T/patrick$v.glb $D/patrick_v13$v.mkm --influences 4 --epaules 0.9 --tex-psp 256 --tex-natif --ips 10 --clips $CORPS; done
# 2. mains et manches plus fines pour la 1re personne, avec les trois armes
TRAVAIL=$T/bras MAINS=3600 HAUT=5200 CLIPS=debout_tir,debout_changer_arme,debout_machette $BPY $O/blender/patrick_v13.py -- $T/bras.glb psp
node grenade_glb.mjs $T/grenade.glb
node greffer_ak.mjs $T/bras.glb $A/fusil/fusil_ak_detaille.glb $T/bras_ak.glb 0.15
node greffer_arme.mjs $T/bras.glb $A/machette/machette_legere.glb $T/bras_machette.glb machette_fps 0.5
node greffer_arme.mjs $T/bras.glb $T/grenade.glb $T/bras_grenade.glb direct
F="--influences 4 --vue-fps --tex-psp 256 --ips 15 --clips"
$PY $O/glb_vers_psp.py $T/bras_ak.glb $D/bras_v13.mkm $F debout_tir,debout_changer_arme
for w in machette grenade; do $PY $O/glb_vers_psp.py $T/bras_$w.glb $D/bras_${w}_v13.mkm $F debout_machette; done
