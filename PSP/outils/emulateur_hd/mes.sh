#!/bin/bash
# mes.sh nom mission gfx duree etape
cd /tmp/w/jeuhud; TIMEFORMAT="%U s cpu, %R s"
t=$( { time ESSAI="mission=$2\netape=${5:-0}\ngfx=$3\n" FILS=1 MUR=100 ./lancer.sh gm /tmp/w/$1 "4:0x4000:0.2,7:0x4000:0.2,12:0x4000:0.2,15:0x8:0.2,17.3:0x8:0.2" "$(($4-1)):f.png" $4 1 >/dev/null 2>&1; } 2>&1 )
echo "== $1 $t
$(tail -2 /tmp/w/ms/$1/ville.txt 2>/dev/null | grep -o "a l'ecran.*")
$(tail -2 /tmp/w/ms/$1/mem.txt 2>/dev/null)"
