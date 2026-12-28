#!/bin/bash
# ré-export v5 (export7 : tête/mains à part, ceinture collée, tissu intérieur caché retiré), 3 en parallèle
cd /tmp/pnj/s
one(){ n=$1; L=/tmp/pnj/log6_$n.txt
 /tmp/bpyenv/bin/python -I export7.py $n > $L 2>&1
 echo "fin $n $(date +%H:%M) err=$(grep -c Traceback $L) $(grep '^TRIS' $L)"; }
export -f one
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'one {}'
