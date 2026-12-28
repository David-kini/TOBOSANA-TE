# Bibliothèque PNJ MAKILA : corps Human ZBuilder + squelette 52 os + vêtements paramétriques
import sys, json, math, heapq
import bpy, bmesh, numpy as np
from mathutils import Vector, kdtree
FBX='/mnt/project-files/modeles_3d/human_zbuilder_v1/Human_ZBuilder_morphs.fbx'
JFILE='/mnt/project-files/modeles_3d/human_zbuilder_v1/rig/scripts/joints.json'
TEXD='/tmp/pnj/tex/'
SKIN='/tmp/pnj/out/h-afro-2k.jpg'

class Ctx: pass
C=Ctx()

def mat_skin(dark):
    m=bpy.data.materials.new('Peau'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
    im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(SKIN)
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
    mx.inputs[7].default_value=(dark,dark*0.93,dark*0.88,1)
    nt.links.new(im.outputs['Color'],mx.inputs[6]); nt.links.new(mx.outputs[2],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=0.55; return m
_MATS={}
def mat(name,col=None,tex=None,scale=1.0,rough=0.85,metal=0.0):
    key=(name,col,tex,scale)
    if key in _MATS: return _MATS[key]
    m=bpy.data.materials.new(name); m.use_nodes=True; m.use_backface_culling=False
    nt=m.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    if tex:
        im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(TEXD+tex)
        if scale!=1:
            tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,1)
            nt.links.new(tc.outputs['UV'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],im.inputs['Vector'])
        if col:
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*col,1)
            nt.links.new(im.outputs['Color'],mx.inputs[6]); nt.links.new(mx.outputs[2],bs.inputs['Base Color'])
        else: nt.links.new(im.outputs['Color'],bs.inputs['Base Color'])
    else: bs.inputs['Base Color'].default_value=(*col,1)
    _MATS[key]=m; return m

