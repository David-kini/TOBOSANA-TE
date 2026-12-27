"""Les lointains de la prairie, calculés en panorama depuis le milieu du plateau (Cycles, fond transparent).
Trois plans : loin (collines, immeubles, montagnes), milieu (vallée, champs, haies, bois du sud), proche (falaise et forêt à l'est).
Usage : python decor_blender.py PLAN SORTIE largeur az0 az1 el0 el1 rayons fils      (angles en degrés, azimut 0 = nord, positif vers l'est)
Écrit SORTIE_lum.npy (couleur linéaire prémultipliée + alpha) et SORTIE_geo.npy (distance/8000, altitude, 0, alpha), sans brume :
la brume est ajoutée ensuite par decor_images.py, ce qui permet de régler les couleurs sans refaire le calcul."""
import bpy, sys, math, os, time, numpy as np, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carte import fbm, bruit, lisse, SOLEIL
OEIL = 4.5                 # hauteur de l'oeil au-dessus du plateau (altitude 0)
FOND = -32.0               # fond de la vallée
MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../ASSETS/source/polyhaven/models/')
R = np.random.default_rng(5)
rad = np.radians

# --- silhouettes : hauteur angulaire des crêtes selon l'azimut (d'après l'image)
def inter(az, pts): a = np.array(pts, float); return np.interp(az, a[:, 0], a[:, 1])
COL_GRANDE = [(-74, -1.2), (-68, -.5), (-62, .35), (-56, 1.1), (-50, 1.9), (-42, 3.5), (-36, 4.55), (-31, 4.95), (-27.5, 5.05), (-24.6, 4.65), (-21.6, 3.45), (-18.6, 1.95), (-15.5, .45), (-12.5, -.4), (-9, -.9)]
def el_petite(az): return 1.55 * np.exp(-((az + 10.9) / 1.75) ** 2) + .9 * np.exp(-((az + 7.4) / 1.9) ** 2) + .55 * np.exp(-((az - 20) / 6) ** 2) - .25
def el_monts(az):
    a = (az + 180) % 360 - 180; b = .30 + .55 * fbm(a / 13 + 40, a * 0 + 3.3, 7, 4) + .35 * (fbm(a / 3.1 + 9, a * 0 + 1.7, 8, 3) - .5)
    return b + 1.25 * np.exp(-((a + 108) / 26) ** 2) + .55 * np.exp(-((a + 72) / 9) ** 2) * .5 + 1.0 * np.exp(-((a - 88) / 24) ** 2) + .6 * np.exp(-((a - 130) / 20) ** 2)
def el_sud(az):
    a = np.asarray(az) % 360; return -4.6 + 4.75 * lisse(128, 158, a) * (1 - lisse(214, 246, a)) + .7 * (fbm(a / 9, a * 0 + 5, 31, 3) - .5) * lisse(128, 158, a) * (1 - lisse(214, 246, a))
R_GRANDE, R_PETITE, R_MONTS, R_SUD = 2300., 4300., 7000., 500.
# --- plateau de la falaise (azimut, distance)
FALAISE = [(9.0, 268), (10.2, 256), (12, 246), (15, 240), (19, 236), (27, 227), (38, 217), (52, 222), (68, 246), (85, 300), (104, 390), (116, 600), (60, 900), (20, 800), (12, 520), (9.6, 390), (8.6, 320)]
_P = np.array([(r * math.sin(rad(a)), r * math.cos(rad(a))) for a, r in FALAISE])
def dans_falaise(x, y):
    """distance au bord de la falaise, positive sur le plateau"""
    x = np.asarray(x, float); y = np.asarray(y, float); d = np.full(x.shape, 1e9); s = np.zeros(x.shape, bool); n = len(_P)
    for i in range(n):
        a, b = _P[i], _P[(i + 1) % n]; e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]))
        c = ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); s ^= c
    return np.where(s, d, -d)
