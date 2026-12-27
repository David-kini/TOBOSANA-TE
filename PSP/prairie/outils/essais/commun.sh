# commun.sh : dossiers partagés par les scripts d'essai (à lire avec « . »)
P=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)          # PSP/prairie
T=${ESSAIS:-/tmp/prairie_essais}; mkdir -p "$T"                # captures et cartes mémoire d'essai
PPSSPP=${PPSSPP:-/tmp/ppsspp/build/PPSSPPHeadless}             # émulateur v1.19.3 + ppsspp_headless_prairie.patch

# preparer NOM "ligne;ligne" : carte mémoire d'essai avec le programme, les données et essai.cfg
preparer() {
	D=$T/ms_$1; J=$D/PSP/GAME/PRAIRIE; mkdir -p "$J"
	cp "$P/src/EBOOT.PBP" "$J/"; ln -sfn "$P/data" "$J/data"; rm -f "$J/essai.cfg"
	[ -z "$2" ] || echo "$2" | tr ';' '\n' > "$J/essai.cfg"
}

# lancer SECONDES options... : gles = netteté du téléphone (ECHELLE=2) ; RENDU=software = image exacte de la PSP
lancer() {
	local s=$1; shift
	local a=(--memstick="$D" --timeout-emulated="$s" --timeout-wall="${MONTRE:-170}" --graphics="${RENDU:-gles}" "$@" "$J/EBOOT.PBP")
	if [ "${RENDU:-gles}" = gles ]; then xvfb-run -a -s "-screen 0 1280x800x24" env MK_ECHELLE="${ECHELLE:-2}" MK_ANISO="${ANISO:-4}" "$PPSSPP" "${a[@]}"
	else "$PPSSPP" "${a[@]}"; fi 2>&1 | grep -v '^$' | tail -"${LIGNES:-6}"
}
