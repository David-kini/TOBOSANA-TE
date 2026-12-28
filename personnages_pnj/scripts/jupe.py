# Os de jupe/pagne : chaînes radiales qui drapent le tissu par-dessus les jambes (collision avec des capsules de jambes),
# cuites dans chaque action. Remplace les poids « cuisse » des pagnes longs, qui faisaient des tubes autour des jambes.
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
NC=16
def _seg_closest(p,a,b):
    ab=b-a; t=max(0.0,min(1.0,(p-a).dot(ab)/max(ab.length_squared,1e-9))); return a+ab*t
def long_skirts(arm):
    knee=arm.data.bones['LeftLowerLeg'].head_local.z
    out=[]
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name not in ('Pagne','Robe_jupe','Jupe'): continue
        zmin=min(v.co.z for v in o.data.vertices)
        if zmin<knee-0.12: out.append(o)
    return out
def leg_radius(body,arm):
    R={}
    for part,b0,b1 in (('cuisse','LeftUpperLeg','LeftLowerLeg'),('tibia','LeftLowerLeg','LeftFoot')):
        g=body.vertex_groups.get(b0)
        a=arm.data.bones[b0].head_local; b=arm.data.bones[b1].head_local
        d=[]
        for v in body.data.vertices:
            for ge in v.groups:
                if ge.group==g.index and ge.weight>0.6:
                    d.append((v.co-_seg_closest(v.co,a,b)).length)
        R[part]=float(np.percentile(d,85)) if d else 0.07
    return R
def setup(arm,sk):
    """crée NC chaînes de 2 os à partir des anneaux du loft et repondère la jupe"""
    me=sk.data; NV=len(me.vertices)
    # le loft est rangé anneau par anneau : retrouver NA (points par anneau) = nb de sommets à la même hauteur que le 1er
    z0=me.vertices[0].co.z; NA=sum(1 for v in me.vertices if abs(v.co.z-z0)<1e-5); NR=NV//NA
    P=np.array([v.co[:] for v in me.vertices]).reshape(NR,NA,3)
    mid=NR//2
    bpy.context.view_layer.objects.active=arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    eb=arm.data.edit_bones; hips=eb['Hips']; names=[]
    for c in range(NC):
        a=int(round(c*NA/NC))%NA
        p0=Vector(P[0,a]); p1=Vector(P[mid,a]); p2=Vector(P[NR-1,a])
        # tête légèrement vers l'intérieur pour pivoter à la taille
        b1=eb.new(f'Jupe_{sk.name}_{c}_1'); b1.head=p0; b1.tail=p1; b1.parent=hips; b1.use_deform=True
        b2=eb.new(f'Jupe_{sk.name}_{c}_2'); b2.head=p1; b2.tail=p2; b2.parent=b1; b2.use_connect=True; b2.use_deform=True
        b1.roll=0; b2.roll=0
        names.append((b1.name,b2.name,a))
    bpy.ops.object.mode_set(mode='OBJECT')
    # poids
    for g in list(sk.vertex_groups): sk.vertex_groups.remove(g)
    G={}
    gh=sk.vertex_groups.new(name='Hips')
    for n1,n2,a in names: G[n1]=sk.vertex_groups.new(name=n1); G[n2]=sk.vertex_groups.new(name=n2)
    cols=[a for _,_,a in names]
    for k in range(NR):
        for a in range(NA):
            i=k*NA+a
            # deux chaînes voisines
            f=a/NA*NC; c0=int(math.floor(f))%NC; c1=(c0+1)%NC; wa=f-math.floor(f)
            t=k/(NR-1)
            if k==0: wh,w1,w2=1.0,0.0,0.0
            elif k<mid-1: wh,w1,w2=0.0,1.0,0.0
            elif k<=mid: wh,w1,w2=0.0,0.5,0.5
            else: wh,w1,w2=0.0,0.0,1.0
            if wh: gh.add([i],wh,'REPLACE')
            for c,wc in ((c0,1-wa),(c1,wa)):
                n1,n2,_=names[c]
                if w1*wc>0: G[n1].add([i],w1*wc,'ADD')
                if w2*wc>0: G[n2].add([i],w2*wc,'ADD')
    return names
