#!/usr/bin/env python3
"""Quartier d'essai du pack 02 : le quartier du pack 01 (mêmes maisons, mêmes places), planté. Écrit monde/plan_pack02.json et pack02_terrain.json.
   Puis : MAKILA_ZONE=pack02 python3 outils/construire_monde.py. Pour comparer : MAKILA_ZONE=pack01 (mêmes maisons, ancienne végétation)."""
import json, math, os, random, runpy
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P1 = runpy.run_path(os.path.join(R, 'outils', 'plan_pack01.py')); PLACES, rue, C = P1['PLACES'], P1['rue'], P1['C']
rnd = random.Random(2012); obj = []; troncs = []
def info(m):
    f = os.path.join(R, 'decors', m, m + '.json'); return json.load(open(f))['pied'] if os.path.exists(f) else [-3.6, 3.6, -3.15, 4.25]
MAISONS = [(m, x, z, math.radians(yaw), info(m)) for m, x, z, yaw, *_ in PLACES]
def local(M, x, z): _, mx, mz, th, _p = M; a, b = x - mx, z - mz; return a * math.cos(th) - b * math.sin(th), a * math.sin(th) + b * math.cos(th)
def monde(M, a, b): _, mx, mz, th, _p = M; return mx + a * math.cos(th) + b * math.sin(th), mz - a * math.sin(th) + b * math.cos(th)
def sur_route(x, z, marge=0.0): return (x > -29 - marge and abs(z - rue(x)) < 3.2 + marge) or (abs(x + 26) < 2.8 + marge and z > 6 - marge)
def permis(x, z, marge, passage=True):
    """ni dans une maison, ni devant une porte (couloir de 3 m jusqu'à la rue), ni sur la route"""
    if max(abs(x), abs(z)) > 74 or sur_route(x, z, marge): return False
    for M in MAISONS:
        a, b = local(M, x, z); x0, x1, z0, z1 = M[4]
        if x0 - marge < a < x1 + marge and z0 - marge < b < z1 + marge: return False
        if passage and abs(a) < 1.3 + marge and 0 < b < 17: return False
        if M[0] == 'maison_f' and 1.2 < a < 4 and 0 < b < 9: return False      # la brèche reste praticable
    return True
DUR = ('bananier', 'arbre'); PETIT = ('herbe', 'bord', 'pousse', 'branche')
def pose(m, x, z, yaw=None, s=1.0, t=None, marge=None, force=False, ds=.12):
    dur = m.startswith(DUR); marge = marge if marge is not None else (1.3 if dur else .5 if not m.startswith(PETIT) else .25)
    if not force and not permis(x, z, marge): return False
    if dur and any(math.hypot(x - a, z - b) < 1.5 for a, b in troncs): return False      # le joueur passe entre deux troncs
    if dur: troncs.append((x, z))
    obj.append({'type': 'plante', 'modele': m, 'x': round(C + x, 2), 'z': round(C + z, 2), 'yaw': round(rnd.uniform(0, 360) if yaw is None else yaw, 1), 's': round(s * rnd.uniform(1 - ds, 1 + ds), 2), 't': round(t or rnd.uniform(.90, 1.06), 2)}); return True
def groupe(x, z, r, n, choix, s=1.0):
    k = 0
    for _ in range(n * 12):
        if k >= n: break
        a, q = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random()); k += pose(rnd.choice(choix), x + math.cos(a) * q, z + math.sin(a) * q, s=s)
