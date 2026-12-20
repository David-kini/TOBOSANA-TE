#!/usr/bin/env python3
"""plan_zone.py ZONE : plan PSP d'une zone de la campagne (camps, goma, pinga, sud_kivu) -> monde/plan_<zone>.json, au format lu par construire_monde.py (MAKILA_ZONE=<zone>).
Source : PLANS/zone_<zone>_plan.json (jeu PC, 1024 m). On garde la fenêtre de 320 m du terrain exporté (monde/<zone>_terrain.json), on éclaircit les bâtiments (budget PSP),
on remplace les modèles absents du moteur PSP, et on place le départ, les combattants et les habitants (choix de conception v1.3)."""
import json, math, os, random, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZONE = sys.argv[1]
CFG = {   # fenêtre (x0, z0), plafond de bâtiments, nombre de M23 / civils, volcans à l'horizon, nom
    'camps': dict(cap=230, m23=13, civils=14, volcans=True, nom='Camps de déplacés à l\'ouest de Goma (zone 3, version PSP)'),
    'goma': dict(cap=150, m23=13, civils=12, volcans=True, nom='Goma sous tension (zone 4, version PSP)'),
    'pinga': dict(cap=150, m23=12, civils=10, volcans=False, nom='Hauteurs de Pinga (zone 5, version PSP)'),
    'sud_kivu': dict(cap=150, m23=12, civils=10, volcans=False, nom='Rive du lac, Minova (zone 6, version PSP)'),
}[ZONE]
T = json.load(open(os.path.join(R, 'monde', '%s_terrain.json' % ZONE)))
X0, Z0, TA = T['x0'], T['z0'], T['taille']; CX, CZ = X0 + TA / 2, Z0 + TA / 2
src = json.load(open('/home/user/tobosana-te/PLANS/zone_%s_plan.json' % ZONE))
def dedans(x, z, m=0): return abs(x - CX) < TA / 2 - m and abs(z - CZ) < TA / 2 - m
rnd = random.Random(2012)
def modele(o):
    m = o.get('model', ''); w, d = o.get('emprise', [8.0, 7.0])
    if m.startswith('camp/'):
        if 'latrines' in m or 'point_eau' in m: return 'maison_05_planches_appentis', [min(w, 5.0), min(d, 4.0)]
        if 'grande_tente' in m: return 'tente_makila', [max(w, 9.0), max(d, 6.0)]
        return 'tente_makila', [min(max(w, 3.5), 6.0), min(max(d, 3.0), 5.0)]
    if m.startswith('village/'):
        if 'ronde' in m: return 'maison_02_case_ronde', [w, d]
        if 'grenier' in m: return 'maison_05_planches_appentis', [min(w, 5.0), min(d, 4.0)]
        return 'maison_01_pise_chaume', [w, d]
    return m, [w, d]
bat = [o for o in src['objets'] if o['type'] == 'batiment' and dedans(o['x'], o['z'], 8)]
# éclaircissement : les bâtiments nommés d'abord, puis les autres à espacement croissant jusqu'au plafond
nommes = [o for o in bat if o.get('nom')]
autres = [o for o in bat if not o.get('nom')]
rnd.shuffle(autres)
sp = 4.0
while True:
    gardes = list(nommes)
    for o in autres:
        if all(math.hypot(o['x'] - g['x'], o['z'] - g['z']) >= sp for g in gardes): gardes.append(o)
    if len(gardes) <= CFG['cap']: break
    sp += 0.5
objets = []; occupe = []
for o in gardes:
    m, emp = modele(o)
    b = {'type': 'batiment', 'x': o['x'], 'z': o['z'], 'yaw': o.get('yaw', 0.0), 'model': m, 'emprise': [round(emp[0], 1), round(emp[1], 1)]}
    if o.get('nom'): b['nom'] = o['nom']
    objets.append(b); occupe.append((o['x'], o['z'], 0.5 * math.hypot(*emp) + 2.5))
for o in src['objets']:
    if o['type'] in ('place', 'arbre_isole') and dedans(o['x'], o['z'], 6): objets.append({k: v for k, v in o.items()})
for o in [o for o in src['objets'] if o['type'] == 'etal' and dedans(o['x'], o['z'], 8)][:8]: objets.append(dict(o))
for o in [o for o in src['objets'] if o['type'] == 'vehicule' and dedans(o['x'], o['z'], 8)][:6]: objets.append(dict(o))
# route et rues de la fenêtre
route = [q for q in src['route']['points'] if dedans(q[0], q[1], -45)]
rues = []
for r in src.get('rues', []):
    pts = [q for q in r['points'] if dedans(q[0], q[1], -20)]
    if len(pts) >= 2: rues.append(dict(r, points=pts))
