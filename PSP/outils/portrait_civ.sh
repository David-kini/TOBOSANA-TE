#!/bin/bash
# portrait_civ.sh N SORTIE : civil N avant (sans *_v10) / après, même caméra
cd /home/user/psp && export PSPDEV=/opt/pspdev/bin PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
make -C src clean >/dev/null && make -C src DEFS="-DTEST_PORTRAIT -DTEST_CIV=$1" 2>&1 | grep " error"
for etat in apres avant; do rm -rf /tmp/ms/PSP/GAME/MAKILA/data; mkdir -p /tmp/cv10; if [ $etat = avant ]; then mv data/{homme,femme,garcon,vendeuse}_v10.mkm /tmp/cv10/; fi
 D=$2/$etat; mkdir -p $D; bash outils/tester.sh $D "" "2:$D/1.png,3:$D/2.png,4:$D/3.png,5:$D/4.png,6:$D/5.png,7:$D/6.png" 7.5 >/dev/null
 if [ $etat = avant ]; then mv /tmp/cv10/*.mkm data/; fi; done
rm -rf /tmp/ms/PSP/GAME/MAKILA/data
python3 -c "
from PIL import Image
o=Image.new('RGB',(1440,544))
for j,e in enumerate(['avant','apres']):
  for i in range(3): o.paste(Image.open(f'$2/{e}/{i+1}.png').crop((0,0,480,272)),(i*480,j*272))
o.save('$2/cmp.png')"
