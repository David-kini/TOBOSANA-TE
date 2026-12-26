"""Le camp des FARDC (missions 17 et 18, 26/12) : exécuté dans construire_monde.py après les packs, quand la carte est « camp_siege ».
   Clôture de tôles et de poteaux avec fil barbelé (elle arrête les gens et les balles), quatre portes, miradors, sacs de sable, drapeau, réserve d'eau, caisses, feux de camp."""
if os.path.join(RACINE, 'outils') not in _sys.path: _sys.path.insert(0, os.path.join(RACINE, 'outils'))
import plan_camp_siege as PC
rnd_c = random.Random(1718); cs_BOIS = (104, 78, 52); cs_SAC = (178, 158, 118); cs_KAKI = (92, 98, 62); cs_FER = (112, 104, 96)
def cs_poteau(x, z, h, r=.09): boite(objets, repere(x, z, rnd_c.uniform(-8, 8), sol(x, z)), -r, r, -.5, h, -r, r, cs_BOIS, mat='bois')
def cs_mur(x0, z0, x1, z1):
    """clôture d'un poteau à l'autre, tous les 3,8 m"""
    L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L / 3.8)); ux, uz = (x1 - x0) / L, (z1 - z0) / L; a = math.degrees(math.atan2(-uz, ux))
    for k in range(n):
        xa, za = x0 + ux * L * k / n, z0 + uz * L * k / n; l = L / n; xm, zm = xa + ux * l / 2, za + uz * l / 2; P = repere(xm, zm, a, sol(xm, zm)); cs_poteau(xa, za, 3.0)
        w = l / 2; m = w * rnd_c.uniform(-.15, .15); h1, h2 = rnd_c.uniform(2.2, 2.5), rnd_c.uniform(2.15, 2.5)
        for a0, a1, h in ((-w, m, h1), (m - .06, w, h2)):
            e = rnd_c.uniform(-.03, .03); t = rnd_c.random(); mat = 'tole' if t < .55 else 'tole_rouille'; c = (150, 154, 150) if mat == 'tole' else TOLE_ROUILLE
            for s in (1, -1):
                q = [P(a0, -.4, e + s * .015), P(a1, -.4, e + s * .015), P(a1, h, e + s * .015), P(a0, h, e + s * .015)]; objets.quad(*(q if s > 0 else q[::-1]), c, mat=mat)
        anc = objets.lod; objets.lod = 1                                       # barbelé : trois fils et des spires
        for y in (2.62, 2.80, 2.96): poutre(objets, P, (-w, y, 0), (w, y - .02, 0), .010, (70, 70, 72))
        for q in range(7): u = -w + l * (q + .5) / 7; poutre(objets, P, (u - .16, 2.60, .05), (u + .16, 2.98, -.05), .008, (84, 84, 86))
        objets.lod = anc
        boites.append((xm, zm, w + .05, .16, math.cos(math.radians(a)), math.sin(math.radians(a)), 2.6))
    cs_poteau(x1, z1, 3.0)
def cs_sacs(x, z, yaw, l, rangs=4, colli=True):
    """mur de sacs de sable, sacs en quinconce"""
    P = repere(x, z, yaw, sol(x, z)); n = max(2, round(l / .62)); objets.lod = 0
    for r in range(rangs):
        for k in range(n - (r & 1)):
            u = -l / 2 + (k + .5 + (r & 1) * .5) * l / n; j = rnd_c.uniform(.90, 1.08); c = tuple(int(v * j) for v in cs_SAC); d = .24 - r * .012; boite(objets, P, u - l / n * .48, u + l / n * .48, r * .23 - (.2 if r == 0 else 0), r * .23 + .22, -d, d, c, mat='enduit' if 'enduit' in MAT_ID else None)
    if colli: th = math.radians(yaw); boites.append((x, z, l / 2, .26, math.cos(th), math.sin(th), rangs * .23))
