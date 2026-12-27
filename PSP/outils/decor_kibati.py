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
# 27/12 : sacs de sable arrondis en toile de jute, grandes herbes dorées, sol plus sec (images de référence de dev)
for _a, _m in (('brique', ('sac', os.path.join(RACINE, 'decors', 'kibati', 'sac.png'), 'couleur', 128, 1.0)), ('ouvertures', ('herbe_or', os.path.join(RACINE, 'decors', 'kibati', 'herbe_or.png'), 'vent', (256, 256), 1.0))):   # à la place de deux textures de maisons : il n'y en a pas dans la plaine
    MATERIAUX[MAT_ID[_a] - 1] = _m; MAT_ID[_m[0]] = MAT_ID.pop(_a); MAT_INFO[_m[0]] = _m
PALETTE_VILLE = ([164, 142, 84], [190, 164, 104], [136, 124, 74], [186, 146, 100], [206, 168, 120], [152, 118, 82])   # herbe rase dorée, terre ocre claire et poussiéreuse
KB_SACS = []
KB_PROF = [(.86, .02), (1.0, .40), (.66, .97), (-.66, .97), (-1.0, .40), (-.86, .02)]   # profil d'un sac : épaisseur, hauteur
def kb_sac(P, u, y, d0, dl, h, dp, tourne, ton):
    """un sac bombé : 4 sections de près (moins de 48 m), 2 au loin ; normales arrondies, donc lumière douce"""
    ct, st = math.cos(tourne), math.sin(tourne); o = np.array(P(0, 0, 0)); anc = objets.lod
    for lod, secs in ((1, ((-1, .60), (-.70, 1), (.70, 1), (1, .60))), (2, ((-1, .9), (1, .9)))):
        objets.lod = lod; R = []
        for a, k in secs:
            l = []
            for q, (cz, cy) in enumerate(KB_PROF):
                lx, lz = a * dl, cz * dp * (.45 + .55 * k); ly = (cy - .45) * h * k + .45 * h; n = np.array([a * (1 - k) * 1.6, (cy - .42) * 1.7, cz]); n /= np.linalg.norm(n)
                p = P(u + lx * ct + lz * st, y + ly, d0 - lx * st + lz * ct); pn = np.array(P(n[0] * ct + n[2] * st, n[1], -n[0] * st + n[2] * ct)) - o
                occ = .80 + .20 * min(1, max(0, (cy + (1 if y > .1 else .3)) / 1.2)); l.append((p, abgr(tuple(min(255, int(v * ton * occ)) for v in eclaire((232, 232, 232), pn))), (.5 + a * .5, q / 5 * 1.0)))
            R.append(l)
        for i in range(len(R) - 1):
            for j in range(5): A, B, C, D = R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]; objets.tri_uv((A[0], B[0], C[0]), (A[2], B[2], C[2]), (A[1], B[1], C[1]), 'sac'); objets.tri_uv((A[0], C[0], D[0]), (A[2], C[2], D[2]), (A[1], C[1], D[1]), 'sac')
        for l, s in ((R[0], -1), (R[-1], 1)):                       # les deux bouts
            for j in range(1, 5): t = [l[0], l[j], l[j + 1]]; t = t if s > 0 else t[::-1]; objets.tri_uv([q[0] for q in t], [(.04, q[2][1]) for q in t], [q[1] for q in t], 'sac')
    objets.lod = anc
def kb_sacs(x, z, yaw, l, rangs=4):
    """muret de sacs de sable en quinconce, un peu irrégulier ; même emprise et même hauteur de collision qu'avant"""
    P = repere(x, z, yaw, sol(x, z)); n = max(2, round(l / .62)); KB_SACS.append((x, z, l / 2 + .8))
    for r in range(rangs):
        for k in range(n - (r & 1)):
            u = -l / 2 + (k + .5 + (r & 1) * .5) * l / n
            if r == rangs - 1 and rangs > 3 and rnd_k.random() < .16: continue          # créneaux : la rangée du haut n'est pas parfaite
            kb_sac(P, u, r * .23 - (.12 if r == 0 else .02), rnd_k.uniform(-.03, .03), l / n * .54, .30 if r else .38, .29 - r * .012, rnd_k.uniform(-.09, .09), rnd_k.uniform(.84, 1.06))
    for k in range(2): kb_sac(P, rnd_k.uniform(-l / 2, l / 2), -.05, rnd_k.choice((-1, 1)) * rnd_k.uniform(.48, .62), .30, .26, .22, rnd_k.uniform(-.8, .8), rnd_k.uniform(.8, 1.0))   # sacs tombés au pied
    kb_solide(x, z, yaw, l / 2, .26, rangs * .23)
