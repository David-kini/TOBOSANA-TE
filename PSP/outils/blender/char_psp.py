"""MAKILA PSP - missions « Kivunda 2012 » : CHAR DE COMBAT générique (silhouette type T-55 vieilli), modélisé dans Blender.
Aucun marquage, aucun insigne : vert olive délavé, poussière sur le bas, chenilles d'acier poussiéreuses.
Deux objets rigides (armature à 1 os « Racine », action « Repos » d'1 image), exportés en glb :
  char.glb           CAISSE : caisse, chenilles, 5 galets + barbotin + roue folle par côté, garde-boue et coffres,
                     fûts de carburant arrière, rondin. Origine au sol, SOUS l'axe de rotation de la tourelle.
                     Longueur 6,6 m (avant +2,5, arrière -4,13 avec les fûts), largeur 3,3 m, toit de caisse 1,58 m.
  char_tourelle.glb  TOURELLE + CANON : origine = pivot de la tourelle ; le jeu la dessine à (0 ; 1,75 ; 0) dans le repère
                     de la caisse. Canon le long de +Z, bouche à (0 ; 0,25 ; 5,0).
Repère glTF : Y en haut, avant vers +Z (modélisé ici avant = +X, puis tourné à l'export, voir rigide_psp.py).
Usage : python char_psp.py -- dossier_sortie   (écrit char.glb et char_tourelle.glb)
Conversion : glb_vers_psp.py char.glb data/char.mkm --clips Repos --tex-psp 128 (idem tourelle)"""
import bpy, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigide_psp as R

a = sys.argv[sys.argv.index('--') + 1:]
DOS = a[0]
H_PIVOT = 1.75          # hauteur du pivot de la tourelle au-dessus du sol (contrat moteur)
ATLAS = R.atlas(olive=(108, 110, 76), poussiere=(156, 136, 104), graine=5)


