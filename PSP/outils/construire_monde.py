#!/usr/bin/env python3
"""Construit data/kivunda.mkw : la carte de Kivunda (territoire de Rutshuru) pour MAKILA PSP.

Sources : PLANS/zone_kivunda_plan.json du jeu PC (maisons, rues, places, véhicules, clairières)
          + monde/kivunda_terrain.json (hauteurs et sols exportés du jeu PC par TESTS/psp_export.gd).
Style PSP : AUCUNE texture. Tout est en couleurs de sommets avec la lumière du soleil « cuite »
(facettes franches), brouillard dans le jeu. Petites forêts low-poly autour du village.

Format MKW1 (petit-boutiste) :
  'MKW1', nb_morceaux u32, x0 f32, z0 f32, pas f32, n u32, puis n*n hauteurs f32 (grille du sol)
  morceau : cx cy cz rayon (4 f32), nb_sommets_sol u16, nb_index_sol u16, nb_sommets_objets u32,
            sommets sol (u32 couleur ABGR + 3 f32), index u16 (+2 octets si impair),
            sommets objets (u32 + 3 f32, liste de triangles)
  horizon : nb u32 + sommets (u32 + 3 f32)
  boîtes  : nb u32 + (cx cz demi_x demi_z cos sin hauteur) 7 f32   -> murs, véhicules, étals
  cercles : nb u32 + (x z r) 3 f32                                  -> troncs
  points  : nb u32 + (type u32, x f32, z f32, angle f32)            -> 0 départ, 1 M23, 2 civil, 3 lieu nommé
"""
import json, math, struct, random, sys, os
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cross = np.cross
def _cross3(a, b, **k):
    """même calcul que np.cross, trois fois plus rapide pour deux vecteurs seuls (un million d'appels par carte)"""
    if len(a) != 3 or len(b) != 3 or getattr(a, 'ndim', 1) != 1 or getattr(b, 'ndim', 1) != 1 or k: return _cross(a, b, **k)
    x0, x1, x2 = a; y0, y1, y2 = b; return np.array([x1 * y2 - x2 * y1, x2 * y0 - x0 * y2, x0 * y1 - x1 * y0])
np.cross = _cross3
ZONE = os.environ.get('MAKILA_ZONE', 'kivunda')   # v1.3 : zone 2 = 'mabila' (MAKILA_ZONE=mabila ; plan : monde/plan_mabila.json, voir outils/plan_zone2.py)
RUINES = os.environ.get('MAKILA_RUINES') == '1' and ZONE == 'mabila'   # Mabila de la partie 2 (mission 9) : village en ruines ; écrit data/mabila_ruines.mkw, data/mabila.mkw n'est pas touché
NOM_SORTIE = ZONE + ('_ruines' if RUINES else '')
PLAN = sys.argv[1] if len(sys.argv) > 1 else ('/home/user/tobosana-te/PLANS/zone_kivunda_plan.json' if ZONE == 'kivunda' else os.path.join(RACINE, 'monde', 'plan_%s.json' % NOM_SORTIE))
TERR = os.path.join(RACINE, 'monde', '%s_terrain.json' % ZONE)
# 26/12 : cartes de la fin de la première partie ; elles se construisent comme une carte existante, plus leur propre décor (decor_passage.py, decor_camp_siege.py, decor_kibati.py)
ZONE_REELLE = ZONE; ZONE = {'passage': 'fuite', 'camp_siege': 'camps', 'kibati': 'camps', 'prairie': 'camps'}.get(ZONE, ZONE)
SORTIE = os.environ.get('MAKILA_SORTIE') or os.path.join(RACINE, 'data', '%s.mkw' % NOM_SORTIE)

plan = json.load(open(PLAN))
T = json.load(open(TERR))
N = T['n']; PAS = T['pas']
CX = T['x0'] + T['taille'] / 2; CZ = T['z0'] + T['taille'] / 2   # centre de la zone -> origine PSP
X0 = -T['taille'] / 2; Z0 = -T['taille'] / 2
H = np.array(T['hauteurs'], np.float32).reshape(N, N)
H -= float(H.min())          # le point le plus bas du sol est à y = 0
SOLS = np.array(T['sols'], np.float32).reshape(N, N, 5)
N_S, PAS_S = N, PAS          # grille de la carte des sols (4 m)
NB_TEX_MAX = 24              # comme MAX_TEX dans src/monde.c
# packs 01 à 03 (maisons, végétation, sols modélisés) dans les vraies cartes, voir decor_integration.py ; MAKILA_ANCIEN=1 : la carte d'avant
VILLES = ZONE in ('sud_kivu', 'mabila', 'pinga', 'camps') and os.environ.get('MAKILA_VILLES') != 'ancien'   # 25/12 : villes au niveau de Kivunda et de Goma (decor_villes.py)
PACKS = (ZONE in ('kivunda', 'camps', 'fuite') or VILLES) and os.environ.get('MAKILA_ANCIEN') != '1'
SOLS03 = PACKS or ZONE.startswith('pack03')
if PACKS:                    # sol à 2 m, exactement sur les triangles de la grille de 4 m
    _h = np.zeros((2 * N - 1, 2 * N - 1), np.float32); _h[::2, ::2] = H; _h[1::2, ::2] = (H[:-1] + H[1:]) / 2; _h[::2, 1::2] = (H[:, :-1] + H[:, 1:]) / 2; _h[1::2, 1::2] = (H[1:, :-1] + H[:-1, 1:]) / 2
    H = _h; N, PAS = 2 * N - 1, PAS / 2
DEMI = T['taille'] / 2 - 2.0
RUISSEAU2 = PACKS and ZONE == 'mabila' and os.environ.get('MAKILA_VILLAGE') != 'ancien'
if RUISSEAU2: exec(open(os.path.join(RACINE, 'outils', 'decor_mabila.py')).read()); H, RIVE_D = creuser(H)   # 27/12 : le lit du ruisseau, avant tout ce qui se pose sur le sol
rnd = random.Random(1992)    # année de naissance de Patrick : graine fixe, carte reproductible
_RND_GLOBAL = [rnd]
rnd_v = random.Random(31)    # variété de la végétation (espèces, branches) : tirage à part, ne décale pas le reste
rnd_e = random.Random(77)    # étals de marché (v0.9) : tirage à part

SOLEIL = np.array([0.45, 0.80, 0.40]); SOLEIL /= np.linalg.norm(SOLEIL)
CIEL_COUVERT = True   # v1.1 (demande de dev) : ciel chargé, pluie qui menace, ambiance de guerre ; False = ciel clair d'avant
AMB, DIF = (0.66, 0.30) if CIEL_COUVERT else (0.58, 0.54)   # v1.1 : ombres moins sombres (v1.0 : 0.50, 0.62) ; couvert : lumière diffuse, peu d'ombres dures
OMBRE_K = 0.55 if CIEL_COUVERT else 1.0   # les ombres portées au sol sont plus faibles sous un ciel couvert

CLIMAT04 = ZONE in ('kivunda', 'camps', 'fuite', 'mabila', 'goma', 'pinga', 'sud_kivu') and os.environ.get('MAKILA_ANCIEN') != '1' and os.environ.get('MAKILA_CLIMAT') != 'ancien'
if CLIMAT04:   # pack 04 : lumière naturelle de journée, ombres douces ; le ciel, les nuages et la visibilité sont faits par src/climat.c, mission par mission
    AMB, DIF, OMBRE_K = 0.64, 0.42, 0.72
LUM04 = CLIMAT04 and os.environ.get('MAKILA_LUMIERE') != 'ancien'   # pack 04, éclairage et ombres (outils/lumiere04.py)
if LUM04:   # côté ombre un peu plus sombre, dessus inchangés ; régions toujours couvertes : lumière plus diffuse
    AMB, DIF, OMBRE_K = (0.61, 0.46, 0.72) if ZONE in ('mabila', 'goma') else (0.57, 0.52, 0.80)
if ZONE == 'couchant':   # quartier d'essai au couchant : soleil bas et doré, ombres bleutées longues
    SOLEIL = np.array([-0.84, 0.44, -0.16]); SOLEIL /= np.linalg.norm(SOLEIL); CIEL_COUVERT = False; AMB, DIF, OMBRE_K = 0.42, 0.78, 1.0
if ZONE_REELLE == 'kibati':   # 26/12 : la bataille d'ouverture : soleil presque couché, devant le joueur (nord-ouest) ; même direction dans src/climat.c (C_COUCHANT)
    SOLEIL = np.array([-0.55, 0.30, -0.78]); SOLEIL /= np.linalg.norm(SOLEIL); AMB, DIF, OMBRE_K = 0.62, 0.86, 1.0
if ZONE_REELLE == 'prairie':   # 27/12 : la bataille d'ouverture sur la prairie au crépuscule : même soleil que prairie/outils/carte.py
    SOLEIL = np.array([-0.9674, 0.1478, -0.2056]); AMB, DIF, OMBRE_K = 0.56, 0.80, 1.0
ECLAIRAGE_V11 = True   # False = éclairage v1.0 (un seul facteur gris)
# v1.1 : éclairage hémisphérique cuit dans les couleurs de sommets (coût nul sur la PSP) : lumière du soleil chaude,
# ombre froide (ciel), rebond rougeâtre de la terre sur les faces tournées vers le sol. Moyenne ≈ v1.0 : la luminosité ne bouge pas.
if CIEL_COUVERT:   # soleil voilé (presque blanc), ciel gris-bleu, rebond de terre atténué
    TEINTE_SOLEIL = np.array([1.04, 0.99, 0.92]); TEINTE_CIEL = np.array([0.90, 0.97, 1.10]); TEINTE_SOL = np.array([1.08, 0.95, 0.82])
else:
    TEINTE_SOLEIL = np.array([1.14, 1.02, 0.78]); TEINTE_CIEL = np.array([0.82, 0.95, 1.22]); TEINTE_SOL = np.array([1.18, 0.96, 0.76])
if ZONE == 'couchant':
    TEINTE_SOLEIL = np.array([1.34, 1.04, 0.62]); TEINTE_CIEL = np.array([0.82, 0.90, 1.08]); TEINTE_SOL = np.array([1.08, 0.94, 0.80])
if CLIMAT04: TEINTE_SOLEIL = np.array([1.08, 1.01, 0.88]); TEINTE_CIEL = np.array([0.92, 0.98, 1.08]); TEINTE_SOL = np.array([1.08, 0.96, 0.84])
if ZONE_REELLE == 'prairie': TEINTE_SOLEIL = np.array([1.30, 0.98, 0.70]); TEINTE_CIEL = np.array([0.94, 0.92, 1.02]); TEINTE_SOL = np.array([1.04, 0.92, 0.80])
if ZONE_REELLE == 'kibati': TEINTE_SOLEIL = np.array([1.26, 1.04, 0.72]); TEINTE_CIEL = np.array([0.94, 0.95, 1.02]); TEINTE_SOL = np.array([1.12, 0.94, 0.80])
TEINTE_ZONE_FORCE = None
def eclaire(c, n):
    sun = max(0.0, float(np.dot(n, SOLEIL)))
    if not ECLAIRAGE_V11:
        k = AMB + DIF * sun
        return tuple(min(255, int(v * k)) for v in c)
    h = 0.5 + 0.5 * float(n[1])                                   # 1 = face vers le ciel, 0 = vers le sol
    amb = AMB * (TEINTE_CIEL * h + TEINTE_SOL * (1 - h)) * (0.86 + 0.28 * h)   # ciel plus lumineux que le sol
    k = amb + DIF * sun * TEINTE_SOLEIL
    TEINTE_ZONE = {'mabila': (0.80, 0.68, 0.62), 'goma': (0.88, 0.90, 0.96), 'camps': (1.02, 0.96, 0.86), 'pinga': (0.90, 1.0, 0.90), 'sud_kivu': (0.94, 0.99, 1.04)}
    if CLIMAT04: TEINTE_ZONE = {'mabila': (0.97, 0.95, 0.92), 'goma': (0.95, 0.97, 1.0), 'camps': (0.97, 0.97, 0.94), 'pinga': (0.96, 1.0, 0.94), 'sud_kivu': (0.97, 0.99, 1.01)}   # nuance de chaque région, sans voile brun ni gris
    if ZONE in TEINTE_ZONE: k = k * (np.array(TEINTE_ZONE[ZONE]) if TEINTE_ZONE_FORCE is None else TEINTE_ZONE_FORCE)
    if False: pass   # village en feu : lumière voilée de fumée, verts ternes, terre brûlée
    return tuple(min(255, int(v * kk)) for v, kk in zip(c, k))

def abgr(c):
    return 0xff000000 | (c[2] << 16) | (c[1] << 8) | c[0]

def sol(x, z):
    """hauteur du sol (même découpage en triangles que le rendu)"""
    fx = (x - X0) / PAS; fz = (z - Z0) / PAS
    i = min(max(int(fx), 0), N - 2); j = min(max(int(fz), 0), N - 2)
    u = min(max(fx - i, 0), 1); v = min(max(fz - j, 0), 1)
    h00, h10, h01, h11 = H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]
    if u + v <= 1:
        return h00 + (h10 - h00) * u + (h01 - h00) * v
    return h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v)

def rue(x, z):
    if SOLS03: return rue03(x, z)   # sol à 2 m : la forêt et les objets gardent les places de la grille à 4 m
    fx = int(round((x - X0) / PAS)); fz = int(round((z - Z0) / PAS))
    if 0 <= fx < N and 0 <= fz < N:
        return SOLS[fz, fx, 4]
    return 0.0

# ---------------------------------------------------------------- géométrie à facettes
# ---------------------------------------------------------------- petites textures PSP (comme les FPS de la PSP)
# « couleur » : la texture donne la couleur (briques, tôle, chaume...), le sommet ne donne que la lumière.
# « détail »  : texture grise (grain), le sommet donne la couleur (murs peints, sol, feuillage).
PH = '/home/user/tobosana-te/ASSETS/'
MATERIAUX = [  # nom, image source, mode, taille px, mètres par répétition
    ('sol', PH + 'textures/terrain/red_laterite_soil_stones/red_laterite_soil_stones_Diffuse_1k.jpg', 'detail', 256, 4.0),
    ('brique', PH + 'source/polyhaven/textures/large_red_bricks/large_red_bricks_Diffuse_1k.jpg', 'couleur', 256, 2.2),
    ('enduit', PH + 'source/polyhaven/textures/plastered_wall_04/plastered_wall_04_Diffuse_1k.jpg', 'detail', 256, 3.0),
    ('bois', PH + 'source/polyhaven/textures/wood_planks/wood_planks_Diffuse_1k.jpg', 'couleur', 128, 2.0),
    ('tole', PH + 'source/polyhaven/textures/corrugated_iron/corrugated_iron_Diffuse_1k.jpg', 'couleur', 128, 2.0),
    ('tole_rouille', PH + 'source/polyhaven/textures/rusty_corrugated_iron/rusty_corrugated_iron_Diffuse_1k.jpg', 'couleur', 128, 2.0),
    ('chaume', PH + 'source/polyhaven/textures/thatch_roof_angled/thatch_roof_angled_Diffuse_1k.jpg', 'detail', 128, 2.0),
    ('feuillage', PH + 'textures/terrain/leafy_grass/leafy_grass_Diffuse_1k.jpg', 'detail', 128, 2.5),
    ('ecorce', PH + 'models/vegetation/boma/pachira_aquatica_01/SHARED/tex/1K/pachira_aquatica_01_bark_diff_1k.jpg', 'detail', 64, 1.5),
    # textures à transparence (outils/textures_vegetation.py) : plans croisés des arbres, buissons, herbes, ombres
    ('feuilles', os.path.join(RACINE, 'monde', 'feuilles.png'), 'alpha', 256, 1.0),
    ('feuilles_sombre', os.path.join(RACINE, 'monde', 'feuilles_sombre.png'), 'alpha', 256, 1.0),
    ('touffe', os.path.join(RACINE, 'monde', 'touffe.png'), 'alpha', 128, 1.0),
    ('ombre', os.path.join(RACINE, 'monde', 'ombre.png'), 'ombre', 64, 1.0),
    ('ombre_douce', os.path.join(RACINE, 'monde', 'ombre_douce.png'), 'ombre', 64, 1.0),   # gaussienne : arbres, personnages (v0.8)   # mélangée (assombrit le sol)
]
MAT_ID = {m[0]: i + 1 for i, m in enumerate(MATERIAUX)}   # 0 = sans texture
MAT_INFO = {m[0]: m for m in MATERIAUX}
DEFAUT = [None]     # matériau implicite du bâtiment en cours

def mat_de(col):
    if col in (SOMBRE, VITRE): return None
    if col == BRIQUE: return 'brique'
    if col in (TOLE,): return 'tole'
    if col == TOLE_ROUILLE: return 'tole_rouille'
    if col == CHAUME: return 'chaume'
    if col in (BOIS, PORTE): return 'bois'
    return DEFAUT[0]

def uv_de(p, n, metres):
    if abs(n[1]) > 0.75:
        u, v = p[0], p[2]
    else:
        U = np.array([n[2], 0.0, -n[0]]); U /= np.linalg.norm(U)
        V = np.cross(n, U)
        if V[1] > 0: V = -V
        u, v = float(np.dot(p, U)), float(np.dot(p, V))
    return u / metres, v / metres

BRUTS = set()   # sommets des flammes et fumées peintes (pack 04 : la lumière cuite ne les assombrit pas)
LOD_BASE = 32   # identifiant de groupe = matériau + 32 x lod (0 toujours, 1 < 48 m, 2 >= 48 m, 3 < 20 m, 4 de 20 à 48 m) ; MKW3
class Geo:
    def __init__(self):
        self.lod = 0
        self.sombre = 1.0   # v1.3 : suie (bâtiments incendiés) : multiplie les couleurs de base
        self.t = []   # (position, couleur ABGR, matériau, (u, v)) par sommet, triangles
    def tri(self, a, b, c, col, recto_verso=False, mat='?'):
        a, b, c = np.array(a, float), np.array(b, float), np.array(c, float)
        n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-9: return
        n /= l
        if mat == '?': mat = mat_de(col)
        base = col
        if mat and MAT_INFO[mat][2] in ('couleur', 'couleur_p', 'brique_a'):
            base = (232, 232, 232)            # la texture donne la couleur
        elif mat:
            kk = min(1.22, 255.0 / max(1, max(col))) if ECLAIRAGE_V11 else 1.22   # v1.1 : sans écrêtage des couleurs claires (le blanc cassé ne virait plus au gris)
            base = tuple(min(255, int(v * kk)) for v in col)   # compense le gris moyen de la texture de détail
        if self.sombre != 1.0: base = tuple(int(v * self.sombre) for v in base)
        mid = MAT_ID.get(mat, 0) + LOD_BASE * self.lod; m = MAT_INFO[mat][4] if mat else 1.0
        k = abgr(eclaire(base, n))
        self.t += [(a, k, mid, uv_de(a, n, m)), (b, k, mid, uv_de(b, n, m)), (c, k, mid, uv_de(c, n, m))]
        if recto_verso:
            k2 = abgr(eclaire(base, -n))
            self.t += [(a, k2, mid, uv_de(a, -n, m)), (c, k2, mid, uv_de(c, -n, m)), (b, k2, mid, uv_de(b, -n, m))]
    def tri_brut(self, pts, cols):
        if LUM04: BRUTS.update(tuple(float(q) for q in p) for p in pts)
        """v1.3 : triangle émissif sans texture (flammes, fumée) : couleurs ABGR données telles quelles, visible des deux côtés"""
        mid = LOD_BASE * self.lod
        for p, c in zip(pts, cols): self.t.append((np.array(p, float), c, mid, (0.0, 0.0)))
        for p, c in zip(pts[::-1], cols[::-1]): self.t.append((np.array(p, float), c, mid, (0.0, 0.0)))
    def tri_uv(self, pts, uvs, cols, mat):
        """triangle aux UV et couleurs (ABGR déjà éclairées) donnés : plans de feuillage, ombres"""
        mid = MAT_ID[mat] + LOD_BASE * self.lod
        for p, uv, c in zip(pts, uvs, cols):
            self.t.append((np.array(p, float), c, mid, uv))
    def carte(self, P4, cols, mat, uv=((0, 1), (1, 1), (1, 0), (0, 0))):
        """plan à 4 coins (bas-g, bas-d, haut-d, haut-g), vu des deux côtés (la PSP n'écarte pas : cull coupé pour ces matériaux)"""
        a, b, c, d = P4
        self.tri_uv((a, b, c), (uv[0], uv[1], uv[2]), (cols[0], cols[1], cols[2]), mat)
        self.tri_uv((a, c, d), (uv[0], uv[2], uv[3]), (cols[0], cols[2], cols[3]), mat)
    def quad(self, a, b, c, d, col, rv=False, mat='?'):
        self.tri(a, b, c, col, rv, mat); self.tri(a, c, d, col, rv, mat)

def repere(cx, cz, yaw_deg, y0):
    th = math.radians(yaw_deg); cs, sn = math.cos(th), math.sin(th)
    def P(x, y, z):   # local -> monde (rotation Godot autour de Y)
        return (cx + x * cs + z * sn, y0 + y, cz - x * sn + z * cs)
    return P

def boite(g, P, x0, x1, y0, y1, z0, z1, col, haut=True, bas=False, cols=None, mat='?'):
    """pavé ; cols = couleurs par face (avant +z, arrière -z, droite +x, gauche -x) ; mat : matériau forcé"""
    ca = cols or {}
    g.quad(P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1), ca.get('av', col), mat=mat)
    g.quad(P(x1, y0, z0), P(x0, y0, z0), P(x0, y1, z0), P(x1, y1, z0), ca.get('ar', col), mat=mat)
    g.quad(P(x1, y0, z1), P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), ca.get('dr', col), mat=mat)
    g.quad(P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1), P(x0, y1, z0), ca.get('ga', col), mat=mat)
    if haut:
        g.quad(P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0), ca.get('ha', col), mat=mat)
    if bas:
        g.quad(P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1), col, mat=mat)

def plaque(g, P, x0, x1, y0, y1, z, col, dz=0.03):
    """fenêtre / porte : quad posé sur le mur avant (+z) ou arrière (z<0)"""
    if z >= 0:
        g.quad(P(x0, y0, z + dz), P(x1, y0, z + dz), P(x1, y1, z + dz), P(x0, y1, z + dz), col)
    else:
        g.quad(P(x1, y0, z - dz), P(x0, y0, z - dz), P(x0, y1, z - dz), P(x1, y1, z - dz), col)

def plaque_cote(g, P, z0, z1, y0, y1, x, col, dx=0.03):
    if x >= 0:
        g.quad(P(x + dx, y0, z1), P(x + dx, y0, z0), P(x + dx, y1, z0), P(x + dx, y1, z1), col)
    else:
        g.quad(P(x - dx, y0, z0), P(x - dx, y0, z1), P(x - dx, y1, z1), P(x - dx, y1, z0), col)

def toit_2pans(g, P, w, d, y, hf, col, deb=0.5, dessous=(70, 60, 50), pignons=None):
    """toit à deux pans, faîtage selon x ; pignons (triangles) en couleur des murs"""
    x0, x1 = -w / 2 - deb, w / 2 + deb; z0, z1 = -d / 2 - deb, d / 2 + deb
    g.quad(P(x0, y, z1), P(x1, y, z1), P(x1, y + hf, 0), P(x0, y + hf, 0), col)
    g.quad(P(x1, y, z0), P(x0, y, z0), P(x0, y + hf, 0), P(x1, y + hf, 0), col)
    g.quad(P(x0, y, z1), P(x0, y + hf, 0), P(x1, y + hf, 0), P(x1, y, z1), dessous)
    g.quad(P(x1, y, z0), P(x1, y + hf, 0), P(x0, y + hf, 0), P(x0, y, z0), dessous)
    if pignons:
        hp = hf * (d / 2) / (d / 2 + deb)
        g.tri(P(w / 2, y, d / 2), P(w / 2, y, -d / 2), P(w / 2, y + hp, 0), pignons)
        g.tri(P(-w / 2, y, -d / 2), P(-w / 2, y, d / 2), P(-w / 2, y + hp, 0), pignons)

def toit_4pans(g, P, w, d, y, hf, col, deb=0.5):
    x0, x1 = -w / 2 - deb, w / 2 + deb; z0, z1 = -d / 2 - deb, d / 2 + deb
    r = max(0.0, (w - d) / 2)
    a, b = P(-r, y + hf, 0), P(r, y + hf, 0)
    g.quad(P(x0, y, z1), P(x1, y, z1), b, a, col)
    g.quad(P(x1, y, z0), P(x0, y, z0), a, b, col)
    g.tri(P(x1, y, z1), P(x1, y, z0), b, col)
    g.tri(P(x0, y, z0), P(x0, y, z1), a, col)

def toit_appentis(g, P, w, d, y, hf, col, deb=0.5):
    x0, x1 = -w / 2 - deb, w / 2 + deb; z0, z1 = -d / 2 - deb, d / 2 + deb
    g.quad(P(x0, y, z1), P(x1, y, z1), P(x1, y + hf, z0), P(x0, y + hf, z0), col, True)

def cylindre(g, P, r, y0, y1, n, col, cx=0.0, cz=0.0, haut=False):
    for k in range(n):
        a0 = 2 * math.pi * k / n; a1 = 2 * math.pi * (k + 1) / n
        p0 = (cx + r * math.cos(a0), cz + r * math.sin(a0)); p1 = (cx + r * math.cos(a1), cz + r * math.sin(a1))
        g.quad(P(p1[0], y0, p1[1]), P(p0[0], y0, p0[1]), P(p0[0], y1, p0[1]), P(p1[0], y1, p1[1]), col)
        if haut:
            g.tri(P(cx, y1, cz), P(p1[0], y1, p1[1]), P(p0[0], y1, p0[1]), col)

def cone(g, P, r, y0, y1, n, col, cx=0.0, cz=0.0):
    for k in range(n):
        a0 = 2 * math.pi * k / n; a1 = 2 * math.pi * (k + 1) / n
        g.tri(P(cx + r * math.cos(a1), y0, cz + r * math.sin(a1)), P(cx + r * math.cos(a0), y0, cz + r * math.sin(a0)), P(cx, y1, cz), col)

# couleurs (sRGB) choisies d'après les photos de villages du Nord-Kivu
BRIQUE = (150, 72, 50); PISE = (158, 98, 62); ADOBE = (165, 108, 70); CREPI = (214, 200, 168)
TOLE = (128, 128, 132); TOLE_ROUILLE = (128, 74, 48); CHAUME = (152, 124, 76); BOIS = (112, 80, 52)
SOMBRE = (34, 30, 28); VITRE = (40, 52, 60); PORTE = (82, 52, 34); BETON = (150, 148, 140)
PEINTURES = [(222, 214, 170), (150, 190, 205), (160, 196, 140), (226, 170, 160), (230, 210, 120), (200, 200, 205)]
# v1.3 : chaque zone a sa propre architecture (couleurs des murs et des toits) et sa propre ambiance (sol, lumière, brume)
if ZONE == 'goma':      # ville de béton et de crépi gris, toits de tôle sombre, peintures passées
    CREPI = (186, 184, 176); BRIQUE = (118, 84, 70); TOLE = (92, 94, 100); TOLE_ROUILLE = (96, 80, 70)
    PEINTURES = [(196, 194, 186), (132, 150, 160), (168, 176, 150), (190, 150, 140), (200, 190, 140), (150, 152, 158)]
elif ZONE == 'pinga':   # hauts plateaux : terre et chaume neufs, tôle brune
    PISE = (140, 92, 60); ADOBE = (150, 100, 66); CHAUME = (160, 132, 82) if LUM04 else (178, 148, 86); TOLE_ROUILLE = (104, 72, 52); CREPI = (200, 186, 156)
elif ZONE == 'sud_kivu':   # rive du lac : murs blanchis, peintures claires et turquoise, tôle claire
    CREPI = (234, 228, 210); TOLE = (156, 164, 168); TOLE_ROUILLE = (132, 96, 78)
    PEINTURES = [(236, 236, 226), (128, 188, 198), (70, 150, 168), (222, 202, 152), (210, 170, 150), (186, 206, 190)]
elif ZONE == 'camps':   # poussière claire
    CREPI = (206, 192, 164); TOLE = (140, 138, 134)
ENSEIGNES = [(196, 40, 36), (230, 190, 30), (36, 90, 170), (220, 110, 30), (40, 140, 70)]

