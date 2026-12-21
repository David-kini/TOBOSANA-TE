"""MAKILA PSP - missions « Kivunda 2012 » : VARIANTE CAMOUFLÉE du char (référence : photo de dev, char couvert de branches et de filet).
S'ajoute à côté de char.glb / char_tourelle.glb (rien n'est remplacé) : mêmes dimensions, même origine, même pivot de tourelle,
avec en plus : touffes de feuilles et branches sur le toit, le glacis, les garde-boue et la tourelle, un filet de camouflage
jeté sur le canon, des brindilles qui dépassent des chenilles. Aucun marquage.
Usage : python char_camoufle.py -- dossier_sortie   (écrit char_camoufle.glb et char_tourelle_camoufle.glb)
Technique : le script exécute char_psp.py (sans ses deux appels finaux) pour reprendre caisse() et tourelle()."""
import sys, os, math
import numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'char_psp.py'), encoding='utf-8').read()
src = src.replace("\nconstruire('char', caisse(), 0.0)\nconstruire('char_tourelle', tourelle(), H_PIVOT)\n", "\n")
assert 'construire(\'char\'' not in src
g_ = {'__name__': 'char_base', '__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'char_psp.py')}
exec(compile(src, 'char_psp.py', 'exec'), g_)
R, Matrix, Vector, bpy = g_['R'], g_['Matrix'], g_['Vector'], g_['bpy']
# pastilles réutilisées : 'jaune' = feuille vive, 'cuir' = feuille sombre, 'kaki' = feuille sèche, 'toile' = filet
g_['ATLAS'] = R.atlas(olive=(108, 110, 76), poussiere=(156, 136, 104), graine=5,
                      couleurs={'jaune': (74, 104, 46), 'cuir': (46, 70, 32), 'kaki': (124, 108, 62), 'toile': (86, 82, 56)})
FEUILLE = ['jaune', 'cuir', 'kaki', 'jaune', 'cuir']


def touffe(g, rng, c, n, rayon, dirv=(0, 0, 1)):
    """n feuilles (petites plaquettes) et 2-3 branches autour du point c ; les branches partent dans la direction dirv"""
    for _ in range(n):
        d = np.array([rng.normal(), rng.normal(), abs(rng.normal()) * 0.7]); d /= (np.linalg.norm(d) + 1e-6)
        p = Vector(c) + Vector(d * rng.uniform(0.2, 1.0) * rayon)
        rot = Matrix.Rotation(rng.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rng.uniform(-0.9, 0.9), 3, 'Y')
        g.boite(p, rng.uniform(0.15, 0.26), rng.uniform(0.10, 0.17), 0.015, FEUILLE[rng.integers(0, len(FEUILLE))], rot)
    for _ in range(4):
        a = rng.uniform(0, 6.28); l = rng.uniform(0.40, 0.75) * rayon / 0.3
        rot = Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rng.uniform(0.2, 0.9), 3, 'Y')
        g.boite(Vector(c) + rot @ Vector((l * 0.5, 0, 0.03)), l * 0.5, 0.024, 0.024, 'bois', rot)


def caisse_camo():
    g = g_['caisse']()
    rng = np.random.default_rng(11)
    # toit de caisse, plage moteur (z ~ 1,6) : touffes en rangée
    for x in (-3.2, -2.5, -1.8, -1.1, -0.5, 1.0, 1.6):
        for y in (-0.9, 0.9) if abs(x) > 0.6 else (-1.0, 0.0, 1.0):
            touffe(g, rng, (x, y + rng.uniform(-0.1, 0.1), 1.70), 6, 0.36)
    # glacis avant et brise-lames
    for y in (-1.0, -0.4, 0.3, 1.0):
        touffe(g, rng, (1.80, y, 1.32), 4, 0.32)
    # garde-boue (les deux côtés) : branches posées en travers et touffes
    for s in (-1, 1):
        for x in (1.9, 0.9, -0.1, -1.1, -2.1):
            touffe(g, rng, (x, s * 1.45, 1.12), 4, 0.30)
    # brindilles qui dépassent entre galets et garde-boue
    for s in (-1, 1):
        for x in (1.4, 0.2, -1.0, -2.2):
            rot = Matrix.Rotation(rng.uniform(-0.5, 0.5), 3, 'Z')
            g.boite((x, s * 1.62, 0.95), 0.22, 0.012, 0.012, 'bois', rot)
    # filet sur les fûts arrière
    for s in (-1, 1):
        g.cylindre((-3.88, s * 0.48, 1.20), (0, 1, 0), 0.272, 0.62, 12, 'toile', bouts=False)
    return g


def tourelle_camo():
    g = g_['tourelle']()
    rng = np.random.default_rng(23)
    # dôme : touffes sur le sommet et les flancs (repère du pivot : dôme de z = 0 à 0,68, rayon ~1,1)
    for (x, y, z) in ((0.0, 0.0, 0.72), (-0.5, 0.2, 0.62), (-0.5, -0.5, 0.58), (0.4, 0.55, 0.55), (0.35, -0.65, 0.50),
                      (-0.9, 0.4, 0.40), (-0.95, -0.3, 0.38), (0.0, 0.95, 0.30), (0.1, -1.0, 0.28), (-0.2, 0.0, 0.80)):
        touffe(g, rng, (x, y, z + 0.06), 8, 0.42)
    # filet de camouflage drapé sur le canon (de la culasse au milieu) : fourreau de toile + brins qui pendent
    g.cylindre((2.35, 0, 0.25), (1, 0, 0), 0.115, 2.05, 8, 'toile', bouts=False)
    for x in (1.6, 2.1, 2.7, 3.2):
        for a in (-1, 1):
            g.boite((x, 0.04 * a, 0.12), 0.10, 0.012, 0.07, 'toile', Matrix.Rotation(a * 0.4, 3, 'X'))
    for x in (1.7, 2.4, 3.0):
        touffe(g, rng, (x, rng.uniform(-0.05, 0.05), 0.38), 3, 0.13)
    # la bouche du canon reste dégagée (x = 5,0)
    return g


g_['construire']('char_camoufle', caisse_camo(), 0.0)
g_['construire']('char_tourelle_camoufle', tourelle_camo(), g_['H_PIVOT'])
