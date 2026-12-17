import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
for o in bpy.context.scene.objects:
    print(o.type, o.name, o.parent.name if o.parent else None, o.parent_type, o.parent_bone,
          len(o.data.polygons) if o.type == 'MESH' else '', [k.name + '=%.2f' % k.value for k in o.data.shape_keys.key_blocks][:40] if o.type == 'MESH' and o.data.shape_keys else '',
          [m.name for m in o.data.materials] if o.type == 'MESH' else '')
print('actions', len(bpy.data.actions), [x.name for x in bpy.data.actions][:5])
print('images', [(i.name, i.size[:]) for i in bpy.data.images])
