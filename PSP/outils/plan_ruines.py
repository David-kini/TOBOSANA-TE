#!/usr/bin/env python3
"""plan_ruines.py : Mabila « village en ruines » (partie 2, demande de dev du 21/12). Part de monde/plan_mabila.json (gardé tel quel) et écrit monde/plan_mabila_ruines.json :
la plupart des maisons deviennent des ruines (clé 'ruine'), une douzaine de ruines s'ajoute autour, à distance des chemins et des points de jeu de la mission 9."""
import json, math, os, random
M = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'monde')
p = json.load(open(os.path.join(M, 'plan_mabila.json'))); rnd = random.Random(912)
CX, CZ = 600.0, 750.0
DEBOUT = {(498, 674), (592, 816), (549, 676)}   # encore debout : le regard a besoin de quelques silhouettes entières
for o in p['objets']:
    if o['type'] == 'batiment' and not o['model'].startswith('ville/') and (o['x'], o['z']) not in DEBOUT: o['ruine'] = 1
# points à laisser libres : cachettes, place, église, trajets des motos et du pick-up (src/partie2.c)
MOTOS = [(78, 157), (60, 125), (45, 98), (28, 76), (20, 52), (34, 40), (36, 6), (28, 0), (12, 2), (-12, 8), (-8, 38), (15, 50)]
LIBRES = [(17, 61.5, 9), (4, -9, 9), (-50.5, 27, 9), (39, 18, 16), (26, 20, 14), (-40, 38, 5), (-58, 14, 5), (8, 72, 5), (14, -22, 5), (-6, -16, 5)]
lignes = [(MOTOS, 9)] + [([(a - CX, b - CZ) for a, b in r['points']], r['largeur_m'] / 2 + 8) for r in [p['route']] + p['rues']]
def dseg(x, z, a, b):
    ux, uz = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((x - a[0]) * ux + (z - a[1]) * uz) / max(1e-6, ux * ux + uz * uz)))
    return math.hypot(x - a[0] - ux * t, z - a[1] - uz * t)
poses = [(o['x'] - CX, o['z'] - CZ, max(o.get('emprise', [6, 6])) * 0.6) for o in p['objets'] if o['type'] not in ('cloture', 'depart', 'place')]
n = 0
for _ in range(6000):
    if n >= 13: break
    a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(18, 92); x, z = 12 + math.cos(a) * d, 22 + math.sin(a) * d
    if any(math.hypot(x - q[0], z - q[1]) < q[2] + 10 for q in poses) or any(math.hypot(x - q[0], z - q[1]) < q[2] + 5 for q in LIBRES): continue
    if any(dseg(x, z, l[i], l[i + 1]) < e for l, e in lignes for i in range(len(l) - 1)): continue
    p['objets'].append({'type': 'batiment', 'x': round(x + CX, 1), 'z': round(z + CZ, 1), 'yaw': round(rnd.uniform(-180, 180), 1), 'emprise': [rnd.choice([8.0, 9.0]), 7.0],
                        'model': rnd.choice(['maison_01_pise_chaume', 'maison_03_briques_tole', 'maison_07_longue_adobe', 'maison_05_planches_appentis']), 'ruine': 1, 'feu': 14 if n % 4 == 0 else False})
    poses.append((x, z, 5.4)); n += 1
json.dump(p, open(os.path.join(M, 'plan_mabila_ruines.json'), 'w'), ensure_ascii=False, indent=1)
print('ruines ajoutées', n, 'maisons détruites', sum(1 for o in p['objets'] if o.get('ruine')))
