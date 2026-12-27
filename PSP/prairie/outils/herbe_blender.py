"""Touffes d'herbe haute de la prairie : rendu Cycles (fond transparent) vu de côté, soleil rasant à gauche.
Usage : python herbe_blender.py SORTIE [numéros...]     -> SORTIE/touffe_N.npy (RGBA linéaire, alpha prémultiplié)
Chaque brin est un ruban courbé ; des touffes voisines invisibles font l'ombre du reste de la prairie, si bien que
seul le haut des brins reçoit le soleil (comme dans un vrai pré au crépuscule)."""
import bpy, sys, math, numpy as np, os, time
LARGE, HAUT = 1.5, 1.0   # case de l'atlas, en mètres (256 x 170 points à la fin)
PXL, PXH = 1024, 682

# genre, graine, nb brins, hauteur min/max, largeur du pied, penché (vent), étalement, soleil, teinte
TOUFFES = [
    dict(g=1,  n=520, h=(.46, .94), pied=.56, vent=.44, etale=.28, soleil=1, sec=.16),
    dict(g=2,  n=480, h=(.44, 1.02), pied=.52, vent=.62, etale=.32, soleil=1, sec=.24),
    dict(g=3,  n=440, h=(.44, .93), pied=.54, vent=.36, etale=.38, soleil=1, sec=.32, epis=14),
    dict(g=5,  n=540, h=(.44, .93), pied=.56, vent=.44, etale=.30, soleil=0, sec=.10),
    dict(g=6,  n=500, h=(.44, 1.01), pied=.52, vent=.60, etale=.34, soleil=0, sec=.16),
    dict(g=8,  n=460, h=(.56, .97), pied=.15, vent=.08, etale=.46, soleil=.35, sec=.03, sombre=1, cx=-.375),
    dict(g=9,  n=230, h=(.42, .92), pied=.22, vent=.20, etale=.26, soleil=1, sec=.92, epis=16, cx=.375),
    # grands brins clairs, larges et presque droits, qui dépassent du pré et prennent le dernier soleil
    dict(g=12, n=40,  h=(.52, 1.02), pied=.60, vent=.30, etale=.17, soleil=1, sec=.70, large=(.011, .021), courbe=.30, casse=.16, voisins=dict(n=440, h=(.44, .93), pied=.54, vent=.36, etale=.38, soleil=1, sec=.32)),
]

