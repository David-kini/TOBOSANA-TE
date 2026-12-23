#!/bin/bash
# mwamba_fin.sh : reconstruit Mwamba vu de près (fin de la mission 7, 23/12) : data/mwamba_fin.mkm, puis ajoute ses cris à data/sons.bin
# Prérequis : m23_v10.glb (dossier SOURCES_V10, hors dépôt, lourd). Aucun modèle existant ne change.
set -e
O=$(cd "$(dirname "$0")" && pwd); D=$O/../data; S=${SOURCES_V10:-/mnt/project-files/psp/sources_v10}; T=$(mktemp -d)
python3 $O/fardc_glb.py $S/m23_v10.glb $T/f.glb --textures-dir $O/../../ASSETS/textures/soldats
python3 $O/mwamba_glb.py $T/f.glb $T/m.glb
python3 $O/glb_vers_psp.py $T/m.glb $D/mwamba_fin.mkm --col --tex-psp 256 --tex-natif --ips 15 --clips mw_cri,mw_sol
python3 $O/sons_mwamba.py
rm -rf $T