def sol(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); r = np.hypot(x, y) + 1e-6; az = np.degrees(np.arctan2(x, y))
    z = FOND + 3.0 * (fbm(x / 210, y / 210, 51, 3) - .5) + .0022 * np.maximum(r - 900, 0)
    def crete(el, r0, l0, l1): h = np.tan(rad(el)) * r0 + OEIL - FOND; q = np.where(r < r0, (r - r0) / l0, (r - r0) / l1); return np.maximum(h, 0) * np.exp(-q * q)
    z = np.maximum(z, FOND + crete(inter(az, COL_GRANDE), R_GRANDE, 560, 700) * (1 + .10 * (fbm(x / 260, y / 260, 53, 3) - .5)))
    z = np.maximum(z, FOND + crete(el_petite(az), R_PETITE, 700, 700)); z = np.maximum(z, FOND + crete(el_sud(az), R_SUD, 130, 300))
    d = dans_falaise(x, y); haut = -7.6 + .006 * np.clip(d, 0, 200) + 1.2 * (fbm(x / 40, y / 40, 57, 3) - .5)
    return np.where(d > 0, np.maximum(z, haut), z)

# --- matières
def mat_simple(nom, couleur, rug=1.0, noeuds=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*couleur, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Specular IOR Level'].default_value = .1
    if noeuds: noeuds(m.node_tree, b)
    return m
def attribut_couleur(nt, b): a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'c'; nt.links.new(a.outputs[0], b.inputs['Base Color'])
def maillage(nom, V, F, mat, C=None, lisser=True):
    m = bpy.data.meshes.new(nom); V = np.asarray(V, np.float32).reshape(-1, 3); F = np.asarray(F, np.int32)
    m.vertices.add(len(V)); m.vertices.foreach_set('co', V.ravel()); n = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, n, dtype=np.int32)); m.update(calc_edges=True)
    if C is not None: a = m.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.asarray(C, np.float32).reshape(-1, 3), np.ones((len(V), 1), np.float32)], 1).ravel())
    m.polygons.foreach_set('use_smooth', np.full(len(F), bool(lisser)))
    m.materials.append(mat); o = bpy.data.objects.new(nom, m); bpy.context.scene.collection.objects.link(o); return o
def grille_polaire(az0, az1, naz, rs, couleur=None, z=sol):
    a = rad(np.linspace(az0, az1, naz + 1)); r = np.asarray(rs, float); A, Q = np.meshgrid(a, r); x = Q * np.sin(A); y = Q * np.cos(A); zz = z(x, y)
    i = np.arange(naz)[None] + np.arange(len(r) - 1)[:, None] * (naz + 1); F = np.stack([i, i + 1, i + naz + 2, i + naz + 1], -1).reshape(-1, 4)
    return np.stack([x, y, zz], -1).reshape(-1, 3), F, (couleur(x, y, zz).reshape(-1, 3) if couleur else None)

# --- arbres : modèles Poly Haven (CC0) ; chaque arbre de la forêt est une copie légère
ESPECES = {}
def espece(cle, nom, haut):
    g = MOD + nom + '/' + nom + '_1k.gltf'; b = MOD + nom + '/' + nom + '.bin'
    if not os.path.exists(b):      # fichier rangé en morceaux dans le dépôt
        T = '/tmp/pr/gltf_' + nom; os.makedirs(T, exist_ok=True); import glob, shutil
        if not os.path.exists(T + '/' + nom + '.bin'):
            with open(T + '/' + nom + '.bin.%d' % os.getpid(), 'wb') as o:
                for p in sorted(glob.glob(b + '.part*')): o.write(open(p, 'rb').read())
            os.replace(T + '/' + nom + '.bin.%d' % os.getpid(), T + '/' + nom + '.bin')
        shutil.copy(g, T)
        if not os.path.exists(T + '/textures'): os.symlink(os.path.abspath(MOD + nom + '/textures'), T + '/textures')
        g = T + '/' + nom + '_1k.gltf'
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); l = [o for o in bpy.data.objects if o not in avant]; res = []
    for o in l:
        if o.type == 'MESH':
            o.data.transform(o.matrix_world); n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
            v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, 2] -= v[:, 2].min(); v *= haut / v[:, 2].max(); o.data.vertices.foreach_set('co', v.ravel()); o.data.update(); res.append(o.data)
    for o in l: bpy.data.objects.remove(o)
    ESPECES[cle] = res
