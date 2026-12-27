#!/bin/bash
# vehicules_telecharges.sh : véhicules de la bataille de Kibati refaits à partir de vrais modèles téléchargés (27/12, demande de dev), à côté des anciens
#   hilux_fardc / hilux_m23      pick-up (sebodeweb)          camion2_rdc / camion2_m23   camion bâché 6x6 (Brout)
#   helico2_fardc                hélicoptère de transport, portes ouvertes (Yi Tsung Lee)      helico_mi24   hélicoptère d'attaque (Duane's Mind)
#   blinde_fardc                 blindé à six roues (Mophs, d'après Eric Buisson)
# « _loin » : même véhicule allégé, dessiné au-delà de 30 m. Licences : CREDITS.txt et modeles_sources/vehicules/telecharges/
set -e
cd "$(dirname "$(readlink -f "$0")")"
S=../modeles_sources/vehicules/telecharges; D=${SORTIE:-../data}; T=$(mktemp -d); BPY=${BPY:-/tmp/bpyenv/bin/python}
faire() { local s=$1 q=$2 e=$3 c=$4 x=$5; shift 5
  $BPY blender/vehicule_telecharge.py -- $q $S/$e $T/$s.glb "$@" > $T/$s.log 2>&1 || { grep -E 'Error|line' $T/$s.log; exit 1; }
  grep TRIANGLES $T/$s.log; python3 glb_vers_psp.py $T/$s.glb $D/$s.mkm --clips $c --tex-psp $x --tex-natif --ombrage --ips 24 > $T/$s.txt || { tail -3 $T/$s.txt; exit 1; }; }
H=hilux_sebodeweb/scene.gltf; K=kamaz_brout/scene.gltf; RH="x+,0.92,-0.35,1.02,0.62,0.40;x-,-0.92,-0.35,1.02,0.62,0.40;z+,0,-0.20,1.65,0.95,0.62"; RK="x+,1.40,0.95,2.35,1.15,0.76;x-,-1.40,0.95,2.35,1.15,0.76;x+,1.2,-2.55,1.62,0.52,0.34;x-,-1.2,-2.55,1.62,0.52,0.34"
RU="x+,0.95,3.0,1.95,1.05,0.68;x-,-0.95,3.0,1.95,1.05,0.68"; RM="x+,0.8,1.9,2.35,1.10,0.70;x-,-0.8,1.9,2.35,1.10,0.70"; RB="x+,1.2,0.6,1.55,0.74,0.46;x-,-1.2,0.6,1.55,0.74,0.46"
taches() {
  echo "hilux_fardc hilux $H Repos,Rouler 256 camo=fardc logo=$RH"; echo "hilux_fardc_loin hilux $H Repos,Rouler 64 camo=fardc tris=1100 tex=64 logo=$RH"
  echo "hilux_m23 hilux $H Repos,Rouler 256 camo=m23"; echo "hilux_m23_loin hilux $H Repos,Rouler 64 camo=m23 tris=1100 tex=64"
  echo "camion2_rdc kamaz $K Repos,Rouler 256 camo=fardc logo=$RK"; echo "camion2_rdc_loin kamaz $K Repos,Rouler 64 camo=fardc tris=1200 tex=64 logo=$RK"
  echo "camion2_m23 kamaz $K Repos,Rouler 256 camo=m23"; echo "camion2_m23_loin kamaz $K Repos,Rouler 64 camo=m23 tris=1200 tex=64"
  echo "helico2_fardc uh60 uh60_yitsunglee/scene.gltf Repos,Voler 256 logo=$RU"; echo "helico_mi24 mi24 mi24_duanesmind/scene.gltf Repos,Voler 256 logo=$RM"
  echo "blinde_fardc cascavel recon_tank_oga/reconTank.fbx Repos,Rouler 256 logo=$RB"; }
export -f faire; export S D T BPY; taches | grep -E "${SEUL:-.}" | xargs -d '\n' -P4 -I{} bash -c 'faire $1' _ {}
rm -rf $T
