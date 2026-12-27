#!/bin/bash
# patrick_soldat.sh (27/12/2026) : Patrick engagé dans les FARDC, pour la scène du futur (mission 19) : data/patrick_soldat{,_moyen,_loin}.mkm
# et ses bras en tenue avec toutes les armes, plus la PKP de l'hélicoptère (data/bras_soldat_long.mkm, data/bras_soldat_main.mkm).
# Même corps et même visage que patrick_v13, qui reste à côté. Prérequis : ceux de personnages_v13.sh, plus scipy dans l'environnement de bpy.
set -e
O=$(cd "$(dirname "$0")" && pwd); D=$O/../data; A=$O/../../ASSETS/models/armes; T=${TRAVAIL:-/tmp/patrick_soldat}; PY=${PY:-python3}; BPY=${BPY:-/tmp/bpyenv/bin/python}
export TENUE=soldat; mkdir -p $T/corps $T/bras $T/mkm; cp $O/simplifier_glb.mjs $O/greffer_ak.mjs $O/greffer_arme.mjs $O/grenade_glb.mjs /tmp/gt/
CORPS=debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death
corps() { set -e; TRAVAIL=$T/corps CLIPS=$CORPS $BPY $O/blender/patrick_v13.py -- $T/patrick.glb psp > $T/corps.log 2>&1; cd /tmp/gt
	node simplifier_glb.mjs $T/patrick.glb $T/patrick_moyen.glb 0.5 0.01 non; node simplifier_glb.mjs $T/patrick.glb $T/patrick_loin.glb 0.25 0.04 non
	for v in "" _moyen _loin; do $PY $O/glb_vers_psp.py $T/patrick$v.glb $D/patrick_soldat$v.mkm --influences 4 --epaules 0.9 --tex-psp 256 --tex-natif --ips 10 --clips $CORPS; done; }
bras() { set -e; TRAVAIL=$T/bras MAINS=3600 HAUT=5200 CLIPS=debout_tir,debout_changer_arme,debout_machette $BPY $O/blender/patrick_v13.py -- $T/bras.glb psp > $T/bras.log 2>&1; cd /tmp/gt
	node grenade_glb.mjs $T/grenade.glb; node greffer_ak.mjs $T/bras.glb $A/fusil/fusil_ak_detaille.glb $T/bras_ak.glb 0.15
	node greffer_arme.mjs $T/bras.glb $A/machette/machette_legere.glb $T/bras_machette.glb machette_fps 0.5; node greffer_arme.mjs $T/bras.glb $T/grenade.glb $T/bras_grenade.glb direct
	F="--influences 4 --vue-fps --tex-psp 256 --ips 15 --clips"; $PY $O/glb_vers_psp.py $T/bras_ak.glb $T/mkm/bras_v13.mkm $F debout_tir,debout_changer_arme
	for w in machette grenade; do $PY $O/glb_vers_psp.py $T/bras_$w.glb $T/mkm/bras_${w}_v13.mkm $F debout_machette; done
	BASE=$T/mkm NOM=bras_soldat $PY $O/armes_mkm.py $O/../modeles_sources/armes; }
corps & P1=$!; bras & P2=$!; wait $P1; wait $P2
