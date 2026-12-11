# Versions allégées du soldat (PC léger, Android normal, Android léger) : morphs figés, décimation, textures réduites.
# Les animations sont réexportées telles quelles. L'original n'est jamais modifié.
import bpy,sys
src,dst,profile,texsize=sys.argv[-4:]; texsize=int(texsize)
# ratios de décimation par maillage (le corps est surtout caché sous le tissu : on garde plutôt les vêtements)
PROFILS={'pc_leger':{'Veste':0.7,'Pantalon':0.7,'Humain':0.3,'Rangers':0.5,'Fusil':0.6,'Casque':0.6},
         'android_normal':{'Veste':0.45,'Pantalon':0.42,'Humain':0.15,'Rangers':0.3,'Fusil':0.35,'Casque':0.4},
         'android_leger':{'Veste':0.2,'Pantalon':0.16,'Humain':0.1,'Rangers':0.1,'Fusil':0.2,'Casque':0.25}}
P=PROFILS[profile]; ratio=P['Humain']
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True)
sys.path.insert(0,'/tmp/w/s')
from glbedit import GLB
_g=GLB(src)
WEIGHTS={n['name']:_g.js['meshes'][n['mesh']].get('weights',[]) for n in _g.js['nodes'] if 'mesh' in n and 'name' in n}
tot=0
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    if o.name in ('Cube','Icosphere') or o.name.startswith('Sphere'):
        bpy.data.objects.remove(o); continue
    bpy.context.view_layer.objects.active=o
    for s in bpy.context.selected_objects: s.select_set(False)
    o.select_set(True)
    if o.data.shape_keys:
        import numpy as np
        kbs=o.data.shape_keys.key_blocks; n=len(o.data.vertices)
        base=np.zeros(n*3); kbs[0].data.foreach_get('co',base); mix=base.copy()
        ws=WEIGHTS.get(o.name,[])
        print('poids',o.name,[ (kb.name,round(kb.value,2)) for kb in kbs[1:] if kb.value], ws)
        for k,kb in enumerate(kbs[1:]):
            kb.value = ws[k] if k < len(ws) else kb.value
            if kb.value:
                c=np.zeros(n*3); kb.data.foreach_get('co',c); mix+=kb.value*(c-base)
        o.shape_key_clear(); o.data.vertices.foreach_set('co',mix); o.data.update()
    # nettoyage des sommets non utilisés (corps caché sous le tissu)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False); bpy.ops.object.mode_set(mode='OBJECT')
    r=P.get(o.name,ratio)
    if o.name=='Humain' and r<0.999:
        # haut du dos / trapèzes : on rentre un peu la peau sous le col (sinon elle ressort après décimation)
        mw=o.matrix_world
        ids=[v.index for v in o.data.vertices if 1.28<(mw@v.co).z<1.50 and abs((mw@v.co).x)>0.035]
        vg=o.vertex_groups.new(name='trapezes'); vg.add(ids,1.0,'REPLACE')
        dm=o.modifiers.new('rentre','DISPLACE'); dm.strength=-0.014; dm.mid_level=0.0; dm.vertex_group='trapezes'
        bpy.ops.object.modifier_apply(modifier='rentre')
    if False:
        dm=o.modifiers.new('gonfle','DISPLACE'); dm.strength=0.004 if ratio>0.1 else 0.006; dm.mid_level=0.0
        bpy.ops.object.modifier_apply(modifier='gonfle')
    src_copy=None
    if r<0.999:
        src_copy=o.copy(); src_copy.data=o.data.copy(); bpy.context.collection.objects.link(src_copy)
        m=o.modifiers.new('dec','DECIMATE'); m.ratio=r; m.use_collapse_triangulate=True
        if o.name in ('Veste','Pantalon','Rangers'):
            # bords (col, ourlet, poignets) protégés : seule « interieur » est décimée
            import bmesh
            bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            ring=set(v.index for v in bm.verts if v.is_boundary)
            for r_ in range(2):
                ring|=set(e.other_vert(bm.verts[i]).index for i in list(ring) for e in bm.verts[i].link_edges)
            bm.free()
            vg=o.vertex_groups.new(name='interieur')
            vg.add([i for i in range(len(o.data.vertices)) if i not in ring],1.0,'REPLACE')
            m.vertex_group='interieur'; m.vertex_group_factor=1.0
        if o.name=='Humain':
            # le visage garde plus de détail : groupe des sommets de la tête
            vg=o.vertex_groups.get('Head')
            if vg: m.vertex_group=vg.name; m.invert_vertex_group=True; m.vertex_group_factor=0.85
        bpy.ops.object.modifier_apply(modifier='dec')
        bpy.data.objects.remove(src_copy)
    # normales lisses recalculées (les normales importées ne correspondent plus au maillage décimé)
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e: print('normales',e)
    for p in o.data.polygons: p.use_smooth=True
    n=sum(len(p.vertices)-2 for p in o.data.polygons); tot+=n; print('MESH',o.name,n)
print('TOTAL',tot)
for im in bpy.data.images:
    if im.size[0]>texsize:
        im.scale(texsize,texsize)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animation_mode='ACTIONS', export_force_sampling=False,
    export_image_format='JPEG', export_jpeg_quality=88, export_morph=False, export_apply=False)
print('OK',dst)
