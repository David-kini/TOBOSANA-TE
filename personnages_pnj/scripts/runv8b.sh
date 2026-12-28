#!/bin/bash
cd /tmp/pnj/s
one(){ n=$1; /tmp/bpyenv/bin/python -I build.py $n > /tmp/pnj/log9b_$n.txt 2>&1; echo "build $n $(date +%H:%M) err=$(grep -c Traceback /tmp/pnj/log9b_$n.txt)"; }
export -f one
cat /tmp/pnj/rebuild8.txt | xargs -P 2 -I{} bash -c 'one {}'