BAN = ['bananier_adulte'] * 3 + ['bananier_dense'] * 2 + ['bananier_jeune'] * 2 + ['bananier_abime']
# bananeraies derrière et entre les maisons
for x, z, r, n in ((-20, -15.5, 5, 12), (-4, -17, 5, 9), (29, -9, 3.6, 8), (-46, 15, 4, 8), (-14.6, -4.5, 1.7, 3), (14.4, -9, 1.6, 3), (-30, -7, 3.5, 5), (22, 19, 4, 7), (-10, 23, 3, 5)): groupe(x, z, r, n, BAN)
# grands arbres : quelques-uns bien visibles, les autres au fond
for m, x, z, s in (('arbre_large', 12.5, 20, 1.05), ('arbre_rond', -15, 18.5, 1.0), ('arbre_irregulier', -6.5, 15.5, .95), ('arbre_large', -28, -16, 1.0), ('arbre_eleve', 14, -18, 1.1), ('arbre_eleve', 18, -20, .95), ('arbre_rond', 33, -17, 1.05), ('arbre_irregulier', -46, 4, 1.0), ('arbre_large', -47, 30, 1.1), ('arbre_eleve', -45, 44, 1.0), ('arbre_rond', -14, 36, 1.1), ('arbre_large', 34, 22, 1.0), ('arbre_eleve', 2, 34, 1.1), ('arbre_irregulier', 40, -3, 1.0)): pose(m, x, z, s=s, marge=1.6)
# petits arbres : jardins, entre les maisons, bords de chemin
for m, x, z in (('arbre_fruitier', -25.8, -3), ('arbre_fruitier', 12.6, -2.6), ('arbre_plante', -13.4, 1.2), ('arbre_plante', 15.4, .5), ('arbre_jeune', 26, -1), ('arbre_jeune', 1, 1.8), ('arbre_sauvage', -31, 15.5), ('arbre_sauvage', -41.5, 9), ('arbre_fruitier', 6, 17.5), ('arbre_jeune', -20.5, 26), ('arbre_sauvage', -31.5, 30.6), ('arbre_plante', 18.5, 15)): pose(m, x, z)
# jardin cultivé derrière la maison C et potager près de D : rangs, avec des manques
for i in range(5):
    for j in range(8):
        if rnd.random() < .88: pose('mais' if i < 2 else 'manioc', 3.5 + j * 1.0 + rnd.uniform(-.12, .12), -13.2 - i * 1.1 + rnd.uniform(-.1, .1), marge=.1)
for i in range(4):
    for j in range(3): pose('haricots', 27.2 + j * 1.7, -1.8 + i * .95, yaw=rnd.uniform(-6, 6), marge=.1, ds=.06)
# au pied des murs : côtés et arrière, façade sans jamais couvrir la porte ; plantes à fleurs devant les vérandas
for M in MAISONS:
    x0, x1, z0, z1 = M[4]; deg = math.degrees(M[3]); ruine = M[0] in ('maison_e', 'maison_f', 'maison_g'); w = {'maison_b': (2.35, 2.7), 'maison_c': (4.2, 2.9), 'maison_d': (2.8, 2.0), 'maison_e': (3.4, 2.7), 'maison_f': (3.5, 2.9), 'maison_g': (3.2, 2.6)}.get(M[0], (3.6, 3.15))
    for cote, yaw, larg in (('g', -90, w[1]), ('d', 90, w[1]), ('ar', 180, w[0])):
        for _ in range(2 if not ruine else 3):
            q = rnd.uniform(-larg + .7, larg - .7); a, b = {'g': (-w[0] - .16, q), 'd': (w[0] + .16, q), 'ar': (q, -w[1] - .16)}[cote]
            if M[0] == 'maison_f' and cote == 'd' and q > -.8: continue
            x, z = monde(M, a, b); pose(rnd.choice(['plante_mur', 'plante_mur', 'taro'] if not ruine else ['plante_mur', 'herbe_haute_seche', 'herbe_touffe']) if M[0] != 'maison_g' else 'herbe_seche', x, z, deg + yaw, force=True, ds=.08)
    if not ruine:
        for a in ((-x1 + .5, -2.6, 2.6, x1 - .5) if M[0] in ('maison_a', 'maison_c') else (x0 + .3, x1 - .3)):
            if abs(a) > 1.7: x, z = monde(M, a, z1 + .55); pose(rnd.choice(('fleurs', 'fleurs', 'plante_large', 'taro')), x, z, force=True)
