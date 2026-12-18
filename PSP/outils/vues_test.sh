#!/bin/bash
# vues_test.sh DOSSIER [DATA] : 8 vues fixes de référence (une compilation -DTEST_VUES -DTEST_VUE_N=k par vue), planche.png
cd "$(dirname "$0")/.." && export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
D=$1; mkdir -p $D
for k in 0 1 2 3 4 5 6 7; do
  make -C src clean >/dev/null; make -C src DEFS="-DTEST_VUES -DTEST_VUE_N=$k" 2>&1 | grep " error"
  DATA=$2 bash outils/tester.sh $D "" "4:$D/$((k+1)).png" 5 >/dev/null
done
python3 -c "
from PIL import Image
o=Image.new('RGB',(960,1088))
for k in range(8): o.paste(Image.open('$D/%d.png'%(k+1)).convert('RGB'),((k%2)*480,(k//2)*272))
o.save('$D/planche.png')"
make -C src clean >/dev/null; make -C src >/dev/null 2>&1
true
