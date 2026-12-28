# v10 : mâchoire (os « Jaw », nom du profil humanoïde Godot) tirée du morph « Mouth-Open » du Human ZBuilder,
# intérieur de la bouche foncé, et pistes de bouche (parler, crier, rire, pleurer) pour les animations.
import bpy, math, random, numpy as np
from mathutils import Vector, Quaternion, Matrix

def capture(kb):
    """à appeler AVANT shape_key_clear : déplacement de chaque sommet quand la bouche est grande ouverte (repère de l'objet FBX)"""
    if 'Mouth-Open' not in kb: return None
    B=np.array([k.co[:] for k in kb['Basis'].data]); D=np.array([k.co[:] for k in kb['Mouth-Open'].data])
    return D-B

def fit(CO,D,jh,jt):
    """pivot anatomique (articulation de la mâchoire, devant l'oreille) tiré du bout du nez ;
       angle d'ouverture tel que le menton suive le morph ; poids = déplacement réel / déplacement d'une rotation rigide"""
    hz=(CO[:,2]>jh[2])&(CO[:,2]<jt[2])&(np.abs(CO[:,0])<0.01)
    i=np.where(hz)[0][np.argmin(CO[hz,1])]; NY,NZ=CO[i,1],CO[i,2]
    k=(jt[2]-jh[2])/0.19
    piv=np.array([0.0,NY+0.085*k,NZ-0.012*k])
    m=np.linalg.norm(D,axis=1)
    r=np.hypot(CO[:,1]-piv[1],CO[:,2]-piv[2])
    top=m>0.6*m.max()
    t=float(np.median(m[top]/np.maximum(r[top],1e-4)))
    w=np.clip(1.4*m/np.maximum(r*t,1e-5),0,1)
    w[m<0.0008]=0
    # rien au-dessus de la lèvre supérieure ni derrière l'articulation
    w[(CO[:,2]>piv[2]+0.01*k)|(CO[:,1]>piv[1]+0.01)]=0
    print('NEZ',NY,NZ,'PIVOT',piv,'t',t)
    global MOUTH_C; MOUTH_C=np.array([0.0,NY+0.02*k,NZ-0.035*k])
    return piv,t,w

def add_bone(eb,piv,k=1.0):
    e=eb.new('Jaw'); e.head=Vector(piv); e.tail=Vector((0,piv[1]-0.075*k,piv[2]-0.035*k))
    e.parent=eb['Head']; e.use_connect=False; e.use_deform=True; return e

def weights(b,w,edges,smooth=2):
    """le Jaw prend la part w du poids Head ; lissé sur le maillage"""
    for it in range(smooth):
        acc=np.zeros_like(w); cnt=np.zeros_like(w)
        np.add.at(acc,edges[:,0],w[edges[:,1]]); np.add.at(acc,edges[:,1],w[edges[:,0]])
        np.add.at(cnt,edges[:,0],1); np.add.at(cnt,edges[:,1],1)
        w=np.where(w>0,0.5*w+0.5*acc/np.maximum(cnt,1),w)
    gH=b.vertex_groups.get('Head'); gJ=b.vertex_groups.get('Jaw') or b.vertex_groups.new(name='Jaw'); n=0
    # le poids automatique (chaleur) a aussi donné du Jaw au nez, aux joues... : rendu à la tête
    for v in b.data.vertices:
        j=h=0.0
        for g in v.groups:
            if g.group==gJ.index: j=g.weight
            elif g.group==gH.index: h=g.weight
        if j>0: gH.add([v.index],h+j,'REPLACE'); gJ.remove([v.index])
    for v in b.data.vertices:
        if w[v.index]<0.02: continue
        h=0.0
        for g in v.groups:
            if g.group==gH.index: h=g.weight
        if h<=0: continue
        j=h*w[v.index]; gH.add([v.index],h-j,'REPLACE'); gJ.add([v.index],j,'REPLACE'); n+=1
    print('MACHOIRE',n,'sommets')