# ------------------------------------------------------------------ corps + squelette
def body(cfg):
    _MATS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    b=bpy.data.objects['Human_Builder']
    for o in list(bpy.data.objects):
        if o is not b: bpy.data.objects.remove(o,do_unlink=True)
    b.animation_data_clear(); b.data.shape_keys.animation_data_clear()
    MW=b.matrix_world.copy(); b.parent=None; b.matrix_world=MW
    kb=b.data.shape_keys.key_blocks
    base=np.array([MW@k.co for k in kb['Basis'].data])
    for k in kb: k.value=cfg['morph'].get(k.name,0.0)
    import bouche; _MD=bouche.capture(kb)   # v10 : bouche ouverte
    b.shape_key_add(name='MIX',from_mix=True)
    mix=[k.co.copy() for k in b.data.shape_keys.key_blocks['MIX'].data]
    b.shape_key_clear()
    for v,c in zip(b.data.vertices,mix): v.co=c
    bpy.context.view_layer.objects.active=b; b.select_set(True)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    M=np.array([v.co[:] for v in b.data.vertices]); M[:,2]-=M[:,2].min()
    s=cfg['height']/M[:,2].max(); M*=s
    MD=(s*(_MD@np.array(MW.to_3x3()).T)) if _MD is not None else None
    for v,c in zip(b.data.vertices,M): v.co=c
    b.name='Corps'
    _cut=bouche.cut_mouth(b,MD,cfg['height']/1.75) if MD is not None else None
    for p in b.data.polygons: p.use_smooth=True
    JO=json.load(open(JFILE))
    kd=kdtree.KDTree(len(base))
    for i,c in enumerate(base): kd.insert(c,i)
    kd.balance()
    def tr(p,r):
        near=kd.find_range(p,r)
        if len(near)<8: near=kd.find_n(p,24)
        idx=[n[1] for n in near]; cb=base[idx].mean(0); cm=M[idx].mean(0)
        sb=np.sqrt(((base[idx]-cb)**2).sum(1).mean()); sm=np.sqrt(((M[idx]-cm)**2).sum(1).mean())
        return cm+(np.array(p)-cb)*(sm/max(sb,1e-6))
    J={k:tr(v,0.09) for k,v in JO.items() if k!='L'}
    for k in J: J[k][0]=0.0
    L={}
    for k,v in JO['L'].items():
        L[k]=[tr(p,0.02) for p in v] if isinstance(v[0],list) else tr(v,0.03 if k in('Toes','ToesTip') else 0.05)
    ad=bpy.data.armatures.new('Squelette'); arm=bpy.data.objects.new('Squelette',ad)
    bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb=ad.edit_bones
    def B(n,h,t,par=None,conn=False,deform=True):
        e=eb.new(n); e.head=Vector(h); e.tail=Vector(t)
        if par: e.parent=eb[par]; e.use_connect=conn
        e.use_deform=deform
    B('Root',(0,0,0),(0,0.15,0),deform=False)
    B('Hips',J['Hips'],J['Spine'],'Root'); B('Spine',J['Spine'],J['Chest'],'Hips',True)
    B('Chest',J['Chest'],J['UpperChest'],'Spine',True); B('UpperChest',J['UpperChest'],J['Neck'],'Chest',True)
    B('Neck',J['Neck'],J['Head'],'UpperChest',True); B('Head',J['Head'],J['HeadTop'],'Neck',True)
    if MD is not None:
        _piv,_th,_jw=bouche.fit(M,MD,J['Head'],J['HeadTop']); bouche.add_bone(eb,_piv,cfg['height']/1.75)
    for side,sg in (('Left',1),('Right',-1)):
        m=lambda p:(p[0]*sg,p[1],p[2])
        B(side+'UpperLeg',m(L['UpperLeg']),m(L['LowerLeg']),'Hips'); B(side+'LowerLeg',m(L['LowerLeg']),m(L['Foot']),side+'UpperLeg',True)
        B(side+'Foot',m(L['Foot']),m(L['Toes']),side+'LowerLeg',True); B(side+'Toes',m(L['Toes']),m(L['ToesTip']),side+'Foot',True)
        B(side+'Shoulder',m(L['Shoulder']),m(L['UpperArm']),'UpperChest'); B(side+'UpperArm',m(L['UpperArm']),m(L['LowerArm']),side+'Shoulder',True)
        B(side+'LowerArm',m(L['LowerArm']),m(L['Hand']),side+'UpperArm',True); B(side+'Hand',m(L['Hand']),m(L['Middle'][0]),side+'LowerArm',True)
        th=L['Thumb']; B(side+'ThumbMetacarpal',m(th[0]),m(th[1]),side+'Hand')
        B(side+'ThumbProximal',m(th[1]),m(th[2]),side+'ThumbMetacarpal',True); B(side+'ThumbDistal',m(th[2]),m(th[3]),side+'ThumbProximal',True)
        for f in ('Index','Middle','Ring','Little'):
            p=L[f]; B(side+f+'Proximal',m(p[0]),m(p[1]),side+'Hand')
            B(side+f+'Intermediate',m(p[1]),m(p[2]),side+f+'Proximal',True); B(side+f+'Distal',m(p[2]),m(p[3]),side+f+'Intermediate',True)
    bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.selected_objects: o.select_set(False)
    b.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    _rigid_head(b,arm,cfg['height'])
    if MD is not None:
        ed=np.array([e.vertices[:] for e in b.data.edges]); bouche.weights(b,bouche.extend_w(_jw,len(b.data.vertices),_cut),ed)
        arm['jaw_theta']=float(min(abs(_th),0.45)); print('PIVOT MACHOIRE',_piv,'angle max',math.degrees(abs(_th)))
    C.nz=sum(1 for v in b.data.vertices if not any(g.weight>0.001 for g in v.groups))
    b.data.materials.clear(); b.data.materials.append(mat_skin(cfg.get('dark',0.72)))
    if _cut: bouche.bag_material(b,_cut,mat('Bouche',(0.16,0.04,0.04),rough=0.6))
    C.b=b; C.arm=arm; C.J=J; C.L=L
    GI={g.index:g.name for g in b.vertex_groups}; C.GI=GI
    CO=np.array([v.co[:] for v in b.data.vertices]); C.CO=CO
    W={}
    for v in b.data.vertices:
        for g in v.groups:
            W.setdefault(GI[g.group],np.zeros(len(CO)))[v.index]=g.weight
    C.W=W
    def ws(names): return sum((W[n] for n in names if n in W),np.zeros(len(CO)))
    C.ws=ws
    ARML=[s+n for s in ('Left','Right') for n in ('UpperArm','LowerArm','Hand')]+[s+f+x for s in ('Left','Right') for f in ('Thumb','Index','Middle','Ring','Little') for x in ('Metacarpal','Proximal','Intermediate','Distal')]
    C.isarm=ws(ARML)>0.5
    C.ishand=ws([n for n in ARML if 'Arm' not in n])>0.5
    ap=np.full(len(CO),-1.0)
    for i in np.where(C.isarm)[0]:
        sg=1 if CO[i,0]>0 else -1; a=np.array([L['UpperArm'][0]*sg,*L['UpperArm'][1:]]); h=np.array([L['Hand'][0]*sg,*L['Hand'][1:]])
        d=h-a; ap[i]=np.dot(CO[i]-a,d)/np.dot(d,d)
    C.APAR=ap
    C.head=ws(['Head','Neck'])>0.5
    C.headonly=ws(['Head'])>0.5
    C.ZW=J['Spine'][2]; C.ZHIP=J['Hips'][2]; C.ZNECK=J['Neck'][2]; C.ZKNEE=L['LowerLeg'][2]; C.ZANK=L['Foot'][2]
    C.HZ=J['Head'][2]; C.Hh=J['HeadTop'][2]-J['Head'][2]; C.H=cfg['height']
    hv=np.where(C.headonly)[0]; i=hv[np.argmin(CO[hv,1])]; C.NZ=CO[i,2]; C.NY=CO[i,1]
    mid=(np.abs(CO[:,0])<0.006)&(CO[:,2]>0.25)&(CO[:,2]<C.ZHIP); C.CROTCH=CO[mid,2].min() if mid.any() else C.ZHIP-0.08
    C.cover=np.zeros(len(CO),bool)   # sommets du corps couverts (pour la version allégée)
    C.objs=[]
    return C

# ------------------------------------------------------------------ outils coques
def _bind(o,smooth=0):
    b=C.b
    for g in b.vertex_groups:
        if g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    dt=o.modifiers.new('poids','DATA_TRANSFER'); dt.object=b; dt.use_vert_data=True; dt.data_types_verts={'VGROUP_WEIGHTS'}
    dt.vert_mapping='POLYINTERP_NEAREST'; dt.layers_vgroup_select_src='ALL'; dt.layers_vgroup_select_dst='NAME'
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='poids')
    if smooth:
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
        bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=smooth)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    _attach(o)
def _attach(o):
    o.parent=C.arm; m=o.modifiers.new('Armature','ARMATURE'); m.object=C.arm; C.objs.append(o)
def rigid(o,bone):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    g=o.vertex_groups.new(name=bone); g.add(list(range(len(o.data.vertices))),1.0,'REPLACE'); _attach(o)