def cs_mirador(x, z, vx, vz):
    y = sol(x, z); yaw = math.degrees(math.atan2(vx, vz)); P = repere(x, z, yaw, y); H = 3.9
    for a in (-1.15, 1.15):
        for b in (-1.15, 1.15): poutre(objets, P, (a * 1.2, -.4, b * 1.2), (a, H + 2.1, b), .09, cs_BOIS)
    for a, b in (((-1.35, .3, 1.35), (1.2, H - .2, 1.2)), ((1.35, .3, -1.35), (-1.2, H - .2, -1.2)), ((1.35, .3, 1.35), (1.2, H - .2, -1.2)), ((-1.35, .3, -1.35), (-1.2, H - .2, 1.2))): poutre(objets, P, a, b, .05, cs_BOIS)
    boite(objets, P, -1.5, 1.5, H, H + .12, -1.5, 1.5, cs_BOIS, bas=True, mat='bois')
    for c, d, e, f in ((-1.5, 1.5, 1.36, 1.5), (-1.5, 1.5, -1.5, -1.36), (1.36, 1.5, -1.36, 1.36), (-1.5, -1.36, -1.36, 1.36)): boite(objets, P, c, d, H + .12, H + .95, e, f, cs_BOIS, mat='bois')
    for s in (1, -1): objets.quad(*[P(*q) for q in ((-1.8, H + 2.05, s * 1.85), (1.8, H + 2.05, s * 1.85), (1.8, H + 2.75, 0), (-1.8, H + 2.75, 0))], (150, 154, 150), True, mat='tole')
    objets.lod = 1
    for k in range(9): poutre(objets, P, (-.28, .35 + k * .4, -1.5 - .05 * (9 - k)), (.28, .35 + k * .4, -1.5 - .05 * (9 - k)), .03, cs_BOIS)
    for a in (-.3, .3): poutre(objets, P, (a, -.2, -2.0), (a, H + .5, -1.5), .035, cs_BOIS)
    objets.lod = 0
    th = math.radians(yaw)
    for a in (-1.35, 1.35):
        for b in (-1.35, 1.35): cercles.append((x + a * math.cos(th) + b * math.sin(th), z - a * math.sin(th) + b * math.cos(th), .16))
    emprises.append((x, z, 3))
X_, Z_, G_ = PC.CS_X, PC.CS_Z, PC.PORTE
for s in (-1, 1):
    cs_mur(-X_, s * Z_, -G_, s * Z_); cs_mur(G_, s * Z_, X_, s * Z_); cs_mur(s * X_, -Z_, s * X_, -G_); cs_mur(s * X_, G_, s * X_, Z_)
