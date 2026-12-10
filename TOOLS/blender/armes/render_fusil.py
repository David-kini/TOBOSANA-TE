import bpy, sys, os, math, mathutils
glb, outd = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
m=[x for x in bpy.data.objects if x.type=='MESH'][0]
bb=[m.matrix_world@mathutils.Vector(c) for c in m.bound_box]
print("BBOX min",[round(min(v[i] for v in bb),3) for i in range(3)],"max",[round(max(v[i] for v in bb),3) for i in range(3)])
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.render.resolution_x=1280; sc.render.resolution_y=720
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.42,0.45,0.5,1)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40),0,math.radians(30))); bpy.context.object.data.energy=3.5
# poignee d'un soldat : sphere repere de 3 cm a l'origine (centre de la main)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012,location=(0,0,0)); s=bpy.context.object
sm=bpy.data.materials.new("r"); sm.use_nodes=True; sm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(1,0,0,1); s.data.materials.append(sm)
cam=bpy.data.cameras.new("c"); c=bpy.data.objects.new("c",cam); sc.collection.objects.link(c); sc.camera=c
def shot(name,loc,target,lens=50):
    c.location=loc; c.rotation_euler=(mathutils.Vector(target)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.lens=lens
    sc.render.filepath=os.path.join(outd,name); bpy.ops.render.render(write_still=True)
shot("1_fusil_cote.png",(-1.4,0.3,0.0),(0,0.3,0.0))
shot("2_fusil_trois_quarts.png",(-0.7,-0.2,0.35),(0,0.3,0.0),45)
shot("3_fusil_culasse_proche.png",(-0.35,0.2,0.12),(0,0.15,0.04),50)
