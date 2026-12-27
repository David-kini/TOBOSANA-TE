#!/bin/bash
# livrer.sh SORTIE.zip : dossier MAKILA_PRAIRIE prêt à copier dans PSP/GAME
set -e
P=$(cd "$(dirname "$0")/.." && pwd); Z=$(realpath -m "$1"); T=$(mktemp -d); D=$T/MAKILA_PRAIRIE; mkdir -p $D/data
cp $P/src/EBOOT.PBP $D/; cp $P/livraison/{LISEZMOI,CREDITS,LICENCE}.txt $D/
for f in herbe.bin terrain.bin decor.bin effets.bin sons.bin persos.bin emblemes.bin armes.bin icones.bin tirs.bin; do cp $P/data/$f $D/data/; done
rm -f "$Z"; (cd $T && zip -q -9 -r "$Z" MAKILA_PRAIRIE); unzip -tq "$Z"; ls -la "$Z" | awk '{print $5/1e6 " Mo"}'; rm -rf $T