def _rigid_head(b,arm,height):
    """v9 : le poids automatique donnait 20-30 % de Neck à la bouche, au menton et à l'arrière du crâne :
       tête penchée = bas du visage écrasé dans le cou. Au-dessus de l'articulation de la tête, la part Head
       de (Head+Neck) est forcée vers 1 (rampe de 4 cm à l'échelle du personnage autour de l'articulation)."""
    gH=b.vertex_groups.get('Head'); gN=b.vertex_groups.get('Neck')
    if gH is None or gN is None: return
    zh=(arm.matrix_world@arm.data.bones['Head'].head_local).z; k=height/1.75; z0=zh-0.025*k; z1=zh+0.015*k
    n=0
    for v in b.data.vertices:
        h=nk=0.0
        for g in v.groups:
            if g.group==gH.index: h=g.weight
            elif g.group==gN.index: nk=g.weight
        S=h+nk
        if S<1e-4: continue
        z=(b.matrix_world@v.co).z; t=min(max((z-z0)/(z1-z0),0.0),1.0); t=t*t*(3-2*t)
        if t<=0 or h/S>=t: continue
        H=S*t; gH.add([v.index],H,'REPLACE'); gN.add([v.index],S-H,'REPLACE'); n+=1
    print('TETE RIGIDE',n,'sommets')

def shell(name,mask,offset,material,smooth=10,taper=0.02,prof=None,edge_smooth=18,cover=True,weight_smooth=0,keep_uv=True,pin=False,floor=0.35):
    """coque : faces du corps dont tous les sommets sont dans mask ; bord lissé ; gonflée selon la normale
       offset * profil(z) * rampe(distance au bord)"""
    b=C.b; bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table()
    keepset=set(f for f in bm.faces if all(mask[v.index] for v in f.verts))
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in keepset],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    # supprimer les petits îlots
    bm.verts.ensure_lookup_table()
    seen=set(); islands=[]
    for v in bm.verts:
        if v in seen: continue
        st=[v]; isl=[]; seen.add(v)
        while st:
            x=st.pop(); isl.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        islands.append(isl)
    for isl in islands:
        if len(isl)<60: bmesh.ops.delete(bm,geom=isl,context='VERTS')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    # lissage du bord (escaliers du masque)
    bnd=[v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    for it in range(edge_smooth):
        new={}
        for v in bnd:
            nb=[e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb)==2: new[v]=v.co*0.5+(nb[0].co+nb[1].co)*0.25
        for v,c in new.items(): v.co=c
    # distance au bord (Dijkstra)
    dist={v:0.0 for v in bnd}; pq=[(0.0,i,v) for i,v in enumerate(bnd)]; heapq.heapify(pq); cnt=len(pq)
    while pq:
        d,_,v=heapq.heappop(pq)
        if d>dist.get(v,1e9) or d>taper: continue
        for e in v.link_edges:
            y=e.other_vert(v); nd=d+e.calc_length()
            if nd<dist.get(y,1e9): dist[y]=nd; cnt+=1; heapq.heappush(pq,(nd,cnt,y))
    wt=[]
    for v in bm.verts:
        r=min(dist.get(v,taper)/taper,1.0) if taper>0 else 1.0
        r=floor+(1-floor)*(r*r*(3-2*r))
        p=prof(v.co.z) if prof else 1.0
        wt.append(r*p)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    me.materials.append(material)
    for p in me.polygons: p.use_smooth=True
    g=o.vertex_groups.new(name='_off'); 
    for i,w in enumerate(wt): g.add([i],w,'REPLACE')
    if smooth:
        m=o.modifiers.new('lisse','CORRECTIVE_SMOOTH'); m.iterations=smooth; m.use_only_smooth=True; m.smooth_type='LENGTH_WEIGHTED'; m.use_pin_boundary=pin
    d=o.modifiers.new('gonfle','DISPLACE'); d.direction='NORMAL'; d.strength=offset; d.mid_level=0; d.vertex_group='_off'
    bpy.context.view_layer.objects.active=o
    for mm in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mm.name)
    o.vertex_groups.clear()
    _push_out(o,offset*0.6)
    if cover: C.cover|=mask
    _bind(o,weight_smooth); return o

_BVH=[None]
def _push_out(o,mind):
    """le lissage fait rentrer le tissu dans le corps (seins, muscles) : on le repousse à mind du corps"""
    from mathutils.bvhtree import BVHTree
    if _BVH[0] is None or _BVH[0][0]!=id(C.b.data):
        bm=bmesh.new(); bm.from_mesh(C.b.data); _BVH[0]=(id(C.b.data),BVHTree.FromBMesh(bm)); bm.free()
    T=_BVH[0][1]; n=0
    for v in o.data.vertices:
        loc,nor,idx,d=T.find_nearest(v.co)
        if loc is None: continue
        s=(v.co-loc).dot(nor)
        if s<mind: v.co=v.co+nor*(mind-s); n+=1
    return n
