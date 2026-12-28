#!/bin/bash
cd /tmp/pnj/s
b(){ /tmp/bpyenv/bin/python -I build.py $1 > /tmp/pnj/log11b_$1.txt 2>&1; echo "build $1 err=$(grep -c Traceback /tmp/pnj/log11b_$1.txt) $(grep 'BOUCHE fente' /tmp/pnj/log11b_$1.txt)"; }
export -f b
grep -v marie /tmp/pnj/all41.txt | xargs -P 4 -I{} bash -c 'b {}'
./runv10.sh $(grep -v marie /tmp/pnj/all41.txt)
