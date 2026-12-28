import bpy, sys, os
src, outdir = sys.argv[-2], sys.argv[-1]
os.makedirs(outdir, exist_ok=True)
for tag, ratio, texres, keep_normal in [("lod1_leger", 0.22, 1024, True), ("lod2_tres_leger", 0.09, 512, False)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.name.startswith("Icosphere"): bpy.data.objects.remove(o, do_unlink=True)
    me = [o for o in sc.objects if o.type == 'MESH'][0]
    arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
    # stop animation influence while applying
    if arm.animation_data: arm.animation_data.action = None
    bpy.context.view_layer.objects.active = me
    for o in sc.objects: o.select_set(o == me)
    d = me.modifiers.new("dec", 'DECIMATE'); d.ratio = ratio; d.use_collapse_triangulate = True
    while me.modifiers[0].name != "dec":
        bpy.ops.object.modifier_move_up(modifier="dec")
    bpy.ops.object.modifier_apply(modifier="dec")
    tris = sum(len(p.vertices) - 2 for p in me.data.polygons)
    mat = me.data.materials[0]
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            n.image.scale(texres, texres)
            n.image.file_format = 'JPEG' if 'Normal' not in n.label else 'PNG'
    if not keep_normal:
        for n in list(mat.node_tree.nodes):
            if n.type == 'NORMAL_MAP': mat.node_tree.nodes.remove(n)
    mat.use_backface_culling = True
    print("LOD", tag, "TRIS", tris)
    bpy.ops.export_scene.gltf(filepath=f"{outdir}/heros_{tag}.glb", export_format='GLB',
        export_image_format='JPEG', export_jpeg_quality=85, export_animations=True,
        export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True)