DETAILS = {'rnd': random.Random(5)}   # tirage à part pour les détails v0.8 (ne décale pas le reste de la carte)
CADRES = [(222, 216, 200), (60, 50, 42), (150, 60, 40), (40, 80, 110), (90, 110, 60)]
VOLETS = [(70, 110, 140), (60, 120, 80), (120, 80, 50), (170, 60, 45), (200, 190, 160)]
def fenetres(g, P, w, d, y0, y1, n_av, n_cote, porte=True, col_f=VITRE, col_p=PORTE, barreaux=False):
    """fenêtres et porte avec cadres (toujours), appuis, volets, barreaux et marche (de près seulement)"""
    r = DETAILS['rnd']
    cadre = r.choice(CADRES); volets = r.random() < 0.5; c_vol = r.choice(VOLETS)
    def une(x0, x1, z, avant):
        plaque(g, P, x0 - 0.09, x1 + 0.09, y0 - 0.09, y1 + 0.09, z, cadre, 0.02)
        plaque(g, P, x0, x1, y0, y1, z, col_f, 0.035)
        anc = g.lod; g.lod = 1
        s_ = 1 if z >= 0 else -1
        boite(g, P, x0 - 0.12, x1 + 0.12, y0 - 0.14, y0 - 0.06, min(z, z + s_ * 0.14), max(z, z + s_ * 0.14), (196, 190, 178))   # appui
        if volets:
            plaque(g, P, x0 - 0.5, x0 - 0.1, y0 - 0.05, y1 + 0.05, z, c_vol, 0.03)
            plaque(g, P, x1 + 0.1, x1 + 0.5, y0 - 0.05, y1 + 0.05, z, c_vol, 0.03)
        if barreaux:
            for k in range(4):
                bx = x0 + (x1 - x0) * (k + 0.5) / 4
                plaque(g, P, bx - 0.02, bx + 0.02, y0, y1, z, (50, 50, 50), 0.06)
        g.lod = anc
    if porte:
        plaque(g, P, -0.6, 0.6, 0.0, 2.2, d / 2, cadre, 0.02)
        plaque(g, P, -0.5, 0.5, 0.0, 2.1, d / 2, col_p, 0.035)
        anc = g.lod; g.lod = 1
        plaque(g, P, -0.42, 0.42, 1.15, 1.25, d / 2, tuple(int(v * 0.7) for v in col_p), 0.045)   # traverse de la porte
        boite(g, P, -0.75, 0.75, -0.3, 0.14, d / 2, d / 2 + 0.55, (150, 146, 138))                    # marche en ciment
        g.lod = anc
    xs = [(-w / 2 + w * (k + 0.5) / (n_av + 1)) for k in range(n_av + 1)]
    for k, x in enumerate(xs):
        if porte and abs(x) < 1.0: continue
        une(x - 0.45, x + 0.45, d / 2, True)
        une(x - 0.45, x + 0.45, -d / 2, False)
    for k in range(n_cote):
        z = -d / 2 + d * (k + 1) / (n_cote + 1)
        plaque_cote(g, P, z - 0.49, z + 0.49, y0 - 0.09, y1 + 0.09, w / 2, cadre, 0.02)
        plaque_cote(g, P, z - 0.4, z + 0.4, y0, y1, w / 2, col_f, 0.035)
        plaque_cote(g, P, z - 0.49, z + 0.49, y0 - 0.09, y1 + 0.09, -w / 2, cadre, 0.02)
        plaque_cote(g, P, z - 0.4, z + 0.4, y0, y1, -w / 2, col_f, 0.035)



rnd_c = random.Random(120)   # v1.0 lot 4 : cases rondes, boutiques, étages (tirages à part)
def case_ronde_v10(g, P, r):
    """case ronde en pisé à toit de chaume en 2 étages de paille, avec débord, poutres, porte à planches, petite fenêtre, soubassement"""
    n = 12; off = math.radians(15); R = rnd_c
    pise = tuple(min(255, int(v * R.uniform(0.92, 1.06))) for v in PISE)
    chaume = tuple(min(255, int(v * R.uniform(1.0, 1.25))) for v in CHAUME)
    if LUM04 and ZONE == 'pinga': chaume = tuple(int(v * 0.86) for v in chaume)   # pack 04 : paille moins jaune vif, comme les autres toits
    def ang(k): return math.pi / 2 + off + 2 * math.pi * k / n
    def pt(rr, y, k): return P(rr * math.cos(ang(k)), y, rr * math.sin(ang(k)))
    ap = r * math.cos(math.pi / n)            # apothème : la face de la porte est centrée sur +z
    for k in range(n):   # soubassement en saillie puis mur
        g.quad(pt(r + 0.1, -1.2, k + 1), pt(r + 0.1, -1.2, k), pt(r + 0.1, 0.4, k), pt(r + 0.1, 0.4, k + 1), (int(pise[0] * 0.72), int(pise[1] * 0.7), int(pise[2] * 0.68)), mat='enduit')
        g.quad(pt(r + 0.1, 0.4, k + 1), pt(r + 0.1, 0.4, k), pt(r, 0.4, k), pt(r, 0.4, k + 1), (int(pise[0] * 0.8), int(pise[1] * 0.78), int(pise[2] * 0.74)), mat='enduit')
        g.quad(pt(r, 0.4, k + 1), pt(r, 0.4, k), pt(r, 2.25, k), pt(r, 2.25, k + 1), tuple(int(v * (0.96 + 0.08 * ((k * 7) % 3) / 2)) for v in pise), mat='enduit')
    # toit : sous-face sombre, 2 étages de chaume, calotte, poteau de faîte
    for k in range(n):
        g.quad(pt(r, 2.25, k + 1), pt(r, 2.25, k), pt(r + 0.85, 2.1, k), pt(r + 0.85, 2.1, k + 1), (70, 52, 36), True)
        t = 0.9 + 0.2 * ((k * 5) % 4) / 3
        c1 = tuple(min(255, int(v * t)) for v in chaume); c2 = tuple(min(255, int(v * (1.02 + 0.1 * ((k * 3) % 3) / 2))) for v in chaume)
        a0, a1 = ang(k), ang(k + 1)
        g.tri(pt(r + 0.85, 2.1, k + 1), pt(r + 0.85, 2.1, k), pt(r + 0.45, 3.35, k), c1, True, mat='chaume')
        g.tri(pt(r + 0.85, 2.1, k + 1), pt(r + 0.45, 3.35, k), pt(r + 0.45, 3.35, k + 1), c1, True, mat='chaume')
        g.tri(pt(r + 0.55, 3.1, k + 1), pt(r + 0.55, 3.1, k), pt(0.0, 5.0, 0), c2, True, mat='chaume')
        g.quad(pt(r + 0.58, 3.05, k + 1), pt(r + 0.58, 3.05, k), pt(r + 0.5, 3.2, k), pt(r + 0.5, 3.2, k + 1), (int(chaume[0] * 0.7), int(chaume[1] * 0.7), int(chaume[2] * 0.7)), True)   # ligature entre étages
    anc = g.lod; g.lod = 3
    for k in range(n):   # bouts de poutres au débord (de près)
        g.quad(pt(r + 0.5, 2.05, k), pt(r + 0.92, 2.0, k), pt(r + 0.92, 2.1, k), pt(r + 0.5, 2.2, k), BOIS, True, mat='bois')
    g.lod = anc
    boite(g, P, -0.04, 0.04, 4.9, 5.5, -0.04, 0.04, BOIS, mat='bois')              # poteau de faîte
    cone(g, P, 0.28, 4.75, 5.35, 6, tuple(int(v * 0.85) for v in chaume))   # coiffe de paille au sommet
    # porte à planches avec cadre, linteau, 1 marche ; fenêtre opposée à volet
    z = ap + 0.015
    boite(g, P, -0.62, 0.62, 2.0, 2.16, ap - 0.05, ap + 0.08, BOIS, mat='bois')
    for sx in (-1, 1): boite(g, P, sx * 0.5 - 0.06 + (0.06 if sx > 0 else 0.06) * 0, sx * 0.5 + 0.06 + (0 if sx > 0 else 0), 0.0, 2.0, ap - 0.04, ap + 0.07, BOIS, mat='bois')
    plaque(g, P, -0.46, 0.46, 0.0, 1.96, z + 0.035, PORTE, 0.0)
    anc = g.lod; g.lod = 1
    for yy in (0.3, 1.0, 1.65): plaque(g, P, -0.44, 0.44, yy, yy + 0.09, z + 0.035, tuple(int(v * 0.72) for v in PORTE), 0.025)
    boite(g, P, -0.7, 0.7, -0.3, 0.14, ap, ap + 0.5, (150, 140, 128), mat='enduit')
    g.lod = anc
    ak = ang(6) - math.pi / 2 + math.pi / 2   # fenêtre sur la face opposée (z négatif)
    zf = -(ap + 0.02)
    boite(g, P, -0.34, 0.34, 1.05, 1.1, zf - 0.07, zf + 0.02, BOIS, mat='bois')
    plaque(g, P, -0.28, 0.28, 1.1, 1.75, zf, SOMBRE, -0.03)
    if R.random() < 0.6: plaque(g, P, -0.55, -0.3, 1.05, 1.8, zf, (70, 110, 140), -0.05)
    return 5.5

def renfort_boutique_v10(g, P, w, d, htop, hb, etage=False, rideau=False, auvent=0.0, enseigne=True):
    """détails neufs pour les boutiques et maisons à étage : soubassement, piliers d'angle, ceinture béton, rideau métallique,
    poteaux de l'auvent, enseigne lettrée (blocs). Tirages sur rnd_c uniquement (la carte ne bouge pas)."""
    R = rnd_c
    cim = (150, 146, 138)
    boite(g, P, -w / 2 - 0.05, w / 2 + 0.05, hb, 0.4, -d / 2 - 0.05, d / 2 + 0.05, (118, 112, 104), haut=True, mat='enduit')
    anc = g.lod; g.lod = 1
    for sx in (-1, 1):
        for sz in (-1, 1):
            xc, zc = sx * w / 2, sz * d / 2
            boite(g, P, xc - 0.15, xc + 0.15, 0.4, htop, zc - 0.15, zc + 0.15, cim, haut=False, mat='enduit')
    g.lod = anc
    boite(g, P, -w / 2 - 0.07, w / 2 + 0.07, htop - 0.22, htop, -d / 2 - 0.07, d / 2 + 0.07, cim, haut=False, mat='enduit')
    if etage:
        boite(g, P, -w / 2 - 0.08, w / 2 + 0.08, 3.05, 3.3, -d / 2 - 0.08, d / 2 + 0.08, cim, haut=True, mat='enduit')
    if rideau:   # rideau métallique roulant : cadre béton + lames horizontales (de près)
        x0, x1 = -w / 2 + 0.5, w / 2 - 0.5
        boite(g, P, x0 - 0.12, x0, 0.0, 2.45, d / 2, d / 2 + 0.09, cim, mat='enduit')
        boite(g, P, x1, x1 + 0.12, 0.0, 2.45, d / 2, d / 2 + 0.09, cim, mat='enduit')
        boite(g, P, x0 - 0.12, x1 + 0.12, 2.3, 2.45, d / 2, d / 2 + 0.09, cim, mat='enduit')
        anc = g.lod; g.lod = 3
        for k in range(10):
            yy = 0.15 + k * 0.21
            plaque(g, P, x0, x1, yy, yy + 0.04, d / 2, (92, 94, 98), 0.02)
        g.lod = anc
    if auvent:   # poteaux sous l'auvent
        anc = g.lod; g.lod = 1
        for sx in (-1, 1): boite(g, P, sx * (w / 2 - 0.25) - 0.06, sx * (w / 2 - 0.25) + 0.06, 0.0, 2.5, d / 2 + auvent - 0.1, d / 2 + auvent, BOIS, mat='bois')
        g.lod = anc
    # enseigne : blocs clairs figurant des lettres
    anc = g.lod; g.lod = 3
    y0s = 2.95 if not etage else 2.62
    xs = -w / 2 + 0.7
    while enseigne and xs < w / 2 - 1.0:
        lw = R.uniform(0.2, 0.4)
        boite(g, P, xs, xs + lw, y0s + 0.1, y0s + 0.38, d / 2 + 0.16, d / 2 + 0.2, (240, 236, 228), haut=False, mat=None)
        xs += lw + 0.15
    g.lod = anc

class NullGeo(Geo):
    """puits : consomme les tirages aléatoires du chemin v0.9 sans produire de triangles (v1.0 lot 3)"""
    def tri(self, *a, **k): pass
    def tri_uv(self, *a, **k): pass
    def carte(self, *a, **k): pass
    def quad(self, *a, **k): pass
GEN_V10 = {'maison_04_crepie_veranda': 'crepi', 'maison_07_longue_adobe': 'adobe', 'maison_08_cuisine_exterieure': 'brique', 'maison_09_peinte_barreaux': 'peint'}
rnd_k = {k: random.Random(90 + i) for i, k in enumerate(GEN_V10)}
EGLISE_V11 = True   # v1.1 : église peinte à deux tons
PROTO_MAISON_V10 = True   # False = maisons en briques de la v0.9
rnd_m = random.Random(88)   # v1.0 : tirages de la maison prototype (ne décale ni la carte ni les autres détails)
def maison_briques_v10(g, P, w, d, h, hb, toit_col, kind='brique', mur=None, r=None, barreaux=False):
    """v1.0 (PROTOTYPE) - maison en briques cuites à toit de tôle, typique du Nord-Kivu, remodélisée :
    soubassement en ciment en saillie, chaînages d'angle (piliers), linteaux et appuis en béton, fenêtres en retrait
    (cadre en saillie de 5 cm), volets en planches entrouverts, porte en planches avec cadre, linteau et 2 marches,
    toit : planches de rive, chevrons visibles sous le débord, faîtière, pierres posées sur la tôle (contre le vent).
    Les briques gardent leur texture (corrige v0.8 : la teinte variée faisait perdre la texture de briques)."""
    r = r or rnd_m
    MM = 'brique' if kind == 'brique' else 'enduit'   # v1.0 lot 3 : même construction pour crépi / adobe / murs peints
    brique = tuple(min(255, int(v * r.uniform(0.9, 1.05))) for v in (mur or BRIQUE))
    ciment = (int(150 * r.uniform(0.9, 1.05)),) * 2 + (140,)
    if kind in ('crepi', 'peint'): ciment = tuple(int(v * 0.62) for v in brique)   # soubassement peint plus sombre
    bois_c = (r.choice([(96, 66, 42), (70, 52, 38), (110, 84, 56)]))
    peint = r.choice([None, None, (70, 110, 140), (60, 120, 80), (150, 60, 45)])    # menuiseries peintes ou bois brut
    menuis = peint or bois_c
    # murs (briques texturées) + soubassement ciment en saillie
    boite(g, P, -w / 2 - 0.04, w / 2 + 0.04, hb, 0.45, -d / 2 - 0.04, d / 2 + 0.04, ciment, haut=True, mat='enduit')
    boite(g, P, -w / 2, w / 2, 0.45, h, -d / 2, d / 2, brique, haut=False, mat=MM)
    anc = g.lod; g.lod = 1
    # chaînages d'angle (piliers en briques en saillie)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * w / 2, sz * d / 2
            boite(g, P, x - 0.16, x + 0.16, 0.45, h, z - 0.16, z + 0.16, tuple(int(v * 0.93) for v in brique), haut=False, mat=MM)
    g.lod = anc
    # ceinture béton sous le toit
    boite(g, P, -w / 2 - 0.07, w / 2 + 0.07, h - 0.22, h, -d / 2 - 0.07, d / 2 + 0.07, ciment, haut=False, mat='enduit')
    def baie(x0, x1, y0, y1, face, porte=False):
        """face : +1 avant (z = d/2), -1 arrière ; ouverture en retrait derrière un cadre en saillie"""
        z = face * d / 2; s_ = face
        Z = lambda e: z + s_ * e
        # vitre / porte au nu du mur, cadre en saillie (4 montants), linteau et appui béton qui débordent
        plaque(g, P, x0, x1, y0, y1, z, SOMBRE if not porte else menuis, 0.012)
        for (a0, a1, b0, b1) in ((x0 - 0.08, x0, y0, y1), (x1, x1 + 0.08, y0, y1), (x0 - 0.08, x1 + 0.08, y1, y1 + 0.08)) + (((x0 - 0.08, x1 + 0.08, y0 - 0.08, y0),) if not porte else ()):
            boite(g, P, a0, a1, b0, b1, min(z, Z(0.06)), max(z, Z(0.06)), menuis, mat='bois' if not peint else None)
        boite(g, P, x0 - 0.25, x1 + 0.25, y1 + 0.08, y1 + 0.24, min(z, Z(0.08)), max(z, Z(0.08)), ciment, mat='enduit')   # linteau
        anc = g.lod; g.lod = 3   # petits détails : de près seulement (< 20 m)
        if not porte:
            boite(g, P, x0 - 0.14, x1 + 0.14, y0 - 0.16, y0 - 0.08, min(z, Z(0.16)), max(z, Z(0.16)), ciment, mat='enduit')   # appui
            # vitre : 4 carreaux (croisillon) ; volets en planches entrouverts
            plaque(g, P, x0, x1, y0, y1, z, VITRE, 0.02)
            plaque(g, P, (x0 + x1) / 2 - 0.02, (x0 + x1) / 2 + 0.02, y0, y1, z, menuis, 0.03)
            plaque(g, P, x0, x1, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, z, menuis, 0.03)
            if barreaux:   # grille de protection (maisons peintes à barreaux)
                for kb in range(5):
                    bx = x0 + (x1 - x0) * (kb + 0.5) / 5
                    plaque(g, P, bx - 0.015, bx + 0.015, y0, y1, z, (48, 48, 50), 0.06)
            if r.random() < 0.7:
                lv = (x1 - x0) / 2
                for cote, xa in ((-1, x0 - 0.08), (1, x1 + 0.08)):
                    ang = math.radians(r.uniform(100, 160))
                    xb = xa + cote * math.cos(math.pi - ang) * lv; eb = math.sin(math.pi - ang) * lv
                    for yy0, yy1 in ((y0, y1),):
                        g.quad(P(xa, yy0, Z(0.07)), P(xb, yy0, Z(0.07 + eb)), P(xb, yy1, Z(0.07 + eb)), P(xa, yy1, Z(0.07)), menuis, True, mat='bois' if not peint else None)
        else:
            # porte en planches : 3 traverses + poignée ; 2 marches en ciment
            for yy in (0.25, 1.05, 1.85):
                plaque(g, P, x0 + 0.04, x1 - 0.04, yy, yy + 0.1, z, tuple(int(v * 0.75) for v in menuis), 0.028)
            plaque(g, P, x1 - 0.16, x1 - 0.1, 1.0, 1.08, z, (180, 176, 160), 0.04)
            boite(g, P, x0 - 0.35, x1 + 0.35, -0.3, 0.22, min(z, Z(0.75)), max(z, Z(0.75)), ciment, mat='enduit')
            boite(g, P, x0 - 0.25, x1 + 0.25, -0.3, 0.42, min(z, Z(0.38)), max(z, Z(0.38)), ciment, mat='enduit')
        g.lod = anc
    baie(-0.5, 0.5, 0.42, 2.15, 1, porte=True)
    nf = 1 if w < 9 else 2
    xs = [(-w / 2 + w * (k + 0.5) / (nf + 1)) for k in range(nf + 1)]
    for x in xs:
        if abs(x) > 1.0: baie(x - 0.42, x + 0.42, 1.0, 1.85, 1)
        baie(x - 0.42, x + 0.42, 1.0, 1.85, -1)
    for sx in (-1, 1):   # fenêtre de pignon : plaque simple
        plaque_cote(g, P, -0.5, 0.5, 0.92, 1.93, sx * w / 2, menuis, 0.02)      # cadre (devant le mur)
        plaque_cote(g, P, -0.42, 0.42, 1.0, 1.85, sx * w / 2, SOMBRE, 0.04)     # vitre (devant le cadre : plus de z-fighting)
        plaque_cote(g, P, -0.025, 0.025, 1.0, 1.85, sx * w / 2, menuis, 0.05)
        plaque_cote(g, P, -0.42, 0.42, 1.405, 1.445, sx * w / 2, menuis, 0.05)
    # toit : tôle (texture) + planches de rive + chevrons + faîtière + pierres
    hf = 1.45 + r.uniform(-0.2, 0.25); deb = 0.6
    toit_2pans(g, P, w, d, h, hf, toit_col, deb=deb, pignons=brique)
    x0, x1 = -w / 2 - deb, w / 2 + deb; z0, z1 = -d / 2 - deb, d / 2 + deb
    pente = hf / (d / 2 + deb)
    anc = g.lod; g.lod = 1
    for sz in (-1, 1):   # planche de rive le long de l'égout
        zz = sz * (d / 2 + deb)
        boite(g, P, x0, x1, h - 0.16, h + 0.02, min(zz, zz - sz * 0.03), max(zz, zz - sz * 0.03), bois_c, mat='bois')
        g.lod = 3; nch = int(w / 1.1)
        for k in range(nch + 1):   # chevrons sous le débord (< 20 m)
            x = -w / 2 + w * k / max(1, nch)
            zz0 = sz * d / 2; zz1 = sz * (d / 2 + deb - 0.05)
            boite(g, P, x - 0.035, x + 0.035, h - 0.1 + 0.0, h + 0.0, min(zz0, zz1), max(zz0, zz1), bois_c, mat='bois', haut=False)
        g.lod = 1
    for sx in (-1, 1):   # planches de rive des pignons (rampants)
        xx = sx * (w / 2 + deb)
        for sz in (-1, 1):
            g.quad(P(xx, h - 0.12, sz * (d / 2 + deb)), P(xx, h + hf - 0.12, 0), P(xx, h + hf + 0.04, 0), P(xx, h + 0.04, sz * (d / 2 + deb)), bois_c, True, mat='bois')
    # faîtière (tôle pliée en V renversé)
    for sz in (-1, 1):
        g.quad(P(x0, h + hf + 0.03, 0), P(x1, h + hf + 0.03, 0), P(x1, h + hf - 0.2 * pente + 0.03, sz * 0.2), P(x0, h + hf - 0.2 * pente + 0.03, sz * 0.2),
               tuple(int(v * 0.85) for v in toit_col), True, mat='tole')
    g.lod = 3
    # pierres sur la tôle (on les pose pour que le vent n'arrache pas les feuilles de tôle)
    for k in range(r.randint(2, 6)):
        x = r.uniform(-w / 2, w / 2); zr = r.uniform(0.3, d / 2 + deb - 0.3) * r.choice((-1, 1))
        yr = h + hf - abs(zr) * pente
        pierre_toit = r.uniform(0.12, 0.22)
        boite(g, P, x - pierre_toit, x + pierre_toit, yr, yr + pierre_toit * 0.8, zr - pierre_toit * 0.8, zr + pierre_toit * 0.8,
              (int(110 * r.uniform(0.8, 1.1)),) * 3, mat=None)
    g.lod = anc