def mouth_material(b,CO,D,w,mat):
    """faces de l'intérieur de la bouche (cachées bouche fermée) en couleur sombre"""
    from mathutils.bvhtree import BVHTree
    import bmesh
    m=np.linalg.norm(D,axis=1)
    c=MOUTH_C
    bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table(); T=BVHTree.FromBMesh(bm)
    inside=np.zeros(len(CO),bool)
    for v in bm.verts:
        p=v.co
        if (p-Vector(c)).length>0.045: continue
        hits=0; dirs=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(0.7,-0.7,0),(-0.7,-0.7,0),(0,-0.7,0.7),(0,-0.7,-0.7))
        for d in dirs:
            d=Vector(d).normalized(); h=T.ray_cast(p+d*0.0008,d,0.10)
            if h[0] is not None: hits+=1
        inside[v.index]=hits>=9
    cand=sum(1 for v in bm.verts if (v.co-Vector(c)).length<=0.045); print('BOUCHE candidats',cand,'centre',c)
    b.data.materials.append(mat); mi=len(b.data.materials)-1; k=0
    for p in b.data.polygons:
        if all(inside[i] for i in p.vertices): p.material_index=mi; k+=1
    bm.free(); print('BOUCHE interieur',k,'faces'); return k

# ------------------------------------------------------------------ pistes de mâchoire
def _q_world_x(arm,ang):
    """rotation locale du Jaw équivalente à une rotation de `ang` rad autour de l'axe X de la tête (ouvre la bouche)"""
    R=arm.data.bones['Jaw'].matrix_local.to_3x3()
    Rx=Matrix.Rotation(ang,3,'X')
    return (R.inverted()@Rx@R).to_quaternion()

def pattern(kind,nf,fps=30,seed=0):
    """ouverture 0..1 par image"""
    rnd=random.Random(seed); o=np.zeros(nf); f=0
    if kind=='ferme': return o
    while f<nf:
        if kind in ('parler','raconter','assis','emu','crier'):
            phrase=int(fps*rnd.uniform(*{'crier':(0.8,1.8),'emu':(0.6,1.6)}.get(kind,(1.2,3.0))))
            hz={'crier':3.2,'emu':3.0}.get(kind,4.3); amp={'crier':(0.55,0.95),'emu':(0.12,0.35)}.get(kind,(0.15,0.45))
            g=f;
            while g<min(nf,f+phrase):
                L=max(3,int(fps/hz*rnd.uniform(0.7,1.3))); a=rnd.uniform(*amp)
                if rnd.random()<0.12: a*=0.3
                for i in range(L):
                    if g+i<nf: o[g+i]=max(o[g+i],a*math.sin(math.pi*i/L)**0.8)
                g+=L
            f=g+int(fps*rnd.uniform(*{'emu':(0.6,1.4),'crier':(0.4,0.9)}.get(kind,(0.25,0.7))))
        elif kind=='rire':
            n=rnd.randint(4,8); g=f
            for _ in range(n):
                L=int(fps/rnd.uniform(5.0,6.5)); a=rnd.uniform(0.45,0.8)
                for i in range(L):
                    if g+i<nf: o[g+i]=max(o[g+i],0.25+a*math.sin(math.pi*i/L))
                g+=L
            f=g+int(fps*rnd.uniform(0.5,1.2))
        elif kind=='ecouter':
            f+=int(fps*rnd.uniform(2,4))
            if f<nf: o[f:f+4]=0.06
    # lissage
    k=np.array([0.25,0.5,0.25]); o=np.convolve(o,k,'same')
    return np.clip(o,0,1)

def jaw_track(arm,act,kind,seed=0,theta=0.35):
    P=arm.pose.bones['Jaw']; P.rotation_mode='QUATERNION'
    ad=arm.animation_data_create(); old=ad.action; ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=map(int,act.frame_range); o=pattern(kind,f1-f0+1,seed=seed)
    step=1 if kind!='ferme' else max(1,f1-f0)
    for i,f in enumerate(range(f0,f1+1,step)):
        P.rotation_quaternion=_q_world_x(arm,o[i]*theta); P.keyframe_insert('rotation_quaternion',frame=f)
    if kind=='ferme':
        P.rotation_quaternion=Quaternion(); P.keyframe_insert('rotation_quaternion',frame=f1)
    ad.action=old