def loft(name,rings,material,weights_fn,uv_scale=1.0,close=True):
    """surface à partir d'anneaux (liste de listes de points), UV cylindriques"""
    NA=len(rings[0]); NR=len(rings)
    verts=[p for R in rings for p in R]; faces=[]
    for k in range(NR-1):
        for a in range(NA if close else NA-1):
            faces.append((k*NA+a,k*NA+(a+1)%NA,(k+1)*NA+(a+1)%NA,(k+1)*NA+a))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(material)
    uv=me.uv_layers.new(name='UVMap')
    P=np.array(verts).reshape(NR,NA,3)
    arc=np.zeros((NR,NA+1))
    for k in range(NR):
        seg=np.linalg.norm(np.roll(P[k],-1,0)-P[k],axis=1); arc[k,1:]=np.cumsum(seg)
    hgt=np.zeros(NR); hgt[1:]=np.cumsum(np.linalg.norm(P[1:,0]-P[:-1,0],axis=1))
    U=2.2
    for f in me.polygons:
        ks=[me.loops[l].vertex_index//NA for l in f.loop_indices]; as_=[me.loops[l].vertex_index%NA for l in f.loop_indices]
        wrap=close and (max(as_)==NA-1 and min(as_)==0)
        for li,k,a in zip(f.loop_indices,ks,as_):
            if wrap and a==0: a=NA
            uv.data[li].uv=(arc[k,a]/U,-hgt[k]/U)
    for p in me.polygons: p.use_smooth=True
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    groups={}
    for v in o.data.vertices:
        for bn,w in weights_fn(v.co).items():
            if bn not in groups: groups[bn]=o.vertex_groups.new(name=bn)
            groups[bn].add([v.index],w,'REPLACE')
    _attach(o); return o

def slab(zz,tol=0.015,noarm=True):
    m=(np.abs(C.CO[:,2]-zz)<tol)
    if noarm: m&=~C.isarm
    return C.CO[m]

def hull_ring(zz,margin,NA=48,smooth=3,xscale=1.0,pts=None):
    s=slab(zz) if pts is None else pts; c=s[:,:2].mean(0); P=[]
    for a in range(NA):
        th=2*math.pi*a/NA; d=np.array([math.cos(th),math.sin(th)])
        r=((s[:,:2]-c)@d).max()+margin; P.append([c[0]+r*d[0]*xscale,c[1]+r*d[1],zz])
    P=np.array(P)
    for it in range(smooth): P[:,:2]=(np.roll(P[:,:2],1,0)+2*P[:,:2]+np.roll(P[:,:2],-1,0))/4
    return P.tolist()

def skirt_weights(z0,z1,legs=0.8):
    def f(co):
        t=min(max((z0-co.z)/max(z0-z1,1e-3),0),1)**1.2*(legs if legs>=0.8 else min(legs,0.6)); sx=1/(1+math.exp(-co.x/0.055))
        w={'Hips':1-t,'LeftUpperLeg':t*sx,'RightUpperLeg':t*(1-sx)}
        return {k:v for k,v in w.items() if v>0.001}
    return f

def skirt(name,material,z0,z1,m0=0.015,m1=0.05,NR=10,legs=0.8,uv_scale=3,cover=True):
    """jupe/pagne/pans de veste ou blouse : anneaux autour des deux jambes"""
    rings=[]
    for k in range(NR):
        t=k/(NR-1); zz=z0+(z1-z0)*t; rings.append(hull_ring(zz,m0+(m1-m0)*t*t))
    o=loft(name,rings,material,skirt_weights(z0,z1,legs),uv_scale)
    if cover:
        z=C.CO[:,2]; C.cover|=(z<z0-0.03)&(z>z1+0.02)&~C.isarm
    return o

# ------------------------------------------------------------------ vêtements
def _x(): return C.CO[:,0]
def _y(): return C.CO[:,1]
def _z(): return C.CO[:,2]
def neck_cut(style,depth=None):
    x,y,z=_x(),_y(),_z(); ZN=C.ZNECK
    nk=C.ws(['Neck','Head'])>0.55
    r=_neck_cut(style,depth,x,y,z,ZN)
    return r|nk
def _neck_cut(style,depth,x,y,z,ZN):
    if style=='rond': return ((y<0)&(z>ZN-0.075)&(np.abs(x)<0.05))
    if style=='v':
        d=depth or 0.14; zt=ZN-d; return ((y<0)&(z>zt)&(np.abs(x)<(z-zt)*0.9+0.012))
    if style=='ouvert':
        d=depth or 0.30; zt=ZN-d; return ((y<0)&(z>zt)&(np.abs(x)<(z-zt)*0.45+0.02))
    if style=='col': return ((y<0)&(z>ZN-0.10)&(np.abs(x)<(z-(ZN-0.10))*0.7+0.01))
    if style=='bustier': return (z>ZN-0.12)
    return np.zeros(len(z),bool)

def top(name,material,sleeve=0.4,bottom=None,neck='rond',neck_depth=None,offset=0.008,smooth=12,loose=0.0,cover=True):
    """haut : sleeve = longueur de manche (0 = sans manche, 0.45 = courte, 0.93 = longue)"""
    z=_z(); bottom=C.ZHIP-0.03 if bottom is None else bottom
    arm_ok=C.isarm&(C.APAR<sleeve)&(C.APAR>-5)
    if sleeve<=0.02:   # sans manches : couper l'emmanchure
        arm_ok=np.zeros_like(C.isarm)
    m=(~C.isarm|arm_ok)&(z>bottom)&~C.head&~neck_cut(neck,neck_depth)
    if sleeve<=0.02:
        sh=np.array([C.L['UpperArm'][0]-0.02]); m&=~((np.abs(_x())>sh[0])&(z>C.L['UpperArm'][2]-0.12))
    prof=(lambda zz:1.0+loose*max(0,(C.ZNECK-0.15-zz))/0.4) if loose else None
    return shell(name,m,offset,material,smooth=max(smooth*4,80),prof=prof,cover=cover,pin=True)

def pants(name,material,bottom=None,top_z=None,offset=0.012,flare=0.03,m0=0.014,NR=16,smooth=30):
    """pantalon : coque bassin + un tube par jambe (tissu qui tombe droit)"""
    z=_z(); x=_x(); bottom=C.ZANK+0.035 if bottom is None else bottom; top_z=C.ZW+0.03 if top_z is None else top_z
    cz=C.CROTCH
    m=(~C.isarm)&(z<top_z)&(z>cz-0.035)
    o=shell(name,m,offset,material,smooth=smooth)
    legs=[]
    for sg,side in ((1,'Left'),(-1,'Right')):
        rings=[]; z0=cz-0.005
        for k in range(NR):
            t=k/(NR-1); zz=z0+(bottom-z0)*t
            pts=C.CO[(np.abs(z-zz)<0.012)&~C.isarm&(x*sg>0.004)]
            rings.append(hull_ring(zz,m0+(flare-m0)*t,NA=28,pts=pts))
        lo=loft(name+'_'+side,rings,material,lambda co:{},uv_scale=2)
        C.objs.remove(lo); lo.parent=None; lo.modifiers.clear()
        for g in list(lo.vertex_groups): lo.vertex_groups.remove(g)
        _bind(lo)
        legs.append(lo)
    C.cover|=(~C.isarm)&(z<cz)&(z>bottom+0.02)
    return o

def _shoe_round(o,feet,mind=0.010,iters=300,proj_every=5):
    """v8 : bout de chaussure arrondi (plus d'orteils dessinés) : lissage laplacien de l'avant du pied sous contrainte
       (lisse puis repousse à `mind` de la peau → membrane tendue au-dessus des orteils)"""
    from mathutils.bvhtree import BVHTree
    fy=C.CO[feet&(_z()<0.06)][:,1]; y0,y1=fy.min(),fy.max(); ycut=y0+0.45*(y1-y0)
    me=o.data; W=o.matrix_world; Wi=W.inverted()
    bb=bmesh.new(); bb.from_mesh(C.b.data); T=BVHTree.FromBMesh(bb)
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    P=np.array([tuple(W@v.co) for v in bm.verts])
    # poids : 1 à l'avant, rampe de 2 cm vers l'arrière ; bords fixes
    w=np.clip((ycut+0.02-P[:,1])/0.02,0,1)
    for v in bm.verts:
        if v.is_boundary: w[v.index]=0
    idx=np.where(w>0)[0]
    nb=[[e.other_vert(bm.verts[k]).index for e in bm.verts[k].link_edges] for k in idx]
    L=max(len(n) for n in nb); NB=np.array([n+[n[0]]*(L-len(n)) for n in nb]); CNT=np.array([len(n) for n in nb])
    mask=np.arange(L)[None,:]<CNT[:,None]
    for it in range(iters):
        avg=(P[NB]*mask[:,:,None]).sum(1)/CNT[:,None]
        P[idx]=P[idx]+(avg-P[idx])*(0.5*w[idx])[:,None]
        if it%proj_every==0 or it==iters-1:
            for k in idx:
                q=Vector(P[k]); loc,nor,_,_=T.find_nearest(q,0.05)
                if loc is None: continue
                s_=(q-loc).dot(nor)
                if s_<mind: P[k]=tuple(q+nor*(mind-s_))
    # passes finales sans contrainte : efface les bosses laissées par les orteils (le pied caché est retiré à l'export)
    for it in range(60):
        avg=(P[NB]*mask[:,:,None]).sum(1)/CNT[:,None]
        P[idx]=P[idx]+(avg-P[idx])*(0.5*w[idx])[:,None]
        if it%10==9:   # garde-fou léger : jamais dans la peau (bout des orteils)
            for k in idx:
                q=Vector(P[k]); loc,nor,_,_=T.find_nearest(q,0.05)
                if loc is not None and (q-loc).dot(nor)<0.004: P[k]=tuple(q+nor*(0.004-(q-loc).dot(nor)))
    for k in idx: bm.verts[k].co=Wi@Vector(P[k])
    bm.to_mesh(me); bm.free(); bb.free(); me.update(); print('CHAUSSURE ARRONDIE',o.name,len(idx))

def shoes(style='chaussure',col=(0.06,0.05,0.05),top_z=None,sole_col=(0.12,0.11,0.10)):
    z=_z(); mt=mat('Chaussures_'+style,col,rough=0.5)
    feet=(~C.isarm)&(z<0.25)
    if style=='botte': top_z=top_z or C.ZANK+0.17
    elif style=='basket': top_z=top_z or C.ZANK+0.045
    elif style=='sandale': top_z=0.028
    else: top_z=top_z or C.ZANK+0.035
    m=feet&(z<top_z)
    if style=='sandale':
        # lanière sur le cou-de-pied
        y=_y(); m=feet&(((z<0.022)&(y>-0.10))|((z<0.06)&(y<-0.02)&(y>-0.07)))
        o=shell('Sandales',m,0.004,mt,smooth=3,taper=0.005,cover=False)
    else:
        o=shell('Chaussures',m,0.012,mt,smooth=3,taper=0.008)
        _shoe_round(o,feet)
    # semelles
    for sg in (1,-1):
        pts=C.CO[feet&(z<0.03)&(np.sign(_x())==sg)][:,:2]
        if len(pts)<10: continue
        c=pts.mean(0); NA=32; ring=[]
        for a in range(NA):
            th=2*math.pi*a/NA; d=np.array([math.cos(th),math.sin(th)]); r=((pts-c)@d).max()+0.008; ring.append((c[0]+r*d[0],c[1]+r*d[1]))
        R=np.array(ring)
        for it in range(2): R=(np.roll(R,1,0)+2*R+np.roll(R,-1,0))/4
        th=0.012 if style!='sandale' else 0.010
        rings=[[(p[0],p[1],-th) for p in R],[(p[0],p[1],0.012) for p in R]]
        side='Left' if sg>0 else 'Right'
        def wf(co,side=side):
            yv=co.y; t=min(max((-yv-0.02)/0.10,0),1)
            return {side+'Foot':1-t*0.7,side+'Toes':t*0.7}
        so=loft('Semelle_'+side,rings,mat('Semelle',sole_col,rough=0.7),wf)
        # couvercles
        me=so.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm,edges=bm.edges,sides=64); bm.to_mesh(me); bm.free()
    return o

