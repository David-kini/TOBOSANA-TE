"""Sol de la prairie vu d'en haut, raccordable (3,2 m de côté) : pieds d'herbe, feuilles couchées, terre.
Usage : python sol_blender.py SORTIE.npy"""
import bpy, sys, math, os, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import herbe_blender as hb
COTE, PX = 3.2, 768
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = 40; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 5
s.render.resolution_x = s.render.resolution_y = PX; s.render.threads_mode = 'FIXED'; s.render.threads = 4; s.view_settings.view_transform = 'Raw'
r = np.random.default_rng(7); V, F, C = [], [], []; n = 0
mat = hb.matiere(dict(g=1))
G = 13
for k in range(G * G):
    t = dict(g=k, n=62, h=(.16, .60), pied=.20, vent=.75, etale=.62, sec=.42); a, b, d = hb.brins(t, 500 + k)
    x, y = (np.array([k % G, k // G]) + r.random(2)) * COTE / G; z = 0
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            q = a + np.array([x + i * COTE, y + j * COTE, z])
            if q[:, 0].max() < -.1 or q[:, 0].min() > COTE + .1 or q[:, 1].max() < -.1 or q[:, 1].min() > COTE + .1: continue
            V.append(q); F.append(b + n); C.append(d); n += len(q)
hb.objet('sol', np.concatenate(V), np.concatenate(F), np.concatenate(C), mat)
bpy.ops.mesh.primitive_plane_add(size=12, location=(COTE / 2, COTE / 2, 0)); p = bpy.context.object
m = bpy.data.materials.new('terre'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.030, .023, .012, 1); b.inputs['Roughness'].default_value = 1; p.data.materials.append(m)
l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.0; l.color = (1, .80, .58); l.angle = .3; o = bpy.data.objects.new('s', l); o.rotation_euler = (0, math.radians(-58), math.radians(-12)); s.collection.objects.link(o)
w = bpy.data.worlds.new('c'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.70, .66, .66, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = COTE; co = bpy.data.objects.new('c', cam); co.location = (COTE / 2, COTE / 2, 5); s.collection.objects.link(co); s.camera = co
s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; f = sys.argv[1] + '.exr'; s.render.filepath = f; t0 = time.time(); bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; a = np.array(im.pixels[:], np.float32).reshape(PX, PX, 4)[::-1]; np.save(sys.argv[1], a); os.remove(f); print('sol rendu en %.0f s' % (time.time() - t0))
