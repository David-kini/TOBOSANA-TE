"""MAKILA PSP - missions « Kivunda 2012 » : CAMION MILITAIRE des FARDC (6x6 à capot long, type Ural vieilli), dans Blender.
Vert olive poussiéreux, plateau OUVERT à ridelles, bâche roulée sur la ridelle avant (pas d'arceaux), aucun marquage.
Reprend les principes de vehicule_v10.py (camion_makila_v10 : cabine, phares cerclés, roues, rétroviseurs), mais
le camion v10 est un fourgon à cabine avancée : ici capot long et plateau où voyagent le joueur et des enfants.
Objet rigide (armature à 1 os « Racine », action « Repos » d'1 image), voir rigide_psp.py.
CONTRAT : plancher du plateau à 1,30 m ; plateau de z = -3,30 à z = -0,30 (arrière vers -Z, dépasse un peu
la zone -3,2 / -0,4 demandée) ; longueur ~7 m ; origine au sol au centre ; avant vers +Z.
Vitres = plaques sombres posées sur une cabine pleine (aucun trou) ; tous les volumes sont fermés et orientés.
Usage : python camion_fardc.py -- sortie.glb
Conversion : glb_vers_psp.py camion_fardc.glb data/camion_fardc.mkm --clips Repos --tex-psp 128"""
import bpy, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigide_psp as R

a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]
ATLAS = R.atlas(olive=(92, 100, 64), poussiere=(156, 136, 104), graine=11)
g = R.Geo()
Z_PLANCHER = 1.30
X_AR, X_AV_PLATEAU = -3.30, -0.30          # plateau (repère de modélisation : avant = +X ; devient -Z/+Z à l'export)
W_PL = 1.25                                # demi-largeur du plateau

# --- châssis : longerons, traverses, pare-chocs
for s in (-1, 1):
    g.boite((0.0, s * 0.45, 0.86), 3.35, 0.07, 0.11, 'noir')
g.boite((3.45, 0, 0.86), 0.07, 1.20, 0.10, 'peinture')                       # pare-chocs avant
for s in (-1, 1): g.boite((3.50, s * 0.75, 0.86), 0.05, 0.06, 0.06, 'rouille')   # crochets
g.boite((-3.33, 0, 0.92), 0.06, 0.90, 0.07, 'noir')                          # traverse arrière
g.boite((-3.40, 0, 0.86), 0.06, 0.10, 0.06, 'acier')                         # crochet d'attelage
# --- plateau : plancher en bois, ridelles à 3 planches, ridelle avant haute, hayon
XC, DX = (X_AR + X_AV_PLATEAU) / 2, (X_AV_PLATEAU - X_AR) / 2
g.boite((XC, 0, Z_PLANCHER - 0.05), DX, W_PL, 0.05, 'bois')
g.boite((XC, 0, Z_PLANCHER - 0.16), DX - 0.05, W_PL - 0.05, 0.06, 'olive_sombre')   # cadre sous le plancher
for k in range(6):
    g.boite((X_AR + 0.25 + k * 0.5, 0, Z_PLANCHER - 0.25), 0.04, W_PL - 0.08, 0.05, 'noir')   # traverses
H_R = 0.62
for s in (-1, 1):
    g.boite((XC, s * (W_PL - 0.03), Z_PLANCHER + H_R / 2), DX, 0.03, H_R / 2, 'peinture')
    for z in (0.20, 0.41):   # joints entre planches
        g.boite((XC, s * (W_PL + 0.002), Z_PLANCHER + z), DX - 0.02, 0.006, 0.012, 'olive_sombre')
    for x in (X_AR + 0.05, XC, X_AV_PLATEAU - 0.05):   # poteaux
        g.boite((x, s * (W_PL + 0.01), Z_PLANCHER + H_R / 2), 0.04, 0.02, H_R / 2 + 0.01, 'olive_sombre')
    for x in (X_AR + 0.7, XC + 0.6):   # charnières / verrous
        g.boite((x, s * (W_PL + 0.012), Z_PLANCHER + H_R - 0.08), 0.05, 0.01, 0.03, 'acier')
