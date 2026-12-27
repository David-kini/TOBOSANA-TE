"""Gestes des soldats de la prairie pour les missions du jeu PSP (27/12).
Les gestes de la prairie (anim.npz : attente, marche, course, visée, genou à terre, machette) sont repris tels quels ; ceux qui manquent au jeu sont
faits ici avec les mêmes outils (la main reste exactement sur la poignée) : touché, mort, changement d'arme, recul du tir, coups de machette au rythme du jeu.
Usage : gestes_jeu.py soldat.glb anim.npz sortie.npz"""
import sys, os
ICI = os.path.dirname(os.path.abspath(__file__)); PR = os.path.join(ICI, '..', '..', 'prairie', 'outils', 'persos'); sys.path.insert(0, os.path.abspath(PR))
GLB, ANIM, SORTIE = sys.argv[1:4]; sys.argv = ['anim.py', GLB, SORTIE + '.tmp.npz']
import numpy as np
from gestes import *
import gestes as GE, anim as AN, os
os.remove(SORTIE + '.tmp.npz')
Z = np.load(ANIM); R = {}                                    # nom dans le jeu : (matrices globales, images par seconde, boucle)
MORT, IPS = 3.34, 15                                         # au-delà, le corps ne bouge plus


def garder(nom, L, ips, boucle, e=0): R[nom] = (np.stack([p.G for p in L]), ips, boucle); print('%-16s %3d images à %.2f i/s, écart des mains %.4f m' % (nom, len(L), ips, e))
def reprendre(nom, src): R[nom] = (Z['m_' + src], float(Z['i_' + src][0]), int(Z['i_' + src][1])); print('%-16s %3d images à %.2f i/s (prairie : %s)' % (nom, len(R[nom][0]), R[nom][1], src))
def instants(src, duree=None, ips=IPS): d = min(duree or 99, S.duree(src)); n = int(round(d * ips)) + 1; return S.echantillon(src, np.linspace(0, d, n)), n


def phase(m):
    """image où le pied gauche passe devant : sert à accorder la marche debout et la marche accroupie"""
    z = m[:, I['LeftFoot'], 2, 3] - m[:, I['RightFoot'], 2, 3]; return int(np.argmax(z))


# ---------------------------------------------------------------- fusil
for a, b in (('arme', 'repos'), ('marche', 'marche'), ('course', 'course'), ('tir', 'vise'), ('bas_arme', 'accroupi'), ('bas_marche', 'acc_marche'), ('bas_tir', 'genou')): reprendre(a, b)
m, i, b = R['bas_marche']; R['bas_marche'] = (np.roll(m, round(phase(R['marche'][0]) / len(R['marche'][0]) * len(m)) - phase(m), 0), i, b)

(T, Q), n = instants('debout_changer_arme'); L = []; e = 0
for f in range(n): P = Pose(T[f], Q[f]); e = max(e, tenir_droite(P, P.G[I['Arme']].copy(), None, None, AN.MAINS['Right'])); L.append(P)
garder('changer', L, IPS, 0, e)

(T, Q), n = instants('HitReaction'); L = []; e = 0
for f in range(n): P = Pose(T[f], Q[f]); e = max(e, tenir(P, P.G[I['Arme']].copy(), epaule=.6)); L.append(P)
garder('touche', L, IPS, 0, e)