def kb_herbe(x, z, kind, h, larg, ton, lods=(1,)):
    """touffe dorée : deux plans croisés de près, un seul au loin ; le pied suit la pente"""
    U = {'haut': (0, .5, .5, 1), 'large': (0, 0, 1, .5), 'bas': (.5, .67, 1, 1)}[kind]; a0 = rnd_k.uniform(0, math.pi); anc = objets.lod; e = np.array(eclaire((255, 255, 255), np.array([0., 1., 0.]))) * ton
    c = [abgr(tuple(min(255, int(v * k)) for v in e)) for k in (.86, 1.25)]
    for lod in lods:
        objets.lod = lod
        for q in range(2 if lod == 1 else 1):
            a = a0 + q * math.pi / 2; dx, dz = math.cos(a) * larg / 2, math.sin(a) * larg / 2
            A, B = (x - dx, sol(x - dx, z - dz) - .04, z - dz), (x + dx, sol(x + dx, z + dz) - .04, z + dz); C, D = (B[0], B[1] + h, B[2]), (A[0], A[1] + h, A[2])
            objets.carte((A, B, C, D), (c[0], c[0], c[1], c[1]), 'herbe_or', ((U[0], U[3] - .004), (U[2], U[3] - .004), (U[2], U[1] + .012), (U[0], U[1] + .012)))
    objets.lod = anc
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

# ---- 27/12 : grandes herbes sèches en nappes, hors de la route, des sacs, des cratères et du sommet des buttes ; plus basses là où l'on se bat, pour ne cacher personne
kb_n = 0; kb_vides = [(a, b, r * 1.25) for a, b, r in PK.CRATERES] + [(a, b, 11) for a, b, *_ in PK.BUTTES] + KB_SACS + [(-5.6, 55.5, 1.2)]
for _ in range(40000):
    if kb_n >= 7600: break
    x, z = rnd_k.uniform(-150, 150), rnd_k.uniform(-150, 150); nappe = .62 * PK.bruit(x, z, .045, 31) + .38 * PK.bruit(x, z, .15, 32); d = min(PK.distance(x, z), PK.distance(x, z, PK.PISTE) + 1.2)
    if nappe < (.43 if abs(x) < 80 and abs(z) < 110 else .53) or d < 3.6 or any((x - a) ** 2 + (z - b) ** 2 < (r + .3) ** 2 for a, b, r in kb_vides): continue
    if 44 < z < 62 and abs(x) < 46 and rnd_k.random() < .75: continue                      # la ligne des FARDC : sol piétiné
    k = min(1, (nappe - .47) * 5); couloir = abs(x) < 34 and -100 < z < 50; h = (rnd_k.uniform(.38, .62) if couloir else rnd_k.uniform(.62, 1.15)) * (.75 + .35 * k); q = rnd_k.random()
    if q < .30: kb_herbe(x, z, 'bas', h * .62, rnd_k.uniform(.8, 1.2), rnd_k.uniform(.86, 1.08))
    elif q < .62: kb_herbe(x, z, 'haut', h, h * rnd_k.uniform(.85, 1.15), rnd_k.uniform(.86, 1.08))
    else: kb_herbe(x, z, 'large', h, h * rnd_k.uniform(2.0, 2.6), rnd_k.uniform(.88, 1.10), (1, 2) if rnd_k.random() < .55 else (1,))
    kb_n += 1
for _ in range(20000):   # petites touffes de près (moins de 20 m) : le sol ne paraît plus nu autour du joueur
    if kb_n >= 13500: break
    x, z = rnd_k.uniform(-70, 70), rnd_k.uniform(-108, 64)
    if min(PK.distance(x, z), PK.distance(x, z, PK.PISTE) + 1.2) < 3.0 or rnd_k.random() > .35 + PK.bruit(x, z, .09, 33) or any((x - a) ** 2 + (z - b) ** 2 < (r * .9) ** 2 for a, b, r in kb_vides): continue
    h = rnd_k.uniform(.16, .42); kb_herbe(x, z, 'bas' if rnd_k.random() < .7 else 'large', h, h * rnd_k.uniform(1.6, 2.6), rnd_k.uniform(.84, 1.06), (3,)); kb_n += 1
print('touffes dorées', kb_n)
