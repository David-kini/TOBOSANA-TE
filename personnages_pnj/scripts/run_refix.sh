#!/bin/bash
cd /tmp/pnj/s
r(){ mkdir -p $(dirname $2); /tmp/bpyenv/bin/python -I refix_glb.py -- $1 $2 > /dev/null 2>&1; echo "ok $2"; }
export -f r
cat /tmp/pnj/refix_list.txt | xargs -P 4 -L 1 bash -c 'r $0 $1'
ls /tmp/pnj/v9r/*/*.glb > /tmp/pnj/v9rlist.txt; cd /tmp/pnj; split -n l/4 -d v9rlist.txt v9rpart_
for i in 0 1 2 3; do VIS=cam /tmp/bpyenv/bin/python -I s/deform_check2.py -- /tmp/pnj/dcc9r_$i.json $(cat v9rpart_0$i) > dcc9r_$i.log 2>&1 & done; wait; echo FINI
