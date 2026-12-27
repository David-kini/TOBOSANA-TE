"""MAKILA PSP - Patrick v13 : personnage principal refait à neuf (22/12/2026). Les versions précédentes restent à côté.
Corps : Human ZBuilder (humain_rig.blend, mêmes 54 os et mêmes animations que les soldats du jeu), morphes d'un homme mince de 20 ans.
Tout le reste est construit ici : visage retouché, cheveux courts, chemise écrue à manches roulées, gilet de toile brune, foulard en pagne,
sacoche, jean, bottines. Chemise et gilet forment UNE SEULE surface (marche d'épaisseur, pas deux couches) : rien ne peut traverser.
La texture est peinte en 3D : chaque pixel retrouve son point sur le modèle détaillé (couleur, plis, ombre), donc pas de couture visible.
Usage : python patrick_v13.py -- sortie.glb [psp|complet]
TENUE=soldat (27/12/2026) : le même Patrick, engagé dans les FARDC (scène du futur, mission 19) : treillis camouflé, gilet pare-balles vert
avec porte-chargeurs et drapeau de la RDC dans le dos, casque, bottes noires. Le visage, le corps et les mains ne changent pas.
Entrées : RIG (humain_rig.blend), SOLDAT (soldat_complet_v9.glb : squelette, animations, fusil), PEAU (h-afro.jpg)"""
import bpy, bmesh, sys, os, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; MODE = a[1] if len(a) > 1 else 'psp'
E_ = os.environ.get; F3 = '/mnt/project-files/modeles_3d/'
RIG = E_('RIG', F3 + 'human_zbuilder_v1/rig/humain_rig.blend'); SOLDAT = E_('SOLDAT', F3 + 'soldats_variantes/modeles_v9/soldat_complet_v9.glb')
PEAU = E_('PEAU', F3 + 'human_zbuilder_v1/TEXTURES/h-afro.jpg'); TRAV = E_('TRAVAIL', '/tmp/p/w')
PSP = MODE == 'psp'
BUDGET = dict(Tete=1800, Mains=1150, Haut=1800, Pantalon=1050) if PSP else dict(Tete=9000, Mains=7000, Haut=11000, Pantalon=6000)
for k in ('Mains', 'Haut'):   # version plus fine des mains et des manches pour la vue 1re personne
    if E_(k.upper()): BUDGET[k] = int(E_(k.upper()))
TT = 256 if PSP else 2048
SOLDAT_FARDC = E_('TENUE') == 'soldat'
rng = np.random.default_rng(1992); t0 = time.time()
def dire(*x): print('[%.0fs]' % (time.time() - t0), *x, flush=True)

# ------------------------------------------------------------ 1. corps
bpy.ops.wm.open_mainfile(filepath=RIG)
b = bpy.data.objects['Humain']; me = b.data; K = me.shape_keys.key_blocks
B0 = np.array([k.co[:] for k in K[0].data])
MORPH = {'Male': .70, 'Afro': 1, 'Skinny': .20, 'Joy': .12, 'Head-InWide': .45, 'Head-InType': .3, 'Mouth_Big': .55, 'Mouth_Type': .2, 'Eyes-Big': .25, 'Ears-Small': .3}
CO = B0.copy()
for n, v in MORPH.items(): CO += (np.array([k.co[:] for k in K[n].data]) - B0) * v
FA = [tuple(p.vertices) for p in me.polygons]
uvl = me.uv_layers[0].data; UVF = [[tuple(uvl[l].uv) for l in p.loop_indices] for p in me.polygons]
GN = [g.name for g in b.vertex_groups]; NV = len(CO); WG = np.zeros((NV, len(GN)))
for v in me.vertices:
    for g in v.groups: WG[v.index, g.group] = g.weight
WG /= np.maximum(WG.sum(1, keepdims=True), 1e-9)
ED = np.array([e.vertices[:] for e in me.edges])
gi = {n: i for i, n in enumerate(GN)}
def ws(*n): return WG[:, [gi[x] for x in n if x in gi]].sum(1)
DOIGTS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')
arm_noms = [n for n in GN if any(x in n for x in ('UpperArm', 'LowerArm', 'Hand') + DOIGTS)]
estbras = ws(*arm_noms) > .5; esttete = ws('Head', 'Neck') > .5
J = {x.name: np.array(next(o for o in bpy.data.objects if o.type == 'ARMATURE').matrix_world @ x.head_local) for x in next(o for o in bpy.data.objects if o.type == 'ARMATURE').data.bones}

for n_, v_ in MORPH.items(): dire('  morphe', n_, 'haut du crâne', ((B0 + (np.array([k.co[:] for k in K[n_].data]) - B0) * v_)[:, 2].max() - B0[:, 2].max()).round(4))
# visage : nez moins long et plus large, lèvres pleines (l'original a un nez très pointu de profil)
H = CO[ws('Head') > .5]; zt = H[:, 2].max()
nez = H[np.abs(H[:, 0]) < .012]; nez = nez[(nez[:, 2] > zt - .17) & (nez[:, 2] < zt - .09)]; NZ = nez[np.argmin(nez[:, 1])]
dire('nez', NZ.round(3), 'haut du crâne', zt.round(3))
d = CO - NZ
g = np.exp(-(d[:, 0] / .017) ** 2 - (d[:, 2] / .017) ** 2) * (d[:, 1] < .03) * np.clip((.032 - d[:, 1]) / .02, 0, 1)
CO[:, 1] += .0085 * g; CO[:, 0] += np.sign(d[:, 0]) * np.minimum(np.abs(d[:, 0]), .017) * .28 * np.exp(-((d[:, 2] + .004) / .010) ** 2) * (np.abs(d[:, 0]) < .03) * (d[:, 1] < .03)
gl = np.exp(-(d[:, 0] / .022) ** 2 - ((d[:, 2] + .036) / .011) ** 2) * (d[:, 1] < .035); CO[:, 1] -= .0025 * gl

def normales(P, F):
    N = np.zeros_like(P); 
    F3_ = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
    n = np.cross(P[F3_[:, 1]] - P[F3_[:, 0]], P[F3_[:, 2]] - P[F3_[:, 0]])
    for k in range(3): np.add.at(N, F3_[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def liss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def bvh(P, F): return BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in f) for f in F])
def bruit(P, ech, graine=0):   # bruit doux par sinusoïdes
    r = np.random.default_rng(graine); s = np.zeros(len(P))
    for k in range(6): s += np.sin(P @ (r.normal(size=3) * ech) + r.uniform(0, 6.28))
    return s / 6 ** .5 / 1.0
T_CORPS = bvh(CO, FA); NB = normales(CO, FA)

class Piece:
    """maillage : P sommets, F faces, L étiquette par sommet (matière), W poids"""
    def __init__(s, P, F, L, W): s.P, s.F, s.L, s.W = np.asarray(P, float), [tuple(int(i) for i in f) for f in F], np.asarray(L), W
def joindre(*Q):
    P, F, L, W, n = [], [], [], [], 0
    for q in Q: P.append(q.P); F += [tuple(i + n for i in f) for f in q.F]; L.append(q.L); W.append(q.W); n += len(q.P)
    return Piece(np.concatenate(P), F, np.concatenate(L), np.concatenate(W))
def extraire(masque):
    F = [f for f in FA if all(masque[i] for i in f)]
    # plus grand îlot seulement
    par = {}
    def r(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for f in F:
        for i in f[1:]: par[r(i)] = r(f[0])
    taille = {}
    for f in F: taille[r(f[0])] = taille.get(r(f[0]), 0) + 1
    F = [f for f in F if taille[r(f[0])] > 60]
    ids = np.array(sorted({i for f in F for i in f})); inv = {int(k): j for j, k in enumerate(ids)}
    return ids, [tuple(inv[i] for i in f) for f in F]
def aretes(F):
    c = {}
    for f in F:
        for i in range(len(f)): e = (min(f[i], f[i - 1]), max(f[i], f[i - 1])); c[e] = c.get(e, 0) + 1
    return np.array(list(c)), np.array([e for e, n in c.items() if n == 1])
def lisser(P, E, n, f=.5, fixe=None, poids=None):
    P = P.copy(); deg = np.zeros(len(P)); np.add.at(deg, E[:, 0], 1); np.add.at(deg, E[:, 1], 1); deg = np.maximum(deg, 1)
    for _ in range(n):
        S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]])
        k = (S / deg.reshape(-1, *[1] * (P.ndim - 1)) - P) * f
        if poids is not None: k *= poids[:, None]
        if fixe is not None: k[fixe] = 0
        P += k
    return P
