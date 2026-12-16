#!/usr/bin/env bash
# Construit la version NAVIGATEUR du jeu (Godot Web, sans threads : aucun en-tête COOP/COEP nécessaire).
# 1. copie le projet dans un dossier temporaire (le projet d'origine n'est pas touché) ;
# 2. allège les textures de la copie (TOOLS/web/imports_web.py) et réimporte ;
# 3. exporte avec le préréglage « Web » (export_presets.cfg) ;
# 4. ajoute la page d'accueil et vercel.json (TOOLS/web/site/).
# Usage : TOOLS/web/construire_web.sh [dossier_de_sortie]   (défaut : /tmp/makila_web_site)
set -euo pipefail
PROJET="$(cd "$(dirname "$0")/../.." && pwd)"
COPIE="${COPIE:-/tmp/makila_web_copie}"
SORTIE="${1:-/tmp/makila_web_site}"
GODOT="${GODOT:-godot}"
mkdir -p "$COPIE"
# copie sans l'historique git, les sources Poly Haven ni les tests ; le cache d'import de la copie est gardé entre deux constructions
find "$COPIE" -mindepth 1 -maxdepth 1 ! -name .godot -exec rm -rf {} +
tar -C "$PROJET" --exclude=./.git --exclude=./.godot --exclude=./ASSETS/source --exclude=./TESTS --exclude=./REPORTS --exclude=./DOWNLOADS -cf - . | tar -C "$COPIE" -xf -
python3 "$PROJET/TOOLS/web/imports_web.py" "$COPIE"
# téléphones : textures aussi en ETC2/ASTC (sinon le navigateur du téléphone les décompresse et la mémoire déborde)
python3 - "$COPIE/project.godot" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
if 'import_etc2_astc' not in s:
    s = s.replace('[rendering]\n', '[rendering]\n\ntextures/vram_compression/import_etc2_astc=true\n', 1)
open(p, 'w', encoding='utf-8').write(s)
PY
"$GODOT" --headless --path "$COPIE" --import >/tmp/makila_web_import.log 2>&1 || true
rm -rf "$SORTIE"; mkdir -p "$SORTIE"
"$GODOT" --headless --path "$COPIE" --export-release "Web" "$SORTIE/index.html" >/tmp/makila_web_export.log 2>&1
cp -r "$PROJET/TOOLS/web/site/." "$SORTIE/"
du -sh "$SORTIE"; ls -la "$SORTIE"