def hair(style='court',col_tex='cheveux.jpg',col=None):
    if style=='chauve': return None
    x,y,z=_x(),_y(),_z(); HZ,Hh=C.HZ,C.Hh
    yh=y[C.headonly]; yf,yb=yh.min(),yh.max(); tt=(y-yf)/(yb-yf)
    front={'ras':0.66,'court':0.63,'chignon':0.62,'afro':0.62,'degarni':0.78}.get(style,0.63)
    zh=HZ+Hh*(front-(front-0.06)*np.clip(tt*1.25,0,1)**1.3)
    ear=(np.abs(x)>0.058)&(z<HZ+0.52*Hh)&(tt>0.2)&(tt<0.8)
    m=C.head&(z>zh)&~ear&(z>C.J['Neck'][2]+0.02)
    if style=='degarni':   # couronne : pas le dessus
        m&=(tt>0.45)&(z<HZ+0.66*Hh)
    off={'ras':0.0035,'court':0.010,'chignon':0.010,'afro':0.008,'degarni':0.0035}[style]
    sm={'ras':4,'court':12,'chignon':12,'afro':10,'degarni':4}[style]
    mt=mat('Cheveux',col,tex=col_tex,scale=6,rough=0.95)
    # v5 : bord des cheveux nettement décollé de la peau (avant : bord à 1 mm = peau et cheveux qui se chevauchent, ligne déchiquetée)
    o=shell('Cheveux',m,max(off,0.0045),mt,smooth=sm,taper=0.015,cover=False,floor=0.75,edge_smooth=30)
    if style=='afro':
        hv=C.CO[C.headonly]; top=hv[:,2].max(); sl=hv[np.abs(hv[:,2]-(C.NZ+0.07))<0.01]
        rx=(sl[:,0].max()-sl[:,0].min())/2+0.035; ry=(sl[:,1].max()-sl[:,1].min())/2+0.035; cy=(sl[:,1].max()+sl[:,1].min())/2
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,radius=1,location=(0,0,0))
        af=bpy.context.active_object; af.name='Afro'
        af.scale=(rx,ry,(top-C.NZ)*0.62); af.location=(0,cy+0.03,C.NZ+0.115); bpy.ops.object.transform_apply(scale=True,location=True)
        af.data.materials.append(mt); [setattr(p,'use_smooth',True) for p in af.data.polygons]; rigid(af,'Head')
    if style=='chignon':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=0.048,location=(0,yb+0.02,HZ+0.66*Hh))
        bn=bpy.context.active_object; bn.name='Chignon'; bn.scale=(1.0,0.85,0.9); bpy.ops.object.transform_apply(scale=True)
        bn.data.materials.append(mt); [setattr(p,'use_smooth',True) for p in bn.data.polygons]; rigid(bn,'Head')
    return o

