#!/bin/bash
cd /tmp/pnj/s
one(){ n=$1; L=/tmp/pnj/log8_$n.txt
 if [ "$n" = fille ] || [ "$n" = adolescente ] || [ "$n" = petite_fille ] || [ "$n" = femme_grande ] || [ "$n" = enseignante ]; then JUPE_V4=1 /tmp/bpyenv/bin/python -I export9.py $n > $L 2>&1; else /tmp/bpyenv/bin/python -I export9.py $n > $L 2>&1; fi
 echo "fin $n $(date +%H:%M) err=$(grep -c Traceback $L) $(grep '^TRIS' $L)"; }
export -f one
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'one {}'
