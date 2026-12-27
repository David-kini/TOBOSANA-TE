"""Patrick en version plus fine pour la prairie (textures 512 au lieu de 256, plus de triangles). Le modèle v13 du jeu n'est pas modifié :
ce fichier relit outils/blender/patrick_v13.py, change seulement les réglages de finesse et écrit un .glb à part.
Usage : patrick_fin.py -- sortie.glb psp   (mêmes variables RIG, SOLDAT, PEAU, TRAVAIL que l'original)"""
import os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); f = os.path.join(ICI, '../../../outils/blender/patrick_v13.py'); s = open(f).read()
for a, b in (("TT = 256 if PSP else 2048", "TT = 512 if PSP else 2048"), ("BUDGET = dict(Tete=1800, Mains=1150, Haut=1800, Pantalon=1050) if PSP", "BUDGET = dict(Tete=2000, Mains=1300, Haut=2200, Pantalon=1300) if PSP")):
    assert s.count(a) == 1, a; s = s.replace(a, b)
exec(compile(s, f, 'exec'))
