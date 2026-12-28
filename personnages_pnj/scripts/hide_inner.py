# v5 (export) : 1) les petites pièces posées sur un vêtement (ceinture, cravate) prennent les poids de ce vêtement,
#               pour bouger exactement avec lui (avant : le pantalon passait devant la ceinture en se penchant) ;
#               2) le tissu intérieur du TRONC entièrement couvert par un autre vêtement est retiré
#               (chemise rentrée, t-shirt sous un gilet…) : il ne peut plus ressortir à travers.
import bpy, bmesh, numpy as np
from mathutils.bvhtree import BVHTree
TORSO=('Hips','Spine','Chest','UpperChest')
SKIP=('Corps','Cheveux','Chignon','Afro','Barbe','Lunettes','Branche','Stethoscope','Icosphere','Cylinder','Semelle')
def _bvh(o):
    me=o.data; return BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
def stick(acc_names=('Ceinture','Cravate'),bases=('Pantalon','Short','Chemise','Treillis','Jupe','Robe_haut','Tshirt','Polo')):
    for o in [x for x in bpy.data.objects if x.type=='MESH' and x.name.split('.')[0] in acc_names]:
        best=None; bd=1e9
        for b in [x for x in bpy.data.objects if x.type=='MESH' and x.name in bases]:
            bv=_bvh(b); d=np.mean([ (bv.find_nearest(o.matrix_world@v.co)[3] or 1) for v in list(o.data.vertices)[::7]])
            if d<bd: bd=d; best=b
        if best is None or bd>0.05: continue
        m=o.modifiers.new('dt','DATA_TRANSFER'); m.object=best; m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}
        m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
        bpy.context.view_layer.objects.active=o
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True)
        try: bpy.ops.object.datalayout_transfer(modifier='dt')
        except Exception as e: print('DT layout',e)
        o.modifiers.move(len(o.modifiers)-1,0); bpy.ops.object.modifier_apply(modifier='dt')
        print('COLLE',o.name,'sur',best.name,round(bd,3))
WAIST=('Pantalon','Short','Jupe','Pagne','Robe_jupe','Treillis_bas')
LEGS=('LeftUpperLeg','RightUpperLeg')
ARMS=('LeftUpperArm','RightUpperArm','LeftLowerArm','RightLowerArm','LeftShoulder','RightShoulder')
NOOUT=('Lunettes','Branche','Stethoscope','Icosphere','Cylinder')
def hide_inner(gap=0.025,erode=3):
    """v6 : aussi la chemise sous le pantalon jusqu'en haut des cuisses, et la peau du crâne sous cheveux/afro/foulard/chapeau"""
    allm=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)>40]
    outer=[o for o in allm if not o.name.startswith(NOOUT)]
    inner=[o for o in allm if (not o.name.startswith(SKIP)) or o.name=='Corps']
    B={o.name:_bvh(o) for o in outer}
    tot=0
    for o in inner:
        me=o.data; gi={g.index:g.name for g in o.vertex_groups}; R=o.matrix_world.to_3x3()
        body=o.name=='Corps'
        cov=np.zeros(len(me.vertices),bool)
        for v in me.vertices:
            if not v.groups: continue
            bn=gi.get(max(v.groups,key=lambda e:e.weight).group,'')
            if body:
                if bn!='Head': continue
            elif bn not in TORSO and bn not in LEGS and bn not in ARMS: continue   # v6 : manches de chemise sous manches de veste
            p=o.matrix_world@v.co; n=(R@v.normal).normalized()
            for k,bv in B.items():
                if k==o.name: continue
                if not body and bn in LEGS and not k.startswith(WAIST): continue
                h=bv.ray_cast(p+n*0.0005,n,gap)
                if h[0] is not None and h[1].dot(n)>0.2: cov[v.index]=True; break
        ed=np.array([e.vertices[:] for e in me.edges]) if len(me.edges) else np.zeros((0,2),int)
        c=cov.copy()
        for it in range(2 if body else erode):
            bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
        bm=bmesh.new(); bm.from_mesh(me)
        dl=[f for f in bm.faces if all(c[v.index] for v in f.verts)]
        if dl:
            bmesh.ops.delete(bm,geom=dl,context='FACES'); bm.to_mesh(me); tot+=len(dl); print('CACHE',o.name,len(dl),'faces retirees')
        bm.free()
    return tot
_PAIRS={}
def shrink_inner(clear=0.010,reach=0.03):
    """v6 : un point (peau ou tissu) recouvert par un autre vêtement est reculé pour laisser au moins `clear`
       sous la couche qui le couvre. Après allègement, un point de couche intérieure passé DEVANT la couche
       qui le couvrait (ordre des couches mémorisé au 1er passage) est remis dessous.
       Rien de visible ne bouge : seuls les points cachés reculent. Le corps ne sert jamais de couche extérieure."""
    FEET=('Sandales','Chaussures','Semelle','Bottes','Bottines','Tongs')   # pieds : essayé, abîmait sandales et orteils
    allm=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)>20 and not o.name.startswith(FEET)]
    outer=[o for o in allm if not o.name.startswith(NOOUT) and o.name!='Corps']
    B={o.name:_bvh(o) for o in outer}
    first=not _PAIRS; cnt={}
    moved=0
    for o in allm:
        if o.name.startswith(NOOUT): continue
        me=o.data; W=o.matrix_world; Wi=W.inverted(); R=W.to_3x3()
        gi={g.index:g.name for g in o.vertex_groups}
        for v in me.vertices:
            if o.name=='Corps' and v.groups:   # v7 : pieds et orteils jamais reculés (régression des sandales en v6)
                bn=gi.get(max(v.groups,key=lambda e:e.weight).group,'')
                if 'Foot' in bn or 'Toes' in bn: continue
            p=W@v.co; n=(R@v.normal)
            if n.length<1e-6: continue
            n=n.normalized(); need=0.0
            for k,bv in B.items():
                if k==o.name: continue
                h=bv.ray_cast(p+n*0.0003,n,reach)
                if h[0] is not None and h[1].dot(n)>0.2:
                    if first: cnt[(o.name,k)]=cnt.get((o.name,k),0)+1
                    if first or _PAIRS.get((o.name,k)):
                        d=h[3]+0.0003
                        if d<clear: need=max(need,clear-d)
                    continue
                if not first and _PAIRS.get((o.name,k)):
                    h=bv.ray_cast(p,-n,reach)
                    if h[0] is not None and h[1].dot(n)>0.3: need=max(need,h[3]+clear)
            if need>0:
                v.co=Wi@(p-n*min(need,reach+clear)); moved+=1
        me.update()
    if first:
        for (a,b),c in cnt.items():
            if c>=20 and c>2*cnt.get((b,a),0): _PAIRS[(a,b)]=True
        print('COUCHES',sorted(_PAIRS))
    print('RECULE',moved,'points caches')
    return moved