g.boite((X_AR + 0.03, 0, Z_PLANCHER + H_R / 2), 0.03, W_PL, H_R / 2, 'peinture')     # hayon
for z in (0.20, 0.41): g.boite((X_AR - 0.002, 0, Z_PLANCHER + z), 0.006, W_PL - 0.02, 0.012, 'olive_sombre')
g.boite((X_AV_PLATEAU - 0.03, 0, Z_PLANCHER + 0.50), 0.03, W_PL, 0.50, 'peinture')   # ridelle avant (plus haute)
g.boite((X_AV_PLATEAU - 0.07, 0, Z_PLANCHER + 1.02), 0.02, W_PL, 0.02, 'olive_sombre')
# bâche roulée et sanglée posée sur la ridelle avant (le plateau reste libre pour les passagers)
XB, ZB = X_AV_PLATEAU - 0.05, Z_PLANCHER + 1.04 + 0.15
g.cylindre((XB, 0, ZB), (0, 1, 0), 0.15, 2.36, 10, 'toile', zone_bouts='toile')
for y in (-0.8, 0.0, 0.8):
    g.cylindre((XB, y, ZB), (0, 1, 0), 0.158, 0.05, 10, 'noir', bouts=False)
# garde-boue arrière (au-dessus du tandem) + feux arrière
for s in (-1, 1):
    g.boite((-1.85, s * 1.02, 1.16), 1.05, 0.22, 0.015, 'noir')
    g.boite((-3.36, s * 1.05, 0.95), 0.03, 0.10, 0.05, 'feu')
    g.boite((-3.36, s * 0.88, 0.95), 0.03, 0.05, 0.05, 'clignotant' if False else 'jaune')
# --- cabine (pleine, vitres en relief)
CAB = [(-0.15, 1.10), (1.45, 1.10), (1.45, 1.80), (1.28, 2.50), (-0.08, 2.56), (-0.15, 2.48)]
g.prisme(CAB, -1.15, 1.15, 'peinture')
ang = math.atan2(2.50 - 1.80, 1.45 - 1.28)        # pare-brise incliné
pb = Matrix.Rotation(-(math.pi / 2 - ang), 3, 'Y')
for s in (-1, 1):   # pare-brise en deux parties
    g.boite((1.37 + 0.012, s * 0.52, 2.15), 0.012, 0.46, 0.31, 'verre', pb)
g.boite((1.38, 0, 2.15), 0.03, 0.04, 0.34, 'peinture', pb)          # montant central
for s in (-1, 1):
    g.boite((0.75, s * 1.157, 2.10), 0.50, 0.008, 0.30, 'verre')    # vitres de portière
    g.boite((0.75, s * 1.156, 1.55), 0.55, 0.006, 0.36, 'olive_sombre')   # contour de portière
    g.boite((0.75, s * 1.16, 1.55), 0.52, 0.006, 0.34, 'peinture')
    g.boite((0.45, s * 1.175, 1.78), 0.07, 0.012, 0.015, 'acier')    # poignée
    g.boite((0.55, s * 1.25, 0.80), 0.30, 0.10, 0.02, 'noir')        # marchepied
    g.boite((1.45, s * 1.32, 2.15), 0.02, 0.10, 0.12, 'noir')        # rétroviseur
    g.boite((1.45, s * 1.22, 2.05), 0.015, 0.08, 0.01, 'noir')
g.boite((-0.158, 0, 2.15), 0.008, 0.45, 0.17, 'verre')              # lunette arrière
g.boite((0.65, 0, 2.565), 0.35, 0.40, 0.012, 'olive_sombre')        # trappe de toit
# --- capot long + ailes avant + calandre
g.prisme([(1.45, 1.12), (3.32, 1.12), (3.42, 1.38), (3.36, 1.86), (1.45, 1.98)], -0.64, 0.64, 'peinture')
for k in range(6):   # lames de calandre
    g.boite((3.43, 0, 1.44 + k * 0.07), 0.012, 0.52, 0.012, 'noir', Matrix.Rotation(math.radians(-7), 3, 'Y'))
