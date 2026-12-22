#!/bin/bash
# missions2012.sh : reconstruit les modèles des missions « Kivunda 2012 » (data/*.mkm) et leurs sources intermédiaires
# (modeles_sources/missions2012/*.glb). Aucun fichier existant n'est modifié ni supprimé : on ajoute à côté.
#   fardc.mkm / fardc_loin.mkm      soldat FARDC (mêmes os et clips que m23.mkm, béret rouge, camouflage feuilles)
#   fille.mkm / fille_loin.mkm      fillette (mêmes clips que garcon.mkm), jupe remise à l'endroit
#   char.mkm / char_tourelle.mkm    char type T-55 générique (caisse ; tourelle + canon), objets rigides « Repos »
#   camion_fardc.mkm                camion militaire 6x6 à plateau ouvert, objet rigide « Repos »
#   moto_m23.mkm                    moto + pilote M23, clips « Rouler » et « Chute »
# Outils : python3 (numpy, Pillow), Blender en module python (/tmp/bpyenv, bpy 5.0.1), gltf-transform (/tmp/gt).
# Usage : bash outils/missions2012.sh [apercus]   (apercus : rend aussi les PNG de contrôle)
set -e
cd "$(dirname "$(readlink -f "$0")")"
PSP=..; MS=$PSP/modeles_sources; M12=$MS/missions2012; D=$PSP/data
BPY=${BPY:-/tmp/bpyenv/bin/python}; GT=${GT:-/tmp/gt}
mkdir -p $M12
CLIPS_M23=debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death
CLIPS_CIV=Attente,Marche,Panique,Course,Peur,Chute_face
simplifier() {   # simplifier_glb.mjs lancé depuis le dossier de gltf-transform (chemins absolus calculés avant le cd)
  local e s; e=$(readlink -f "$1"); s=$(readlink -f "$(dirname "$2")")/$(basename "$2")
  cp simplifier_glb.mjs $GT/ && (cd $GT && node simplifier_glb.mjs "$e" "$s" $3 $4)
}

# 1. soldat FARDC (même chaîne que m23.mkm : soldat.glb -> glb_vers_psp.py --tex-psp 128, sans éclaircissement)
python3 fardc_glb.py $MS/soldat.glb $M12/fardc.glb --textures-dir $PSP/../ASSETS/textures/soldats
python3 glb_vers_psp.py $M12/fardc.glb $D/fardc.mkm --tex-psp 128 --clips $CLIPS_M23
simplifier $M12/fardc.glb $M12/fardc_loin.glb 0.3 0.04
python3 glb_vers_psp.py $M12/fardc_loin.glb $D/fardc_loin.mkm --tex-psp 128 --clips $CLIPS_M23
# 2. fillette (même chaîne que garcon.mkm ; la jupe de fille.glb est tournée vers l'intérieur : retournée)
python3 corriger_faces_glb.py $MS/fille.glb $M12/fille_faces.glb --retourner Jupe
python3 glb_vers_psp.py $M12/fille_faces.glb $D/fille.mkm --clips $CLIPS_CIV --ips 8 --tex-psp 128
simplifier $M12/fille_faces.glb $M12/fille_loin.glb 0.3 0.04
python3 glb_vers_psp.py $M12/fille_loin.glb $D/fille_loin.mkm --clips $CLIPS_CIV --ips 8 --tex-psp 128
# 3. char (caisse + tourelle)
$BPY blender/char_psp.py -- $M12 | grep -E 'triangles|écrit'
python3 glb_vers_psp.py $M12/char.glb $D/char.mkm --clips Repos --tex-psp 128
python3 glb_vers_psp.py $M12/char_tourelle.glb $D/char_tourelle.mkm --clips Repos --tex-psp 128
# 3b. variante camouflée (branches + filet, référence de dev) : s'ajoute à côté, le jeu la préfère au char nu
$BPY blender/char_camoufle.py -- $M12 | grep -E 'triangles|écrit'
python3 glb_vers_psp.py $M12/char_camoufle.glb $D/char_camoufle.mkm --clips Repos --tex-psp 128
python3 glb_vers_psp.py $M12/char_tourelle_camoufle.glb $D/char_tourelle_camoufle.mkm --clips Repos --tex-psp 128
# 3c. char détaillé v3 (textures peintes, sans branches) : celui que le jeu charge en premier
$BPY blender/char_v3.py -- $M12 | grep -E 'triangles|écrit'
python3 glb_vers_psp.py $M12/char_v3.glb $D/char_v3.mkm --clips Repos --tex-psp 512 --tex-natif
python3 glb_vers_psp.py $M12/char_tourelle_v3.glb $D/char_tourelle_v3.mkm --clips Repos --tex-psp 512 --tex-natif
# 4. camion militaire FARDC
$BPY blender/camion_fardc.py -- $M12/camion_fardc.glb | grep -E 'triangles|écrit'
python3 glb_vers_psp.py $M12/camion_fardc.glb $D/camion_fardc.mkm --clips Repos --tex-psp 128
# 5. moto + pilote M23 (soldat allégé comme m23_loin)
simplifier $MS/soldat.glb $M12/soldat_m23_simplifie.glb 0.3 0.04
$BPY blender/moto_m23.py -- $MS/vehicules/moto_makila_v10.glb $M12/soldat_m23_simplifie.glb $M12/moto_m23.glb | grep -E 'triangles|écrit|gauche'
python3 glb_vers_psp.py $M12/moto_m23.glb $D/moto_m23.mkm --clips Rouler,Chute --tex-psp 128 --ips 10

python3 verifier_missions2012.py $D
if [ "$1" = apercus ]; then
  bash apercus_missions2012.sh
fi
