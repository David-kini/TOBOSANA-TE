"""Animations communes à tous les personnages de la prairie (repère glTF : x gauche, y haut, z devant).
Jambes, bassin et dos viennent des animations du jeu ; le fusil est tenu comme sur l'image de référence : en travers du corps, canon vers le bas
et la gauche, ou épaulé ; les deux bras sont recalculés (deux os) pour que les mains restent exactement sur la poignée et sur le garde-main.
Écrit un .npz : pose de modelage P0 (tronc et jambes au repos, bras tenant le fusil) et, par animation, matrices globales des os.
Usage : python anim.py soldat.glb sortie.npz"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from squelette import Squelette, quat_mat, mat_quat, slerp

S = Squelette(sys.argv[1]); I = S.i; N = len(S.noms)
BRAS = {c: [I[c + x] for x in ('Shoulder', 'UpperArm', 'LowerArm', 'Hand')] for c in ('Left', 'Right')}
DOIGTS = {c: [k for k, n in enumerate(S.noms) if n.startswith(c) and any(d in n for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Little'))] for c in ('Left', 'Right')}
inv = np.linalg.inv
AVANCE = .068                                      # main gauche avancée sur le garde-main (m) : le chargeur reste visible, comme sur l'image


def unit(v): return np.asarray(v, float) / np.linalg.norm(v)
def entre(u, v):                                   # rotation la plus courte de u vers v
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); w = np.cross(u, v); c = float(u @ v); K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def slerp_mat(A, B, u): return quat_mat(slerp(mat_quat(A), mat_quat(B), u))


def rot(axe, deg):
    a = np.radians(deg); x, y, z = np.asarray(axe, float) / np.linalg.norm(axe); c, s = np.cos(a), np.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K


class Pose:
    """pose modifiable : locales T, Q ; G recalculé à la demande"""
    def __init__(s, T, Q): s.T, s.Q = T.copy(), Q.copy(); s.maj()
    def maj(s): s.G = S.directe(s.T, s.Q); return s
    def rotation_globale(s, k, R): s.Q[k] = mat_quat(inv(s.G[S.pere[k], :3, :3]) @ R); s.maj()
    def bras(s, cote, main, coude=None, epaule=None):
        """amène la main (matrice globale 4x4) ; coude : direction souhaitée du coude ; epaule : part de la clavicule ramenée au repos"""
        cl, ha, av, ma = BRAS[cote]
        if epaule: s.Q[cl] = slerp(s.Q[cl], S.Q0[cl], epaule); s.maj()
        c0 = s.G[av, :3, 3].copy(); A = s.G[ha, :3, 3].copy(); L1 = np.linalg.norm(s.G[av, :3, 3] - A); L2 = np.linalg.norm(s.G[ma, :3, 3] - s.G[av, :3, 3])
        d = main[:3, 3] - A; D = np.linalg.norm(d); D2 = min(D, (L1 + L2) * .997); d /= D; x = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2); h = np.sqrt(max(0, L1 * L1 - x * x))
        p = (c0 - A) if coude is None else np.asarray(coude, float); p = p - d * (p @ d); p /= np.linalg.norm(p); C = A + d * x + p * h
        s.rotation_globale(ha, entre(s.G[av, :3, 3] - A, C - A) @ s.G[ha, :3, :3])
        s.rotation_globale(av, entre(s.G[ma, :3, 3] - s.G[av, :3, 3], A + d * D2 - s.G[av, :3, 3]) @ s.G[av, :3, :3])
        # l'avant-bras tourne à moitié avec la main (poignet moins vrillé) : angle autour de son axe entre l'orientation voulue et celle du repos
        ax = unit(A + d * D2 - s.G[av, :3, 3]); Rr = s.G[av, :3, :3] @ quat_mat(S.Q0[ma]); m = main[:3, :3] @ inv(Rr); q = mat_quat(m); t = 2 * np.arctan2(q[:3] @ ax, q[3]); t = (t + np.pi) % (2 * np.pi) - np.pi
        s.rotation_globale(av, rot(ax, np.degrees(t) * .5) @ s.G[av, :3, :3])
        s.rotation_globale(ma, main[:3, :3]); return max(0, D - (L1 + L2) * .997)


def echantillons(nom, nb, d=None): d = d or S.duree(nom); return S.echantillon(nom, np.arange(nb) * d / nb)

# ---- prise du fusil : mains par rapport à l'os « Arme » (y : canon, z : haut, x : droite), doigts refermés
T, Q = S.echantillon('Walk', [0.0]); G = S.directe(T, Q)[0]; GA = G[I['Arme']]
PRISE = {c: inv(GA) @ G[I[c + 'Hand']] for c in ('Left', 'Right')}; PRISE['Left'] = PRISE['Left'].copy(); PRISE['Left'][1, 3] += AVANCE
MAINS = {c: Q[0, DOIGTS[c]] for c in ('Left', 'Right')}


def tenir(P, arme, coudes=(None, None), epaule=.75):
    """place le fusil (matrice globale) et les deux mains dessus"""
    k = I['Arme']; arme = arme.copy(); q0 = P.Q.copy()
    for _ in range(6):                             # bras trop court : le fusil se rapproche un peu du corps
        P.Q = q0.copy(); R = inv(S.dessus if S.pere[k] < 0 else P.G[S.pere[k]]) @ arme; P.T[k] = R[:3, 3]; P.Q[k] = mat_quat(R[:3, :3]); P.maj()
        e = [P.bras(c, arme @ PRISE[c], co, epaule) for c, co in zip(('Left', 'Right'), coudes)]
        if max(e) < .001: break
        c = ('Left', 'Right')[int(np.argmax(e))]; d = P.G[BRAS[c][1], :3, 3] - (arme @ PRISE[c])[:3, 3]; arme[:3, 3] += d / np.linalg.norm(d) * max(e) * 1.05
    for c in ('Left', 'Right'): P.Q[DOIGTS[c]] = MAINS[c]
    P.maj(); return max(e)


def relatif(nom, u, os='UpperChest'):
    T, Q = S.echantillon(nom, [S.duree(nom) * u]); G = S.directe(T, Q)[0]; return inv(G[I[os]]) @ G[I['Arme']], T[0], Q[0]

# ---- tenue de repos : celle de la marche, moyenne sur un cycle, par rapport au haut du buste
def moyenne(nom):
    T, Q = echantillons(nom, 16); G = S.directe(T, Q); R = inv(G[:, I['UpperChest']]) @ G[:, I['Arme']]; m = np.eye(4); u, _, v = np.linalg.svd(R[:, :3, :3].mean(0)); m[:3, :3] = u @ v; m[:3, 3] = R[:, :3, 3].mean(0)
    q = Q[0].copy()
    for k in range(N): q[k] = slerp(q[k], q[k], 0.) if k not in sum(BRAS.values(), []) else (lambda a: a / np.linalg.norm(a))(sum(x * np.sign(x @ Q[0, k]) for x in Q[:, k]))
    return m, q
PORT, QPORT = moyenne('Walk')
# comme sur l'image : fusil un peu plus couché et remonté, le bras gauche reste bien plié
_g = S.lie[I['UpperChest']]; _a = _g @ PORT; _c = _a @ np.array([0, .33, -.05, 1.]); _r = np.eye(4); _r[:3, :3] = rot([0, 1, 0], 7) @ rot([0, 0, 1], 9); _d = np.eye(4); _d[:3, 3] = _c[:3] + [-.045, .030, .012]; _e = np.eye(4); _e[:3, 3] = -_c[:3]
PORT = inv(_g) @ _d @ _r @ _e @ _a
# au repos, sur l'image, le canon descend plus (environ 40 degrés) : le fusil tourne autour de la poignée, la main gauche plus bas, l'épaule gauche relâchée
_r2 = np.eye(4); _r2[:3, :3] = rot([0, 0, 1], -14); _p = (_g @ PORT @ PRISE['Right'])[:3, 3]; _d2 = np.eye(4); _d2[:3, 3] = _p + [0, -.012, .004]; _e2 = np.eye(4); _e2[:3, 3] = -_p
PORT_REPOS = inv(_g) @ _d2 @ _r2 @ _e2 @ _g @ PORT
CLIPS = {}; ecart = 0


def ajouter(nom, poses, ips, boucle=1):
    global ecart
    CLIPS[nom] = (np.stack([p.G for p in poses]), ips, boucle); print('%-12s %3d images à %.2f i/s, écart des mains %.4f m' % (nom, len(poses), ips, ecart)); ecart = 0


def bras_de(P, q):
    for c in ('Left', 'Right'):
        for k in BRAS[c]: P.Q[k] = q[k]
    P.maj()

def lever_tete(P, deg):
    """le regard porte au loin, comme sur l'image, au lieu de tomber vers le sol"""
    f = (P.G[I['Head'], :3, :3] @ inv(S.lie[I['Head'], :3, :3]))[:, 2]; axe = np.cross([0, 1., 0], f)      # axe des oreilles, à plat
    for os, k in (('Neck', .4), ('Head', .6)):
        g = P.G[I[os], :3, :3].copy(); P.rotation_globale(I[os], rot(axe, -deg * k) @ g)


