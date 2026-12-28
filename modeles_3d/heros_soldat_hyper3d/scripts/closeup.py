import bpy, sys, math, mathutils
glb,out=sys.argv[-2],sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene
for o in sc.objects:
    if o.name=='Icosphere': o.hide_render=True
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]
for t in arm.animation_data.nla_tracks: t.mute=True
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=False
sc.render.resolution_x=1200; sc.render.resolution_y=900
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(sun); sun.data.energy=3.5; sun.rotation_euler=(math.radians(50),0,math.radians(30))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
for name,frame,tag in [('human_000108',10,'tir'),('human_000073',8,'accroupi')]:
    a=bpy.data.actions[name]; arm.animation_data.action=a
    try: arm.animation_data.action_slot=a.slots[0]
    except Exception: pass
    sc.frame_set(frame)
    ch=arm.matrix_world @ arm.pose.bones['Spine2'].head
    cam.location=ch+mathutils.Vector((0.9,-1.3,0.25))
    cam.rotation_euler=(ch-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{out}_{tag}.png"; bpy.ops.render.render(write_still=True)