rnd_p = random.Random(140)   # v1.0 lot 7 : maisons en pisé (tirages à part, la carte ne bouge pas)
def maison_pise_v10(g, P, w, d, hb):
    """maison rectangulaire en pisé (terre sur ossature de perches) à toit de chaume en croupe, remodelée v1.0 :
    soubassement de pierres, bas de mur plus sombre (éclaboussures de pluie), perches visibles aux angles et sur les murs,
    un pan de terre tombé qui montre le clayonnage, sablière, petites fenêtres à volet en planches, porte à planches
    avec cadre et pierre de seuil, toit de chaume en 2 couches avec débord, sous-face, bouts de chevrons, frange et faîtage,
    2 perches fourchues sous le débord avant, banc, jarre et tas de bois (de près)."""
    R = rnd_p
    pise = tuple(min(255, int(v * R.uniform(0.9, 1.06))) for v in PISE)
    bas = tuple(int(v * 0.74) for v in pise)
    chaume = tuple(min(255, int(v * R.uniform(1.0, 1.2))) for v in CHAUME)
    perche = (96, 72, 50)
    hm = 2.45   # haut des murs
    # soubassement de pierres (en saillie), bas de mur sombre, mur
    boite(g, P, -w / 2 - 0.08, w / 2 + 0.08, hb, 0.32, -d / 2 - 0.08, d / 2 + 0.08, (112, 104, 94), haut=True, mat='enduit')
    boite(g, P, -w / 2, w / 2, 0.32, 0.8, -d / 2, d / 2, bas, haut=False, mat='enduit')
    boite(g, P, -w / 2, w / 2, 0.8, hm, -d / 2, d / 2, pise, haut=False, mat='enduit')
    anc = g.lod; g.lod = 1
    for sx in (-1, 1):   # perches d'angle (dépassent un peu du mur)
        for sz in (-1, 1):
            boite(g, P, sx * w / 2 - 0.07, sx * w / 2 + 0.07, 0.3, hm + 0.05, sz * d / 2 - 0.07, sz * d / 2 + 0.07, perche, haut=False, mat='bois')
    boite(g, P, -w / 2 - 0.06, w / 2 + 0.06, hm - 0.14, hm, -d / 2 - 0.06, d / 2 + 0.06, perche, haut=False, mat='bois')   # sablière
    g.lod = 3
    for sz in (-1, 1):   # perches intermédiaires à peine visibles sous la terre (de près)
        for k in range(1, int(w / 1.4)):
            x = -w / 2 + w * k / int(w / 1.4)
            if abs(x) < 0.9: continue
            boite(g, P, x - 0.035, x + 0.035, 0.85, hm - 0.14, sz * d / 2, sz * d / 2 + sz * 0.025, tuple(int(v * 0.86) for v in pise), haut=False, mat='enduit')
    # pan de terre tombé : clayonnage visible (côté +x)
    zc = R.uniform(-d / 4, d / 4); y0p = R.uniform(1.0, 1.3)
    plaque_cote(g, P, zc - 0.45, zc + 0.45, y0p, y0p + 0.6, w / 2, (64, 46, 32), 0.012)
    for k in range(4):
        yy = y0p + 0.06 + k * 0.15
        plaque_cote(g, P, zc - 0.45, zc + 0.45, yy, yy + 0.05, w / 2, perche, 0.03)
    for zz in (zc - 0.25, zc + 0.15):
        plaque_cote(g, P, zz - 0.03, zz + 0.03, y0p - 0.05, y0p + 0.65, w / 2, tuple(int(v * 0.8) for v in perche), 0.045)
    g.lod = anc
    # porte à planches : cadre, linteau, traverses, pierre de seuil
    z = d / 2
    boite(g, P, -0.6, 0.6, 1.9, 2.05, z, z + 0.08, perche, mat='bois')
    for sx in (-1, 1): boite(g, P, sx * 0.53 - 0.06, sx * 0.53 + 0.06, 0.32, 1.9, z, z + 0.07, perche, mat='bois')
    plaque(g, P, -0.47, 0.47, 0.32, 1.9, z, PORTE, 0.02)
    anc = g.lod; g.lod = 1
    for yy in (0.55, 1.15, 1.65): plaque(g, P, -0.45, 0.45, yy, yy + 0.08, z, tuple(int(v * 0.7) for v in PORTE), 0.05)
    boite(g, P, -0.65, 0.65, -0.3, 0.12, z, z + 0.45, (128, 122, 112), mat='enduit')
    g.lod = anc
    # petites fenêtres : cadre, ouverture sombre, volet en planches (fermé ou entrouvert)
    def fen(x, face):
        zf = face * d / 2
        for (a0, a1, b0, b1) in ((x - 0.4, x - 0.32, 1.1, 1.75), (x + 0.32, x + 0.4, 1.1, 1.75), (x - 0.4, x + 0.4, 1.75, 1.85), (x - 0.4, x + 0.4, 1.02, 1.1)):
            boite(g, P, a0, a1, b0, b1, min(zf, zf + face * 0.06), max(zf, zf + face * 0.06), perche, mat='bois')
        plaque(g, P, x - 0.32, x + 0.32, 1.1, 1.75, zf, SOMBRE, 0.012)
        if R.random() < 0.55:
            plaque(g, P, x - 0.3, x + 0.3, 1.12, 1.73, zf, (104, 76, 50), 0.035)
            anc = g.lod; g.lod = 3
            for kk in range(3): plaque(g, P, x - 0.3 + 0.2 * kk + 0.095, x - 0.3 + 0.2 * kk + 0.105, 1.12, 1.73, zf, (60, 42, 28), 0.05)
            g.lod = anc
    nf = 1 if w < 7 else 2
    for k in range(nf):
        x = (-w / 2 + w * (k + 0.5) / nf) if nf > 1 else -w / 4
        if abs(x) < 1.0: x = -w / 4
        fen(x, 1); fen(-x, -1)
    for sx in (-1, 1):   # fenêtres de côté : simple ouverture à cadre
        plaque_cote(g, P, -0.4, 0.4, 1.02, 1.85, sx * w / 2, perche, 0.02)
        plaque_cote(g, P, -0.32, 0.32, 1.1, 1.75, sx * w / 2, SOMBRE, 0.06)
    # toit de chaume en croupe : sous-face, couche basse (jupe), couche haute, frange, faîtage
    deb = 0.85; hf = 2.3 + R.uniform(-0.2, 0.2); y0 = hm - 0.1
    W, D = w / 2 + deb, d / 2 + deb
    def anneau(f, ex=0.0, dy=0.0):
        hw, hd = W - f * D + ex, D - f * D + ex
        return [P(-hw, y0 + f * hf + dy, hd), P(hw, y0 + f * hf + dy, hd), P(hw, y0 + f * hf + dy, -hd), P(-hw, y0 + f * hf + dy, -hd)]
    def bande_toit(A, B, col, mat='chaume', rv=True):
        for k in range(4):
            a0, a1, b0, b1 = A[k], A[(k + 1) % 4], B[k], B[(k + 1) % 4]
            if b0 == b1 or np.allclose(b0, b1): g.tri(a0, a1, b0, col, rv, mat=mat)
            else: g.quad(a0, a1, b1, b0, col, rv, mat=mat)
    mur = [P(-w / 2, hm, d / 2), P(w / 2, hm, d / 2), P(w / 2, hm, -d / 2), P(-w / 2, hm, -d / 2)]
    bande_toit(anneau(0.0, 0, -0.02), mur, (64, 48, 34), mat='bois')                          # sous-face
    c1 = tuple(int(v * 0.95) for v in chaume); c2 = tuple(min(255, int(v * 1.06)) for v in chaume)
    bande_toit(anneau(0.0), anneau(0.45), c1)                                                    # couche basse
    bande_toit(anneau(0.38, 0.16, 0.0), anneau(1.0, 0.0, 0.06), c2)                              # couche haute (recouvre la basse)
    bande_toit(anneau(0.38, 0.16, 0.0), anneau(0.4, 0.0, 0.0), tuple(int(v * 0.7) for v in chaume))   # bord de la couche haute
    anc = g.lod; g.lod = 1
    A = anneau(0.0)
    for k in range(4):   # frange de paille en dents de scie sous l'égout
        a, b = np.array(A[k]), np.array(A[(k + 1) % 4]); L = float(np.linalg.norm(b - a)); n = max(2, int(L / 0.32))
        for i in range(n):
            p0 = a + (b - a) * i / n; p1 = a + (b - a) * (i + 1) / n; pm = (p0 + p1) / 2 - np.array([0, 0.13 + 0.06 * ((i * 7) % 3), 0])
            g.tri(p0, p1, pm, tuple(int(v * 0.82) for v in chaume), True, mat='chaume')
    r = max(0.0, (w - d) / 2)   # faîtage : boudin de paille sombre
    boite(g, P, -r - 0.3, r + 0.3, y0 + hf - 0.05, y0 + hf + 0.16, -0.16, 0.16, tuple(int(v * 0.72) for v in chaume), mat='chaume')
    g.lod = 3
    for k in range(int(w / 0.6) + 1):   # bouts de chevrons sous le débord avant et arrière (de près)
        x = -w / 2 + w * k / int(w / 0.6)
        for sz in (-1, 1):
            g.quad(P(x - 0.03, hm - 0.02, sz * d / 2), P(x + 0.03, hm - 0.02, sz * d / 2), P(x + 0.03, y0 - 0.04, sz * (D - 0.1)), P(x - 0.03, y0 - 0.04, sz * (D - 0.1)), perche, True, mat='bois')
    g.lod = 1
    for sx in (-1, 1):   # 2 perches fourchues sous le débord avant
        x = sx * (w / 2 - 0.4)
        boite(g, P, x - 0.06, x + 0.06, 0.0, y0 - 0.06 - 0.1, D - 0.2 - 0.06, D - 0.2 + 0.06, perche, haut=False, mat='bois')
    g.lod = 3
    # banc contre le mur, jarre en terre cuite, petit tas de bois (de près)
    xb = R.choice((-1, 1)) * (w / 2 - 1.2)
    boite(g, P, xb - 0.7, xb + 0.7, 0.42, 0.48, z + 0.12, z + 0.42, (110, 80, 52), mat='bois')
    for sx in (-1, 1): boite(g, P, xb + sx * 0.6 - 0.04, xb + sx * 0.6 + 0.04, 0.0, 0.42, z + 0.2, z + 0.34, (90, 64, 42), haut=False, mat='bois')
    xj = -xb + R.uniform(-0.3, 0.3)
    cylindre(g, P, 0.2, 0.0, 0.3, 7, (150, 82, 52), cx=xj, cz=z + 0.35)
    cone(g, P, 0.22, 0.3, 0.55, 7, (140, 76, 48), cx=xj, cz=z + 0.35)
    for k in range(5):   # bûches empilées contre le pignon
        yy = 0.05 + (k // 3) * 0.11; zz = -d / 4 + (k % 3) * 0.12
        boite(g, P, -w / 2 - 0.6, -w / 2 - 0.08, yy, yy + 0.1, zz - 0.05, zz + 0.05, (118, 88, 60) if k % 2 else (96, 70, 46), mat='bois')
    g.lod = anc
    return hm + hf


def maison(g, o, y0):
    DEFAUT[0] = 'enduit'
    m = o.get('model', ''); w, d = o.get('emprise', [8.0, 7.0])
    w *= 0.9; d *= 0.9
    P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
    hb = -1.2   # fondation enterrée (pentes)
    h = 2.8; hauteur = h + 1.5
    if m == 'case_chaume':   # v1.3 : case de village (hauts plateaux, rive) : murs de pisé bas, grand toit de chaume à deux pans
        w = min(w, 6.5); d = min(d, 5.0)
        boite(g, P, -w / 2, w / 2, hb, 2.0, -d / 2, d / 2, PISE, haut=False)
        plaque(g, P, -0.45, 0.45, 0, 1.7, d / 2 + 0.02, PORTE)
        toit_2pans(g, P, w, d, 2.0, 2.3, CHAUME, 0.7, dessous=(90, 72, 44), pignons=PISE)
        return 4.4
    if m == 'tente_makila':   # v1.3 : abri de déplacés (camps) : bâche tendue sur une ossature basse, couleurs ternes
        BACHES = [(92, 112, 126), (186, 180, 160), (104, 110, 84), (150, 144, 128), (120, 96, 80)]
        col = BACHES[int(abs(o['x'] * 7 + o['z'] * 13)) % len(BACHES)]
        boite(g, P, -w / 2, w / 2, hb, 0.9, -d / 2, d / 2, col, haut=False)
        toit_2pans(g, P, w, d, 0.9, 0.95 if w < 8 else 1.6, col, 0.12, dessous=tuple(int(v * 0.7) for v in col), pignons=tuple(int(v * 0.85) for v in col))
        return 2.0
    if m == 'maison_02_case_ronde' and PROTO_MAISON_V10:
        return case_ronde_v10(g, P, min(w, d) / 2)
    if m == 'maison_02_case_ronde':
        r = min(w, d) / 2
        cylindre(g, P, r, hb, 2.4, 9, PISE)
        cone(g, P, r + 0.7, 2.3, 5.2, 9, CHAUME)
        plaque(g, P, -0.45, 0.45, 0, 1.9, r - 0.02, PORTE)
        return 5.0
    if m == 'maison_01_pise_chaume':
        gv = g
        if PROTO_MAISON_V10: g = NullGeo()   # v1.0 lot 7 : chemin v0.9 à vide (fenetres() tire sur DETAILS['rnd'] : mêmes tirages)
        boite(g, P, -w / 2, w / 2, hb, 2.5, -d / 2, d / 2, PISE, haut=False)
        fenetres(g, P, w, d, 1.0, 1.7, 1, 1)
        toit_4pans(g, P, w, d, 2.5, 2.6, CHAUME, 0.8)
        if PROTO_MAISON_V10: maison_pise_v10(gv, P, w, d, hb); return 5.0   # même hauteur qu'avant : collisions et ombre inchangées
        return 5.0
    if m == 'maison_05_planches_appentis':
        boite(g, P, -w / 2, w / 2, hb, 2.6, -d / 2, d / 2, BOIS, haut=False)
        fenetres(g, P, w, d, 1.1, 1.8, 1, 1)
        toit_appentis(g, P, w, d, 2.6, 0.9, TOLE_ROUILLE)
        if PROTO_MAISON_V10:   # v1.0 lot 4 : joints de planches verticales, poteaux d'angle, soubassement en pierres (de près)
            anc = g.lod; g.lod = 3
            for sz in (-1, 1):
                for k in range(int(w / 0.5)):
                    x = -w / 2 + 0.25 + k * 0.5
                    boite(g, P, x - 0.006, x + 0.006, 0.3, 2.6, sz * d / 2, sz * d / 2 + sz * 0.012, (62, 44, 30), haut=False, mat='bois')
            g.lod = 1
            for sx in (-1, 1):
                for sz in (-1, 1):
                    boite(g, P, sx * w / 2 - 0.1, sx * w / 2 + 0.1, 0.0, 2.6, sz * d / 2 - 0.1, sz * d / 2 + 0.1, (88, 62, 40), haut=False, mat='bois')
            boite(g, P, -w / 2 - 0.04, w / 2 + 0.04, hb, 0.3, -d / 2 - 0.04, d / 2 + 0.04, (120, 110, 98), haut=True, mat='enduit')
            g.lod = anc
        return 3.6
    if m in ('maison_11_etage_balcon', 'maison_12_boutique_etage'):
        c = rnd.choice(PEINTURES) if m == 'maison_11_etage_balcon' else CREPI
        boite(g, P, -w / 2, w / 2, hb, 5.8, -d / 2, d / 2, c, haut=False)
        fenetres(g, P, w, d, 1.0, 1.9, 2, 1, porte=True)
        fenetres(g, P, w, d, 3.9, 4.9, 2, 1, porte=False)
        if m == 'maison_12_boutique_etage':
            plaque(g, P, -w / 2 + 0.4, w / 2 - 0.4, 0.0, 2.4, d / 2, SOMBRE, 0.04)
            boite(g, P, -w / 2, w / 2, 2.6, 2.75, d / 2, d / 2 + 1.6, rnd.choice(ENSEIGNES), bas=True)
        else:
            boite(g, P, -w / 2 + 0.5, w / 2 - 0.5, 2.9, 3.05, d / 2, d / 2 + 1.4, BETON, bas=True)
            boite(g, P, -w / 2 + 0.5, w / 2 - 0.5, 3.05, 3.9, d / 2 + 1.3, d / 2 + 1.4, (230, 230, 225), haut=True)
        toit_4pans(g, P, w, d, 5.8, 1.4, TOLE)
        if PROTO_MAISON_V10: renfort_boutique_v10(g, P, w, d, 5.8, hb, etage=True, rideau=(m == 'maison_12_boutique_etage'), enseigne=(m == 'maison_12_boutique_etage'))
        return 7.2
    if m in ('maison_06_boutique',):
        c = rnd.choice(PEINTURES)
        boite(g, P, -w / 2, w / 2, hb, 3.0, -d / 2, d / 2, c, haut=False)
        plaque(g, P, -w / 2 + 0.5, w / 2 - 0.5, 0.0, 2.3, d / 2, SOMBRE)
        boite(g, P, -w / 2, w / 2, 2.7, 3.6, d / 2, d / 2 + 0.15, rnd.choice(ENSEIGNES))   # enseigne
        boite(g, P, -w / 2, w / 2, 2.5, 2.6, d / 2, d / 2 + 1.8, TOLE, bas=True)
        toit_appentis(g, P, w, d, 3.0, 0.7, TOLE)
        if PROTO_MAISON_V10: renfort_boutique_v10(g, P, w, d, 3.0, hb, rideau=True, auvent=1.8)
        return 3.8
    if m == 'maison_10_endommagee':
        boite(g, P, -w / 2, w / 2, hb, 2.7, -d / 2, d / 2, (70, 60, 52), haut=False)
        fenetres(g, P, w, d, 1.0, 1.8, 1, 1, col_f=SOMBRE, col_p=SOMBRE)
        # demi-toit effondré
        g.quad(P(-w / 2 - 0.4, 2.7, d / 2 + 0.4), P(0.3, 2.7, d / 2 + 0.4), P(0.3, 3.9, 0), P(-w / 2 - 0.4, 3.9, 0), (60, 55, 50), True)
        g.quad(P(0.5, 1.2, -d / 2), P(w / 2, 0.4, -d / 2 - 0.4), P(w / 2, 1.6, 0), P(0.5, 2.6, 0), TOLE_ROUILLE, True)
        return 3.9
    # maisons rectangulaires : briques / crépi / adobe / peintes
    if m == 'maison_03_briques_tole': c, toit = BRIQUE, rnd.choice([TOLE, TOLE_ROUILLE])
    elif m == 'maison_04_crepie_veranda': c, toit = CREPI, TOLE
    elif m == 'maison_07_longue_adobe': c, toit = ADOBE, TOLE_ROUILLE
    elif m == 'maison_08_cuisine_exterieure': c, toit = BRIQUE, TOLE_ROUILLE
    elif m == 'maison_09_peinte_barreaux': c, toit = rnd.choice(PEINTURES), TOLE
    else: c, toit = CREPI, TOLE
    rb = DETAILS['rnd']
    c = tuple(min(255, int(v * rb.uniform(0.88, 1.06))) for v in c)          # chaque maison un peu différente
    if m == 'maison_03_briques_tole' and PROTO_MAISON_V10:
        # mêmes tirages qu'en v0.9 sur rb (soubassement, barreaux, toit) : les autres maisons ne changent pas
        rb.choice([0, 1, 2, 3]); rb.random(); rb.choice(CADRES); rb.random(); rb.choice(VOLETS); rb.uniform(-0.25, 0.3)
        maison_briques_v10(g, P, w, d, h, hb, toit)
        return h + 1.5
    gv = None
    if m in GEN_V10 and PROTO_MAISON_V10:   # v1.0 lot 3 : géométrie neuve, mais le chemin v0.9 tourne à vide (mêmes tirages -> la carte ne bouge pas)
        gv = g; g = NullGeo()
    bande = rb.choice([tuple(int(v * 0.6) for v in c), (70, 62, 56), (120, 50, 40), (52, 70, 90)])   # soubassement peint
    boite(g, P, -w / 2, w / 2, hb, 0.6, -d / 2, d / 2, bande, haut=False)       # soubassement plus sombre
    boite(g, P, -w / 2, w / 2, 0.6, h, -d / 2, d / 2, c, haut=False)
    fenetres(g, P, w, d, 1.0, 1.8, 1 if w < 9 else 2, 1, barreaux=(m == 'maison_09_peinte_barreaux' or rb.random() < 0.25))
    boite(g, P, -w / 2 - 0.06, w / 2 + 0.06, h - 0.18, h, -d / 2 - 0.06, d / 2 + 0.06, tuple(int(v * 0.8) for v in c), haut=False)   # bandeau sous le toit
    toit_2pans(g, P, w, d, h, 1.5 + rb.uniform(-0.25, 0.3), toit, pignons=c)
    if gv is not None:
        g = gv
        maison_briques_v10(g, P, w, d, h, hb, toit, kind=GEN_V10[m], mur=c, r=rnd_k[m], barreaux=(m == 'maison_09_peinte_barreaux'))
    if m == 'maison_04_crepie_veranda':
        for x in (-w / 2 + 0.3, 0.0, w / 2 - 0.3):
            boite(g, P, x - 0.1, x + 0.1, 0, 2.6, d / 2 + 1.9, d / 2 + 2.1, (230, 225, 215), haut=False)
        g.quad(P(-w / 2 - 0.3, 2.7, d / 2 + 2.3), P(w / 2 + 0.3, 2.7, d / 2 + 2.3), P(w / 2 + 0.3, 3.0, d / 2), P(-w / 2 - 0.3, 3.0, d / 2), TOLE, True)
    if m == 'maison_08_cuisine_exterieure':
        P2 = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
        boite(g, P2, w / 2 + 0.6, w / 2 + 2.6, hb, 2.0, -d / 2, -d / 2 + 2.2, BOIS, haut=False)
        toit_appentis(g, P2, 0.1, 0.1, 2.0, 0.4, TOLE_ROUILLE, 0.0)
    return h + 1.5


# 24/12 (demande de dev : « on entre tous dans l'église, moi je suis dans la porte ») : église ouverte, vraie porte et vrai intérieur
EGLISES_OUVERTES = ('Église de Kivunda',)
EG_PORTE, EG_HAUT = 1.05, 3.0      # demi-largeur et hauteur du passage
boites_ouvertes = []; boites_eglise = []                 # collisions ajoutées à la toute fin de la liste (l'ordre des autres ne change pas)
def boite_percee(z_mur):
    """comme boite(), mais les faces avant et arrière qui traversent le passage (z > z_mur) sont percées"""
    def f(g, P, x0, x1, y0, y1, z0, z1, col, haut=True, bas=False, cols=None, mat='?'):
        if not (x0 < -EG_PORTE and x1 > EG_PORTE and z1 > z_mur and y0 < EG_HAUT): return boite(g, P, x0, x1, y0, y1, z0, z1, col, haut, bas, cols, mat)
        ca = cols or {}; a, h = EG_PORTE, EG_HAUT
        def face(z, avant, c):
            for (u0, u1, v0, v1) in ((x0, -a, y0, y1), (a, x1, y0, y1), (-a, a, max(h, y0), y1), (-a, a, y0, min(0.0, y1))):
                if v1 - v0 < 1e-3: continue
                if avant: g.quad(P(u0, v0, z), P(u1, v0, z), P(u1, v1, z), P(u0, v1, z), c, mat=mat)
                else: g.quad(P(u1, v0, z), P(u0, v0, z), P(u0, v1, z), P(u1, v1, z), c, mat=mat)
        face(z1, True, ca.get('av', col))
        if z0 > z_mur - 1.5: pass      # l'arrière du clocher est dans la nef : inutile
        else: g.quad(P(x1, y0, z0), P(x0, y0, z0), P(x0, y1, z0), P(x1, y1, z0), ca.get('ar', col), mat=mat)
        g.quad(P(x1, y0, z1), P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), ca.get('dr', col), mat=mat)
        g.quad(P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1), P(x0, y1, z0), ca.get('ga', col), mat=mat)
        if haut and y1 > h: g.quad(P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0), ca.get('ha', col), mat=mat)
        elif haut:
            for (u0, u1) in ((x0, -a), (a, x1)): g.quad(P(u0, y1, z1), P(u1, y1, z1), P(u1, y1, z0), P(u0, y1, z0), ca.get('ha', col), mat=mat)
    return f

def eglise_dedans(g, P, w, d, tz, sol_y):
    """intérieur : murs clairs, charpente, bancs, autel, grande croix, vantaux ouverts ; vu de près seulement (lod 1)"""
    anc = g.lod; g.lod = 1
    mur = (232, 220, 196); bas_ = (150, 96, 66); ep = 0.30; xi = w / 2 - ep; zf = -d / 2 + ep; zp = d / 2 - ep; zt = tz + 2.2; xt = 1.9; a, h = EG_PORTE, EG_HAUT; ciment = (176, 158, 132)
    def mur_x(x, z0, z1, y0, y1, c, vers):   # mur parallèle à z, vu du côté « vers »
        n = max(1, int(round((z1 - z0) / 3.0)))
        for k in range(n):
            q0, q1 = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            if vers > 0: g.quad(P(x, y0, q1), P(x, y0, q0), P(x, y1, q0), P(x, y1, q1), c, mat='enduit')
            else: g.quad(P(x, y0, q0), P(x, y0, q1), P(x, y1, q1), P(x, y1, q0), c, mat='enduit')
    def mur_z(z, x0, x1, y0, y1, c, vers):
        if vers > 0: g.quad(P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z), c, mat='enduit')
        else: g.quad(P(x1, y0, z), P(x0, y0, z), P(x0, y1, z), P(x1, y1, z), c, mat='enduit')
    # sol de ciment, du seuil à l'autel
    def dalle(x0, x1, z0, z1, y, c):
        nx, nz = max(1, int(round((x1 - x0) / 3))), max(1, int(round((z1 - z0) / 3)))
        for i in range(nx):
            for j in range(nz):
                u0, u1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx; v0, v1 = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                g.quad(P(u0, y, v1), P(u1, y, v1), P(u1, y, v0), P(u0, y, v0), c, mat='enduit')
    dalle(-xi, xi, zf, zp, sol_y, ciment); dalle(-xt, xt, zp, zt + 0.15, sol_y, ciment)
    dalle(-a - 0.5, a + 0.5, zt + 0.15, zt + 1.3, sol_y - 0.02, (140, 134, 122))   # seuil
    # nef
    for s in (-1, 1):
        mur_x(s * xi, zf, zp, 0.0, 1.2, bas_, -s); mur_x(s * xi, zf, zp, 1.2, 8.0, mur, -s)
        for (u0, u1) in ((a, xi),):
            x0, x1 = (u0, u1) if s > 0 else (-u1, -u0)
            mur_z(zp, x0, x1, 0.0, 8.0, mur, -1)
        x = s * xi                                  # fenêtres : le jour entre
        for k in range(4):
            z = -d / 2 + d * (k + 1) / 5; q = x - s * 0.03
            for (z0, z1, y0, y1, c, dq) in ((z - 0.72, z + 0.72, 2.38, 6.12, (120, 104, 84), 0), (z - 0.6, z + 0.6, 2.5, 6.0, (236, 242, 250), s * 0.03)):
                qq = q - dq; g.quad(P(qq, y0, z0), P(qq, y0, z1), P(qq, y1, z1), P(qq, y1, z0), c, True, mat=None)
    mur_z(zp, -a, a, h, 8.0, mur, -1)
    mur_z(zf, -xi, 0, 0.0, 8.0, (214, 196, 160), 1); mur_z(zf, 0, xi, 0.0, 8.0, (214, 196, 160), 1)
    f = 8.0 + 5.0 * (1 - 0.0) - 0.25                # sous la toiture
    n = 5
    for k in range(n):
        q0, q1 = zf + (zp - zf) * k / n, zf + (zp - zf) * (k + 1) / n
        g.quad(P(-xi, 8.0, q0), P(0, f, q0), P(0, f, q1), P(-xi, 8.0, q1), (120, 84, 54), True, mat='bois')
        g.quad(P(0, f, q0), P(xi, 8.0, q0), P(xi, 8.0, q1), P(0, f, q1), (120, 84, 54), True, mat='bois')
        if k: boite(g, P, -xi, xi, 7.85, 8.1, q0 - 0.12, q0 + 0.12, (112, 72, 42), bas=True, mat='enduit')    # entraits
    g.tri(P(-xi, 8, zf), P(xi, 8, zf), P(0, f, zf), (214, 196, 160), mat='enduit'); g.tri(P(xi, 8, zp), P(-xi, 8, zp), P(0, f, zp), mur, mat='enduit')
    # dessous du clocher : le passage
    for s in (-1, 1):
        mur_x(s * xt, zp, zt - ep, 0.0, 3.6, mur, -s)
        x0, x1 = (a, xt) if s > 0 else (-xt, -a)
        mur_z(zt - ep, x0, x1, 0.0, 3.6, mur, -1)
        mur_x(s * a, zt - ep, zt + 0.14, 0.0, h, (196, 186, 166), -s); mur_x(s * a, zp, d / 2 + 0.12, 0.0, h, (196, 186, 166), -s)
        # vantaux ouverts, rabattus contre les murs
        x = s * (xt - 0.10); boite(g, P, min(x, x + s * 0.06), max(x, x + s * 0.06), 0.05, 2.95, zt - ep - 1.05, zt - ep - 0.03, PORTE, mat='bois')
        for yy in (0.6, 1.5, 2.4): boite(g, P, min(x - s * 0.02, x), max(x - s * 0.02, x), yy, yy + 0.12, zt - ep - 1.03, zt - ep - 0.05, (70, 48, 32), mat='bois')
    mur_z(zt - ep, -a, a, h, 3.6, mur, -1)
    g.quad(P(-xt, 3.6, zp), P(xt, 3.6, zp), P(xt, 3.6, zt - ep), P(-xt, 3.6, zt - ep), (150, 120, 88), True, mat='bois')
    g.quad(P(-a, h, zt - ep), P(a, h, zt - ep), P(a, h, zt + 0.14), P(-a, h, zt + 0.14), (150, 140, 120), True, mat='enduit')
    g.quad(P(-a, h, zp), P(a, h, zp), P(a, h, d / 2 + 0.12), P(-a, h, d / 2 + 0.12), (150, 140, 120), True, mat='enduit')
    # bancs, autel, croix
    bancs = [(s, 7.2 - 3.0 * k) for k in range(5) for s in (-1, 1)]
    for s, z in bancs:
        x0, x1 = (1.45, 5.45) if s > 0 else (-5.45, -1.45)
        boite(g, P, x0, x1, 0.42, 0.48, z - 0.02, z + 0.40, (190, 100, 40), bas=True, mat='enduit')
        boite(g, P, x0, x1, 0.55, 0.92, z + 0.40, z + 0.46, (168, 84, 32), bas=True, mat='enduit')
        for x in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.1): boite(g, P, x - 0.04, x + 0.04, sol_y, 0.92, z, z + 0.44, (104, 64, 34), haut=False, mat='enduit')
    boite(g, P, -4.2, 4.2, sol_y - 0.05, 0.22, zf, zf + 3.4, (170, 160, 142), mat='enduit')                      # marche du choeur
    boite(g, P, -1.3, 1.3, 0.22, 1.15, zf + 1.5, zf + 2.3, (150, 94, 52), mat='enduit'); boite(g, P, -1.4, 1.4, 1.15, 1.2, zf + 1.42, zf + 2.38, (240, 236, 226), mat='enduit')
    boite(g, P, -0.55, 0.55, 0.72, 1.16, zf + 2.3, zf + 2.36, (240, 236, 226), mat='enduit'); boite(g, P, -0.06, 0.06, 0.78, 1.08, zf + 2.36, zf + 2.38, (170, 40, 36), mat=None); boite(g, P, -0.16, 0.16, 0.92, 1.0, zf + 2.36, zf + 2.38, (170, 40, 36), mat=None)
    boite(g, P, -0.13, 0.13, 2.4, 6.4, zf + 0.02, zf + 0.2, (104, 62, 34), bas=True, mat='enduit'); boite(g, P, -1.15, 1.15, 5.0, 5.28, zf + 0.02, zf + 0.2, (104, 62, 34), bas=True, mat='enduit')
    for s in (-1, 1): boite(g, P, s * 1.05 - 0.04, s * 1.05 + 0.04, 1.2, 1.42, zf + 1.86, zf + 1.94, (238, 232, 210), mat=None)      # cierges
    g.lod = anc
    # collisions, repère de l'église : (x, z, demi x, demi z, hauteur)
    H8 = 8.0; c = []
    c += [(0, -d / 2 + ep / 2, w / 2, ep / 2, H8)]
    for s in (-1, 1):
        c += [(s * (w / 2 - ep / 2), 0, ep / 2, d / 2, H8), (s * (a + w / 2) / 2, d / 2 - ep / 2 + 0.05, (w / 2 - a) / 2, ep / 2 + 0.05, H8),
              (s * (xt + 0.15), (d / 2 + zt) / 2, 0.15, (zt - d / 2) / 2, H8), (s * (a + 2.2) / 2, zt - ep / 2, (2.2 - a) / 2, ep / 2, H8)]
    c += [(s * 3.45, z + 0.2, 2.03, 0.26, 0.92) for s, z in bancs]
    c += [(0, zf + 1.9, 1.4, 0.5, 1.2)]
    return c