# attente : jambes écartées et respiration de l'animation d'attente, fusil en travers
n = 64; T, Q = echantillons('Idle', n); poses = []
for f in range(n):
    P = Pose(T[f], Q[f]); bras_de(P, QPORT); ph = 2 * np.pi * f / n
    m = PORT_REPOS.copy(); m[:3, 3] += [.004 * np.sin(ph), .006 * np.sin(2 * ph), 0]; m[:3, :3] = m[:3, :3] @ rot([1, 0, 0], 1.6 * np.sin(ph + .6)) @ rot([0, 0, 1], 1.2 * np.sin(2 * ph))
    ecart = max(ecart, tenir(P, P.G[I['UpperChest']] @ m)); lever_tete(P, 10); poses.append(P)
ajouter('repos', poses, n / S.duree('Idle'))

# marche, course, accroupi : fusil et bras des animations du jeu, main gauche avancée, épaules relâchées
for nom, src, n, leve in (('marche', 'Walk', 22, 4), ('course', 'Run', 17, 9), ('accroupi', 'CrouchIdle', 13, 6), ('acc_marche', 'CrouchWalk', 24, 6)):
    T, Q = echantillons(src, n); poses = []
    for f in range(n): P = Pose(T[f], Q[f]); ecart = max(ecart, tenir(P, P.G[I['Arme']].copy(), epaule=.6)); lever_tete(P, leve); poses.append(P)
    ajouter(nom, poses, n / S.duree(src))

