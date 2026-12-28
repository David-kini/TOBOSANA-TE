#!/bin/bash
cd /tmp/pnj/s
one(){ n=$1; /tmp/bpyenv/bin/python -I export5.py $n > /tmp/pnj/logy_$n.txt 2>&1; echo "fin $n err=$(grep -c Traceback /tmp/pnj/logx_$n.txt) $(grep '^TRIS' /tmp/pnj/logx_$n.txt)"; }
export -f one
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'one {}'
