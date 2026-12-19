#!/bin/bash
# audit_vues.sh DOSSIER [ZONE] : compile -DTEST_LISTE, filme les vues de outils/vues_carte.py et fait une planche (planche.png)
cd "$(dirname "$0")/.." && export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
D=$1; Z=${2:-kivunda}; mkdir -p $D
python3 outils/vues_carte.py $Z > $D/liste.txt
N=$(grep -c . src/test_vues_carte.h); N=$(python3 - <<P
import re;print(int(re.search(r'NVL (\d+)',open('src/test_vues_carte.h').read()).group(1)))
P
)
touch src/main.c; make -C src DEFS="-DTEST_LISTE" 2>&1 | grep " error"
mkdir -p /tmp/eb_l && cp src/EBOOT.PBP /tmp/eb_l/EBOOT.PBP; rm -f /tmp/ms/PSP/GAME/MAKILA/EBOOT.PBP
CAP=""; for ((k=0;k<N;k++)); do CAP="$CAP,$(python3 -c "print(round(1.6*$k+1.2+0.8,2))"):$D/v$((k+1)).png"; done
EBOOT=/tmp/eb_l/EBOOT.PBP bash outils/tester.sh $D "" "${CAP#,}" $(python3 -c "print(int(1.6*$N+4))") >/dev/null
python3 - <<P
from PIL import Image
import glob
n=$N; o=Image.new('RGB',(960,272*((n+1)//2)))
for k in range(n):
    try: o.paste(Image.open('$D/v%d.png'%(k+1)).convert('RGB'),((k%2)*480,(k//2)*272))
    except Exception as e: pass
o.save('$D/planche.png')
P
touch src/main.c; make -C src >/dev/null 2>&1
true
