"""MAKILA PSP - missions « Kivunda 2012 » : MOTO avec un combattant M23 ASSIS dessus (pilote), un seul modèle animé.
Base : moto_makila_v10.glb (moto 125 cm3 générique) + le soldat M23 allégé comme m23_loin (soldat.glb passé dans
simplifier_glb.mjs 0.3 0.04 : même tenue que m23.mkm : casque, gilet, camo M23, AK porté en bandoulière dans le dos).
  1. le squelette du soldat est mis en position de pilote (bassin sur la selle, pieds sur les repose-pieds, mains sur
     les poignées) : petite IK à 2 os calculée ici (cuisse/tibia, bras/avant-bras), buste penché, tête relevée ;
  2. le pilote posé est figé en maillage (new_from_object), l'AK est replacé en bandoulière dans le dos ;
  3. nouvelle armature à 2 os : « Moto » (racine, au sol sous le centre de la moto) et « Pilote » (enfant, au bassin) ;
  4. 2 actions : « Rouler » (boucle 1 s : roulis léger de la moto, le pilote compense et rebondit un peu) et
     « Chute » (1,5 s : la moto se couche sur le côté droit, le pilote est éjecté et finit allongé au sol).
Repère : origine au sol au centre de la moto, avant vers +Z (glTF), Y en haut.
Usage : python moto_m23.py -- moto_makila_v10.glb soldat_m23_simplifie.glb sortie.glb [couleur_r,g,b]"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigide_psp as R

a = sys.argv[sys.argv.index('--') + 1:]
MOTO, SOLDAT, OUT = a[0], a[1], a[2]
HONDA = 'pilote_honda' in a      # 21/12 : pilote SEUL, assis sur la Honda CB750 du dépôt de dev (moto dessinée à part : honda.mkm)
a = [x for x in a if x != 'pilote_honda']
COUL = tuple(int(x) for x in a[3].split(',')) if len(a) > 3 else (120, 26, 22)   # moto-taxi rouge sombre
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- moto
bpy.ops.import_scene.gltf(filepath=MOTO)
moto = next(o for o in sc.objects if o.type == 'MESH')
moto.name = 'Moto_src'
for m in moto.data.materials:
    if m and m.name.startswith('Carrosserie'):
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in COUL], 1)
# points de la moto (vehicule_v10.py, repère de modélisation avant = +X) -> Blender après import : (y, -x, z)
def mpt(x, y, z): return Vector((y, -x, z))
SELLE = mpt(-0.20, 0, 0.91)
GRIP = {s: mpt(0.44, s * 0.31, 1.08) for s in (-1, 1)}
PEG = {s: mpt(0.05, s * 0.20, 0.36) for s in (-1, 1)}

if HONDA:   # points relevés sur la Honda à l'échelle du jeu (2,10 m), avant = -Y
    SELLE = Vector((0, 0.27, 0.80))
    GRIP = {s: Vector((s * 0.35, -0.27, 1.07)) for s in (-1, 1)}
    PEG = {s: Vector((s * 0.25, 0.06, 0.31)) for s in (-1, 1)}
# ---------------------------------------------------------------- soldat
avant = set(sc.objects)
bpy.ops.import_scene.gltf(filepath=SOLDAT)
nouveaux = [o for o in sc.objects if o not in avant]
arm = next(o for o in nouveaux if o.type == 'ARMATURE')
for o in nouveaux:
    if o.type == 'MESH' and (o.name.startswith(('GiletSimple', 'VesteTorse', 'Icosphere'))):
        bpy.data.objects.remove(o)
O = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH' and o.parent == arm}
arm.animation_data_clear() if arm.animation_data else None
arm.data.pose_position = 'POSE'
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.matrix_basis = Matrix()
bpy.context.view_layer.update()
MW = arm.matrix_world

def tete(n): return MW @ arm.pose.bones[n].head
def queue(n): return MW @ arm.pose.bones[n].tail

# côté gauche du soldat : +X ou -X ? (il regarde vers -Y comme la moto)
GA = 1 if tete('LeftUpperArm').x > 0 else -1
print('gauche du soldat = %sX' % ('+' if GA > 0 else '-'))

def orienter(n, cible_dir):
    """tourne l'os n (dans l'espace monde) pour que sa direction tête->queue suive cible_dir ; garde la tête en place"""
    pb = arm.pose.bones[n]
    bpy.context.view_layer.update()
    Mw = MW @ pb.matrix
    cur = (Mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(cible_dir).normalized())
    R3 = q.to_matrix() @ Mw.to_3x3()
    Mn = Matrix.Translation(Mw.to_translation()) @ R3.to_4x4()
    pb.matrix = MW.inverted() @ Mn
    bpy.context.view_layer.update()

def ik2(h, cible, l1, l2, pole):
    """position du coude / genou pour une chaîne de 2 os de longueurs l1, l2"""
    d = (cible - h); dist = min(d.length, (l1 + l2) * 0.999); u = d.normalized()
    aa = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist); hh = math.sqrt(max(l1 * l1 - aa * aa, 0))
    p = Vector(pole) - u * Vector(pole).dot(u); p.normalize()
    return h + u * aa + p * hh, h + u * dist

def longueur(n1, n2): return (tete(n2) - tete(n1)).length

# 1. bassin sur la selle : on déplace l'armature
dh = SELLE + Vector((0, 0, 0.07)) - tete('Hips')
arm.location += dh; bpy.context.view_layer.update(); MW = arm.matrix_world.copy()
# 2. buste penché vers l'avant (vers -Y) jusqu'à ce que les mains atteignent les poignées
L_BRAS = longueur('LeftUpperArm', 'LeftLowerArm') + longueur('LeftLowerArm', 'LeftHand')
for penche in range(10, 50, 2):
    for n in ('Spine', 'Chest', 'UpperChest'):
        arm.pose.bones[n].matrix_basis = Matrix()
    bpy.context.view_layer.update()
    for n, k in (('Spine', 0.4), ('Chest', 0.35), ('UpperChest', 0.25)):
        d = queue(n) - tete(n)
        rot = Quaternion(Vector((1, 0, 0)), math.radians(penche * k))   # penche vers -Y (l'avant)
        orienter(n, rot @ d)
    poignet = GRIP[GA] + Vector((0, 0.05, 0.01))
    if (poignet - tete('LeftUpperArm')).length < L_BRAS * 0.97:
        break
print('buste penché de %d°' % penche)
# tête relevée (regarde la route)
orienter('Neck', Vector((0, -0.25, 1)))
orienter('Head', Vector((0, -0.12, 1)))
# 3. jambes : genoux vers l'avant et un peu en dehors, pieds sur les repose-pieds
for cote, s in (('Left', GA), ('Right', -GA)):
    h = tete(cote + 'UpperLeg'); l1 = longueur(cote + 'UpperLeg', cote + 'LowerLeg'); l2 = longueur(cote + 'LowerLeg', cote + 'Foot')
    cheville = PEG[s] + Vector((0, 0.04, 0.07))
    genou, cheville = ik2(h, cheville, l1, l2, Vector((s * 0.35, -1.0, 0.6)))
    orienter(cote + 'UpperLeg', genou - h)
    orienter(cote + 'LowerLeg', cheville - tete(cote + 'LowerLeg'))
    orienter(cote + 'Foot', Vector((s * 0.1, -1.0, -0.35)))
# 4. bras : coudes en dehors et vers le bas, poignets aux poignées
for cote, s in (('Left', GA), ('Right', -GA)):
    h = tete(cote + 'UpperArm'); l1 = longueur(cote + 'UpperArm', cote + 'LowerArm'); l2 = longueur(cote + 'LowerArm', cote + 'Hand')
    poignet = GRIP[s] + Vector((0, 0.05, 0.01))
    coude, poignet = ik2(h, poignet, l1, l2, Vector((s * 1.0, 0.2, -0.6)))
    orienter(cote + 'UpperArm', coude - h)
    orienter(cote + 'LowerArm', poignet - tete(cote + 'LowerArm'))
    orienter(cote + 'Hand', Vector((s * 0.15, -1.0, -0.15)))
    for doigt in ('Index', 'Middle', 'Ring', 'Little'):   # doigts refermés sur la poignée
        for ph in ('Proximal', 'Intermediate', 'Distal'):
            n = cote + doigt + ph
            if n in arm.pose.bones:
                d = queue(n) - tete(n); orienter(n, Quaternion(Vector((1, 0, 0)), math.radians(55)) @ d)
for cote, s in (('Left', GA), ('Right', -GA)):
    print(cote, 'poignet', tuple(round(c, 2) for c in tete(cote + 'Hand')), 'poignée', tuple(round(c, 2) for c in GRIP[s]),
          'cheville', tuple(round(c, 2) for c in tete(cote + 'Foot')))

# 5. AK en bandoulière dans le dos (canon vers le haut, en travers)
if 'Fusil' in O:
    fu = O['Fusil']
    dos = tete('UpperChest') + (tete('UpperChest') - tete('Spine')).normalized() * 0.05
    av = (tete('Neck') - tete('Spine')).normalized()
    arriere = Vector((0, 1, 0)) - av * Vector((0, 1, 0)).dot(av); arriere.normalize()
    centre = dos + arriere * 0.19
    axe = (av + Vector((GA * 0.8, 0, 0))).normalized()        # canon (Z local du Fusil) vers le haut, au-dessus de l'épaule gauche
    x = arriere.cross(axe).normalized(); y = axe.cross(x)
    Mf = Matrix((x, y, axe)).transposed().to_4x4(); Mf.translation = centre - axe * 0.15
    fu.parent = None; fu.matrix_world = Mf
    # bretelle : 2 courroies (boîtes fines) poitrine -> épaule
bpy.context.view_layer.update()

# ---------------------------------------------------------------- figer le pilote et assembler
dg = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new(); mats = []; idx_pilote = []
def ajouter(o, groupe):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    me.transform(o.matrix_world)
    remap = []
    for m in me.materials:
        if m not in mats: mats.append(m)
        remap.append(mats.index(m))
    for p in me.polygons: p.material_index = remap[p.material_index] if remap else 0
    n0 = len(bm.verts)
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    if groupe == 'Pilote': idx_pilote.extend(range(n0, len(bm.verts)))
    bpy.data.meshes.remove(me)
for n, o in O.items():
    ajouter(o, 'Pilote')
if not HONDA: ajouter(moto, 'Moto')
# le soldat : faces recto-verso d'origine conservées telles quelles (comme m23.mkm)
bm.verts.index_update(); _ip = set(idx_pilote)
print('triangles', sum(len(f.verts) - 2 for f in bm.faces), 'dont pilote', sum(len(f.verts) - 2 for f in bm.faces if f.verts[0].index in _ip))
me = bpy.data.meshes.new('moto_m23'); bm.to_mesh(me)
for m in mats: me.materials.append(m)
for o in list(sc.objects): bpy.data.objects.remove(o)
for act in list(bpy.data.actions): bpy.data.actions.remove(act)
ob = bpy.data.objects.new('moto_m23', me); sc.collection.objects.link(ob)
H_BASSIN = SELLE + Vector((0, 0, 0.07))
ao = R.armature(('Moto', 'Pilote'), ((0, 0, 0), tuple(H_BASSIN)))
moto_ids = [i for i in range(len(me.vertices)) if i not in set(idx_pilote)]
R.lier(ob, ao, {'Moto': moto_ids, 'Pilote': idx_pilote})

# ---------------------------------------------------------------- animations
for pb in ao.pose.bones: pb.rotation_mode = 'QUATERNION'
def poser(nom, rot_deg_y=0.0, rot_deg_x=0.0, depl=(0, 0, 0)):
    """rotation (axe avant Y = roulis, axe X = tangage) autour de la tête de l'os, + déplacement (repère monde de la moto)"""
    pb = ao.pose.bones[nom]; Mr = pb.bone.matrix_local; h = Mr.to_translation()
    Rw = (Matrix.Rotation(math.radians(rot_deg_y), 4, 'Y') @ Matrix.Rotation(math.radians(rot_deg_x), 4, 'X'))
    Mw = Matrix.Translation(Vector(depl)) @ Matrix.Translation(h) @ Rw @ Matrix.Translation(-h)
    pb.matrix_basis = Mr.inverted() @ Mw @ Mr
