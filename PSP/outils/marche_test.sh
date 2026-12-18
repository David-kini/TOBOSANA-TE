#!/bin/bash
# marche_test.sh SORTIE.txt [main.c] : Patrick court tout droit 8 s (UP maintenu) ; la position de la caméra est écrite à chaque image
# (-DTEST_MARCHE). Sert à mesurer la fluidité (outils/analyse_marche.py).
cd "$(dirname "$0")/.." && export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
SRC=${2:-src}; rm -rf /tmp/srcm && cp -r src /tmp/srcm && [ -n "$2" ] && cp "$2" /tmp/srcm/main.c
make -C /tmp/srcm clean >/dev/null; make -C /tmp/srcm DEFS=-DTEST_MARCHE 2>&1 | grep " error"
JEU=/tmp/ms/PSP/GAME/MAKILA; rm -rf $JEU/data; mkdir -p $JEU/data; cp /tmp/srcm/EBOOT.PBP $JEU/; cp data/* $JEU/data/
X="1:0x8:0.2"; for t in 5 6 7 8; do X="$X,$t:0x4000:0.15"; done; X="$X,10:0x10:9"
timeout 300 /tmp/ppsspp/build/PPSSPPHeadless --memstick=/tmp/ms --press="$X" --timeout-emulated=20 --timeout-wall=250 $JEU/EBOOT.PBP >/dev/null 2>&1; cp $JEU/marche.txt "$1" 2>/dev/null; rm -f $JEU/marche.txt
wc -l "$1"
