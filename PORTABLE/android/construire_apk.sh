#!/bin/bash
# construire_apk.sh DOSSIER_WEB SORTIE.apk CLE.p12 : l'application Android à partir de la version web (construire.sh + outils/donnees.py).
# Outils (Ubuntu) : apt install aapt dalvik-exchange zipalign apksigner libandroid-23-java, et un JDK. Le SDK de Google n'est pas nécessaire.
# CLE.p12 : la clé de signature (alias makila, mot de passe dans MAKILA_CLE_PASSE). La garder : sans elle, une mise à jour ne s'installe pas par-dessus l'ancienne version.
set -e
ICI="$(cd "$(dirname "$0")" && pwd)"; WEB="$(cd "$1" && pwd)"; SORTIE="$(realpath "$2")"; CLE="$(realpath "$3")"
VERSION="${VERSION:-1.0}"; NUMERO="${NUMERO:-1}"
PLATEFORME=/usr/lib/android-sdk/platforms/android-23/android.jar
T="$(mktemp -d)"; mkdir -p "$T/classes" "$T/assets/web"
cp -rL "$WEB/." "$T/assets/web/"
# android.webkit.RenderProcessGoneDetail (Android 8) et shouldOverrideUrlLoading(WebView, WebResourceRequest) (Android 7) manquent dans la bibliothèque de compilation 23 :
# la classe est déclarée ici sans être embarquée, et les @Override correspondants sont retirés
mkdir -p "$T/plus/android/webkit" "$T/src"; echo 'package android.webkit; public abstract class RenderProcessGoneDetail { }' > "$T/plus/android/webkit/RenderProcessGoneDetail.java"
cp -r "$ICI/src/." "$T/src/"; sed -i 's/@Override \(public boolean \(onRenderProcessGone\|shouldOverrideUrlLoading\)\)/\1/' "$T/src/cd/makila/jeu/Jeu.java"
javac -nowarn -source 8 -target 8 -encoding UTF-8 -bootclasspath "$PLATEFORME" -classpath "$T/plus" -d "$T/plus" "$T/plus/android/webkit/RenderProcessGoneDetail.java" 2>&1 | grep -v "warning\|Picked" || true
javac -nowarn -source 8 -target 8 -encoding UTF-8 -bootclasspath "$PLATEFORME" -classpath "$T/plus" -d "$T/classes" "$T"/src/cd/makila/jeu/*.java 2>&1 | grep -v "warning\|Picked" || true
dalvik-exchange --dex --min-sdk-version=24 --output="$T/classes.dex" "$T/classes" 2>&1 | grep -v Picked || true
# les données sont déjà compressées : on les range telles quelles (chargement plus rapide)
aapt package -f -M "$ICI/AndroidManifest.xml" -S "$ICI/res" -A "$T/assets" -I "$PLATEFORME" -F "$T/a.apk" \
	--min-sdk-version 24 --target-sdk-version 35 --version-code "$NUMERO" --version-name "$VERSION" -0 z -0 mp3 -0 jpg -0 png -0 woff2
(cd "$T" && aapt add a.apk classes.dex > /dev/null)
zipalign -f -p 4 "$T/a.apk" "$T/b.apk"
apksigner sign --ks "$CLE" --ks-type PKCS12 --ks-key-alias makila --ks-pass env:MAKILA_CLE_PASSE --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true --min-sdk-version 24 --out "$SORTIE" "$T/b.apk" 2>&1 | grep -v Picked || true
apksigner verify --min-sdk-version 24 -v "$SORTIE" 2>&1 | grep -i "verif\|error"
aapt dump badging "$SORTIE" | head -8; ls -la "$SORTIE"
rm -rf "${T:?}"