def caisse():
    g = R.Geo()
    # --- caisse : partie basse entre les chenilles, partie haute (toit) plus large, glacis incliné à l'avant
    g.prisme([(1.90, 0.40), (2.40, 0.98), (2.35, 1.05), (-3.72, 1.05), (-3.72, 0.62), (-3.45, 0.40)], -1.06, 1.06, 'peinture')
    g.prisme([(2.30, 1.05), (1.30, 1.58), (-3.62, 1.58), (-3.72, 1.48), (-3.72, 1.05)], -1.30, 1.30, 'peinture')
    # brise-lames en V sur le glacis
    ang = math.atan2(1.58 - 1.05, 2.30 - 1.30)
    for s in (-1, 1):
        g.boite((1.92, s * 0.42, 1.27), 0.025, 0.45, 0.05, 'peinture', Matrix.Rotation(s * math.radians(-20), 3, 'Z'))
    # garde-boue (étagères au-dessus des chenilles) + bavettes avant inclinées
    for s in (-1, 1):
        g.boite((-0.70, s * 1.36, 1.045), 3.05, 0.30, 0.022, 'peinture')
        g.boite((2.40, s * 1.36, 0.97), 0.12, 0.30, 0.018, 'peinture', Matrix.Rotation(math.radians(28), 3, 'Y'))
        g.boite((-3.80, s * 1.36, 0.95), 0.03, 0.30, 0.10, 'caoutchouc')
    # couronne de tourelle (anneau sur le toit, sous la tourelle)
    g.cylindre((0, 0, 1.63), (0, 0, 1), 1.14, 0.10, 16, 'peinture', lisse=True)
    # trappe du pilote (avant gauche) + épiscopes
    g.cylindre((1.18, 0.62, 1.60), (0, 0, 1), 0.26, 0.05, 10, 'peinture')
    for dy in (-0.09, 0.09):
        g.boite((1.42, 0.62 + dy, 1.58), 0.05, 0.06, 0.035, 'noir', Matrix.Rotation(-ang, 3, 'Y'))
    # phares sur le glacis (gauche : phare + phare infrarouge, droite : phare)
    for (y, z) in ((0.98, 1.16), (0.80, 1.20), (-0.98, 1.16)):
        g.cylindre((2.12, y, z + 0.08), (1, 0, 0), 0.075, 0.12, 8, 'olive_sombre')
        g.disque((2.185, y, z + 0.08), (1, 0, 0), 0.060, 8, 'phare' if y != 0.80 else 'noir')
    # crochets de remorquage avant / arrière
    for s in (-1, 1):
        g.boite((2.36, s * 0.70, 0.80), 0.08, 0.05, 0.08, 'olive_sombre')
        g.boite((-3.76, s * 0.70, 0.72), 0.06, 0.05, 0.08, 'olive_sombre')
    # plage moteur : grilles (lames sombres) et capot de ventilateur
    for k in range(5):
        g.boite((-2.45 - k * 0.22, 0.0, 1.585), 0.06, 0.70, 0.012, 'noir')
    g.cylindre((-1.75, -0.60, 1.60), (0, 0, 1), 0.30, 0.05, 10, 'peinture')
    # coffres et réservoirs sur les garde-boue (droite = -Y : réservoirs ; gauche : coffres + échappement)
    for x in (1.35, 0.25, -0.85):
        g.boite((x, -1.42, 1.22), 0.46, 0.18, 0.15, 'peinture')
        g.boite((x, -1.42, 1.375), 0.40, 0.14, 0.012, 'olive_sombre')          # cerclage
    g.boite((-2.05, -1.42, 1.20), 0.45, 0.17, 0.13, 'peinture')
    for x in (1.10, -0.40):
        g.boite((x, 1.44, 1.19), 0.55, 0.16, 0.12, 'peinture')
    g.boite((-2.95, 1.44, 1.13), 0.30, 0.17, 0.07, 'rouille')                    # sortie d'échappement
    g.boite((-2.95, 1.62, 1.13), 0.22, 0.03, 0.05, 'noir')
    # fûts de carburant à l'arrière (2 x 200 L) sur supports + rondin de désembourbage
    for s in (-1, 1):
        g.cylindre((-3.88, s * 0.48, 1.20), (0, 1, 0), 0.25, 0.80, 12, 'peinture', zone_bouts='olive_sombre')
        g.cylindre((-3.88, s * 0.48, 1.20), (0, 1, 0), 0.262, 0.05, 12, 'olive_sombre', bouts=False)
        g.boite((-3.80, s * 0.48, 0.97), 0.10, 0.04, 0.04, 'olive_sombre')
    g.cylindre((-3.50, 0, 1.71), (0, 1, 0), 0.12, 2.50, 8, 'bois', zone_bouts='sable')
    for s in (-1, 1):
        g.boite((-3.50, s * 0.95, 1.66), 0.13, 0.03, 0.08, 'noir')
    # --- train de roulement (de chaque côté)
    XG = (1.60, 0.58, -0.44, -1.48, -2.52)     # galets porteurs (sans rouleaux de retour : la chenille repose dessus)
    RG = 0.40; ZG = 0.48
    for s in (-1, 1):
        y0, y1 = (1.06, 1.64) if s > 0 else (-1.64, -1.06)
        ye = s * 1.60                           # face extérieure des galets
        for x in XG:
            g.cylindre((x, s * 1.33, ZG), (0, 1, 0), RG, 0.54, 12, 'caoutchouc')   # bouts fermés (le bout intérieur se voit sous la caisse)
            g.disque((x, ye + s * 0.01, ZG), (0, s, 0), RG * 0.80, 10, 'peinture')
            g.cylindre((x, ye + s * 0.04, ZG), (0, s, 0), 0.11, 0.07, 6, 'olive_sombre')
        # roue folle avant et barbotin arrière (denté)
        g.cylindre((2.10, s * 1.33, 0.62), (0, 1, 0), 0.28, 0.54, 10, 'peinture')
        g.cylindre((2.10, ye + s * 0.03, 0.62), (0, s, 0), 0.09, 0.05, 6, 'olive_sombre')
        g.cylindre((-3.35, s * 1.33, 0.66), (0, 1, 0), 0.30, 0.54, 12, 'olive_sombre', zone_bouts='peinture')
        g.cylindre((-3.35, ye + s * 0.03, 0.66), (0, s, 0), 0.12, 0.06, 6, 'olive_sombre')
        # chenille : boucle extérieure (x, z)
        b = []
        b += [(x, 0.0) for x in (1.60, 0.58, -0.44, -1.48, -2.52)]
        for d in (-80, -112, -144, -176, -208, -240, -268):            # barbotin (-3,35 ; 0,66), r 0,38
            t = math.radians(d); b.append((-3.35 + 0.38 * math.cos(t), 0.66 + 0.38 * math.sin(t)))
        for x in (-2.52, -1.48, -0.44, 0.58, 1.60):                    # brin supérieur posé sur les galets (léger affaissement)
            if x != -2.52: b.append(((x + prev) / 2, 0.935))
            b.append((x, 0.965)); prev = x
        for d in (95, 55, 15, -25, -65, -105):                          # roue folle (2,10 ; 0,62), r 0,36
            t = math.radians(d); b.append((2.10 + 0.36 * math.cos(t), 0.62 + 0.36 * math.sin(t)))
        g.chenille(b, y0, y1, 0.08)
    return g


