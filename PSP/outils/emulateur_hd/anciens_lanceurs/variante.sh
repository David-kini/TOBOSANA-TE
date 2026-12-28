#!/bin/bash
# variante.sh NOM "DEFS" : recompile main.o seulement dans une copie du dossier de base
export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin
rm -rf /tmp/w/jeu/$1; cp -rp /tmp/w/jeu/base /tmp/w/jeu/$1; cd /tmp/w/jeu/$1 || exit 1
rm -f main.o EBOOT.PBP makila.elf
D=""; for x in $2; do D="$D '$x'"; done
make DEFS="$D" > /tmp/w/jeu/$1.log 2>&1; ls -la EBOOT.PBP
