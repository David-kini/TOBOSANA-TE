#!/bin/bash
# construit + rend une liste de personnages, 2 en parallèle
cd /tmp/pnj/s
one(){ n=$1
 /tmp/bpyenv/bin/python -I build.py $n > /tmp/pnj/log_$n.txt 2>&1
 /tmp/bpyenv/bin/python -I render_npc.py /tmp/pnj/out/${n}_scene.blend /tmp/pnj/out/$n >> /tmp/pnj/log_$n.txt 2>&1
 python3 planche.py /tmp/pnj/out/$n >> /tmp/pnj/log_$n.txt 2>&1
 echo "fin $n $(grep -c Traceback /tmp/pnj/log_$n.txt)"; }
export -f one
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'one {}'