def boucles(Eb):
    v = {}
    for x, y in Eb: v.setdefault(int(x), []).append(int(y)); v.setdefault(int(y), []).append(int(x))
    out = []; vus = set()
    for s0 in v:
        if s0 in vus: continue
        L = [s0]; vus.add(s0); c = s0
        while True:
            s = [y for y in v[c] if y not in vus]
            if not s: break
            c = s[0]; vus.add(c); L.append(c)
        out.append(L)
    return out
def repousser(P, mini):
    for i, p in enumerate(P):
        q, n, _, dd = T_CORPS.find_nearest(Vector(p))
        s = (Vector(p) - q).dot(n); m = mini[i] if hasattr(mini, '__len__') else mini
        if s < m: P[i] += np.array(n) * (m - s)
    return P
def poids_de(P, Wsrc=None, Psrc=None):   # poids du corps au point le plus proche (barycentrique grossier : 4 sommets)
    from scipy.spatial import cKDTree
    kd = cKDTree(CO if Psrc is None else Psrc); dd, ii = kd.query(P, k=4); w = 1 / np.maximum(dd, 1e-5); w /= w.sum(1, keepdims=True)
    return ((WG if Wsrc is None else Wsrc)[ii] * w[..., None]).sum(1)
def os_(**k):
    w = np.zeros(len(GN))
    for n, v in k.items(): w[gi[n]] = v
    return w

# position le long du bras (0 épaule, 1 poignet) et distance à l'axe
AP = np.full(NV, -1.)
for c in ('Left', 'Right'):
    A, C_, M = J[c + 'UpperArm'], J[c + 'LowerArm'], J[c + 'Hand']; L1 = np.linalg.norm(C_ - A); L2 = np.linalg.norm(M - C_)
    m = estbras & (np.sign(CO[:, 0]) == np.sign(A[0])); u1 = (CO - A) @ (C_ - A) / L1; u2 = (CO - C_) @ (M - C_) / L2
    AP[m] = np.where(u1 < L1, u1, L1 + u2)[m] / (L1 + L2)
x, y, z = CO.T

# ------------------------------------------------------------ 2. chemise + gilet (une seule surface)
ZH, ZC = .865, J['Neck'][2]
FIN = .70   # manche roulée sous le coude
m = (~estbras | ((AP < FIN) & (AP > -1))) & (z > ZH) & (ws('Neck', 'Head') < .5)
ids, F = extraire(m); P = CO[ids].copy(); E, Eb = aretes(F); W = WG[ids].copy(); bras = np.clip(ws(*arm_noms)[ids], 0, 1)
bord = np.unique(Eb)
for _ in range(25): P[bord] = lisser(P, Eb, 1)[bord]
jb = [gi[n] for n in GN if 'Leg' in n]; W[:, gi['Hips']] += W[:, jb].sum(1) * .55; W[:, jb] *= .45   # l'ourlet suit surtout le bassin
q = bord[P[bord][:, 2] < 1]; P[q, 2] = ZH
P = lisser(P, E, 90, fixe=bord); P = repousser(P, .003)
apx = AP[ids]; X, Y, Z = P.T; N = normales(P, F)
# gilet : torse sans les bras, ouvert devant
ep = np.interp(Z, [1.10, 1.26, 1.42], [.30, .150, .146])
ouv = np.interp(Z, [.86, 1.05, 1.28, 1.36, 1.46], [.050, .040, .044, .060, .085])
gil = (np.abs(X) < ep) & (bras < .40) & ~((np.abs(X) < ouv) & (N[:, 1] < .1)) & (Z < 1.475)
GI = lisser(gil.astype(float)[:, None], E, 5)[:, 0]; gil = GI > .5
ample = .010 + .010 * liss((1.25 - Z) / .3) * (bras < .5) + .008 * liss(bras)
plis = bruit(P * [1, 1, 2.2], 26, 3) * .0022 + bruit(P, 60, 4) * .0008
off = ample + plis + gil * .011
P = P + N * off[:, None]; P = repousser(P, .005)
ferm = np.abs(X) < .004   # patte de boutonnage peinte plus bas
L = np.where(gil, 1, 0)   # 0 chemise, 1 gilet
W = lisser(W, E, 12); 
def rebord(P, F, L, W, boucle, passes, lab=None):
    """prolonge un bord ouvert par des anneaux ; passes = fonction(points) successives"""
    P = list(P); L = list(L); W = list(W); F = list(F); cur = boucle
    fs = {}
    for f in F:
        for i in range(len(f)): fs[(f[i - 1], f[i])] = 1
    sens = (cur[0], cur[1]) in fs
    for fn in passes:
        Q = fn(np.array([P[i] for i in cur])); n0 = len(P); P += [q for q in Q]; L += [L[i] if lab is None else lab for i in cur]; W += [W[i] for i in cur]
        n = len(cur); neuf = list(range(n0, n0 + n))
        for k in range(n):
            k2 = (k + 1) % n; q = (cur[k], cur[k2], neuf[k2], neuf[k])
            F.append(q[::-1] if sens else q)
        cur = neuf
    return np.array(P), F, np.array(L), np.array(W)
REV = []
for bc in boucles(Eb):
    c = P[bc].mean(0)
    if c[2] < 1.0:      # le bas tombe droit : contour convexe autour du bassin (pas de creux entre les fesses ni devant)
        an = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]); ra = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]); ab, rb = an[bc], ra[bc]; gr = np.linspace(-np.pi, np.pi, 73)[:-1]
        sup = np.array([(rb * np.cos(ab - g_)).max() for g_ in gr]); hu = np.array([(sup / np.maximum(np.cos(gr - g_), 1e-3))[np.cos(gr - g_) > .3].min() for g_ in gr])
        cib = np.interp(an, np.r_[gr, np.pi], np.r_[hu, hu[0]]); f_ = liss((.985 - P[:, 2]) / .09) * (bras < .3); k = 1 + f_ * np.maximum(cib / np.maximum(ra, 1e-3) - 1, 0); P[:, 0] = c[0] + (P[:, 0] - c[0]) * k; P[:, 1] = c[1] + (P[:, 1] - c[1]) * k
        CBAS = c.copy()   # l'ourlet est une bande à part (voir plus bas), jamais allégée : bord net
    elif abs(c[0]) < .1:   # encolure : rentre dans le cou (le foulard la recouvre)
        P, F, L, W = rebord(P, F, L, W, bc, [lambda Q: c + (Q - c) * [.93, .93, 1] + [0, 0, .012], lambda Q: c + (Q - c) * [.84, .84, 1] + [0, 0, .016], lambda Q: c + (Q - c) * [.80, .80, 1] - [0, 0, .035]])
    else:               # manche : revers roulé
        s = 'Left' if c[0] > 0 else 'Right'; ax = J[s + 'Hand'] - J[s + 'LowerArm']; ax /= np.linalg.norm(ax)
        def rev(k, t): return lambda Q: (lambda r: c + ax * t + r * k)((Q - c) - ((Q - c) @ ax)[:, None] * ax)
        Q0 = P[bc].copy(); P, F, L, W = rebord(P, F, L, W, bc, [rev(.90, .002), rev(.66, -.012), rev(.64, -.05)]); REV.append((Q0, c, ax, rev, s))
HAUT = Piece(P, F, L, W); HAUT.G = np.concatenate([GI, L[len(GI):].astype(float)])
for Q0, c, ax, rev, s in REV:   # revers roulé : bande fermée autour de la manche
    prof = [(.95, -.052), (1.15, -.050), (1.24, -.040), (1.26, -.012), (1.18, .001), (.98, -.001)]; n = len(Q0); Q = np.concatenate([rev(k, t)(Q0) for k, t in prof])
    FF = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % 6) * n + (k + 1) % n, ((i + 1) % 6) * n + k) for i in range(6) for k in range(n)]
    f = FF[2 * n]; nn = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]])
    if nn @ (Q[f[0]] - c) < 0: FF = [f[::-1] for f in FF]
    G = HAUT.G; HAUT = joindre(HAUT, Piece(Q, FF, [2] * len(Q), np.tile(os_(**{s + 'LowerArm': 1}), (len(Q), 1)))); HAUT.G = np.concatenate([G, np.zeros(len(Q))])
