# Export des 4 versions d'un PNJ (PC normal, PC léger, Android normal, Android léger), toutes animées.
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np, os
name=sys.argv[-1]; base='/tmp/pnj/out/'+name
OUT=os.environ.get('OUTDIR','/tmp/pnj/v10')+'/'+name; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=base+'_scene.blend')
b=bpy.data.objects['Corps']; cover=np.load(base+'_cover.npy'); me=b.data
ed=np.array([e.vertices[:] for e in me.edges]); c=cover.copy()
for it in range(3):
    bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(c[v.index] for v in f.verts)],context='FACES'); bm.to_mesh(me); bm.free()
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
def tris(): return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
def export(path):
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
        export_force_sampling=True,export_morph=False,export_image_format='JPEG',export_jpeg_quality=85,export_apply=False)
import hide_inner
hide_inner.stick(); hide_inner.stick(('Lunettes','Branche'),('Corps',)); hide_inner.hide_inner(); hide_inner.hide_under_pans(); hide_inner.shrink_inner()
import anims_civils, guerre
arm=bpy.data.objects['Squelette']
H=max(v.co.z for v in b.data.vertices)
acts=anims_civils.make(arm,H,soldier_actions=name in ('brunella','joel'))
acts+=guerre.build(arm)
import paroles; acts+=paroles.build(arm,acts)   # v10 : parler, raconter, assis, ému, écouter, crier, rire
import headfix; headfix.fix(arm,acts)   # v9
paroles.mouths(arm,acts)   # v10 : mâchoire
import jupe
import os as _os
for sk in (jupe.long_skirts(arm) if _os.environ.get('JUPE_V4') else jupe.skirts_v5(arm)):
    nm_=jupe.setup(arm,sk); jupe.bake(arm,nm_,b,acts); print('JUPE',sk.name)
print('ANIMS',len(acts),[a.name for a in acts])
t_full=tris(); res={'pc_normal':t_full}
export(f'{OUT}/{name}_pc_normal.glb')
HANDW=('Hand','Thumb','Index','Middle','Ring','Little')
def _protect(o,headw=0.6,only=None):
    gi={g.index:g.name for g in o.vertex_groups}
    bmx=bmesh.new(); bmx.from_mesh(o.data)
    bd=set(v.index for e in bmx.edges if e.is_boundary for v in e.verts
           if only is None or tuple(round(c,5) for c in v.co) in only); bmx.free()
    pg=o.vertex_groups.get('_protege') or o.vertex_groups.new(name='_protege')
    for v in o.data.vertices:
        wt=1.0 if v.index in bd else 0.0
        for ge in v.groups:
            if gi.get(ge.group,'')=='Head': wt=max(wt,headw*ge.weight)
        if wt>0: pg.add([v.index],wt,'REPLACE')
    return pg
def _dec(o,ratio,group):
    m=o.modifiers.new('dec','DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=True
    m.vertex_group=group; m.invert_vertex_group=True; m.vertex_group_factor=1.0
    bpy.context.view_layer.objects.active=o
    o.modifiers.move(len(o.modifiers)-1,0); bpy.ops.object.modifier_apply(modifier='dec')
def _split_hands(o,keys=None):
    """v5 : les mains sont allégées à part, 3x moins fort que le reste du corps (avant : doigts froissés en pointes)"""
    gi={g.index:g.name for g in o.vertex_groups}
    hv=set()
    for v in o.data.vertices:
        if v.groups:
            g=max(v.groups,key=lambda e:e.weight)
            nm=gi.get(g.group,'')
            if (nm in keys) if keys else any(h in nm for h in HANDW): hv.add(v.index)
    for p in o.data.polygons: p.select=all(i in hv for i in p.vertices)
    if not any(p.select for p in o.data.polygons): return None
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    hands=[x for x in bpy.context.selected_objects if x is not o][0]; hands.name='Corps_mains_tmp'
    bmx=bmesh.new(); bmx.from_mesh(hands.data)
    seam=set(tuple(round(c,5) for c in v.co) for e in bmx.edges if e.is_boundary for v in e.verts); bmx.free()
    return hands,seam
def _join_hands(o,hands):
    for x in bpy.context.selected_objects: x.select_set(False)
    hands.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.join()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT')
def decimate(target):
    cur=tris()
    for o in [x for x in bpy.data.objects if x.type=='MESH']:
        n=sum(len(p.vertices)-2 for p in o.data.polygons)
        if n<300: continue
        ratio=target/cur
        if o.name=='Corps':
            # v5 : tête et mains allégées à part, chacune avec sa part du budget (tête 25 %, mains 10 %)
            parts=[]
            for keys,share in ((None,0.10),(('Head','Neck','Jaw'),0.28),(('LeftFoot','RightFoot','LeftToes','RightToes'),0.06)):   # v7 : pieds aussi
                hs=_split_hands(o,keys)
                if hs: parts.append((hs[0],hs[1],share))
            seam=set().union(*[p[1] for p in parts]) if parts else set()
            _protect(o,0.0,only=seam); _dec(o,min(1,ratio*1.1),'_protege')
            for hands,sm,share in parts:
                nh=sum(len(p.vertices)-2 for p in hands.data.polygons)
                _protect(hands,0.0,only=sm); _dec(hands,min(1,target*share/max(nh,1)),'_protege')
            for hands,sm,share in parts: _join_hands(o,hands)
        else:
            # protéger les bords (ourlets, manches, col) : sinon bords déchiquetés
            bmx=bmesh.new(); bmx.from_mesh(o.data)
            bd=set(v.index for e in bmx.edges if e.is_boundary for v in e.verts); bmx.free()
            g=o.vertex_groups.get('_bord') or o.vertex_groups.new(name='_bord')
            if bd: g.add(list(bd),1.0,'REPLACE')
            fl=0.35 if o.name.startswith(('Sandales','Chaussures')) else (float(os.environ.get('TOPFLOOR','0.04')) if o.name.startswith(hide_inner.TOPS) else 0.04)   # v7 : sandales moins allégées (lanières déchirées)
            _dec(o,max(min(1,ratio),fl),'_bord')
def tex(sz):
    for im in bpy.data.images:
        if im.size[0]>sz: im.scale(sz,sz)
for tag,target,sz in (('pc_leger',32000,1024),('android_normal',14000,1024),('android_leger',6000,512)):
    decimate(target)
    if os.environ.get('BODYHIDE') and tag.startswith(os.environ.get('BODYHIDE_TAGS','android')): hide_inner.hide_body_under_tops()
    hide_inner.shrink_inner(); hide_inner.push_footwear_out(); (None if os.environ.get('NOPUSH') else hide_inner.push_tops_out()); tex(sz); res[tag]=tris(); export(f'{OUT}/{name}_{tag}.glb')
for o in bpy.data.objects:
    for gn in ('_bord','_protege'):
        g=o.vertex_groups.get(gn) if o.type=='MESH' else None
        if g: o.vertex_groups.remove(g)
print('TRIS',name,res)
open(f'{OUT}/triangles.txt','w').write('\n'.join(f'{k}: {v}' for k,v in res.items()))
