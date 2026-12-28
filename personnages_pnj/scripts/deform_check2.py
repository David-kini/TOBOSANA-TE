# Contrôle automatique v2 : « ce qui doit rester caché ressort-il ? »
# Au repos (pose de liaison), on note pour chaque couche intérieure (corps, pantalon, tunique...) les points
# qui sont SOUS une couche extérieure (à moins de 3 cm). Dans chaque animation (4 instants), si l'un de ces points
# passe de plus de 4 mm DEVANT la couche qui le couvrait, c'est une traversée visible (peau ou tissu qui perce).
import sys,bpy,json
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; glbs=a[1:]
SKIP=('Icosphere','Cylinder','Stethoscope','Semelle','Chignon','Cheveux')
HAND=('Hand','Thumb','Index','Middle','Ring','Little')
def world(o,dg):
    oe=o.evaluated_get(dg); m=oe.to_mesh(); W=o.matrix_world; R=W.to_3x3()
    V=[W@v.co for v in m.vertices]; N=[(R@v.normal).normalized() for v in m.vertices]
    F=[p.vertices[:] for p in m.polygons]; oe.to_mesh_clear(); return V,F,N
res={}
import math
from mathutils import Vector
import os
CAM=os.environ.get('VIS')=='cam'
CAMS=[Vector((math.cos(a)*0.94,math.sin(a)*0.94,0.34)).normalized() for a in [k*math.pi/4 for k in range(8)]]+[Vector((0,0,1))]
import os
DUMP=os.environ.get('DUMP'); DUMP=(DUMP.split('@')[0],int(DUMP.split('@')[1])) if DUMP else None; dumped=[]
for glb in glbs:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene
    meshes=[o for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith(SKIP)]
    body=bpy.data.objects.get('Corps')
    gi={g.index:g.name for g in body.vertex_groups}
    handv=set(v.index for v in body.data.vertices if v.groups and any(h in gi.get(max(v.groups,key=lambda e:e.weight).group,'') for h in HAND))
    ad=arm.animation_data_create(); ad.action=None
    for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
    sc.frame_set(0); dg=bpy.context.evaluated_depsgraph_get()
    G={o.name:world(o,dg) for o in meshes}
    # suivi : (intérieur, extérieur) -> indices des points de l'intérieur couverts au repos
    track={}
    for A in meshes:
        VA,FA,_=G[A.name]
        if len(FA)<20: continue
        bvh=BVHTree.FromPolygons(VA,FA)
        for B in meshes:
            if B is A: continue
            VB,_,NB=G[B.name]; idx=[]
            for i,p in enumerate(VB):
                co,nr,fi,d=bvh.ray_cast(p+NB[i]*0.0005,NB[i],0.06)   # la couche A est-elle juste devant ce point ?
                if co is not None: idx.append(i)
            if len(idx)>=10 and (B is not body or True): track[(B.name,A.name)]=idx
    # une couche ne peut pas être à la fois dessus et dessous de l'autre : on garde le sens majoritaire
    for (b_,a_) in list(track):
        if (a_,b_) in track and len(track[(a_,b_)])>=len(track[(b_,a_)]): del track[(b_,a_)]
    tot=0; totm=0; rep=[]; worst=(0,'',0); totold=0
    for act in bpy.data.actions:
        ad.action=act
        try: ad.action_slot=act.slots[0]
        except Exception: pass
        f0,f1=act.frame_range
        for t in (0.0,0.2,0.4,0.6,0.8,1.0):
            f=int(f0+(f1-f0)*t); sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
            P={o.name:world(o,dg) for o in meshes}; bv={}
            n=0; nm=0; nold=0; deep=0.0; where={}
            for (bn,an),idx in track.items():
                if an not in bv: bv[an]=BVHTree.FromPolygons(P[an][0],P[an][1])
                VB=P[bn][0]; NB=P[bn][2]
                for i in idx:
                    # la couche qui couvrait ce point est-elle passée DERRIÈRE lui ? (rayon vers l'intérieur)
                    co,nr,fi,d=bv[an].ray_cast(VB[i],-NB[i],0.03)
                    if co is None or nr.dot(NB[i])<0.3: continue
                    s=d
                    if s>0.004:
                        # encore caché par une autre couche juste devant ? alors invisible : on ne compte pas
                        hid=False
                        for on in P:
                            if on not in bv: bv[on]=BVHTree.FromPolygons(P[on][0],P[on][1])
                            # rayon vers l'extérieur sur 30 cm : s'il touche quelque chose, le point est dans un pli ou caché
                            h=bv[on].ray_cast(VB[i]+NB[i]*0.002,NB[i],0.30)
                            if h[0] is not None: hid=True; break
                        if hid: continue
                        seen=True
                        if CAM:
                            # v7 : visible d'au moins une caméra de jeu (8 directions autour à 20° + 1 au-dessus) ?
                            seen=False
                            for dv in CAMS:
                                if dv.dot(NB[i])<0.1: continue
                                blk=False
                                for on in P:
                                    if bv[on].ray_cast(VB[i]+dv*0.003,dv,3.0)[0] is not None: blk=True; break
                                if not blk: seen=True; break
                        if bn=='Corps' and i in handv: nm+=1; continue   # main qui sort de la manche : normal
                        nold+=1
                        if not seen: continue
                        n+=1; deep=max(deep,s); key=f'{bn}>{an}'; where[key]=where.get(key,0)+1
                        if DUMP and act.name==DUMP[0] and f==DUMP[1]: dumped.append((key,tuple(VB[i])))
            tot+=n; totm+=nm; totold+=nold
            if n>worst[0]: worst=(n,f'{act.name}@{f}',round(deep*1000,1))
            if n>=10: rep.append((act.name,f,n,round(deep*1000,1),where))
    k=glb.split('/')[-1]; res[k]={'total':tot,'total_ancienne_mesure':totold,'main_hors_manche':totm,'pire':worst,'poses_signalees':rep,'couches':[f'{b}>{a}' for b,a in track]}
    print('CHECK',k,'total',tot,'ancienne',totold,'pire',worst,'poses>=10pts',len(rep),flush=True)
json.dump(res,open(out,'w'),indent=1,ensure_ascii=False)
if DUMP: json.dump(dumped,open(out+'.pts','w'))
