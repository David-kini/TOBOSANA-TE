#!/bin/bash
# livrer.sh : refait PSP/telecharger/MAKILA_PSP.zip (MAKILA/EBOOT.PBP + data/) et la copie du dossier de projet
cd "$(dirname "$0")/.." && rm -rf /tmp/livr && mkdir -p /tmp/livr/MAKILA/data && cp src/EBOOT.PBP /tmp/livr/MAKILA/ && cp data/* /tmp/livr/MAKILA/data/ && cp outils/sons_libres/CREDITS_SONS.md /tmp/livr/MAKILA/CREDITS_SONS.txt
(cd /tmp/livr && rm -f MAKILA_PSP.zip && zip -qr MAKILA_PSP.zip MAKILA) && cp /tmp/livr/MAKILA_PSP.zip telecharger/MAKILA_PSP.zip
if [ -d /mnt/project-files/psp ]; then cp /tmp/livr/MAKILA_PSP.zip /mnt/project-files/psp/MAKILA_PSP.zip; rm -rf /mnt/project-files/psp/MAKILA; cp -r /tmp/livr/MAKILA /mnt/project-files/psp/; fi
ls -la telecharger/MAKILA_PSP.zip
