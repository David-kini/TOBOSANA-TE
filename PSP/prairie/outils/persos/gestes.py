"""Gestes pour chaque famille d'armes, à la suite de anim.py (mêmes jambes, mêmes outils) : armes longues (fusils), armes courtes (deux mains), machettes, couteaux.
Pour chacune : attente, marche, course, accroupi, visée ou garde, couché, ramper, se coucher, se relever ; et les coups des lames.
Les prises sont calculées, pas dessinées : la main reste exactement sur la poignée. Usage : gestes.py soldat.glb sortie.npz"""
import sys
import numpy as np
from anim import *
import anim as AN
from scipy.interpolate import PchipInterpolator
GARDE = np.array([.0118, .228, -.100]); AXE = np.array([0, .287, .958]); FIL = np.array([0, .958, -.287]); UC = I['UpperChest']; REPOS_UC = inv(S.lie[UC])
def n_(v): return np.asarray(v, float) / np.linalg.norm(v)
def droit(R): u, _, v = np.linalg.svd(R); return u @ v


def m4(R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def lame(p, d, e):
    """matrice de l'arme : poing en p, lame vers d, tranchant vers e"""
    d = n_(d); e = np.asarray(e, float); e = n_(e - d * (e @ d)); R = np.stack([np.cross(e, d), e, d], 1) @ np.stack([[1., 0, 0], FIL, AXE], 1).T; return m4(R, np.asarray(p, float) - R @ GARDE)
def feu(p, d, u=(0, 1, 0)):
    """arme à feu : poignée en p, canon vers d, dessus vers u"""
    d = n_(d); u = np.asarray(u, float); u = n_(u - d * (u @ d)); R = np.stack([np.cross(d, u), d, u], 1); return m4(R, np.asarray(p, float) - R @ GARDE)
def main_(p, doigts, pouce, cote):
    """main libre : poignet en p, doigts vers y, pouce vers z"""
    y = n_(doigts); z = np.asarray(pouce, float); z = n_(z - y * (z @ y)); return m4(np.stack([np.cross(y, z), y, z], 1), p)
def buste(P): return P.G[UC] @ REPOS_UC                  # mouvement du buste depuis le repos : les bras le suivent


# ---- doigts : poing fermé autour d'une poignée fine, main gauche refermée sur la droite, main au repos
def doigts(cote, serre=(0, 0, 0), index=None, pouce=0.):
    """prise du fusil, plus ou moins refermée (degrés ajoutés à chaque phalange) ; index = 'majeur' : l'index se ferme comme le majeur"""
    q = AN.MAINS[cote].copy(); noms = [S.noms[k][len(cote):] for k in DOIGTS[cote]]
    for a, n in enumerate(noms):
        if index and n.startswith('Index'): q[a] = AN.MAINS[cote][noms.index(n.replace('Index', index))]
    for a, n in enumerate(noms):
        s = pouce if n.startswith('Thumb') else serre[[x for x in range(3) if n.endswith(('Proximal', 'Intermediate', 'Distal')[x])][0]]
        if s: q[a] = mat_quat(quat_mat(q[a]) @ rot(FLEX[cote][n], s))
    return q


def axes_flexion(cote):
    """axe de flexion de chaque phalange, dans son repère : celui de la prise du fusil"""
    R = {}
    for k in DOIGTS[cote]:
        d = quat_mat(S.Q0[k]).T @ quat_mat(AN.MAINS[cote][DOIGTS[cote].index(k)]); q = mat_quat(d); n = np.linalg.norm(q[:3]); R[S.noms[k][len(cote):]] = q[:3] / n * (1 if q[3] >= 0 else -1) if n > .08 else None
    ref = {n[-4:]: v for n, v in R.items() if v is not None and n.startswith('Middle')}
    for n in R:
        if R[n] is None: R[n] = ref.get(n[-4:], np.array([1., 0, 0]))
    return R
FLEX = {c: axes_flexion(c) for c in ('Left', 'Right')}
DR = PRISE['Right']; MIR = np.diag([-1., 1, 1, 1])
DEUX = MIR.copy(); DEUX[0, 3] = 2 * GARDE[0]; DEUX = DEUX @ DR @ MIR       # main gauche en miroir de la droite sur la poignée
_c = m4(np.eye(3), GARDE); DEUX = _c @ m4(rot([0, 0, 1], -28) @ rot([1, 0, 0], -14), [-.004, .024, -.026]) @ inv(_c) @ DEUX


def tenir_droite(P, arme, coude=None, epaule=.6, q=None):
    """l'arme et la main droite seulement ; tout est donné dans le repère du monde"""
    k = I['Arme']; R = inv(S.dessus if S.pere[k] < 0 else P.G[S.pere[k]]) @ arme; P.T[k] = R[:3, 3]; P.Q[k] = mat_quat(R[:3, :3]); P.maj(); e = P.bras('Right', arme @ DR, coude, epaule); a = P.G[I['RightHand']] @ inv(DR); R = inv(S.dessus if S.pere[k] < 0 else P.G[S.pere[k]]) @ a; P.T[k] = R[:3, 3]; P.Q[k] = mat_quat(R[:3, :3])
    P.Q[DOIGTS['Right']] = AN.MAINS['Right'] if q is None else q; P.maj(); return e
def gauche(P, M, coude=None, epaule=.6, q=None): e = P.bras('Left', M, coude, epaule); P.Q[DOIGTS['Left']] = AN.MAINS['Left'] if q is None else q; P.maj(); return e
POING = doigts('Right', (6, 10, 8), 'Middle', 4); LIBRE = doigts('Left', (-8, -14, -10), None, -4); SERRE_G = doigts('Left', (2, 4, 4), None, 0)


def ajoute(nom, poses, ips, boucle=1, e=0): AN.ecart = e; AN.ajouter(nom, poses, ips, boucle)
def jambes(src, n, d=None): return echantillons(src, n, d)
def balancier(P):
    """avance d'un pied sur l'autre, -1..1 : positif quand le pied gauche est devant"""
    return float(np.clip((P.G[I['LeftFoot'], 2, 3] - P.G[I['RightFoot'], 2, 3]) / .62, -1, 1))


# ---- armes longues : place de la main gauche sur chacune (avance le long du canon, dessous du garde-main), crosse et hauteur de visée (mesurées sur les modèles)
AK = dict(y=.553, bas=-.0415, crosse=-.0378, vise=.046)
LONGUES = dict(ak=AK, m4=dict(y=.560, bas=-.0285, crosse=.0150, vise=.060), g3=dict(y=.550, bas=-.0265, crosse=-.0830, vise=.052), pkp=dict(y=.540, bas=-.0560, crosse=-.1050, vise=.047), svd=dict(y=.585, bas=-.0500, crosse=-.0190, vise=.037), vss=dict(y=.440, bas=-.0560, crosse=-.0970, vise=.048), pompe=dict(y=.572, bas=-.0890, crosse=-.0190, vise=-.018))
def prise_gauche(nom): M = PRISE['Left'].copy(); M[:3, 3] += [0, LONGUES[nom]['y'] - AK['y'], LONGUES[nom]['bas'] - AK['bas']]; return M
def decalage(nom, visee): l = LONGUES[nom]; return m4(np.eye(3), [0, np.clip(AK['crosse'] - l['crosse'], 0, .04) * visee, (AK['vise'] - l['vise']) * visee])
def adapter(P, nom, visee=0.):
    """les deux bras repris pour une autre arme longue, comme le fait le jeu (src/persos.c)"""
    a = P.G[I['RightHand']] @ inv(DR) @ decalage(nom, visee); e = tenir_droite(P, a, None, None, AN.MAINS['Right']); return max(e, gauche(P, P.G[I['RightHand']] @ inv(DR) @ prise_gauche(nom), None, None))


# ---------------------------------------------------------------- lames
def bras_pendant(cote, t, plie=.0, large=.150):
    """poignet d'un bras qui pend et se balance : t en degrés vers l'avant"""
    sg = 1 if cote == 'Left' else -1; ep = S.lie[I[cote + 'UpperArm'], :3, 3]; a = np.radians(t); l = np.sqrt(.474 ** 2 - large ** 2) - plie; return ep + np.array([sg * large, -np.cos(a) * l, np.sin(a) * l + .02])


def porter(P, s, quoi):
    """bras pendants : lame le long du corps, pointe vers l'avant et le bas ; s : balancier"""
    b = buste(P); td = 7 + 15 * s; tg = 5 - 22 * s; w = bras_pendant('Right', td, .012 + .02 * max(s, 0)); bas = .42 - .30 * s if quoi == 'machette' else .30 - .25 * s
    p = w + np.array([-.004, -.062, .030]); d = np.array([.10, -bas, 1.]); a = lame(p, d, [.10, -1, -bas]); e = tenir_droite(P, b @ a, b[:3, :3] @ [-.30, .1, -1], .8, POING)
    w = bras_pendant('Left', tg, .010 + .03 * max(-s, 0)); f = np.radians(tg + 12); return max(e, gauche(P, b @ main_(w, [-.10, -np.cos(f), np.sin(f)], [-.42, .1, 1], 'Left'), b[:3, :3] @ [.42, .1, -1], .8, LIBRE))


GARDES = {'machette': (([-.315, 1.375, .175], [.02, .93, .30], [.05, -.30, .95]), ([.200, 1.215, .315], [-.55, .62, .55], [-.35, .55, -.6])),
          'couteau': (([-.185, 1.130, .335], [.16, .30, .94], [.05, -.94, .30]), ([.170, 1.245, .330], [-.55, .62, .55], [-.35, .55, -.6]))}
def garde(P, quoi, souffle=0.):
    b = buste(P); (p, d, e_), (g, f, z) = GARDES[quoi]; o = np.array([0, .006 * souffle, .003 * souffle]); e = tenir_droite(P, b @ lame(np.array(p) + o, d, e_), b[:3, :3] @ [-.75, -.75, -.1], .4, POING)
    return max(e, gauche(P, b @ main_(np.array(g) + o, f, z, 'Left'), b[:3, :3] @ [.6, -1, .0], .4, LIBRE))


def famille_lame(quoi, x):
    n = 64; T, Q = jambes('Idle', n); L = []; e = 0
    for f in range(n): P = Pose(T[f], Q[f]); s = np.sin(2 * np.pi * f / n); e = max(e, porter(P, .10 * s, quoi)); lever_tete(P, 10); L.append(P)
    ajoute('repos' + x, L, n / S.duree('Idle'), e=e)
    T, Q = jambes('Walk', 22); L = []; e = 0
    for f in range(22):
        P = Pose(T[f], Q[f])
        for os in ('Spine', 'Chest', 'UpperChest', 'Neck', 'Head'): P.Q[I[os]] = slerp(P.Q[I[os]], S.Q0[I[os]], .35)      # buste moins tourné que sous le poids du fusil
        P.maj(); e = max(e, porter(P, balancier(P), quoi)); lever_tete(P, 4); L.append(P)
    ajoute('marche' + x, L, 22 / S.duree('Walk'), e=e)
    T, Q = jambes('Run', 17); L = []; e = 0
    for f in range(17):
        P = Pose(T[f], Q[f]); s = balancier(P); b = buste(P); u = (s + 1) / 2; p = np.array([-.285, 1.03, -.02]) * (1 - u) + np.array([-.200, 1.20, .30]) * u; d = np.array([.05, .10, 1.]) * (1 - u) + np.array([.12, .95, .55]) * u; e = max(e, tenir_droite(P, b @ lame(p, d, [0, -d[2], d[1]]), b[:3, :3] @ [-.5, -.35, -1], .7, POING))
        u = 1 - u; w = np.array([.285, 1.07, -.06]) * (1 - u) + np.array([.150, 1.20, .27]) * u; e = max(e, gauche(P, b @ main_(w, np.array([-.15, -.45, .85]) * (1 - u) + np.array([-.45, .55, .75]) * u, [-.3, .8, .4], 'Left'), b[:3, :3] @ [.5, -.35, -1], .7, SERRE_G)); lever_tete(P, 9); L.append(P)
    ajoute('course' + x, L, 17 / S.duree('Run'), e=e)
    T, Q = jambes('accroupi_machette', 12); L = []; e = 0                      # un genou à terre, main gauche sur la cuisse, lame devant
    for f in range(12):
        P = Pose(T[f], Q[f]); b = buste(P); s = np.sin(2 * np.pi * f / 12); e = max(e, tenir_droite(P, b @ lame([-.225, 1.03 + .004 * s, .270], [.22, .28, .93], [.05, -.93, .28]), b[:3, :3] @ [-.7, -.6, -.5], .6, POING)); P.Q[DOIGTS['Left']] = LIBRE; P.maj(); lever_tete(P, 6); L.append(P)
    ajoute('accroupi' + x, L, 4., e=e)
    T, Q = jambes('CrouchWalk', 24); L = []; e = 0
    for f in range(24):
        P = Pose(T[f], Q[f]); s = balancier(P); b = buste(P); e = max(e, tenir_droite(P, b @ lame([-.255, 1.04 + .02 * s, .235 + .05 * s], [.12, .34, .93], [.05, -.93, .34]), b[:3, :3] @ [-.7, -.6, -.5], .6, POING), gauche(P, b @ main_([.255, 1.06 - .02 * s, .215 - .06 * s], [-.45, .10, .9], [-.3, .85, .1], 'Left'), b[:3, :3] @ [.7, -.6, -.5], .6, LIBRE)); lever_tete(P, 6); L.append(P)
    ajoute('acc_marche' + x, L, 24 / S.duree('CrouchWalk'), e=e)
    for nom, src, n in (('vise', 'debout_machette', 12), ('vise_marche', 'Walk', 22), ('genou', 'accroupi_machette', 12)):
        T, Q = jambes(src, n); L = []; e = 0
        for f in range(n):
            P = Pose(T[f], Q[f])
            if nom == 'vise_marche':
                for os in ('Spine', 'Chest', 'UpperChest', 'Neck', 'Head'): P.Q[I[os]] = slerp(P.Q[I[os]], S.Q0[I[os]], .5)
                P.maj()
            for os, k in (('Neck', .4), ('Head', .6)): g = P.G[I[os], :3, :3].copy(); v = (g @ inv(S.lie[I[os], :3, :3]))[:, 2]; P.rotation_globale(I[os], rot([0, 1, 0], -np.degrees(np.arctan2(v[0], v[2])) * k) @ g)      # il regarde droit devant
            e = max(e, garde(P, quoi, np.sin(2 * np.pi * f / n))); lever_tete(P, 6); L.append(P)
        ajoute(nom + x, L, 22 / S.duree('Walk') if nom == 'vise_marche' else 4., e=e)


# ---- les coups : temps, buste (cap, tangage, roulis en degrés), poing, lame, tranchant, main gauche
G_M = GARDES['machette']; G_C = GARDES['couteau']
COUPS = {
    # de haut en bas, de la droite vers la gauche
    'coup_d_m': ('machette', [(0, (0, 0, 0), *G_M[0], G_M[1][0]), (.17, (-30, -7, -4), (-.330, 1.600, -.075), (-.12, .50, -.86), (.10, .86, .48), (.215, 1.24, .30)), (.265, (8, 7, 4), (-.075, 1.300, .455), (.38, .12, .92), (.66, -.74, -.15), (.255, 1.14, .14)), (.345, (32, 13, 6), (.190, .985, .315), (.86, -.42, .28), (.26, -.82, -.50), (.300, 1.06, -.02)), (.44, (30, 12, 5), (.215, .965, .290), (.84, -.46, .20), (.24, -.82, -.52), (.300, 1.06, -.02)), (.70, (0, 0, 0), *G_M[0], G_M[1][0])]),
    # revers, de la gauche vers la droite
    'coup_g_m': ('machette', [(0, (0, 0, 0), *G_M[0], G_M[1][0]), (.18, (34, 3, 4), (.175, 1.300, .250), (.86, .34, -.36), (-.36, -.10, -.92), (.255, 1.05, .10)), (.27, (4, 6, 0), (-.095, 1.230, .465), (.25, .02, .97), (-.96, -.14, .22), (.280, 1.10, .10)), (.35, (-30, 5, -4), (-.430, 1.120, .225), (-.86, -.18, .46), (-.42, -.34, -.84), (.250, 1.16, .20)), (.45, (-28, 5, -4), (-.440, 1.110, .195), (-.90, -.20, .36), (-.34, -.34, -.86), (.240, 1.17, .22)), (.72, (0, 0, 0), *G_M[0], G_M[1][0])]),
    # à la verticale
    'coup_h_m': ('machette', [(0, (0, 0, 0), *G_M[0], G_M[1][0]), (.20, (-14, -13, -3), (-.215, 1.680, .000), (.04, .30, -.95), (0, .95, .30), (.200, 1.32, .34)), (.30, (4, 14, 2), (-.115, 1.300, .465), (.12, .16, .98), (.05, -.98, .16), (.245, 1.16, .20)), (.375, (10, 25, 3), (-.050, .960, .390), (.18, -.62, .76), (.05, -.78, -.62), (.265, 1.06, .06)), (.48, (9, 24, 3), (-.045, .945, .375), (.18, -.66, .73), (.05, -.75, -.66), (.265, 1.06, .06)), (.78, (0, 0, 0), *G_M[0], G_M[1][0])]),
    # couteau : estoc, coup de taille, estoc remontant
    'coup_d_c': ('couteau', [(0, (0, 0, 0), *G_C[0], G_C[1][0]), (.13, (-24, -3, 0), (-.290, 1.080, .080), (.18, .10, .98), (.05, -.98, .10), (.180, 1.25, .33)), (.21, (18, 9, 0), (-.045, 1.190, .470), (.02, .10, .99), (.05, -.99, .10), (.265, 1.18, .12)), (.28, (18, 9, 0), (-.045, 1.190, .465), (.02, .10, .99), (.05, -.99, .10), (.265, 1.18, .12)), (.52, (0, 0, 0), *G_C[0], G_C[1][0])]),
    'coup_g_c': ('couteau', [(0, (0, 0, 0), *G_C[0], G_C[1][0]), (.14, (-30, 0, -2), (-.370, 1.360, .170), (-.50, .52, .70), (.62, -.28, .66), (.190, 1.23, .32)), (.23, (6, 6, 2), (-.070, 1.260, .460), (.18, .12, .97), (.94, -.30, -.12), (.255, 1.16, .14)), (.31, (28, 9, 3), (.150, 1.120, .340), (.82, .06, .56), (.52, -.38, -.74), (.285, 1.10, .02)), (.38, (26, 8, 3), (.160, 1.110, .325), (.84, .04, .52), (.48, -.38, -.76), (.285, 1.10, .02)), (.60, (0, 0, 0), *G_C[0], G_C[1][0])]),
    'coup_h_c': ('couteau', [(0, (0, 0, 0), *G_C[0], G_C[1][0]), (.15, (-20, 12, 0), (-.255, .930, .130), (.12, .15, .98), (.05, -.98, .15), (.185, 1.20, .32)), (.25, (14, -2, 0), (-.060, 1.330, .420), (.06, .72, .69), (.05, -.69, .72), (.260, 1.16, .12)), (.32, (14, -3, 0), (-.055, 1.360, .410), (.06, .76, .65), (.05, -.65, .76), (.260, 1.16, .12)), (.58, (0, 0, 0), *G_C[0], G_C[1][0])]),
}


def avancer_epaule(P, cote, but, mx=16.):
    """la clavicule s'ouvre vers la main quand elle va loin (jusqu'à mx degrés) ; rend le but ramené à portée de bras"""
    cl, ha, av, ma = BRAS[cote]; o = P.G[cl, :3, 3]; u = P.G[ha, :3, 3] - o; L = .487; D = np.linalg.norm(but - P.G[ha, :3, 3]); k = np.clip((D / L - .78) / .22, 0, 1)
    if k > 0:
        v = n_(but - o); R = entre(u, v); q = mat_quat(R); a = 2 * np.degrees(np.arctan2(np.linalg.norm(q[:3]), abs(q[3]))); ax = q[:3] * np.sign(q[3] or 1); P.rotation_globale(cl, rot(ax, min(a, mx) * k) @ P.G[cl, :3, :3])
    e = P.G[ha, :3, 3]; d = but - e; D = np.linalg.norm(d); return e + d * min(1, L * .985 / D)


def jambe(P, cote, pied):
    """cuisse et tibia recalculés pour que le pied reste posé"""
    ha, av, ma = (I[cote + x] for x in ('UpperLeg', 'LowerLeg', 'Foot')); a = P.G[ha, :3, 3].copy(); c0 = P.G[av, :3, 3].copy(); L1, L2 = np.linalg.norm(c0 - a), np.linalg.norm(P.G[ma, :3, 3] - c0); d = pied[:3, 3] - a; D = np.linalg.norm(d); D2 = min(D, (L1 + L2) * .999); d /= D; x = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2); h = np.sqrt(max(0, L1 * L1 - x * x)); p = c0 - a; p = p - d * (p @ d); p /= np.linalg.norm(p); C = a + d * x + p * h
    P.rotation_globale(ha, entre(c0 - a, C - a) @ P.G[ha, :3, :3]); P.rotation_globale(av, entre(P.G[ma, :3, 3] - P.G[av, :3, 3], a + d * D2 - P.G[av, :3, 3]) @ P.G[av, :3, :3]); P.rotation_globale(ma, pied[:3, :3])