def eglise_v10(g, P, w, d, hb, tz, ouverte=False):
    """v1.0 : soubassement, contreforts, fenêtres à cadre et tête en arc, porte à double battant avec encadrement, ouïes du clocher, ceinture"""
    cim = (170, 164, 150); blanc = (226, 220, 204)
    boite = boite_percee(d / 2 - 0.5) if ouverte else globals()['boite']
    boite(g, P, -w / 2 - 0.1, w / 2 + 0.1, hb, 0.9, -d / 2 - 0.1, d / 2 + 0.1, (150, 140, 126), haut=True, mat='enduit')
    anc = g.lod; g.lod = 1
    for sx in (-1, 1):
        for k in range(5):   # contreforts entre les fenêtres
            z = -d / 2 + d * (k + 0.5) / 5 + (0.0)
            boite(g, P, sx * w / 2 - 0.25 if sx < 0 else w / 2, sx * w / 2 if sx < 0 else w / 2 + 0.25, 0.9, 7.6, z - 0.2, z + 0.2, blanc, haut=False, mat='enduit')
    g.lod = anc
    for sx in (-1, 1):   # fenêtres : cadre clair + tête en arc (triangle)
        for k in range(4):
            z = -d / 2 + d * (k + 1) / 5
            plaque_cote(g, P, z - 0.7, z + 0.7, 2.4, 6.1, sx * w / 2, cim, 0.05)       # cadre (offsets larges : vu de loin, le tampon de profondeur 16 bits est grossier)
            plaque_cote(g, P, z - 0.6, z + 0.6, 2.5, 6.0, sx * w / 2, (60, 80, 120), 0.10)
            g.tri(P(sx * w / 2 + sx * 0.05, 6.1, z - 0.7), P(sx * w / 2 + sx * 0.05, 6.1, z + 0.7), P(sx * w / 2 + sx * 0.05, 6.9, z), cim, True)
    boite(g, P, -w / 2 - 0.12, w / 2 + 0.12, 7.7, 8.0, -d / 2 - 0.12, d / 2 + 0.12, cim, haut=False, mat='enduit')   # corniche
    z = tz + 2.2
    boite(g, P, -1.3, 1.3, 0.0, 3.5, z, z + 0.14, cim, mat='enduit')                                           # encadrement du portail
    if not ouverte: plaque(g, P, -0.02, 0.02, 0.0, 3.2, z + 0.16, (40, 28, 20), 0.0)                              # joint des deux battants
    for yy in () if ouverte else (0.9, 1.8, 2.7): plaque(g, P, -0.95, 0.95, yy, yy + 0.08, z + 0.16, (60, 40, 28), 0.0)
    for (y0_, y1_) in ((9.9, 12.9),):   # ouïes du clocher sur les 4 faces
        plaque(g, P, -0.7, 0.7, y0_ + 0.5, y1_ - 0.2, z + 0.03, SOMBRE, 0.0)
        for sx in (-1, 1): plaque_cote(g, P, tz - 0.7, tz + 0.7, y0_ + 0.5, y1_ - 0.2, sx * 2.2, SOMBRE, 0.03)
        plaque(g, P, -0.7, 0.7, y0_ + 0.5, y1_ - 0.2, tz - 2.2, SOMBRE, -0.03)
    boite(g, P, -2.3, 2.3, 14.6, 15.0, tz - 2.3, tz + 2.3, cim, haut=False, mat='enduit')                       # corniche du clocher
    if EGLISE_V11:   # v1.1 : peinture à deux tons (ocre en bas, crème en haut), coulures sous corniches et appuis, fond de chaux sous le clocher
        och = (176, 112, 72); och2 = tuple(int(v * 0.9) for v in och)
        boite(g, P, -w / 2 - 0.06, w / 2 + 0.06, 0.9, 2.3, -d / 2 - 0.06, d / 2 + 0.06, och, haut=False, mat='enduit')
        boite(g, P, -2.26, 2.26, 0.9, 2.3, tz - 2.26, tz + 2.26, och2, haut=False, mat='enduit')
        boite(g, P, -w / 2 - 0.08, w / 2 + 0.08, 2.3, 2.42, -d / 2 - 0.08, d / 2 + 0.08, cim, haut=False, mat='enduit')   # filet de séparation
        boite(g, P, -2.28, 2.28, 2.3, 2.42, tz - 2.28, tz + 2.28, cim, haut=False, mat='enduit')
        for sx in (-1, 1):   # coulures de pluie sous chaque fenêtre (plaques sombres peu contrastées, écartées de 6 cm)
            for k in range(4):
                z = -d / 2 + d * (k + 1) / 5
                plaque_cote(g, P, z - 0.22, z + 0.22, 2.42, 5.6 if False else 2.45, sx * w / 2, (200, 194, 178), 0.14)
                plaque_cote(g, P, z - 0.16, z + 0.16, 0.9, 2.3, sx * w / 2, och2, 0.13)
        for (yy0, yy1) in ((6.9, 7.7),):
            for sx in (-1, 1):
                for k in range(5):
                    z = -d / 2 + d * (k + 0.5) / 5
                    plaque_cote(g, P, z - 0.16, z + 0.16, yy0, yy1, sx * w / 2, (196, 190, 176), 0.09)   # coulure sous la corniche
        zc = tz + 2.2   # croix sur le pignon du clocher
        plaque(g, P, -0.08, 0.08, 12.9, 14.3, zc, (236, 232, 222), 0.07); plaque(g, P, -0.45, 0.45, 13.5, 13.66, zc, (236, 232, 222), 0.07)

def ecole_v10(g, P, w, d, hb, etages, ht, bande):
    """v1.0 : cadres et appuis béton, pare-soleil, piliers, ceinture, porte à encadrement, auvent d'entrée"""
    cim = (176, 170, 156)
    n = int(w / 3.5)
    for e in range(etages):
        y = e * 3.3
        for k in range(n):
            x = -w / 2 + w * (k + 0.5) / n
            for face in (1, -1):
                z = face * d / 2
                for (a0, a1, b0, b1) in ((x - 0.8, x - 0.7, y + 1.1, y + 2.5), (x + 0.7, x + 0.8, y + 1.1, y + 2.5), (x - 0.8, x + 0.8, y + 2.4, y + 2.5)):
                    boite(g, P, a0, a1, b0, b1, min(z, z + face * 0.06), max(z, z + face * 0.06), cim, mat='enduit')
                anc = g.lod; g.lod = 3
                boite(g, P, x - 0.9, x + 0.9, y + 1.0, y + 1.1, min(z, z + face * 0.14), max(z, z + face * 0.14), cim, mat='enduit')   # appui
                boite(g, P, x - 0.95, x + 0.95, y + 2.5, y + 2.56, min(z, z + face * 0.3), max(z, z + face * 0.3), (120, 116, 106), mat=None)  # pare-soleil
                plaque(g, P, x - 0.02, x + 0.02, y + 1.2, y + 2.4, z, cim, 0.05)
                g.lod = anc
    if etages > 1: boite(g, P, -w / 2 - 0.06, w / 2 + 0.06, 3.1, 3.4, -d / 2 - 0.06, d / 2 + 0.06, cim, haut=True, mat='enduit')
    anc = g.lod; g.lod = 1
    for sx in (-1, 1):
        for sz in (-1, 1): boite(g, P, sx * w / 2 - 0.2, sx * w / 2 + 0.2, 1.0, ht, sz * d / 2 - 0.2, sz * d / 2 + 0.2, cim, haut=False, mat='enduit')
    g.lod = anc
    boite(g, P, -1.2, 1.2, 0.0, 2.6, d / 2, d / 2 + 0.1, cim, mat='enduit')                                    # encadrement de la porte
    boite(g, P, -1.6, 1.6, 2.9, 3.0, d / 2, d / 2 + 1.8, BETON, bas=True)                                      # auvent d'entrée
    for sx in (-1, 1): boite(g, P, sx * 1.5 - 0.1, sx * 1.5 + 0.1, 0.0, 2.9, d / 2 + 1.6, d / 2 + 1.8, cim, haut=False, mat='enduit')
    boite(g, P, -1.2, 1.2, 0.0, 0.2, d / 2 + 0.1, d / 2 + 1.0, (150, 146, 138), mat='enduit')                  # perron

def batiment_ville(g, o, y0):
    DEFAUT[0] = 'enduit'
    boite = globals()['boite']
    m = o['model'].split('/')[1]; w, d = o.get('emprise', [12.0, 10.0])
    w *= 0.92; d *= 0.92
    P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
    hb = -1.5
    if m == 'eglise_interieur':
        ouverte = o.get('nom') in EGLISES_OUVERTES and PROTO_MAISON_V10
        if ouverte: boite = boite_percee(d / 2 - 0.5)
        blanc = (236, 222, 190) if EGLISE_V11 else (226, 220, 204)   # v1.1 : crème chaud (en ombre, l'ancien blanc virait au gris)
        boite(g, P, -w / 2, w / 2, hb, 8.0, -d / 2, d / 2, blanc, haut=False)
        toit_2pans_z(g, P, w, d, 8.0, 5.0, (150, 60, 45), blanc)
        # fenêtres hautes en ogive (simplifiées), porte
        for k in range(4):
            z = -d / 2 + d * (k + 1) / 5
            plaque_cote(g, P, z - 0.6, z + 0.6, 2.5, 6.0, w / 2, (60, 80, 120))
            plaque_cote(g, P, z - 0.6, z + 0.6, 2.5, 6.0, -w / 2, (60, 80, 120))
        # clocher devant (+z)
        tz = d / 2 + 2.0
        boite(g, P, -2.2, 2.2, hb, 15.0, tz - 2.2, tz + 2.2, blanc, haut=False)
        if not ouverte: plaque(g, P, -1.0, 1.0, 0.0, 3.2, tz + 2.2, PORTE)
        plaque(g, P, -0.6, 0.6, 10.5, 12.5, tz + 2.2, SOMBRE)
        Pt = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
        g.tri(Pt(-2.5, 15, tz + 2.5), Pt(2.5, 15, tz + 2.5), Pt(0, 19.5, tz), (150, 60, 45))
        g.tri(Pt(2.5, 15, tz + 2.5), Pt(2.5, 15, tz - 2.5), Pt(0, 19.5, tz), (150, 60, 45))
        g.tri(Pt(2.5, 15, tz - 2.5), Pt(-2.5, 15, tz - 2.5), Pt(0, 19.5, tz), (150, 60, 45))
        g.tri(Pt(-2.5, 15, tz - 2.5), Pt(-2.5, 15, tz + 2.5), Pt(0, 19.5, tz), (150, 60, 45))
        boite(g, P, -0.1, 0.1, 19.3, 21.5, tz - 0.1, tz + 0.1, (240, 240, 235))
        boite(g, P, -0.6, 0.6, 20.5, 20.7, tz - 0.1, tz + 0.1, (240, 240, 235))
        if PROTO_MAISON_V10: eglise_v10(g, P, w, d, hb, tz, ouverte)
        if ouverte:
            x, z = o['x'] - CX, o['z'] - CZ; th = math.radians(o.get('yaw', 0.0)); cs, sn = math.cos(th), math.sin(th)
            c = eglise_dedans(g, P, w, d, tz, 0.14)
            boites_eglise.extend((x + a * cs + b * sn, z - a * sn + b * cs, hx, hz, cs, sn, h) for a, b, hx, hz, h in c)
            boites_ouvertes.append((x, z))
        return 15.0, [(0, tz, 2.3, 2.3)]
    if m == 'chateau_eau':
        for sx in (-2, 2):
            for sz in (-2, 2):
                boite(g, P, sx - 0.2, sx + 0.2, hb, 10, sz - 0.2, sz + 0.2, BETON, haut=False)
        cylindre(g, P, 3.2, 10, 13.5, 10, (200, 200, 195), haut=True)
        if PROTO_MAISON_V10:   # v1.0 : croisillons entre les pieds, cerclage et calotte du réservoir, échelle, socle béton
            for (xa, za, xb, zb) in ((-2, -2, 2, -2), (2, -2, 2, 2), (2, 2, -2, 2), (-2, 2, -2, -2)):
                for (ya, yb) in ((0.5, 5.0), (5.0, 9.6)):
                    g.quad(P(xa - 0.06, ya, za), P(xb - 0.06, yb, zb), P(xb + 0.06, yb, zb), P(xa + 0.06, ya, za), (120, 118, 112), True)
                    g.quad(P(xa - 0.06, yb, za), P(xb - 0.06, ya, zb), P(xb + 0.06, ya, zb), P(xa + 0.06, yb, za), (120, 118, 112), True)
            for yy in (10.4, 12.2): cylindre(g, P, 3.28, yy, yy + 0.16, 10, (120, 120, 118))
            cone(g, P, 3.2, 13.5, 14.6, 10, (170, 168, 162))
            for sx in (-2, 2):
                for sz in (-2, 2): boite(g, P, sx - 0.5, sx + 0.5, hb, 0.5, sz - 0.5, sz + 0.5, BETON, mat='enduit')
            anc = g.lod; g.lod = 1
            for k in range(9): boite(g, P, 2.35, 2.45, 0.2 + k * 1.1, 0.3 + k * 1.1, -0.45, 0.45, (80, 80, 80), mat=None)
            boite(g, P, 2.38, 2.42, 0.0, 10.4, -0.45, -0.38, (80, 80, 80), mat=None); boite(g, P, 2.38, 2.42, 0.0, 10.4, 0.38, 0.45, (80, 80, 80), mat=None)
            g.lod = anc
        return 13.5, []
    if m in ('ecole_primaire', 'centre_sante'):
        c = (222, 210, 170) if m == 'ecole_primaire' else (235, 235, 230)
        bande = (60, 110, 170) if m == 'ecole_primaire' else (60, 150, 90)
        etages = 2 if m == 'ecole_primaire' else 1
        ht = 3.3 * etages
        boite(g, P, -w / 2, w / 2, hb, 1.0, -d / 2, d / 2, bande, haut=False)
        boite(g, P, -w / 2, w / 2, 1.0, ht, -d / 2, d / 2, c, haut=False)
        for e in range(etages):
            y = e * 3.3
            n = int(w / 3.5)
            for k in range(n):
                x = -w / 2 + w * (k + 0.5) / n
                plaque(g, P, x - 0.7, x + 0.7, y + 1.2, y + 2.4, d / 2, VITRE)
                plaque(g, P, x - 0.7, x + 0.7, y + 1.2, y + 2.4, -d / 2, VITRE)
        plaque(g, P, -0.8, 0.8, 0.0, 2.3, d / 2, PORTE, 0.05)
        toit_2pans(g, P, w, d, ht, 1.6, TOLE, pignons=c)
        if PROTO_MAISON_V10: ecole_v10(g, P, w, d, hb, etages, ht, bande)
        return ht + 1.6, []
    # immeubles de la cité (hors zone PSP pour l'instant, gardés pour la suite)
    etages = 3 if 'r2' in m else 4 if 'r3' in m else 5 if 'r4' in m else 2
    c = {'immeuble_r2_toit_rouge': (220, 205, 180), 'immeuble_r2_inacheve': BETON, 'immeuble_r2_blanc': (232, 232, 228),
         'immeuble_r3_jaune': (230, 200, 110)}.get(m, rnd.choice(PEINTURES))
    ht = etages * 3.2
    boite(g, P, -w / 2, w / 2, hb, ht, -d / 2, d / 2, c)
    for e in range(etages):
        n = max(2, int(w / 3.0))
        for k in range(n):
            x = -w / 2 + w * (k + 0.5) / n
            plaque(g, P, x - 0.6, x + 0.6, e * 3.2 + 1.0, e * 3.2 + 2.3, d / 2, VITRE if e else SOMBRE)
            plaque(g, P, x - 0.6, x + 0.6, e * 3.2 + 1.0, e * 3.2 + 2.3, -d / 2, VITRE)
    return ht, []

def toit_2pans_z(g, P, w, d, y, hf, col, mur, deb=0.4):
    """toit à deux pans, faîtage selon z (église)"""
    x0, x1 = -w / 2 - deb, w / 2 + deb; z0, z1 = -d / 2 - deb, d / 2 + deb
    g.quad(P(x1, y, z1), P(x1, y, z0), P(0, y + hf, z0), P(0, y + hf, z1), col)
    g.quad(P(x0, y, z0), P(x0, y, z1), P(0, y + hf, z1), P(0, y + hf, z0), col)
    g.tri(P(-w / 2, y, d / 2), P(w / 2, y, d / 2), P(0, y + hf * (w / 2) / (w / 2 + deb), d / 2), mur)
    g.tri(P(w / 2, y, -d / 2), P(-w / 2, y, -d / 2), P(0, y + hf * (w / 2) / (w / 2 + deb), -d / 2), mur)

def etal(g, o, y0):
    """v0.9 : étal de marché détaillé. Avant : un bloc plein de 0,9 m + 3 losanges de couleur.
    Maintenant : plateau sur pieds, pagne wax devant, bâche qui ploie, et vrais tas de marchandises
    (tomates, bananes plantains, oignons, sacs de haricots/farine, bassines en plastique)."""
    DEFAUT[0] = None
    P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
    r = rnd_e
    # mêmes tirages qu'avant sur rnd (1 bâche + 3 tas) : sinon tout le reste de la carte (arbres, objets) se décale
    rnd.choice([0, 1, 2, 3]); [rnd.choice([0, 1, 2, 3]) for _ in range(3)]
    boite(g, P, -1.4, 1.4, 0.82, 0.9, -0.6, 0.6, BOIS)                       # plateau
    for x in (-1.32, 1.32):
        for z in (-0.52, 0.52):
            boite(g, P, x - 0.04, x + 0.04, 0.0, 0.82, z - 0.04, z + 0.04, (78, 58, 40), haut=False)
    boite(g, P, -1.36, 1.36, 0.18, 0.22, -0.56, 0.56, (86, 64, 44))          # étagère basse
    # pagne wax tendu devant le plateau (bandes de couleurs)
    wax = r.choice([((200, 70, 30), (240, 180, 40)), ((40, 90, 160), (230, 200, 60)), ((150, 30, 60), (240, 140, 40)), ((30, 120, 80), (240, 230, 200))])
    n = 8
    for k in range(n):
        x0 = -1.4 + 2.8 * k / n; x1 = -1.4 + 2.8 * (k + 1) / n
        g.quad(P(x0, 0.4, 0.62), P(x1, 0.4, 0.62), P(x1, 0.88, 0.62), P(x0, 0.88, 0.62), wax[k % 2])
    for x in (-1.4, 1.4):   # poteaux de la bâche
        for z in (-0.7, 0.7):
            boite(g, P, x - 0.04, x + 0.04, 0.9, 2.2 + (0.25 if z < 0 else 0), z - 0.04, z + 0.04, (88, 66, 46), haut=False)
    bache = r.choice([(40, 90, 170), (200, 60, 40), (220, 170, 40), (60, 140, 80), (210, 210, 205)])
    sombre = tuple(int(v * 0.8) for v in bache)
    # bâche en 2 pans qui ploient au milieu (vue des deux côtés)
    g.quad(P(-1.7, 2.22, 1.0), P(1.7, 2.22, 1.0), P(1.7, 2.3, 0.0), P(-1.7, 2.3, 0.0), bache, True)
    g.quad(P(-1.7, 2.3, 0.0), P(1.7, 2.3, 0.0), P(1.7, 2.48, -1.0), P(-1.7, 2.48, -1.0), sombre, True)
    g.quad(P(-1.7, 2.22, 1.0), P(1.7, 2.22, 1.0), P(1.7, 2.06, 1.04), P(-1.7, 2.06, 1.04), sombre, True)   # rabat
    ancien = g.lod; g.lod = 1
    def tas(cx, cz, col, rr, hh):   # tas de fruits : pyramide à 6 faces, couleur variée par face
        sommet = P(cx, 0.9 + hh, cz)
        for q in range(6):
            a0, a1 = q * math.pi / 3, (q + 1) * math.pi / 3
            c = tuple(min(255, int(v * r.uniform(0.82, 1.1))) for v in col)
            g.tri(P(cx + math.cos(a1) * rr, 0.9, cz + math.sin(a1) * rr), P(cx + math.cos(a0) * rr, 0.9, cz + math.sin(a0) * rr), sommet, c)
    def sac(cx, cz, col):
        boite(g, P, cx - 0.17, cx + 0.17, 0.9, 1.28, cz - 0.13, cz + 0.13, col)
        boite(g, P, cx - 0.15, cx + 0.15, 1.28, 1.33, cz - 0.11, cz + 0.11, tuple(int(v * 1.08) for v in col))   # contenu
    def bassine(cx, cz, col, contenu):
        for q in range(8):
            a0, a1 = q * math.pi / 4, (q + 1) * math.pi / 4
            g.quad(P(cx + math.cos(a0) * 0.2, 0.9, cz + math.sin(a0) * 0.2), P(cx + math.cos(a1) * 0.2, 0.9, cz + math.sin(a1) * 0.2),
                   P(cx + math.cos(a1) * 0.27, 1.05, cz + math.sin(a1) * 0.27), P(cx + math.cos(a0) * 0.27, 1.05, cz + math.sin(a0) * 0.27), col, True)
        tas(cx, cz, contenu, 0.24, 0.2)
    produits = [lambda x, z: tas(x, z, (200, 40, 30), 0.26, 0.2),             # tomates
                lambda x, z: tas(x, z, (120, 150, 40), 0.3, 0.16),            # plantains verts
                lambda x, z: tas(x, z, (190, 120, 70), 0.24, 0.18),           # oignons
                lambda x, z: sac(x, z, (200, 186, 150)),                      # sac de farine / haricots
                lambda x, z: bassine(x, z, r.choice([(40, 110, 200), (220, 60, 60), (240, 200, 40)]), (230, 150, 40)),   # bassine de mangues
                lambda x, z: tas(x, z, (90, 50, 30), 0.25, 0.14)]             # charbon / arachides
    for k in range(4):
        x = -1.0 + 0.66 * k + r.uniform(-0.06, 0.06)
        r.choice(produits)(x, r.uniform(-0.25, 0.25))
    for k in range(2):   # cagettes et sacs posés par terre devant
        x = r.uniform(-1.2, 1.2)
        boite(g, P, x - 0.2, x + 0.2, 0.0, 0.3, 0.75, 1.05, (150, 112, 70))
    g.lod = ancien

# Véhicules : vrais modèles 3D du dépôt GTA-BOMA-MAP de dev (branches vehicule-test et vehicules), allégés
# par outils/simplifier_vehicule.mjs, rendus en couleurs de sommets (aucune texture).
#   Toyota IST (dépôt de dev, ~1 700 tri.) ; Honda CB750 (dépôt de dev, ~740 tri.) ; kit Kenney Car Kit (CC0).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicules_psp
VEH = os.path.join(RACINE, 'modeles_sources', 'vehicules')
VEHICULES = {
    # modèle de la carte : (fichier, réglages de vehicules_psp.charger, demi-hauteur de collision)
    # v1.0 lot 7 : taxi / voiture compacte générique (outils/blender/vehicule_v10.py taxi|citadine) ; collision = ancienne IST
    'taxi_break':         ('taxi_makila_v10.glb', {'longueur': 3.9, 'collision': (1.99, 3.9)}, 1.5),
    'taxi_break_ist':     ('toyota_ist_psp.glb', {'longueur': 3.9}, 1.5),   # ancienne Toyota IST (gardée)
    # v1.0 (prototype) : 4x4 remodélisé dans Blender (outils/blender/prototype_4x4.py) ; collision identique à l'ancien
    'vehicule_4x4_blanc': ('4x4_makila_v10.glb', {'longueur': 4.75, 'collision': (1.85, 4.6)}, 1.9),
    'vehicule_4x4_kenney': ('kenney_suv_psp.glb', {'taille': (1.85, 1.85, 4.6), 'teinte': (232, 232, 228)}, 1.9),   # ancien (gardé)
    # v1.0 lot 2 : pickup, microbus et camion remodélisés dans Blender (outils/blender/vehicule_v10.py) ; collisions = anciennes tailles
    'pickup_gris':        ('pickup_makila_v10.glb', {'longueur': 5.24, 'collision': (1.85, 5.2)}, 1.8),
    'microbus':           ('microbus_makila_v10.glb', {'longueur': 4.84, 'collision': (1.9, 4.8)}, 2.0),
    'camion':             ('camion_makila_v10.glb', {'longueur': 7.1, 'collision': (2.3, 7.0)}, 3.0),
    # anciens (kit Kenney, gardés)
    'pickup_gris_kenney': ('kenney_truck_psp.glb', {'taille': (1.85, 1.8, 5.2), 'teinte': (165, 167, 170)}, 1.8),
    'microbus_kenney':    ('kenney_van_psp.glb', {'taille': (1.9, 2.0, 4.8), 'teinte': (226, 226, 220)}, 2.0),
    'camion_kenney':      ('kenney_delivery_psp.glb', {'taille': (2.3, 3.0, 7.0), 'teinte': (60, 90, 140)}, 3.0),
    'moto_125':           ('moto_makila_v10.glb', {'longueur': 2.0, 'collision': (0.8, 2.0)}, 1.2),   # v1.0 lot 7 : moto 125 générique
    'moto_125_honda':     ('honda_cb750_psp.glb', {'longueur': 2.0}, 1.2),   # ancienne Honda CB750 (gardée)
}
# couleurs des Toyota IST (taxis jaunes, et voitures de particuliers)
COULEURS_IST = [(225, 190, 30), (225, 190, 30), (200, 200, 205), (232, 232, 228), (150, 30, 30), (40, 60, 120)]
if ZONE == 'goma': COULEURS_IST = [(24, 62, 168), (225, 190, 30), (200, 200, 205), (24, 62, 168), (150, 30, 30), (232, 232, 228)]   # 27/12 : voiture bleue de l'image de dev
NB_VEH = {}
COULEURS_V10 = {
    'pickup_gris': [(165, 167, 170), (150, 154, 146), (186, 184, 176), (120, 126, 132)],
    'microbus':    [(226, 226, 220), (210, 196, 170), (200, 206, 212), (188, 176, 156), (232, 222, 200)],
    'camion':      [(60, 90, 140), (150, 52, 44), (226, 226, 220), (70, 110, 80)],
    'moto_125':    [(170, 36, 32), (30, 60, 130), (40, 40, 44)],
}
BLANCS_VARIES = {
    'vehicule_4x4_blanc': [(232, 232, 228), (214, 206, 190), (196, 200, 204), (226, 218, 198), (180, 170, 150), (238, 236, 226)],
    'microbus':           [(226, 226, 220), (210, 196, 170), (200, 206, 212), (188, 176, 156), (232, 222, 200)],
}