# ------------------------------------------------------------------ fente de la bouche + cavité
def cut_mouth(b,MD,k=1.0,depth=0.028):
    """retire la fine bande de faces entre lèvre supérieure et inférieure (les sommets les plus enfoncés par le morph)
       et ferme le trou par une poche sombre vers l'intérieur. Renvoie (indices lèvre haute, lèvre basse, poche haute, poche basse, faces poche)."""
    import bmesh
    deep=MD[:,1]>float(__import__('os').environ.get('DEEP','0.6'))*MD[:,1].max()
    bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # bande = faces entièrement « profondes » + faces qui relient un sommet qui descend (lèvre du bas) à un sommet qui ne descend pas (lèvre du haut)
    Mz=np.abs(MD[:,2]).max(); dn=MD[:,2]<-0.35*Mz; upv=MD[:,2]>-float(__import__('os').environ.get('UPV','0.3'))*Mz
    zone=MD[:,1]>float(__import__('os').environ.get('ZONE','0.25'))*MD[:,1].max()
    # v10 : la fente s'arrête avant les coins (sinon « crocs » aux commissures) : les coins s'étirent
    CO0=np.array([v.co[:] for v in b.data.vertices]); xl=float(__import__('os').environ.get('XL','0.7'))*np.abs(CO0[deep,0]).max()
    zone&=np.abs(CO0[:,0])<xl; deep=deep&(np.abs(CO0[:,0])<xl)
    strip=[f for f in bm.faces if all(deep[v.index] for v in f.verts) or (all(zone[v.index] for v in f.verts) and any(dn[v.index] for v in f.verts) and any(upv[v.index] for v in f.verts))]
    if not strip: bm.free(); print('BOUCHE : pas de bande'); return None
    bmesh.ops.delete(bm,geom=strip,context='FACES_ONLY')
    bnd=[e for e in bm.edges if e.is_boundary and zone[e.verts[0].index] and zone[e.verts[1].index]]
    vb=sorted({v.index for e in bnd for v in e.verts})
    zc=np.median([bm.verts[i].co.z for i in vb])
    up=[i for i in vb if not dn[i]]; lo=[i for i in vb if dn[i]]
    # poche : on extrude le bord vers l'arrière, on resserre, puis on ferme
    ret=bmesh.ops.extrude_edge_only(bm,edges=bnd)
    nv=[e for e in ret['geom'] if isinstance(e,bmesh.types.BMVert)]
    cx=np.mean([v.co.x for v in nv]); cz=np.mean([v.co.z for v in nv])
    for v in nv:
        v.co.y+=depth*k; v.co.x=cx+(v.co.x-cx)*0.75; v.co.z=cz+(v.co.z-cz)*1.0
    nf=[f for f in ret['geom'] if isinstance(f,bmesh.types.BMFace)]
    ne=[e for e in ret['geom'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    for v in nv:
        v.co.z+= (0.004*k if v.co.z>=cz else -0.004*k)
    fill=bmesh.ops.holes_fill(bm,edges=ne,sides=0)
    pk=bmesh.ops.poke(bm,faces=fill.get('faces',[]),offset=0.0)
    cv=pk['verts']
    for v in cv: v.co.y+=0.012*k
    bm.verts.index_update(); bm.faces.index_update()
    pu=[v.index for v in nv if v.co.z>=cz]; pl=[v.index for v in nv if v.co.z<cz]
    global POKE; POKE=[v.index for v in cv]
    bag=[f.index for f in nf]+[f.index for f in pk['faces']]
    bm.faces.ensure_lookup_table(); bmesh.ops.recalc_face_normals(bm,faces=[bm.faces[i] for i in bag])
    bm.to_mesh(b.data); bm.free(); b.data.update()
    print('BOUCHE fente',len(strip),'faces retirees, poche',len(bag),'faces, levres',len(up),len(lo))
    return dict(up=up,lo=lo,pu=pu,pl=pl,bag=bag,zup=np.where(zone&upv)[0],zdn=np.where(zone&dn)[0])

def extend_w(w,n,cut):
    w2=np.zeros(n); w2[:len(w)]=w
    if cut:
        w2[cut['zup']]=0.0; w2[cut['zdn']]=np.maximum(w2[cut['zdn']],0.9)
        for i in cut['lo']: w2[i]=1.0
        for i in cut['up']: w2[i]=0.0
        for i in cut['pl']: w2[i]=1.0
        for i in cut['pu']: w2[i]=0.0
        for i in POKE: w2[i]=0.5
    return w2

def bag_material(b,cut,mat):
    b.data.materials.append(mat); mi=len(b.data.materials)-1
    for i in cut['bag']: b.data.polygons[i].material_index=mi