def planter(x, y, cles, ech=(.8, 1.25), enfonce=.4, z=None, etire=(.9, 1.15)):
    x = np.atleast_1d(x); y = np.atleast_1d(y); zz = sol(x, y) if z is None else np.broadcast_to(z, x.shape); sc = bpy.context.scene.collection; k = R.integers(0, len(cles), len(x)); e = R.uniform(*ech, len(x)); a = R.uniform(0, 2 * math.pi, len(x)); et = R.uniform(*etire, len(x))
    for i in range(len(x)):
        l = ESPECES[cles[k[i]]]; o = bpy.data.objects.new('a', l[R.integers(0, len(l))]); o.location = (x[i], y[i], zz[i] - enfonce * e[i]); o.scale = (e[i], e[i], e[i] * et[i]); o.rotation_euler = (0, 0, a[i]); sc.objects.link(o)
def semis(n, az0, az1, r0, r1, r=None):
    r = r or R; a = rad(r.uniform(az0, az1, n)); q = np.sqrt(r.uniform(r0 * r0, r1 * r1, n)); return q * np.sin(a), q * np.cos(a)

VERT = np.array([.050, .058, .024]); PRE = np.array([.115, .118, .048]); PAILLE = np.array([.30, .235, .135]); TERRE = np.array([.36, .245, .185])
def teinte_vallee(x, y, z):
    """prés, friches et champs pâles, sans bord net (la brume en efface l'essentiel)"""
    n = fbm(x / 60, y / 60, 60, 3)[..., None]; c = PRE * (1 - n) + VERT * n; u = (x * .94 + y * .34) / 190; v = (-x * .34 + y * .94) / 270
    h = fbm(u + 3, v + 7, 77, 2)[..., None]; c = c + (PAILLE * .8 - c) * lisse(.58, .74, h) * .75; g = fbm(u * 1.7 + 9, v * 1.7, 78, 2)[..., None]; c = c * (1 - .45 * lisse(.55, .75, g)); return c * (.85 + .3 * fbm(x / 9, y / 9, 61, 2)[..., None])