def cle(nom, f):
    pb = ao.pose.bones[nom]; pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
def action(nom, cles):
    ao.animation_data_create(); ao.animation_data.action = None
    for f, cl in cles:
        mr, pr, pd, pt = cl[:4]; lift = cl[4] if len(cl) > 4 else 0.0
        poser('Moto', mr, 0, (0, 0, lift)); poser('Pilote', pr, pt, pd); cle('Moto', f); cle('Pilote', f)
    act = ao.animation_data.action; act.name = nom
    for fc in getattr(act, 'fcurves', []):
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    return act
# Rouler : 1 s (images 1-25 à 24 i/s), roulis ±2°, le pilote compense (−1°) et rebondit (amortisseurs) 2 fois par seconde
action('Rouler', [(1, (0, 0, (0, 0, 0), 0)), (7, (2.0, -1.0, (0, 0, 0.012), 0.5)), (13, (0, 0, (0, 0, 0), 0)),
                  (19, (-2.0, 1.0, (0, 0, 0.012), -0.5)), (25, (0, 0, (0, 0, 0), 0))])
# Chute : 1,5 s ; la moto se couche sur sa droite (roulis vers -X... sens choisi pour que le pilote tombe du côté droit),
# le pilote est éjecté : roulis plus fort que la moto, glissé sur le côté et vers l'avant, finit allongé au sol
SENS = -GA     # roulis positif autour de +Y : le haut part vers +X ; la droite du pilote est du côté -GA
# (image, (roulis moto, roulis pilote en plus, glissé du pilote dans le repère de la moto, tangage pilote))
# (la moto couchée repose sur son guidon et son repose-pied : on la relève de ~0,2 m pour ne pas traverser le sol)
action('Chute', [(1, (0, 0, (0, 0, 0), 0, 0)), (6, (6 * SENS, 2 * SENS, (0, -0.04, 0.03), 0, 0)), (12, (30 * SENS, 5 * SENS, (0, -0.18, 0.06), 0, 0.03)),
                 (17, (68 * SENS, 6 * SENS, (0, -0.32, 0.08), 0, 0.13)), (20, (84 * SENS, 6 * SENS, (0, -0.38, 0.08), 0, 0.24)),
                 (23, (78 * SENS, 5 * SENS, (0, -0.40, 0.08), 0, 0.21)), (27, (82 * SENS, 4 * SENS, (0, -0.42, 0.08), 0, 0.23)),
                 (37, (82 * SENS, 4 * SENS, (0, -0.42, 0.08), 0, 0.23))])
R.exporter(OUT)
