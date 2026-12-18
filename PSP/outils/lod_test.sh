#!/bin/bash
# lod_test.sh SORTIE : M23, Patrick et un habitant vus à 6, 12 et 20 m, avant (DATA=/tmp/data_avant) / après
cd "$(dirname "$0")/.." && export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
O=$1; mkdir -p $O
for qui in "-DTEST_PORTRAIT_M23:m23" ":patrick" "-DTEST_CIV=1:femme"; do F=${qui%%:*}; N=${qui##*:}
 for R in 6 12 20; do
  make -C src clean >/dev/null; make -C src DEFS="-DTEST_PORTRAIT $F -DTEST_PORTRAIT_R=${R}.0f" 2>&1 | grep " error"
  for etat in avant apres; do D=$O/$N/$etat; mkdir -p $D; [ $etat = avant ] && export DATA=/tmp/data_avant || unset DATA
   bash outils/tester.sh $D "" "3:$D/${R}_a.png,5:$D/${R}_b.png" 5.5 >/dev/null; done; done; done
make -C src clean >/dev/null; make -C src >/dev/null 2>&1