def vehicule(g, o, y0):
    DEFAUT[0] = None
    m = o['model'] if o['model'] in VEHICULES else 'vehicule_4x4_blanc'
    fichier, reglages, hh = VEHICULES[m]
    reglages = dict(reglages)
    if fichier.startswith('toyota_ist'):
        k = NB_VEH.get(m, 0)
        reglages['repeindre'] = {'Carrosserie': COULEURS_IST[k % len(COULEURS_IST)]}
    elif fichier.startswith('taxi_makila'):   # v1.0 lot 7 : mêmes couleurs que les IST ; enseigne et damier pour les jaunes seulement
        k = NB_VEH.get(m, 0); c = COULEURS_IST[k % len(COULEURS_IST)]
        if c != (225, 190, 30): fichier = 'citadine_makila_v10.glb'
        reglages['repeindre'] = {'Carrosserie': c}
    elif fichier.startswith(('pickup_makila', 'microbus_makila', 'camion_makila', 'moto_makila')):   # v1.0 lot 2 : peinture par instance
        k = NB_VEH.get(m, 0); lst = COULEURS_V10[m]
        reglages['repeindre'] = {'Carrosserie': lst[k % len(lst)]}
    elif fichier.startswith('4x4_makila'):   # v1.0 : peinture par instance sur le matériau Carrosserie
        k = NB_VEH.get(m, 0)
        reglages['repeindre'] = {'Carrosserie': BLANCS_VARIES['vehicule_4x4_blanc'][k % len(BLANCS_VARIES['vehicule_4x4_blanc'])]}
    elif m in BLANCS_VARIES:   # v0.8 : les véhicules blancs n'ont plus tous le même blanc (crème, beige, gris clair, sale)
        k = NB_VEH.get(m, 0)
        reglages['teinte'] = BLANCS_VARIES[m][k % len(BLANCS_VARIES[m])]
    if o.get('carrosserie'):   # v1.3 : épave calcinée : peinture donnée par le plan
        reglages.pop('teinte', None); reglages['repeindre'] = {'Carrosserie': tuple(o['carrosserie'])}
    NB_VEH[m] = NB_VEH.get(m, 0) + 1
    collision = reglages.pop('collision', None)
    tris, taille = vehicules_psp.charger(os.path.join(VEH, fichier), **reglages)
    if collision: taille = np.array([collision[0], float(taille[1]), collision[1]])   # rétros et roue de secours hors collision
    P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
    # recto-verso : après l'allègement, ~30 % des faces sont à l'envers (ou d'une seule épaisseur) ;
    # la PSP écarte les faces vues de dos, la voiture paraissait alors transparente.
    # à moins de 48 m : faces retournées vers l'extérieur (la simplification en inverse ~30 %) ;
    # seules les faces « de profil » (direction douteuse : pièces fines, passages de roue) restent recto-verso
    ancien = g.lod; g.lod = 1
    ctr = np.array([0.0, float(taille[1]) * 0.45, 0.0])
    for a, b, c, col in tris:
        nrm = np.cross(np.subtract(b, a), np.subtract(c, a)); dirc = (np.array(a) + b + c) / 3 - ctr
        ln = np.linalg.norm(nrm) * np.linalg.norm(dirc)
        cosv = float(np.dot(nrm, dirc) / ln) if ln > 1e-12 else 0.0
        if cosv < 0: b, c = c, b
        hy = (a[1] + b[1] + c[1]) / 3 / max(0.3, float(taille[1]))
        if hy < 0.42:   # v0.8 : latérite collée sur le bas de caisse et les roues
            f = (0.42 - hy) / 0.42 * 0.45
            col = tuple(int(col[i] * (1 - f) + (172, 92, 58)[i] * f) for i in range(3))
        g.tri(P(*a), P(*b), P(*c), col, recto_verso=abs(cosv) < 0.3, mat=None)
    # de loin (LOD) : silhouette en 2 boîtes (caisse + habitacle), couleur moyenne de la carrosserie
    g.lod = 2
    aire = 0; somme = np.zeros(3); ymin = min(min(t[0][1], t[1][1], t[2][1]) for t in tris)
    for a, b, c, col in tris:
        ar = 0.5 * np.linalg.norm(np.cross(np.subtract(b, a), np.subtract(c, a)))
        if max(col) - min(col) > 25 or sum(col) > 200 * 3: aire += ar; somme += np.array(col) * ar   # peinture (pas pneus, vitres)
    teinte = tuple(int(v) for v in (somme / aire if aire else np.array([150, 150, 150])))
    L, H, Wd = float(taille[2]) / 2, float(taille[1]), float(taille[0]) / 2
    boite(g, P, -Wd, Wd, ymin + 0.18 * H, ymin + 0.55 * H, -L, L, teinte)
    boite(g, P, -Wd * 0.88, Wd * 0.88, ymin + 0.55 * H, ymin + H, -L * 0.55, L * 0.45, (60, 66, 72))
    g.lod = ancien
    # v0.9 : ombre douce, un peu décalée à l'opposé du soleil (avant : ovale dur et très noir)
    ombre_sol(g, o['x'] - CX - 0.3, o['z'] - CZ - 0.27, float(taille[0]) / 2 + 0.75, float(taille[2]) / 2 + 0.9, o.get('yaw', 0.0), force=0.66, pas_m=1.0, mat='ombre_douce')
    if m == 'moto_125' and fichier.startswith('honda'):   # le guidon (tubes fins) disparaît à l'allègement : guidon simple refait en boîtes
        boite(g, P, -0.36, 0.36, 1.0, 1.035, 0.40, 0.435, (45, 45, 48))
        for x in (-0.36, 0.30):
            boite(g, P, x, x + 0.06, 0.99, 1.045, 0.39, 0.445, (30, 30, 30))
    return (float(taille[0]) / 2, float(taille[2]) / 2, hh)

# ---------------------------------------------------------------- arbres low-poly
ICO_V = None
def ico():
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    v = [np.array(p) / np.linalg.norm(p) for p in v]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    return v, f
IV, IF = ico()

def boule(g, c, rx, ry, rz, col, var=0.18, mat='feuilles', rnd=None):
    """houppier en plans croisés à texture découpée (comme les jeux PSP) : 3 plans verticaux tournés de 60°,
    1 plan horizontal et 2 à 3 petits bouquets décalés pour le volume. ~16 triangles."""
    rnd = rnd or _RND_GLOBAL[0]   # v1.0 : un générateur explicite évite de décaler la forêt
    ang0 = rnd.uniform(0, math.pi)
    def teinte(k):   # lumière (haut clair, bas sombre) x couleur de l'espèce (ramenée autour du gris)
        m = max(1, sum(col) / 3)
        return abgr(tuple(min(255, int(k * (0.72 + 0.28 * v / m) * 255 / 255)) for v in col))
    haut_c, bas_c = teinte(235), teinte(150)
    if RUINES: haut_c, bas_c = abgr((196, 118, 84)), abgr((104, 64, 50))   # feuillage roussi par le feu et la poussière
    def plan(cx, cy, cz, w, h, a):
        dx, dz = math.cos(a) * w, math.sin(a) * w
        cs4 = (bas_c, bas_c, haut_c, haut_c)
        if LUM04:   # pack 04 : côté du soleil plus clair, côté de l'ombre plus sombre
            def cote(co, px, pz):
                k = 1 + 0.15 * max(-1.0, min(1.0, ((px - c[0]) * SOLEIL[0] + (pz - c[2]) * SOLEIL[2]) / (rx * 0.6)))
                return 0xff000000 | sum(min(255, int((co >> q & 255) * k)) << q for q in (0, 8, 16))
            cs4 = (cote(bas_c, cx - dx, cz - dz), cote(bas_c, cx + dx, cz + dz), cote(haut_c, cx + dx, cz + dz), cote(haut_c, cx - dx, cz - dz))
        g.carte(((cx - dx, cy - h, cz - dz), (cx + dx, cy - h, cz + dz), (cx + dx, cy + h, cz + dz), (cx - dx, cy + h, cz - dz)), cs4, mat)
    for k in range(3):
        plan(c[0], c[1], c[2], rx * (1 + rnd.uniform(-var, var)), ry * (1 + rnd.uniform(-var, var)), ang0 + k * math.pi / 3)
    # plan horizontal (vu d'en dessous et d'en haut)
    w = rx * 0.95; a = ang0
    ca, sa = math.cos(a), math.sin(a)
    pts = [(c[0] + (ca * u - sa * v) * w, c[1] + ry * 0.25, c[2] + (sa * u + ca * v) * w) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid_c = teinte(200)
    ancien = g.lod; g.lod = 1   # détails de près seulement (LOD) : plan horizontal et petits bouquets
    g.carte(pts, (mid_c,) * 4, mat)
    for k in range(rnd.randint(2, 3)):
        a = rnd.uniform(0, 2 * math.pi); d = rx * 0.55
        plan(c[0] + math.cos(a) * d, c[1] + rnd.uniform(-0.2, 0.35) * ry, c[2] + math.sin(a) * d, rx * 0.55, ry * 0.55, rnd.uniform(0, math.pi))
    g.lod = ancien

def ombre_sol(g, cx, cz, rx, rz, yaw=0.0, force=0.55, pas_m=1.5, mat='ombre'):
    """ombre douce posée sur le sol (texture ronde mélangée) ; suit le relief par petits carreaux"""
    force *= OMBRE_K
    nx = max(2, int(2 * rx / pas_m) + 1); nz = max(2, int(2 * rz / pas_m) + 1)
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    a = int(255 * force)
    col = (a << 24) | 0x000000
    def pt(i, j):
        u, v = i / nx, j / nz
        lx, lz = (u * 2 - 1) * rx, (v * 2 - 1) * rz
        x, z = cx + lx * cs + lz * sn, cz - lx * sn + lz * cs
        return (x, sol(x, z) + 0.10 + (leve[j, i] if leve is not None else 0), z), (u, v)
    leve = None
    if LUM04 and pas_m >= 2:   # pack 04 : dans les pentes, le sol perçait les grands carreaux (triangles clairs à bord net dans l'ombre) : coins relevés juste assez, 30 cm au plus
        lv = np.zeros((nz + 1, nx + 1))
        for j in range(nz):
            for i in range(nx):
                q = [pt(i, j)[0], pt(i + 1, j)[0], pt(i + 1, j + 1)[0], pt(i, j + 1)[0]]; m = 0.0
                for a_ in (0.17, 0.5, 0.83):
                    for b_ in (0.17, 0.5, 0.83):
                        y = (q[0][1] + (q[1][1] - q[0][1]) * (a_ - b_) + (q[2][1] - q[0][1]) * b_) if a_ >= b_ else (q[0][1] + (q[3][1] - q[0][1]) * (b_ - a_) + (q[2][1] - q[0][1]) * a_)
                        x = q[0][0] + (q[1][0] - q[0][0]) * a_ + (q[3][0] - q[0][0]) * b_; z = q[0][2] + (q[1][2] - q[0][2]) * a_ + (q[3][2] - q[0][2]) * b_
                        m = max(m, sol(x, z) + 0.05 - y)
                m = min(m, 0.30); lv[j:j + 2, i:i + 2] = np.maximum(lv[j:j + 2, i:i + 2], m)
        leve = lv
    for j in range(nz):
        for i in range(nx):
            (p00, t00), (p10, t10), (p11, t11), (p01, t01) = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
            g.tri_uv((p00, p01, p11), (t00, t01, t11), (col,) * 3, mat)
            g.tri_uv((p00, p11, p10), (t00, t11, t10), (col,) * 3, mat)

def ombre_arbre(g, ancien, x, z, r, hc, force, pas_m=3.0):
    """ombre d'un arbre. Pack 04 : ovale étiré à l'opposé du soleil, du pied du tronc au bout de la couronne (r = rayon, hc = hauteur du milieu de la couronne) ;
    ancien = (x, z) de l'ancienne tache ronde."""
    if not LUM04: return ombre_sol(g, *ancien, r, r, force=force, pas_m=pas_m, mat='ombre_douce')
    e = math.hypot(SOLEIL[0], SOLEIL[2]) / SOLEIL[1]; dx, dz = -SOLEIL[0], -SOLEIL[2]; l = math.hypot(dx, dz); dx /= l; dz /= l
    bout = e * hc + r * 0.95; pied = 0.45 * r; c, demi = (bout - pied) / 2, (bout + pied) / 2
    ombre_sol(g, x + dx * c, z + dz * c, r * 1.02, demi, math.degrees(math.atan2(dx, dz)), force=force, pas_m=pas_m * 1.25, mat='ombre_douce')

def _enveloppe(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]   # sens trigonométrique (x, z)

def _dist_poly(poly, x, z):
    """distance signée approchée à un polygone convexe (négative dedans)"""
    d = -1e9
    for k in range(len(poly)):
        ax, az = poly[k]; bx, bz = poly[(k + 1) % len(poly)]
        ex, ez = bx - ax, bz - az; l = math.hypot(ex, ez) or 1
        d = max(d, ((x - ax) * ez - (z - az) * ex) / l)   # normale sortante (polygone trigonométrique)
    return d

def ombre_portee(g, pied, h, force=0.55, pas_m=1.5):
    """ombre portée d'un bâtiment sur le sol, à l'opposé du soleil du matin, + liseré sombre au pied des murs
    (occlusion de contact). pied = coins (x, z) de l'emprise. Carreaux qui suivent le relief, bords adoucis
    par l'alpha des sommets ; les carreaux cachés sous le bâtiment sont sautés."""
    force *= OMBRE_K
    ox, oz = -SOLEIL[0] / SOLEIL[1] * h, -SOLEIL[2] / SOLEIL[1] * h
    cx = sum(p[0] for p in pied) / len(pied); cz = sum(p[1] for p in pied) / len(pied)
    large = []
    for px, pz in pied:
        dx, dz = px - cx, pz - cz; l = math.hypot(dx, dz) or 1
        large.append((px + dx / l * 0.7, pz + dz / l * 0.7))
    poly = _enveloppe(large + [(px + ox, pz + oz) for px, pz in pied])
    dedans = _enveloppe(pied)
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs) - 0.5, max(xs) + 0.5, min(zs) - 0.5, max(zs) + 0.5
    nx = max(2, int((x1 - x0) / pas_m) + 1); nz = max(2, int((z1 - z0) / pas_m) + 1)
    def a_de(x, z):
        d = _dist_poly(poly, x, z)
        return max(0.0, min(1.0, (0.45 - d) / 0.9)) * force
    grille = {}
    for j in range(nz + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; z = z0 + (z1 - z0) * j / nz
            grille[i, j] = (x, z, a_de(x, z), _dist_poly(dedans, x, z) < -0.35)
    for j in range(nz):
        for i in range(nx):
            q = [grille[i, j], grille[i + 1, j], grille[i + 1, j + 1], grille[i, j + 1]]
            if max(v[2] for v in q) < 0.02 or all(v[3] for v in q): continue
            pts = [(v[0], sol(v[0], v[1]) + 0.10, v[1]) for v in q]
            # alpha des sommets constant (un alpha qui varie d'un sommet à l'autre n'a rien donné dans PPSSPP) ;
            # le bord doux vient de la texture : u dans la rampe 0-0,19 de ombre.png, plateau opaque au-delà
            cols = [(int(force * 255) << 24)] * 4
            uvs = []
            for (di, dj), v in zip(((0, 0), (1, 0), (1, 1), (0, 1)), q):
                t = v[2] / force
                u = 0.3 + 0.4 * ((i + di) % 2) if t > 0.995 else 0.01 + 0.18 * t
                uvs.append((u, 0.3 + 0.4 * ((j + dj) % 2)))
            g.tri_uv((pts[0], pts[3], pts[2]), (uvs[0], uvs[3], uvs[2]), (cols[0], cols[3], cols[2]), 'ombre')
            g.tri_uv((pts[0], pts[2], pts[1]), (uvs[0], uvs[2], uvs[1]), (cols[0], cols[2], cols[1]), 'ombre')

def pierre(g, x, z, s, col):
    if SOLS03: g = Geo()   # remplacées par les pierres modélisées (tirages conservés)
    y = sol(x, z); P = repere(x, z, rnd_d.uniform(0, 360), y - 0.12 * s)
    k = [rnd_d.uniform(0.7, 1.3) for _ in IV]
    for a, b, c in IF:
        pa, pb, pc = (IV[a] * k[a] * s * np.array([0.55, 0.38, 0.5])), (IV[b] * k[b] * s * np.array([0.55, 0.38, 0.5])), (IV[c] * k[c] * s * np.array([0.55, 0.38, 0.5]))
        if min(pa[1], pb[1], pc[1]) < -0.2 * s: continue
        g.tri(P(*pa), P(*pb), P(*pc), col, mat=None)

def branche(g, a, b, r0, r1, col, n=4):
    """branche : prisme à 4 faces effilé de a vers b (visible sous les feuillages découpés)"""
    a = np.array(a, float); b = np.array(b, float); d = b - a; d /= np.linalg.norm(d)
    u = np.cross(d, [0, 1, 0]); u = u / (np.linalg.norm(u) + 1e-9) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0])
    v = np.cross(d, u)
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        o0 = u * math.cos(t0) + v * math.sin(t0); o1 = u * math.cos(t1) + v * math.sin(t1)
        g.quad(tuple(a + o0 * r0), tuple(a + o1 * r0), tuple(b + o1 * r1), tuple(b + o0 * r1), col, mat='ecorce')

def acacia(g, x, z, y, s):
    """acacia : tronc fourchu et houppier plat en ombrelle (savane du Nord-Kivu)"""
    ht = 3.6 * s; col_t = (96, 78, 58)
    P = repere(x, z, rnd_v.uniform(0, 360), y)
    cylindre(g, P, 0.2 * s, -0.3, ht * 0.55, 5, col_t)
    base = (x, y + ht * 0.55, z)
    vert = rnd_v.choice([(78, 100, 40), (92, 110, 46), (70, 92, 38)])
    haut_c, bas_c = abgr(tuple(min(255, int(v * 1.05)) for v in vert)), abgr(tuple(int(v * 0.6) for v in vert))
    for k in range(rnd_v.randint(2, 3)):
        a = rnd_v.uniform(0, 2 * math.pi); r = rnd_v.uniform(1.2, 2.2) * s
        bout = (x + math.cos(a) * r, y + ht + rnd_v.uniform(-0.2, 0.3) * s, z + math.sin(a) * r)
        branche(g, base, bout, 0.14 * s, 0.07 * s, col_t)
        # nappe de feuillage plate au bout de la branche : 2 plans horizontaux + bord vertical
        R = rnd_v.uniform(1.8, 2.6) * s; a0 = rnd_v.uniform(0, math.pi)
        for dy, rr in ((0.0, 1.0), (0.35 * s, 0.75)):
            pts = [(bout[0] + math.cos(a0 + q * math.pi / 2) * R * rr, bout[1] + dy, bout[2] + math.sin(a0 + q * math.pi / 2) * R * rr) for q in range(4)]
            g.carte(pts, (haut_c,) * 4, 'feuilles')
        for q in range(2):
            aa = a0 + q * math.pi / 2; dx, dz = math.cos(aa) * R, math.sin(aa) * R
            g.carte(((bout[0] - dx, bout[1] - 0.3 * s, bout[2] - dz), (bout[0] + dx, bout[1] - 0.3 * s, bout[2] + dz),
                     (bout[0] + dx, bout[1] + 0.5 * s, bout[2] + dz), (bout[0] - dx, bout[1] + 0.5 * s, bout[2] - dz)), (bas_c, bas_c, haut_c, haut_c), 'feuilles')
    ombre_arbre(g, (x - 0.5 * ht, z - 0.45 * ht), x, z, 3.4 * s, ht + 0.6 * s, 0.5)
    return 0.22 * s

def palmier(g, x, z, y, s):
    """palmier à huile : tronc fin et 9 palmes en cartes découpées qui retombent"""
    ht = 6.5 * s
    P = repere(x, z, rnd.uniform(0, 360), y)
    cylindre(g, P, 0.2 * s, -0.3, ht, 5, (120, 104, 82))
    sommet = (x, y + ht, z)
    haut_c = abgr((150, 185, 105)); bas_c = abgr((70, 95, 52))
    for k in range(9):
        a = 2 * math.pi * k / 9 + rnd.uniform(-0.2, 0.2)
        L = rnd.uniform(3.0, 3.8) * s; w = 0.55 * s
        dx, dz = math.cos(a), math.sin(a); px, pz = -dz * w, dx * w
        mx, my, mz = sommet[0] + dx * L * 0.55, sommet[1] + 0.7 * s, sommet[2] + dz * L * 0.55
        ex, ey, ez = sommet[0] + dx * L, sommet[1] - 1.1 * s, sommet[2] + dz * L
        g.carte(((sommet[0] - px * 0.3, sommet[1], sommet[2] - pz * 0.3), (sommet[0] + px * 0.3, sommet[1], sommet[2] + pz * 0.3),
                 (mx + px, my, mz + pz), (mx - px, my, mz - pz)), (bas_c, bas_c, haut_c, haut_c), 'feuilles')
        g.carte(((mx - px, my, mz - pz), (mx + px, my, mz + pz), (ex + px * 0.4, ey, ez + pz * 0.4), (ex - px * 0.4, ey, ez - pz * 0.4)),
                (haut_c, haut_c, bas_c, bas_c), 'feuilles')
    ombre_arbre(g, (x - 0.4 * ht, z - 0.35 * ht), x, z, 2.6 * s, ht + 0.4 * s, 0.35)
    return 0.22 * s

rnd_a = random.Random(130)   # v1.0 lot 4 : détails d'arbres (aucun tirage sur rnd / rnd_v : la forêt ne bouge pas)
def pied_arbre_v10(g, x, z, y, s, rayon, col):
    """empattements de racines (3 à 4 coins de bois au pied du tronc), de près seulement"""
    anc = g.lod; g.lod = 1
    a0 = rnd_a.uniform(0, 2 * math.pi)
    for k in range(rnd_a.choice((3, 4))):
        a = a0 + 2 * math.pi * k / 4 + rnd_a.uniform(-0.3, 0.3); l = rayon * rnd_a.uniform(2.0, 2.8)
        ca, sa = math.cos(a), math.sin(a); pa, pb = -sa * rayon * 0.5, ca * rayon * 0.5
        g.tri((x + ca * rayon * 0.6 + pa, y + 0.55 * s, z + sa * rayon * 0.6 + pb), (x + ca * rayon * 0.6 - pa, y + 0.55 * s, z + sa * rayon * 0.6 - pb), (x + ca * l, y - 0.05, z + sa * l), col, True)
        g.tri((x + ca * rayon * 0.6 + pa, y + 0.55 * s, z + sa * rayon * 0.6 + pb), (x + ca * l, y - 0.05, z + sa * l), (x + ca * rayon * 0.9 + pa * 1.4, y - 0.05, z + sa * rayon * 0.9 + pb * 1.4), col, True)
    g.lod = anc

def arbre(g, x, z, y, s, espece):
    DEFAUT[0] = 'ecorce'
    tronc = (92, 70, 52) if espece != 'eucalyptus' else (176, 160, 140)
    if espece == 'eucalyptus':
        ht = 9 * s
        P = repere(x, z, rnd.uniform(0, 360), y)
        cylindre(g, P, 0.18 * s, -0.3, ht, 4, tronc)
        boule(g, (x, y + ht + 1.5 * s, z), 1.6 * s, 3.0 * s, 1.6 * s, (70, 104, 66), 0.25, 'feuilles_sombre')
        ombre_arbre(g, (x, z), x, z, 1.8 * s, ht + 1.0 * s, 0.4)
        return 0.25 * s
    if espece == 'palmier':
        return palmier(g, x, z, y, s)
    if espece == 'acacia':
        return acacia(g, x, z, y, s)
    if espece == 'manguier':   # houppier large, dense et sombre, tronc court et épais
        ht = 2.4 * s
        P = repere(x, z, rnd.uniform(0, 360), y)
        cylindre(g, P, 0.3 * s, -0.3, ht + 0.8 * s, 5, (80, 62, 46))
        vert = rnd.choice([(40, 78, 30), (46, 86, 34), (36, 70, 28)])
        boule(g, (x, y + ht + 1.6 * s, z), 3.4 * s, 2.2 * s, 3.4 * s, vert, 0.2, 'feuilles_sombre')
        boule(g, (x + rnd.uniform(-1.2, 1.2) * s, y + ht + 2.9 * s, z + rnd.uniform(-1.2, 1.2) * s), 2.4 * s, 1.7 * s, 2.4 * s,
              tuple(int(v * 1.12) for v in vert), 0.2, 'feuilles_sombre')
        if PROTO_MAISON_V10:
            pied_arbre_v10(g, x, z, y, s, 0.3 * s, (80, 62, 46))
            anc = g.lod; g.lod = 1
            for k in range(1):   # touffe en bordure du houppier (silhouette moins ronde), de près
                a = rnd_a.uniform(0, 2 * math.pi); d_ = rnd_a.uniform(2.0, 2.8) * s
                boule(g, (x + math.cos(a) * d_, y + ht + rnd_a.uniform(1.0, 1.6) * s, z + math.sin(a) * d_), 1.3 * s, 0.9 * s, 1.3 * s, tuple(int(v * rnd_a.uniform(0.9, 1.1)) for v in vert), 0.2, 'feuilles_sombre', rnd=rnd_a)
            g.lod = anc
        ombre_arbre(g, (x - 0.5 * ht, z - 0.45 * ht), x, z, 3.6 * s, ht + 1.4 * s, 0.6)
        return 0.35 * s
    if espece == 'buisson':
        teinte = rnd.choice([(58, 96, 34), (70, 104, 40), (88, 108, 44), (50, 84, 36), (96, 100, 48)])
        boule(g, (x, y + 0.6 * s, z), 1.1 * s, 0.8 * s, 1.1 * s, teinte, 0.25, 'feuilles_sombre' if rnd.random() < 0.6 else 'feuilles')
        ombre_arbre(g, (x, z), x, z, 1.3 * s, 0.5 * s, 0.45)
        return 0
    ht = 3.2 * s
    P = repere(x, z, rnd.uniform(0, 360), y)
    cylindre(g, P, 0.22 * s, -0.3, ht + 0.6 * s, 5, tronc)
    verts = [(52, 98, 34), (64, 110, 40), (44, 84, 30), (78, 112, 42), (58, 92, 30), (92, 118, 46), (70, 96, 38), (104, 112, 52)]
    col = tuple(int(v * rnd.uniform(0.9, 1.1)) for v in rnd.choice(verts))
    anc = g.lod; g.lod = 1   # branches maîtresses (de près) : du haut du tronc vers le houppier
    for k in range(rnd_v.randint(2, 3)):
        a = rnd_v.uniform(0, 2 * math.pi); r = rnd_v.uniform(1.0, 1.8) * s
        branche(g, (x, y + ht * 0.85, z), (x + math.cos(a) * r, y + ht + rnd_v.uniform(0.8, 1.6) * s, z + math.sin(a) * r), 0.13 * s, 0.05 * s, tronc)
    g.lod = anc
    boule(g, (x, y + ht + 1.4 * s, z), 2.6 * s, 2.0 * s, 2.6 * s, col)
    if s > 1.1:
        col2 = tuple(int(v * 0.92) for v in col)
        boule(g, (x + rnd.uniform(-1, 1) * s, y + ht + 2.6 * s, z + rnd.uniform(-1, 1) * s), 1.8 * s, 1.5 * s, 1.8 * s, col2)
    if PROTO_MAISON_V10:
        pied_arbre_v10(g, x, z, y, s, 0.22 * s, tronc)
        anc = g.lod; g.lod = 1
        for k in range(1 if s > 1.0 else 0):
            a = rnd_a.uniform(0, 2 * math.pi); d_ = rnd_a.uniform(1.6, 2.3) * s
            boule(g, (x + math.cos(a) * d_, y + ht + rnd_a.uniform(0.8, 1.5) * s, z + math.sin(a) * d_), 1.1 * s, 0.85 * s, 1.1 * s, tuple(min(255, int(v * rnd_a.uniform(0.92, 1.12))) for v in col), rnd=rnd_a)
        g.lod = anc
    ombre_arbre(g, (x - 0.5 * ht, z - 0.45 * ht), x, z, 2.8 * s, ht + 1.3 * s, 0.5)
    return 0.3 * s

# ---------------------------------------------------------------- remplissage
objets = Geo()
boites = []     # collisions
cercles = []
points = []
emprises = []   # (cx, cz, rayon) pour éviter d'y planter des arbres

def dans_zone(x, z, marge=0.0):
    return abs(x) < DEMI - marge and abs(z) < DEMI - marge

def y_pose(x, z, hw, hd, yaw):
    th = math.radians(yaw); cs, sn = math.cos(th), math.sin(th)
    hs = [sol(x + a * cs + b * sn, z - a * sn + b * cs) for a in (-hw, 0, hw) for b in (-hd, 0, hd)]
    return min(hs)

# Version PSP : quelques Toyota IST garées en plus (vraie voiture du dépôt de dev), le plan du jeu PC n'en a
# aucune dans la zone Kivunda. Ajoutées seulement ici, le plan n'est pas modifié. Écartées si un bâtiment gêne.
IST_EN_PLUS = [(253.5, 508, 0), (241, 528, 180), (262, 545, 90), (299, 571, 90), (268, 603, 135),
               (263, 628, 0), (236, 586, -90), (229, 611, 10)]
def _gene(x, z):
    for b in plan['objets']:
        if b['type'] == 'batiment':
            w, d = b.get('emprise', [8.0, 7.0])
            if math.hypot(b['x'] - x, b['z'] - z) < 0.5 * math.hypot(w, d) + 2.6: return True
        elif b['type'] in ('vehicule', 'etal', 'arbre_isole') and math.hypot(b['x'] - x, b['z'] - z) < 5.0: return True
    return False
for x_, z_, yaw_ in (IST_EN_PLUS if ZONE == 'kivunda' else []):
    if _gene(x_, z_):
        print('IST écartée', x_, z_); continue
    plan['objets'].append({'type': 'vehicule', 'x': x_, 'z': z_, 'yaw': yaw_, 'model': 'taxi_break'})


# ---------------------------------------------------------------- v1.3 : incendies (zone 2) : flammes et fumée émissives, sans texture, sans alpha (le mélange variable n'est pas fiable sur PPSSPP)
rnd_feu = random.Random(404)   # tirage à part : ne décale rien d'autre
NB_FEU = [0, 0]
FEUX = []   # flammes animées à l'exécution (src/feu.c) : x, y, z, rayon, hauteur
FEU_STATIQUE = os.environ.get('MAKILA_FEU_STATIQUE') == '1'   # 1 = garder aussi les langues de flamme figées
def langue(g, x, y, z, h, l, a, coeur=False):
    """une langue de flamme : triangle dont la base est jaune clair et la pointe rouge orangé (les deux côtés)"""
    ca, sa = math.cos(a), math.sin(a)
    base = abgr((255, 235, 120) if coeur else (255, 170, 40)); pointe = abgr((255, 245, 170) if coeur else (225, 55, 18))
    ox, oz = ca * l * 0.5, sa * l * 0.5
    pen = rnd_feu.uniform(-0.25, 0.25) * h
    g.tri_brut([(x - ox, y, z - oz), (x + ox, y, z + oz), (x + pen * sa, y + h, z - pen * ca)], [base, base, pointe])
    NB_FEU[0] += 1