def beard(col_tex='cheveux.jpg',col=None,moustache=True,full=False):
    x,y,z=_x(),_y(),_z(); NZ,NY=C.NZ,C.NY
    face=C.head&(y<NY+0.10)
    m=face&(z<NZ-0.050)&(z>NZ-0.105)&(np.abs(x)<0.040)
    if full: m|=face&(z<NZ-0.02)&(z>NZ-0.10)&(np.abs(x)<0.062)&(y>NY+0.045)
    if moustache: m|=face&(np.abs(x)<0.026)&(z>NZ-0.029)&(z<NZ-0.017)&(y<NY+0.035)
    lips=(np.abs(x)<0.03)&(np.abs(z-(NZ-0.037))<0.010)
    m&=~lips
    mt=mat('Barbe',col,tex=col_tex,scale=8,rough=0.95)
    return shell('Barbe',m,0.0025,mt,smooth=2,taper=0.004,cover=False,edge_smooth=3)

def headwrap(material,knot=True,height=0.07):
    """foulard / gele"""
    x,y,z=_x(),_y(),_z(); HZ,Hh=C.HZ,C.Hh
    yh=y[C.headonly]; yf,yb=yh.min(),yh.max(); tt=(y-yf)/(yb-yf)
    zh=HZ+Hh*(0.68-0.50*np.clip(tt,0,1))
    ear=(np.abs(x)>0.058)&(z<HZ+0.50*Hh)&(tt>0.2)&(tt<0.8)
    m=C.headonly&(z>zh)&~ear
    prof=lambda zz:1.0+max(0,(zz-(HZ+0.75*Hh)))/0.04*(height/0.03)
    o=shell('Foulard',m,0.03,material,smooth=30,taper=0.02,prof=prof,cover=False)
    if knot:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,radius=0.04,location=(0.02,yf+0.06,HZ+Hh*1.05+height*0.6))
        k=bpy.context.active_object; k.name='Noeud'; k.scale=(1.4,0.7,0.8); k.rotation_euler=(0,0.3,0.2); bpy.ops.object.transform_apply(scale=True,rotation=True)
        k.data.materials.append(material); [setattr(p,'use_smooth',True) for p in k.data.polygons]; rigid(k,'Head')
    return o

def collar(material,open_front=0.03,h=0.03,fold=0.0):
    nk=(C.W.get('Neck',np.zeros(len(C.CO)))>0.25)&(C.W.get('Head',np.zeros(len(C.CO)))<0.4)
    z0=C.CO[nk,2].min()+0.002
    P0=C.CO[nk&(np.abs(C.CO[:,2]-z0)<0.010)]; P1=C.CO[nk&(np.abs(C.CO[:,2]-(z0+h))<0.010)]
    r0=hull_ring(z0,0.009,NA=36,pts=P0); r1=hull_ring(z0+h,0.007,NA=36,pts=P1 if len(P1)>10 else P0)
    c=np.array(r0)[:,:2].mean(0)
    o=loft('Col',[r0,r1],material,lambda co:{'UpperChest':0.5,'Neck':0.5})
    me=o.data; bm=bmesh.new(); bm.from_mesh(me)
    dele=[f for f in bm.faces if abs(f.calc_center_median().x)<open_front and f.calc_center_median().y<c[1]]
    bmesh.ops.delete(bm,geom=dele,context='FACES'); bm.to_mesh(me); bm.free()
    s=o.modifiers.new('e','SOLIDIFY'); s.thickness=0.003; s.offset=1
    o.modifiers.move(len(o.modifiers)-1,0)
    return o

def front_y(xx,zz,extra):
    s=slab(zz,0.012); ss=s[np.abs(s[:,0]-xx)<0.025]
    return (ss[:,1].min() if len(ss) else s[:,1].min())-extra