def tourelle():
    g = R.Geo()
    # coque coulée en dôme (repère du pivot : z = 0 au pivot, 1,75 m au-dessus du sol de la caisse)
    ANN = [(-0.08, 1.10), (0.12, 1.13), (0.34, 1.06), (0.52, 0.86), (0.63, 0.55)]
    SEG = 16
    def pt(t, z, r):
        fx = 1.07 if math.cos(t) > 0 else 1.0          # avant un peu allongé
        return Vector((0.04 + math.cos(t) * r * fx, math.sin(t) * r, z))
    anneaux = [[pt(2 * math.pi * k / SEG, z, r) for k in range(SEG)] for z, r in ANN]
    for i in range(len(anneaux) - 1):
        A, B = anneaux[i], anneaux[i + 1]
        for k in range(SEG):
            k2 = (k + 1) % SEG
            mid = (A[k] + A[k2] + B[k] + B[k2]) / 4
            g.face((A[k], A[k2], B[k2], B[k]), 'peinture', lisse=True, normale=mid - Vector((0.04, 0, 0.1)))
    som = Vector((0.04, 0, 0.68))
    for k in range(SEG):
        k2 = (k + 1) % SEG
        g.face((anneaux[-1][k], anneaux[-1][k2], som), 'peinture', lisse=True, normale=(0, 0, 1))
    g.face(anneaux[0], 'olive_sombre', normale=(0, 0, -1))
    # masque du canon + canon de 100 mm avec évacuateur de fumées ; bouche à x = 5,0 ; z = 0,25
    g.cylindre((1.08, 0, 0.25), (1, 0, 0), 0.30, 0.34, 10, 'peinture', r2=0.24)
    g.cylindre((1.40, 0, 0.25), (1, 0, 0), 0.13, 0.32, 8, 'peinture')
    g.cylindre((3.20, 0, 0.25), (1, 0, 0), 0.075, 3.60, 8, 'peinture', bouts=False, r2=0.068)
    g.cylindre((3.95, 0, 0.25), (1, 0, 0), 0.105, 0.45, 8, 'peinture')
    g.cylindre((4.97, 0, 0.25), (1, 0, 0), 0.072, 0.06, 8, 'olive_sombre', bouts=False)
    g.disque((5.0, 0, 0.25), (1, 0, 0), 0.068, 8, 'noir')
    # projecteur infrarouge à droite du canon (sans marquage)
    g.cylindre((1.00, -0.52, 0.52), (1, 0, 0), 0.14, 0.26, 8, 'olive_sombre')
    g.disque((1.135, -0.52, 0.52), (1, 0, 0), 0.115, 8, 'verre')
    g.boite((0.92, -0.52, 0.38), 0.04, 0.03, 0.10, 'olive_sombre')
    # tourelleau du chef (gauche, +Y) avec épiscopes ; trappe du chargeur (droite) avec mitrailleuse antiaérienne
    g.cylindre((-0.30, 0.48, 0.66), (0, 0, 1), 0.34, 0.18, 12, 'peinture', zone_bouts='peinture')
    g.cylindre((-0.30, 0.48, 0.77), (0, 0, 1), 0.27, 0.05, 10, 'olive_sombre')
    for d in (0, 45, -45):
        t = math.radians(d); g.boite((-0.30 + 0.34 * math.cos(t), 0.48 + 0.34 * math.sin(t), 0.68), 0.03, 0.06, 0.035, 'noir', Matrix.Rotation(t, 3, 'Z'))
    g.cylindre((-0.20, -0.46, 0.66), (0, 0, 1), 0.36, 0.06, 12, 'olive_sombre')
    g.cylindre((-0.20, -0.46, 0.70), (0, 0, 1), 0.28, 0.04, 10, 'peinture')
    g.boite((-0.05, -0.46, 0.86), 0.04, 0.03, 0.14, 'olive_sombre')               # support
    g.boite((0.05, -0.46, 0.99), 0.30, 0.05, 0.06, 'acier')                       # boîte de culasse
    g.cylindre((0.85, -0.46, 1.00), (1, 0, 0), 0.025, 1.20, 6, 'acier', zone_bouts='noir')
    g.boite((0.05, -0.37, 0.94), 0.12, 0.05, 0.08, 'olive_sombre')               # caisse à munitions
    # tube de schnorchel et caisse de rangement à l'arrière, poignées
    g.cylindre((-1.10, 0, 0.22), (0, 1, 0), 0.085, 1.40, 8, 'peinture', zone_bouts='olive_sombre')
    for s in (-1, 1):
        g.boite((-1.07, s * 0.50, 0.15), 0.05, 0.04, 0.06, 'olive_sombre')
    for (x, y, z, rz) in ((0.35, 0.95, 0.30, 70), (0.35, -0.95, 0.30, -70), (-0.75, 0.80, 0.42, 40), (-0.75, -0.80, 0.42, -40)):
        g.boite((x, y, z), 0.20, 0.018, 0.018, 'olive_sombre', Matrix.Rotation(math.radians(rz), 3, 'Z'))
    return g


def construire(nom, g, z0):
    R.uv_auto(g, h_ref=2.45, z0=z0)
    print(nom, 'triangles', R.compter(g))
    bpy.ops.wm.read_factory_settings(use_empty=True)   # scène vide : une seule action « Repos » par fichier
    ob = R.objet_maillage(nom, g, ATLAS)
    ao = R.armature()
    R.lier(ob, ao, {'Racine': range(len(ob.data.vertices))})
    R.action_repos(ao)
    R.exporter(os.path.join(DOS, nom + '.glb'))


construire('char', caisse(), 0.0)
construire('char_tourelle', tourelle(), H_PIVOT)