def coups(ips=30):
    T, Q = jambes('debout_machette', 12)
    for nom, (quoi, cles) in COUPS.items():
        t = np.array([c[0] for c in cles]); cou = lambda k: PchipInterpolator(t, np.array([c[k] for c in cles], float)); bu, po, ga = cou(1), cou(2), cou(5); R = [mat_quat(lame([0, 0, 0], c[3], c[4])[:3, :3]) for c in cles]; n = int(round(t[-1] * ips)) + 1; L = []; e = 0; q0 = GARDES[quoi][1]
        for f in range(n):
            u = min(f / ips, t[-1]); P = Pose(T[0], Q[0]); pieds = {c: P.G[I[c + 'Foot']].copy() for c in ('Left', 'Right')}; cap, tan, rou = bu(u); hp = I['Hips']      # le bassin accompagne le coup, les pieds restent posés
            P.T[hp] = P.T[hp] + inv(S.dessus[:3, :3] if S.pere[hp] < 0 else P.G[S.pere[hp], :3, :3]) @ np.array([.0010 * cap, -.0012 * abs(cap) - .0010 * max(tan, 0), .0035 * tan]); P.maj(); P.rotation_globale(hp, rot([0, 1, 0], cap * .30) @ P.G[hp, :3, :3])
            for c in pieds: jambe(P, c, pieds[c])
            for os in ('Spine', 'Chest', 'UpperChest'): P.rotation_globale(I[os], rot([0, 1, 0], cap * .235) @ rot([1, 0, 0], tan * .333) @ rot([0, 0, 1], rou * .333) @ P.G[I[os], :3, :3])
            for os, k in (('Neck', .4), ('Head', .6)): g = P.G[I[os], :3, :3].copy(); v = (g @ inv(S.lie[I[os], :3, :3]))[:, 2]; P.rotation_globale(I[os], rot([0, 1, 0], -np.degrees(np.arctan2(v[0], v[2])) * k) @ g)
            k = min(int(np.searchsorted(t, u, side='right')) - 1, len(t) - 2); w = (u - t[k]) / (t[k + 1] - t[k]); w = w * w * (3 - 2 * w) if k in (0, len(t) - 2) else w; a = m4(quat_mat(slerp(R[k], R[k + 1], w)), [0, 0, 0]); a[:3, 3] = po(u) - a[:3, :3] @ GARDE; b = buste(P)
            a = b @ a; w = (a @ DR)[:3, 3]; a[:3, 3] += avancer_epaule(P, 'Right', w) - w
            e = max(e, tenir_droite(P, a, b[:3, :3] @ [-.8, -.55, -.25], None, POING), gauche(P, b @ main_(ga(u), q0[1], q0[2], 'Left'), b[:3, :3] @ [.6, -1, -.2], .4, LIBRE)); L.append(P)
        ajoute(nom, L, ips, 0, e)