b = HAUT.P[:, 2] < ZH; HAUT.P[b, 2] = ZH; HAUT_NU = HAUT   # rien ne dépasse sous l'ourlet
# ourlet : bande fermée tout autour du bassin, posée sur le bas du tissu
NO = 24 if PSP else 72; q = np.abs(HAUT.P[:, 2] - .878) < .014; an = np.arctan2(HAUT.P[q, 1] - CBAS[1], HAUT.P[q, 0] - CBAS[0]); ra = np.hypot(HAUT.P[q, 0] - CBAS[0], HAUT.P[q, 1] - CBAS[1]); T = 2 * np.pi * np.arange(NO) / NO
RO = np.array([ra[np.abs((an - t + np.pi) % (2 * np.pi) - np.pi) < np.pi / NO * 1.2].max() for t in T]) / math.cos(np.pi / NO)
prof = [(-.012, .886), (.002, .892), (.005, .866), (.004, .842), (-.008, .840), (-.022, .905)]
Q = np.concatenate([np.column_stack([CBAS[0] + np.cos(T) * (RO + d), CBAS[1] + np.sin(T) * (RO + d), np.full(NO, h)]) for d, h in prof])
FF = [(i * NO + k, i * NO + (k + 1) % NO, ((i + 1) % 6) * NO + (k + 1) % NO, ((i + 1) % 6) * NO + k) for i in range(6) for k in range(NO)]
f = FF[2 * NO]; nn = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]])
if nn @ (Q[f[0]] - CBAS) < 0: FF = [f[::-1] for f in FF]
q = HAUT.P[:, 2] < .90; pr = np.nonzero(q)[0][__import__('scipy.spatial', fromlist=['x']).cKDTree(HAUT.P[q]).query(Q)[1]]
OURLET = Piece(Q, FF, HAUT.L[pr], HAUT.W[pr]); G = np.concatenate([HAUT.G, HAUT.G[pr]]); HAUT = joindre(HAUT_NU, OURLET); HAUT.G = G
dire('haut', len(HAUT.P), 'sommets')

# ------------------------------------------------------------ 3. jean
m = ~estbras & (z < 1.0) & (z > .135)
ids, F = extraire(m); P = CO[ids].copy(); E, Eb = aretes(F); W = WG[ids].copy(); bord = np.unique(Eb)
for _ in range(25): P[bord] = lisser(P, Eb, 1)[bord]
P = lisser(P, E, 60, fixe=bord); P = repousser(P, .003); X, Y, Z = P.T; N = normales(P, F)
jambe = liss((.80 - Z) / .15)
amp = np.interp(Z, [.15, .25, .45, .55, .75, .9, 1.0], [.030, .026, .020, .017, .014, .009, .003])
pl = (np.sin(Z * 95 + 2.2 * np.sin(np.arctan2(Y - .02, np.abs(X) - .15) * 2 + np.sign(X))) * .0035 * np.exp(-((Z - .20) / .07) ** 2) + np.sin(Z * 120 + 3 * Y * 20 + np.sign(X)) * .0018 * np.exp(-((Z - .49) / .05) ** 2) + bruit(P * [1, 1, .6], 30, 7) * .0018 * jambe)
P = P + N * (amp + pl)[:, None]
# jambe droite : le tissu ne suit pas le mollet, il tombe autour de l'axe de la jambe
for sg, s in ((1, 'Left'), (-1, 'Right')):
    q = (np.sign(X) == sg) & (Z < .82); pts = np.array([J[s + 'UpperLeg'], J[s + 'LowerLeg'], J[s + 'Foot'], J[s + 'Foot'] * [1, 1, -1]])
    axx, axy = np.interp(Z[q], pts[::-1, 2], pts[::-1, 0]), np.interp(Z[q], pts[::-1, 2], pts[::-1, 1]) + .008; vx, vy = P[q, 0] - axx, P[q, 1] - axy; ra = np.hypot(vx, vy); cib = np.interp(Z[q], [.13, .30, .48, .62, .74, .82], [.081, .074, .074, .080, .086, .088]); f_ = liss((.82 - Z[q]) / .14)
    k = 1 + f_ * (np.maximum(ra * .25 + cib * .75, cib) / ra - 1); P[q, 0] = axx + vx * k; P[q, 1] = axy + vy * k
P = P + N * (pl * .8)[:, None]
# les deux jambes gardent un écart au milieu
q = (Z < .80) & (np.abs(P[:, 0]) < .006); P[q, 0] = np.sign(X[q]) * .006
W = lisser(W, E, 10); L = np.full(len(P), 3)
for bc in boucles(Eb):
    c = P[bc].mean(0)
    if c[2] < .5:
        P, F, L, W = rebord(P, F, L, W, bc, [lambda Q: c + (Q - c) * [1.03, 1.03, 1] - [0, 0, .012], lambda Q: c + (Q - c) * [1.06, 1.06, 1] - [0, 0, .03], lambda Q: c + (Q - c) * [.93, .93, 1] - [0, 0, .028], lambda Q: c + (Q - c) * [.80, .80, 1] + [0, 0, .06]])
JEAN = Piece(P, F, L, W); dire('jean', len(P))

# ------------------------------------------------------------ 4. bottines (anneaux horizontaux empilés : semelle, bout arrondi, tige)
BOT = {}
def bottine(s):
    sg = 1 if s == 'Left' else -1; A, O = J[s + 'Foot'], J[s + 'Toes']; ax = (O - A) * [1, 1, 0]; ax /= np.linalg.norm(ax); la = np.array([-ax[1], ax[0], 0])
    pied = CO[(z < .07) & (np.sign(x) == sg)]; u = pied @ ax; v = pied @ la; u0, u1 = u.min() - .012, u.max() + .016; vc = (v.min() + v.max()) / 2; vl = (v.max() - v.min()) / 2 + .006
    NA = 16 if PSP else 40; Q = []; lab = []; dedans = 1 if sg * la[0] < 0 else -1
    def anneau(z_, u0_, u1_, lar, etroit=.80, lb=4):
        dv = (axe(z_) @ la - vc) * liss((z_ - .05) / .07)
        cu, ru = (u0_ + u1_) / 2, (u1_ - u0_) / 2
        for k in range(NA):
            t = 2 * math.pi * k / NA; c, n = math.cos(t), math.sin(t); e = .72   # superellipse
            uu = cu + ru * math.copysign(abs(c) ** e, c); r = (uu - u0_) / (u1_ - u0_)
            w = lar * np.interp(r, [0, .25, .45, .72, 1], [etroit, etroit + .02, .86, 1.0, .92]); vv = vc + dv + w * math.copysign(abs(n) ** e, n) + dedans * .006 * (r - .5)
            Q.append(ax * uu + la * vv + [0, 0, z_]); lab.append(lb)
    def axe(z_): return A + (J[s + 'LowerLeg'] - A) * max(0, z_ - A[2]) / (J[s + 'LowerLeg'][2] - A[2])
    BOT[s] = (ax, la, vc, axe); Lg = u1 - u0; za = A[2]; cu_ = A @ ax
    anneau(-.002, u0 + .004, u1 - .012, vl * .95, lb=5); anneau(.022, u0, u1, vl * 1.06, lb=5); anneau(.0235, u0 + .003, u1 - .004, vl * 1.0, lb=4)
    anneau(.045, u0 + .002, u1 - .006, vl * 1.0); anneau(.064, u0 + .004, u1 - .022, vl * .95); anneau(.080, u0 + .007, u1 - .068, vl * .86)
    anneau(.100, u0 + .010, u1 - .118, vl * .76); 
    for z_, rr, lr in ((.125, .056, .050), (.160, .052, .046), (.185, .054, .048), (.185, .046, .040), (.15, .040, .036)): cu_ = axe(z_) @ ax; anneau(z_, cu_ - rr, cu_ + rr, lr, .95)
    n = len(Q) // NA; FF = [(r * NA + k, r * NA + (k + 1) % NA, (r + 1) * NA + (k + 1) % NA, (r + 1) * NA + k) for r in range(n - 1) for k in range(NA)] + [tuple(range(NA))[::-1]]
    Q = np.array(Q); vol = sum(np.dot(Q[f[0]], np.cross(Q[f[1]], Q[f[2]])) for f in FF[:NA]); c0 = Q[:NA * 3].mean(0)
    f = FF[NA * 3]; nn = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]])
    if nn @ (Q[f[0]] - c0) < 0: FF = [f[::-1] for f in FF]
    tt = liss((Q @ ax - (O @ ax - .02)) / .05) * (Q[:, 2] < .09); h = liss((Q[:, 2] - (za + .015)) / .06)
    Wb = np.zeros((len(Q), len(GN))); Wb[:, gi[s + 'Toes']] = tt * .9; Wb[:, gi[s + 'LowerLeg']] = h * (1 - tt * .9); Wb[:, gi[s + 'Foot']] = 1 - Wb.sum(1)
    return Piece(Q, FF, lab, Wb)