for x, z, vx, vz in ((-X_ + 3, -Z_ + 3, -1, -1), (X_ - 3, -Z_ + 3, 1, -1), (-X_ + 3, Z_ - 3, -1, 1), (X_ - 3, Z_ - 3, 1, 1), (-7.5, Z_ - 3, 0, 1), (7.5, -Z_ + 3, 0, -1)): cs_mirador(x, z, vx, vz)
# ---- les quatre portes : montants, linteau, sacs de part et d'autre, une chicane dehors
for nom, x, z, dx, dz in (('N', 0, -Z_, 0, -1), ('E', X_, 0, 1, 0), ('S', 0, Z_, 0, 1), ('O', -X_, 0, -1, 0)):
    yaw = math.degrees(math.atan2(dx, dz)); P = repere(x, z, yaw, sol(x, z)); h = 4.3 if nom == 'S' else 3.5
    for a in (-G_, G_): boite(objets, P, a - .17, a + .17, -.5, h, -.17, .17, cs_BOIS, mat='bois'); cercles.append((x + a * dz, z - a * dx, .2))
    boite(objets, P, -G_ - .3, G_ + .3, h - .35, h - .1, -.13, .13, cs_BOIS, bas=True, mat='bois')
    if nom == 'S':                                                            # la grande porte : le nom du camp, et le drapeau
        for s in (1, -1): q = [P(-2.2, h, s * .06), P(2.2, h, s * .06), P(2.2, h + .85, s * .06), P(-2.2, h + .85, s * .06)]; objets.quad(*(q if s > 0 else q[::-1]), (74, 86, 58), mat=None)
        for i, (c, w) in enumerate((((0, 127, 255), .5), ((247, 214, 24), .08), ((206, 16, 33), .22), ((247, 214, 24), .08))): u = -2.0 + sum((.5, .08, .22, .08)[:i]); q = [P(u, h + .12, .075), P(u + w, h + .12, .075), P(u + w, h + .73, .075), P(u, h + .73, .075)]; objets.quad(*q, c, mat=None)
        for k in range(5): u = -.75 + k * .55; q = [P(u, h + .28, .075), P(u + .38, h + .28, .075), P(u + .38, h + .57, .075), P(u, h + .57, .075)]; objets.quad(*q, (216, 210, 180), mat=None)
    for a in (-5.4, 5.4): px, _, pz = P(a, 0, -4.2); cs_sacs(px, pz, yaw, 2.8)
    for a in (-4.6, 4.8): px, _, pz = P(a, 0, 5.5); cs_sacs(px, pz, yaw + a * 3, 2.6)
    for a, b in ((-3.4, 11.5), (3.6, 15.0)):                                  # chevaux de frise
        px, _, pz = P(a, 0, b); Q = repere(px, pz, yaw + rnd_c.uniform(-14, 14), sol(px, pz)); poutre(objets, Q, (-1.3, .62, 0), (1.3, .62, 0), .07, cs_BOIS)
        for k in range(5): u = -1.1 + k * .55; poutre(objets, Q, (u, -.05, -.62), (u, 1.25, .62), .045, cs_BOIS); poutre(objets, Q, (u, -.05, .62), (u, 1.25, -.62), .045, cs_BOIS)
        th = math.radians(yaw); boites.append((px, pz, 1.3, .45, math.cos(th), math.sin(th), .9))
# ---- place centrale : le mât et le drapeau de la RDC, bleu ciel, bande rouge bordée de jaune, étoile
x, z = 8.6, -8.6; P = repere(x, z, 20, sol(x, z)); boite(objets, P, -.06, .06, -.4, 9.2, -.06, .06, (190, 190, 186), mat=None); cs_sacs(x, z, 0, 2.2, 2, False); cercles.append((x, z, .5))
_f = lambda u, v, s, d=0: P(.08 + u, 6.9 + v - .10 * math.sin(u * 2.2), s * (.01 + d) + .16 * math.sin(u * 2.4))
def cs_etoffe(p, c, d=0):                                                     # polygone convexe du drapeau (0..3 m sur 0..2 m), visible des deux côtés
    for s in (1, -1):
        for k in range(1, len(p) - 1): t = [_f(*p[0], s, d), _f(*p[k], s, d), _f(*p[k + 1], s, d)]; objets.tri(*(t if s > 0 else t[::-1]), c, mat=None)
for k in range(6): cs_etoffe([(k * .5, 0), (k * .5 + .5, 0), (k * .5 + .5, 2), (k * .5, 2)], (0, 122, 236))
def cs_bande(l, c, d):
    for k in range(6): u0, u1 = k * .5, k * .5 + .5; v = lambda u: u * 2 / 3; cs_etoffe([(u0, max(0, v(u0) - l)), (u1, max(0, v(u1) - l)), (u1, min(2, v(u1) + l)), (u0, min(2, v(u0) + l))], c, d)
