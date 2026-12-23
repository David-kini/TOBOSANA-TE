#!/usr/bin/env python3
"""MAKILA PSP - animations du combattant M23 à la machette (23/12).
Ajoute au .glb (squelette du soldat v9/v10, machette déjà greffée par greffer_arme.mjs mode « machette ») quatre clips :
  mach_attente  garde, machette tenue devant (clip d'origine debout_machette, raccourci)
  mach_marche   jambes de debout_marche, bras droit de debout_machette
  mach_course   jambes de debout_course, machette levée au-dessus de l'épaule, bras gauche qui balance
  mach_coup     0 à 0,40 s : il arme le bras ; 0,40 à 0,55 s : le coup part ; ensuite il se remet en garde (1,0 s)
Les clips d'origine ne changent pas. Usage : clips_machette.py entree.glb sortie.glb"""
import json, struct, sys
import numpy as np

src, out = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]
J = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:28 + n + struct.unpack_from('<I', b, 20 + n)[0]])
N = J['nodes']; ID = {x.get('name'): i for i, x in enumerate(N)}
PAR = {c: i for i, x in enumerate(N) for c in x.get('children', [])}
IPS = 30

def lire(k):
    a = J['accessors'][k]; v = J['bufferViews'][a['bufferView']]
    c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1', 5122: '<i2', 5120: 'i1'}[a['componentType']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride') or c * np.dtype(t).itemsize
    r = np.stack([np.frombuffer(BIN, t, c, o + i * s) for i in range(a['count'])]).astype(np.float64)
    if a.get('normalized'): r /= {5123: 65535, 5121: 255, 5122: 32767, 5120: 127}[a['componentType']]
    return r

# ---------------- quaternions (x, y, z, w) et matrices
def norme(v): return v / np.linalg.norm(v)
def q2m(q):
    x, y, z, w = norme(np.asarray(q, float))
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def m2q(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]]) / 3
    v = np.linalg.eigh(k)[1][:, 3]; return v
def rot(axe, deg):
    a = np.radians(deg) / 2; s = np.sin(a); e = {'x': 0, 'y': 1, 'z': 2}[axe]; q = [0, 0, 0, np.cos(a)]; q[e] = s; return q2m(q)
def aligner(a, b):   # plus petite rotation qui amène a sur b
    a, b = norme(a), norme(b); return q2m(np.append(np.cross(a, b), 1 + a @ b))

# ---------------- lecture des clips : pose = {noeud: [t, R]} (échelles toutes à 1 dans ce squelette)
def pistes(nom):
    A = next(a for a in J['animations'] if a['name'] == nom); return {(c['target']['node'], c['target']['path']): (lire(A['samplers'][c['sampler']]['input'])[:, 0], lire(A['samplers'][c['sampler']]['output'])) for c in A['channels']}
def duree(P): return max(t[-1] for t, _ in P.values())
def pose(P, t):
    r = {}
    for i, x in enumerate(N):
        T, Q = np.array(x.get('translation', [0, 0, 0]), float), np.array(x.get('rotation', [0, 0, 0, 1]), float)
        for ch in ('translation', 'rotation'):
            if (i, ch) in P:
                ts, vs = P[i, ch]; k = min(max(np.searchsorted(ts, t, 'right') - 1, 0), len(ts) - 1); m = min(k + 1, len(ts) - 1)
                f = 0 if m == k else min(max((t - ts[k]) / (ts[m] - ts[k]), 0), 1); u, w = vs[k], vs[m]
                if ch == 'rotation' and u @ w < 0: w = -w
                v = u * (1 - f) + w * f
                if ch == 'translation': T = v
                else: Q = v
        r[i] = [T, q2m(Q)]
    return r
def monde(p, i):   # position et orientation d'un os dans le repère du personnage (y en haut, avant +z, sa droite vers -x)
    T, R = p[i]
    while i in PAR:
        i = PAR[i]; T = p[i][0] + p[i][1] @ T; R = p[i][1] @ R
    return T, R
def orienter(p, i, R): p[i][1] = monde(p, PAR[i])[1].T @ R if i in PAR else R

