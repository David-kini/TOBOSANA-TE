#!/bin/bash
# faire_iso.sh MAKILA.ELF MAKILA.PAK sortie.iso : disque PS2 (ISO 9660), pour émulateur, disque gravé ou Open PS2 Loader
set -e; ID=MAKI_000.01; D=$(mktemp -d); trap 'rm -rf $D' EXIT
cp "$1" $D/$ID; ln -s "$(realpath "$2")" $D/MAKILA.PAK; printf 'BOOT2 = cdrom0:\\%s;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n' $ID > $D/SYSTEM.CNF
printf 'SYSTEM.CNF 100\n%s 90\nMAKILA.PAK 10\n' $ID | sed "s|^|$D/|" > $D.tri
genisoimage -quiet -f -sysid PLAYSTATION -V MAKILA -A PLAYSTATION -publisher MAKILA -iso-level 2 -sort $D.tri -o "$3" $D 2>&1 | grep -v "Warning: creating" || true; rm -f $D.tri
