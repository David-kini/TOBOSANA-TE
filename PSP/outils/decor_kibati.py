"""La plaine de Kibati (mission 19, 26/12) : exécuté dans construire_monde.py après les packs, quand la carte est « kibati ».
   Ligne de sacs de sable des FARDC avec le drapeau, abris avancés dans la plaine, postes du M23 au nord et sur les buttes, épaves qui brûlent, petits arbres."""
if os.path.join(RACINE, 'outils') not in _sys.path: _sys.path.insert(0, os.path.join(RACINE, 'outils'))
import plan_kibati as PK
rnd_k = random.Random(280813); kb_BOIS = (104, 78, 52); kb_SAC = (178, 158, 118); kb_KAKI = (92, 98, 62); kb_BRULE = (44, 40, 38); kb_ROUILLE = (104, 66, 46)
_arbre_pack = arbre
def arbre(g, x, z, y, s, espece):   # petits arbres de plaine ; la lisière du bord est éclaircie pour garder l'horizon ouvert
    if g is objets and max(abs(x), abs(z)) > DEMI - 28 and rnd_k.random() < .62: return 0
    return _arbre_pack(g, x, z, y, s * .66, 'acacia' if espece not in ('buisson',) and rnd_k.random() < .7 else espece)
def kb_solide(x, z, yaw, hx, hz, h): th = math.radians(yaw); boites.append((x, z, hx, hz, math.cos(th), math.sin(th), h)); emprises.append((x, z, max(hx, hz)))
def kb_sacs(x, z, yaw, l, rangs=4):
    """muret de sacs de sable en quinconce"""
    P = repere(x, z, yaw, sol(x, z)); n = max(2, round(l / .62))
    for r in range(rangs):
        for k in range(n - (r & 1)):
            u = -l / 2 + (k + .5 + (r & 1) * .5) * l / n; j = rnd_k.uniform(.88, 1.08); d = .24 - r * .012
            boite(objets, P, u - l / n * .48, u + l / n * .48, r * .23 - (.35 if r == 0 else 0), r * .23 + .22, -d, d, tuple(int(v * j) for v in kb_SAC), mat=None)
    kb_solide(x, z, yaw, l / 2, .26, rangs * .23)
def kb_caisses(x, z, yaw, n=2, c=kb_KAKI):
    P = repere(x, z, yaw, sol(x, z))
    for k in range(n): boite(objets, P, -.5, .5, k * .45 - (.2 if k == 0 else 0), k * .45 + .43, -.35, .35, tuple(int(v * rnd_k.uniform(.9, 1.1)) for v in c), mat='bois' if c == kb_BOIS else None)
    kb_solide(x, z, yaw, .5, .35, .45 * n)
def kb_epave(x, z, yaw, camion=False):
    """véhicule détruit : châssis noirci, cabine ouverte, roues à plat ; il brûle encore"""
    P = repere(x, z, yaw, sol(x, z)); L = 2.9 if camion else 2.0; w = 1.1 if camion else .85; h = .95 if camion else .7
    boite(objets, P, -w, w, .32, h, -L, L, kb_BRULE, mat='tole_rouille'); boite(objets, P, -w, w, h, h + .55, L - .95, L, kb_ROUILLE, mat='tole_rouille')
    for a in (-w, w - .1): boite(objets, P, a, a + .1, h, h + .45, -L, .2, kb_ROUILLE, mat='tole_rouille'); boite(objets, P, a, a + .1, h, h + 1.0, .5, .62, kb_BRULE, mat=None); boite(objets, P, a, a + .1, h + .5, h + 1.0, L - 1.1, L - 1.0, kb_BRULE, mat=None)
    boite(objets, P, -w, w, h + 1.0, h + 1.08, .45, L - .95, kb_ROUILLE, bas=True, mat='tole_rouille')
    for a in (-w, w):
        for b in (-L * .62, L * .62): boite(objets, P, a - .13, a + .13, -.1, .58, b - .34, b + .34, (34, 32, 31), mat=None)
    kb_solide(x, z, yaw, w, L, h + .6); FEUX.append((x, sol(x, z) + h, z, .55, 1.5))
