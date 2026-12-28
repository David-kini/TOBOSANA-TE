#!/bin/bash
cd /tmp/pnj/s
b(){ /tmp/bpyenv/bin/python -I build.py $1 > /tmp/pnj/log10b_$1.txt 2>&1; echo "build $1 err=$(grep -c Traceback /tmp/pnj/log10b_$1.txt)"; }
export -f b
grep -v pasteur /tmp/pnj/all41.txt | xargs -P 4 -I{} bash -c 'b {}'
./runv9.sh $(grep -v pasteur /tmp/pnj/all41.txt)