def scene_loin():
    espece('a', 'island_tree_01', 15); espece('b', 'tree_small_02', 16); espece('c', 'island_tree_02', 13)
    m = mat_simple('sol', (.05, .06, .03), noeuds=attribut_couleur)
    def c(x, y, z): return VERT * .8 * (.8 + .4 * fbm(x / 90, y / 90, 63, 3)[..., None]) + 0 * x[..., None]
    maillage('grande', *grille_polaire(-76, -6, 700, np.concatenate([np.linspace(1250, 2300, 60), np.linspace(2340, 3000, 14)]))[:2], m, grille_polaire(-76, -6, 700, np.concatenate([np.linspace(1250, 2300, 60), np.linspace(2340, 3000, 14)]), c)[2])
    maillage('petite', *grille_polaire(-22, 40, 500, np.linspace(3300, 4700, 40))[:2], m, grille_polaire(-22, 40, 500, np.linspace(3300, 4700, 40), c)[2])
    def zm(x, y): r = np.hypot(x, y); az = np.degrees(np.arctan2(x, y)); h = np.tan(rad(el_monts(az))) * R_MONTS + OEIL - FOND; return FOND + h * np.exp(-((r - R_MONTS) / np.where(r < R_MONTS, 1500, 1500)) ** 2) * (1 + .22 * (fbm(x / 800, y / 800, 66, 4) - .5))
    q = grille_polaire(-180, 180, 1800, np.linspace(4800, 8200, 46), c, zm); maillage('monts', *q[:2], m, q[2])
    q = grille_polaire(-180, 180, 1400, np.concatenate([np.linspace(1500, 3000, 12), np.linspace(3300, 5200, 8)]), teinte_vallee, lambda x, y: FOND + .0022 * np.maximum(np.hypot(x, y) - 900, 0) - 2.0); maillage('plaine', *q[:2], m, q[2])
    x, y = semis(15500, -70, -9, 1480, 2380); az = np.degrees(np.arctan2(x, y)); ok = (sol(x, y) > FOND + 7) & (fbm(x / 150, y / 150, 68, 3) > .30); planter(x[ok], y[ok], 'abc', (.8, 1.35))
    x, y = semis(5200, -17, 30, 3650, 4320); ok = sol(x, y) > FOND + 16; planter(x[ok], y[ok], 'abc', (1.0, 1.6))
    # bois et haies de la plaine lointaine
    for k in range(95):
        a = R.uniform(-180, 180); r = R.uniform(1550, 3100); n = R.integers(14, 60); t = rad(a) + math.pi / 2 + R.normal(0, .5); L = n * R.uniform(5, 9); s = R.uniform(-.5, .5, n) * L; x = r * math.sin(rad(a)) + s * math.sin(t) + R.normal(0, 7, n); y = r * math.cos(rad(a)) + s * math.cos(t) + R.normal(0, 7, n)
        planter(x, y, 'abc', (.8, 1.35), 3.0, z=FOND + .0022 * max(r - 900, 0) - 2)
    # immeubles : barres et tours, façades à fenêtres
    def facade(nt, b):
        g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], s.inputs[0]); co = nt.nodes.new('ShaderNodeCombineXYZ'); ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(s.outputs[0], ad.inputs[0]); nt.links.new(s.outputs[1], ad.inputs[1]); nt.links.new(ad.outputs[0], co.inputs[0]); nt.links.new(s.outputs[2], co.inputs[1])
        br = nt.nodes.new('ShaderNodeTexBrick'); nt.links.new(co.outputs[0], br.inputs['Vector']); br.offset = 0; br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 4.2; br.inputs['Row Height'].default_value = 3.0; br.inputs['Mortar Size'].default_value = .85; br.inputs['Color1'].default_value = (.15, .15, .17, 1); br.inputs['Color2'].default_value = (.24, .22, .22, 1); br.inputs['Mortar'].default_value = (.80, .74, .70, 1); nt.links.new(br.outputs[0], b.inputs['Base Color'])
    f = mat_simple('facade', (.4, .36, .33), .8, facade); toit = mat_simple('toit', (.22, .20, .19)); V, F = [], []
    def bloc(az, r, larg, prof, h, tourne):
        x, y = r * math.sin(rad(az)), r * math.cos(rad(az)); t = rad(-az) + tourne; c, s = math.cos(t), math.sin(t); z0 = FOND + .0022 * (r - 900) - 4; b = len(V)
        for q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            for z in (z0, z0 + h): px, py = q[0] * larg / 2, q[1] * prof / 2; V.append((x + px * c - py * s, y + px * s + py * c, z))
        for i in range(4): j = (i + 1) % 4; F.append((b + 2 * i, b + 2 * j, b + 2 * j + 1, b + 2 * i + 1))
        F.append((b + 1, b + 3, b + 5, b + 7))
    for a0, a1, r, h, dh in ((-27.4, -20.6, 2800, 62, 4), (-26.2, -22.0, 3050, 74, 4), (-12.6, -6.6, 3050, 70, 5), (-11.0, -8.6, 3300, 92, 5), (-5.2, -3.7, 3200, 66, 4), (2.2, 5.5, 3150, 84, 5), (7.6, 10.4, 3100, 88, 5), (10.9, 14.0, 3150, 82, 6), (8.4, 11.6, 3400, 108, 5), (15.6, 19.5, 3400, 72, 6), (34, 40, 3300, 78, 8), (62, 68, 3600, 78, 8), (-150, -143, 3300, 76, 8), (165, 172, 3300, 74, 8)):
        a = a0; t = R.normal(0, .10)
        while a < a1:
            l = R.choice([18, 26, 34, 40]); bloc(a, r + R.uniform(-25, 25), l, 14, h + R.uniform(-dh, dh), t + R.normal(0, .05)); a += math.degrees((l + R.uniform(8, 15) + (26 if R.random() < .14 else 0)) / r)
    maillage('immeubles', V, F, f, lisser=False)

def sol_est(x, y):
    """à l'est, le plateau de la falaise descend vers la vallée par un long talus boisé (pas de mur)"""
    d = dans_falaise(x, y); return np.maximum(sol(x, y), FOND + (-7.8 - FOND) * lisse(-95, 10, d + 16 * (fbm(x / 45, y / 45, 84, 3) - .5)))
