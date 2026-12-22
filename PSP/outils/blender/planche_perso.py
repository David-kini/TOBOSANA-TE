"""Planche de contrôle d'un personnage .glb : plusieurs vues et poses dans une seule image (Cycles CPU). Faces vues de dos en MAGENTA.
Usage : python planche_perso.py -- modele.glb sortie.png largeur_case hauteur_case vue:clip:temps[:cadre] ...   (vue = angle en degrés, 0 = face ; clip « - » = repos ; cadre = corps, buste, tete, pieds)"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; F, OUT, LX, LY = a[0], a[1], int(a[2]), int(a[3]); CASES = [c.split(':') for c in a[4:]]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=F); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
for o in list(sc.objects):
    if o.name.startswith('Icosphere') or (os.environ.get('SANS_FUSIL') and o.name == 'Fusil'): bpy.data.objects.remove(o)
for m in bpy.data.materials:
    nt = m.node_tree; m.use_backface_culling = False
    if not nt or 'Arme' in m.name: continue
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); sort = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 0, 1, 1); x = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(g.outputs['Backfacing'], x.inputs[0]); nt.links.new(bs.outputs[0], x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], sort.inputs[0])
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] <= 256: n.interpolation = 'Closest' if os.environ.get('BRUT') else 'Linear'
MS = [o for o in sc.objects if o.type == 'MESH']; col = bpy.data.collections.new('cases'); sc.collection.children.link(col)
if not arm.animation_data: arm.animation_data_create()
cote = 1.95; pas = cote * LX / LY; NCOL = int(os.environ.get('COLONNES', len(CASES)))
for i, c in enumerate(CASES):
    ang, clip, t = float(c[0]), c[1], float(c[2]); cadre = c[3] if len(c) > 3 else 'corps'
    if clip == '-': arm.data.pose_position = 'REST'
    else:
        arm.data.pose_position = 'POSE'; ac = bpy.data.actions[clip]; arm.animation_data.action = ac
        if hasattr(ac, 'slots') and ac.slots: arm.animation_data.action_slot = ac.slots[0]
        f0, f1 = ac.frame_range; sc.frame_set(int(f0 + (f1 - f0) * t))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tete = arm.matrix_world @ arm.pose.bones['Head'].head; ha = arm.matrix_world @ arm.pose.bones['Hips'].head; 
    k, vise = {'corps': (1, Vector((ha.x, ha.y, .90))), 'buste': (2.6, tete + Vector((0, 0, -.18))), 'tete': (5.2, tete + Vector((0, -.02, .05))), 'pieds': (3.2, Vector((ha.x, ha.y, .25))), 'taille': (2.6, ha + Vector((0, 0, .02)))}[cadre]
    li, co = divmod(i, NCOL); R = __import__('mathutils').Matrix.Rotation(math.radians(ang), 4, 'Z'); T = __import__('mathutils').Matrix
    bz = Vector((co * pas, 0, -li * cote))
    for o in MS:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); M = T.Translation(bz) @ T.Scale(k, 4) @ R @ T.Translation(-vise) @ o.matrix_world
        # découpe à la case
        q = bpy.data.objects.new('c', me); q.matrix_world = M; col.objects.link(q)
        if k > 1:
            import bmesh; bm = bmesh.new(); bm.from_mesh(me); hs, vs = pas / 2 * .99, cote / 2 * .99
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(abs((p := M @ v.co - bz).x) > hs or abs(p.z) > vs for v in f.verts)], context='FACES'); bm.to_mesh(me); bm.free()
for o in MS: o.hide_render = True
nl = math.ceil(len(CASES) / NCOL); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
W, Hh = LX * NCOL, LY * nl; cam.data.ortho_scale = max(pas * NCOL, cote * nl); cam.data.clip_end = 100; cam.location = (pas * (NCOL - 1) / 2, -20, -cote * (nl - 1) / 2); cam.rotation_euler = (math.pi / 2, 0, 0)
for r, e, an in (((48, 0, -38), 3.3, 6), ((60, 0, 55), 1.0, 40)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = e; l.data.angle = math.radians(an); l.rotation_euler = [math.radians(v) for v in r]; sc.collection.objects.link(l)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .66, .70, 1); bg.inputs[1].default_value = .65; sc.world = wd
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = W, Hh; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