# visée : crosse à l'épaule droite, oeil dans l'axe des organes de visée, tête un peu penchée sur la crosse
def viser(P, tang=0., baisse=0.):
    uc = P.G[I['UpperChest']]; dr = P.G[I['RightUpperArm'], :3, 3]
    for os, k in (('Neck', .45), ('Head', .55)):   # tête : face à la cible, inclinée vers la crosse
        g = P.G[I[os], :3, :3]; P.rotation_globale(I[os], rot([0, 0, 1], 11 * k) @ rot([1, 0, 0], 7 * k) @ g)
    oeil = P.G[I['Head']] @ inv(S.lie[I['Head']]) @ np.array([-.031, 1.618, .10, 1.]); R = np.stack([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], 1).astype(float)   # canon devant, dessus vers le haut
    A = np.eye(4); A[:3, :3] = rot([1, 0, 0], -tang) @ R; A[:3, 3] = [oeil[0], oeil[1] - .012 - baisse, dr[2] + .098]
    A[1, 3] -= .046                                # hauteur des organes de visée au-dessus de l'origine de l'arme
    return A
for nom, src, n, ips in (('vise', 'CinematicAim', 11, None), ('vise_marche', 'Walk', 22, None), ('genou', 'accroupi_arme', 12, None)):
    T, Q = echantillons(src, n); Ta, Qa = S.echantillon('CinematicAim', [.3]); poses = []
    for f in range(n):
        P = Pose(T[f], Q[f]); 
        if src != 'CinematicAim':
            for k in (I['Neck'], I['Head']): P.Q[k] = Qa[0, k]
            if nom == 'vise_marche':               # dos de la visée (de trois quarts) sur les jambes de la marche
                for os in ('Spine', 'Chest', 'UpperChest'): P.Q[I[os]] = Qa[0, I[os]]
                P.maj(); P.rotation_globale(I['Spine'], slerp_mat(P.G[I['Spine'], :3, :3], S.directe(Ta, Qa)[0, I['Spine'], :3, :3], .8))
            bras_de(P, Qa[0])
            for os in ('Neck', 'Head'):            # la tête regarde droit devant, quel que soit le dos
                P.rotation_globale(I[os], S.directe(Ta, Qa)[0, I[os], :3, :3] if os == 'Head' else P.G[I[os], :3, :3])
        A = viser(P); ph = 2 * np.pi * f / n; A[:3, 3] += [.002 * np.sin(ph), .003 * np.sin(2 * ph), 0]
        ecart = max(ecart, tenir(P, A, coudes=([.35, -1, .1], [-.75, -.75, -.25]), epaule=.35)); poses.append(P)
    ajouter(nom, poses, n / S.duree(src))

# ---- pose de modelage : tout au repos sauf les bras, dégagés du corps (15 à 20 degrés), coudes pliés, mains tournées comme sur le fusil
P0 = Pose(S.T0, S.Q0); bras_de(P0, QPORT); tenir(P0, P0.G[I['UpperChest']] @ PORT)
for c, sg in (('Left', 1), ('Right', -1)):
    cl, ha, av, ma = BRAS[c]; P0.Q[cl] = slerp(P0.Q[cl], S.Q0[cl], .85); P0.maj(); g = P0.G.copy()
    P0.rotation_globale(ha, entre(g[av, :3, 3] - g[ha, :3, 3], np.array([sg * .40, -.90, .16])) @ g[ha, :3, :3]); g = P0.G.copy()
    P0.rotation_globale(av, entre(g[ma, :3, 3] - g[av, :3, 3], np.array([-sg * .12, -.26, .95])) @ g[av, :3, :3])
np.savez(sys.argv[2], noms=np.array(S.noms), P0=P0.G, lie=S.lie, clips=np.array(list(CLIPS)), **{'m_' + k: v[0] for k, v in CLIPS.items()}, **{'i_' + k: np.array([v[1], v[2]], float) for k, v in CLIPS.items()}, pere=np.array(S.pere), prise_g=PRISE['Left'], prise_d=PRISE['Right'])