BOTTES = joindre(bottine('Left'), bottine('Right'))

# ------------------------------------------------------------ 5. foulard (pagne), sacoche
T_HAUT = bvh(HAUT.P, HAUT.F)
def tube(cx, rayons, NA, lab, W, ferme=False, aplat=None, haut=None):
    cx = np.asarray(cx, float); n = len(cx); Q = []
    for i in range(n):
        t = cx[(i + 1) % n if ferme else min(i + 1, n - 1)] - cx[i - 1 if ferme or i else 0]; t /= np.linalg.norm(t); h_ = np.array([0, 0, 1.]) if haut is None else haut[i]
        l = np.cross(t, h_); l /= np.linalg.norm(l); h2 = np.cross(l, t); r = rayons[i]; r = r if hasattr(r, '__len__') else (r, r)
        for k in range(NA): an = 2 * math.pi * k / NA; Q.append(cx[i] + l * math.cos(an) * r[0] + h2 * math.sin(an) * r[1])
    FF = [(i * NA + k, ((i + 1) % n) * NA + k, ((i + 1) % n) * NA + (k + 1) % NA, i * NA + (k + 1) % NA) for i in range(n if ferme else n - 1) for k in range(NA)]
    if not ferme: FF += [tuple(range(NA)), tuple((n - 1) * NA + k for k in range(NA))[::-1]]
    Q = np.array(Q); f = FF[0]; nn = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]])
    if nn @ (Q[f[0]] - cx[0]) < 0: FF = [f[::-1] for f in FF]
    return Piece(Q, FF, [lab] * len(Q), np.tile(W, (len(Q), 1)) if np.ndim(W) == 1 else np.repeat(W, NA, 0))
NC = 18 if PSP else 48; cx = []; ry = []
cou = CO[(np.abs(z - (ZC + .035)) < .02) & (ws('Neck') > .3) & (np.abs(x) < .09)]; cc = np.array([0, (cou[:, 1].min() + cou[:, 1].max()) / 2, 0]); T_COU = T_CORPS
for k in range(NC):
    t = 2 * math.pi * k / NC; dd = np.array([math.sin(t), -math.cos(t), 0]); av = max(0, math.cos(t))   # t=0 devant
    zf = ZC + .022 - .056 * av ** 1.3 + .014 * max(0, -math.cos(t))
    # rayon : assez large pour couvrir le cou ET le haut de la chemise à cette hauteur
    h_ = T_CORPS.ray_cast(Vector(cc + dd * .3 + [0, 0, zf]), Vector(-dd), .3); r = (.3 - h_[3]) if h_[0] is not None else .07
    cx.append(cc + dd * (min(r, .115) + .010) + [0, 0, zf]); ry.append((.019 + .003 * math.sin(3 * t + 1), .024 + .004 * math.sin(2 * t)))
cx = np.array(cx); 
for _ in range(2): cx = (np.roll(cx, 1, 0) + 2 * cx + np.roll(cx, -1, 0)) / 4
wf = np.array([os_(UpperChest=.75, Neck=.25)] * NC)
FOUL = [tube(cx, ry, 6 if PSP else 14, 6, wf, True)]
p0 = cx[0] + [0, -.016, -.006]; wc = os_(UpperChest=1)
FOUL.append(tube([p0 + [-.022, .002, .004], p0 + [0, -.006, 0], p0 + [.022, .002, -.004]], [(.012, .014), (.017, .021), (.011, .013)], 6 if PSP else 14, 6, wc))
def devant(px, pz, e):   # point posé sur la chemise
    h_ = T_HAUT.ray_cast(Vector((px, -.6, pz)), Vector((0, 1, 0)), 1.0); return np.array([px, (h_[0].y if h_[0] is not None else -.12) - e, pz])
for sx, lg in ((-1, .13), (1, .095)):
    pts = [p0 + [sx * .006, .004, -.010]] + [devant(sx * (.012 + .030 * k), p0[2] - .02 - lg * k, .010) for k in (.35, .7, 1.0)]
    FOUL.append(tube(pts, [(.010, .007), (.020, .006), (.026, .005), (.020, .004)], 6 if PSP else 10, 6, wc, haut=[np.array([0, -1., 0])] * 4))
# sacoche : sangle de l'épaule droite à la hanche gauche, sac derrière la hanche gauche
SAC_C = np.array([.212, .055, .845]); p1 = np.array([-.105, .05, 1.47]); ct = np.array([.02, .035, 1.16])
def sangle():
    dirv = SAC_C + [0, 0, .09] - p1; dirv[1] = 0; dirv /= np.linalg.norm(dirv); nrm = np.array([0, 1., 0]); C0 = (p1 + SAC_C + [0, 0, .09]) / 2; C0[1] = .03; NS = 26 if PSP else 80; R = []; Nn = []
    for k in range(NS):
        t = 2 * math.pi * k / NS; dd = dirv * math.cos(t) + nrm * math.sin(t); h_ = T_HAUT.ray_cast(Vector(C0 + dd * .6), Vector(-dd), .6)
        r = (.6 - h_[3]) if h_[0] is not None else None; R.append(r)
    ok = [r for r in R if r]; R = np.array([r if r else np.mean(ok) for r in R])
    R = np.maximum(R, (np.roll(R, 1) + np.roll(R, -1)) / 2)
    Q = np.array([C0 + (dirv * math.cos(2 * math.pi * k / NS) + nrm * math.sin(2 * math.pi * k / NS)) * (R[k] + .006) for k in range(NS)])
    lat = np.cross(dirv, nrm); D = Q - C0; D /= np.linalg.norm(D, axis=1, keepdims=True); l = .019
    Q4 = np.concatenate([Q - lat * l - D * .009, Q - lat * l + D * .003, Q + lat * l + D * .003, Q + lat * l - D * .009]); FF = [(j * NS + k, j * NS + (k + 1) % NS, (j + 1) * NS + (k + 1) % NS, (j + 1) * NS + k) for j in range(4) for k in range(NS)]
    FF = [tuple(i % (4 * NS) for i in f) for f in FF]; f = FF[NS]; nn = np.cross(Q4[f[1]] - Q4[f[0]], Q4[f[2]] - Q4[f[0]])
    if nn @ D[0] < 0: FF = [f[::-1] for f in FF]
    return Piece(Q4, FF, [7] * len(Q4), poids_de(np.tile(Q, (4, 1)), HAUT.W, HAUT.P))
def sac():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); 
    for v in bm.verts: v.co = Vector((v.co.x * .062, v.co.y * .215, v.co.z * .185))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.014, segments=1 if PSP else 3, affect='EDGES')
    rab = bmesh.ops.create_cube(bm, size=1)['verts']   # rabat
    for v in rab: v.co = Vector((v.co.x * .074, v.co.y * .222, v.co.z * .100 + .045))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update()
    Q = np.array([v.co[:] for v in bm.verts]); FF = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    ra = math.radians(-14); R = np.array([[math.cos(ra), -math.sin(ra), 0], [math.sin(ra), math.cos(ra), 0], [0, 0, 1]])
    return Piece(Q @ R.T + SAC_C, FF, [8] * (len(Q) - 8) + [9] * 8, np.tile(os_(Hips=1), (len(Q), 1)))
ACC = joindre(*FOUL, sangle(), sac()); dire('accessoires')

