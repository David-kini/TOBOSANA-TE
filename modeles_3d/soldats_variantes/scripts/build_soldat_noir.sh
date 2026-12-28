#!/bin/bash
# Reconstruit soldat_complet_peau_noire.glb depuis soldat_complet.glb (animations intactes)
set -e
S=/tmp/w/s; PY=/tmp/bpyenv/bin/python; SRC=${1:-/tmp/w/out/soldat_complet.glb}; OUT=${2:-/tmp/w/var/soldat_complet_peau_noire.glb}; T=/tmp/w/var
$PY -c "
from PIL import Image
import numpy as np
a=np.asarray(Image.open('$T/../out/tex_peau_afro_2k.png').convert('RGB')).astype(np.float32)/255
Image.fromarray((np.clip(a*np.array([0.50,0.44,0.41]),0,1)*255).astype(np.uint8)).save('$T/peau_noire_2k.jpg',quality=92)"
$PY -u $S/tshirt.py -- $SRC $T/peau_noire_2k.jpg $T/peau_noire_tshirt_2k.jpg | grep faces
$PY $S/glb_patch_img.py $SRC $T/_1.glb peau_afro_2k $T/peau_noire_tshirt_2k.jpg image/jpeg
$PY $S/boots_smooth.py $T/_1.glb $T/_2.glb
$PY $S/clothes_fix.py $T/_2.glb $OUT
rm -f $T/_1.glb $T/_2.glb