# départ : sur la route, près du bord ouest de la fenêtre, regard vers le centre
cl = lambda v, lo, hi: max(lo, min(hi, v))
sd = [o for o in src['objets'] if o['type'] == 'depart']
if sd:   # départ d'origine du plan, ramené à 25 m à l'intérieur de la fenêtre
    dep = [cl(sd[0]['x'], X0 + 25, X0 + TA - 25), cl(sd[0]['z'], Z0 + 25, Z0 + TA - 25)]
elif len(route) >= 2:   # point de la route le plus à l'ouest, ramené à 25 m à l'intérieur de la fenêtre
    q0 = min(route, key=lambda q: q[0]); dep = [cl(q0[0], X0 + 25, X0 + TA - 25), cl(q0[1], Z0 + 25, Z0 + TA - 25)]
else:
    dep = [X0 + 25, CZ]
for _ in range(200):   # sorti des bâtiments
    if all(math.hypot(dep[0] - ox, dep[1] - oz) > orr + 2 for ox, oz, orr in occupe): break
    dep = [cl(dep[0] + rnd.uniform(-6, 6), X0 + 20, X0 + TA - 20), cl(dep[1] + rnd.uniform(-6, 6), Z0 + 20, Z0 + TA - 20)]
for _ in range(120):   # on rapproche le départ de la zone bâtie : premier bâtiment à ~22 m
    dmin = min(math.hypot(dep[0] - ox, dep[1] - oz) - orr for ox, oz, orr in occupe)
    if dmin < 22: break
    ux, uz = CX - dep[0], CZ - dep[1]; n = math.hypot(ux, uz) + 1e-6; dep = [dep[0] + ux / n * 2, dep[1] + uz / n * 2]
yaw = round(math.degrees(math.atan2(CX - dep[0], CZ - dep[1])), 1)
objets.append({'type': 'depart', 'x': round(dep[0], 1), 'z': round(dep[1], 1), 'yaw': yaw, 'note': 'sur la route, regard vers le centre de la zone'})
def libre(x, z, r=5.0):
    return dedans(x, z, 14) and all(math.hypot(x - ox, z - oz) > orr + r - 2.5 for ox, oz, orr in occupe)
def points(n, dmin, dmax, autour=None):
    res = []; tent = 0
    while len(res) < n and tent < 20000:
        tent += 1
        if autour: a = rnd.uniform(0, 6.283); d = rnd.uniform(0, 45); x = autour[0] + math.cos(a) * d; z = autour[1] + math.sin(a) * d
        else: x = rnd.uniform(X0, X0 + TA); z = rnd.uniform(Z0, Z0 + TA)
        dd = math.hypot(x - dep[0], z - dep[1])
        if not (dmin <= dd <= dmax) or not libre(x, z) or any(math.hypot(x - q[0], z - q[1]) < 8 for q in res): continue
        res.append((round(x, 1), round(z, 1), rnd.randrange(0, 360)))
    return res
centres = [(o['x'], o['z']) for o in objets if o['type'] == 'place'] or [(CX, CZ)]
m23 = []
for k in range(CFG['m23']):
    m23 += points(1, 60, 150, centres[k % len(centres)])
if len(m23) < CFG['m23']: m23 += points(CFG['m23'] - len(m23), 50, 160)
civils = points(CFG['civils'], 35, 150)
plan = {'nom': CFG['nom'], 'taille_m': [1024, 1024], 'relief': {}, 'route': {'points': route, 'largeur_m': src['route'].get('largeur_m', 7.0)}, 'rues': rues,
        'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
        'objets': objets, 'clairieres_foret': [c for c in src.get('clairieres_foret', []) if dedans(c['x'], c['z'], -10)] + [{'x': round(dep[0], 1), 'z': round(dep[1], 1), 'r': 16}],
        'spawns': {'m23': [list(q) for q in m23], 'civils': [list(q) for q in civils]},
        'volcans': CFG['volcans']}
json.dump(plan, open(os.path.join(R, 'monde', 'plan_%s.json' % ZONE), 'w'), ensure_ascii=False)
print(ZONE, 'bâtiments', len(gardes), 'sur', len(bat), '(espacement %.1f m)' % sp, '| objets', len(objets), '| M23', len(m23), 'civils', len(civils), '| départ', dep, 'yaw', yaw)