def bake(arm,names,body,actions,margin=0.035):
    R=leg_radius(body,arm)
    ad=arm.animation_data_create(); sc=bpy.context.scene
    PB=arm.pose.bones
    for n1,n2,_ in names:
        PB[n1].rotation_mode='QUATERNION'; PB[n2].rotation_mode='QUATERNION'
    rest={n:arm.data.bones[n].matrix_local.copy() for nn in names for n in nn[:2]}
    hips_rest=arm.data.bones['Hips'].matrix_local.copy()
    L={n:arm.data.bones[n].length for nn in names for n in nn[:2]}
    down=Vector((0,0,-1))
    for act in actions:
        ad.action=act
        try: ad.action_slot=act.slots[0]
        except Exception: pass
        f0,f1=[int(x) for x in act.frame_range]
        for n1,n2,_ in names: PB[n1].rotation_quaternion=Quaternion(); PB[n2].rotation_quaternion=Quaternion()
        for f in range(f0,f1+1):
            sc.frame_set(f)
            H=PB['Hips'].matrix
            caps=[]
            for s in ('Left','Right'):
                a=PB[s+'UpperLeg'].head; b=PB[s+'LowerLeg'].head; c=PB[s+'Foot'].head
                caps.append((a,b,R['cuisse']+margin)); caps.append((b,c,R['tibia']+margin))
            def push(q):
                for _ in range(2):
                    for a,b,r in caps:
                        cp=_seg_closest(q,a,b); d=q-cp
                        if d.length<r:
                            n=d.normalized() if d.length>1e-6 else Vector((q.x-(a.x+b.x)/2,q.y-(a.y+b.y)/2,0)).normalized()
                            q=cp+n*r
                return q
            heads=[];T1=[];T2=[]
            # points des jambes (cuisse + tibia), pour l'enveloppe que la jupe doit couvrir
            S=[]
            for a,b,r in caps:
                for k in range(9): S.append((a.lerp(b,k/8),r))
            floor=min(PB[s+'Toes'].head.z for s in ('Left','Right'))-0.02 if 'LeftToes' in PB else 0.0
            floor=min(floor,min(PB[s+'Foot'].head.z for s in ('Left','Right'))-0.06)
            ctr=H.translation
            def toward(p0,A,Lb):
                v=A-p0; dl=v.length
                if dl>=Lb: return p0+v*(Lb/dl)
                return A+down*(Lb-dl)
            for n1,n2,_ in names:
                M0=H@(hips_rest.inverted()@rest[n1])
                h=M0.translation; ydir=M0.to_3x3()@Vector((0,1,0))
                dhang=(ydir*0.45+down*0.55).normalized()
                hang1=h+dhang*L[n1]; hang2=hang1+down*L[n2]
                u=h-ctr; u.z=0; u=u.normalized() if u.length>1e-6 else Vector((1,0,0))
                best=None; bs=(hang2-ctr).dot(u)
                for q,r in S:
                    if (q-h).length>L[n1]+L[n2]: continue
                    sc_=(q-ctr).dot(u)+r
                    if sc_>bs: bs=sc_; best=q+u*r
                if best is None:
                    p1=hang1; p2=hang2
                else:
                    A=best
                    # au-delà du genou, le tissu retombe en rentrant vers les jambes (pas de « tonneau » jusqu'au sol)
                    tuck=Vector((ctr.x-A.x,ctr.y-A.y,0))*1.4+down
                    tuck=tuck.normalized()
                    def toward2(p0,Lb):
                        v=A-p0; dl=v.length
                        if dl>=Lb: return p0+v*(Lb/dl)
                        return A+tuck*(Lb-dl)
                    p1=toward2(h,L[n1]); p2=toward2(p1,L[n2]) if (A-p1).length>1e-4 else p1+tuck*L[n2]
                p1=push(p1); p2=push(p2)
                if p1.z<floor: p1.z=floor
                if p2.z<floor: p2.z=floor
                heads.append(h); T1.append(p1); T2.append(p2)
            # lissage entre chaînes voisines (évite que l'ourlet se déchire entre deux jambes)
            for _ in range(5):
                T1=[ (T1[i-1]+T1[i]*2+T1[(i+1)%NC])/4 for i in range(NC)]
                T2=[ (T2[i-1]+T2[i]*2+T2[(i+1)%NC])/4 for i in range(NC)]
                T1=[push(q) for q in T1]; T2=[push(q) for q in T2]
            for i,(n1,n2,_) in enumerate(names):
                h=heads[i]
                M0=H@(hips_rest.inverted()@rest[n1]); y0=(M0.to_3x3()@Vector((0,1,0))).normalized()
                dd=(T1[i]-h).normalized(); q=y0.rotation_difference(dd)
                R3=M0.to_3x3().normalized()
                b1=(R3.inverted()@q.to_matrix()@R3).to_quaternion()
                M1=Matrix.Translation(h)@(q.to_matrix()@R3).to_4x4()
                M0b=M1@(rest[n1].inverted()@rest[n2]); y0b=(M0b.to_3x3()@Vector((0,1,0))).normalized()
                dd2=(T2[i]-T1[i]).normalized(); qb=y0b.rotation_difference(dd2)
                R3b=M0b.to_3x3().normalized()
                b2=(R3b.inverted()@qb.to_matrix()@R3b).to_quaternion()
                PB[n1].rotation_quaternion=b1; PB[n1].keyframe_insert('rotation_quaternion',frame=f,group=n1)
                PB[n2].rotation_quaternion=b2; PB[n2].keyframe_insert('rotation_quaternion',frame=f,group=n2)
    ad.action=None
def skirts_v5(arm):
    """v5 : aussi les pans de blouse (médecin, Eve) et les jupes courtes : la cuisse ne doit plus traverser le tissu"""
    knee=arm.data.bones['LeftLowerLeg'].head_local.z
    out=[]
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name not in ('Pagne','Robe_jupe','Jupe'): continue   # Blouse_pans essayé puis retiré : blouse ouverte devant, les os l'écartaient en éventail
        zmin=min(v.co.z for v in o.data.vertices)
        if zmin<knee+0.12: out.append(o)
    return out
