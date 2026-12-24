#!/bin/bash
# m23_tenues.sh : reconstruit les quatre tenues du M23 (24/12) : data/m23_t_{uniforme,singlet_chapeau,singlet,torse}{,_moyen,_loin}.mkm (géométrie seule, fusil et machette)
# Prérequis : bpy (/tmp/bpyenv), node_modules (gltf-transform, meshoptimizer) dans /tmp/gt, et les deux modèles sources (hors dépôt, lourds) dans MODELES_3D
set -e
O=$(cd "$(dirname "$0")" && pwd); D=$O/../data; A=$O/../../ASSETS; S=${MODELES_3D:-/mnt/project-files/modeles_3d}; GT=${GT:-/tmp/gt}; PY=${BPY:-/tmp/bpyenv/bin/python}; T=${T:-$(mktemp -d)}
cp $S/soldats_variantes/modeles_v9/soldat_complet_v9.glb $T/v9.glb; cp $S/soldat_complet_anims_armees/soldat_complet_anims_armees.glb $T/entier.glb
python3 $O/corps_m23.py $T/v9.glb $T/entier.glb $T/corps.glb
python3 -c "from PIL import Image, ImageEnhance; ImageEnhance.Brightness(Image.open('$A/textures/soldats/camo_savane.jpg').convert('RGB')).enhance(0.88).crop((0, 0, 640, 640)).resize((512, 512)).save('$T/camo.jpg', quality=92)"
cp $O/greffer_arme.mjs $O/simplifier_glb.mjs $GT/; cd $GT
export CAMO=$T/camo.jpg PEAU_NUE=$A/textures/soldats/peau_noire_2k.jpg
faire() {   # tenue, variable TENUE, source, couleur du singlet
	COULEUR_SINGLET=$4 TENUE=$2 $PY $O/blender/prototype_m23.py -- $T/$3.glb $T/$1.glb $T/tex_$1 > $T/$1.log 2>&1
	GARDER=1 node greffer_arme.mjs $T/$1.glb $A/models/armes/machette/machette_legere.glb $T/${1}_a.glb machette 0.4
	node simplifier_glb.mjs $T/${1}_a.glb $T/${1}_a_moyen.glb 0.5 0.01 non > /dev/null; node simplifier_glb.mjs $T/${1}_a.glb $T/${1}_a_loin.glb 0.2 0.04 non > /dev/null
	for v in "" _moyen _loin; do
		X="--influences $5"; [ "$v" = _loin ] && X="--influences 2 --sans-doigts"
		python3 $O/glb_vers_psp.py $T/${1}_a$v.glb $D/m23_t_$1$v.mkm --armes $X --variante m23 --tex-psp 128 --ips 1 --clips HitReaction
	done
}
faire uniforme "" v9 0,0,0 2 & faire singlet_chapeau singlet_chapeau corps 206,200,186 4 & faire singlet singlet corps 74,88,112 4 & faire torse torse corps 0,0,0 4 & wait
python3 $O/pilote_sable.py
