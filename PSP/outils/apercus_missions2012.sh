#!/bin/bash
# apercus_missions2012.sh : rendus de contrôle (640x480) des modèles des missions « Kivunda 2012 », relus depuis les .mkm
# (blender/apercu_mkm.py : pose du clip comme la GU, textures 8 bits ; faces vues de dos = MAGENTA).
# Usage : bash outils/apercus_missions2012.sh [dossier_sortie/]
set -e
cd "$(dirname "$(readlink -f "$0")")"
D=../data; S=${1:-/mnt/project-files/captures/psp/missions2012/modeles/}
BPY=${BPY:-/tmp/bpyenv/bin/python}
mkdir -p "$S"
r() {   # r fichier.png modele.mkm clip image vue [recul] [extra]
  local out=$1 m=$2 c=$3 i=$4 v=$5 rec=${6:-1.7}; shift 6 || shift $#
  RECUL=$rec $BPY blender/apercu_mkm.py -- $D/$m "$S$out" "$c" "$i" "$v" 640 480 "$@" 2>&1 | grep -E "^boite|Error" || true
}
# soldat FARDC (et comparaison avec le M23 à 1,2 m sur sa gauche)
r fardc_34.png fardc.mkm debout_arme 0 34 2.4
r fardc_dos.png fardc.mkm debout_marche 3 34ar 2.4
r fardc_tete.png fardc.mkm debout_marche 0 tete
r fardc_loin_34.png fardc_loin.mkm debout_arme 0 34 2.4
r fardc_vs_m23.png fardc.mkm debout_arme 0 face 1.9 +$D/m23.mkm:1.2,0,0
r fardc_mort.png fardc.mkm Death 43 34 1.6
# fillette (comparaison avec le garçon)
r fille_34.png fille.mkm Attente 0 34 2.6
r fille_marche_dos.png fille.mkm Marche 2 34ar 2.6
r fille_chute.png fille.mkm Chute_face 22 34 1.7
r fille_loin_34.png fille_loin.mkm Attente 0 34 2.6
r fille_vs_garcon.png fille.mkm Course 2 face 2.2 +$D/garcon.mkm:0.9,0,0
# char : caisse + tourelle posée à (0 ; 1,75 ; 0), tourelle seule, tourelle tournée de 40°
r char_34.png char.mkm Repos 0 34 1.55 +$D/char_tourelle.mkm:0,1.75,0
r char_34ar.png char.mkm Repos 0 34ar 1.55 +$D/char_tourelle.mkm:0,1.75,0
r char_cote.png char.mkm Repos 0 cote 1.4 +$D/char_tourelle.mkm:0,1.75,0
r char_tourelle_tournee.png char.mkm Repos 0 dessus 1.45 +$D/char_tourelle.mkm:0,1.75,0:40
r char_caisse_seule.png char.mkm Repos 0 34 1.7
r char_tourelle_seule.png char_tourelle.mkm Repos 0 cote 1.45
# camion militaire FARDC (avec une fillette et un soldat FARDC sur le plateau, pour l'échelle)
r camion_fardc_34.png camion_fardc.mkm Repos 0 34 1.65
r camion_fardc_34ar.png camion_fardc.mkm Repos 0 34ar 1.65 +$D/fille.mkm:-0.5,1.3,-2.0:180 +$D/fardc.mkm:0.5,1.3,-1.2:180
r camion_fardc_dessus.png camion_fardc.mkm Repos 0 dessus 1.5
r camion_fardc_cote.png camion_fardc.mkm Repos 0 cote_g 1.5
# moto + pilote M23
r moto_m23_rouler_34.png moto_m23.mkm Rouler 0 34 2.1
r moto_m23_rouler_cote.png moto_m23.mkm Rouler 3 cote 1.9
r moto_m23_chute_mi.png moto_m23.mkm Chute 5 face 2.2
r moto_m23_chute_fin.png moto_m23.mkm Chute 14 34 2.0
# lisibilité sur le petit écran : FARDC et M23 rendus en 160x120 puis agrandis (pixels visibles)
RECUL=2.6 $BPY blender/apercu_mkm.py -- $D/fardc.mkm /tmp/petit_ecran.png debout_marche 0 34 160 120 +$D/m23.mkm:1.4,0,0 >/dev/null 2>&1
python3 -c "from PIL import Image; Image.open('/tmp/petit_ecran.png').resize((640, 480), Image.NEAREST).save('${S}fardc_vs_m23_petit_ecran.png')"
ls "$S"
