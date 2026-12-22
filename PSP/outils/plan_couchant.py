#!/usr/bin/env python3
"""Quartier d'essai « au couchant » (référence artistique de dev, 22/12) : terrain et plan de la carte.
   Écrit monde/couchant_terrain.json et monde/plan_couchant.json ; puis MAKILA_ZONE=couchant outils/construire_monde.py."""
import json, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, PAS = 49, 4.0
T = (N - 1) * PAS; C = T / 2   # coordonnées du plan : 0..192 ; au jeu : centre = (0, 0) ; à droite du joueur = -x

def route_x(z): return 2.0 * math.sin(z / 34.0) - 1.0   # piste légèrement sinueuse (coordonnées du jeu)
H, S = [], []
for j in range(N):
    for i in range(N):
        x, z = i * PAS - C, j * PAS - C
        r = max(abs(x), abs(z))
        h = 0.25 * math.sin(x / 17.0) * math.cos(z / 23.0) + max(0.0, r - 62) * 0.16
        H.append(round(h, 3))
        d = abs(x - route_x(z))
        rue = max(0.0, min(1.0, (5.2 - d) / 2.4))
        champ = 1.0 if (6 < x < 40 and -34 < z < 14) else 0.0
        herbe = 0.0 if champ or rue > 0.5 else min(1.0, 0.45 + max(0.0, r - 40) / 40.0)
        S.append([round((1 - herbe) * (0.3 if champ else 0.8), 3), round((1 - herbe) * (0.7 if champ else 0.2), 3), herbe, 0.0, round(rue, 3)])
json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': T, 'hauteurs': H, 'sols': S, 'arbres': []}, open(os.path.join(R, 'monde', 'couchant_terrain.json'), 'w'))

objets = []
def o(t, x, z, **k): objets.append(dict(type=t, x=x + C, z=z + C, **k))
o('depart', 0.5, -44, yaw=0)
# à droite de la piste (x < 0) : la cabane sur pilotis au premier plan, puis les maisons
o('mb_pilotis', -10.5, -29, yaw=90, w=6.6, d=4.6)
o('mb_blanche', -12.4, -11.5, yaw=96, w=7.5, d=5.6)
o('mb_blanche', -14.5, 3.5, yaw=84, w=6.4, d=5.0)
o('mb_etages', -15.0, 19, yaw=90, w=9.0, d=7.0, niveaux=2)
o('mb_blanche', -27.0, -5, yaw=100, w=7.0, d=5.4)
o('mb_etages', -30.0, 12, yaw=80, w=8.0, d=6.0, niveaux=3)
# au fond et à gauche
o('mb_etages', 10.0, 31, yaw=186, w=10.0, d=7.4, niveaux=3)
o('mb_etages', -6.0, 46, yaw=174, w=8.0, d=6.0, niveaux=2)
o('mb_blanche', 23.0, 27, yaw=200, w=7.0, d=5.4)
o('mb_blanche', 16.0, 48, yaw=170, w=7.2, d=5.4)
o('mb_etages', 30.0, 40, yaw=215, w=8.0, d=6.0, niveaux=2)
o('mb_blanche', -22.0, 33, yaw=130, w=6.6, d=5.0)
# camions : deux bâchés militaires, un plateau orange
o('mb_camion', -5.0, -19.0, yaw=9, genre='bache')
o('mb_camion', -5.8, 2.0, yaw=-4, genre='bache')
o('mb_camion', 4.8, 20.0, yaw=205, genre='plateau')
# champ labouré à gauche, haies de buissons en rangs, palmiers
o('mb_champ', 23.0, -10, w=32.0, d=46.0)
for z0 in (-37, 17):
    o('mb_haie', 7, z0, x2=40 + C, z2=z0 + C)
o('mb_haie', 41, -34, x2=41 + C, z2=14 + C)
o('mb_haie', -20, -38, x2=-44 + C, z2=-20 + C)
o('mb_haie', -21, -22, x2=-21 + C, z2=-10 + C)
for x, z, s in [(-7.5, -37, 1.0), (-19, -31, 1.15), (-21, -17, 0.9), (-9, 12, 1.05), (-23, 24, 1.2), (6, 40, 1.0), (19, 20, 1.1), (37, 24, 1.25),
                (43, -6, 1.0), (45, -28, 1.15), (10, -42, 0.85), (-33, -12, 1.1), (-12, 40, 0.95), (26, 56, 1.2), (-2, 60, 1.1), (-38, 30, 1.0)]:
    o('mb_palmier', x, z, s=s)
# tonneaux, caisses, sacs près des maisons et des camions
for x, z, g in [(-7.2, -25, 'fut'), (-7.6, -23.8, 'fut'), (-8.3, -16.5, 'caisse'), (-8.8, -2, 'caisse'), (-9.0, -0.8, 'caisse'), (-7.4, 3.0, 'fut'), (-9.5, 13.5, 'sacs'), (7.5, 24.5, 'fut'), (6.2, 25.5, 'caisse')]:
    o('mb_objet', x, z, genre=g)
for x, z in [(5.6, -33), (5.9, -28), (5.4, -22), (6.1, -17), (5.5, -10), (6.0, -4), (5.7, 3), (6.2, 9), (5.8, 14), (-7.0, -40), (-6.6, -33), (-7.4, -7), (-7.8, 8), (-6.5, 25), (7.5, 31)]:
    o('mb_herbes', route_x(z) + x, z)
# quartier plus serré au fond, comme sur la référence
o('mb_blanche', 9.5, 19, yaw=250, w=6.2, d=4.8)
o('mb_etages', -13.0, 34, yaw=100, w=7.6, d=6.0, niveaux=2)
o('mb_blanche', 3.5, 42, yaw=190, w=6.0, d=4.8)
for z in (-52, -26, -2, 24, 48):
    o('mb_poteau', route_x(z) + 6.4, z)

route = [[route_x(z) + C, z + C] for z in range(-80, 81, 8)]
plan = {'nom': 'Quartier au couchant (essai)', 'taille_m': [T, T], 'relief': {}, 'route': {'points': route, 'largeur_m': 7.0},
        'rues': [{'name': 'Sentier', 'points': [[C - 1, C + 24], [C + 12, C + 24], [C + 26, C + 33]], 'largeur_m': 3.0, 'revetement': 'terre'}],
        'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0}, 'objets': objets,
        'clairieres_foret': [{'x': C, 'z': C + 8, 'r': 58}, {'x': C - 10, 'z': C - 36, 'r': 30}],
        'spawns': {'m23': [], 'civils': [[-6.8 + C, -20 + C, 70], [-9.6 + C, 6 + C, 200], [2.5 + C, 27 + C, 180], [12 + C, 17 + C, 0]]},
        'fumees_ciel': [], 'volcans': False}
json.dump(plan, open(os.path.join(R, 'monde', 'plan_couchant.json'), 'w'), ensure_ascii=False)
print('objets', len(objets))