# ---------------------------------------------------------------- armes courtes, à deux mains
def deux(P, a, coudes=((.9, -1, -.1), (-.9, -1, -.1)), epaule=.45):
    """arme courte : main droite sur la poignée, main gauche refermée par-dessus ; les bras trop courts ramènent l'arme"""
    q = P.Q.copy(); a = a.copy()
    for _ in range(6):
        P.Q = q.copy(); P.maj(); b = buste(P)[:3, :3]; e = [tenir_droite(P, a, b @ coudes[1], epaule), gauche(P, a @ DEUX, b @ coudes[0], epaule, SERRE_G)]
        if max(e) < .001: break
        c = ('Right', 'Left')[int(np.argmax(e))]; d = P.G[BRAS[c][1], :3, 3] - a[:3, 3]; a[:3, 3] += d / np.linalg.norm(d) * max(e) * 1.05
    return max(e)


def porter_court(P, s):
    """au repos et en marchant : l'arme dans la main droite, bras pendant, canon vers l'avant et le sol ; l'autre bras se balance"""
    b = buste(P); w = bras_pendant('Right', 5 + 13 * s, .034 + .02 * max(s, 0), .160); e = tenir_droite(P, b @ feu(w + np.array([.004, -.078, .040]), [.06, -.62 + .20 * s, .78], [0, .78, .62]), b[:3, :3] @ [-.35, .1, -1], .8)
    tg = 5 - 22 * s; w = bras_pendant('Left', tg, .010 + .03 * max(-s, 0)); f = np.radians(tg + 12); return max(e, gauche(P, b @ main_(w, [-.10, -np.cos(f), np.sin(f)], [-.42, .1, 1], 'Left'), b[:3, :3] @ [.42, .1, -1], .8, LIBRE))


