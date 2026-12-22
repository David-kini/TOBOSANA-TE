#!/usr/bin/env python3
"""Scène isolée du prototype « maison A » : terrain et plan. À gauche la maison en briques actuelle, à droite la maison A
   (même taille, même orientation, même lumière). Puis : MAKILA_ZONE=essai_maison python3 outils/construire_monde.py"""
import json, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, PAS = 33, 4.0; T = (N - 1) * PAS; C = T / 2
H, S = [], []
for j in range(N):
    for i in range(N):
        x, z = i * PAS - C, j * PAS - C; r = max(abs(x), abs(z))
        H.append(round(0.12 * math.sin(x / 9.0) * math.cos(z / 11.0) + max(0.0, r - 34) * 0.12, 3))
        rue = max(0.0, min(1.0, (4.6 - abs(z - 13 - math.sin(x / 15.0))) / 2.2)); cour = max(0.0, min(1.0, (17 - math.hypot(x, z - 3)) / 6))
        herbe = max(0.0, min(1.0, 0.75 - cour)) * (1 - rue); S.append([round((1 - herbe) * .7, 3), round((1 - herbe) * .3, 3), round(herbe, 3), 0.0, round(rue, 3)])
json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': T, 'hauteurs': H, 'sols': S, 'arbres': []}, open(os.path.join(R, 'monde', 'essai_maison_terrain.json'), 'w'))
seule = os.environ.get('ESSAI_SEULE')   # avant | apres : une seule maison, au même endroit (comparaison à caméra identique et mesures)
o = [{'type': 'depart', 'x': C, 'z': C + 14, 'yaw': 180}]
if seule != 'apres': o.append({'type': 'batiment', 'x': C - (0 if seule else 7.5), 'z': C, 'yaw': 0, 'model': 'maison_03_briques_tole', 'emprise': [8.0, 7.0]})
if seule != 'avant': o.append({'type': 'maison_glb', 'x': C + (0 if seule else 7.5), 'z': C, 'yaw': 0, 'model': 'maison_a', 'emprise': [8.0, 7.0]})
plan = {'nom': 'Essai maison A', 'taille_m': [T, T], 'relief': {}, 'route': {'points': [[x + C, C + 13 + math.sin(x / 15.0)] for x in range(-56, 57, 8)], 'largeur_m': 6.0}, 'rues': [],
        'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0}, 'objets': o, 'clairieres_foret': [{'x': C, 'z': C + 4, 'r': 30}],
        'spawns': {'m23': [], 'civils': [[C + 1.0, C + 6.5, 20]]}, 'fumees_ciel': [], 'volcans': True}
json.dump(plan, open(os.path.join(R, 'monde', 'plan_essai_maison.json'), 'w'), ensure_ascii=False)