def scene_milieu():
    espece('a', 'island_tree_01', 13); espece('b', 'tree_small_02', 14); espece('c', 'island_tree_02', 11); espece('s', 'searsia_lucida', 3.6)
    m = mat_simple('sol', (.05, .06, .03), noeuds=attribut_couleur)
    q = grille_polaire(-180, 180, 2880, np.concatenate([np.linspace(95, 420, 60), np.linspace(426, 1650, 190)]), teinte_vallee); V, F, C = q; az = np.degrees(np.arctan2(V[:, 0], V[:, 1])); r = np.hypot(V[:, 0], V[:, 1])
    V[:, 2] = np.where((az > -80) & (az < 45), np.minimum(V[:, 2], FOND + 2.4), V[:, 2])      # le pied des collines appartient au plan lointain
    V[:, 2] += 15 * np.exp(-((az - 8.3) / 4.6) ** 2) * lisse(630, 1240, r) * (1 - lisse(1290, 1520, r)) * (np.abs(az - 8.3) < 20)      # il monte doucement au-dessus de la brume
    est = (az > 62) & (az < 135); V[est, 2] = sol_est(V[est, 0], V[est, 1])
    # le champ labouré pâle de l'image (à droite du centre), avec ses sillons
    k = (lisse(5.0, 5.6, az) * (1 - lisse(10.8, 11.6, az)) * lisse(640, 690, r) * (1 - lisse(1290, 1330, r)))[:, None]; C = C * (1 - k) + TERRE * (1.35 + .16 * np.sin(r * .35)[:, None]) * k
    maillage('vallee', V, F, m, C)
    # arbres enfoncés de quelques mètres et serrés : des lisières pleines, sans troncs nus
    def rangee(a0, r0, a1, r1, n, larg, cl='abc', e=(.85, 1.3), enf=3.4):
        t = np.linspace(0, 1, n) + R.normal(0, .6 / n, n); a = a0 + (a1 - a0) * t; r = r0 + (r1 - r0) * t + R.normal(0, larg, n); x, y = r * np.sin(rad(a)), r * np.cos(rad(a)); planter(x, y, cl, e, enf)
    # rideaux d'arbres de l'image
    rangee(-21, 1230, -3, 1420, 260, 16, e=(1.0, 1.5)); rangee(-7.5, 1390, 13, 1450, 330, 14, e=(1.15, 1.75)); rangee(-32, 1290, -18, 1230, 230, 18, e=(1.0, 1.5)); rangee(-33, 1010, -24, 1060, 90, 24, e=(.7, 1.1)); rangee(-9, 1030, 1.5, 1080, 90, 24, e=(.6, 1.0))
    def bois(a0, a1, r0, r1, n, seuil, e=(.85, 1.45)):      # masses d'arbres noyées dans la brume, comme au centre de l'image
        x, y = semis(n, a0, a1, r0, r1); ok = fbm(x / 70, y / 70, 83, 3) > seuil; planter(x[ok], y[ok], 'abc', e, 2.6)
    bois(-19.5, -7.5, 430, 660, 1500, .42); bois(-7, 8.6, 395, 560, 1500, .40, (.7, 1.15)); bois(-34, -20.5, 440, 740, 1500, .46); bois(-6, 3.5, 600, 780, 700, .50, (.7, 1.1))
    rangee(12, 1500, 34, 1420, 300, 18); rangee(-60, 1000, -34, 1150, 330, 26); rangee(-100, 1250, -62, 1050, 420, 34); rangee(-140, 900, -100, 1100, 420, 34); rangee(88, 900, 130, 800, 460, 36); rangee(36, 1250, 90, 1150, 420, 40)
    # bois au pied du plateau : leurs cimes sortent de la brume
    for k in range(330):
        a = R.uniform(-180, 180); r = R.uniform(400, 1080)
        if 8 < a < 86 or (4 < a < 12 and r > 420): continue
        n = R.integers(10, 60); s = R.uniform(10, 34); x = r * math.sin(rad(a)) + R.normal(0, s, n); y = r * math.cos(rad(a)) + R.normal(0, s * .7, n); planter(x, y, 'abc', (.75, 1.25), 2.4)
    # le plateau de la falaise se prolonge en collines boisées vers l'est
    x, y = semis(2600, 84, 130, 330, 700); ok = fbm(x / 60, y / 60, 82, 3) > .36; planter(x[ok], y[ok], 'abc', (.85, 1.5), 3.0, z=sol_est(x[ok], y[ok]))
    x, y = semis(9000, 72, 128, 235, 760); d = dans_falaise(x, y); ok = (d > -92) & (d < 110) & (fbm(x / 38, y / 38, 85, 3) > .24); planter(x[ok], y[ok], 'abc', (.8, 1.3), 3.0, z=sol_est(x[ok], y[ok])); print('talus de l\'est', ok.sum())
    # la crête boisée du sud
    x, y = semis(9000, 126, 248, 345, 640); az = np.degrees(np.arctan2(x, y)) % 360; ok = (sol(x, y) > FOND + 5) & (fbm(x / 45, y / 45, 81, 3) > .22); planter(x[ok], y[ok], 'abc', (.8, 1.25), 3.0)

