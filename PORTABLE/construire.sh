#!/bin/bash
# construire.sh SORTIE [options -D...] : compile le jeu (PSP/src) pour le navigateur avec Emscripten et pose la page à côté.
# Les données (outils/donnees.py) vont dans SORTIE/donnees.
set -e
ICI=$(cd "$(dirname "$0")" && pwd); S=$1; shift; J=$ICI/../PSP/src
O=${OBJETS:-/tmp/makila_objets}/$(echo "$*" | md5sum | cut -c1-8); mkdir -p "$S/polices" "$O"   # un dossier d'objets par jeu d'options
CF="-O2 -DPORTABLE -Wall -Wno-misleading-indentation -Wno-unused -Wno-multichar -sUSE_ZLIB=1 -I$ICI/compat -I$ICI/src -I$J"
un() {
	local c=$1 o; o="$O/$(basename "$1" .c).o"; shift
	if [ -f "$o" ] && [ -z "$(find "$ICI/src" "$ICI/compat" "$J" -name '*.[ch]' -newer "$o" -print -quit)" ]; then return; fi
	emcc $CF "$@" -c "$c" -o "$o"
}
P=()
for f in main graphismes lan salle feu campagne perso monde climat hud images_villes son; do un "$J/$f.c" -DJEU_PSP -include "$ICI/compat/fichiers.h" "$@" & P+=($!); done
un "$ICI/src/gu_gl.c" "$@" & P+=($!)
for f in systeme contenu_port; do un "$ICI/src/$f.c" -include "$ICI/compat/fichiers.h" "$@" & P+=($!); done
for p in "${P[@]}"; do wait "$p"; done
emcc -O2 "$O"/*.o -o "$S/jeu.js" -sUSE_ZLIB=1 -sMAX_WEBGL_VERSION=2 -sMIN_WEBGL_VERSION=2 -sASYNCIFY -sASYNCIFY_IGNORE_INDIRECT=1 -sASYNCIFY_STACK_SIZE=131072 -sSTACK_SIZE=1048576 \
	-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=134217728 -sMAXIMUM_MEMORY=1073741824 -sEXPORTED_FUNCTIONS=_main,_port_son -sEXPORTED_RUNTIME_METHODS=callMain -sENVIRONMENT=web -sEXIT_RUNTIME=0 ${LIEN:-}
# Emscripten écrit du JavaScript trop récent pour les WebView d'avant Chrome 85 (téléphones jamais mis à jour) : esbuild le réécrit pour Chrome 80
npx --yes esbuild@0.25.0 "$S/jeu.js" --target=chrome80 --allow-overwrite --outfile="$S/jeu.js" --log-level=warning
cp "$ICI"/web/*.* "$S/"; cp "$ICI"/polices/*.woff2 "$S/polices/"
ls -la "$S" | awk 'NR > 1 {print $5, $9}'
