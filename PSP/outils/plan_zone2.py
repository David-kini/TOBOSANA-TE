#!/usr/bin/env python3
"""plan_zone2.py : plan PSP de la zone 2 (village de Mabila en feu) -> monde/plan_mabila.json, au format du plan de Kivunda (lu par construire_monde.py avec MAKILA_ZONE=mabila).
Source : PLANS/zone_mabila_plan.json (jeu PC) : on garde les 11 maisons du village, la place, la route et les clairières de la fenêtre de 320 m centrée sur (600, 750) ;
on ajoute une couronne de maisons autour de la place, l'église, des épaves, des foyers et les positions des combattants et des habitants (choix de conception de la v1.3)."""
import json, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = json.load(open('/home/user/tobosana-te/PLANS/zone_mabila_plan.json'))
CX, CZ, DEMI = 600.0, 750.0, 150.0
def dedans(x, z, m=0): return abs(x - CX) < DEMI - m and abs(z - CZ) < DEMI - m
objets = []; maisons = []
FEU = {0: 20, 2: 24, 3: 0, 4: 18, 6: 22, 8: 26, 9: 0, 10: 16}   # indice de maison -> hauteur du panache (0 = intacte)
for i, o in enumerate([o for o in src['objets'] if o['type'] == 'maison' and dedans(o['x'], o['z'], 8)]):
    b = {'type': 'batiment', 'x': o['x'], 'z': o['z'], 'yaw': o['yaw'], 'model': o['model'], 'emprise': [10.0, 9.0]}
    if FEU.get(i): b['feu'] = FEU[i]
    objets.append(b); maisons.append((o['x'], o['z']))
PLACE = (614.0, 771.0)
objets.append({'type': 'place', 'x': PLACE[0], 'z': PLACE[1], 'yaw': 0, 'rayon': 22, 'nom': 'Place du village de Mabila'})
# église à l'est de la place (incendiée)
objets.append({'type': 'batiment', 'x': 660.0, 'z': 768.0, 'yaw': 270.0, 'model': 'ville/eglise_interieur', 'nom': 'Église de Mabila', 'emprise': [17.0, 27.0], 'feu': 30})
maisons.append((660.0, 768.0))
# couronne de maisons autour de la place
MODELES = ['maison_03_briques_tole', 'maison_01_pise_chaume', 'maison_02_case_ronde', 'maison_04_crepie_veranda', 'maison_05_planches_appentis', 'maison_07_longue_adobe', 'maison_02_case_ronde', 'maison_03_briques_tole']
k = 0
for ang in (35, 75, 125, 165, 215, 255, 300, 335):
    a = math.radians(ang); r = 40 + (ang % 3) * 3
    x, z = PLACE[0] + math.cos(a) * r, PLACE[1] + math.sin(a) * r
    if any(math.hypot(x - mx, z - mz) < 17 for mx, mz in maisons) or not dedans(x, z, 10): continue
    yaw = (math.degrees(math.atan2(PLACE[0] - x, PLACE[1] - z)) + 180) % 360 - 180
    b = {'type': 'batiment', 'x': round(x, 1), 'z': round(z, 1), 'yaw': round(yaw, 1), 'model': MODELES[k % len(MODELES)], 'emprise': [9.0, 8.0] if 'ronde' not in MODELES[k % len(MODELES)] else [7.0, 7.0]}
    if k % 3 != 2: b['feu'] = 14 + (k * 5) % 12
    objets.append(b); maisons.append((x, z)); k += 1
# étals brûlés autour de la place, épaves, foyers, gravats
for x, z, yw in ((603, 764, 0), (626, 780, 90), (607, 784, 20), (624, 760, -30)):
    objets.append({'type': 'etal', 'x': x, 'z': z, 'yaw': yw, 'variante': 0})
objets.append({'type': 'vehicule', 'x': 597.0, 'z': 744.0, 'yaw': 82.0, 'model': 'pickup_gris', 'carrosserie': [34, 32, 30], 'feu': True})
objets.append({'type': 'vehicule', 'x': 638.0, 'z': 745.0, 'yaw': -35.0, 'model': 'vehicule_4x4_blanc', 'carrosserie': [58, 52, 46]})
for x, z, h, f in ((617, 758, 1.4, 14), (636, 786, 1.1, 0), (590, 790, 1.2, 12), (575, 735, 1.0, 0), (648, 742, 1.3, 16)):
    objets.append({'type': 'feu', 'x': x, 'z': z, 'rayon': h, 'haut': 1.9, **({'fumee': f} if f else {})})
objets.append({'type': 'cloture', 'x': 0, 'z': 0, 'yaw': 0, 'points': [[560.0, 800.0], [560.0, 830.0], [585.0, 838.0]], 'ouvertures': [0.5]})
objets.append({'type': 'cloture', 'x': 0, 'z': 0, 'yaw': 0, 'points': [[668.0, 828.0], [690.0, 818.0], [700.0, 795.0]], 'ouvertures': []})
objets.append({'type': 'depart', 'x': 534.0, 'z': 697.0, 'yaw': 47.0, 'note': 'sur la route, regard vers la place du village en feu'})
route = [q for q in src['route']['points'] if dedans(q[0], q[1], -40)]
plan = {'nom': 'Village de Mabila en feu (zone 2, version PSP)', 'taille_m': [1024, 1024], 'relief': {}, 'route': {'points': route, 'largeur_m': 7.0},
        'rues': [{'name': 'Chemin de la place', 'points': [[560, 740], [585, 760], [614, 771]], 'largeur_m': 4.5, 'revetement': 'terre'},
                 {'name': "Chemin de l'église", 'points': [[614, 771], [640, 770], [660, 768]], 'largeur_m': 4.5, 'revetement': 'terre'},
                 {'name': 'Sentier est', 'points': [[640, 850], [655, 815], [660, 790]], 'largeur_m': 3.5, 'revetement': 'terre'}],
        'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
        'objets': objets,
        'clairieres_foret': [c for c in src['clairieres_foret'] if dedans(c['x'], c['z'], -10)] + [{'x': 660, 'z': 768, 'r': 20}],
        'spawns': {'m23': [[610, 765, 200], [622, 772, 90], [606, 780, 10], [618, 784, 300], [648, 772, 270], [652, 760, 120], [655, 780, 200], [592, 806, 30], [568, 776, 250], [630, 822, 150]],
                   'civils': [[585, 722, 40], [548, 690, 120], [538, 712, 0], [572, 745, 200], [602, 826, 70], [680, 840, 10]]},
        'fumees_ciel': [[0.7, 0.10, 0.60], [1.9, 0.08, 0.50], [2.9, 0.11, 0.65], [3.9, 0.07, 0.55], [5.0, 0.10, 0.60], [5.8, 0.06, 0.45]],
        'volcans': False}
json.dump(plan, open(os.path.join(R, 'monde', 'plan_mabila.json'), 'w'), ensure_ascii=False)
print('plan écrit :', len(objets), 'objets,', sum(1 for o in objets if o.get('feu')), 'incendiés')