# ---- la ligne des FARDC (z = 50), ouverte au milieu pour la route
for x, z, yw, l in ((-37, 51, 6, 6), (-28.5, 50, -4, 6), (-19, 50.5, 3, 7), (-9.5, 49.5, 0, 5.4), (8.5, 49.5, 0, 5.4), (18, 50.5, -4, 7), (28, 50, 4, 6), (37, 51.5, -8, 6)): kb_sacs(x, z, yw, l)
for x, z, yw, n in ((-14, 53, 10, 2), (-13, 53.4, 70, 1), (13.5, 53, 0, 3), (23.5, 53.5, 30, 2), (-24, 53.5, 5, 2), (33, 54, 80, 1)): kb_caisses(x, z, yw, n)
# ---- abris avancés, pour progresser par bonds
for x, z, yw, l in ((-15, 29, 12, 3.6), (13, 22, -8, 3.6), (-9, 12, 4, 3.0), (9.5, 7, 8, 3.4), (-20, -3, 10, 3.2), (17, -11, -12, 3.2), (-9, -24, 0, 3.2), (12, -29, 6, 3.4), (-38, 6, 14, 3.2), (36, 2, -10, 3.2)): kb_sacs(x, z, yw, l, 3)
# ---- postes du M23 : caisses et sacs au nord, sommets des buttes, fosse du mortier (butte ouest)
for x, z, yw, l in ((-16, -46, 4, 3.6), (15, -50, -6, 3.6), (-28, -68, 10, 3.4), (-10, -84, 0, 3.6), (9, -88, 4, 3.4)): kb_sacs(x, z, yw, l, 3)
for a in (-50, 0, 50, 130, 230): t = math.radians(a); kb_sacs(-62 + 3.6 * math.sin(t), -34 + 3.6 * math.cos(t), a, 3.0, 3)
for x, z, yw in ((60, -43, 4), (55, -45, -30), (20, -81.5, 0), (24.5, -83, 25)): kb_sacs(x, z, yw, 2.8, 2)
for x, z, yw, n in ((-64.5, -36, 20, 2), (-60, -37.4, 60, 1), (62, -49, 10, 2)): kb_caisses(x, z, yw, n, kb_BOIS)
# ---- épaves et troncs brûlés
for x, z, yw, c in ((-26, 24, 38, False), (27, 9, 115, True), (-33, -24, 70, True), (24, -46, 20, False), (46, 34, 200, False)): kb_epave(x, z, yw, c)
for k, (a, b, r) in enumerate(PK.CRATERES):   # terre et pierres rejetées autour des cratères
    for q in range(7):
        t = q * .9 + k; xa, za = a + (r + .35) * math.cos(t), b + (r + .35) * math.sin(t); h = rnd_k.uniform(.10, .26)
        boite(objets, repere(xa, za, rnd_k.uniform(0, 90), sol(xa, za)), -h * 1.5, h * 1.5, -.15, h, -h, h, tuple(int(v * rnd_k.uniform(.8, 1.1)) for v in (96, 74, 56)), mat=None)
# ---- le drapeau de la RDC derrière la ligne : bleu ciel, bande rouge bordée de jaune, étoile jaune
x, z = -5.6, 55.5; P = repere(x, z, 0, sol(x, z)); boite(objets, P, -.06, .06, -.4, 8.4, -.06, .06, (190, 190, 186), mat=None); cercles.append((x, z, .3))
_kf = lambda u, v, s, d=0: P(.08 + u, 6.2 + v - .10 * math.sin(u * 2.2), s * (.01 + d) + .16 * math.sin(u * 2.4))
def kb_etoffe(p, c, d=0):
    for s in (1, -1):
        for k in range(1, len(p) - 1): t = [_kf(*p[0], s, d), _kf(*p[k], s, d), _kf(*p[k + 1], s, d)]; objets.tri(*(t if s > 0 else t[::-1]), c, mat=None)
def kb_bande(l, c, d):
    for k in range(6): u0, u1 = k * .5, k * .5 + .5; v = lambda u: u * 2 / 3; kb_etoffe([(u0, max(0, v(u0) - l)), (u1, max(0, v(u1) - l)), (u1, min(2, v(u1) + l)), (u0, min(2, v(u0) + l))], c, d)
for k in range(6): kb_etoffe([(k * .5, 0), (k * .5 + .5, 0), (k * .5 + .5, 2), (k * .5, 2)], (0, 122, 236))
kb_bande(.38, (247, 214, 24), .012); kb_bande(.27, (206, 16, 33), .024)
for k in range(5):
    a = math.pi / 2 + k * 2 * math.pi / 5; f = lambda r, t: (.52 + r * math.cos(t), 1.5 + r * math.sin(t))
    kb_etoffe([(.52, 1.5), f(.14, a - .63), f(.36, a), f(.14, a + .63)], (247, 214, 24), .012)
print('kibati : %d boîtes' % len(boites))
