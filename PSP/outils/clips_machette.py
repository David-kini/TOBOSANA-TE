#!/usr/bin/env python3
"""MAKILA PSP - animations du combattant M23 à la machette (23/12).
Ajoute au .glb (squelette du soldat v9/v10, machette déjà greffée par greffer_arme.mjs mode « machette ») quatre clips :
  mach_attente  garde, machette tenue devant (clip d'origine debout_machette, raccourci)
  mach_marche   jambes de debout_marche, bras droit de debout_machette
  mach_course   jambes de debout_course, machette levée au-dessus de l'épaule, bras gauche qui balance
  mach_coup     0 à 0,40 s : il arme le bras ; 0,40 à 0,55 s : le coup part ; ensuite il se remet en garde (1,0 s)
Les clips d'origine ne changent pas. Usage : clips_machette.py entree.glb sortie.glb"""
import numpy as np
from anim_glb import *

EP, BR, AV, MA, ARME = (ID[x] for x in ('RightShoulder', 'RightUpperArm', 'RightLowerArm', 'RightHand', 'Arme'))
G = [ID[x] for x in ('LeftShoulder', 'LeftUpperArm', 'LeftLowerArm', 'LeftHand')]
DOIGTS = [i for i, x in enumerate(N) if any(d in x.get('name', '') for d in ('Index', 'Middle', 'Ring', 'Little', 'Thumb'))]
GARDE = pistes('debout_machette'); ref = pose(GARDE, 0)
Tm, Rm = monde(ref, MA); Ta, Ra = monde(ref, ARME); ACC = (Rm.T @ (Ta - Tm), Rm.T @ Ra)   # la machette dans la main
fus = N[ID['Fusil']]; pts = np.concatenate([lire(q['attributes']['POSITION']) for q in J['meshes'][fus['mesh']]['primitives']])
Tf, Rf = monde(ref, ID['Fusil']); pts = pts @ Rf.T + Tf; bout = pts[np.argmax(((pts - Tm) ** 2).sum(1))]
LAME = Rm.T @ norme(bout - Tm)   # direction de la lame, dans la main

RD, RG = membre(ref, (BR, AV, MA)), membre(ref, G[1:])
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
PIED = lambda p: monde(p, ID['LeftFoot'])[0][2] - monde(p, ID['RightFoot'])[0][2]
def f_attente(t):
    p = pose(GARDE, t); finir(p); return p
def f_marche(t, P=pistes('debout_marche')):
    p = pose(P, t); mains(p); s = PIED(p)
    bras(p, (BR, AV, MA), RD, 12 + 14 * s, 62, -14, 95 + 10 * s, LAME); bras(p, G[1:], RG, 5 - 40 * s, 25, 10); finir(p); return p
def f_course(t, P=pistes('debout_course')):
    p = pose(P, t); mains(p); s = PIED(p)   # s : écart des pieds en mètres (le bras gauche part à l'opposé du pied gauche)
    bras(p, (BR, AV, MA), RD, 118 + 9 * s, 78 - 6 * s, -26, 172 + 10 * s, LAME); bras(p, G[1:], RG, 8 - 45 * s, 75, 14); finir(p); return p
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
    bras(p, (BR, AV, MA), RD, e, c, k, l, LAME, rot('y', tour * 0.8)); bras(p, G[1:], RG, 20 + tour * -0.6, 60, 16); finir(p); return p

anim = {i for i, _ in GARDE}
clip('mach_attente', f_attente, 1.0, anim); clip('mach_marche', f_marche, duree(pistes('debout_marche')), anim); clip('mach_course', f_course, duree(pistes('debout_course')), anim); clip('mach_coup', f_coup, 1.0, anim)
enregistrer()
