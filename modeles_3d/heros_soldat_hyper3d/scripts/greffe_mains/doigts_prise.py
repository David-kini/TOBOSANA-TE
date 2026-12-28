# Refait la pose des doigts (prise) dans les animations de la COPIE. Corps/bras inchangés.
# python doigts_prise.py -- entree.glb sortie.glb
import bpy, sys, math, os
from mathutils import Vector, Quaternion, Matrix
from bpy_extras import anim_utils
a = sys.argv[sys.argv.index('--')+1:]; SRC, OUT = a[0], a[1]
D = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
B = arm.data.bones
FING = ['Index', 'Middle', 'Ring', 'Pinky', 'Thumb']
def chaine(S, f): return [f'{S}Hand{f}{i}' for i in (1, 2, 3)]
# --- axes anatomiques de flexion, dans le repère de repos de chaque os ---
AXE = {}
for S in ('Right', 'Left'):
    hb = B[S + 'Hand']; palm = hb.matrix_local.col[2].xyz.normalized()   # Z de la main = côté paume (vérifié 10/12)
    cible_pouce = (B[S + 'HandIndex1'].head_local + B[S + 'HandMiddle1'].head_local) / 2 + palm * 0.035
    for f in FING:
        for n in chaine(S, f):
            b = B[n]; d = (b.tail_local - b.head_local).normalized()
            if f == 'Thumb': v = cible_pouce - b.head_local
            else: v = palm.copy()
            v = (v - v.dot(d) * d).normalized()
            ax = d.cross(v).normalized()               # rotation +θ autour de ax : le doigt va vers v
            AXE[n] = b.matrix_local.to_3x3().inverted() @ ax   # exprimé dans le repère local de l'os
# --- poses cibles (degrés par phalange) ---
REPOS = {'Thumb': (4, 6, 4), '_': (6, 10, 6)}
PRISES = {
  'fusil_droite': {'Index': (22, 38, 22), 'Middle': (58, 72, 40), 'Ring': (60, 74, 40), 'Pinky': (62, 72, 38), 'Thumb': (22, 30, 25)},
  'garde_gauche': {'Index': (42, 48, 30), 'Middle': (46, 52, 32), 'Ring': (48, 54, 32), 'Pinky': (50, 52, 30), 'Thumb': (18, 22, 18)},
  'naturel':      {'Index': (14, 22, 14), 'Middle': (18, 26, 16), 'Ring': (20, 28, 16), 'Pinky': (22, 28, 16), 'Thumb': (10, 14, 10)},
  'manche':       {'Index': (58, 70, 40), 'Middle': (60, 74, 40), 'Ring': (62, 74, 40), 'Pinky': (64, 72, 38), 'Thumb': (25, 35, 30)},
}
K = {k: float(os.environ.get('K_' + k, '1')) for k in PRISES}
def prise(act, S):
    if act.startswith('human_'): return 'naturel'
    if S == 'Right': return 'manche' if 'machette' in act else 'fusil_droite'
    return 'garde_gauche'
def fc_list(action):
    slot = action.slots[0] if len(action.slots) else None
    cb = anim_utils.action_get_channelbag_for_slot(action, slot) if slot else None
    return cb
# fermeture d'origine (somme des angles) → 0..1, référence = max sur toutes les animations
def ang(q):
    a = q.angle % (2 * math.pi)
    return min(a, 2 * math.pi - a)
def angle(q): return abs(Quaternion(q).to_axis_angle()[1]) if Quaternion(q).magnitude > 0 else 0
def lire(cb, n, f):
    v = [0, 0, 0, 0]
    for i in range(4):
        c = cb.fcurves.find(f'pose.bones["{n}"].rotation_quaternion', index=i)
        v[i] = c.evaluate(f) if c else (1 if i == 0 else 0)
    return Quaternion(v)
def plage(cb):
    fs = set()
    for c in cb.fcurves:
        for k in c.keyframe_points: fs.add(round(k.co[0]))
    return sorted(fs)
ref = {}
acts = list(bpy.data.actions)
for act in acts:
    cb = fc_list(act)
    if not cb or act.name.startswith('human_'): continue   # captures civiles : angles de doigts bruités, hors référence
    for f in plage(cb):
        for S in ('Right', 'Left'):
            for fg in FING:
                s = sum(ang(lire(cb, n, f)) for n in chaine(S, fg))
                ref[(S, fg)] = max(ref.get((S, fg), 0), s)
STAT={}
for act in acts:
    cb=fc_list(act)
    if not cb: continue
    for S in ('Right','Left'):
        v=[sum(ang(lire(cb,n,f)) for n in chaine(S,'Middle')) for f in plage(cb)]
        print('STAT',act.name,S,round(math.degrees(min(v))),round(math.degrees(max(v))))
print('fermeture max', {k: round(math.degrees(v)) for k, v in ref.items()})
for act in acts:
    cb = fc_list(act)
    if not cb: continue
    fr = plage(cb)
    nouv = {}
    for f in fr:
        for S in ('Right', 'Left'):
            P = PRISES[prise(act.name, S)]; kk = K[prise(act.name, S)]
            for fg in FING:
                # fermeture : main droite toujours sur l'arme ; main gauche lâche le garde-main (changement d'arme,
                # machette) quand la flexion d'origine du majeur descend de 145° vers 50°
                if act.name.startswith('human_') or S == 'Right': c = 1.0
                else:
                    sm = sum(ang(lire(cb, n, f)) for n in chaine(S, 'Middle'))
                    c = max(0.0, min(1.0, (sm - D(50)) / D(95)))
                c = min(1, c * kk)
                base = REPOS['Thumb' if fg == 'Thumb' else '_']
                for j, n in enumerate(chaine(S, fg)):
                    th = base[j] + c * (P[fg][j] - base[j])
                    nouv.setdefault(n, []).append((f, Quaternion(AXE[n], D(th))))
    for n, keys in nouv.items():
        path = f'pose.bones["{n}"].rotation_quaternion'
        for i in range(4):
            c = cb.fcurves.find(path, index=i)
            if c: cb.fcurves.remove(c)
        grp = n
        for i in range(4):
            c = cb.fcurves.new(path, index=i, group_name=grp)
            c.keyframe_points.add(len(keys))
            for k, (f, q) in enumerate(keys):
                c.keyframe_points[k].co = (f, q[i]); c.keyframe_points[k].interpolation = 'LINEAR'
            c.update()
    print(act.name, len(fr), 'images, doigts réécrits')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_apply=False, export_yup=True)
print('EXPORT', OUT)