# ------------------------------------------------------------ 6. tête (cheveux = la peau du crâne gonflée, pas de deuxième couche) et avant-bras + mains
m = ws('Neck', 'Head') > .12; m |= (z > ZC - .03) & (np.abs(x) < .10) & ~estbras
ids, F = extraire(m & (z > ZC - .045)); P = CO[ids].copy(); Eh, _ = aretes(F); N = normales(P, F)
d = P - NZ; ze = NZ[2] + .036; hv = P[P[:, 2] > ze]; yf, yb = hv[:, 1].min(), hv[:, 1].max(); tt = (P[:, 1] - yf) / (yb - yf); ax_ = np.abs(P[:, 0])
# ligne des cheveux : haut du front -> tempe -> devant l'oreille -> nuque
lig = np.interp(tt, [0, .10, .22, .36, .44, .50, .62, .75, 1.0], [ze + .062, ze + .060, ze + .052, ze + .030, ze + .004, ze + .012, ze + .016, ze - .030, ze - .052])
CH = liss((P[:, 2] - lig) / .009 + .5); oreille = (ax_ > .066) & (P[:, 2] < ze + .022) & (tt > .36) & (tt < .70); CH[oreille] = 0
CH = lisser(CH[:, None], Eh, 2)[:, 0]
P = P + N * ((.0085 + .004 * liss((P[:, 2] - ze - .05) / .05)) * CH + bruit(P, 330, 5) * .0009 * CH)[:, None]
TETE = Piece(P, F, np.where(CH > .5, 11, 10), WG[ids]); TETE.src = ids; TETE.CH = CH
def casque():   # casque couvert de tissu : posé sur les cheveux, bas sur la nuque, dégagé devant les yeux
    T_TETE = bvh(TETE.P, TETE.F); NA = 18 if PSP else 48; NE = 6 if PSP else 16; c0 = np.array([0, (yf + yb) / 2, ze + .012]); Q = []
    for i in range(NE + 1):
        for k in range(NA):
            t = 2 * math.pi * k / NA; av = -math.cos(t)   # -1 : devant (y négatif)
            zr = np.interp(-av, [-1, -.35, .15, .55, 1], [ze - .040, ze - .034, ze - .006, ze + .030, ze + .040]); e0 = math.atan2(zr - c0[2], .11); e = e0 + (math.pi / 2 - e0) * (i / NE) ** .9
            dd = np.array([math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e)]); h_ = T_TETE.ray_cast(Vector(c0 + dd * .3), Vector(-dd), .3); r = (.3 - h_[3]) if h_[0] is not None else .10
            Q.append((r, dd))
    R = np.array([q[0] for q in Q]).reshape(NE + 1, NA); D = np.array([q[1] for q in Q]).reshape(NE + 1, NA, 3); R = np.maximum(R, np.interp(np.arange(NE + 1), [0, 2], [.098, .092])[:, None])
    for _ in range(3): R = np.maximum(R, (np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 2)
    P0 = c0 + D * (R + .017)[..., None]; bas = c0 + D[0] * (R[0] + .024)[:, None] - [0, 0, .010]; ded = c0 + D[0] * (R[0] + .002)[:, None] - [0, 0, .004]
    Q = np.concatenate([ded, bas, P0.reshape(-1, 3)]); n = len(Q) // NA; FF = [(i * NA + k, i * NA + (k + 1) % NA, (i + 1) * NA + (k + 1) % NA, (i + 1) * NA + k) for i in range(n - 1) for k in range(NA)]
    f = FF[3 * NA]; nn = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]])
    if nn @ (Q[f[0]] - c0) < 0: FF = [f[::-1] for f in FF]
    return Piece(Q, FF, [13] * len(Q), np.tile(os_(Head=1), (len(Q), 1)))
def poches():   # porte-chargeurs du gilet : trois boîtes posées sur le ventre
    L = []
    for px in (-.082, 0, .082):
        c = devant(px, 1.115, .012); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * .070, v.co.y * .036, v.co.z * .125))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update(); a_ = -px * 2.6; R = np.array([[math.cos(a_), math.sin(a_) * -1, 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]]).T
        Q = np.array([v.co[:] for v in bm.verts]) @ R + c; L.append(Piece(Q, [tuple(v.index for v in f.verts) for f in bm.faces], [14] * 8, poids_de(Q, HAUT_NU.W, HAUT_NU.P))); bm.free()
    return L
if SOLDAT_FARDC: ACC = joindre(*FOUL[:1], casque(), *poches())
m = estbras & (AP > FIN - .17)
ids, F = extraire(m); MAINS = Piece(CO[ids], F, np.full(len(ids), 12), WG[ids]); MAINS.src = ids; dire('tête', len(TETE.P), 'mains', len(MAINS.P))

# ------------------------------------------------------------ 7. objets Blender, allègement
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOLDAT); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'
for o in list(sc.objects):
    if o.type == 'MESH' and o.name != 'Fusil': bpy.data.objects.remove(o)
fus = sc.objects['Fusil']
def objet(nom, q):
    me = bpy.data.meshes.new(nom); me.from_pydata(q.P.tolist(), [], q.F); me.update(); o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return o
def alleger(o, cible, garder=None):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n <= cible: return o
    m = o.modifiers.new('a', 'DECIMATE'); m.ratio = cible / n; m.use_collapse_triangulate = True; m.use_symmetry = False
    if garder is not None:
        g = o.vertex_groups.new(name='g')
        for i, w in enumerate(garder): g.add([i], float(w), 'REPLACE')
        m.vertex_group = 'g'; m.vertex_group_factor = 1.2; m.invert_vertex_group = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); neuf = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.remove(m); o.data = neuf; o.vertex_groups.clear(); return o
visage = np.exp(-(((TETE.P - NZ - [0, .02, -.0]) / [.05, .05, .055]) ** 2).sum(1)) * .9 + .08
def zone_bras(q, base=.15):   # plus de triangles aux coudes, genoux, épaules
    r = np.full(len(q.P), base)
    for n in ('LeftLowerArm', 'RightLowerArm', 'LeftUpperArm', 'RightUpperArm', 'LeftLowerLeg', 'RightLowerLeg', 'LeftUpperLeg', 'RightUpperLeg'): r = np.maximum(r, .55 * np.exp(-(np.linalg.norm(q.P - J[n], axis=1) / .07) ** 2))
    if q is HAUT_NU: r[q.P[:, 2] < .872] = .7
    if q is JEAN: r[(q.P[:, 2] < .15) & (q.P[:, 2] > .09)] = .8
    return r
