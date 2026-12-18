#!/bin/bash
# armes_bras.sh : reconstruit data/bras_machette.mkm et data/bras_grenade.mkm (armes en vue 1re personne)
# Prérequis : node_modules (gltf-transform, meshoptimizer) dans /tmp/gt, ex. npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer
cd "$(dirname "$0")" && S=../../ASSETS/models/characters/soldat/soldat_android_normal_v9.glb && A=../../ASSETS/models/armes
cp greffer_arme.mjs grenade_glb.mjs /tmp/gt/ && (cd /tmp/gt && node grenade_glb.mjs /tmp/grenade.glb \
 && node greffer_arme.mjs $OLDPWD/$S $OLDPWD/$A/machette/machette_legere.glb /tmp/soldat_machette.glb machette_fps 0.5 \
 && node greffer_arme.mjs $OLDPWD/$S /tmp/grenade.glb /tmp/soldat_grenade.glb direct)
for w in machette grenade; do python3 glb_vers_psp.py /tmp/soldat_$w.glb ../data/bras_$w.mkm --vue-fps --tex-psp 256 --ips 15 --clips debout_machette; done
