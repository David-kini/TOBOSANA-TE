# rendu Cycles CPU d'un glb (audit) : python rendu_glb.py modele.glb sortie.png [cam: face|dos|tete|mains|pieds|vehicule]
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
f, out = a[0], a[1]; vue = a[2] if len(a) > 2 else 'face'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f)
sc = bpy.context.scene
for o in sc.objects:
    if o.type == 'ARMATURE': o.data.pose_position = 'REST'; o.animation_data_clear()
bpy.context.view_layer.update()
objs = [o for o in sc.objects if o.type == 'MESH']
# boîte englobante (après pose de repos)
dg = bpy.context.evaluated_depsgraph_get()
mn = mathutils.Vector((1e9,) * 3); mx = -mn
for o in objs:
    oe = o.evaluated_get(dg)
    for c in oe.bound_box:
        w = o.matrix_world @ mathutils.Vector(c); mn = mathutils.Vector(map(min, mn, w)); mx = mathutils.Vector(map(max, mx, w))
ctr = (mn + mx) / 2; H = mx.z - mn.z; L = max(mx.x - mn.x, mx.y - mn.y)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
cible = ctr.copy(); dist = max(H, L) * 2.0; az = -25
if vue == 'tete': cible = mathutils.Vector((ctr.x, ctr.y, mx.z - H * 0.07)); dist = H * 0.32; az = -20
elif vue == 'mains': cible = mathutils.Vector((ctr.x, ctr.y, mn.z + H * 0.55)); dist = H * 0.7; az = -35
elif vue == 'pieds':
    rg = [o for o in objs if o.name.startswith('Rangers')][0]
    ps = [rg.matrix_world @ v.co for v in rg.data.vertices]
    cible = sum(ps, mathutils.Vector()) / len(ps); dist = 1.1; az = -30
elif vue == 'dos': az = 160
elif vue == 'vehicule': dist = L * 1.6; az = -40; cible.z = mn.z + H * 0.45
elif vue == 'vehicule_av': dist = L * 1.6; az = 130; cible.z = mn.z + H * 0.45
el = 12 if not vue.startswith('vehicule') else 15
d = mathutils.Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
cam.location = cible + d * dist
cam.rotation_euler = (cible - cam.location).to_track_quat('-Z', 'Y').to_euler()
for nom, rot, e in (('soleil', (50, 10, -30), 3.5), ('ciel', (60, 0, 150), 1.2)):
    l = bpy.data.objects.new(nom, bpy.data.lights.new(nom, 'SUN')); l.data.energy = e; l.rotation_euler = [math.radians(x) for x in rot]; sc.collection.objects.link(l)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.65, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6; sc.world = w
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = (640, 640) if not vue.startswith('vehicule') else (800, 450)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('tris', sum(len(o.data.loop_triangles) if o.data.loop_triangles else 0 for o in objs))
