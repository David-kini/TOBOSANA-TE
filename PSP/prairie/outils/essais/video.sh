#!/bin/bash
# video.sh NOM "réglages essai.cfg" "touches" DEBUT FIN : 30 images par seconde, 960 x 544, dans $ESSAIS/NOM/
# touches : « secondes:masque:durée,... » ; ex. 0x1000000 = stick en haut, 0x4000 = croix, 0x200 = R (environ 1,2 image par seconde sans carte graphique)
set -e; . "$(dirname "$0")/commun.sh"; O=$T/$1; rm -rf "$O"; mkdir -p "$O"; preparer "$1" "$2"
C=$(python3 -c "
a, b = $4, $5
print(','.join('%.4f:$O/%04d.png' % (a + i / 30 + .004, i) for i in range(int((b - a) * 30 + .5))))")
MONTRE=${MONTRE:-1500} lancer "$(python3 -c "print($5 + .3)")" --screenshot-at="$C" --press="$3"; echo "$(ls "$O" | wc -l) images dans $O"
