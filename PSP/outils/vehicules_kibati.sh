#!/bin/bash
# vehicules_kibati.sh : véhicules de la mission 19 (plaine de Kibati), ajoutés à côté des anciens
#   pickup_fardc.mkm    pick-up armé des FARDC, drapeau de la RDC sur les flancs et le toit (même carrosserie que pickup_m23, UAZ d'ANDREO12, CC BY 4.0)
#   camion_rdc.mkm      camion 6x6 des FARDC avec le drapeau       camion_m23.mkm : le camion du M23 qui barre la route
#   helico_fardc.mkm    hélicoptère de transport armé, construit ici
set -e
cd "$(dirname "$(readlink -f "$0")")"
PSP=..; L=$PSP/modeles_sources/vehicules/libres; D=$PSP/data; T=$(mktemp -d); BPY=${BPY:-/tmp/bpyenv/bin/python}; JEEP=$L/soviet_offroad_artie31_cc0.fbx; UAZ=$L/uaz_truck_andreo12_ccby/scene.gltf
faire() { local s=$1 q=$2 e=$3 c=$4; shift 4
  $BPY blender/vehicule_libre.py -- $q "$e" $T/$s.glb "$@" | grep -E 'triangles|Error|line' || true
  python3 glb_vers_psp.py $T/$s.glb $D/$s.mkm --clips $c --tex-psp 256 --ombrage --ips 24; }
faire pickup_fardc pickup $UAZ Repos,Rouler jeep=$JEEP camo=fardc "logo=x+,0.9,0.16,0.74,0.62,0.38;x-,-0.9,0.16,0.74,0.62,0.38;z+,0,-0.85,2.05,0.9,0.58" &
faire camion_rdc camion $JEEP Repos,Rouler "logo=x+,1.15,-0.95,1.62,0.60,0.40;x-,-1.15,-0.95,1.62,0.60,0.40;x+,1.15,1.6,1.62,0.84,0.50;x-,-1.15,1.6,1.62,0.84,0.50" &
faire camion_m23 camion $JEEP Repos,Rouler camo=m23 &
faire helico_fardc helico - Repos,Voler &
wait; rm -rf $T