def famille_courte(x):
    n = 64; T, Q = jambes('Idle', n); L = []; e = 0
    for f in range(n): P = Pose(T[f], Q[f]); e = max(e, porter_court(P, .10 * np.sin(2 * np.pi * f / n))); lever_tete(P, 10); L.append(P)
    ajoute('repos' + x, L, n / S.duree('Idle'), e=e)
    T, Q = jambes('Walk', 22); L = []; e = 0
    for f in range(22):
        P = Pose(T[f], Q[f])
        for os in ('Spine', 'Chest', 'UpperChest', 'Neck', 'Head'): P.Q[I[os]] = slerp(P.Q[I[os]], S.Q0[I[os]], .5)
        P.maj(); e = max(e, porter_court(P, balancier(P))); lever_tete(P, 4); L.append(P)
    ajoute('marche' + x, L, 22 / S.duree('Walk'), e=e)
    T, Q = jambes('Run', 17); L = []; e = 0
    for f in range(17):
        P = Pose(T[f], Q[f]); s = balancier(P); b = buste(P); e = max(e, tenir_droite(P, b @ feu([-.185 + .015 * s, 1.17 + .035 * s, .215 + .06 * s], [.16, .52, .84]), b[:3, :3] @ [-.6, -.6, -.8], .6)); u = (1 - s) / 2; w = np.array([.285, 1.07, -.06]) * (1 - u) + np.array([.150, 1.20, .27]) * u
        e = max(e, gauche(P, b @ main_(w, np.array([-.15, -.45, .85]) * (1 - u) + np.array([-.45, .55, .75]) * u, [-.3, .8, .4], 'Left'), b[:3, :3] @ [.5, -.35, -1], .7, SERRE_G)); lever_tete(P, 9); L.append(P)
    ajoute('course' + x, L, 17 / S.duree('Run'), e=e)
    for nom, src, n, lv in (('accroupi', 'CrouchIdle', 13, 6), ('acc_marche', 'CrouchWalk', 24, 6)):
        T, Q = jambes(src, n); L = []; e = 0
        for f in range(n): P = Pose(T[f], Q[f]); s = np.sin(2 * np.pi * f / n); e = max(e, deux(P, buste(P) @ feu([-.020, 1.045 + .005 * s, .300], [.02, -.42, .91]))); lever_tete(P, lv); L.append(P)
        ajoute(nom + x, L, n / S.duree(src), e=e)
    Ta, Qa = S.echantillon('CinematicAim', [.3])
    for nom, src, n in (('vise', 'debout_machette', 12), ('vise_marche', 'Walk', 22), ('genou', 'accroupi_arme', 12)):
        T, Q = jambes(src, n); L = []; e = 0
        for f in range(n):
            P = Pose(T[f], Q[f])
            for os in ('Spine', 'Chest', 'UpperChest', 'Neck', 'Head'): P.Q[I[os]] = slerp(P.Q[I[os]], S.Q0[I[os]], .8 if src != 'CinematicAim' else 0)
            P.maj()
            for os, k in (('Neck', .4), ('Head', .6)): g = P.G[I[os], :3, :3].copy(); v = (g @ inv(S.lie[I[os], :3, :3]))[:, 2]; P.rotation_globale(I[os], rot([0, 1, 0], -np.degrees(np.arctan2(v[0], v[2])) * k) @ g)
            lever_tete(P, -2); oe = (P.G[I['Head']] @ inv(S.lie[I['Head']]) @ np.array([-.031, 1.618, .10, 1.]))[:3]; s = 2 * np.pi * f / n; dr = P.G[I['RightUpperArm'], :3, 3]; a = feu([oe[0] + .006, oe[1] - .098 + .003 * np.sin(2 * s), dr[2] + .52], [0, 0, 1]); e = max(e, deux(P, a, ((.75, -1, 0), (-.75, -1, 0)), .15)); L.append(P)
        ajoute(nom + x, L, 22 / S.duree('Walk') if nom == 'vise_marche' else 4., e=e)