def foyer(g, x, y, z, rayon, haut):
    """un foyer : couronne de langues oranges et cœur plus clair, hauteurs variées (v1.3 : à l'exécution, flammes animées par feu.c ; les langues figées ne sont gardées qu'avec MAKILA_FEU_STATIQUE=1)"""
    FEUX.append((x, y, z, rayon, haut))
    if not FEU_STATIQUE: return
    n = 11
    for k in range(n):
        a = 2 * math.pi * k / n + rnd_feu.uniform(-0.3, 0.3); d = rnd_feu.uniform(0.15, 1.0) * rayon
        langue(g, x + math.cos(a) * d, y, z + math.sin(a) * d, haut * rnd_feu.uniform(0.55, 1.15), rayon * rnd_feu.uniform(0.7, 1.1), rnd_feu.uniform(0, math.pi))
    for k in range(3):
        langue(g, x + rnd_feu.uniform(-0.3, 0.3) * rayon, y, z + rnd_feu.uniform(-0.3, 0.3) * rayon, haut * rnd_feu.uniform(0.45, 0.7), rayon * 0.6, rnd_feu.uniform(0, math.pi), coeur=True)
def panache(g, x, y, z, haut=24.0, r0=1.4, vent=(0.55, 0.25)):
    if os.environ.get('MAKILA_PANACHE_STATIQUE') != '1': return   # v1.3 : la fumée est faite à l'exécution (feu.c) ; les tubes opaques cuits dominaient le ciel
    """colonne de fumée : tube à 9 côtés dont le rayon grossit et qui dérive avec le vent ; noir roussi à la base, gris de la brume au sommet (elle se fond dans le ciel)"""
    n = max(5, int(haut / 2.4)); ns = 9
    anneaux = []
    for k in range(n + 1):
        u = k / n
        r = r0 * (0.7 + 2.6 * u ** 0.85); cy = y + u * haut; cx = x + vent[0] * u * haut * 0.8 + 0.6 * math.sin(u * 5 + x); cz = z + vent[1] * u * haut * 0.8
        t = min(1.0, u ** 0.7)
        col = (int(34 + (150 - 34) * t), int(30 + (158 - 30) * t), int(28 + (166 - 28) * t))
        anneaux.append(([(cx + math.cos(2 * math.pi * q / ns) * r * (1 + 0.16 * math.sin(q * 2.3 + k)), cy + rnd_feu.uniform(-0.3, 0.3), cz + math.sin(2 * math.pi * q / ns) * r * (1 + 0.16 * math.cos(q * 1.7 + k))) for q in range(ns)], abgr(col)))
    for k in range(n):
        (A, ca), (B, cb) = anneaux[k], anneaux[k + 1]
        for q in range(ns):
            q2 = (q + 1) % ns
            g.tri_brut([A[q], A[q2], B[q2]], [ca, ca, cb]); g.tri_brut([A[q], B[q2], B[q]], [ca, cb, cb])
            NB_FEU[1] += 4
    (A, ca) = anneaux[-1]   # bouchon : le sommet se ferme
    for q in range(ns): g.tri_brut([A[q], A[(q + 1) % ns], (sum(p_[0] for p_ in A) / ns, A[0][1] + 1.0, sum(p_[2] for p_ in A) / ns)], [ca, ca, ca])

# ---------------------------------------------------------------- partie 2 : maisons effondrées (demande de dev : l'image du menu)
rnd_ru = random.Random(1912)
def poutre(g, P, a, b, e, col):
    """pièce de bois brute entre deux points locaux : 4 faces"""
    a, b = np.array(a, float), np.array(b, float); u = b - a; u /= max(1e-6, np.linalg.norm(u))
    v = np.cross(u, (0, 1, 0) if abs(u[1]) < 0.9 else (1, 0, 0)); v = v / np.linalg.norm(v) * e; w = np.cross(u, v)
    q = [v + w, w - v, -v - w, v - w]
    for k in range(4):
        q0, q1 = q[k], q[(k + 1) % 4]; F = [P(*(a + q0)), P(*(b + q0)), P(*(b + q1)), P(*(a + q1))]; m_ = (np.array(P(*a)) + np.array(P(*b))) / 2; n_ = np.cross(np.array(F[1]) - F[0], np.array(F[2]) - F[0])
        if float(np.dot(n_, sum(np.array(f) for f in F) / 4 - m_)) < 0: F.reverse()   # face tournée vers l'extérieur (une seule suffit)
        g.quad(*F, col)
