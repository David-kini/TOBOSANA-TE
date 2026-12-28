#!/bin/bash
# lancer.sh VARIANTE DOSSIER "appuis" "captures" duree [rendu]
JEUX=/tmp/w/jeu; MS=/tmp/w/ms/$(basename $2); J=$MS/PSP/GAME/MAKILA
rm -rf $MS; mkdir -p $J "$2"; cp -al /home/user/tobosana-te/PSP/data $J/data 2>/dev/null || cp -r /home/user/tobosana-te/PSP/data $J/data
[ -n "$VUES" ] && cp "$VUES" $MS/vues.txt
cp $JEUX/$1/EBOOT.PBP $J/
cd "$2" && timeout ${MUR:-170} /tmp/ppsspp/build/PPSSPPHeadless --memstick=$MS --graphics=${6:-software} --press="$3" --screenshot-at="$4" --timeout-emulated=$5 --timeout-wall=${MUR:-160} $J/EBOOT.PBP > journal.txt 2>&1
tail -2 journal.txt; ls *.png 2>/dev/null | wc -l
