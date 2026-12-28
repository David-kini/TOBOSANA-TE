#!/bin/bash
# rendre.sh page.html sortie.png largeur hauteur [echelle]
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=${5:-1} --window-size=$3,$4 --screenshot="$2" --virtual-time-budget=3000 "file://$(readlink -f "$1")" 2>/dev/null; python3 -c "
from PIL import Image; print(Image.open('$2').size)"