EP, BR, AV, MA, ARME = (ID[x] for x in ('RightShoulder', 'RightUpperArm', 'RightLowerArm', 'RightHand', 'Arme'))
G = [ID[x] for x in ('LeftShoulder', 'LeftUpperArm', 'LeftLowerArm', 'LeftHand')]
DOIGTS = [i for i, x in enumerate(N) if any(d in x.get('name', '') for d in ('Index', 'Middle', 'Ring', 'Little', 'Thumb'))]
GARDE = pistes('debout_machette'); ref = pose(GARDE, 0)
Tm, Rm = monde(ref, MA); Ta, Ra = monde(ref, ARME); ACC = (Rm.T @ (Ta - Tm), Rm.T @ Ra)   # la machette dans la main
fus = N[ID['Fusil']]; pts = np.concatenate([lire(q['attributes']['POSITION']) for q in J['meshes'][fus['mesh']]['primitives']])
Tf, Rf = monde(ref, ID['Fusil']); pts = pts @ Rf.T + Tf; bout = pts[np.argmax(((pts - Tm) ** 2).sum(1))]
LAME = Rm.T @ norme(bout - Tm)   # direction de la lame, dans la main

def base(d, nrm): d = norme(d); x = norme(nrm - d * (nrm @ d)); return np.stack([d, x, np.cross(d, x)], 1)
def membre(e, h):   # directions et orientations de référence d'un bras (garde)
    a, c, m = (monde(ref, k) for k in e); u, f = c[0] - a[0], m[0] - c[0]; nn = np.cross(f, u)   # axe de flexion, vers -x
    return u, f, nn, a[1], c[1], c[1].T @ m[1]
RD, RG = membre((BR, AV, MA), 1), membre(G[1:], 0)
def bras(p, e, r, epaule, coude, cote, lame=None, tors=np.eye(3)):
    """epaule, coude : degrés de flexion (0 = bras le long du corps, 90 = à l'horizontale devant, 180 = vers le haut) ;
    cote : degrés vers l'extérieur (droite : négatif = vers -x) ; lame : angle absolu de la lame dans le même plan."""
    P = tors @ rot('z', cote); d = lambda a: P @ np.array([0, -np.cos(np.radians(a)), np.sin(np.radians(a))])
    u, f = d(epaule), d(epaule + coude); nn = P @ np.array([-1.0, 0, 0]); u0, f0, n0, Ru, Rf_, rel = r
    n0 = n0 if n0[0] < 0 else -n0
    orienter(p, e[0], base(u, nn) @ base(u0, n0).T @ Ru); orienter(p, e[1], base(f, nn) @ base(f0, n0).T @ Rf_)
    R = base(f, nn) @ base(f0, n0).T @ Rf_ @ rel
    if lame is not None: R = aligner(R @ LAME, d(lame)) @ R
    orienter(p, e[2], R)
def finir(p):
    T, R = monde(p, MA); pa = PAR[ARME]; Tp, Rp = monde(p, pa); p[ARME] = [Rp.T @ (T + R @ ACC[0] - Tp), Rp.T @ R @ ACC[1]]
def mains(p):
    for i in DOIGTS: p[i] = [ref[i][0].copy(), ref[i][1].copy()]
def buste(p, Q, tete=0.7):   # penche ou tourne le haut du corps ; la tête continue de regarder devant
    Rt = monde(p, ID['Head'])[1]
    for os_, k in (('Spine', 0.4), ('Chest', 0.7), ('UpperChest', 1.0)):
        i = ID[os_]; q = m2q(Q); q = q if q[3] >= 0 else -q; part = 0.4 if os_ == 'Spine' else 0.3
        orienter(p, i, q2m(np.append(q[:3] * part, 1 - part + q[3] * part)) @ monde(p, i)[1])
    i = ID['Head']; q = m2q(monde(p, i)[1].T @ Rt); q = q if q[3] >= 0 else -q
    p[i][1] = p[i][1] @ q2m(np.append(q[:3] * tete, 1 - tete + q[3] * tete))
