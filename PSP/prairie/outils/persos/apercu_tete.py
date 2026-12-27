"""Aperçu de têtes finies : apercu_tete.py sortie.png angles nom..."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from commun import *
from couleurs import *
import tetes, apercu
from tenues import TENUES, charger
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); sortie = sys.argv[1]; angles = [float(v) for v in sys.argv[2].split(',')]; noms = sys.argv[3:]; k = 0; C0 = Corps(Male=.8, Afro=1, Skinny=.10)
    for nom in noms:
        t = tetes.TETES[nom][0]; f = TENUES[t](C0); tp = [(f.V['P'], f.V['F'])] + [(P, F) for p in f.pieces if p.nom.startswith(('bretelle', 'col', 'gilet', 'poi', 'dos')) for P, F, _, _ in p.haut[:1]]; C, pi, inf = tetes.fabriquer(nom, tp); dire(nom, [p.nom for p in pi]); O = []
        for p in pi:
            for P, F, m, uv in p.haut: O.append(objet(p.nom, P, F, m, uv))
        O += [o for o in apercu.monter(f) if o.name.split('_')[0] in ('veste', 'encolure', 'col', 'bretelle', 'gilet', 'poi', 'patte', 'epaulette', 'dos')]
        for a in angles:
            for o in O: q = o.copy(); bpy.context.scene.collection.objects.link(q); q.rotation_euler = (0, 0, math.radians(a)); q.location = (k * .46, 0, 0)
            k += 1
        for o in O: bpy.data.objects.remove(o)
    n = k; apercu.scene(min(2000, 420 * n), int(min(2000, 420 * n) * .56 / (.46 * n)), ((n - 1) * .23, 1.52), max(.46 * n, .56), sortie, ech=20); dire('rendu')