# ---------------------------------------------------------------- au sol : couché, ramper, se coucher, se relever
def regard_droit(P, leve=0):
    for os, k in (('Neck', .4), ('Head', .6)): g = P.G[I[os], :3, :3].copy(); v = (g @ inv(S.lie[I[os], :3, :3]))[:, 2]; P.rotation_globale(I[os], rot([0, 1, 0], -np.degrees(np.arctan2(v[0], v[2])) * k) @ g)
    if leve: lever_tete(P, leve)


def famille_sol(x, quoi):
    T, Q = jambes('ProneIdle', 16); L = []; e = 0
    for f in range(16):
        P = Pose(T[f], Q[f]); s = np.sin(2 * np.pi * f / 16); regard_droit(P); h = (P.G[I['Head']] @ inv(S.lie[I['Head']]) @ np.array([-.031, 1.618, .10, 1.]))[:3]
        if quoi == 'fusil': a = P.G[I['Arme']].copy(); d = a[:3, 1]; g = (a @ np.r_[GARDE, 1])[:3]; e = max(e, tenir(P, feu(g + [0, .002 * s, 0], [0, .035, 1], [0, 1, 0]), coudes=([.9, -.6, .1], [-.9, -.6, -.1]), epaule=.2))
        elif quoi == 'court': e = max(e, deux(P, feu([h[0] + .006, h[1] - .085 + .002 * s, h[2] + .37], [0, 0, 1]), ((.9, -.6, 0), (-.9, -.6, 0)), .1))
        else: w = P.G[I['RightHand'], :3, 3]; e = max(e, tenir_droite(P, lame([w[0] + .02, .085, w[2] + .10], [.38, .10, .92], [.92, -.05, -.38]), [-.9, .3, -.2], .1, POING)); P.Q[DOIGTS['Left']] = LIBRE; P.maj()
        L.append(P)
    ajoute('couche' + x, L, 4., e=e)
    n = 28; T, Q = jambes('ProneCrawl', n); L = []; e = 0
    for f in range(n):
        P = Pose(T[f], Q[f]); w = P.G[I['RightHand'], :3, 3].copy(); regard_droit(P)
        if quoi == 'fusil': a = feu([w[0] + .02, max(w[1], .06) + .055, w[2] + .055], [.16, .10, 1], [.62, .78, 0])
        elif quoi == 'court': a = feu([w[0] + .02, max(w[1], .05) + .045, w[2] + .055], [.12, .16, 1], [.35, .93, 0])
        else: a = lame([w[0] + .02, max(w[1], .05) + .030, w[2] + .055], [.34, .10, .94], [.94, -.05, -.34])
        e = max(e, tenir_droite(P, a, None, None, AN.MAINS['Right'] if quoi in ('fusil', 'court') else POING)); P.Q[DOIGTS['Left']] = LIBRE; P.maj(); L.append(P)
    ajoute('rampe' + x, L, n / S.duree('ProneCrawl'), e=e)
    for nom, src, n in (('se_coucher', 'StandToProne', 27), ('se_lever', 'ProneToStand', 35)):
        T, Q = S.echantillon(src, np.linspace(0, S.duree(src), n)); L = []; e = 0
        for f in range(n):
            P = Pose(T[f], Q[f]); a = P.G[I['Arme']].copy(); w = P.G[I['RightHand'], :3, 3].copy(); r = (a @ np.r_[GARDE, 1])[:3]
            if quoi not in ('fusil', 'court'): a = lame(r, a[:3, 1] + [.25, 0, 0], np.cross(a[:3, 1], [0, 1., 0]) * -1 + [0, -.6, 0])
            e = max(e, tenir_droite(P, a, None, None, AN.MAINS['Right'] if quoi in ('fusil', 'court') else POING)); P.Q[DOIGTS['Left']] = LIBRE; P.maj(); L.append(P)
        ajoute(nom + x, L, 20., 0, e)


if __name__ == '__main__':
    famille_courte('_c'); famille_lame('machette', '_m'); famille_lame('couteau', '_k'); coups()
    for x, q in (('', 'fusil'), ('_c', 'court'), ('_m', 'machette'), ('_k', 'couteau')): famille_sol(x, q)
    def avec(c, q): P = Pose(P0.T, P0.Q); P.Q[DOIGTS[c]] = q; return P.maj().G      # pose de modelage avec d'autres doigts : formes de main de la version de près
    np.savez(sys.argv[2], P0_poing=avec('Right', POING), P0_libre=avec('Left', LIBRE), P0_serre=avec('Left', SERRE_G), longues=np.array(list(LONGUES)), reglages=np.array([[l[k] for k in ('y', 'bas', 'crosse', 'vise')] for l in LONGUES.values()]), noms=np.array(S.noms), P0=P0.G, lie=S.lie, clips=np.array(list(CLIPS)), **{'m_' + k: v[0] for k, v in CLIPS.items()}, **{'i_' + k: np.array([v[1], v[2]], float) for k, v in CLIPS.items()}, pere=np.array(S.pere), prise_g=PRISE['Left'], prise_d=PRISE['Right'])