OBJ = [('Tete', TETE, visage), ('Mains', MAINS, None), ('Haut', HAUT, zone_bras(HAUT_NU)), ('Pantalon', JEAN, zone_bras(JEAN)), ('Bottines', BOTTES, None), ('Accessoires', ACC, None)]
res = {}
for nom, q, g in OBJ:
    o = objet(nom, HAUT_NU if nom == 'Haut' else q)
    if nom in BUDGET: alleger(o, BUDGET[nom], g)
    if nom == 'Haut':   # ajoute la bande de l'ourlet telle quelle
        n = len(o.data.vertices); V = [v.co[:] for v in o.data.vertices] + OURLET.P.tolist(); F = [tuple(p.vertices) for p in o.data.polygons] + [tuple(i + n for i in f) for f in OURLET.F]
        me = bpy.data.meshes.new('Haut'); me.from_pydata(V, [], F); me.update(); me.polygons.foreach_set('use_smooth', [True] * len(F)); o.data = me
    LP = np.array([v.co[:] for v in o.data.vertices])
    # poids : repris du modèle détaillé, 4 os au plus
    w = poids_de(LP, q.W, q.P); idx = np.argsort(-w, 1)[:, 4:]; np.put_along_axis(w, idx, 0, 1); w[w < .02] = 0; w /= w.sum(1, keepdims=True)
    vg = [o.vertex_groups.new(name=n) for n in GN]
    for i, j in zip(*np.nonzero(w)): vg[j].add([int(i)], float(w[i, j]), 'REPLACE')
    Nq = normales(q.P, q.F); NL = np.array([v.normal[:] for v in o.data.vertices]); kd_ = __import__('scipy.spatial', fromlist=['x']).cKDTree(q.P); dd, ii = kd_.query(LP, k=16); ww = np.exp(-(dd / .008) ** 2) * np.clip((Nq[ii] * NL[:, None]).sum(-1), 0, 1) ** 2 + 1e-9
    nn = (Nq[ii] * ww[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); bad = (nn * NL).sum(1) < .3; nn[bad] = NL[bad]; o['nn'] = nn.astype(float).ravel().tolist(); o.data.normals_split_custom_set_from_vertices(nn.tolist())
    res[nom] = o; dire(nom, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangles')

# ------------------------------------------------------------ 8. dépliage : une planche « tenue », une planche « peau »
def axe_main(f):   # dessus / paume
    c = f.calc_center_median(); s_ = 'Left' if c.x > 0 else 'Right'; h_ = J[s_ + 'Hand']; dm = J[s_ + 'MiddleProximal'] - h_; dl = J[s_ + 'IndexProximal'] - J[s_ + 'LittleProximal']; n = np.cross(dm, dl); n /= np.linalg.norm(n); return f.normal.dot(Vector(n))
axes = {'Haut': lambda f: f.normal.y - .05, 'Pantalon': lambda f: f.normal.y - .05, 'Mains': axe_main}
def deplier(objs, zone=(0, 0, 1, 1), marge=.006):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:   # coutures : devant / derrière (dessus / paume pour les mains), rebords et changements francs de direction
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.normal_update(); axe_ = axes.get(o.name)
        def cle(f):
            if axe_ is None: return 0
            v = axe_(f); return 1 if v > 0 else 0
        c = {f: cle(f) for f in bm.faces}
        for _ in range(4):   # petits îlots absorbés par leurs voisins
            n = {}
            for f in bm.faces: v = [c[g_] for e in f.edges for g_ in e.link_faces if g_ is not f]; n[f] = (c[f] if v.count(c[f]) * 2 >= len(v) else 1 - c[f]) if v else c[f]
            c = n
        for e in bm.edges: e.seam = len(e.link_faces) != 2 or c[e.link_faces[0]] != c[e.link_faces[1]] or e.calc_face_angle(0) > math.radians(88 if axe_ else 60)
        bm.to_mesh(o.data); bm.free()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=marge); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=marge, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    u = np.concatenate([np.array([d.uv[:] for d in o.data.uv_layers[0].data]) for o in objs]); mn, mx = u.min(0), u.max(0)
    x0, y0, x1, y1 = zone
    for o in objs:
        for d in o.data.uv_layers[0].data: d.uv = (x0 + (d.uv[0] - mn[0]) / (mx[0] - mn[0]) * (x1 - x0), y0 + (d.uv[1] - mn[1]) / (mx[1] - mn[1]) * (y1 - y0))
deplier([res['Haut'], res['Pantalon'], res['Bottines'], res['Accessoires']], (.006, .006, .994, .994))
# mains : colonne de droite de la planche peau ; tête : dépliage cylindrique qui donne plus de place au visage
XT = .70; deplier([res['Mains']], (XT + .02, .01, .99, .99), .01)
o = res['Tete']; uu = (o.data.uv_layers.new(name='UVMap') if not o.data.uv_layers else o.data.uv_layers[0]).data; ctete = np.array([0, (yf + yb) / 2 - .005, 0]); V = np.array([v.co[:] for v in o.data.vertices]); zb, zh = V[:, 2].min(), V[:, 2].max()
def uv_tete(p, cote=0):
    th = math.atan2(p[0] - ctete[0], -(p[1] - ctete[1]))
    if cote and abs(th) > 2.2 and th * cote < 0: th += 2 * math.pi * cote
    u = .5 + .5 * np.interp(abs(th), [0, .9, 1.5, math.pi, 4.5], [0, .64, .80, 1.0, 1.12]) * (1 if th > 0 else -1)
    return (.03 + .94 * u) * XT, np.interp(p[2], [zb, NZ[2] - .075, NZ[2] + .06, zh], [.01, .20, .80, .99])
for p in o.data.polygons:
    th = [math.atan2(V[i][0], -(V[i][1] - ctete[1])) for i in p.vertices]; c = 0
    if max(th) - min(th) > math.pi: c = 1 if sum(t > 0 for t in th) >= 2 else -1
    for li, i in zip(p.loop_indices, p.vertices): uu[li].uv = uv_tete(V[i], c)

# ------------------------------------------------------------ 9. peinture : chaque pixel -> point 3D du modèle détaillé
from PIL import Image, ImageFilter
from scipy import ndimage
PE = np.asarray(Image.open(PEAU).convert('RGB').resize((4096, 4096), Image.LANCZOS), np.uint8)
SS = 2 if not PSP else 4; R_ = TT * SS
def rasteriser(objs):
    """rend pos (R,R,3), nor, obj (indice) pour chaque pixel couvert"""
    pos = np.zeros((R_, R_, 3), np.float32); nor = np.zeros_like(pos); qui = np.full((R_, R_), -1, np.int8)
    for oi, o in enumerate(objs):
        me = o.data; uv = me.uv_layers[0].data; me.calc_loop_triangles()
        for t in me.loop_triangles:
            U = np.array([uv[l].uv[:] for l in t.loops]) * R_; q = np.array([me.vertices[i].co[:] for i in t.vertices]); n = np.array([me.vertices[i].normal[:] for i in t.vertices])
            x0, y0 = np.floor(U.min(0) - 1).astype(int).clip(0); x1, y1 = np.ceil(U.max(0) + 1).astype(int).clip(0, R_)
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); D = (U[1, 1] - U[2, 1]) * (U[0, 0] - U[2, 0]) + (U[2, 0] - U[1, 0]) * (U[0, 1] - U[2, 1])
            if abs(D) < 1e-9: continue
            l0 = ((U[1, 1] - U[2, 1]) * (gx - U[2, 0]) + (U[2, 0] - U[1, 0]) * (gy - U[2, 1])) / D; l1 = ((U[2, 1] - U[0, 1]) * (gx - U[2, 0]) + (U[0, 0] - U[2, 0]) * (gy - U[2, 1])) / D; l2 = 1 - l0 - l1
            k = (l0 > -1e-4) & (l1 > -1e-4) & (l2 > -1e-4); la = np.stack([l0, l1, l2], -1)[k]
            pos[y0:y1, x0:x1][k] = la @ q; nor[y0:y1, x0:x1][k] = la @ n; qui[y0:y1, x0:x1][k] = oi
    return pos, nor, qui
QP = dict((n, q) for n, q, _ in OBJ)
def tout(noms): 
    P, F, n = [], [], 0
    for k in noms: P.append(QP[k].P); F += [tuple(i + n for i in f) for f in QP[k].F]; n += len(QP[k].P)
    return bvh(np.concatenate(P), F)