def maison_ruine(g, o, y0):
    """murs cassés à hauteurs irrégulières, charpente brûlée tombée en travers, tôles au sol, gravats"""
    m = o.get('model', ''); w, d = o.get('emprise', [8.0, 7.0]); w *= 0.9; d *= 0.9
    P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0); R = rnd_ru; DEFAUT[0] = 'enduit'
    brique = 'brique' in m or 'etage' in m; planches = 'planches' in m
    mur = BRIQUE if brique else (BOIS if planches else (PISE if 'pise' in m or 'ronde' in m else (ADOBE if 'adobe' in m else CREPI)))
    brule = (46, 38, 34); e = 0.11 if not planches else 0.05
    def mur_casse(x0, z0, x1, z1):
        L = math.hypot(x1 - x0, z1 - z0); n = max(4, int(L / 0.95)); ux, uz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = -uz * e, ux * e
        creux = R.uniform(0.25, 0.75); large = R.uniform(0.14, 0.3); hs = []
        for k in range(n + 1):
            u = k / n; h = 2.7 if u < 0.04 or u > 0.96 else 2.5 + R.uniform(-0.7, 0.35)
            t = abs(u - creux) / large
            if t < 1: h = h * t * t + R.uniform(0.75, 1.15) * (1 - t * t)
            hs.append(max(0.75, h))
        for k in range(n):
            a, b = L * k / n, L * (k + 1) / n; A = (x0 + ux * a, z0 + uz * a); B = (x0 + ux * b, z0 + uz * b); ha, hb = hs[k], hs[k + 1]
            if planches and R.random() < 0.25: continue
            hm = min(ha, hb) * 0.6
            for s_ in (1, -1):   # bas du mur dans sa couleur, haut noirci
                p0, p1 = (A[0] + nx * s_, A[1] + nz * s_), (B[0] + nx * s_, B[1] + nz * s_)
                if s_ < 0: p0, p1, h0, h1 = p1, p0, hb, ha
                else: h0, h1 = ha, hb
                g.sombre = 0.85 if s_ > 0 else 0.5; g.quad(P(p0[0], -1.2, p0[1]), P(p1[0], -1.2, p1[1]), P(p1[0], hm, p1[1]), P(p0[0], hm, p0[1]), mur, True)
                g.sombre = 0.5 if s_ > 0 else 0.34; g.quad(P(p0[0], hm, p0[1]), P(p1[0], hm, p1[1]), P(p1[0], h1, p1[1]), P(p0[0], h0, p0[1]), mur, True)
            g.sombre = 0.7; g.quad(P(A[0] + nx, ha, A[1] + nz), P(B[0] + nx, hb, B[1] + nz), P(B[0] - nx, hb, B[1] - nz), P(A[0] - nx, ha, A[1] - nz), mur, True)
    X, Z = w / 2, d / 2
    for q in ((-X, Z, X, Z), (X, Z, X, -Z), (X, -Z, -X, -Z), (-X, -Z, -X, Z)): mur_casse(*q)
    # intérieur : tas de cendre et de gravats
    g.sombre = 0.6; c = (R.uniform(-0.8, 0.8), 0.9, R.uniform(-0.6, 0.6)); bord = [(X * 0.95 * math.cos(k * math.pi / 5), 0.12, Z * 0.95 * math.sin(k * math.pi / 5)) for k in range(10)]
    for k in range(10): g.tri(P(*bord[(k + 1) % 10]), P(*bord[k]), P(*c), (96, 80, 68))
    g.sombre = 1.0
    for k in range(7):   # charpente : un bout sur un mur, l'autre au sol
        x = R.uniform(-X, X); s_ = R.choice((1, -1)); poutre(g, P, (x, R.uniform(1.7, 3.0), Z * s_ * R.uniform(0.9, 1.05)), (x + R.uniform(-2, 2), R.uniform(0.2, 0.9), -Z * s_ * R.uniform(-0.2, 0.7)), 0.07, brule)
    for sx, sz in ((-X, Z), (X, -Z)): poutre(g, P, (sx, 0, sz), (sx + R.uniform(-0.3, 0.3), R.uniform(3.0, 3.7), sz + R.uniform(-0.3, 0.3)), 0.08, brule)   # poteaux d'angle
    chaume = 'chaume' in m or 'ronde' in m
    for k in range(5):   # pans de toit tombés : penchés contre les murs ou à plat
        a = R.uniform(0, 2 * math.pi); r = R.uniform(0.3, 1.0); cx, cz = math.cos(a) * X * r, math.sin(a) * Z * r; b = R.uniform(0, math.pi); l, k2 = R.uniform(0.9, 1.7), R.uniform(0.5, 0.9); p_ = R.uniform(-0.7, 0.7)
        vx, vz = math.cos(b), math.sin(b); y = 0.75 + abs(p_) * l * 0.5 + R.uniform(0, 0.3)
        q = [(cx + vx * l * i - vz * k2 * j, y + p_ * l * i + 0.12 * j, cz + vz * l * i + vx * k2 * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        g.sombre = 0.45 if chaume else R.uniform(0.5, 0.85); g.quad(*[P(*v) for v in q], CHAUME if chaume else TOLE_ROUILLE, True)
    ancien = g.lod; g.lod = 1; g.sombre = 0.75   # gravats autour, de près seulement
    for k in range(12):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(1.05, 1.4); t = R.uniform(0.1, 0.26); Q = repere(0, 0, R.uniform(0, 90), 0); cx, cz = math.cos(a) * X * r, math.sin(a) * Z * r
        S = lambda x, y, z, Q=Q, cx=cx, cz=cz: P(Q(x, y, z)[0] + cx, y, Q(x, y, z)[2] + cz)
        boite(g, S, -t * 1.5, t * 1.5, -0.2, t, -t, t, mur if k % 3 else brule)
    g.lod = ancien; g.sombre = 1.0
    return 2.2
def arbre_mort(g, x, z, y, s):
    """tronc noirci et branches nues"""
    P = repere(x, z, rnd_ru.uniform(0, 360), y); col = (58, 48, 42); ht = 3.4 * s; anc = DEFAUT[0]; DEFAUT[0] = 'ecorce'
    cylindre(g, P, 0.2 * s, -0.3, ht, 5, col)
    for k in range(6):
        a = k * 1.05 + rnd_ru.uniform(-0.4, 0.4); h0 = ht * rnd_ru.uniform(0.6, 1.0); l = rnd_ru.uniform(0.9, 1.9) * s; b = (math.cos(a) * l, h0 + l * rnd_ru.uniform(0.5, 1.1), math.sin(a) * l)
        poutre(g, P, (0, h0, 0), b, 0.055 * s, col); poutre(g, P, (b[0] * 0.55, h0 + (b[1] - h0) * 0.55, b[2] * 0.55), (b[0] * 0.7 - b[2] * 0.4, b[1] + 0.3 * s, b[2] * 0.7 + b[0] * 0.4), 0.03 * s, col)
    DEFAUT[0] = anc

OBJETS_SPECIAUX = {}
if ZONE == 'couchant':
    exec(open(os.path.join(RACINE, 'outils', 'decor_couchant.py')).read())
ARBRE_ANCIEN = arbre
if PACKS or ZONE.startswith(('essai_maison', 'pack01', 'pack02', 'pack03')):   # scènes d'essai des maisons modélisées dans Blender
    exec(open(os.path.join(RACINE, 'outils', 'decor_essai_maison.py')).read())

if PACKS or ZONE.startswith(('pack02', 'pack03')):   # végétation modélisée dans Blender (remplace les arbres calculés, dans cette scène seulement)
    exec(open(os.path.join(RACINE, 'outils', 'decor_vegetation.py')).read())
if SOLS03:   # sols, chemins, flaques, pierres (carte MKW4 : sol à 2 m)
    exec(open(os.path.join(RACINE, 'outils', 'decor_sols.py')).read())
# petites rues secondaires de Kivunda (v1.3), dans les grands vides ; chacune part du point le plus proche d'une route
RUES_X = [('Rue du nord-est', (0, -80), [(40, -92), (80, -102), (108, -120), (116, -138)], 5.0),
          ("Sentier du nord-ouest", (-65, -72), [(-68, -98), (-80, -122), (-86, -142)], 4.0),
          ('Sentier du marché nord', (55, -15), [(58, -45), (66, -70), (70, -97)], 3.8),
          ('Chemin du sud-est', (71, 80), [(76, 100), (66, 122), (50, 140)], 4.5),
          ('Ruelle de la lisière ouest', (-100, 15), [(-104, 40), (-112, 62), (-120, 80)], 3.6)]
def _echant(pts, pas=0.5):
    out = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = max(1, int(L / pas))
        for k in range(n): out.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    out.append(pts[-1]); return out
def tracer_rues_x():
    routes = [[(q[0] - CX, q[1] - CZ) for q in r['points']] for r in plan['rues'] + [plan['route']]]
    def proche(x, z):
        best = None
        for pts in routes:
            for q in _echant(pts, 1.0):
                if max(abs(q[0]), abs(q[1])) > DEMI - 4: continue
                d_ = math.hypot(q[0] - x, q[1] - z)
                if best is None or d_ < best[0]: best = (d_, q)
        return best[1]
    return [(nom, [proche(*dep)] + wp, larg) for nom, dep, wp, larg in RUES_X]
if PACKS:
    exec(open(os.path.join(RACINE, 'outils', 'decor_integration.py')).read())
if VILLES and PACKS:   # rive du lac, Mabila, Pinga, camps : façades, cases, tentes et couleurs du sol (25/12)
    exec(open(os.path.join(RACINE, 'outils', 'decor_villes.py')).read())
if ZONE_REELLE != ZONE: exec(open(os.path.join(RACINE, 'outils', 'decor_%s.py' % ZONE_REELLE)).read())
GOMA = ZONE == 'goma' and os.environ.get('MAKILA_ANCIEN') != '1' and os.environ.get('MAKILA_GOMA') != 'ancien'
POUSSIERE = (150, 78, 50)
if GOMA:   # façades, fenêtres, tôles et rues peintes (24/12)
    exec(open(os.path.join(RACINE, 'outils', 'decor_goma.py')).read())
GOMA2 = GOMA and os.environ.get('MAKILA_GOMA') != 'peinte'
if GOMA2:   # ville moderne d'après les images de dev (27/12)
    exec(open(os.path.join(RACINE, 'outils', 'decor_goma2.py')).read())
VILLAGE2 = PACKS and ZONE == ZONE_REELLE and ZONE in ('kivunda', 'mabila', 'pinga', 'sud_kivu', 'camps', 'fuite') and os.environ.get('MAKILA_VILLAGE') != 'ancien'
if VILLAGE2:   # villages d'après les images de dev (27/12)
    exec(open(os.path.join(RACINE, 'outils', 'decor_village2.py')).read())

nb_bat = 0
facades = []   # (x, z, largeur, profondeur, angle, y) des bâtiments, pour les petits objets devant
def poser_objet(o):
    global nb_bat
    x, z = o['x'] - CX, o['z'] - CZ
    if not dans_zone(x, z, 3):
        return
    t = o['type']; yaw = o.get('yaw', 0.0)
    th = math.radians(yaw)
    if t == 'batiment':
        w, d = o.get('emprise', [8.0, 7.0])
        y0 = y_pose(x, z, w * 0.45, d * 0.45, yaw)
        if o['model'].startswith('ville/'):
            if o.get('feu'): objets.sombre = 0.7
            hauteur, extra = batiment_ville(objets, o, y0)
            objets.sombre = 1.0
            ww, dd = w * 0.92, d * 0.92
            if o.get('feu'):
                foyer(objets, x, y0 + hauteur * 0.55, z, 2.4, 3.2)
                foyer(objets, x, y0 + hauteur * 0.75, z + d * 0.28, 1.4, 2.4)
                panache(objets, x, y0 + hauteur, z, haut=30.0, r0=2.0)
            for ex, ez, hx, hz in extra:
                cs, sn = math.cos(th), math.sin(th)
                boites.append((x + ex * cs + ez * sn, z - ex * sn + ez * cs, hx, hz, cs, sn, hauteur))
        else:
            if o.get('feu'): objets.sombre = 0.62   # v1.3 : murs et toit noircis par la suie
            if o.get('ruine'): maison(Geo(), o, y0); hauteur = maison_ruine(objets, o, y0)   # la version entière est calculée à vide : les tirages suivants ne bougent pas
            else: hauteur = maison(objets, o, y0)
            objets.sombre = 1.0
            ww, dd = w * 0.9, d * 0.9
            if o.get('feu'):   # flammes sur le toit et aux fenêtres, fumée au-dessus
                ang = math.radians(yaw); fz_ = (math.sin(ang), math.cos(ang))
                foyer(objets, x, y0 + hauteur * 0.62, z, min(ww, dd) * 0.28, 1.9)
                for sgn in (-1, 1):
                    foyer(objets, x + sgn * ww * 0.25, y0 + 1.5, z + dd * 0.51, 0.55, 1.5)
                panache(objets, x, y0 + hauteur, z, haut=float(o['feu']) if o['feu'] is not True else 22.0)
        # ombre douce au pied des murs (occlusion), un peu décalée à l'opposé du soleil
        if o['model'] == 'maison_02_case_ronde':
            rr = min(ww, dd) / 2; pied = [(x + rr * math.cos(2 * math.pi * k / 8), z + rr * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        else:
            cs_, sn_ = math.cos(th), math.sin(th)
            pied = [(x + a * cs_ + b * sn_, z - a * sn_ + b * cs_) for a, b in ((-ww / 2, -dd / 2), (ww / 2, -dd / 2), (ww / 2, dd / 2), (-ww / 2, dd / 2))]
        ombre_portee(objets, pied, min(hauteur, 7.0) * (1.1 if LUM04 else 1.5), force=0.55)   # soleil du matin : ombres plus longues que la lumière cuite
        facades.append((x, z, ww, dd, th, y0))
        if o['model'] == 'maison_02_case_ronde':
            cercles.append((x, z, min(ww, dd) / 2))
        else:
            boites.append((x, z, ww / 2, dd / 2, math.cos(th), math.sin(th), hauteur))
        emprises.append((x, z, 0.5 * math.hypot(w, d) + 2.0))
        nb_bat += 1
        if 'nom' in o:
            points.append((3, x, z, yaw))
    elif t == 'etal':
        y0 = sol(x, z)
        etal(objets, o, y0)
        if LUM04: objets.lod = 1; ombre_sol(objets, x - 0.75, z - 0.67, 1.95, 1.35, yaw, force=0.62, pas_m=3.0, mat='ombre_douce'); objets.lod = 0   # sous la bâche et à l'opposé du soleil (les étals semblaient flotter)
        boites.append((x, z, 1.5, 0.7, math.cos(th), math.sin(th), 2.4))
        emprises.append((x, z, 2.5))
    elif t == 'vehicule':
        y0 = y_pose(x, z, 1.0, 2.2, yaw)
        hw, hl, hh = vehicule(objets, o, y0)
        if o.get('feu'):
            foyer(objets, x, y0 + hh * 1.5, z, 0.8, 1.4); panache(objets, x, y0 + hh * 1.6, z, haut=15.0, r0=0.9)
        boites.append((x, z, hw, hl, math.cos(th), math.sin(th), hh))
        emprises.append((x, z, 3.5))
    elif t == 'feu':
        y0 = sol(x, z); foyer(objets, x, y0, z, float(o.get('rayon', 1.0)), float(o.get('haut', 1.8)))
        if o.get('fumee'): panache(objets, x, y0 + float(o.get('haut', 1.8)), z, haut=float(o['fumee']))
    elif t in OBJETS_SPECIAUX:
        OBJETS_SPECIAUX[t](o)
    elif t == 'depart':
        points.append((0, x, z, yaw))
    elif t == 'place':
        points.append((3, x, z, 0.0))
        emprises.append((x, z, float(o.get('rayon', 20))))
    elif t == 'terrain_foot':
        DEFAUT[0] = None
        P = repere(x, z, yaw, sol(x, z))
        L, Wd = o['taille'][0] / 2, o['taille'][1] / 2
        for sx in (-L, L):
            cg = repere(x, z, yaw, sol(x + sx * math.cos(th), z - sx * math.sin(th)))
            boite(objets, cg, sx - 0.06, sx + 0.06, 0, 2.2, -3.6, -3.5, (240, 240, 235))
            boite(objets, cg, sx - 0.06, sx + 0.06, 0, 2.2, 3.5, 3.6, (240, 240, 235))
            boite(objets, cg, sx - 0.06, sx + 0.06, 2.1, 2.25, -3.6, 3.6, (240, 240, 235))
        emprises.append((x, z, max(L, Wd)))
    elif t == 'arbre_isole':
        y0 = sol(x, z)
        r = arbre(objets, x, z, y0, 1.7, 'feuillu')
        cercles.append((x, z, r))
        emprises.append((x, z, 6))

for o in plan['objets']: poser_objet(o)

# clôture (piquets) le long des segments du plan
DEFAUT[0] = None
for o in plan['objets']:
    if o['type'] != 'cloture': continue
    pts = [(p[0] - CX, p[1] - CZ) for p in o['points']]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = int(L / 2.5)
        for k in range(n + 1):
            u = k / max(n, 1)
            if any(abs(u - op) < 0.04 for op in o.get('ouvertures', [])): continue
            px, pz = ax + (bx - ax) * u, az + (bz - az) * u
            if not dans_zone(px, pz, 2): continue
            P = repere(px, pz, 0, sol(px, pz))
            if RUINES:   # clôture cassée : piquets manquants, penchés
                if rnd_ru.random() < 0.35: continue
                poutre(objets, P, (0, -0.1, 0), (rnd_ru.uniform(-0.7, 0.7), rnd_ru.uniform(0.6, 1.3), rnd_ru.uniform(-0.7, 0.7)), 0.06, (70, 56, 46)); continue
            boite(objets, P, -0.06, 0.06, 0, 1.3, -0.06, 0.06, BOIS, haut=False)

# arbres : pieds exportés du jeu PC + petites forêts autour des clairières du plan
clairieres = [(c['x'] - CX, c['z'] - CZ, c['r']) for c in plan['clairieres_foret']]
clairieres = [c for c in clairieres if abs(c[0]) < DEMI + c[2] and abs(c[1]) < DEMI + c[2]]

def bruit(x, z, f=0.03, graine=0):
    # bruit de valeur lissé (pas de dépendance)
    def h(i, j):
        return ((i * 73856093) ^ (j * 19349663) ^ (graine * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v

def libre(x, z, marge):
    if not dans_zone(x, z, 1): return False
    if rue(x, z) > 0.04: return False
    for cx, cz, r in emprises:
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + marge) ** 2: return False
    return True

def hors_clairiere(x, z):
    for cx, cz, r in clairieres:
        if (x - cx) ** 2 + (z - cz) ** 2 < r * r: return False
    return True

arbres = []
for p in T['arbres']:
    x, z = p[0] - CX, p[2] - CZ
    if libre(x, z, 1.5): arbres.append((x, z, rnd.uniform(0.9, 1.4), 'feuillu'))
PAS_A = 5.5
zs = np.arange(-DEMI, DEMI, PAS_A)
for gz in zs:
    for gx in zs:
        x = gx + rnd.uniform(0, PAS_A); z = gz + rnd.uniform(0, PAS_A)
        bord = max(abs(x), abs(z)) > DEMI - 28        # ceinture de forêt au bord de la carte
        f = bruit(x, z) * 0.75 + bruit(x, z, 0.09, 3) * 0.25
        if not bord and (not hors_clairiere(x, z) or f < 0.45): continue
        if bord and f < 0.18: continue
        if not libre(x, z, 1.0): continue
        r = rnd.random()
        esp = 'eucalyptus' if (f > 0.75 and r < 0.35) else 'buisson' if r < 0.2 else 'feuillu'
        if esp == 'feuillu' and rnd_v.random() < (0.12 if bord else 0.3): esp = rnd_v.choice(['manguier', 'manguier', 'palmier', 'acacia', 'acacia'])
        arbres.append((x, z, rnd.uniform(0.8, 1.35), esp))
# arbres épars près des maisons (manguiers, avocatiers)
for cx, cz, r in emprises[:nb_bat]:
    if rnd.random() < 0.35:
        a = rnd.uniform(0, 2 * math.pi); x, z = cx + math.cos(a) * (r + 2.5), cz + math.sin(a) * (r + 2.5)
        if libre(x, z, 0.5): arbres.append((x, z, rnd.uniform(0.9, 1.3), 'feuillu' if rnd_v.random() < 0.4 else rnd_v.choice(['manguier', 'palmier', 'manguier'])))

# v1.6 : lac Kivu sur la carte de Minova (l'eau est dessinée par le jeu à LAC_Y = 11,8) : aucun arbre les pieds dans l'eau,
# et une plage dégagée autour des trois barques. L'arbre écarté est quand même tiré, dans une géométrie jetée : la forêt restante ne bouge pas.
LAC_Y = 11.8; LAC = ZONE == 'sud_kivu' or ZONE_REELLE == 'passage'
def dans_le_lac(x, z):
    if ZONE_REELLE == 'passage': return z > 8 and sol(x, z) < LAC_Y + 0.35
    return LAC and z > 20 and (sol(x, z) < LAC_Y + 0.25 or (118 < x < 154 and 56 < z < 100))
nb_lac = 0
for x, z, s, esp in arbres:
    if dans_le_lac(x, z): arbre(Geo(), x, z, sol(x, z), s, esp); nb_lac += 1; continue
    mort = RUINES and esp != 'buisson' and rnd_ru.random() < (0.75 if math.hypot(x - 15, z - 25) < 75 else 0.45)   # autour du village, presque tout a brûlé
    r = arbre(Geo() if mort else objets, x, z, sol(x, z), s, esp)
    if mort: arbre_mort(objets, x, z, sol(x, z), min(s, 1.8))
    if r > 0: cercles.append((x, z, r))

# ---------------------------------------------------------------- petits objets du quotidien (v0.7), de près seulement
rnd_d = random.Random(55)
JAUNE = (226, 186, 40); PLASTIQUES = [(220, 220, 214), (200, 50, 40), (40, 90, 170), (60, 140, 70)]
def bidon(g, x, z, a, col=JAUNE):
    P = repere(x, z, a, sol(x, z))
    boite(g, P, -0.17, 0.17, 0, 0.42, -0.09, 0.09, col)
    boite(g, P, 0.07, 0.13, 0.42, 0.48, -0.03, 0.03, (40, 40, 40))       # bouchon
    boite(g, P, -0.12, 0.02, 0.42, 0.46, -0.025, 0.025, col)              # poignée
def chaise(g, x, z, a):
    col = rnd_d.choice(PLASTIQUES); P = repere(x, z, a, sol(x, z))
    boite(g, P, -0.22, 0.22, 0.42, 0.47, -0.22, 0.22, col)
    boite(g, P, -0.22, 0.22, 0.47, 0.88, -0.24, -0.2, col)
    for lx in (-0.19, 0.16):
        for lz in (-0.19, 0.16):
            boite(g, P, lx, lx + 0.035, 0, 0.42, lz, lz + 0.035, col, haut=False)
def sac(g, x, z, a):
    P = repere(x, z, a, sol(x, z))
    boite(g, P, -0.25, 0.25, 0, 0.32, -0.18, 0.18, rnd_d.choice([(210, 204, 186), (190, 176, 140), (150, 150, 150)]))
def cloture(g, x0, z0, x1, z1):
    # clôture en bois : piquets tous les 1,6 m et deux traverses (pas de collision : on l'enjambe)
    L = math.hypot(x1 - x0, z1 - z0); n = max(1, int(L / 1.6)); a = math.degrees(math.atan2(x1 - x0, z1 - z0))
    bois_c = (118, 90, 60)
    for k in range(n + 1):
        t = k / n; x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        P = repere(x, z, a + rnd_d.uniform(-6, 6), sol(x, z))
        boite(g, P, -0.05, 0.05, -0.1, 1.15 + rnd_d.uniform(-0.1, 0.1), -0.05, 0.05, bois_c)
    for hy in (0.45, 0.9):
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            xa, za = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0; xb, zb = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            xm, zm = (xa + xb) / 2, (za + zb) / 2
            P = repere(xm, zm, a, (sol(xa, za) + sol(xb, zb)) / 2)
            boite(g, P, -0.03, 0.03, hy, hy + 0.07, -L / n / 2, L / n / 2, tuple(int(v * 0.9) for v in bois_c))
if VILLAGE2: cloture_neuve()
objets.lod = 1
nb_obj = 0
for x, z, w, d, th, y0 in facades:
    cs_, sn_ = math.cos(th), math.sin(th)
    def monde_pt(lx, lz): return x + lx * cs_ + lz * sn_, z - lx * sn_ + lz * cs_
    yaw = math.degrees(th)
    r = rnd_d.random()
    if r < 0.55:   # devant la porte : bidons, chaises, sacs
        for k in range(rnd_d.randint(1, 4)):
            lx = rnd_d.uniform(-w / 2 + 0.5, w / 2 - 0.5); lz = d / 2 + rnd_d.uniform(0.5, 1.3)
            px, pz = monde_pt(lx, lz)
            if not dans_zone(px, pz, 2) or rue(px, pz) > 0.3: continue
            q = rnd_d.random()
            if q < 0.45: bidon(objets, px, pz, yaw + rnd_d.uniform(-40, 40), JAUNE if rnd_d.random() < 0.8 else (40, 90, 170))
            elif q < 0.8: chaise(objets, px, pz, yaw + rnd_d.uniform(-30, 30))
            else: sac(objets, px, pz, yaw + rnd_d.uniform(-50, 50))
            nb_obj += 1
    if rnd_d.random() < 0.3 and w < 14:   # clôture derrière la maison
        lz = -d / 2 - rnd_d.uniform(2.5, 4.0)
        ax, az = monde_pt(-w / 2 - 1.0, lz); bx, bz = monde_pt(w / 2 + 1.0, lz)
        ok = all(dans_zone(px, pz, 2) and rue(px, pz) < 0.04 and
                 not any((px - b[0]) ** 2 + (pz - b[1]) ** 2 < (max(b[2], b[3]) + 0.3) ** 2 for b in boites)
                 for px, pz in ((ax, az), (bx, bz), ((ax + bx) / 2, (az + bz) / 2)))
        if ok: cloture(objets, ax, az, bx, bz); nb_obj += 1
# pierres : bords de rues et lisières
for k in range(500):
    x, z = rnd_d.uniform(-DEMI, DEMI), rnd_d.uniform(-DEMI, DEMI)
    rr = rue(x, z)
    if not (0.0 < rr < 0.25 or (rr == 0 and rnd_d.random() < 0.25)): continue
    if any((x - b[0]) ** 2 + (z - b[1]) ** 2 < (max(b[2], b[3]) + 1.0) ** 2 for b in boites): continue
    g0 = rnd_d.uniform(95, 135); pierre(objets, x, z, rnd_d.uniform(0.3, 0.8), (int(g0 * 1.05), int(g0), int(g0 * 0.92))); nb_obj += 1
objets.lod = 0
# poteaux électriques le long des rues (avec fils), visibles de loin
poteaux = []
for k in range(0 if ZONE == 'couchant' or ZONE_REELLE != ZONE else 4000):
    x, z = rnd_d.uniform(-DEMI + 4, DEMI - 4), rnd_d.uniform(-DEMI + 4, DEMI - 4)
    if not (0.02 < rue(x, z) < 0.2): continue
    if any(math.hypot(x - px, z - pz) < 28 for px, pz in poteaux): continue
    if any((x - b[0]) ** 2 + (z - b[1]) ** 2 < (max(b[2], b[3]) + 1.2) ** 2 for b in boites): continue
    poteaux.append((x, z))
for x, z in poteaux:
    P = repere(x, z, 0, sol(x, z))
    cylindre(objets, P, 0.11, -0.3, 7.2, 4, (96, 80, 64))
    boite(objets, P, -0.7, 0.7, 6.8, 6.9, -0.05, 0.05, (80, 68, 56))
    cercles.append((x, z, 0.18))
fils = 0
for i, (x, z) in enumerate(poteaux):   # fil vers le poteau le plus proche (26-40 m), une fois par paire
    best = None
    for j, (x2, z2) in enumerate(poteaux):
        if j <= i: continue
        d = math.hypot(x2 - x, z2 - z)
        if 26 < d < 40 and (best is None or d < best[0]): best = (d, x2, z2)
    if not best: continue
    d, x2, z2 = best
    y1, y2 = sol(x, z), sol(x2, z2)
    def pt(t): return (x + (x2 - x) * t, y1 + (y2 - y1) * t + 6.85 - 1.6 * 4 * t * (1 - t), z + (z2 - z) * t)
    for k in range(6):   # chaînette en 6 segments, fil = bande fine vue des deux côtés
        a, b = pt(k / 6), pt((k + 1) / 6)
        objets.quad(a, b, (b[0], b[1] + 0.035, b[2]), (a[0], a[1] + 0.035, a[2]), (40, 40, 40), rv=True, mat=None)
    fils += 1
# traces de pneus sur les rues (v0.8) : deux bandes sombres à bords doux, de près seulement
objets.lod = 1; nb_traces = 0
def bande(a, b, w, alpha):
    if SOLS03 or GOMA: return   # traces peintes dans la texture de route
    ax, az = a; bx, bz = b; dx, dz = bx - ax, bz - az; l = math.hypot(dx, dz) or 1; px, pz = -dz / l * w, dx / l * w
    rang = [(-1, 0.02), (0, 0.3), (1, 0.02)]   # bord, milieu (plateau de ombre.png), bord
    col = int(alpha * 255) << 24
    for (k0, u0), (k1, u1) in zip(rang, rang[1:]):
        p00 = (ax + px * k0, 0, az + pz * k0); p01 = (ax + px * k1, 0, az + pz * k1)
        p10 = (bx + px * k0, 0, bz + pz * k0); p11 = (bx + px * k1, 0, bz + pz * k1)
        P_ = [(q[0], sol(q[0], q[2]) + 0.07, q[2]) for q in (p00, p01, p11, p10)]
        U = [(u0, 0.3), (u1, 0.3), (u1, 0.7), (u0, 0.7)]
        n = np.cross(np.subtract(P_[1], P_[0]), np.subtract(P_[2], P_[0]))
        o = (0, 1, 2, 3) if n[1] > 0 else (0, 3, 2, 1)
        objets.tri_uv((P_[o[0]], P_[o[1]], P_[o[2]]), (U[o[0]], U[o[1]], U[o[2]]), (col,) * 3, 'ombre')
        objets.tri_uv((P_[o[0]], P_[o[2]], P_[o[3]]), (U[o[0]], U[o[2]], U[o[3]]), (col,) * 3, 'ombre')
rnd_t = random.Random(66)
for rue_ in plan['rues'] + [plan['route']]:
    pts = [(q[0] - CX, q[1] - CZ) for q in rue_['points']]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az); n = max(1, int(L / 2.0)); dx, dz = (bx - ax) / L, (bz - az) / L; px, pz = -dz, dx
        dec = rnd_t.uniform(-0.6, 0.6)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0; x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            if not (dans_zone(x0, z0, 2) and dans_zone(x1, z1, 2)): continue
            if rnd_t.random() < 0.15: continue   # traces interrompues
            dec += rnd_t.uniform(-0.08, 0.08); dec = max(-0.9, min(0.9, dec))
            for cote in (-0.85, 0.85):
                o = cote + dec
                bande((x0 + px * o, z0 + pz * o), (x1 + px * o, z1 + pz * o), 0.3, 0.11); nb_traces += 1
# gravillons (tétraèdres plats) sur les rues et la poussière, de près seulement
nb_grav = 0
for k in range(2500 if not SOLS03 else 0):
    x, z = rnd_t.uniform(-DEMI, DEMI), rnd_t.uniform(-DEMI, DEMI)
    if rue(x, z) < 0.3 and rnd_t.random() < 0.9: continue   # surtout sur les rues (sur l'herbe : rares)
    y = sol(x, z); r_ = rnd_t.uniform(0.04, 0.10); a0 = rnd_t.uniform(0, 6.28)
    g0 = rnd_t.uniform(125, 185); col = (int(g0), int(g0 * 0.94), int(g0 * 0.88))   # cailloux gris-beige
    b_ = [(x + math.cos(a0 + q * 2.094) * r_, y - 0.01, z + math.sin(a0 + q * 2.094) * r_) for q in range(3)]
    t_ = (x, y + r_ * 0.45, z)
    for q in range(3):
        objets.tri(b_[q], b_[(q + 1) % 3], t_, col, mat=None) if False else objets.tri(b_[(q + 1) % 3], b_[q], t_, col, mat=None)
    nb_grav += 1
objets.lod = 0
print('feu : langues', NB_FEU[0], 'fumée', NB_FEU[1]) if ZONE != 'kivunda' else None
print('petits objets', nb_obj, 'poteaux', len(poteaux), 'fils', fils, 'traces', nb_traces, 'gravillons', nb_grav)

# points de départ des combattants M23 et des habitants
def lieu(nom_contient):
    if nom_contient == 'carrefour': return 250.0 - CX, 556.0 - CZ
    for o in plan['objets']:
        if nom_contient in o.get('nom', ''): return o['x'] - CX, o['z'] - CZ
    return None
m23 = []
for nom, n in (() if plan.get('spawns') else (('carrefour', 2), ('marché', 4), ('Parvis', 3), ('École', 3), ('football', 2), ('Château', 2))):
    c = lieu(nom)
    if c is None: continue
    for k in range(n):
        for essai in range(40):
            a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(3, 14)
            x, z = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
            if dans_zone(x, z, 6) and all((x - b[0]) ** 2 + (z - b[1]) ** 2 > (max(b[2], b[3]) + 1.5) ** 2 for b in boites):
                m23.append((1, x, z, rnd.uniform(0, 360))); break
for sx_, sz_, sa_ in plan.get('spawns', {}).get('m23', []):   # v1.3 : zone 2 : positions données par le plan (absolues)
    x, z = sx_ - CX, sz_ - CZ
    if dans_zone(x, z, 6): m23.append((1, x, z, sa_))
rnd_civ = random.Random(7)   # tirage à part : ajouter un objet ailleurs ne change pas les habitants
civils = []
for o in plan['objets']:
    if o['type'] == 'etal':
        x, z = o['x'] - CX, o['z'] - CZ
        if dans_zone(x, z, 6) and rnd_civ.random() < 0.6:
            civils.append((2, x + rnd_civ.uniform(-2, 2), z + 2.2, rnd_civ.uniform(0, 360)))
civils = civils[:8]
for sx_, sz_, sa_ in plan.get('spawns', {}).get('civils', []):
    x, z = sx_ - CX, sz_ - CZ
    if dans_zone(x, z, 6): civils.append((2, x, z, sa_))
# quelques habitants devant les maisons de la rue du sud, près du départ de Patrick
dep = [p for p in points if p[0] == 0][0]
proches = [e for e in emprises[:nb_bat] if math.hypot(e[0] - dep[1], e[1] - dep[2]) < 60] if not plan.get('spawns') else []
rnd_civ.shuffle(proches)
for cx, cz, r in proches[:5]:
    a = math.atan2(dep[1] - cx, dep[2] - cz)
    civils.append((2, cx + math.sin(a) * (r - 0.5), cz + math.cos(a) * (r - 0.5), rnd_civ.uniform(0, 360)))
points += m23 + civils
print('arbres écartés du lac', nb_lac) if LAC else None
print('batiments', nb_bat, 'arbres', len(arbres), 'M23', len(m23), 'civils', len(civils), 'boites', len(boites), 'cercles', len(cercles))

# ---------------------------------------------------------------- v1.3 : limites naturelles et village plus continu (Kivunda)
# Poste-passe placé APRÈS la forêt, les petits objets, les habitants et les combattants, avec ses propres tirages : rien de ce qui existe ne bouge
# (arbres, M23, civils, collisions d'origine identiques ; seuls s'ajoutent des objets). Désactivable : MAKILA_SANS_EXTRAS=1.
NB_EXTRA = {'maisons': 0, 'barrages': 0, 'clotures': 0, 'arbres': 0, 'vehicules': 0, 'ruines': 0}
if ZONE == 'kivunda' and not os.environ.get('MAKILA_SANS_EXTRAS'):
    rnd_x = random.Random(2024); _T0 = len(objets.t) // 3
    _rnd_sauve, _rnd_d_sauve = rnd, rnd_d
    rnd = rnd_x; rnd_d = random.Random(2025); _RND_GLOBAL[0] = rnd_x          # tirages à part pendant tout le poste-passe
    routes_g = [([(q[0] - CX, q[1] - CZ) for q in r['points']], r['largeur_m']) for r in plan['rues'] + [plan['route']]]
    def _libre_x(x, z, rayon, marge=1.0, marge_arbre=1.0):
        if not dans_zone(x, z, 4): return False
        for b in boites:
            if math.hypot(b[0] - x, b[1] - z) < max(b[2], b[3]) * 1.05 + rayon + marge: return False
        for c in cercles:
            if math.hypot(c[0] - x, c[1] - z) < c[2] + rayon * 0.6 + marge_arbre: return False
        for pt in points:
            if math.hypot(pt[1] - x, pt[2] - z) < rayon + 5: return False
        return True
    def _cloture_col(ax, az, bx, bz, haut=1.3):
        L = math.hypot(bx - ax, bz - az)
        if L < 0.5: return
        cloture(objets, ax, az, bx, bz)
        ang = math.atan2(bx - ax, bz - az)
        boites.append(((ax + bx) / 2, (az + bz) / 2, 0.12, L / 2, math.cos(ang), math.sin(ang), haut)); NB_EXTRA['clotures'] += 1
    TRIS_POSER = {}
    def _poser(modele, x, z, yaw, **kw):
        o = {'type': 'batiment' if modele.startswith('maison') else 'vehicule', 'x': x + CX, 'z': z + CZ, 'yaw': yaw, 'model': modele}
        if o['type'] == 'batiment': o['emprise'] = kw.get('emprise', [8.0, 7.0])
        _t = len(objets.t) // 3; poser_objet(o); TRIS_POSER[modele] = TRIS_POSER.get(modele, 0) + len(objets.t) // 3 - _t
    # 0. petites rues secondaires dans les grands vides (peintes dans la carte des sols : la couleur de rue est calculée plus bas)
    rues_x = []
    for nom_, pts_, larg_ in tracer_rues_x():
        rues_x.append((pts_, larg_))
        for q in _echant(pts_, 1.0):
            for dj in range(-2, 3):
                for di in range(-2, 3):
                    i_ = int(round((q[0] - X0) / PAS_S)) + di; j_ = int(round((q[1] - Z0) / PAS_S)) + dj
                    if 0 <= i_ < N_S and 0 <= j_ < N_S:
                        d_ = math.hypot(X0 + i_ * PAS_S - q[0], Z0 + j_ * PAS_S - q[1])
                        SOLS[j_, i_, 4] = max(SOLS[j_, i_, 4], min(1.0, max(0.0, (larg_ / 2 + 1.7 - d_) / 1.6)))
    routes_g += rues_x
    def _barricade(ax, az, bx, bz):   # barrière de planches et de piquets (peu de triangles), avec collision
        L = math.hypot(bx - ax, bz - az); a_ = math.degrees(math.atan2(bx - ax, bz - az)); mx, mz = (ax + bx) / 2, (az + bz) / 2
        Pm = repere(mx, mz, a_, sol(mx, mz))
        for hy in (0.35, 0.8, 1.25): boite(objets, Pm, -0.05, 0.05, hy, hy + 0.14, -L / 2, L / 2, (96, 74, 52))
        for t_ in (0.0, 0.5, 1.0):
            px_, pz_ = ax + (bx - ax) * t_, az + (bz - az) * t_
            boite(objets, repere(px_, pz_, a_, sol(px_, pz_)), -0.1, 0.1, -0.1, 1.55, -0.1, 0.1, (84, 64, 44))
        boites.append((mx, mz, 0.15, L / 2, math.cos(math.radians(a_)), math.sin(math.radians(a_)), 1.5)); NB_EXTRA['clotures'] += 1
    # 1. barrages : là où une route sort de la carte, deux véhicules en travers, une clôture entre deux maisons abandonnées et des arbres derrière
    sorties = []
    for pts, larg in routes_g:
        E = _echant(pts)
        dedans = [max(abs(x), abs(z)) < DEMI - 3 for x, z in E]
        for k in range(1, len(E)):
            if dedans[k] == dedans[k - 1]: continue
            ki = k - 1 if dedans[k - 1] else k; pas_i = -1 if dedans[k - 1] else 1   # ki : dernier point dedans ; pas_i : sens vers l'intérieur de la carte
            j = ki
            while 0 < j < len(E) - 1 and dedans[j] and math.hypot(E[j][0] - E[ki][0], E[j][1] - E[ki][1]) < 22.0: j += pas_i
            bx_, bz_ = E[j]; dx, dz = E[ki][0] - bx_, E[ki][1] - bz_; L = math.hypot(dx, dz) or 1.0   # direction : vers le bord
            if all(math.hypot(bx_ - s_[0], bz_ - s_[1]) > 25 for s_ in sorties): sorties.append((bx_, bz_, dx / L, dz / L, larg, E[ki][0], E[ki][1]))
    for bx_, bz_, dx, dz, larg, ex, ez in sorties:
        h = larg / 2; yr = math.degrees(math.atan2(dx, dz)); nx, nz = -dz, dx   # n : travers de la route
        def P(u, v): return bx_ + dx * u + nx * v, bz_ + dz * u + nz * v
        # deux barricades de planches en quinconce (peu de triangles) : plus aucun passage, on peut les contourner seulement par la forêt
        ax_, az_ = P(0.0, -h - 0.3); bx2_, bz2_ = P(0.0, 0.6); _barricade(ax_, az_, bx2_, bz2_)
        ax_, az_ = P(1.9, -0.6); bx2_, bz2_ = P(1.9, h + 0.3); _barricade(ax_, az_, bx2_, bz2_)
        for k in range(5):   # sacs et planches au pied des barricades
            x_, z_ = P(rnd_x.uniform(-0.3, 2.2), rnd_x.uniform(-h, h)); P_ = repere(x_, z_, rnd_x.uniform(0, 360), sol(x_, z_))
            boite(objets, P_, -0.35, 0.35, 0, 0.3, -0.2, 0.2, (150, 140, 118))
        # de chaque côté : une clôture jusqu'au bord de la route ; une maison abandonnée d'un côté, un massif de buissons de l'autre
        for sg in (-1, 1):
            ax_, az_ = P(0.3, sg * (h + 0.2)); cx_, cz_ = P(-0.5, sg * (h + 5.0))
            _cloture_col(ax_, az_, cx_, cz_)
            if sg == (-1 if rnd_x.random() < 0.5 else 1) or NB_EXTRA['barrages'] % 2 == (0 if sg < 0 else 1):
                hx_, hz_ = P(1.0, sg * (h + 9.0)); yaw_m = math.degrees(math.atan2(-nx * sg, -nz * sg))   # la façade regarde la route
                _poser('maison_10_endommagee', hx_, hz_, yaw_m, emprise=[9.0, 8.0]); NB_EXTRA['ruines'] += 1
            else:
                for k in range(3):
                    x_, z_ = P(0.5 + k * 2.2, sg * (h + 6.5 + rnd_x.uniform(-0.5, 1.0)))
                    arbre(objets, x_, z_, sol(x_, z_), rnd_x.uniform(1.8, 2.2), 'buisson'); cercles.append((x_, z_, 2.0))
        # arbres derrière le barrage : la route disparaît dans la végétation
        for k in range(7):
            u = 6 + k * 3.0 + rnd_x.uniform(-1, 1); v = rnd_x.uniform(-h - 3, h + 3); x_, z_ = P(u, v)
            if not dans_zone(x_, z_, 3): continue
            arbre(objets, x_, z_, sol(x_, z_), rnd_x.uniform(1.6, 2.2), 'buisson')   # buissons épais (peu de triangles) : la route disparaît dans la végétation
            cercles.append((x_, z_, 1.6)); NB_EXTRA['arbres'] += 1
        NB_EXTRA['barrages'] += 1
    NB_EXTRA['par_modele'] = dict(TRIS_POSER); NB_EXTRA['tris_barrages'] = len(objets.t) // 3 - _T0; _T1 = len(objets.t) // 3
    # 2. maisons en plus, le long des routes, là où il n'y a rien : orientées vers la route, jamais sur un arbre, un mur ou un point de départ
    modeles = ['maison_03_briques_tole', 'maison_07_longue_adobe', 'maison_05_planches_appentis', 'maison_04_crepie_veranda', 'maison_09_peinte_barreaux', 'maison_06_boutique', 'maison_08_cuisine_exterieure']
    cands = []
    for pts, larg in routes_g:
        E = _echant(pts, 1.0)
        for k in range(0, len(E) - 1, 9):
            x, z = E[k]; x2, z2 = E[min(k + 1, len(E) - 1)]; L = math.hypot(x2 - x, z2 - z) or 1.0; dx, dz = (x2 - x) / L, (z2 - z) / L
            if max(abs(x), abs(z)) > DEMI - 20: continue
            for sg in (-1, 1):
                off = larg / 2 + 6.0 + rnd_x.uniform(0, 3.0)
                cands.append((x - dz * sg * off, z + dx * sg * off, -sg * (-dz), -sg * dx))   # position, vers la route (nx, nz)
    rnd_x.shuffle(cands)
    nmax = int(os.environ.get('MAKILA_NMAX', '12'))
    for x, z, vx, vz in cands:
        if NB_EXTRA['maisons'] >= nmax: break
        if not dans_zone(x, z, 22) or rue(x, z) > 0.04: continue
        if not _libre_x(x, z, 5.0, 1.5, 1.0): continue   # on ne comble que les trous (12-14 m de vide autour du centre)
        yaw = math.degrees(math.atan2(vx, vz))
        mod = modeles[rnd_x.randrange(len(modeles))]
        _poser(mod, x, z, yaw, emprise=[7.0, 7.0] if mod == 'maison_07_longue_adobe' else [8.0, 7.0]); NB_EXTRA['maisons'] += 1
        if rnd_x.random() < 0.5:   # clôture derrière la maison (bloque, comme dans un vrai village)
            bxx, bzz = x - vx * 7.5, z - vz * 7.5; px_, pz_ = -vz, vx
            a_, b_ = (bxx - px_ * 5, bzz - pz_ * 5), (bxx + px_ * 5, bzz + pz_ * 5)
            if all(_libre_x(q[0], q[1], 0.5, 0.2) for q in (a_, b_, (bxx, bzz))): _cloture_col(a_[0], a_[1], b_[0], b_[1])
    NB_EXTRA['tris_maisons'] = len(objets.t) // 3 - _T1; _T2 = len(objets.t) // 3
    # 3. lisière infranchissable : végétation dense (collisions des arbres du bord agrandies, buissons épais dans les trous) sur un anneau à 9 m du bord.
    #    Le joueur peut toujours aller partout dans le village et sa forêt proche ; il ne peut plus atteindre le bord de la carte (ni la plaine qui le prolonge).
    BAND = DEMI - 9.0; R_ARBRE_BORD = 1.1; R_BUISSON = 2.4
    for k_, (cx_, cz_, r_) in enumerate(cercles):
        if max(abs(cx_), abs(cz_)) > BAND - 2.0 and r_ < R_ARBRE_BORD: cercles[k_] = (cx_, cz_, R_ARBRE_BORD)
    def _bloque_pt(x, z, R=0.5):
        for b in boites:
            if math.hypot(b[0] - x, b[1] - z) > b[2] + b[3] + R: continue
            xx, zz = x - b[0], z - b[1]; lx, lz = xx * b[4] - zz * b[5], xx * b[5] + zz * b[4]
            qx, qz = min(max(lx, -b[2]), b[2]), min(max(lz, -b[3]), b[3])
            if (lx - qx) ** 2 + (lz - qz) ** 2 < R * R: return True
        for c in cercles:
            if abs(c[0] - x) < c[2] + R and abs(c[1] - z) < c[2] + R and math.hypot(c[0] - x, c[1] - z) < c[2] + R: return True
        return False
    nb_bord = 0
    def _haie(x_, z_):
        sc = rnd_x.uniform(0.9, 1.15); ry = 1.9 * sc
        teinte = rnd_x.choice([(58, 96, 34), (70, 104, 40), (50, 84, 36), (64, 92, 38)])
        boule(Geo() if dans_le_lac(x_, z_) or PACKS else objets, (x_, sol(x_, z_) + ry * 0.62, z_), 2.8 * sc, ry, 2.8 * sc, teinte, 0.22, 'feuilles_sombre', rnd=rnd_x)   # un houppier épais en plans croisés (~16 triangles), sans ombre dessinée
        if PACKS: haie(x_, z_, ry)
        cercles.append((x_, z_, R_BUISSON))
    for pas_, passes in ((0.9, 1), (0.25, 4)):   # première passe grossière, puis passes fines tant qu'il reste un passage de plus de 1 m
        for _ in range(passes):
            ajout = 0
            for t_ in np.arange(-BAND, BAND, pas_):
                for (x_, z_) in ((t_, -BAND), (BAND, t_), (-t_, BAND), (-BAND, -t_)):
                    if _bloque_pt(x_, z_): continue
                    _haie(x_, z_); nb_bord += 1; ajout += 1
            if pas_ < 0.5 and ajout == 0: break
    # mur de collision invisible, épais, DERRIÈRE la haie (la poussée séquentielle laisse passer les interstices de 0,7 m entre buissons)
    for (_cx, _cz, _hx, _hz) in ((0, DEMI - 4.0, DEMI, 3.0), (0, -(DEMI - 4.0), DEMI, 3.0), (DEMI - 4.0, 0, 3.0, DEMI), (-(DEMI - 4.0), 0, 3.0, DEMI)):
        boites.append((_cx, _cz, _hx, _hz, 1.0, 0.0, 3.0))
    NB_EXTRA['buissons_bord'] = nb_bord; NB_EXTRA['tris_lisiere'] = len(objets.t) // 3 - _T2
    rnd, rnd_d = _rnd_sauve, _rnd_d_sauve; _RND_GLOBAL[0] = _rnd_sauve
print('extras Kivunda :', NB_EXTRA, '-> boites', len(boites), 'cercles', len(cercles), 'sorties de route', len(sorties) if ZONE == 'kivunda' else 0)

# ---------------------------------------------------------------- sol : couleurs, lumière cuite, morceaux de 32 m
LAT = np.array([172, 84, 48]); BRUN = np.array([118, 84, 56]); HERBE = np.array([72, 118, 40]); ROCHE = np.array([112, 106, 96])
RUE = np.array([186, 98, 58])
if ZONE == 'goma':      # sol volcanique sombre (Nyiragongo), rues de cendre
    LAT = np.array([98, 90, 86]); BRUN = np.array([82, 76, 70]); HERBE = np.array([64, 98, 50]); ROCHE = np.array([70, 68, 66]); RUE = np.array([96, 92, 90])
elif ZONE == 'pinga':   # hauteurs : herbe vive, terre ocre
    LAT = np.array([150, 104, 66]); BRUN = np.array([110, 90, 58]); HERBE = np.array([60, 134, 52]); ROCHE = np.array([116, 112, 100]); RUE = np.array([172, 124, 84])
elif ZONE == 'sud_kivu':   # rive : sable clair
    LAT = np.array([200, 174, 124]); BRUN = np.array([160, 138, 98]); HERBE = np.array([92, 130, 68]); ROCHE = np.array([128, 122, 110]); RUE = np.array([210, 188, 144])
elif ZONE == 'camps':   # plaine de poussière claire
    LAT = np.array([196, 150, 108]); BRUN = np.array([152, 122, 88]); HERBE = np.array([132, 134, 72]); ROCHE = np.array([140, 128, 112]); RUE = np.array([204, 168, 122])
elif RUINES:   # terre brune et cendre, herbe morte
    LAT = np.array([118, 84, 60]); BRUN = np.array([88, 68, 52]); HERBE = np.array([112, 102, 62]); ROCHE = np.array([96, 90, 84]); RUE = np.array([112, 86, 66])
elif ZONE.startswith(('pack02', 'pack03')):   # herbe olive, moins vive
    HERBE = np.array([92, 108, 50])
if CLIMAT04 and not RUINES and ZONE in ('mabila', 'goma', 'pinga', 'sud_kivu'):   # pack 04 : herbes olive au lieu de verts fluorescents
    HERBE = np.array({'mabila': [92, 108, 50], 'goma': [90, 98, 60], 'pinga': [84, 112, 54], 'sud_kivu': [100, 118, 62]}[ZONE])
    if ZONE == 'mabila': LAT = np.array([152, 92, 62]); RUE = np.array([164, 106, 74])   # latérite un peu moins vive
if ZONE == 'couchant':   # latérite ocre, herbe sèche dorée
    LAT = np.array([142, 100, 64]); BRUN = np.array([92, 66, 46]); HERBE = np.array([92, 96, 44]); ROCHE = np.array([112, 100, 86]); RUE = np.array([174, 132, 86])
def normale(i, j):
    i0, i1 = max(i - 1, 0), min(i + 1, N - 1); j0, j1 = max(j - 1, 0), min(j + 1, N - 1)
    dx = (H[j, i1] - H[j, i0]) / ((i1 - i0) * PAS); dz = (H[j1, i] - H[j0, i]) / ((j1 - j0) * PAS)
    n = np.array([-dx, 1.0, -dz]); return n / np.linalg.norm(n)
if PACKS: boites_finales(); preparer_sols(); vegetaliser()
if RUISSEAU2: decor_ruisseau()
COUL = np.zeros((N, N), np.uint32)
HERBE_P = np.zeros((N, N), np.float32)   # part d'herbe (touffes)
if PACKS: couleurs_integrees()
for j in range(N if not PACKS else 0):
    for i in range(N):
        s = SOLS[j, i]
        x, z = X0 + i * PAS, Z0 + j * PAS
        tot = max(float(s[:4].sum()), 1e-3)
        herbe = HERBE * (0.85 + 0.3 * bruit(x, z, 0.08, 7))
        c = (LAT * s[0] + BRUN * s[1] + herbe * s[2] + ROCHE * s[3]) / tot
        # cours et terrains du village : plaques d'herbe et de terre battue (sinon tout est orange)
        tache = bruit(x, z, 0.06, 21) * 0.7 + bruit(x, z, 0.17, 4) * 0.3
        g = min(1.0, max(0.0, (tache - 0.42) * 3.0)) * (1 - min(1.0, s[4] * 2.5))
        c = c * (1 - g) + herbe * g
        terre = min(1.0, max(0.0, (0.40 - tache) * 4.0)) * 0.6
        c = c * (1 - terre) + BRUN * terre
        bord = float(s[4])
        if 0.0 < bord < 1.0:   # bords de rue irréguliers : bruit fin sur le mélange
            bord = min(1.0, max(0.0, bord + (bruit(x, z, 0.35, 9) - 0.5) * 0.7))
        orniere = 0.9 + 0.1 * bruit(x, z, 0.5, 13)   # traces plus sombres sur la latérite
        c = c * (1 - bord) + RUE * orniere * bord
        HERBE_P[j, i] = (s[2] / tot * (1 - g) + g) * (1 - terre) * (1 - s[4])
        # v0.8 : plus de nuances sur la terre (hors herbe) : plaques de poussière claire et de terre plus sombre et humide
        nonherbe = 1.0 - min(1.0, HERBE_P[j, i] if False else (s[2] / tot * (1 - g) + g))
        if GOMA: nonherbe *= 0.25   # poussière rouge de latérite : presque rien sur la cendre du volcan
        pouss = bruit(x, z, 0.045, 31) * 0.7 + bruit(x, z, 0.21, 32) * 0.3
        if pouss > 0.58: c = c * (1 - (pouss - 0.58) * 1.6 * nonherbe) + np.array([200, 146, 104]) * (pouss - 0.58) * 1.6 * nonherbe
        hum = bruit(x, z, 0.08, 41)
        if hum < 0.32: c = c * (1 - (0.32 - hum) * 1.8 * nonherbe) + np.array([116, 56, 36]) * (0.32 - hum) * 1.8 * nonherbe
        if LAC and z > 20:   # v1.6 : rive du lac : bande de sable mouillé, vase sombre sous l'eau
            hy = float(H[j, i]); sb = max(0.0, 1 - abs(hy - (LAC_Y + 0.35)) / 0.95) * 0.85
            c = c * (1 - sb) + np.array([176, 154, 112]) * sb
            if hy < LAC_Y - 0.4: c = c * 0.45 + np.array([58, 62, 48]) * 0.55
            if sb > 0.3 or hy < LAC_Y: HERBE_P[j, i] = 0
        if ZONE.startswith('pack03'): c, HERBE_P[j, i] = couleur_sol03(i, j)
        c = c * (0.94 + 0.12 * rnd.random())
        COUL[j, i] = abgr(eclaire(tuple(int(v) for v in np.clip(c, 0, 255)), normale(i, j)))

if GOMA2: couleurs_goma2()
if GOMA: poser_rues_goma()
if PACKS: poser_les_sols_i()
elif SOLS03: poser_les_sols()   # route, chemins, flaques (decor_sols.py)

# touffes d'herbe (plans croisés découpés) dans les zones herbeuses, hors rues et emprises
rnd_h = random.Random(77); nb_touffes = 0
objets.lod = 1   # touffes : de près seulement
for j in range(N - 1):
    for i in range(N - 1):
        if HERBE_P[j, i] < 0.55 or rnd_h.random() > 0.75: continue
        if PACKS or ZONE.startswith(('pack02', 'pack03')): continue   # herbes posées par decor_vegetation.py
        x, z = X0 + (i + rnd_h.random()) * PAS, Z0 + (j + rnd_h.random()) * PAS
        if not libre(x, z, 0.3): continue
        y = sol(x, z); w = rnd_h.uniform(0.35, 0.55); h = rnd_h.uniform(0.35, 0.6); a0 = rnd_h.uniform(0, math.pi)
        lum = eclaire((190, 200, 170) if not RUINES else (214, 146, 84), np.array([0.0, 1.0, 0.0]))
        bas, haut = abgr(tuple(int(v * 0.62) for v in lum)), abgr(lum)
        for k in range(2):
            a = a0 + k * math.pi / 2; dx, dz = math.cos(a) * w, math.sin(a) * w
            objets.carte(((x - dx, y - 0.05, z - dz), (x + dx, y - 0.05, z + dz), (x + dx, y + h, z + dz), (x - dx, y + h, z - dz)),
                         (bas, bas, haut, haut), 'touffe')
        nb_touffes += 1
objets.lod = 0
print('touffes', nb_touffes)

TAILLE_M = 8 if not SOLS03 else 16   # cellules par morceau (8 x 4 m = 32 m ; pack 03 : 16 x 2 m)
nm = (N - 1) // TAILLE_M
morceaux = [[{'sv': [], 'si': [], 'ov': []} for _ in range(nm)] for _ in range(nm)]
for mj in range(nm):
    for mi in range(nm):
        M = morceaux[mj][mi]
        for j in range(TAILLE_M + 1):
            for i in range(TAILLE_M + 1):
                gi, gj = mi * TAILLE_M + i, mj * TAILLE_M + j
                M['sv'].append((int(COUL[gj, gi]), X0 + gi * PAS, float(H[gj, gi]), Z0 + gj * PAS))
        L = TAILLE_M + 1
        for j in range(TAILLE_M):
            for i in range(TAILLE_M):
                a = j * L + i; b = a + 1; c = a + L; d = c + 1
                # même diagonale que sol() : (00,10,01) et (11,01,10)
                M['si'] += [a, c, b, d, b, c]
        if SOLS03: M['si'], M['parts'] = index_sol03(mi, mj)   # sol de près et de loin, chacun trié terre puis herbe
# grands triangles découpés : la PSP écarte un triangle entier quand un de ses sommets sort trop de l'écran
# (garde-bande), ce qui arrive aux murs et carrosseries quand la caméra est tout près -> « maison transparente »
DECOUPE_M = float(os.environ.get('DECOUPE_M', '2.5'))
DECOUPE_MATS = {0} | {MAT_ID[n] for n in ('enduit', 'brique', 'bois', 'tole', 'tole_rouille', 'chaume', 'tuile') + (('ouvertures',) if GOMA else ('ouvertures', 'pise', 'bache') if VILLES and PACKS else ()) if n in MAT_ID} | ({MAT_ID[n] for n in MATS_DECOUPE2} if GOMA2 or VILLAGE2 else set())   # bâtiments, véhicules (pas feuillage ni ombres)
def _milieu(s1, s2):
    p1, c1, m1, uv1 = s1; p2, c2, m2, uv2 = s2
    c = 0
    for sh in (0, 8, 16, 24):
        c |= (((c1 >> sh) & 255) + ((c2 >> sh) & 255)) // 2 << sh
    return ((p1 + p2) / 2, c, m1, ((uv1[0] + uv2[0]) / 2, (uv1[1] + uv2[1]) / 2))
def decouper(tri, sortie, prof=0):
    a, b, c = tri
    l = [np.linalg.norm(a[0] - b[0]), np.linalg.norm(b[0] - c[0]), np.linalg.norm(c[0] - a[0])]
    k = int(np.argmax(l))
    # v1.0 : planches, linteaux, bandeaux (triangles minces, hauteur < 0,35 m) découpés seulement au-delà de 6 m
    mince = np.linalg.norm(np.cross(b[0] - a[0], c[0] - a[0])) / max(l[k], 1e-6) < 0.35
    haut_ = GOMA2 and min(a[0][1], b[0][1], c[0][1]) > 3.0 or VILLAGE2 and a[2] % LOD_BASE not in (MAT_ID['enduit'], MAT_ID['brique']) and min(q[0][1] - sol(q[0][0], q[0][2]) for q in (a, b, c)) > 3.0   # 27/12 : étages et toits, jamais au ras de l'œil : grands triangles
    if l[k] <= (40.0 if mince and haut_ else 6.0 if mince or haut_ else DECOUPE_M) or prof > 8 or a[2] % LOD_BASE not in DECOUPE_MATS:
        sortie += [a, b, c]; return
    if k == 1: a, b, c = b, c, a
    elif k == 2: a, b, c = c, a, b
    m = _milieu(a, b)             # coupe le plus long côté (a,b) : garde le sens des faces
    decouper((a, m, c), sortie, prof + 1); decouper((m, b, c), sortie, prof + 1)
if ZONE_REELLE == 'prairie': prairie_seule()   # decor_prairie.py : le sol, l'herbe et le ciel viennent du rendu de la prairie (src/pr_*.c)
avant = len(objets.t) // 3
_t = []
for k in range(0, len(objets.t), 3):
    tri = objets.t[k:k + 3]; dec = []
    decouper(tri, dec)
    if len(dec) > 3 and tri[0][2] < LOD_BASE:
        # grand triangle : version découpée de près (LOD 1), d'un seul tenant de loin (LOD 2, moins de triangles)
        _t += [(p, c, m + LOD_BASE, uv) for p, c, m, uv in dec]
        _t += [(p, c, m + 2 * LOD_BASE, uv) for p, c, m, uv in tri]
    else:
        _t += dec
objets.t = _t
# occlusion ambiante cuite (v0.7) : bas des murs, des véhicules et des troncs plus sombres
AO_MATS = DECOUPE_MATS | {MAT_ID['ecorce']}
for k, (p, c, mid, uv) in enumerate(objets.t):
    if mid % LOD_BASE not in AO_MATS or (GOMA2 or VILLAGE2) and mid % LOD_BASE == MAT_ID['divers']: continue
    h = p[1] - sol(p[0], p[2])
    t = min(1.0, max(0.0, h / 2.0)); f = 0.6 + 0.4 * t * t * (3 - 2 * t)
    if f >= 0.999: continue
    r_, g_, b_ = c & 255, (c >> 8) & 255, (c >> 16) & 255
    # poussière de latérite projetée sur le bas des murs et des carrosseries (v0.8)
    pz = min(1.0, max(0.0, 1.0 - h / 0.8)) * (0.16 if GOMA2 else 0.22 if VILLAGE2 else 0.4)
    if mid % LOD_BASE != MAT_ID['ecorce'] and pz > 0:
        r_, g_, b_ = r_ * (1 - pz) + POUSSIERE[0] * pz, g_ * (1 - pz) + POUSSIERE[1] * pz, b_ * (1 - pz) + POUSSIERE[2] * pz
    # un peu de teinte chaude (lumière renvoyée par la latérite) dans l'ombre
    objets.t[k] = (p, (c & 0xff000000) | (min(255, int(b_ * f * 0.97)) << 16) | (min(255, int(g_ * f)) << 8) | min(255, int(r_ * (f + (1 - f) * 0.25))), mid, uv)
print('objets : %d triangles -> %d après découpe à %.1f m' % (avant, len(objets.t) // 3, DECOUPE_M))
if GOMA2: ombres_goma2()
if VILLAGE2: ombres_village()
if LUM04:
    exec(open(os.path.join(RACINE, 'outils', 'lumiere04.py')).read()); cuire_objets(objets.t)
# objets rangés par morceau (centre du triangle), puis par matériau (une texture par appel de dessin)
tv = objets.t
for k in range(0, len(tv), 3):
    tri = tv[k:k + 3]
    cx = (tri[0][0][0] + tri[1][0][0] + tri[2][0][0]) / 3; cz = (tri[0][0][2] + tri[1][0][2] + tri[2][0][2]) / 3
    mi = min(max(int((cx - X0) / (TAILLE_M * PAS)), 0), nm - 1); mj = min(max(int((cz - Z0) / (TAILLE_M * PAS)), 0), nm - 1)
    grp = morceaux[mj][mi].setdefault('groupes', {})
    for p, c, mid, uv in tri:
        grp.setdefault(mid, []).append((uv[0], uv[1], c, float(p[0]), float(p[1]), float(p[2])))

def texture_psp_alpha(nom, chemin, mode, taille):
    """texture à transparence : index 0 = transparent ; 'ombre' = noir, alpha dans la palette (16 niveaux)"""
    from PIL import Image
    im = Image.open(chemin).convert('RGBA').resize((taille, taille), Image.LANCZOS)
    if mode == 'ombre':
        clut = [((i * 17) << 24) for i in range(16)] + [0] * 240
        niveaux = []; t = taille
        while t >= 16 and len(niveaux) < 4:   # la PSP veut des lignes d'au moins 16 octets
            a = np.asarray(im.resize((t, t), Image.BOX))[..., 3].astype(np.int32)
            niveaux.append(((a + 8) // 17).clip(0, 15).astype(np.uint8)); t //= 2
        return taille, niveaux, clut
    rgb = im.convert('RGB')
    pal = rgb.quantize(255, method=Image.Quantize.MEDIANCUT)
    p = (pal.getpalette()[:765] + [0] * 765)[:765]
    clut = [0] + [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(255)]
    niveaux = []; t = taille
    while t >= 16 and len(niveaux) < 4:   # la PSP veut des lignes d'au moins 16 octets
        lv = im.resize((t, t), Image.BOX) if t != taille else im
        idx = np.asarray(lv.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE), np.uint8).astype(np.int32) + 1
        a = np.asarray(lv)[..., 3]
        niveaux.append(np.where(a >= 128, idx, 0).astype(np.uint8)); t //= 2
    im.resize((taille * 2, taille * 2), Image.NEAREST).save(os.path.join(RACINE, 'monde', 'tex_' + nom + '.png'))
    return taille, niveaux, clut

def texture_psp(nom, chemin, mode, taille):
    from PIL import Image, ImageEnhance
    if mode == 'soleil': return texture_soleil(nom)
    if mode == 'ombres': return texture_ombres(nom)
    if mode == 'eau': mode = 'planche'
    if mode in ('alpha', 'ombre'):
        return texture_psp_alpha(nom, chemin, mode, taille)
    if mode == 'brique_a':
        return texture_brique(chemin)
    if mode in ('planche', 'teinte', 'couleur_p'):
        return texture_planche(chemin)
    if mode == 'vent':
        return texture_vent(chemin)
    if mode == 'sol':
        return texture_sol(chemin)
    im = Image.open(chemin).convert('RGB').resize((taille, taille), Image.LANCZOS)
    if mode == 'detail':
        a = np.asarray(im.convert('L')).astype(np.float32)
        a = (a - a.mean()) * (2.3 if nom == 'sol' else 1.35) + a.mean()
        a = np.clip(a / a.mean() * 0.82 * 255, 0, 255).astype(np.uint8)
        im = Image.fromarray(np.stack([a, a, a], -1))
    else:
        im = ImageEnhance.Color(im).enhance(1.15)
    pal = im.quantize(256, method=Image.Quantize.MEDIANCUT)
    niveaux = []
    t = taille
    while t >= 16 and len(niveaux) < 4:   # la PSP veut des lignes d'au moins 16 octets
        lv = im.resize((t, t), Image.BOX) if t != taille else im
        niveaux.append(np.asarray(lv.quantize(palette=pal, dither=Image.Dither.NONE), np.uint8))
        t //= 2
    p = (pal.getpalette()[:768] + [0] * 768)[:768]
    clut = [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(256)]
    im.resize((taille * 2, taille * 2), Image.NEAREST).save(os.path.join(RACINE, 'monde', 'tex_' + nom + '.png'))
    return taille, niveaux, clut

# horizon : collines et volcans du Nord-Kivu au loin (sans brouillard, couleur de brume déjà appliquée)
horizon = []
BRUME = np.array({'couchant': [150, 124, 100], 'mabila': [104, 96, 92], 'camps': [176, 164, 142], 'goma': [140, 142, 150], 'pinga': [150, 170, 160], 'sud_kivu': [170, 186, 196]}[ZONE]) if ZONE in ('couchant', 'mabila', 'camps', 'goma', 'pinga', 'sud_kivu') else np.array([150, 158, 166]) if CIEL_COUVERT else np.array([150, 170, 185])   # Mabila : brume de fumée brune (égale à brume_v de main.c)   # doit rester égal à BRUME de src/main.c (brouillard)
if CIEL_COUVERT and not CLIMAT04:   # dôme de ciel : nuages de pluie (bruit de valeur, couleurs de sommets), fumées de combat sur l'horizon
    RD = 430.0; ELEV = [0, 3, 6, 10, 14, 19, 24, 30, 36, 43, 50, 58, 66, 76, 90]; NAZ = 120
    FUMEES = [tuple(f_) for f_ in plan['fumees_ciel']] if plan.get('fumees_ciel') else [(0.9, 0.10, 0.55), (2.35, 0.07, 0.45), (4.1, 0.12, 0.60), (5.3, 0.06, 0.40)]   # azimut, demi-largeur (rad), noirceur
    def couleur_ciel(az, el):
        t = el / 90.0
        px, pz = math.cos(az) * (1 - t), math.sin(az) * (1 - t)
        nuage = 0.6 * bruit(px * 7 + 40, pz * 7 + 40, 1.0, 21) + 0.4 * bruit(px * 15 + 7, pz * 15 + 7, 1.0, 22)   # 0 = trouée claire, 1 = gros nuage sombre
        nuage = min(1.0, max(0.0, (nuage - 0.25) * 1.8))                                                      # plus de contraste : nuages bien séparés
        haut = np.array([62.0, 70.0, 84.0]); clair = np.array([178.0, 182.0, 190.0]); sombre = np.array([58.0, 62.0, 72.0])
        if ZONE in ('camps', 'goma', 'pinga', 'sud_kivu'): clair = np.minimum(BRUME + 34.0, 255.0); sombre = BRUME * 0.5; haut = BRUME * 0.42   # ciel teinté de la brume de la zone
        if ZONE == 'mabila': haut = np.array([38.0, 38.0, 44.0]); clair = np.array([122.0, 108.0, 98.0]); sombre = np.array([40.0, 38.0, 40.0])   # ciel de village en feu : sombre, fumée brune
        base = clair * (1 - nuage) + sombre * nuage                      # nuages
        k = min(1.0, t / 0.6); base = base * (1 - 0.55 * k) + haut * 0.55 * k * (0.7 + 0.3 * nuage)   # plus sombre vers le zénith
        h = max(0.0, 1.0 - el / 26.0)                                      # voile de brume près de l'horizon
        base = base * (1 - h) + BRUME * h
        for a0, lg, nr in FUMEES:                                          # colonnes de fumée noires qui montent de l'horizon
            d = abs((az - a0 + math.pi) % (2 * math.pi) - math.pi)
            if d < lg * (1 + el / 30.0) and el < 40:
                base = base * (1 - nr * (1 - d / (lg * (1 + el / 30.0))) * (1 - el / 40.0) * 0.9)
        return abgr(tuple(int(max(0, min(255, v))) for v in base))
    dome = []
    for r_ in range(len(ELEV) - 1):
        for k in range(NAZ):
            a0, a1 = 2 * math.pi * k / NAZ, 2 * math.pi * (k + 1) / NAZ
            def P(az, el):
                e = math.radians(el); return (couleur_ciel(az, el), math.cos(az) * RD * math.cos(e), RD * math.sin(e), math.sin(az) * RD * math.cos(e))
            A0, B0, A1, B1 = P(a0, ELEV[r_]), P(a1, ELEV[r_]), P(a0, ELEV[r_ + 1]), P(a1, ELEV[r_ + 1])
            dome += [A0, A1, B1, A0, B1, B0]
    horizon += dome
R = 420.0; nseg = 48
crete = []
for k in range(nseg + 1):
    a = 2 * math.pi * k / nseg
    hh = 25 + 30 * bruit(k * 7.0, 3.0, 0.11, 11) + 18 * bruit(k * 13.0, 9.0, 0.21, 5)
    # deux volcans (Nyiragongo / Mikeno, au sud-ouest et à l'ouest de Rutshuru)
    for va, vh in (((3.6, 95), (3.1, 70)) if plan.get('volcans', True) else ()):
        da = abs((a - va + math.pi) % (2 * math.pi) - math.pi)
        hh += max(0.0, vh * (1 - da / 0.16))
    crete.append((math.cos(a) * R, hh, math.sin(a) * R))
if CLIMAT04:   # raccord des collines : la crête finissait par une marche à l'azimut 0, cachée jusque-là par la brume
    for k in range(nseg - 7, nseg + 1): t_ = (k - nseg + 8) / 8; t_ = t_ * t_ * (3 - 2 * t_); crete[k] = (crete[k][0], crete[k][1] * (1 - t_) + crete[0][1] * t_, crete[k][2])
for k in range(nseg):
    a, b = crete[k], crete[k + 1]
    haut_c = abgr(tuple(int(v) for v in BRUME * 0.78 + np.array([30, 40, 30]) * 0.22))
    bas_c = abgr(tuple(int(v) for v in BRUME * 0.92))
    A0 = (bas_c, a[0], -20.0, a[2]); B0 = (bas_c, b[0], -20.0, b[2]); A1 = (haut_c, a[0], a[1], a[2]); B1 = (haut_c, b[0], b[1], b[2])
    horizon += [A0, A1, B1, A0, B1, B0]

if ZONE == 'couchant':
    horizon = ciel_couchant()

def boost(c):
    r, g, b2 = c & 255, (c >> 8) & 255, (c >> 16) & 255
    return 0xff000000 | (min(255, int(b2 * 1.22)) << 16) | (min(255, int(g * 1.22)) << 8) | min(255, int(r * 1.22))

if ZONE_REELLE == 'prairie': horizon = []
if ZONE != 'kivunda' or FEUX:
    with open(os.path.join(RACINE, 'data', '%s_feux.bin' % NOM_SORTIE), 'wb') as ff:
        ff.write(struct.pack('<4sI', b'FEU1', len(FEUX)))
        for (fx, fy, fz, fr, fh) in FEUX: ff.write(struct.pack('<5f', fx, fy, fz, fr, fh))
    print('feux animés :', len(FEUX))
for (_x, _z) in boites_ouvertes:   # le bloc plein (nef, clocher) a servi à écarter les décors de l'église ; les murs prennent sa place
    _k = [i for i, b in enumerate(boites) if math.hypot(b[0] - _x, b[1] - _z) < 0.01 or (math.hypot(b[0] - _x, b[1] - _z) < 17 and abs(b[2] - 2.3) < 1e-6 and abs(b[3] - 2.3) < 1e-6)]
    assert len(_k) == 2, _k
    for i in _k: boites[i] = boites_eglise.pop(0)
boites.extend(boites_eglise)
with open(SORTIE, 'wb') as f:
    v4 = SOLS03
    f.write((b'MKW4' if v4 else b'MKW3') + struct.pack('<I3fI', nm * nm, X0, Z0, PAS, N))
    if v4: f.write(struct.pack('<2I', TAILLE_M, MAT_ID['feuillage']))   # MKW4 : cellules par morceau, matériau du grain d'herbe
    f.write(H.astype('<f4').tobytes())
    if v4: f.write(CELL_HERBE.astype('u1').tobytes())                    # 1 = cellule d'herbe
    f.write(struct.pack('<I', len(MATERIAUX)))
    for nom, chemin, mode, taille, _ in MATERIAUX:
        t, niveaux, clut = texture_psp(nom, chemin, mode, taille)
        if ZONE_REELLE == 'prairie' and MAT_ID[nom] not in PRAIRIE_MATS: niveaux = [np.zeros((16, 16), np.uint8)]   # texture sans usage ici : la mémoire va à l'herbe
        drapeau = {'alpha': 1, 'ombre': 2, 'vent': 3, 'sol': 4, 'soleil': 4, 'ombres': 5, 'eau': 6}.get(mode, 0)   # 1 = découpée (test alpha), 2 = mélangée (ombre)
        if GOMA2 and (mode == 'soleil' or nom in ('herbe', 'marquages', 'trottoir')): drapeau |= 256   # rien au-delà de 100 m
        if VILLAGE2 and nom in ('taches', 'chemins', 'plantes', 'divers', 'menuiserie'): drapeau |= 256
        f.write(struct.pack('<4H', niveaux[0].shape[1], niveaux[0].shape[0], len(niveaux), drapeau) + struct.pack('<256I', *clut))
        for lv in niveaux: f.write(lv.tobytes())
    tot_tri = 0
    for mj in range(nm):
        for mi in range(nm):
            M = morceaux[mj][mi]
            grp = M.get('groupes', {})
            allp = np.array([v[1:] for v in M['sv']] + [v[3:] for g in grp.values() for v in g], np.float32)
            c = (allp.min(0) + allp.max(0)) / 2; r = float(np.linalg.norm(allp - c, axis=1).max())
            if PACKS or GOMA: r *= 1.0001
            f.write(struct.pack('<4f2HI', c[0], c[1], c[2], r, len(M['sv']), len(M['si']), len(grp) if not (PACKS or GOMA) else nb_groupes(grp)))
            if v4: f.write(struct.pack('<4H', *M['parts']))
            for v in M['sv']: f.write(struct.pack('<2fI3f', v[1] / 2.5, v[3] / 2.5, boost(v[0]), v[1], v[2], v[3]))
            f.write(np.array(M['si'], '<u2').tobytes())
            if len(M['si']) % 2: f.write(b'\0\0')
            if PACKS or GOMA: grp = groupes_compacts(f, grp, c, r) if len(grp) else grp
            for mid in sorted(grp):
                f.write(struct.pack('<2I', (mid % LOD_BASE) | ((mid // LOD_BASE) << 16), len(grp[mid])))
                for v in grp[mid]:
                    if not (0 <= v[2] <= 0xffffffff): print('COULEUR', mid, v); raise SystemExit
                    f.write(struct.pack('<2fI3f', *v))
                tot_tri += len(grp[mid]) // 3
            tot_tri += len(M['si']) // 3 if not v4 else sum(M['parts'][:2]) // 3
    f.write(struct.pack('<I', len(horizon)))
    for v in horizon: f.write(struct.pack('<I3f', *v))
    f.write(struct.pack('<I', len(boites)))
    for b in boites: f.write(struct.pack('<7f', *b))
    f.write(struct.pack('<I', len(cercles)))
    for c in cercles: f.write(struct.pack('<3f', *c))
    f.write(struct.pack('<I', len(points)))
    for p in points: f.write(struct.pack('<I3f', int(p[0]), p[1], p[2], math.radians(p[3])))
if os.environ.get('MAKILA_AUDIT'):   # audit de carte : collisions et points en JSON (outils/audit_carte.py)
    json.dump({'boites': [list(map(float, b)) for b in boites], 'cercles': [list(map(float, c)) for c in cercles], 'points': [list(map(float, p)) for p in points], 'demi': DEMI, 'rues_x': [[list(map(float, q)) for q in r[0]] + [r[1]] for r in rues_x] if 'rues_x' in globals() else []}, open(os.environ['MAKILA_AUDIT'], 'w'))
print('triangles', tot_tri, 'dont objets', len(objets.t) // 3, 'textures', len(MATERIAUX), 'taille', os.path.getsize(SORTIE) // 1024, 'Ko')