ALEA = np.random.default_rng(77).random((256, 256, 6))
def facettes(u, v, pu, pv, g):
    """roche taillée : cellules irrégulières, chacune avec son plan incliné ; rend le relief et la distance aux fissures"""
    u = u / pu + 13.7 * g; v = v / pv + 5.3 * g; iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); d1 = np.full(u.shape, 9.); d2 = d1.copy(); h = np.zeros(u.shape)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            q = ALEA[(iu + i) & 255, (iv + j) & 255]; du = u - (iu + i + q[..., 0]); dv = v - (iv + j + q[..., 1]); d = np.hypot(du, dv); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); h = np.where(m, q[..., 2] - .5 + (q[..., 3] - .5) * 1.1 * du + (q[..., 4] - .5) * 1.1 * dv, h)
    return h, d2 - d1

def scene_proche():
    espece('a', 'island_tree_01', 12); espece('b', 'tree_small_02', 13.5); espece('c', 'island_tree_02', 10); espece('j', 'jacaranda_tree', 13); espece('s', 'searsia_lucida', 3.2)
    m = mat_simple('sol', (.05, .06, .03), noeuds=attribut_couleur)
    def c(x, y, z): n = fbm(x / 9, y / 9, 60, 3)[..., None]; return PRE * .9 * (1 - n) + VERT * n
    q = grille_polaire(2, 124, 1300, np.linspace(150, 640, 260), c); V = q[0]; d = dans_falaise(V[:, 0], V[:, 1])
    V[:, 2] = np.where((d <= 0) & (d > -9), FOND + 9 * lisse(-9, 0, d), V[:, 2]); V[:, 2] = np.where((d > 0) & (d < 2.4), FOND + 9, V[:, 2]); ok = (d > -14)[q[1]].all(1); maillage('plateau', V, q[1][ok], m, q[2])
    # la paroi : ruban vertical le long du bord, sculpté en colonnes et en corniches
    P = np.concatenate([_P[-2:], _P[:11]]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); s = np.arange(0, L[-1], .30); bx = np.interp(s, L, P[:, 0]); by = np.interp(s, L, P[:, 1])
    f = np.ones(25) / 25; pad = lambda q: np.convolve(np.pad(q, 12, 'edge'), f, 'valid'); bx, by = pad(bx), pad(by); tx, ty = np.gradient(bx), np.gradient(by); n = np.hypot(tx, ty); nx, ny = ty / n, -tx / n
    if np.mean(nx * bx + ny * by) > 0: nx, ny = -nx, -ny         # vers le plateau du joueur
    nz = 84; u = np.linspace(0, 1, nz + 1); S, U = np.meshgrid(s, u); haut = sol(bx - nx * 3, by - ny * 3) + .5; bas = FOND - 1; Z = bas + (haut - bas) * U
    # craie claire, en pente raide, fissurée ; loin à droite la paroi laisse place à un talus boisé avec quelques affleurements
    AZ = np.degrees(np.arctan2(bx, by))[None] + 0 * S; talus = lisse(18.6, 21.5, AZ + 4 * (fbm(S / 20, Z / 40, 89, 3) - .5))
    wx = S + 3 * (fbm(S / 11, Z / 11, 97, 3) - .5) + .22 * Z; wz = Z + 2.4 * (fbm(S / 9 + 5, Z / 9, 98, 3) - .5)
    gros = fbm(wx / 17, wz / 30, 94, 3) - .5; f1, e1 = facettes(wx, wz, 6.5, 8.5, 1); f2, e2 = facettes(wx, wz, 2.6, 2.9, 2); f3, e3 = facettes(wx, wz, 1.0, .95, 3); fin = fbm(S / 1.3, Z / 1.5, 93, 4) - .5
    pil = np.exp(-((AZ - 9.55) / .42) ** 2) * lisse(.12, .3, U)                              # le pilier de gauche
    av = 3.4 + 5.0 * gros + 3.4 * f1 + 1.5 * f2 + .62 * f3 + .3 * fin + 8.5 * (1 - U) ** 1.35 - 1.8 * lisse(.88, 1, U) ** 2 + 3.4 * pil + talus * (13 * (1 - U) - 1)
    X = bx[None] + nx[None] * av; Y = by[None] + ny[None] * av
    cl = np.array([.400, .385, .365]); so = np.array([.200, .188, .176]); her = np.array([.066, .072, .030]); k = np.clip(.56 + .9 * f1 + .7 * f2 + .5 * f3 + .4 * fin + .8 * (fbm(S / 2.2, Z / 17, 95, 4) - .5), 0, 1)[..., None]; ff = np.maximum((1 - lisse(.01, .10, e1)) * .9, (1 - lisse(.01, .13, e2)) * .55)[..., None]
    C = (so * (1 - k) + cl * k) * (1 - .6 * ff); g = np.maximum(lisse(.60, .72, fbm(S / 6, Z / 4, 96, 4) + .14 * lisse(.84, 1.0, U) + .22 * lisse(.30, 0, U)), lisse(.35, .75, talus + .5 * (fbm(S / 8, Z / 5, 87, 3) - .5)))[..., None]; C = C * (1 - .88 * g) + her * .88 * g
    i = np.arange(len(s) - 1)[None] + np.arange(nz)[:, None] * len(s); F = np.stack([i, i + 1, i + len(s) + 1, i + len(s)], -1).reshape(-1, 4)
    o = maillage('paroi', np.stack([X, Y, Z], -1).reshape(-1, 3), F, m, C.reshape(-1, 3), lisser=False)
    # forêt : dense, lisière touffue, quelques buissons accrochés au bord
    x, y = semis(9000, 7, 118, 205, 560); d = dans_falaise(x, y); ok = (d > 2.6) & (d < 165) & ((d < 60) | (R.random(len(x)) < .55)); x, y, d = x[ok], y[ok], d[ok]
    ordre = np.argsort(d); garde = []; pris = {}      # espacement minimal : pas d'arbres emmêlés
    for k in ordre:
        c_ = (int(x[k] // 4.4), int(y[k] // 4.4)); p = 4.4 if d[k] < 40 else 5.6
        if any((x[k] - x[j]) ** 2 + (y[k] - y[j]) ** 2 < p * p for a in (-1, 0, 1) for b in (-1, 0, 1) for j in pris.get((c_[0] + a, c_[1] + b), ())): continue
        pris.setdefault(c_, []).append(k); garde.append(k)
    garde = np.array(garde); print('arbres de la falaise', len(garde)); planter(x[garde], y[garde], 'aabbcj', (.62, 1.06), 1.6)
    n = 620; q = R.integers(0, len(s), n); e = R.uniform(-1.2, 3.0, n); planter(bx[q] - nx[q] * e, by[q] - ny[q] * e, 's', (.6, 1.5), .5)
    # buissons et petits arbres accrochés au talus, quelques-uns dans les creux de la craie
    n = 9500; j = R.integers(3, nz - 4, n); q = R.integers(0, len(s), n); ok = R.random(n) < np.where(talus[j, q] > .45, .80, .055 * (g[j, q, 0] > .5)); j, q = j[ok], q[ok]; planter(X[j, q], Y[j, q], 'ssabcab', (.45, 1.0), 1.4, z=Z[j, q])
    x, y = semis(1500, 7, 120, 150, 330); d = dans_falaise(x, y); ok = (d < -3) & (d > -40) & (fbm(x / 25, y / 25, 99, 3) > .42); planter(x[ok], y[ok], 'abcs', (.55, 1.1))

def camera(az0, az1, el0, el1, l):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.latitude_min, c.latitude_max = rad(el0), rad(el1); c.longitude_min, c.longitude_max = rad(az0), rad(az1); c.clip_start = 1; c.clip_end = 20000
    o = bpy.data.objects.new('c', c); o.location = (0, 0, OEIL); o.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(o); s.camera = o; s.render.resolution_x = l; s.render.resolution_y = int(round(l * (el1 - el0) / (az1 - az0))); return s.render.resolution_x, s.render.resolution_y
def lumiere():
    s = bpy.context.scene; l = bpy.data.lights.new('soleil', 'SUN'); l.energy = 5.2; l.color = (1, .60, .36); l.angle = rad(3); o = bpy.data.objects.new('soleil', l); s.collection.objects.link(o); v = np.array(SOLEIL) + [0, 0, .06]
    o.rotation_euler = mathutils.Vector((0, 0, 1)).rotation_difference(mathutils.Vector(v)).to_euler()
    w = bpy.data.worlds.new('ciel'); s.world = w; w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = .50; e[0].color = (.07, .06, .05, 1); e[1].position = 1; e[1].color = (.40, .42, .50, 1); q = e.new(.54); q.color = (.66, .50, .43, 1); m = nt.nodes.new('ShaderNodeMapRange'); m.inputs[1].default_value = -1; nt.links.new(sx.outputs[2], m.inputs[0]); nt.links.new(m.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .8
def en_donnees():
    """chaque matière devient lumineuse : rouge = distance / 8000, vert = (altitude + 40) / 400 ; les trous des feuilles sont gardés"""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); s = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not s: continue
        m.cycles.emission_sampling = 'NONE'      # ces surfaces n'éclairent rien : calcul bien plus court
        g = nt.nodes.new('ShaderNodeNewGeometry'); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'DISTANCE'; v.inputs[1].default_value = (0, 0, OEIL); nt.links.new(g.outputs['Position'], v.inputs[0]); k = nt.nodes.new('ShaderNodeMath'); k.operation = 'DIVIDE'; k.inputs[1].default_value = 8000; nt.links.new(v.outputs['Value'], k.inputs[0])
        z = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], z.inputs[0]); z1 = nt.nodes.new('ShaderNodeMath'); z1.operation = 'MULTIPLY_ADD'; z1.inputs[1].default_value = 1 / 400; z1.inputs[2].default_value = .1; nt.links.new(z.outputs[2], z1.inputs[0])
        c = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(k.outputs[0], c.inputs[0]); nt.links.new(z1.outputs[0], c.inputs[1]); e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(c.outputs[0], e.inputs[0])
        a = b.inputs['Alpha']
        if a.is_linked:
            t = nt.nodes.new('ShaderNodeBsdfTransparent'); x = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(a.links[0].from_socket, x.inputs[0]); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], s.inputs['Surface'])
        else: nt.links.new(e.outputs[0], s.inputs['Surface'])