cs_bande(.38, (247, 214, 24), .012); cs_bande(.27, (206, 16, 33), .024)
for k in range(5): a = math.pi / 2 + k * 2.5133; cs_etoffe([(.52, 1.5), (.52 + .32 * math.cos(a - .32) * .5, 1.5 + .32 * math.sin(a - .32) * .5), (.52 + .32 * math.cos(a), 1.5 + .32 * math.sin(a)), (.52 + .32 * math.cos(a + .32) * .5, 1.5 + .32 * math.sin(a + .32) * .5)], (247, 214, 24), .012)
# ---- matériel : caisses, fûts, réserve d'eau, filets, tables
def cs_caisse(x, z, yaw, a=.5, b=.35, h=.45, c=cs_KAKI, n=1):
    P = repere(x, z, yaw, sol(x, z))
    for k in range(n): boite(objets, P, -a, a, k * h, k * h + h - .02, -b, b, tuple(int(v * rnd_c.uniform(.9, 1.1)) for v in c), mat='bois' if c == cs_BOIS else None)
    th = math.radians(yaw); boites.append((x, z, a, b, math.cos(th), math.sin(th), h * n)); emprises.append((x, z, 1))
for x, z, yw, n in ((-10, -27, 5, 2), (-11.4, -27.2, 0, 3), (-10.4, -29, 80, 1), (-28, -20, 10, 2), (-29.3, -20.3, 4, 1), (12, -20, 90, 2), (28, -10.5, 0, 2), (-10.5, 22, 90, 1), (-9.6, 23.8, 70, 2)): cs_caisse(x, z, yw, n=n)
for x, z in ((-46, -14), (-45.2, -14.5), (-45.6, -13.2), (-32, -13), (48, -8), (48.7, -8.6)): cylindre(objets, repere(x, z, 0, sol(x, z)), .3, -.1, .88, 8, (70, 88, 104), haut=True); cercles.append((x, z, .32))
x, z = 9.5, 9.0; P = repere(x, z, 0, sol(x, z)); boite(objets, P, -1.3, 1.3, 0, 1.0, -.9, .9, cs_BOIS, mat='bois'); boite(objets, P, -1.15, 1.15, 1.0, 2.1, -.8, .8, (226, 226, 218), mat=None); boites.append((x, z, 1.3, .9, 1.0, 0.0, 2.1)); emprises.append((x, z, 2.2))   # la citerne d'eau
for x, z in ((8, 26.5), (27.5, 26), (-32, 38), (37.5, -18.5), (-30, -37), (18, 5.5)):   # feux de cuisine, pierres autour
    FEUX.append((x, sol(x, z), z, .28, .75)); emprises.append((x, z, 1.2))
    for k in range(6): a = k * 1.047; xa, za = x + .48 * math.cos(a), z + .48 * math.sin(a); boite(objets, repere(xa, za, k * 50, sol(xa, za)), -.12, .12, -.05, .15, -.1, .1, (96, 90, 84), mat=None)
for x, z, yw in ((-33, 13, 0), (-33, 23, 0), (-33, 33, 0)):                   # auvents des blessés : quatre perches, une bâche
    P = repere(x, z, yw, sol(x, z))
    for a in (-3.2, 3.2):
        for b in (-2.0, 2.0): poutre(objets, P, (a, -.3, b), (a, 2.35 if b > 0 else 2.0, b), .05, cs_BOIS); cercles.append((x + a, z + b, .1))
    for s in (0, 1): q = [P(-3.5, 2.0, -2.3), P(3.5, 2.0, -2.3), P(3.5, 2.40, 2.3), P(-3.5, 2.40, 2.3)]; objets.quad(*(q if s else q[::-1]), (196, 190, 168), mat='bache')
    for k in range(4): objets.quad(*[P(*q) for q in ((-2.9 + k * 1.6, .06, -1.3), (-2.9 + k * 1.6, .06, 1.0), (-2.0 + k * 1.6, .06, 1.0), (-2.0 + k * 1.6, .06, -1.3))], (128, 116, 92) if k % 2 else (92, 104, 110), mat=None)   # nattes
    emprises.append((x, z, 4.2))
print('camp : %d boîtes' % len(boites))