SCENE = tout([n for n, _, _ in OBJ]); dirs = rng.normal(size=(400, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
def occlusion(p, n, nb=20, portee=.16):
    s = 0; k = 0
    for dd in dirs:
        c = dd @ n
        if c < .08: continue
        h_ = SCENE.ray_cast(Vector(p + n * .004), Vector(dd), portee); s += 0 if h_[0] is None else (1 - h_[3] / portee); k += 1
        if k >= nb: break
    return 1 - s / k
from scipy.spatial import cKDTree
def srgb(*c): return np.array(c, float) / 255
def motif_pagne(p, u, v):   # pagne : fond rouge brique, ronds jaunes et bleu nuit
    c = np.tile(srgb(158, 44, 30), (len(u), 1)); s = .044; gu, gv = u / s, v / s; du = (gu + .5 * (np.floor(gv) % 2)) % 1 - .5; dv = gv % 1 - .5; r = np.hypot(du, dv)
    c[r < .40] = srgb(226, 160, 44); c[r < .27] = srgb(24, 34, 66); c[r < .11] = srgb(232, 214, 170); return c
def camo_fardc(p):   # treillis « feuilles » : kaki, vert, brun, noir
    c = np.tile(srgb(134, 126, 88), (len(p), 1)); b = [bruit(p * [1, 1, .8], e, g) for e, g in ((26, 31), (30, 47), (38, 59))]; d_ = bruit(p, 120, 61) * .14
    c[b[0] + d_ > -.10] = srgb(82, 96, 54); c[b[1] + d_ > .52] = srgb(92, 68, 46); c[b[2] + d_ > .95] = srgb(40, 40, 32); return c
def drapeau_rdc(c, u, v):   # bleu ciel, bande rouge bordée de jaune en diagonale, étoile ; u, v de 0 à 1
    dg = (v - u * .92 - .04) / 1.36 ; b = np.tile(srgb(10, 122, 224), (len(u), 1)); b[np.abs(dg) < .135] = srgb(238, 206, 40); b[np.abs(dg) < .092] = srgb(196, 30, 36)
    x_, y_ = (u - .20) * 1.4, v - .74; r = np.hypot(x_, y_); t = np.arctan2(x_, y_) % (2 * np.pi / 5); t = np.abs(t - np.pi / 5); b[r < .19 * .42 / np.maximum(np.cos(t) * .42 + np.sin(t) * 0 + (np.pi / 5 - t) * 0, .42) * (.42 + .58 * (t / (np.pi / 5)) ** 1.0)] = srgb(238, 206, 40)
    return b * (.90 + .10 * c.mean(1, keepdims=True) / max(c.mean(), 1e-3))
def peindre(objs, noms):
    pos, nor, qui = rasteriser(objs); ys, xs = np.nonzero(qui >= 0); img = np.zeros((R_, R_, 3)); dire('pixels', len(ys))
    # occlusion calculée sur une grille 4 fois plus grossière (suffit : elle est douce)
    for oi, nom in enumerate(noms):
        k = qui[ys, xs] == oi; yy, xx = ys[k], xs[k]; p = pos[yy, xx].astype(float); n = nor[yy, xx].astype(float); n /= np.linalg.norm(n, axis=1, keepdims=True); q = QP[nom]
        simple = nom in ('Bottines', 'Accessoires'); Nq = normales(q.P, q.F); kd = cKDTree(q.P); dd, ii = kd.query(p, k=14); w = 1 / np.maximum(dd, 1e-4) ** 2 * np.clip((Nq[ii] * n[:, None]).sum(-1), 1e-3, 1) ** 4; o3 = np.argsort(-w, 1)[:, :3]; ii = np.take_along_axis(ii, o3, 1); w = np.take_along_axis(w, o3, 1); w /= w.sum(1, keepdims=True); pr = ii[:, 0]
        nh = (Nq[ii] * w[..., None]).sum(1); ph = (q.P[ii] * w[..., None]).sum(1); ph, nh = (p, n) if simple else (ph, nh); lab = q.L[pr].copy()
        if nom == 'Haut': gf = (q.G[ii] * w).sum(1); lab[lab < 2] = (gf[lab < 2] > .5).astype(int)
        gx = cKDTree(p[::1]); sel = np.arange(0, len(p), max(1, len(p) // (9000 if PSP else 26000))); ao = np.array([occlusion(ph[i], nh[i] / max(np.linalg.norm(nh[i]), 1e-6)) for i in sel]); da, ia = cKDTree(p[sel]).query(p, k=4); wa = 1 / np.maximum(da, 1e-4); ao = (ao[ia] * wa).sum(1) / wa.sum(1)
        if nom == 'Pantalon': ao = np.where(ph[:, 2] < .30, np.maximum(ao, .80), ao)
        if nom == 'Haut': ao = np.where(lab == 2, np.maximum(ao, .72), np.where(ph[:, 2] < .93, np.maximum(ao, .8), ao))
        if nom == 'Accessoires': ao = np.maximum(ao, .55)
        X, Y, Z = ph.T; c = np.ones((len(p), 3)); b1 = bruit(ph, 40, 11); b2 = bruit(ph, 140, 12); b3 = rng.normal(size=len(p))
        if nom in ('Tete', 'Mains'):
            # couleur de la peau d'origine, via les UV d'origine du sommet le plus proche
            U = UVS[q.src[ii]]; ref = U[:, :1]; bon = (np.abs(U - ref).max(-1) < .03)[..., None]; ww = w[..., None] * bon; U = (U * ww).sum(1) / ww.sum(1)
            px = (U[:, 0] % 1) * 4095; py = (1 - U[:, 1] % 1) * 4095; c = np.stack([ndimage.map_coordinates(PE[..., j], [py, px], order=1).astype(float) for j in range(3)], 1) / 255
            lum = c.mean(1, keepdims=True); c = c * srgb(200, 184, 176) * 1.0
            if nom == 'Tete':
                d = ph - NZ; ax_ = np.abs(d[:, 0]); ze = .036
                oeil = (np.abs(ax_ - .031) < .017) & (np.abs(d[:, 2] - ze) < .009) & (d[:, 1] < .05); lu = lum[:, 0]
                froid = oeil & (c[:, 2] > c[:, 0] * .80)   # iris clair d'origine -> brun foncé ; blanc de l'œil gardé un peu cassé
                iris = oeil & (np.hypot(ax_ - .0315, d[:, 2] - ze) < .0062); blanc = oeil & ~iris & (lu > .50) & (np.abs(d[:, 2] - ze) < .0055) & (np.abs(ax_ - .031) < .0135); c[blanc] = c[blanc] * .4 + srgb(214, 204, 192) * .6 * (lu[blanc, None] / .6).clip(.6, 1.1)
                c[iris] = srgb(38, 22, 14)
                # sourcils, barbe légère de 20 ans (moustache fine, menton, bord de mâchoire), lèvres
                so = np.exp(-((d[:, 2] - (ze + .0185 - .004 * ((ax_ - .034) / .018) ** 2)) / .0038) ** 2) * liss((ax_ - .010) / .006) * liss((.056 - ax_) / .008) * (d[:, 1] < .06); c = c * (1 - .62 * so[:, None])
                mo = np.exp(-((d[:, 2] + .0225 + ax_ * .22) / .0042) ** 2) * liss((.031 - ax_) / .008) * (d[:, 1] < .035)
                me_ = liss((-.052 - d[:, 2]) / .010) * liss((d[:, 2] + .092) / .015) * liss((.030 - ax_) / .012) * (d[:, 1] < .05)
                ma = liss((-.030 - d[:, 2] + (d[:, 1] - .05) * .55) / .014) * liss((d[:, 2] + .088 - (d[:, 1]) * .25) / .012) * liss((ax_ - .034) / .015) * liss((.105 - d[:, 1]) / .012) * .55
                bb = np.clip(np.maximum(np.maximum(mo * .85, me_ * .72), ma), 0, 1) * (1 + .22 * b3).clip(.3, 1.4); c = c * (1 - np.clip(bb, 0, .92)[:, None] * .74)
                lev = np.exp(-(ax_ / .024) ** 4 - ((d[:, 2] + .0385) / .0095) ** 2) * (d[:, 1] < .035); c = c * (1 - .30 * lev[:, None]) + srgb(150, 84, 74) * .30 * lev[:, None]
                chv = (q.CH[ii] * w).sum(1); chv = liss((chv - .30 + .10 * b3) / .35); grain = (.80 + .30 * bruit(ph, 520, 21) + .10 * b3).clip(.4, 1.5)[:, None]; c = c * (1 - chv[:, None]) + srgb(27, 22, 19) * grain * chv[:, None]
            if SOLDAT_FARDC and nom == 'Mains':   # gants de combat vert sombre, coutures et renfort des jointures
                sd = np.where(X > 0, 1, 0); dm = np.where(sd, np.linalg.norm(ph - J['LeftHand'], axis=1), np.linalg.norm(ph - J['RightHand'], axis=1)); u_ = np.where(sd, (ph - J['LeftHand']) @ (J['LeftHand'] - J['LeftLowerArm']), (ph - J['RightHand']) @ (J['RightHand'] - J['RightLowerArm'])) / np.linalg.norm(J['LeftHand'] - J['LeftLowerArm'])
                gant = u_ > -.035; c[gant] = srgb(74, 78, 58) * (1 + .10 * b2[gant] + .05 * b3[gant])[:, None]; c[np.abs(u_ + .028) < .007] = srgb(38, 38, 32); ja = min(np.linalg.norm(J['LeftMiddleProximal'] - J['LeftHand']), .11); c[gant & (np.abs(u_ - ja) < .012)] *= .62
            c = np.clip(c, 0, 1); ombre = .50 + .50 * ao ** 1.1
        else:
            for l, base in ((0, srgb(212, 199, 168)), (1, srgb(104, 72, 44)), (2, srgb(222, 211, 184)), (3, srgb(52, 62, 84)), (4, srgb(66, 43, 30)), (5, srgb(30, 26, 24)), (7, srgb(70, 50, 32)), (8, srgb(116, 104, 72)), (9, srgb(102, 91, 62))): c[lab == l] = base
            if SOLDAT_FARDC:
                tis = np.isin(lab, (0, 2, 3, 13)); c[tis] = camo_fardc(ph[tis])
                for l, base in ((1, srgb(86, 92, 58)), (4, srgb(38, 34, 31)), (5, srgb(24, 22, 21)), (14, srgb(78, 83, 52))): c[lab == l] = base
            c *= (1 + .035 * b1 + .03 * b2 + .025 * b3)[:, None]
            if nom == 'Haut':
                av = nh[:, 1] < 0; g = lab == 1; s = lab == 0
                bt = av & s & (np.abs(X) < .012); c[bt & (np.abs(np.abs(X) - .011) < .0018)] *= .74   # patte et boutons de la chemise
                zz = (Z - .93) % .085 - .0425; c[av & s & (np.hypot(X, zz) < .0062)] = srgb(96, 78, 56)
                # col de chemise suggéré, épaule surpiquée
                # gilet : bords surpiqués, quatre poches plaquées, empiècement du dos
                c[g & (np.abs(gf - .93) < .035)] *= 1.22; c[g & (gf < .66)] *= .80
                for (cx_, cz_, lx, lz) in ((.108, 1.225, .040, .044), (.112, .985, .050, .058)):
                    ix, iz = np.abs(np.abs(X) - cx_), Z - cz_; ded = g & av & (ix < lx) & (np.abs(iz) < lz); bd = np.maximum(ix - lx, np.abs(iz) - lz)
                    c[g & av & (bd > 0) & (bd < .006)] *= .66; c[ded] *= 1.08; c[ded & (np.abs(bd + .005) < .0018)] *= 1.25; rab = ded & (iz > lz - .026); c[rab] *= .90; c[ded & (np.abs(iz - lz + .027) < .0028)] *= .62; c[ded & (np.hypot(ix, iz - lz + .018) < .005)] = srgb(168, 140, 84)
                c[g & ~av & (np.abs(Z - 1.33) < .0026)] *= .68; c[g & ~av & (np.abs(X) < .0022) & (Z < 1.33)] *= .72
                rv = lab == 2; c[rv] *= .97
                if SOLDAT_FARDC:   # drapeau de la RDC au milieu du dos et petit écusson sur la poitrine
                    dr = g & ~av & (np.abs(X) < .092) & (np.abs(Z - 1.245) < .062); c[dr] = drapeau_rdc(c[dr], (.092 - X[dr]) / .184, (Z[dr] - 1.183) / .124)
                    ec = g & av & (np.abs(X - .105) < .030) & (np.abs(Z - 1.335) < .020); c[ec] = drapeau_rdc(c[ec], (X[ec] - .075) / .060, (Z[ec] - 1.315) / .040)
                    sg = g & ~dr & ~ec & (np.abs((Z - 1.02) % .052 - .026) < .0032) & (Z < 1.18); c[sg] *= .72   # sangles d'attache
                sal = liss((1.02 - Z) / .16) * .16 + .06 * (b1 > .8); c = c * (1 - sal[:, None]) + srgb(134, 84, 52) * sal[:, None]
            if nom == 'Pantalon':
                us = np.exp(-(((np.abs(X) - .135) / .055) ** 2 + ((Z - .60) / .14) ** 2)) * (nh[:, 1] < 0) + .8 * np.exp(-(((np.abs(X) - .15) / .05) ** 2 + ((Z - .48) / .06) ** 2)) * (nh[:, 1] < 0); c *= (1 + .42 * us)[:, None]
                ext = np.abs(nh[:, 1]) < .16; c[ext & (np.abs(X) > .12)] *= .80
                c[(np.abs(X) < .0035) & (nh[:, 1] < 0) & (Z > .84)] *= .6
                for sgn in (1, -1):   # poches arrière
                    ix, iz = np.abs(X - sgn * .080), np.abs(Z - .845); bd = np.maximum(ix - .042, iz - .045); c[(nh[:, 1] > .2) & (np.abs(bd) < .003)] *= .62
                c[(np.abs(Z - .148) < .0025)] *= 1.35
                sal = liss((.34 - Z) / .24) * .30 + .10 * us * (b1 > 0); c = c * (1 - sal[:, None]) + srgb(136, 82, 50) * sal[:, None]
            if nom == 'Bottines':
                hb = lab == 4; Y0 = Y - .0
                xl = np.zeros(len(X))
                for sg_, (axb, lab_, vcb, axeb) in ((1, BOT['Left']), (-1, BOT['Right'])): ks = np.sign(X) == sg_; xl[ks] = np.abs(ph[ks] @ lab_ - np.interp(Z[ks], [.06, .12], [vcb, axeb(.12) @ lab_]))
                Nf = np.where(X > 0, nh @ BOT['Left'][0], nh @ BOT['Right'][0]); lac = hb & (Nf > .15) & (Z > .075) & (Z < .205); c[lac & (xl < .022)] *= .62; c[lac & (xl < .017) & ((Z % .021) < .008)] = srgb(120, 98, 70)
                sal = liss((.07 - Z) / .07) * .30 + .06; c = c * (1 - sal[:, None]) + srgb(128, 84, 58) * sal[:, None]
            if nom == 'Accessoires':
                f = lab == 6; an = np.arctan2(X, -(Y - cc[1])) * .085; bas = Z < ZC - .055; u_ = np.where(bas, X, an); c[f] = srgb(92, 98, 64) * (1 + .10 * bruit(ph[f], 90, 71))[:, None] if SOLDAT_FARDC else motif_pagne(ph[f], u_[f] + .01, Z[f])
                po = lab == 14; c[po & (np.abs(Z - 1.150) < .003)] *= .6; c[po & (Z > 1.153)] *= 1.12
                ca = lab == 13; c[ca & (np.abs(Z - NZ[2] - .091) < .006)] *= .55   # élastique du casque
                c[(lab == 9) & (np.abs(Z - (SAC_C[2] + .008)) < .004)] *= .7; c[(lab == 9) & (np.abs(Y - SAC_C[1]) < .013)] = srgb(74, 50, 32)
            ombre = .40 + .60 * ao ** 1.15
        # plis : la différence entre la normale détaillée et la normale allégée, éclairée d'en haut et de devant
        lu_ = np.array([.25, -.45, .86]); lu_ /= np.linalg.norm(lu_); rel = np.clip(((nh - n) @ lu_), -.5, .5); c = c * (ombre * (1 + .55 * rel))[:, None]
        img[yy, xx] = np.clip(c, 0, 1)
    vide = qui < 0; ind = ndimage.distance_transform_edt(vide, return_distances=False, return_indices=True); img = img[ind[0], ind[1]]   # débord des îlots
    im = Image.fromarray((img[::-1] * 255).astype(np.uint8)).resize((TT, TT), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(1.0, 45, 1)) if PSP else im
UVS = np.zeros((NV, 2))
for f, u in zip(FA, UVF):
    for i, k in zip(f, u): UVS[i] = k
def materiau(nom, im, rug):
    fn = os.path.join(TRAV, nom + '_' + MODE + '.png'); im.save(fn); m = bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(fn, check_existing=False); t.image.pack()
    bs = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rug; bs.inputs['Metallic'].default_value = 0; m.use_backface_culling = True; return m
nt = ['Haut', 'Pantalon', 'Bottines', 'Accessoires']; mt = materiau('PatrickTenue', peindre([res[n] for n in nt], nt), .85); dire('tenue peinte')
np_ = ['Tete', 'Mains']; mp = materiau('PatrickPeau', peindre([res[n] for n in np_], np_), .95); dire('peau peinte')
for n in nt: res[n].data.materials.append(mt)
for n in np_: res[n].data.materials.append(mp)
# ------------------------------------------------------------ 10. squelette + export
for o in res.values(): o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); o.modifiers.new('Armature', 'ARMATURE').object = arm
if PSP: 
    n = sum(len(p.vertices) - 2 for p in fus.data.polygons); m = fus.modifiers.new('a', 'DECIMATE'); m.ratio = 1300 / n; mods = [(k, k.show_viewport) for k in fus.modifiers if k.type == 'ARMATURE']
    for k, _ in mods: k.show_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); neuf = bpy.data.meshes.new_from_object(fus.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); fus.modifiers.remove(m); fus.data = neuf
    for k, v in mods: k.show_viewport = v
arm.data.pose_position = 'POSE'
if E_('CLIPS'):   # essais : quelques animations seulement (export plus rapide)
    for ac in list(bpy.data.actions):
        if ac.name not in E_('CLIPS').split(','): bpy.data.actions.remove(ac)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_morph=False, export_skins=True, export_yup=True, export_apply=False, export_force_sampling=True, export_def_bones=False, export_optimize_animation_size=False, export_influence_nb=4)
dire('écrit', OUT, sum(len(p.vertices) - 2 for o in sc.objects if o.type == 'MESH' for p in o.data.polygons), 'triangles')