def brins(t, graine, decal=(0, 0), densite=1.0):
    """rubans courbés : sommets, faces, uv (x : travers, y : long du brin), teinte propre à chaque brin"""
    r = np.random.default_rng(graine)
    n = int(t['n'] * densite); S = 9
    V = np.zeros((n, S + 1, 2, 3)); C = np.zeros((n, S + 1, 2, 4))
    x0 = t['pied'] * np.where(r.random(n) < .55, r.uniform(-1, 1, n), r.triangular(-1.12, 0, 1.12, n)); y0 = r.normal(0, .10, n)
    L = t['h'][0] + (t['h'][1] - t['h'][0]) * r.beta(1.6, 1.9, n)
    az = r.uniform(0, 2 * math.pi, n); pen = np.abs(r.normal(0, t['etale'], n))          # départ écarté de la verticale
    dx = np.sin(pen) * np.cos(az) + x0 / max(t['pied'], .1) * .16; dy = np.sin(pen) * np.sin(az) * .7
    courbe = (r.gamma(2.2, .20, n) + .10) * t.get('courbe', 1)                              # le brin retombe vers le bout
    casse = np.where(r.random(n) < t.get('casse', 0), r.integers(4, 7, n), 99); sens = r.choice([-1, 1], n)      # brins cassés
    vx = t['vent'] * r.uniform(.4, 1.5, n); vy = r.normal(0, .16, n)
    lar = r.uniform(*t.get('large', (.0042, .0088)), n) * (1.0 + .35 * (r.random(n) < .15))
    tour = r.uniform(0, math.pi, n)
    sec = r.random(n) < t['sec']; ton = r.random(n); vif = r.uniform(.70, 1.25, n)
    epi = np.zeros(n, bool); epi[:t.get('epis', 0)] = True
    lar[epi] = .0034; L[epi] = t['h'][1] * r.uniform(.90, 1.04, epi.sum()); courbe[epi] *= .45; sec[epi] = True
    p = np.stack([x0 + decal[0] + t.get('cx', 0), y0 + decal[1], np.zeros(n) - .02], 1)
    d = np.stack([dx, dy, np.ones(n)], 1); d /= np.linalg.norm(d, axis=1)[:, None]
    for s in range(S + 1):
        u = s / S
        w = lar * np.clip(1.05 - u ** 2.6, 0.04, 1) * (.62 + .38 * min(1, u * 5))
        w = np.where(epi & (u > .80), .0105 * np.sin(np.clip((u - .80) / .20, 0, 1) * math.pi) ** .7 + .0015, w)
        lat = np.stack([np.cos(tour + u * .9), np.sin(tour + u * .9), np.zeros(n)], 1)
        lat -= d * np.sum(lat * d, 1)[:, None]; lat /= np.linalg.norm(lat, axis=1)[:, None] + 1e-6
        V[:, s, 0] = p - lat * w[:, None] * .5; V[:, s, 1] = p + lat * w[:, None] * .5
        C[:, s, :, 0] = ton[:, None]; C[:, s, :, 1] = u; C[:, s, :, 2] = sec[:, None]; C[:, s, :, 3] = vif[:, None] * .5
        # le brin s'incline de plus en plus : vent + poids
        d = d + (np.stack([vx * (.35 + u), vy * u, -courbe * (.25 + 1.5 * u)], 1) + np.stack([dx, dy, np.zeros(n)], 1) * courbe[:, None] * .8) / S * 1.15
        d[casse == s] = np.stack([.9 * sens, .2 * np.ones(n), -.25 * np.ones(n)], 1)[casse == s]
        d /= np.linalg.norm(d, axis=1)[:, None]; p = p + d * (L / S)[:, None]
    base = (np.arange(n) * (S + 1) * 2)[:, None] + np.arange(S)[None] * 2
    F = np.stack([base, base + 1, base + 3, base + 2], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F, C.reshape(-1, 4)

def objet(nom, V, F, C, mat):
    m = bpy.data.meshes.new(nom); m.from_pydata(V.tolist(), [], F.tolist())
    a = m.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', C.astype(np.float32).ravel())
    m.materials.append(mat); m.polygons.foreach_set('use_smooth', [True] * len(F)); m.update()
    o = bpy.data.objects.new(nom, m); bpy.context.scene.collection.objects.link(o); return o

def matiere(t):
    m = bpy.data.materials.new('brin'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    at = N.new('ShaderNodeVertexColor'); at.layer_name = 'c'; sp = N.new('ShaderNodeSeparateColor'); L.new(at.outputs[0], sp.inputs[0])
    def rampe(pts):
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(pts): e.new(.5)
        for q, (x, c) in zip(e, pts): q.position = x; q.color = (*c, 1)
        L.new(sp.outputs[1], r.inputs[0]); return r
    if t.get('sombre'):
        v1 = rampe([(0, (.012, .018, .008)), (.45, (.030, .052, .018)), (1, (.075, .105, .035))])
        v2 = rampe([(0, (.012, .016, .008)), (.45, (.040, .058, .018)), (1, (.110, .120, .040))])
    else:
        v1 = rampe([(0, (.030, .036, .012)), (.35, (.072, .098, .024)), (.75, (.165, .185, .048)), (1, (.270, .245, .080))])
        v2 = rampe([(0, (.034, .034, .012)), (.35, (.105, .108, .026)), (.75, (.240, .205, .058)), (1, (.360, .280, .100))])
    sc = rampe([(0, (.085, .058, .028)), (.4, (.215, .150, .066)), (1, (.420, .305, .150))])
    a = N.new('ShaderNodeMix'); a.data_type = 'RGBA'; L.new(sp.outputs[0], a.inputs[0]); L.new(v1.outputs[0], a.inputs[6]); L.new(v2.outputs[0], a.inputs[7])
    b = N.new('ShaderNodeMix'); b.data_type = 'RGBA'; L.new(sp.outputs[2], b.inputs[0]); L.new(a.outputs[2], b.inputs[6]); L.new(sc.outputs[0], b.inputs[7])
    k = N.new('ShaderNodeVectorMath'); k.operation = 'SCALE'; L.new(b.outputs[2], k.inputs[0])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 2; L.new(at.outputs[1], mu.inputs[0]); L.new(mu.outputs[0], k.inputs['Scale'])
    d = N.new('ShaderNodeBsdfDiffuse'); L.new(k.outputs[0], d.inputs[0])
    tr = N.new('ShaderNodeBsdfTranslucent'); L.new(k.outputs[0], tr.inputs[0])
    g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .52; g.inputs[0].default_value = (.62, .56, .40, 1)
    m1 = N.new('ShaderNodeMixShader'); m1.inputs[0].default_value = .48; L.new(d.outputs[0], m1.inputs[1]); L.new(tr.outputs[0], m1.inputs[2])
    m2 = N.new('ShaderNodeMixShader'); m2.inputs[0].default_value = .07; L.new(m1.outputs[0], m2.inputs[1]); L.new(g.outputs[0], m2.inputs[2])
    o = N.new('ShaderNodeOutputMaterial'); L.new(m2.outputs[0], o.inputs[0]); return m

def rendre(i):
    t = TOUFFES[i]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = 64; c.use_adaptive_sampling = False; c.use_denoising = False
    c.max_bounces = 6; c.transmission_bounces = 4; c.diffuse_bounces = 3; c.sample_clamp_indirect = 4; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
    s.render.film_transparent = True; s.render.resolution_x = PXL; s.render.resolution_y = PXH; s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ.get('FILS', 4))
    s.view_settings.view_transform = 'Raw'
    mat = matiere(t)
    objet('touffe', *brins(t, t['g']), mat)
    # le reste de la prairie : ombre et rebonds, invisible pour l'image
    k = 0
    for gx in range(-5, 6):
        for gy in range(-4, 5):
            if gx == 0 and gy == 0: continue
            k += 1
            if k % 1: continue
            q = {**t, **t.get('voisins', {})}; V, F, C = brins({**q, 'epis': 0, 'h': (q['h'][0] * .86, q['h'][1] * .80)}, 100 + k, (gx * .72 + (gy % 2) * .3, gy * .42), .34)
            o = objet('v%d' % k, V, F, C, mat); o.visible_camera = False
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -.02)); p = bpy.context.object; p.visible_camera = False
    mt = bpy.data.materials.new('terre'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.035, .028, .016, 1); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1; p.data.materials.append(mt)
    # soleil : à gauche, un peu derrière les brins, très bas
    el, az = math.radians(13), math.radians(18)
    if t['soleil']:
        l = bpy.data.lights.new('soleil', 'SUN'); l.energy = 7.5 * t['soleil']; l.color = (1, .70, .40); l.angle = math.radians(2.2)
        o = bpy.data.objects.new('soleil', l); s.collection.objects.link(o)
        vers = np.array([math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), -math.sin(el)])   # sens des rayons : vers la droite et vers nous
        import mathutils; o.rotation_euler = mathutils.Vector((0, 0, -1)).rotation_difference(mathutils.Vector(vers)).to_euler()
    w = bpy.data.worlds.new('ciel'); s.world = w; w.use_nodes = True; nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = .48; e[0].color = (.10, .09, .07, 1); e[1].position = 1; e[1].color = (.62, .60, .66, 1); q = e.new(.53); q.color = (.95, .74, .62, 1)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .85
    # caméra : de face, très légèrement plongeante
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = LARGE; co = bpy.data.objects.new('c', cam); s.collection.objects.link(co)
    inc = math.radians(7); D = 6; cy = HAUT / 2 - .035
    co.location = (0, -D * math.cos(inc), cy + D * math.sin(inc)); co.rotation_euler = (math.radians(90) - inc, 0, 0); s.camera = co
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'
    f = os.path.join(sortie, 'touffe_%d.exr' % (i + 1)); s.render.filepath = f
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; a = np.array(im.pixels[:], np.float32).reshape(PXH, PXL, 4)[::-1]
    np.save(os.path.join(sortie, 'touffe_%d.npy' % (i + 1)), a); os.remove(f)
    print('touffe', i + 1, 'rendue en %.0f s' % (time.time() - t0), 'alpha moyen %.2f' % a[..., 3].mean(), flush=True)

if __name__ == '__main__':
    sortie = sys.argv[1]; voulus = [int(a) for a in sys.argv[2:]]
    for i in (voulus or range(1, len(TOUFFES) + 1)): rendre(i - 1)