def rendre(f, l, h, n, debruit):
    s = bpy.context.scene; s.cycles.samples = n; s.cycles.use_denoising = debruit; s.render.filepath = f + '.exr'; t = time.time(); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f + '.exr'); im.colorspace_settings.name = 'Non-Color'; a = np.array(im.pixels[:], np.float32).reshape(h, l, 4)[::-1]; np.save(f + '.npy', a.astype(np.float16) if 'lum' in f else a); bpy.data.images.remove(im); os.remove(f + '.exr'); print('%s : %d x %d en %.0f s' % (os.path.basename(f), l, h, time.time() - t), flush=True)

if __name__ == '__main__':
    plan, sortie = sys.argv[1:3]; l = int(sys.argv[3]); az0, az1, el0, el1 = map(float, sys.argv[4:8]); n = int(sys.argv[8]); fils = int(sys.argv[9]); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.use_adaptive_sampling = False; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 2; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 3; s.render.film_transparent = True; s.render.threads_mode = 'FIXED'; s.render.threads = fils; s.view_settings.view_transform = 'Raw'
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'
    dict(loin=scene_loin, milieu=scene_milieu, proche=scene_proche)[plan](); lumiere(); L, H = camera(az0, az1, el0, el1, l); print('scène', plan, len(bpy.data.objects), 'objets, prête en %.0f s' % (time.time() - t0), flush=True)
    rendre(sortie + '_lum', L, H, n, True); en_donnees(); c.max_bounces = 0; rendre(sortie + '_geo', L, H, max(8, n // 3), False)
