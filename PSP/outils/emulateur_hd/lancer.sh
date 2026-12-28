#!/bin/bash
# lancer_hd.sh VARIANTE DOSSIER "appuis" "captures" duree resolution : rendu gles (llvmpipe) à N fois 480x272
JEUX=/tmp/w/jeu; MS=/tmp/w/ms/$(basename $2); J=$MS/PSP/GAME/MAKILA
rm -rf $MS; mkdir -p $J "$2"; cp -al /home/user/tobosana-te/PSP/data $J/data
[ -n "$VUES" ] && cp "$VUES" $MS/vues.txt
[ -n "$ESSAI" ] && printf "$ESSAI" > $MS/essai.txt
[ -n "$OPT" ] && mkdir -p $MS/PSP/SAVEDATA/MAKILA00000 && cp "$OPT" $MS/PSP/SAVEDATA/MAKILA00000/OPTIONS.BIN
cp $JEUX/$1/EBOOT.PBP $J/
cd "$2" && (ulimit -v ${MEMKO:-9000000}; SDL_VIDEODRIVER=${PILOTE:-offscreen} MK_SAUT=1 LP_NUM_THREADS=${FILS:-4} MK_RES=${6:-2} MK_ANISO=${ANISO:-2} timeout ${MUR:-170} /tmp/ppsspp/build/PPSSPPHeadlessHD --memstick=$MS --graphics=gles --press="$3" --screenshot-at="$4" --timeout-emulated=$5 --timeout-wall=${MUR:-160} $J/EBOOT.PBP) > journal.txt 2>&1
tail -4 journal.txt; ls *.png 2>/dev/null | wc -l
