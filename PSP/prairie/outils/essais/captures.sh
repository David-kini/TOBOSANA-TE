#!/bin/bash
# captures.sh PREFIXE "réglages essai.cfg" "réglages" ... : une capture par réglage, deux émulateurs à la fois
# exemple (point de vue de l'image de référence) : captures.sh ref "cam 0 5.6 35 180 -11 36"
set -e; . "$(dirname "$0")/commun.sh"; N=$1; shift; i=0
for c in "$@"; do
	( preparer "$N$i" "$c"; lancer 3.4 --screenshot-at="3:$T/${N}_$i.png" ) & i=$((i+1)); [ $((i%2)) != 0 ] || wait
done; wait; ls "$T/${N}"_*.png
