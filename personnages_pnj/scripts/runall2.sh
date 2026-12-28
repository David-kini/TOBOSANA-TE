#!/bin/bash
# construit + exporte les 4 versions + rend une planche, 3 personnages en parallèle
cd /tmp/pnj/s
one(){ n=$1; L=/tmp/pnj/log2_$n.txt
 /tmp/bpyenv/bin/python -I build.py $n > $L 2>&1
 /tmp/bpyenv/bin/python -I export4.py $n >> $L 2>&1
 /tmp/bpyenv/bin/python -I render_npc.py /tmp/pnj/out/${n}_scene.blend /tmp/pnj/out/$n >> $L 2>&1
 python3 planche.py /tmp/pnj/out/$n >> $L 2>&1
 echo "fin $n $(date +%H:%M) err=$(grep -c Traceback $L) $(grep '^TRIS' $L)"; }
export -f one
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'one {}'
