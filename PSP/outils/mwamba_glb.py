#!/usr/bin/env python3
"""MAKILA PSP - Mwamba vu de près pour la fin de la mission 7 (23/12) : la bouche s'ouvre et il crie.
Entrée : m23_v10.glb passé par fardc_glb.py (tenue et béret des FARDC, visage détaillé). Le fichier d'entrée ne change pas.
  1. la bouche est fendue le long des lèvres, un fond sombre et une rangée de dents sont posés derrière ;
  2. un os « Machoire » (enfant de la tête) entraîne le menton ;
  3. deux animations : mw_cri (à genoux, il se protège et crie) et mw_sol (couché sur le dos, les bras levés puis qui retombent).
Usage : mwamba_glb.py entree.glb sortie.glb"""
import heapq
import numpy as np
import anim_glb
from anim_glb import *

LEVRES_Y, COIN_X = 1.570, 0.0275   # ligne de la bouche dans la pose de repos (m)
CHARNIERE = np.array([0, 1.600, 0.022])

# ---------------- 1. fendre la bouche
prim = J['meshes'][N[ID['Tete']]['mesh']]['primitives'][0]; at = prim['attributes']
P, NO, UV, JO, WE = (lire(at[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')); JO = JO.astype(int)
I = lire(prim['indices'])[:, 0].astype(int).reshape(-1, 3)
cle = np.round(P * 1e5).astype(int); _, premier, grp = np.unique(cle, axis=0, return_index=True, return_inverse=True); grp = grp.ravel(); Q = P[premier]   # sommets soudés
T = grp[I]; vois = {}
for t in T:
    for a, b in ((0, 1), (1, 2), (2, 0)): vois.setdefault(t[a], set()).add(t[b]); vois.setdefault(t[b], set()).add(t[a])
devant = Q[:, 2] > 0.07
coin = [min(np.where(devant)[0], key=lambda v: np.hypot(Q[v, 0] - s * COIN_X, Q[v, 1] - LEVRES_Y)) for s in (-1, 1)]
D, prec, tas = {coin[0]: 0}, {}, [(0, coin[0])]
while tas:   # plus court chemin d'un coin à l'autre en restant sur la ligne des lèvres
    d, v = heapq.heappop(tas)
    if v == coin[1]: break
    for w in vois[v]:
        if not devant[w]: continue
        c = d + np.linalg.norm(Q[w] - Q[v]) + 6 * abs(Q[w, 1] - LEVRES_Y)
        if c < D.get(w, 9): D[w] = c; prec[w] = v; heapq.heappush(tas, (c, w))
ligne = [coin[1]]
while ligne[-1] != coin[0]: ligne.append(prec[ligne[-1]])
ligne = ligne[::-1]; print('lèvres :', [tuple(np.round(Q[v], 4)) for v in ligne])
Lx, Ly = Q[ligne, 0], Q[ligne, 1]; dedans = set(ligne[1:-1])
bas = np.zeros(len(P), bool); copie = {}
P2, idx = [], []
for k, t in enumerate(I):
    c = P[t].mean(0); dessous = c[1] < np.interp(c[0], Lx, Ly)
    for h in range(3):
        if dessous and grp[t[h]] in dedans:
            v = t[h]
            if v not in copie: copie[v] = len(P) + len(idx); idx.append(v)
            I[k, h] = copie[v]
P, NO, UV, JO, WE = (np.concatenate([a, a[idx]]) for a in (P, NO, UV, JO, WE)); inf = np.zeros(len(P), bool); inf[-len(idx):] = True
g2 = np.concatenate([grp, grp[idx]])

# ---------------- 2. os de la mâchoire
ref = pose(pistes('debout_machette'), 0); sk = J['skins'][0]; ti = sk['joints'].index(ID['Head'])
a = J['accessors'][sk['inverseBindMatrices']]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
IB = np.frombuffer(BIN, '<f4', 16 * a['count'], o).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
Bt = np.linalg.inv(IB[ti]); loc = (IB[ti] @ np.append(CHARNIERE, 1))[:3]; Bm = Bt.copy(); Bm[:3, 3] = (Bt @ np.append(loc, 1))[:3]
MACH = len(N); N.append({'name': 'Machoire', 'translation': loc.tolist(), 'rotation': [0, 0, 0, 1]}); N[ID['Head']].setdefault('children', []).append(MACH); PAR[MACH] = ID['Head']
sk['joints'].append(MACH); jm = len(sk['joints']) - 1
LARM = len(N); N.append({'name': 'Larmes', 'translation': loc.tolist(), 'rotation': [0, 0, 0, 1]}); N[ID['Head']]['children'].append(LARM); PAR[LARM] = ID['Head']   # os des larmes : rentré dans la tête tant qu'il ne pleure pas
sk['joints'].append(LARM); jl = jm + 1
def acc_(arr, typ, ct='<f4'):
    while len(BIN) % 4: BIN.append(0)
    arr = np.ascontiguousarray(np.asarray(arr, ct)); J['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}); BIN.extend(arr.tobytes())
    x = {'bufferView': len(J['bufferViews']) - 1, 'componentType': {'<f4': 5126, '<u2': 5123}[ct], 'count': len(arr), 'type': typ}
    if typ == 'VEC3': x['min'] = arr.min(0).tolist(); x['max'] = arr.max(0).tolist()
    J['accessors'].append(x); return len(J['accessors']) - 1
sk['inverseBindMatrices'] = acc_(np.concatenate([IB, np.linalg.inv(Bm)[None], np.linalg.inv(Bm)[None]]).transpose(0, 2, 1).reshape(-1, 16), 'MAT4')
AXE = Bt[:3, :3].T @ np.array([1.0, 0, 0])   # axe gauche-droite, dans le repère de la tête
doux = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
ligneY = np.interp(P[:, 0], Lx, Ly); sous = (P[:, 1] < ligneY - 1e-5) | inf
k = doux(P[:, 2], 0.005, 0.07) * doux(P[:, 1], 1.505, 1.535) * sous                         # menton et mâchoire ; rien sur le cou ni sur la lèvre du haut
bord = np.abs(P[:, 0]); k = np.where(bord > COIN_X, k * (1 - 0.55 * doux(ligneY - P[:, 1], 0.02, 0.0)), k)   # joues : passage doux au niveau des coins
W = np.concatenate([WE * (1 - k[:, None]), k[:, None]], 1); JJ = np.concatenate([JO, np.full((len(P), 1), jm)], 1)
o4 = np.argsort(-W, 1)[:, :4]; W = np.take_along_axis(W, o4, 1); JJ = np.take_along_axis(JJ, o4, 1); W /= W.sum(1, keepdims=True)
prim['attributes'] = {'POSITION': acc_(P, 'VEC3'), 'NORMAL': acc_(NO, 'VEC3'), 'TEXCOORD_0': acc_(UV, 'VEC2'), 'JOINTS_0': acc_(JJ, 'VEC4', '<u2'), 'WEIGHTS_0': acc_(W, 'VEC4')}
prim['indices'] = acc_(I.reshape(-1), 'SCALAR', '<u2')
# intérieur : une poche sombre derrière les lèvres (le haut suit la tête, le bas la mâchoire), des dents en haut
xs = np.linspace(-COIN_X, COIN_X, 7); zl = np.interp(xs, Lx, Q[ligne, 2]); yl = np.interp(xs, Lx, Ly)
def piece(nom, couleur, V, F, poids, os2=None):
    J['materials'].append({'name': nom, 'pbrMetallicRoughness': {'baseColorFactor': couleur + [1], 'metallicFactor': 0, 'roughnessFactor': 1}, 'doubleSided': True})
    V = np.array(V); F = np.array(F); F = np.concatenate([F, F[:, ::-1]]); jw = np.array(poids, float)
    J['meshes'].append({'name': nom, 'primitives': [{'attributes': {'POSITION': acc_(V, 'VEC3'), 'NORMAL': acc_(np.tile([0, 0, 1.0], (len(V), 1)), 'VEC3'),
        'JOINTS_0': acc_(np.tile([ti, jm if os2 is None else os2, 0, 0], (len(V), 1)), 'VEC4', '<u2'), 'WEIGHTS_0': acc_(np.stack([1 - jw, jw, 0 * jw, 0 * jw], 1), 'VEC4')},
        'indices': acc_(F.reshape(-1), 'SCALAR', '<u2'), 'material': len(J['materials']) - 1}]})
    N.append({'name': nom, 'mesh': len(J['meshes']) - 1, 'skin': 0}); J['scenes'][J.get('scene', 0)]['nodes'].append(len(N) - 1)
R = [(0.0, 0.0015, 0), (-0.012, 0.004, 0), (-0.036, 0.0, .5), (-0.012, -0.004, 1), (0.0, -0.0015, 1)]   # profil de la poche : (recul, hauteur, part de mâchoire)
V = [(x * (1 - 0.1 * (dz < 0)), y + dy, z - 0.002 + dz * (1 - 0.5 * (abs(x) / COIN_X) ** 2)) for dz, dy, _ in R for x, y, z in zip(xs, yl, zl)]
F = [t for r in range(4) for c in range(6) for t in ((r * 7 + c, r * 7 + c + 1, r * 7 + c + 8), (r * 7 + c, r * 7 + c + 8, r * 7 + c + 7))]
piece('FondBouche', [0.05, 0.008, 0.008], V, F, [w for _, _, w in R for _ in xs])
xd = xs[1:-1]; zd = zl[1:-1]; yd = yl[1:-1]
piece('Dents', [0.62, 0.58, 0.5], [(x, y + dy, z - 0.006) for dy in (0.002, -0.0055) for x, y, z in zip(xd, yd, zd)], [t for c in range(4) for t in ((c, c + 1, c + 6), (c, c + 6, c + 5))], [0] * 10)
def peau(x, y):   # point de la joue vu de face
    A = P[I]; d = A[:, 1] - A[:, 0]; e = A[:, 2] - A[:, 0]; D = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]; D = np.where(np.abs(D) < 1e-12, 1e-12, D); px, py = x - A[:, 0, 0], y - A[:, 0, 1]
    u = (px * e[:, 1] - py * e[:, 0]) / D; v = (d[:, 0] * py - d[:, 1] * px) / D; o = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6); return (A[:, 0, 2] + u * d[:, 2] + v * e[:, 2])[o].max()
V, F = [], []
for cote, bas_ in ((1, 1.578), (-1, 1.592)):   # deux filets, du coin de l'œil au bas de la joue
    ys = np.linspace(1.636, bas_, 9); b = len(V)
    for i_, y in enumerate(ys):
        x = cote * (0.030 + 0.007 * np.sin(i_ / 8 * 2.2)); l_ = 0.0019 if i_ < 8 else 0.0028
        for d_ in (-l_, l_): V.append((x + d_, y, peau(x + d_, y) + 0.0012))
    F += [t for i_ in range(8) for t in ((b + 2 * i_, b + 2 * i_ + 1, b + 2 * i_ + 3), (b + 2 * i_, b + 2 * i_ + 3, b + 2 * i_ + 2))]
piece('Larmes_filet', [0.52, 0.50, 0.52], V, F, [1] * len(V), jl)
for nom in ('Fusil',): N[ID[nom]].pop('mesh', None)   # il n'a plus d'arme

# ---------------- 3. animations
BD, BG = [ID[x] for x in ('RightUpperArm', 'RightLowerArm', 'RightHand')], [ID[x] for x in ('LeftUpperArm', 'LeftLowerArm', 'LeftHand')]
JD, JG = [ID[x] for x in ('RightUpperLeg', 'RightLowerLeg', 'RightFoot')], [ID[x] for x in ('LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot')]
RBD, RBG = membre(ref, BD), membre(ref, BG); droit = pose(pistes('debout_arme'), 0)
def jambe(e):
    u, f, _, Ru, Rf, rel = membre(droit, e); return u, f, np.array([-1.0, 0, 0]), Ru, Rf, rel
RJD, RJG = jambe(JD), jambe(JG); main = pose(pistes('Peur'), 0)
MAINS = [i for i, x in enumerate(N) if any(d in x.get('name', '') for d in ('Index', 'Middle', 'Ring', 'Little', 'Thumb'))]
H0 = monde(ref, ID['Hips'])
CACHE = Bt[:3, :3].T @ np.array([0, 0.012, -0.03])   # rentrées de 3 cm
def corps(hauteur, Q, avance=0.0):   # bassin posé à cette hauteur, corps tourné de Q
    p = {i: [v[0].copy(), v[1].copy()] for i, v in ref.items()}
    if MACH not in p: p[MACH] = [loc.copy(), np.eye(3)]
    p[LARM] = [loc + CACHE, np.eye(3)]
    for i in MAINS: p[i] = [main[i][0].copy(), main[i][1].copy()]
    h = ID['Hips']; Tp, Rp = monde(p, PAR[h]); p[h] = [Rp.T @ (np.array([0, hauteur, avance]) - Tp), Rp.T @ Q @ H0[1]]
    return p
def plier(p, noms, Q):   # tourne un os (et ce qu'il porte) de Q, dans le repère du personnage
    for n_, k in noms:
        i = ID[n_]; q = m2q(Q); q = q if q[3] >= 0 else -q; orienter(p, i, q2m(np.append(q[:3] * k, 1 - k + q[3] * k)) @ monde(p, i)[1])
def larmes(p, k):   # k = 0 : cachées ; 1 : sur les joues
    p[LARM] = [loc + CACHE * (1 - k), np.eye(3)]
def bouche(p, deg):
    p[MACH] = [loc.copy(), q2m(np.append(AXE * np.sin(np.radians(deg) / 2), np.cos(np.radians(deg) / 2)))]
def choc(t, coups):   # secousse brève à chaque coup reçu : 0 -> 1 -> 0 en 0,45 s
    return sum(max(0, 1 - abs(t - c - 0.09) / 0.09) if t < c + 0.09 else max(0, 1 - (t - c - 0.09) / 0.36) ** 2 for c in coups if t >= c)
COUPS_CRI = (0.55, 1.25, 2.20, 3.10, 7.00); COUPS_SOL = (0.47, 1.35, 2.30)   # mêmes instants que la cinématique (kivunda2012.c)
CRIS = (1.38, 3.22); PLEURE = 4.45                                               # d'abord les coups, puis il crie, puis il pleure
def sanglot(t):   # secousses des sanglots, comme outils/sons_mwamba.py : deux séries, une reprise d'air entre les deux
    u = t - PLEURE
    for deb, fin in ((0.0, 0.98), (1.30, 2.28)):
        if deb <= u < fin: return 0.5 - 0.5 * np.cos(2 * np.pi * (u - deb) / 0.21), 0
    return 0.0, 1.0 if 0.98 <= u < 1.30 or 2.28 <= u < 2.6 else 0.0
def f_cri(t):
    s = choc(t, COUPS_CRI); cote = 1 if int(t / 0.8) % 2 else -1; pl = cles(t, [(4.2, 0), (4.9, 1), (7.3, 1)])[0]; sa, air = sanglot(t)
    p = corps(0.49 - 0.03 * pl, rot('x', 4 + 7 * s)); plier(p, (('Spine', .35), ('Chest', .35), ('UpperChest', .3)), rot('z', cote * 9 * s) @ rot('x', -9 + 13 * s + 15 * pl + 5 * sa - 5 * air))
    crie = cles(t, [(1.30, 0), (1.45, 1), (2.75, 1), (2.95, 0), (3.15, 0), (3.30, 1), (4.1, 1), (4.4, 0)])[0]; tr = (np.sin(t * 31) + np.sin(t * 19)) * (0.5 + crie)
    plier(p, (('Neck', .4), ('Head', .6)), rot('y', cote * 7 * s) @ rot('x', -8 - 13 * crie - 5 * s + tr * .5 - 13 * pl + 4 * sa - 5 * air) @ rot('z', 7 * pl))
    jambes = ((JD, RJD, -9), (JG, RJG, 9))
    for e, r, c in jambes: bras(p, e, r, 8 - 6 * s, -100, c)
    b = cles(t, [(0, 70, 70, 34), (0.45, 96, 74, 46), (1.4, 104, 62, 62), (4.1, 96, 70, 58), (5.0, 34, 62, 30), (6.7, 30, 66, 28), (6.95, 74, 72, 40)])   # il se protège sans cacher le visage, puis ses mains retombent ouvertes
    bras(p, BG, RBG, b[0] + tr - 16 * s + 4 * sa, b[1], 12, tors=rot('y', b[2])); bras(p, BD, RBD, b[0] - 46 * (1 - pl) + tr + 12 * s + 4 * sa, b[1] - 10, -16, tors=rot('y', 8 - b[2]))
    bouche(p, 3 + 7 * s * (1 - crie) + 21 * crie + tr * .4 + pl * (5 + 7 * sa + 4 * air)); larmes(p, cles(t, [(3.9, 0), (4.6, 1), (7.3, 1)])[0]); return p
def f_sol(t):   # couché sur le dos, tête vers l'arrière (-z) ; la caméra du jeu est à la place de ses yeux
    s = choc(t, COUPS_SOL); S = rot('x', -90); p = corps(0.13, rot('z', 0) @ S)
    r = np.sin(t * 2.1) * 1.0
    bras(p, JD, RJD, 6, -14, -9, tors=S); bras(p, JG, RJG, cles(t, [(0, 42), (3, 36), (4.6, 5)])[0], cles(t, [(0, -85), (3, -72), (4.6, -10)])[0], 10, tors=S)
    g = cles(t, [(0, 66, 16, 9), (2.6, 62, 20, 8), (4.3, 54, 20, 10), (5.2, 14, 22, 34)]); d = cles(t, [(0, 64, 20, -9), (2.5, 60, 24, -10), (3.5, 16, 24, -36), (6, 14, 22, -38)])
    bras(p, BG, RBG, g[0] - 10 * s + r, g[1] + 22 * s, g[2], tors=S); bras(p, BD, RBD, d[0] - 13 * s - r, d[1] + 24 * s, d[2], tors=S)
    bouche(p, 8); larmes(p, 1); return p
anim = {i for i, _ in pistes('debout_machette')} | {MACH, LARM}
clip('mw_cri', f_cri, 7.2, anim); clip('mw_sol', f_sol, 6.0, anim)
enregistrer()
