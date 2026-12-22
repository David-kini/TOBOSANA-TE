#!/bin/bash
# vehicules_libres.sh : véhicules v1.5 allégés pour la PSP (data/*.mkm ajoutés à côté des anciens, rien n'est remplacé)
#   honda.mkm / honda_loin.mkm   Honda CB750 de l'APK, sans pilote (Repos, Rouler, Chute)
#   pilote_m23.mkm               combattant M23 assis dessus (Rouler, Chute : mêmes durées que la moto)
#   jeep_fardc.mkm               4x4 camouflé des FARDC           pickup_m23.mkm + mitrailleuse.mkm   pick-up armé du M23
#   barque.mkm                   barque de pêche du lac (v1.6)
#   camion_fardc2.mkm            camion 6x6 repeint, roues crantées qui tournent
set -e
cd "$(dirname "$(readlink -f "$0")")"
PSP=..; V=$PSP/modeles_sources/vehicules; L=$V/libres; D=$PSP/data; T=$(mktemp -d); BPY=${BPY:-/tmp/bpyenv/bin/python}; JEEP=$L/soviet_offroad_artie31_cc0.fbx
faire() {   # sortie type entrée clips [options]
  local s=$1 q=$2 e=$3 c=$4; shift 4
  $BPY blender/vehicule_libre.py -- $q "$e" $T/$s.glb "$@" | grep -E 'triangles|Error'
  python3 glb_vers_psp.py $T/$s.glb $D/$s.mkm --clips $c --tex-psp 256 --ombrage --ips 24
}
faire honda honda $L/honda_cb750_dev.glb Repos,Rouler,Chute tris=2600 &
faire honda_loin honda $L/honda_cb750_dev.glb Repos,Rouler,Chute tris=1200 &
wait
faire jeep_fardc jeep $JEEP Repos,Rouler &
faire pickup_m23 pickup $L/uaz_truck_andreo12_ccby/scene.gltf Repos,Rouler jeep=$JEEP &
wait
faire camion_fardc2 camion $JEEP Repos,Rouler &
faire mitrailleuse mitrailleuse - Repos &
wait
$BPY blender/moto_m23.py -- $V/moto_makila_v10.glb $PSP/modeles_sources/missions2012/soldat_m23_simplifie.glb $T/pilote.glb pilote_honda | grep -E 'triangles|Error'
python3 glb_vers_psp.py $T/pilote.glb $D/pilote_m23.mkm --clips Rouler,Chute --tex-psp 128 --ips 10
# v1.6 : barque du lac (mission 13), « Medieval Boat » d'AnyRPG (CC0)
$BPY blender/barque.py -- $L/medieval_boat_anyrpg_cc0.blend $T/barque.glb | grep -E 'triangles|Error'
python3 glb_vers_psp.py $T/barque.glb $D/barque.mkm --clips Repos --tex-psp 256 --ombrage --ips 24
rm -rf $T