def tie(material,extra=0.012):
    ZN=C.ZNECK; zs=np.linspace(ZN-0.055,C.ZW+0.01,12); P=[]
    for i,zz in enumerate(zs):
        w=0.018 if i==0 else 0.022+0.022*(i/len(zs)); yy=front_y(0,zz,extra)
        P.append([(-w,yy,zz),(w,yy,zz)])
    P[-1]=[(-0.001,P[-1][0][1],P[-1][0][2]-0.035),(0.001,P[-1][0][1],P[-1][0][2]-0.035)]
    verts=[p for pr in P for p in pr]; faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)]
    me=bpy.data.meshes.new('Cravate'); me.from_pydata(verts,[],faces); me.materials.append(material)
    o=bpy.data.objects.new('Cravate',me); bpy.context.collection.objects.link(o)
    s=o.modifiers.new('e','SOLIDIFY'); s.thickness=0.004; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='e')
    _bind(o); return o

def belt(material,zz=None,margin=0.016,h=0.035):
    zz=zz or C.ZW-0.035
    rings=[hull_ring(zz-h/2,margin,NA=40),hull_ring(zz+h/2,margin,NA=40)]
    return loft('Ceinture',rings,material,lambda co:{'Hips':0.7,'Spine':0.3})

def glasses(col=(0.03,0.03,0.03)):
    NZ,NY=C.NZ,C.NY; ze=NZ+0.036; yy=NY+0.008; mt=mat('Lunettes',col,rough=0.3,metal=0.5)
    hv=C.CO[C.headonly]; band=hv[np.abs(hv[:,2]-ze)<0.008]
    # v5 : largeur prise DEVANT les oreilles (sinon, avec de grandes oreilles, branches trop écartées)
    fr=band[band[:,1]<NY+0.075]; xr=np.abs((fr if len(fr) else band)[:,0]).max()
    # verres posés à 1,2 cm devant les yeux (et plus au bout du nez, qui bouge avec les morphs du nez)
    eye=hv[(np.abs(np.abs(hv[:,0])-0.031)<0.012)&(np.abs(hv[:,2]-ze)<0.012)]
    if len(eye): yy=eye[:,1].min()-0.012
    objs=[]
    for sg in (1,-1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0175,minor_radius=0.0016,location=(sg*0.031,yy,ze),rotation=(math.pi/2,0,0),major_segments=20,minor_segments=6)
        t=bpy.context.active_object; t.scale=(1.15,1,0.82); objs.append(t)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0014,depth=0.022,vertices=6,location=(0,yy-0.001,ze+0.006),rotation=(0,math.pi/2,0)); objs.append(bpy.context.active_object)
    for x in bpy.context.selected_objects: x.select_set(False)
    for t in objs: t.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.transform_apply(scale=True,rotation=True); bpy.ops.object.join()
    o=bpy.context.active_object; o.name='Lunettes'; o.data.materials.append(mt); rigid(o,'Head')
    # branches : du bord du verre jusqu'à l'oreille
    for sg in (1,-1):
        a=(sg*0.051,yy+0.002,ze+0.003); m=(sg*(xr+0.003),yy+0.05,ze+0.003); b=(sg*(xr+0.001),yy+0.095,ze-0.012)
        tube('Branche',[a,m,b],0.0014,mt,'Head')
    return o

def tube(name,P,r,material,bone=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=2
    sp=cu.splines.new('NURBS'); sp.points.add(len(P)-1)
    for i,p in enumerate(P): sp.points[i].co=(*p,1)
    sp.use_endpoint_u=True; sp.order_u=min(4,len(P)); sp.resolution_u=6
    o=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(o); cu.materials.append(material)
    for x in bpy.context.selected_objects: x.select_set(False)
    bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o=bpy.context.active_object
    if bone: rigid(o,bone)
    else: _bind(o)
    return o

def stethoscope(extra=0.04):
    ZN=C.ZNECK; mt=mat('Stethoscope',(0.03,0.03,0.035),rough=0.35)
    s=slab(ZN-0.04); yb=s[:,1].max(); xr=np.abs(s[:,0]).max()
    P=[]
    for sg,zz in ((1,ZN-0.30),(1,ZN-0.14),):
        P.append((sg*0.07,front_y(sg*0.07,zz,extra),zz))
    P+= [(xr+0.025,(s[:,1].min()+yb)/2,ZN-0.03),(0,yb+0.03,ZN-0.01),(-xr-0.025,(s[:,1].min()+yb)/2,ZN-0.03)]
    for sg,zz in ((-1,ZN-0.14),(-1,ZN-0.26)):
        P.append((sg*0.065,front_y(sg*0.065,zz,extra),zz))
    o=tube('Stethoscope',P,0.0055,mt,'UpperChest')
    p=P[-1]; bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=0.02,depth=0.01,location=(p[0],p[1]-0.004,p[2]-0.022),rotation=(math.pi/2,0,0))
    cp=bpy.context.active_object; cp.data.materials.append(mat('Metal',(0.7,0.7,0.72),rough=0.25,metal=1.0)); rigid(cp,'UpperChest')
    return o

def camera(extra=0.03):
    ZN=C.ZNECK; zz=C.ZW+0.06; mt=mat('Appareil',(0.03,0.03,0.03),rough=0.4)
    yy=front_y(0.0,zz,extra)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0.0,yy-0.02,zz)); bx=bpy.context.active_object; bx.scale=(0.13,0.07,0.085)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=0.034,depth=0.07,location=(0.0,yy-0.08,zz-0.005),rotation=(math.pi/2,0,0)); ln=bpy.context.active_object
    for x in bpy.context.selected_objects: x.select_set(False)
    bx.select_set(True); ln.select_set(True); bpy.context.view_layer.objects.active=bx; bpy.ops.object.join()
    bx.name='Appareil_photo'; bx.data.materials.append(mt); rigid(bx,'Chest')
    s=slab(ZN-0.04); yb=s[:,1].max(); xr=np.abs(s[:,0]).max()
    P=[(0.06,yy-0.01,zz+0.03),(0.09,front_y(0.09,ZN-0.15,0.02),ZN-0.15),(xr+0.02,(s[:,1].min()+yb)/2,ZN-0.03),(0,yb+0.025,ZN-0.01),(-xr-0.02,(s[:,1].min()+yb)/2,ZN-0.03),(-0.09,front_y(-0.09,ZN-0.15,0.02),ZN-0.15),(-0.06,yy-0.01,zz+0.03)]
    tube('Sangle',P,0.006,mt,'UpperChest'); return bx