# maisons abandonnée, détruite, brûlée : herbes hautes et ronces autour, plus sèches près de G
for M in MAISONS[4:]:
    g = M[0] == 'maison_g'
    for _ in range(26):
        a, b = rnd.uniform(-7, 7), rnd.uniform(-6.5, 6.5); x, z = monde(M, a, b)
        pose(rnd.choice(['herbe_haute', 'herbe_massif', 'herbe_touffe', 'buisson_sauvage', 'herbe_haute_seche'] if not g else ['herbe_seche', 'buisson_sec', 'herbe_haute_seche', 'herbe_jaune']), x, z, marge=.45)
# bords de route : bande irrégulière, avec des trous, qui passe de l'herbe rase aux buissons
bruit = lambda u, k: .5 + .5 * math.sin(u * .55 + k * 2.1) * math.sin(u * .23 + k)
def bord(px, pz, nx, nz, u, k):
    q = bruit(u, k)
    if q < .30: return
    e = 3.5 + rnd.uniform(-.1, .7); m = rnd.choice(['bord_herbes', 'bord_herbes', 'herbe_touffe', 'herbe_jaune', 'herbe_courte'] if q < .6 else ['bord_herbes', 'bord_fourre', 'bord_fourre', 'pousse', 'herbe_haute_seche']); pose(m, px + nx * e, pz + nz * e, math.degrees(math.atan2(-nz, nx)) + 90 + rnd.uniform(-20, 20))
    if q > .55 and rnd.random() < .5: pose(rnd.choice(['buisson_bas', 'buisson_rond', 'buisson_sauvage', 'herbe_massif', 'pousse', 'arbre_jeune']), px + nx * (e + rnd.uniform(1.2, 2.2)), pz + nz * (e + rnd.uniform(1.2, 2.2)))
for i in range(66):
    x = -22 + i * 1.45
    for k, s in ((0, 1), (1, -1)): bord(x + rnd.uniform(-.4, .4), rue(x), 0, s, i, k)
for i in range(42):
    z = 14 + i * 1.45
    for k, s in ((2, 1), (3, -1)): bord(-26, z + rnd.uniform(-.4, .4), s, 0, i, k)
for x, z in ((3.5, 13.4), (-8.6, 4.4), (-21.4, 22.5), (30, 13.6), (-30.2, 34.8)): pose('branche_tombee', x, z)
# haies et buissons isolés, groupés par deux ou trois
for x, z in ((-13.7, -9.5), (12.8, -5.5), (27, -14), (-30, 1.5), (18, 24), (-5, 21), (-19, 32), (8, 27), (30, 28), (-38, -5), (-41, 45), (41, 8), (24.5, -12.8), (-3, 26)): groupe(x, z, 1.7, rnd.choice((2, 3)), ['buisson_rond', 'buisson_bas', 'buisson_dense', 'buisson_dense', 'buisson_sauvage'])
# prairie : touffes par plaques, espaces ouverts entre les plaques
n = 0
for _ in range(4000):
    x, z = rnd.uniform(-52, 48), rnd.uniform(-26, 50); q = .5 + .3 * math.sin(x * .21 + 1) * math.cos(z * .19) + .2 * math.sin(x * .07 - z * .11)
    if q < .52 or rnd.random() > (q - .45) * 1.1 or n > 560: continue
    n += pose(rnd.choice(['herbe_courte'] * 4 + ['herbe_touffe'] * 3 + ['herbe_jaune'] * 2 + ['herbe_seche', 'herbe_ecrasee'] + (['herbe_haute'] if q > .72 else [])), x, z)
plan = json.load(open(os.path.join(R, 'monde', 'plan_pack01.json'))); plan['nom'] = 'Essai pack 02'; plan['objets'] += obj
json.dump(plan, open(os.path.join(R, 'monde', 'plan_pack02.json'), 'w'), ensure_ascii=False); json.dump(json.load(open(os.path.join(R, 'monde', 'pack01_terrain.json'))), open(os.path.join(R, 'monde', 'pack02_terrain.json'), 'w'))
print(len(obj), 'plantes posées')
