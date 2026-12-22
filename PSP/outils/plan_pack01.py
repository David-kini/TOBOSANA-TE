#!/usr/bin/env python3
"""Quartier d'essai du pack 01 : les 7 maisons (A à G) autour d'une cour et d'une rue. Écrit terrain et plans de deux cartes :
   pack01 (nouvelles maisons) et pack01_avant (maisons actuelles de Kivunda aux mêmes places, pour comparer).
   Puis : MAKILA_ZONE=pack01 python3 outils/construire_monde.py   (et MAKILA_ZONE=pack01_avant)"""
import json, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, PAS = 41, 4.0; T = (N - 1) * PAS; C = T / 2
# maison, x, z, orientation, maison actuelle à la même place, emprise de celle-ci
PLACES = [('maison_b', -21, -6, 0, 'maison_03_briques_tole', [8.0, 7.0]), ('maison_a', -8, -6, 0, 'maison_03_briques_tole', [8.0, 7.0]), ('maison_c', 7, -7, 0, 'maison_04_crepie_veranda', [9.0, 8.0]), ('maison_d', 21, -6, 0, 'maison_05_planches_appentis', [8.0, 7.0]),
          ('maison_e', -36, 8, 90, 'maison_10_endommagee', [8.0, 7.0]), ('maison_f', -36, 23, 90, 'maison_10_endommagee', [8.0, 7.0]), ('maison_g', -36, 38, 90, 'maison_10_endommagee', [8.0, 7.0])]
rue = lambda x: 9 + 1.2 * math.sin(x / 13.0)
H, S = [], []
for j in range(N):
    for i in range(N):
        x, z = i * PAS - C, j * PAS - C; r = max(abs(x), abs(z))
        H.append(round(0.06 * math.sin(x / 9.0) * math.cos(z / 11.0) + max(0.0, r - 50) * 0.12, 3))
        route = max(max(0.0, min(1.0, (4.4 - abs(z - rue(x))) / 2.0)) * (x > -29), max(0.0, min(1.0, (4.0 - abs(x + 26)) / 2.0)) * (z > 6)); cour = max(max(0.0, min(1.0, (12 - math.hypot(x - a, z - b - 1)) / 6)) for _, a, b, *_ in PLACES)
        herbe = max(0.0, min(1.0, 0.75 - cour)) * (1 - route); S.append([round((1 - herbe) * .7, 3), round((1 - herbe) * .3, 3), round(herbe, 3), 0.0, round(route, 3)])
terrain = {'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': T, 'hauteurs': H, 'sols': S, 'arbres': []}
for nom in ('pack01', 'pack01_avant'):
    o = [{'type': 'depart', 'x': C, 'z': C + 20, 'yaw': 180}]
    for m, x, z, yaw, vieux, emp in PLACES: o.append({'type': 'maison_glb', 'x': C + x, 'z': C + z, 'yaw': yaw, 'model': m, 'emprise': [8.0, 7.0]} if nom == 'pack01' else {'type': 'batiment', 'x': C + x, 'z': C + z, 'yaw': yaw, 'model': vieux, 'emprise': emp})
    plan = {'nom': 'Essai pack 01', 'taille_m': [T, T], 'relief': {}, 'route': {'points': [[x + C, C + rue(x)] for x in range(-28, 69, 8)], 'largeur_m': 6.0}, 'rues': [], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0}, 'objets': o,
            'clairieres_foret': [{'x': C - 6, 'z': C + 8, 'r': 42}], 'spawns': {'m23': [], 'civils': [[C - 4.0, C + 3.0, 20], [C + 10.0, C + 5.0, 200], [C - 23.0, C + 22.0, 90]]}, 'fumees_ciel': [], 'volcans': True}
    json.dump(plan, open(os.path.join(R, 'monde', 'plan_%s.json' % nom), 'w'), ensure_ascii=False); json.dump(terrain, open(os.path.join(R, 'monde', nom + '_terrain.json'), 'w'))
