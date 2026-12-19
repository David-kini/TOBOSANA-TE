#!/usr/bin/env python3
"""vues_carte.py ZONE : écrit src/test_vues_carte.h (vues de l'audit des limites de la carte, caméra x, hauteur, z, cible x, hauteur, z ; repère centré sur la carte)."""
import sys
V = {'kivunda': [
 ('sortie nord (route)', -27, 1.7, -135, -27.5, 3, -160), ('sortie ouest (route)', -135, 1.7, 13, -160, 3, 14),
 ('sortie est (route)', 135, 1.7, -34, 160, 3, -42), ('sortie est (piste)', 140, 1.7, 31, 159, 3, 37),
 ('coin NE', 120, 1.7, -120, 158, 3, -158), ('coin SE', 120, 1.7, 120, 158, 3, 158),
 ('coin SO', -120, 1.7, 120, -158, 3, 158), ('coin NO', -120, 1.7, -120, -158, 3, -158),
 ('vue haute NE', 60, 25, -40, 100, 0, -100), ('bord sud', 0, 1.7, 130, 0, 3, 158),
 ('intérieur NE', 60, 1.7, -60, 100, 3, -100), ('intérieur est', 70, 1.7, 10, 120, 3, 10),
 ('hors carte est', 150, 1.7, -40, 200, 3, -45), ('hors carte nord', -27, 1.7, -150, -27, 3, -200),
 ('rue du nord-est', 30, 1.7, -88, 80, 3, -102), ('sentier du nord-ouest', -66, 1.7, -85, -80, 3, -125), ('chemin du sud-est', 74, 1.7, 92, 60, 3, 130), ('barrage nord vu de l\'intérieur', -25, 1.7, -110, -27.5, 2, -140)]}
L = V[sys.argv[1] if len(sys.argv) > 1 else 'kivunda']
with open('src/test_vues_carte.h', 'w') as f:
    f.write('/* généré par outils/vues_carte.py */\nstatic const float VL[][6] = {\n' + ',\n'.join('{%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %.2ff}' % v[1:] for v in L) + '};\n#define NVL %d\n' % len(L))
print(len(L), 'vues :', ' | '.join(v[0] for v in L))
