#!/bin/bash
cd /tmp/pnj
until [ $(grep -c "^fin" runv10.log) -ge 40 ] && ! pgrep -f export11.py >/dev/null; do sleep 15; done
ls v10/*/*.glb > v10list.txt
r(){ n=$(basename $(dirname $1)); mkdir -p /tmp/pnj/v10s/$n; /tmp/bpyenv/bin/python -I s/jaw_scale.py -- $1 /tmp/pnj/v10s/$n/$(basename $1) 0.55 > /dev/null 2>&1; echo "ok $1"; }
export -f r
cat v10list.txt | xargs -P 4 -I{} bash -c 'r {}'
ls v10s/*/*.glb > v10slist.txt; split -n l/4 -d v10slist.txt v10spart_
for i in 0 1 2 3; do VIS=cam /tmp/bpyenv/bin/python -I s/deform_check2.py -- /tmp/pnj/dcc10_$i.json $(cat v10spart_0$i) > dcc10_$i.log 2>&1 & done; wait; echo FINI
