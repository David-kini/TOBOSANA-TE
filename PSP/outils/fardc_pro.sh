#!/bin/bash
# fardc_pro.sh : soldat FARDC professionnel de la mission 19 (casque et gilet verts, drapeau de la RDC dans le dos) ; data/fardc_v12.mkm reste à côté
set -e
cd "$(dirname "$(readlink -f "$0")")"; PSP=$(readlink -f ..); D=$PSP/data; T=$(mktemp -d); GT=${GT:-/tmp/gt}
CL="--col --epaules 0.9 --carrure --tex-psp 128 --clips debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death"
python3 fardc_glb.py $PSP/modeles_sources/soldat.glb $T/f.glb --pro --textures-dir $PSP/../ASSETS/textures/soldats
cp simplifier_glb.mjs $GT/; (cd $GT; node simplifier_glb.mjs $T/f.glb $T/fm.glb 0.55 0.01 & node simplifier_glb.mjs $T/f.glb $T/fl.glb 0.3 0.04 & wait)
python3 glb_vers_psp.py $T/fm.glb $D/fardc_pro.mkm $CL & python3 glb_vers_psp.py $T/fl.glb $D/fardc_pro_loin.mkm $CL --sans-doigts --influences 2 & wait
rm -rf $T