for k in range(4):   # ouïes de capot
    g.boite((2.0 + k * 0.28, 0.645, 1.70), 0.08, 0.006, 0.08, 'noir'); g.boite((2.0 + k * 0.28, -0.645, 1.70), 0.08, 0.006, 0.08, 'noir')
for s in (-1, 1):
    # aile : dessus plat + retombée avant inclinée + flanc
    g.prisme([(1.50, 1.10), (1.50, 1.42), (2.95, 1.42), (3.32, 1.18), (3.32, 1.10)], s * 0.64, s * 1.27, 'peinture')
    # phare rond cerclé + clignotant
    g.cylindre((3.33, s * 0.95, 1.30), (1, 0, 0), 0.12, 0.10, 10, 'olive_sombre')
    g.disque((3.385, s * 0.95, 1.30), (1, 0, 0), 0.095, 10, 'phare')
    g.boite((3.30, s * 1.18, 1.32), 0.03, 0.05, 0.035, 'jaune')
    # filtre à air / réservoir / batterie sous la cabine
g.cylindre((0.55, -1.02, 0.86), (1, 0, 0), 0.22, 0.85, 10, 'olive_sombre')   # réservoir (droite)
g.boite((0.55, 0.95, 0.86), 0.35, 0.20, 0.18, 'noir')                       # coffre à batteries (gauche)
g.cylindre((-0.25, 0.95, 1.90), (0, 0, 1), 0.06, 1.40, 6, 'rouille')         # échappement vertical derrière la cabine
g.cylindre((-0.25, -0.95, 1.70), (0, 0, 1), 0.16, 0.70, 8, 'olive_sombre')   # filtre à air
# roue de secours debout entre cabine et plateau
g.cylindre((-0.24, 0.30, 1.75), (1, 0, 0), 0.50, 0.12, 12, 'caoutchouc', zone_bouts='caoutchouc')
g.disque((-0.17, 0.30, 1.75), (1, 0, 0), 0.30, 10, 'peinture')
# --- roues : 6 roues simples tout-terrain (r 0,55), essieu avant + tandem arrière
RR = 0.55
for x in (2.55, -1.30, -2.50):
    for s in (-1, 1):
        yc = s * 1.00
        g.cylindre((x, yc, RR), (0, 1, 0), RR, 0.40, 14, 'caoutchouc')
        for k in range(14):   # crampons (barrettes sur la bande de roulement, une sur deux)
            if k % 2: continue
            t = 2 * math.pi * (k + 0.5) / 14
            g.boite((x + math.cos(t) * (RR + 0.012), yc, RR + math.sin(t) * (RR + 0.012)), 0.035, 0.18, 0.014, 'caoutchouc', Matrix.Rotation(-t + math.pi / 2, 3, 'Y'))
        g.disque((x, yc + s * 0.205, RR), (0, s, 0), 0.32, 10, 'peinture')
        g.cylindre((x, yc + s * 0.225, RR), (0, s, 0), 0.10, 0.06, 6, 'olive_sombre')
# ailes du tandem : bavettes
for s in (-1, 1):
    g.boite((-3.08, s * 1.02, 0.80), 0.015, 0.20, 0.32, 'caoutchouc')

R.uv_auto(g, h_ref=2.6)
print('triangles', R.compter(g))
bpy.ops.wm.read_factory_settings(use_empty=True)
ob = R.objet_maillage('camion_fardc', g, ATLAS)
ao = R.armature()
R.lier(ob, ao, {'Racine': range(len(ob.data.vertices))})
R.action_repos(ao)
R.exporter(OUT)