def helmet(material,margin=0.022):
    NZ=C.NZ; hv=C.CO[C.headonly]; top=hv[:,2].max()
    zb=NZ+0.050; sl=hv[np.abs(hv[:,2]-(zb+0.03))<0.012]
    rx=(sl[:,0].max()-sl[:,0].min())/2+margin; ry=(sl[:,1].max()-sl[:,1].min())/2+margin; cy=(sl[:,1].max()+sl[:,1].min())/2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=14,radius=1)
    o=bpy.context.active_object; o.name='Casque'
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z< -0.12],context='VERTS'); bm.to_mesh(me); bm.free()
    o.scale=(rx,ry,top-zb+0.028); o.location=(0,cy+0.004,zb); bpy.ops.object.transform_apply(scale=True,location=True)
    # bord plus bas sur les côtés et derrière
    for v in o.data.vertices:
        if v.co.z<zb+0.01:
            back=max(0,(v.co.y-cy)/ry); v.co.z-=0.035*back
    s=o.modifiers.new('e','SOLIDIFY'); s.thickness=0.009; bpy.ops.object.modifier_apply(modifier='e')
    o.data.materials.append(material); [setattr(p,'use_smooth',True) for p in o.data.polygons]; rigid(o,'Head'); return o

def beret(material,tilt=0.25):
    NZ=C.NZ; hv=C.CO[C.headonly]; top=hv[:,2].max()
    zb=NZ+0.085; sl=hv[np.abs(hv[:,2]-zb)<0.010]
    rx=(sl[:,0].max()-sl[:,0].min())/2+0.008; ry=(sl[:,1].max()-sl[:,1].min())/2+0.008; cy=(sl[:,1].max()+sl[:,1].min())/2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=14,radius=1)
    o=bpy.context.active_object; o.name='Beret'
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z< -0.05],context='VERTS'); bm.to_mesh(me); bm.free()
    for v in o.data.vertices:
        r=math.hypot(v.co.x,v.co.y); 
        # bourrelet : plus large au milieu, retombe sur le côté droit
        v.co.x*= (1.18 if v.co.z>0.2 else 1.0); v.co.y*= (1.12 if v.co.z>0.2 else 1.0)
    o.scale=(rx,ry,(top-zb)*1.25); o.location=(0,cy,zb); bpy.ops.object.transform_apply(scale=True,location=True)
    for v in o.data.vertices:
        v.co.z-= max(0,-v.co.x)*tilt*0.45
    s=o.modifiers.new('e','SOLIDIFY'); s.thickness=0.006; bpy.ops.object.modifier_apply(modifier='e')
    o.data.materials.append(material); [setattr(p,'use_smooth',True) for p in o.data.polygons]; rigid(o,'Head'); return o

def cap(material,visor=True):
    NZ,NY=C.NZ,C.NY; hv=C.CO[C.headonly]; top=hv[:,2].max(); c=hv.mean(0)
    zb=NZ+0.075
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1)
    o=bpy.context.active_object; o.name='Casquette'
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z< -0.02],context='VERTS'); bm.to_mesh(me); bm.free()
    sl=hv[np.abs(hv[:,2]-zb)<0.01]
    rx=(sl[:,0].max()-sl[:,0].min())/2+0.014; ry=(sl[:,1].max()-sl[:,1].min())/2+0.014; cy=(sl[:,1].max()+sl[:,1].min())/2
    o.scale=(rx,ry,top-zb+0.016); o.location=(0,cy,zb); bpy.ops.object.transform_apply(scale=True,location=True)
    if visor:
        yf=sl[:,1].min()-0.010; P=[]
        for a in range(13):
            th=math.pi*a/12; P.append((math.cos(th)*rx*0.92, yf+0.03-math.sin(th)*0.075))
        verts=[(px,py,zb+0.004-0.12*(yf+0.03-py)) for px,py in P]
        cen=(0,yf+0.03,zb+0.004)
        vs=[cen]+verts; fs=[(0,i,i+1) for i in range(1,len(verts))]
        me=bpy.data.meshes.new('visiere'); me.from_pydata(vs,[],fs)
        v=bpy.data.objects.new('visiere',me); bpy.context.collection.objects.link(v)
        sd=v.modifiers.new('e','SOLIDIFY'); sd.thickness=0.006
        bpy.context.view_layer.objects.active=v; bpy.ops.object.modifier_apply(modifier='e')
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True); v.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.join()
    o.data.materials.append(material); [setattr(p,'use_smooth',True) for p in o.data.polygons]; rigid(o,'Head'); return o

def pockets(material,zs,xs,w=0.07,h=0.08,extra=0.03):
    objs=[]
    for zz in zs:
        for xx in xs:
            yy=front_y(xx,zz,extra)
            bpy.ops.mesh.primitive_cube_add(size=1,location=(xx,yy+0.001,zz)); p=bpy.context.active_object; p.scale=(w,0.006,h)
            bpy.ops.object.transform_apply(scale=True); objs.append(p)
    for x in bpy.context.selected_objects: x.select_set(False)
    for p in objs: p.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join(); o=bpy.context.active_object; o.name='Poches'
    o.data.materials.append(material); _bind(o); return o

def finish(out):
    import os
    bpy.ops.wm.save_as_mainfile(filepath=out+'_scene.blend')
    np.save(out+'_cover.npy',C.cover)
