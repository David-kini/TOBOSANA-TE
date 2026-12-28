import bpy,sys
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for m in bpy.data.materials:
    imgs=[n.image.name+" %dx%d"%tuple(n.image.size) for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image] if m.use_nodes else []
    bsdf=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'] if m.use_nodes else []
    col=tuple(round(c,2) for c in bsdf[0].inputs['Base Color'].default_value) if bsdf else None
    print("MAT",m.name,imgs,col)
for o in bpy.data.objects:
    if o.type=='MESH': print("OBJ",o.name,len(o.data.polygons),[s.material.name if s.material else None for s in o.material_slots], o.parent.name if o.parent else None, o.parent_bone)
