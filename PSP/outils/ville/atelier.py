"""atelier.py : outils communs des rendus de la ville (Blender, sans fenêtre) : matières Poly Haven, pavés, lumière douce, caméra de face.
   Les images obtenues deviennent les textures du jeu ; rien de ce calcul n'est fait par la PSP. Lancer avec le python qui a le module bpy."""
import bpy, os, math, random
RAC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TEX = os.path.join(RAC, 'ASSETS', 'source', 'polyhaven', 'textures')
SORTIE = os.environ.get('RENDUS', '/tmp/rendus_ville'); os.makedirs(SORTIE, exist_ok=True)
def neuf():
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear(); return bpy.context.scene
_mats = {}
def matiere(nom, tex=None, coul=(1, 1, 1), echelle=2.0, rugueux=.85, metal=0.0, melange=1.0, bosse=.6, sat=1.0, val=1.0, tache=0.0, emission=0.0):
    """tex : dossier Poly Haven (projeté en mètres), multiplié par coul ; tache : salissures sombres irrégulières (0 à 1)"""
    if nom in _mats: return _mats[nom]
    m = bpy.data.materials.new(nom); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = rugueux; b.inputs['Metallic'].default_value = metal; col = None
    if tex:
        d = os.path.join(TEX, tex); f = {k: next((os.path.join(d, x) for x in os.listdir(d) if k in x.lower()), None) for k in ('diff', 'nor', 'rough')}
        co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / echelle,) * 3; mp.inputs['Location'].default_value = (sum(map(ord, nom)) % 97 / 97, sum(map(ord, nom)) % 89 / 89, .3); L.new(co.outputs['Object'], mp.inputs[0])
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f['diff'], check_existing=True); t.projection = 'BOX'; t.projection_blend = .1; L.new(mp.outputs[0], t.inputs[0])
        hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val; L.new(t.outputs[0], hs.inputs['Color'])
        mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = melange; L.new(hs.outputs[0], mu.inputs[6]); mu.inputs[7].default_value = (*coul, 1); col = mu.outputs[2]
        if f['nor'] and bosse:   # relief tiré de l'image de couleur : assez pour une texture vue de face
            bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bosse; bu.inputs['Distance'].default_value = .02; L.new(t.outputs[0], bu.inputs['Height']); L.new(bu.outputs[0], b.inputs['Normal'])
    if tache:
        co2 = N.new('ShaderNodeTexCoord'); mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1.6, 1.6, .45); L.new(co2.outputs['Object'], mp2.inputs[0])
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.3; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .68; L.new(mp2.outputs[0], no.inputs[0])
        ra = N.new('ShaderNodeMapRange'); ra.inputs[1].default_value = .48; ra.inputs[2].default_value = .74; ra.inputs[4].default_value = tache; L.new(no.outputs[0], ra.inputs[0])
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L.new(ra.outputs[0], m2.inputs[0]); m2.inputs[7].default_value = (.16, .13, .10, 1)
        if col: L.new(col, m2.inputs[6])
        else: m2.inputs[6].default_value = (*coul, 1)
        col = m2.outputs[2]
    if col: L.new(col, b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*coul, 1)
    if emission: b.inputs['Emission Color'].default_value = (*coul, 1); b.inputs['Emission Strength'].default_value = emission
    _mats[nom] = m; return m
def vitre(nom, c1=(.035, .10, .22), c2=(.10, .25, .45)):
    """verre bleu vu de face : reflet du ciel peint, plus clair en haut, avec des nuages flous"""
    if nom in _mats: return _mats[nom]
    m = bpy.data.materials.new(nom); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .25
    co = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .9; no.inputs['Detail'].default_value = 3; no.inputs['Distortion'].default_value = .6; L.new(co.outputs['Object'], no.inputs[0])
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .35; r.inputs[2].default_value = .68; L.new(no.outputs[0], r.inputs[0])
    mi = N.new('ShaderNodeMix'); mi.data_type = 'RGBA'; L.new(r.outputs[0], mi.inputs[0]); mi.inputs[6].default_value = (*c1, 1); mi.inputs[7].default_value = (*c2, 1); L.new(mi.outputs[2], b.inputs['Base Color']); _mats[nom] = m; return m
def maille(nom, V, F, mat, lisse=False):
    me = bpy.data.meshes.new(nom); me.from_pydata(V, [], F); me.update(); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    if lisse: me.shade_smooth()
    return o
def pave(x0, x1, y0, y1, z0, z1, mat, bis=.012):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; o = maille('p', V, [(0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (4, 5, 7, 6), (2, 3, 1, 0)], mat)
    if bis and min(x1 - x0, y1 - y0, z1 - z0) > bis * 2.5: b = o.modifiers.new('b', 'BEVEL'); b.width = bis; b.segments = 1
    return o
def tube(a, b, r, mat, n=10):
    from mathutils import Vector
    a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('Z', 'Y'); V, F = [], []
    for k in range(n): t = 2 * math.pi * k / n; p = q @ Vector((math.cos(t) * r, math.sin(t) * r, 0)); V += [a + p, b + p]
    for k in range(n): i, j = 2 * k, 2 * ((k + 1) % n); F.append((i, j, j + 1, i + 1))
    F += [tuple(range(0, 2 * n, 2))[::-1], tuple(range(1, 2 * n, 2))]; return maille('t', V, F, mat, False)
def percer(x0, x1, z0, z1, trous, mat, y0=0.0, y1=.35):
    """mur de face avec des trous rectangulaires (x0, x1, z0, z1) : pavés autour, d'un seul tenant pour la matière"""
    xs = sorted({x0, x1, *[t[0] for t in trous], *[t[1] for t in trous]}); zs = sorted({z0, z1, *[t[2] for t in trous], *[t[3] for t in trous]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            mx, mz = (a + b) / 2, (c + d) / 2
            if any(t[0] < mx < t[1] and t[2] < mz < t[3] for t in trous): continue
            pave(a, b, y0, y1, c, d, mat, 0)
def lumiere(ciel=.9, soleil=2.2, direction=(.35, .55, -1.0), douceur=25):
    s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .93, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = ciel
    if soleil:
        from mathutils import Vector
        l = bpy.data.lights.new('s', 'SUN'); l.energy = soleil; l.angle = math.radians(douceur); l.color = (1, .95, .86); o = bpy.data.objects.new('s', l); s.collection.objects.link(o); o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
def rendre(fichier, cx, cz, larg, haut, px, py, ech=48, transparent=False, y=-30, vue='face', cible=None):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(larg, haut); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; c.clip_end = 500
    o.location = (cx, y, cz); o.rotation_euler = (math.pi / 2, 0, 0)
    if vue == 'dessus': o.location = (cx, cz, 60); o.rotation_euler = (0, 0, 0)
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = ech; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.cycles.transparent_max_bounces = 24
    s.render.resolution_x, s.render.resolution_y = px, py; s.render.resolution_percentage = 100; s.render.film_transparent = transparent; s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'; s.render.filepath = os.path.join(SORTIE, fichier); bpy.ops.render.render(write_still=True)
