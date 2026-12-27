#!/usr/bin/env python3
"""armes_mkm.py (26/12/2026) : range toutes les armes tenues de la même façon dans UN fichier avec UNE seule paire de mains.
  data/bras_armes_long.mkm = mains de bras_v13 + AK (1) + Dragunov (2) + VSS (3) + fusil à pompe (4) + fusil laser (5)
  data/bras_armes_main.mkm = mains de bras_machette_v13 + machette (1) + grenade (2) + pistolet (3) + bombe (4) + pistolet-mitrailleur (5)
Chaque partie porte le numéro de son arme : le jeu montre celle de Modele.arme (perso.c). Mémoire : environ 200 Ko par arme au lieu de 600.
Usage : armes_mkm.py DOSSIER_NPZ   (fichiers faits par blender/armes_fps.py)
27/12 : BASE=dossier (bras_v13.mkm, bras_machette_v13.mkm, bras_grenade_v13.mkm d'une autre tenue) et NOM=bras_soldat font les mêmes fichiers pour
Patrick en soldat (data/bras_soldat_long.mkm, data/bras_soldat_main.mkm), avec en plus la mitrailleuse PKP de la porte de l'hélicoptère (6)."""
import sys, os
import numpy as np
from PIL import Image, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mkm import DV, lire, ecrire
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'); N = sys.argv[1]; BASE = os.environ.get('BASE', D); NOM = os.environ.get('NOM', 'bras_armes')
ARME = 1   # os « Arme »
def texture(px, t=256):
    im = ImageEnhance.Color(Image.fromarray(px)).enhance(1.1).resize((t, t), Image.LANCZOS); pal = im.quantize(256, method=Image.Quantize.MEDIANCUT)
    lv = [np.asarray((im.resize((t >> k, t >> k), Image.BOX) if k else im).quantize(palette=pal, dither=Image.Dither.NONE), np.uint8) for k in range(4)]
    p = np.array((pal.getpalette()[:768] + [0] * 768)[:768]).reshape(256, 3).astype(np.uint32)
    return t, lv, 0xff000000 | p[:, 2] << 16 | p[:, 1] << 8 | p[:, 0]
def ajouter(M, nom, numero, prise, incl=(0, 0, 0)):
    """prise : place du milieu de la poignée à l'écran (repère de la tête, première image du clip de tenue) ; incl : rotations x, y, z en radians"""
    f = os.path.join(N, nom + '.npz')
    if not os.path.exists(f): print('absente :', nom); return
    d = np.load(f); v = d['v']; S = M['clips'][0][4][0][ARME]; iv = np.linalg.inv(S[:, :3])
    cx, sx, cy, sy, cz, sz = [g(a) for a in incl for g in (np.cos, np.sin)]
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    s = np.zeros(len(v), DV); s['w'][:, 0] = 128; s['uv'] = v[:, 6:8]; s['c'] = 0xffffffff
    s['p'] = (v[:, :3] @ R.T + np.array(prise) - S[:, 3]) @ iv.T; n = v[:, 3:6] @ R.T @ iv.T; s['n'] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    M['tex'].append(texture(d['t'])); M['parts'].append(dict(os=[ARME], arme=numero, tex=len(M['tex']) - 1, s=s, i=d['i'].astype('<u2')))
def base(f, numero):
    M = lire(os.path.join(BASE, f))
    for p in M['parts']:
        if p['os'] == [ARME]: p['arme'] = numero
    return M
L = base('bras_v13.mkm', 1)
ajouter(L, 'svd', 2, (-.1445, -.190, .212)); ajouter(L, 'vss', 3, (-.1445, -.190, .212)); ajouter(L, 'pompe', 4, (-.1445, -.168, .185))
# 26/12 : fusil laser (5) = le même AK (perso.c : arme_aussi montre aussi l'arme 1), avec un boîtier laser sous le canon et une lentille rouge
C = base('bras_machette_v13.mkm', 1); G = base('bras_grenade_v13.mkm', 2)
for p in G['parts']:
    if p['arme'] == 2: C['parts'].append(p)   # grenade : couleurs seules, sans texture
ajouter(C, 'pistolet', 3, (-.153, -.392, .148)); ajouter(C, 'bombe', 4, (-.150, -.385, .165), (0, .15, .06)); ajouter(C, 'scorpion', 5, (-.153, -.392, .148))
def boites(M, numero, prise, L):   # L : (centre, demi-tailles, couleur ABGR)
    S = M['clips'][0][4][0][ARME]; iv = np.linalg.inv(S[:, :3]); P = []; I = []
    for c, h, coul in L:
        for ax in range(3):
            for sg in (-1, 1):
                b = len(P)
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = np.zeros(3); q[ax] = sg; n = q.copy(); q[(ax + 1) % 3] = u; q[(ax + 2) % 3] = w; P.append((iv @ (np.array(c) + q * h + prise - S[:, 3]), iv @ n, coul))
                I += [b, b + 1, b + 2, b, b + 2, b + 3]
    s = np.zeros(len(P), DV); s['w'][:, 0] = 128; s['p'] = [p for p, _, _ in P]; s['n'] = [n for _, n, _ in P]; s['c'] = [c for _, _, c in P]
    M['parts'].append(dict(os=[ARME], arme=numero, tex=-1, s=s, i=np.array(I, '<u2')))
boites(L, 5, (-.143, -.128, .800), [((0, 0, 0), (.017, .015, .070), 0xff202428), ((0, 0, .072), (.011, .010, .004), 0xff2020ff), ((0, .018, -.02), (.008, .006, .030), 0xff343a40), ((.019, 0, -.02), (.003, .006, .020), 0xff2828d0)])
if NOM == 'bras_soldat':   # PKP sur son pivot : berceau sous la carcasse, axe vertical, sac à étuis
    P6 = (-.1445, -.190, .212); ajouter(L, 'pkp', 6, P6)
    boites(L, 6, P6, [((0, -.012, .335), (.026, .010, .060), 0xff2c3234), ((0, -.060, .335), (.016, .045, .016), 0xff343a3c), ((0, -.40, .335), (.024, .30, .024), 0xff282e30), ((0, -.115, .335), (.036, .012, .036), 0xff3c4446)])
ecrire(os.path.join(D, NOM + '_long.mkm'), L)
boites(C, 6, (-.152, -.360, .150), [((0, .02, 0), (.017, .075, .013), 0xff30363a), ((0, .099, 0), (.009, .006, .008), 0xff2020d0), ((.011, .15, 0), (.0022, .06, .0022), 0xff181818), ((0, .06, -.0135), (.010, .012, .0012), 0xff40a040)])
ecrire(os.path.join(D, NOM + '_main.mkm'), C)
for f in ('long', 'main'): print(f, os.path.getsize(os.path.join(D, NOM + '_%s.mkm' % f)) // 1024, 'Ko')