def hide_under_pans(pans=('Blouse_pans','Veste_pans'),inner=('Pantalon','Short','Tunique','Chemise','Corps'),reach=0.08,margin=0.02):
    """v6 : le haut des cuisses (pantalon) caché sous des pans de blouse/veste est retiré : en marchant,
       la cuisse qui avance ne peut plus percer le pan. On garde une bande de `margin` au-dessus de l'ourlet."""
    tot=0
    for P in [o for o in bpy.data.objects if o.type=='MESH' and o.name in pans]:
        bv=_bvh(P); zh=min((P.matrix_world@v.co).z for v in P.data.vertices)+margin
        for o in [x for x in bpy.data.objects if x.type=='MESH' and x.name.startswith(inner) and x is not P]:
            me=o.data; W=o.matrix_world; R=W.to_3x3(); cov=np.zeros(len(me.vertices),bool)
            for v in me.vertices:
                p=W@v.co
                if p.z<zh: continue
                n=(R@v.normal).normalized()
                for sg in (1,-1):   # les lofts de jambes peuvent avoir leurs normales vers l'intérieur
                    h=bv.ray_cast(p+n*sg*0.0005,n*sg,reach)
                    if h[0] is not None: cov[v.index]=True; break
            ed=np.array([e.vertices[:] for e in me.edges]); c=cov.copy()
            for it in range(0 if len(me.vertices)<2000 else 2):   # lofts de jambes : anneaux larges, pas d'érosion
                bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
            bm=bmesh.new(); bm.from_mesh(me); dl=[f for f in bm.faces if all(c[v.index] for v in f.verts)]
            if dl: bmesh.ops.delete(bm,geom=dl,context='FACES'); bm.to_mesh(me); tot+=len(dl); print('SOUS_PANS',o.name,'sous',P.name,len(dl))
            bm.free()
    return tot
def push_footwear_out(mind=0.003,names=('Sandales','Chaussures','Tongs')):
    """v7 : après allègement, les lanières de sandales s'enfoncent dans le pied : on les repousse à `mind` de la peau"""
    body=bpy.data.objects.get('Corps')
    if body is None: return 0
    T=_bvh(body); n=0
    for o in [x for x in bpy.data.objects if x.type=='MESH' and x.name.startswith(names)]:
        W=o.matrix_world; Wi=W.inverted()
        for v in o.data.vertices:
            p=W@v.co; loc,nor,i,d=T.find_nearest(p,0.03)
            if loc is None: continue
            s=(p-loc).dot(nor)
            if s<mind: v.co=Wi@(p+nor*(mind-s)); n+=1
        o.data.update()
    print('SANDALES',n); return n

TOPS=('Tshirt','Chemise','Polo','Blouse','Maillot','Robe_haut','Gilet','Veste','Tunique','Debardeur','Pull','Treillis')
def push_tops_out(mind=0.004):
    """v8 : après allègement, les hauts se collent/enfoncent dans la peau non cachée (bord des manches) : on les écarte à `mind`"""
    return push_footwear_out(mind=mind,names=TOPS)

def hide_body_under_tops(gap=0.03,erode=1):
    """v8 (versions légères) : après allègement, la peau du tronc et des bras encore recouverte par un haut est retirée
       (moins d'érosion qu'au départ) : la peau grossière ne peut plus percer la manche grossière."""
    b=bpy.data.objects.get('Corps')
    if b is None: return 0
    tops=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(TOPS)]
    if not tops: return 0
    B=[_bvh(o) for o in tops]; me=b.data; W=b.matrix_world; R=W.to_3x3(); gi={g.index:g.name for g in b.vertex_groups}
    cov=np.zeros(len(me.vertices),bool)
    for v in me.vertices:
        if not v.groups: continue
        bn=gi.get(max(v.groups,key=lambda e:e.weight).group,'')
        if bn not in TORSO and bn not in ARMS: continue
        p=W@v.co; n=(R@v.normal).normalized()
        for bv in B:
            h=bv.ray_cast(p+n*0.0005,n,gap)
            if h[0] is not None: cov[v.index]=True; break
    ed=np.array([e.vertices[:] for e in me.edges]); c=cov.copy()
    for it in range(erode):
        bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
    bm=bmesh.new(); bm.from_mesh(me); dl=[f for f in bm.faces if all(c[v.index] for v in f.verts)]
    if dl: bmesh.ops.delete(bm,geom=dl,context='FACES'); bm.to_mesh(me)
    bm.free(); print('PEAU SOUS HAUTS',len(dl)); return len(dl)