def cles(t, K):   # interpolation douce entre des clés (temps, valeurs...)
    T = [k[0] for k in K]; k = min(max(np.searchsorted(T, t, 'right') - 1, 0), len(K) - 2); f = min(max((t - T[k]) / (T[k + 1] - T[k]), 0), 1); f = f * f * (3 - 2 * f)
    return np.array(K[k][1:], float) * (1 - f) + np.array(K[k + 1][1:], float) * f

PIED = lambda p: monde(p, ID['LeftFoot'])[0][2] - monde(p, ID['RightFoot'])[0][2]
def f_attente(t):
    p = pose(GARDE, t); finir(p); return p
def f_marche(t, P=pistes('debout_marche')):
    p = pose(P, t); mains(p); s = PIED(p)
    bras(p, (BR, AV, MA), RD, 12 + 14 * s, 62, -14, 95 + 10 * s); bras(p, G[1:], RG, 5 - 40 * s, 25, 10); finir(p); return p
def f_course(t, P=pistes('debout_course')):
    p = pose(P, t); mains(p); s = PIED(p)   # s : écart des pieds en mètres (le bras gauche part à l'opposé du pied gauche)
    bras(p, (BR, AV, MA), RD, 118 + 9 * s, 78 - 6 * s, -26, 172 + 10 * s); bras(p, G[1:], RG, 8 - 45 * s, 75, 14); finir(p); return p
#          t     épaule coude côté lame | buste : penché, tourné
COUP = [(0.00,   60,    85,  -20, 150,   4,   0),
        (0.30,  138,    88,  -30, 215,  -8, -24),
        (0.40,  142,    90,  -30, 222, -10, -26),
        (0.53,   62,    18,   -2,  72,  20,  24),
        (0.66,   34,    22,   12,  40,  24,  30),
        (1.00,   60,    85,  -20, 150,   4,   0)]
def f_coup(t):
    e, c, k, l, pen, tour = cles(t, COUP); p = pose(GARDE, 0); Q = rot('y', tour) @ rot('x', pen); buste(p, Q)
    p[ID['Hips']][0] = p[ID['Hips']][0].copy()
    bras(p, (BR, AV, MA), RD, e, c, k, l, rot('y', tour * 0.8)); bras(p, G[1:], RG, 20 + tour * -0.6, 60, 16); finir(p); return p

def ajouter(a, typ, minmax=False):
    a = np.asarray(a, '<f4')
    while len(BIN) % 4: BIN.append(0)
    J['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': a.nbytes}); BIN.extend(a.tobytes())
    J['accessors'].append({'bufferView': len(J['bufferViews']) - 1, 'componentType': 5126, 'count': len(a), 'type': typ, **({'min': [float(a.min())], 'max': [float(a.max())]} if minmax else {})})
    return len(J['accessors']) - 1
def clip(nom, f, d):
    ts = np.arange(0, round(d * IPS) + 1) / IPS; ts[-1] = d; po = [f(t) for t in ts]; ti = ajouter(ts, 'SCALAR', True); A = {'name': nom, 'channels': [], 'samplers': []}
    for i in po[0]:
        if N[i].get('name') in ('Fusil', 'BoucheCanon') or 'mesh' in N[i] or i not in anim: continue
        Q = [m2q(p[i][1]) for p in po]
        for k in range(1, len(Q)):
            if Q[k] @ Q[k - 1] < 0: Q[k] = -Q[k]
        for ch, v, ty in (('translation', [p[i][0] for p in po], 'VEC3'), ('rotation', Q, 'VEC4')):
            A['samplers'].append({'input': ti, 'output': ajouter(v, ty), 'interpolation': 'LINEAR'}); A['channels'].append({'sampler': len(A['samplers']) - 1, 'target': {'node': i, 'path': ch}})
    J['animations'].append(A); print('clip', nom, round(d, 2), 's')
anim = {i for i, _ in GARDE}
clip('mach_attente', f_attente, 1.0); clip('mach_marche', f_marche, duree(pistes('debout_marche'))); clip('mach_course', f_course, duree(pistes('debout_course'))); clip('mach_coup', f_coup, 1.0)
while len(BIN) % 4: BIN.append(0)
J['buffers'][0]['byteLength'] = len(BIN); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(BIN)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(BIN), b'BIN\0') + BIN)