# ---- la chute. Dans l'animation d'origine, le corps finit à plat ventre, mais les mains et l'arme passent sous la terre : ici le gilet repose sur le sol,
# le bras droit part devant avec l'arme couchée à côté de lui, la main gauche tombe à plat près de la tête
def monte(a, b, t): u = np.clip((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def relever(P, t, h=.085):
    """le gilet et ses poches sont épais : le bassin remonte, les pieds restent posés, le visage descend"""
    k = monte(2.25, 2.62, t)
    if k > 0:
        pieds = {c: P.G[I[c + 'Foot']].copy() for c in ('Left', 'Right')}; b = I['Hips']; P.T[b] += inv((S.dessus if S.pere[b] < 0 else P.G[S.pere[b]])[:3, :3]) @ [0, h * k, 0]; P.maj()
        for c, m in pieds.items(): m[1, 3] -= .035 * k; jambe(P, c, m)
        lever_tete(P, -13 * k)
def reperes():
    """le corps au sol : tête, épaule droite, direction de la tête, côté droit (à plat)"""
    (T, Q), n = instants('Death', MORT); P = Pose(T[-1], Q[-1]); relever(P, MORT); H = P.G[I['Head'], :3, 3]; u = H - P.G[I['Chest'], :3, 3]; u[1] = 0; u = unit(u); return H * [1, 0, 1], P.G[I['RightUpperArm'], :3, 3] * [1, 0, 1], u, np.array([-u[2], 0, u[0]])
TETE, EPAULE, HAUT, COTE = reperes(); Y = np.array([0, 1., 0])
SOL_G = main_(TETE - COTE * .235 + HAUT * .075 + Y * .040, HAUT * .85 + COTE * .30 - Y * .06, COTE - Y * .12, 'Left')
SOL_AK = feu(EPAULE + HAUT * .340 + COTE * .150 + Y * .058, HAUT + COTE * .10 - Y * .02, -COTE + Y * .10)
SOL_LAME = lame(EPAULE + HAUT * .330 + COTE * .165 + Y * .050, HAUT * .80 - COTE * .60 - Y * .02, HAUT * .60 + COTE * .80)
def entre_mat(A, B, k): M = np.eye(4); M[:3, :3] = slerp_mat(A[:3, :3], B[:3, :3], k); M[:3, 3] = A[:3, 3] * (1 - k) + B[:3, 3] * k; return M
def coude_vers(P, c, but, k): a = unit(P.G[I[c + 'LowerArm'], :3, 3] - P.G[I[c + 'UpperArm'], :3, 3]); return a * (1 - k) + np.asarray(but) * k
def bras_au_sol(P, t, arme, sol, main_g, q_g, q_d):
    """du geste en cours (arme, main gauche) à la position au sol"""
    k, g = monte(1.90, 2.56, t), monte(1.90, 2.50, t); a = coude_vers(P, 'Right', COTE - Y * .25 - HAUT * .1, k); b = coude_vers(P, 'Left', -COTE - Y * .25, g)
    e = tenir_droite(P, entre_mat(arme, sol, k), a, .6 * (1 - k), q_d); return max(e, gauche(P, entre_mat(main_g, SOL_G, g), b, .6 * (1 - g), slerp(q_g, LIBRE, g)))


(T, Q), n = instants('Death', MORT); L = []; e = 0
for f in range(n):
    P = Pose(T[f], Q[f]); t = f / IPS; relever(P, t)
    if t < 1.85: e = max(e, tenir(P, P.G[I['Arme']].copy(), epaule=.6))
    else: a = P.G[I['Arme']].copy(); e = max(e, bras_au_sol(P, t, a, SOL_AK, a @ PRISE['Left'], AN.MAINS['Left'], AN.MAINS['Right']))
    L.append(P)
garder('mort', L, IPS, 0, e)


def recul(P, a, buste_=2.4, arriere=.026, leve=2.6):
    """la même visée au moment du coup : l'épaule encaisse, le canon se lève"""
    for os_ in ('Spine', 'Chest', 'UpperChest'): P.rotation_globale(I[os_], rot([1, 0, 0], -buste_ / 3) @ P.G[I[os_], :3, :3])
    a = a.copy(); c = a[:3, 3] + a[:3, :3] @ np.array([0, -.10, 0]); r = rot(a[:3, 0], leve); a[:3, :3] = r @ a[:3, :3]; a[:3, 3] = c + r @ (a[:3, 3] - c) - a[:3, 1] * arriere + np.array([0, .004, 0]); return a


def pose_de(m):
    """pose modifiable à partir de matrices globales"""
    T, Q = np.zeros((N, 3)), np.zeros((N, 4))
    for k in range(N): l = inv(S.dessus if S.pere[k] < 0 else m[S.pere[k]]) @ m[k]; T[k] = l[:3, 3]; Q[k] = mat_quat(droit(l[:3, :3]))
    return Pose(T, Q)


for nom, src in (('recul', 'tir'), ('bas_recul', 'bas_tir')):
    P = pose_de(R[src][0][0]); a = recul(P, P.G[I['Arme']]); garder(nom, [P], 10, 0, tenir(P, a, coudes=([.35, -1, .1], [-.75, -.75, -.25]), epaule=.2))

# touché, un genou à terre : le buste de « touché » sur les jambes de la visée à genou
def touche_bas(base, prise):
    (T, Q), n = instants('HitReaction'); L = []; e = 0; g = pose_de(base); G0 = S.directe(T[:1], Q[:1])[0]; C = S.directe(T, Q)
    for f in range(n):
        P = Pose(g.T, g.Q); f1 = min(1, (n - 1 - f) / 4)
        for os_ in ('Spine', 'Chest', 'UpperChest', 'Neck', 'Head'):
            k = I[os_]; d = mat_quat(C[f, k, :3, :3] @ inv(G0[k, :3, :3])); d = slerp(np.array([0, 0, 0, 1.]), d, .8 * f1); P.rotation_globale(k, quat_mat(d) @ g.G[k, :3, :3])
        e = max(e, prise(P, buste(P) @ inv(buste(g)))); L.append(P)
    return L, e
g0 = R['bas_tir'][0][0]; L, e = touche_bas(g0, lambda P, b: tenir(P, b @ g0[I['Arme']], coudes=([.35, -1, .1], [-.75, -.75, -.25]), epaule=.35)); garder('bas_touche', L, IPS, 0, e)

# ---------------------------------------------------------------- machette
for a, b in (('m_arme', 'vise_m'), ('m_calme', 'repos_m'), ('m_marche', 'marche_m'), ('m_course', 'course_m'), ('m_bas_arme', 'genou_m')): reprendre(a, b)
# les coups de la prairie au rythme du jeu (src/machette.c) : il lève le bras jusqu'à 0,40 s, la lame touche à 0,47 s, il se remet en garde ; 1,0 s en tout
CLES = {'coup_d_m': (0, .33, .47, .55, .68, 1.0), 'coup_h_m': (0, .34, .47, .55, .68, 1.0), 'coup_g_m': (0, .33, .47, .55, .68, 1.0)}; anciens = dict(GE.COUPS); GE.COUPS.clear()
for nom, t in CLES.items():
    q, c = anciens[nom]; assert len(c) == len(t), (nom, len(c)); GE.COUPS[nom] = (q, [(u, *x[1:]) for u, x in zip(t, c)])
AN.CLIPS.clear(); coups(30)
for a, b in (('m_coup', 'coup_d_m'), ('m_coup2', 'coup_h_m'), ('m_coup3', 'coup_g_m')): R[a] = (AN.CLIPS[b][0][:-1], 30, 1)          # première et dernière images identiques : un tour d'une seconde, comme mach_coup

ETATS = {'garde': (GARDES['machette'][0], GARDES['machette'][1]),        # repère du buste au repos : (poing, lame, tranchant), (main gauche, doigts, pouce)
         'pend': (([-.345, .985, .080], [.12, -.62, .78], [.10, -.78, -.62]), ([.335, .960, .060], [.02, -.98, .18], [-.42, .1, 1]))}
def bras_etat(P, k):
    """bras entre deux états : k = {état: part} ; les bras suivent le buste"""
    b = buste(P); s = sum(k.values()); p, d, t = (sum(np.array(ETATS[n][0][j], float) * v for n, v in k.items()) / s for j in range(3)); g, f, z = (sum(np.array(ETATS[n][1][j], float) * v for n, v in k.items()) / s for j in range(3))
    e = tenir_droite(P, b @ lame(p, d, t), b[:3, :3] @ [-.8, -.5, -.3], .5, POING); return max(e, gauche(P, b @ main_(g, f, z, 'Left'), b[:3, :3] @ [.8, -.5, -.3], .5, LIBRE))
def parts(t, cles):
    k = [c[0] for c in cles]; i = int(np.clip(np.searchsorted(k, t, side='right') - 1, 0, len(k) - 2)); u = np.clip((t - k[i]) / (k[i + 1] - k[i]), 0, 1); u = u * u * (3 - 2 * u); r = {}
    for n, v in ((cles[i][1], 1 - u), (cles[i + 1][1], u)): r[n] = r.get(n, 0) + v
    return r
for nom, src, d, cles in (('m_touche', 'HitReaction', None, [(0, 'garde'), (.30, 'pend'), (.70, 'pend'), (1.10, 'garde')]), ('m_mort', 'Death', MORT, [(0, 'garde'), (.55, 'pend'), (9, 'pend')])):
    (T, Q), n = instants(src, d); L = []; e = 0
    for f in range(n):
        P = Pose(T[f], Q[f]); t = f / IPS
        if d: relever(P, t)
        r = bras_etat(P, parts(t, cles))
        if d and t > 1.85: r = bras_au_sol(P, t, P.G[I['Arme']].copy(), SOL_LAME, P.G[I['LeftHand']].copy(), LIBRE, POING)
        e = max(e, r); L.append(P)
    garder(nom, L, IPS, 0, e)

# ---------------------------------------------------------------- à moto et à la mitrailleuse (les mains gardent la forme de la prise du fusil : poing droit, main gauche refermée)
BARRE_G = np.array([0, .553, -.021]); PI_G = PRISE['Left']            # main gauche : une barre fine posée dans la paume, là où passe le garde-main
def poing_droit(c, axe, devant): return lame(c, axe, devant) @ DR     # c : centre du poing, axe : vers le pouce, devant : vers les phalanges
def poing_gauche(c, axe, devant): y = n_(axe); z = np.asarray(devant, float); z = n_(z - y * (z @ y)); M = np.stack([np.cross(y, z), y, z], 1); return m4(M, np.asarray(c, float) - M @ BARRE_G) @ PI_G
def bassin(P, p, M): b = I['Hips']; g = S.dessus if S.pere[b] < 0 else P.G[S.pere[b]]; r = inv(g) @ m4(M @ S.lie[b, :3, :3], p); P.T[b] = r[:3, 3]; P.Q[b] = mat_quat(droit(r[:3, :3])); P.maj()
def pencher(P, deg, cap=0.):
    for os_ in ('Spine', 'Chest', 'UpperChest'): P.rotation_globale(I[os_], rot([0, 1, 0], cap / 3) @ rot([1, 0, 0], deg / 3) @ P.G[I[os_], :3, :3])
def regard(P, tang=0.):
    """la tête droite, les yeux vers l'avant"""
    for os_, k in (('Neck', .5), ('Head', 1.)): P.rotation_globale(I[os_], slerp_mat(P.G[I[os_], :3, :3], rot([1, 0, 0], tang) @ S.lie[I[os_], :3, :3], k))
def genou(P, c, cuisse, ecart_, pied, bout=0., ouvre=0.):
    """jambe pliée : cuisse levée vers l'avant, puis le pied à sa place"""
    sg = 1 if c == 'Left' else -1; P.rotation_globale(I[c + 'UpperLeg'], rot([0, 1, 0], sg * ecart_) @ rot([1, 0, 0], -cuisse) @ P.G[I[c + 'UpperLeg'], :3, :3]); P.rotation_globale(I[c + 'LowerLeg'], rot([1, 0, 0], cuisse) @ P.G[I[c + 'LowerLeg'], :3, :3])
    jambe(P, c, m4(rot([0, 1, 0], sg * ouvre) @ rot([1, 0, 0], bout) @ S.lie[I[c + 'Foot'], :3, :3], pied))
def arme_a(P, M): k = I['Arme']; r = inv(S.dessus if S.pere[k] < 0 else P.G[S.pere[k]]) @ M; P.T[k] = r[:3, 3]; P.Q[k] = mat_quat(droit(r[:3, :3])); P.maj()
_d = n_([.62, .78, 0]); DOS = feu([-.150, 1.100, -.232], _d, [-.78, .62, .0])          # l'AK en travers du dos, canon au-dessus de l'épaule gauche


def pilote(u=0.):
    """assis sur la Honda : selle, poignées et repose-pieds relevés sur la moto (outils/blender/moto_m23.py) ; u : amortisseurs, -1..1"""
    P = Pose(S.T0, S.Q0); bassin(P, [0, .940 + .008 * u, -.280], rot([1, 0, 0], 12)); pencher(P, 22 + 1.2 * u); e = 0
    for c, sg in (('Left', 1), ('Right', -1)): genou(P, c, 72, 14, [sg * .235, .400, -.115], 8, 7)
    e = max(e, P.bras('Right', poing_droit([-.345, 1.076, .262], [.877, -.05, .477], [-.40, -.42, .90]), [-.80, -.50, -.30], .4), P.bras('Left', poing_gauche([.345, 1.090, .260], [-.875, -.06, .48], [.40, -.42, .90]), [.80, -.50, -.30], .4)); regard(P, 5 - 1.5 * u); arme_a(P, buste(P) @ DOS); return P, e


L = []; e = 0
for f in range(12): P, d = pilote(np.sin(4 * np.pi * f / 12) * (1 if f < 6 else .7)); e = max(e, d); L.append(P)
garder('moto', L, 12, 1, e)

# la chute : la moto se couche à droite (mêmes instants que « Chute » de honda.mkm), il lâche le guidon, passe par-dessus et finit à plat ventre à côté d'elle
COUCHE = PchipInterpolator(np.array([1, 6, 12, 17, 20, 23, 27, 40]) / 24 - 1 / 24, [0, 6, 30, 68, 84, 78, 82, 82])
A0, _ = pilote(); B0 = pose_de(R['mort'][0][-1]); hb = B0.G[I['Hips']].copy(); cap = np.degrees(np.arctan2(HAUT[0], HAUT[2])); but = rot([0, 1, 0], -34 - cap)
B0.bras('Right', main_(TETE + COTE * .330 - HAUT * .180 + Y * .040, HAUT * .75 + COTE * .55 - Y * .06, -COTE * .8 + HAUT * .5 - Y * .1, 'Right'), COTE - HAUT * .3, .4)
def chute(t):
    k = monte(.36, 1.12, t); P = Pose(S.T0, S.Q0)                      # part du corps au sol dans la pose
    for b in range(N):
        if S.noms[b] not in ('Root', 'Hips', 'Arme'): P.T[b] = A0.T[b] * (1 - k) + B0.T[b] * k; P.Q[b] = slerp(A0.Q[b], B0.Q[b], k)
    r = rot([0, 0, 1], float(COUCHE(t)) * .92); a = A0.G[I['Hips']]; assis = r @ a[:3, 3]; sol = np.array([-1.62, hb[1, 3], .92]); g = monte(.42, 1.42, t); s = monte(.42, .98, t); p = assis * (1 - g) + sol * g
    p[1] = assis[1] * (1 - s) + sol[1] * s + .10 * np.sin(np.pi * np.clip((t - .42) / .56, 0, 1)); m = slerp_mat(r @ a[:3, :3], but @ hb[:3, :3], monte(.40, 1.05, t)); b = I['Hips']; q = inv(P.G[S.pere[b]]) @ m4(m, p); P.T[b] = q[:3, 3]; P.Q[b] = mat_quat(droit(q[:3, :3])); P.maj()
    if t < .46:                                                         # il tient encore le guidon, qui se couche avec la moto
        l = 1 - monte(.34, .46, t); G = {c: A0.G[I[c + 'Hand']].copy() for c in ('Left', 'Right')}
        for c, m in G.items(): m = m4(r, [0, 0, 0]) @ m; h = P.G[I[c + 'Hand']]; P.bras(c, m4(slerp_mat(h[:3, :3], m[:3, :3], l), h[:3, 3] * (1 - l) + m[:3, 3] * l), None, .2)
    arme_a(P, buste(P) @ DOS); return P
garder('moto_chute', [chute(f / 16) for f in range(25)], 16, 0)


def mitrailleur(ph, tremble=0., pres=0):
    """debout derrière l'affût du pick-up, une main sur chaque poignée (mitrailleuse.mkm : poignées à 1,14 m du plancher, 16 cm devant lui) ;
    pres : collé aux poignées, quand la mitrailleuse est tournée sur le côté (la benne n'a que 70 cm de chaque côté du pied de l'affût)"""
    P = Pose(S.T0, S.Q0); s = np.sin(ph); bassin(P, [0, (.905 if pres else .890) + .004 * s, (-.050 if pres else -.200) - .006 * tremble], rot([1, 0, 0], -3 if pres else 6)); pencher(P, (1 if pres else 10) + .8 * s + 2.2 * tremble); e = 0
    for c, sg, z, o in (('Left', 1, .070 if pres else -.060, 8), ('Right', -1, -.150 if pres else -.360, 24)): genou(P, c, 16, 8, [sg * .165, .085, z], 0, o)
    e = max(P.bras('Right', poing_droit([-.079, 1.135, .150], [-.02, 1, .02], [.22, 0, 1]), [-.95, -.60, -.55], .3), P.bras('Left', poing_gauche([.079, 1.135, .150], [.02, 1, .02], [-.42, 0, 1]), [.95, -.60, -.55], .3)); regard(P, 7 - 1.4 * tremble); arme_a(P, buste(P) @ DOS); return P, e
for x, pres in (('', 0), ('_p', 1)):
    L = []; e = 0
    for f in range(8): P, d = mitrailleur(2 * np.pi * f / 8, 0, pres); e = max(e, d); L.append(P)
    garder('mitr' + x, L, 3, 1, e); L = []; e = 0
    for f in range(4): P, d = mitrailleur(0, (0, 1, .25, .8)[f], pres); e = max(e, d); L.append(P)
    garder('mitr_tir' + x, L, 18, 1, e)

a = R['tir'][0][0][I['Arme']]; b = R['bas_tir'][0][0][I['Arme']]; lm = S.lie[I['Arme'], :3, :3]
print('bouche du canon debout', np.round((a @ [.0, .64, .0, 1])[:3], 3), 'un genou à terre', np.round((b @ [.0, .64, .0, 1])[:3], 3)); print('pose de repos : canon', np.round(lm @ [0, 1, 0], 3), 'lame', np.round(lm @ AXE, 3))
np.savez(SORTIE, noms=np.array(S.noms), clips=np.array(list(R)), **{'m_' + k: v[0] for k, v in R.items()}, **{'i_' + k: np.array([v[1], v[2]], float) for k, v in R.items()}); print('images', sum(len(v[0]) for v in R.values()))
