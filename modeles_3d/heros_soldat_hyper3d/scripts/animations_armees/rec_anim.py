import sys, json; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
name,outp=sys.argv[-2],sys.argv[-1]
arm,me=load(); ak=load_ak()
n=frames(name); rec={}; aks=[]
for f in range(n+1):
    apply(arm,ak,name,f if f<n else 0)
    aks.append([list(r) for r in ak.matrix_world])
    for pb in arm.pose.bones:
        q=Quaternion(pb.rotation_quaternion); q.normalize()
        if rec.get(pb.name) and Quaternion(rec[pb.name][-1][1]).dot(q)<0: q.negate()
        loc=list(pb.location) if pb.name=='Hips' else [0,0,0]
        rec.setdefault(pb.name,[]).append((loc,list(q)))
json.dump({'rec':rec,'ak':aks},open(outp,'w'))
print("REC",name,n,flush=True)
