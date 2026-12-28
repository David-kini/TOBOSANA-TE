import sys,bpy,numpy as np
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; import os; b=[o for o in bpy.data.objects if o.type=='MESH' and o.name==os.environ.get('OBJ','Corps')][0]; print('MESHES',[(o.name,len(o.data.vertices)) for o in bpy.data.objects if o.type=='MESH'])
def get():
    dg=bpy.context.evaluated_depsgraph_get(); e=b.evaluated_get(dg); m=e.to_mesh()
    P=np.array([b.matrix_world@v.co for v in m.vertices]); e.to_mesh_clear()
    H=arm.matrix_world@arm.pose.bones['Head'].matrix
    Hi=np.array(H.inverted()); P=np.c_[P,np.ones(len(P))]@Hi.T
    return P[:,:3]
act=bpy.data.actions[a[1]]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
bpy.context.scene.frame_set(0); 
for pb in arm.pose.bones: pass
ad.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update(); R=get()
ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
bpy.context.scene.frame_set(int(a[2])); bpy.context.view_layer.update(); Q=get()
d=np.linalg.norm(Q-R,axis=1)
# visage : points devant (y local?) -> on prend ceux dont R est au-dessus de 0 en y local de l'os (os vers le haut)
up=(R[:,1]>0.05)&(np.abs(R[:,0])<0.07)
print('dev max visage',d[up].max(),'p99',np.percentile(d[up],99),'n>2mm',(d[up]>0.002).sum(),'of',up.sum())
i=np.argmax(np.where(up,d,0)); print('pire point local',R[i],d[i])
for lo,hi in ((-0.03,0.0),(0.0,0.02),(0.02,0.04),(0.04,0.06)):
    m=(R[:,1]>lo)&(R[:,1]<=hi)&(np.abs(R[:,2])>0.03)&(np.abs(R[:,0])<0.07)
    if m.any(): print('bande y',lo,hi,'n',m.sum(),'dev max %.4f moy %.4f'%(d[m].max(),d[m].mean()))
print('R range', R.min(0), R.max(0))
gi={g.index:g.name for g in b.vertex_groups}
zh=(arm.matrix_world@arm.data.bones['Head'].head_local)
sel=np.where((d>0.003)&(R[:,1]>-0.005)&(np.abs(R[:,0])<0.07))[0]
import collections
print('zh',tuple(zh),'n',len(sel))
for i in sel[np.argsort(-R[sel,1])][:12]:
    v=b.data.vertices[int(i)]; w=sorted([(gi[g.group],round(g.weight,2)) for g in v.groups],key=lambda t:-t[1])
    print(np.round(R[i],3),'dev %.4f'%d[i],'z',round((b.matrix_world@v.co).z,3),'y',round((b.matrix_world@v.co).y,3),w[:3])
