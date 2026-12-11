import bpy,sys
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for n in ['peau_afro_2k','camo']:
    im=bpy.data.images[n]; im.filepath_raw='/tmp/w/out/tex_%s.png'%n; im.file_format='PNG'; im.save()
m=bpy.data.materials['Peau']
for n in m.node_tree.nodes: print(n.type,n.name,[ (i.name, i.is_linked) for i in n.inputs if i.is_linked])
