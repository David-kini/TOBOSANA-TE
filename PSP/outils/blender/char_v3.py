"""MAKILA PSP - char T-55 détaillé (v3, sans branches), textures peintes et ombrées (« baked ») par texel.
S'ajoute à côté de char.glb et char_camoufle.glb (rien n'est remplacé). Mêmes repères que char_psp.py :
origine au sol sous le pivot, tourelle dessinée à (0 ; 1,75 ; 0), bouche du canon à (0 ; 0,25 ; 5,0), avant +Z (glTF).
Détails d'après le vrai T-55 : grand écart entre le 1er et le 2e galet, galets à alvéoles, chenilles maillon par maillon,
garde-boue pleins avec réservoirs et coffres, grande tourelle coulée aplatie, masque bâché, tourelleau, DShK,
projecteur, mains courantes, panier arrière, câble de remorquage, patins de rechange, fûts, rondin.
Textures : dépliage maison (les galets et les maillons identiques partagent leur place), occlusion ambiante calculée
par lancer de rayons, peinture olive usée, arêtes écaillées, rouille, coulures, poussière de latérite en bas.
Usage : python char_v3.py -- dossier_sortie   (écrit char_v3.glb et char_tourelle_v3.glb)
Conversion : glb_vers_psp.py char_v3.glb data/char_v3.mkm --clips Repos --tex-psp 512 --tex-natif (idem tourelle)"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigide_psp as R

DOS = sys.argv[sys.argv.index('--') + 1]
H_PIVOT = 1.75
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


class Bloc:
    """une Geo + la liste des pièces répétées (même dépliage : galets, maillons, patins)"""
    def __init__(self):
        self.g = R.Geo(); self.inst = []

    def n(self):
        return len(self.g.bm.faces)

    def repete(self, fabriques):
        """fabriques : liste de fonctions qui construisent la même pièce (mêmes faces, même ordre) ailleurs"""
        debuts = []
        for f in fabriques:
            a = self.n(); f(); debuts.append((a, self.n()))
        a0, b0 = debuts[0]
        for a, b in debuts[1:]:
            assert b - a == b0 - a0
            self.inst.append((a, a0, b - a))


def tube(g, pts, r, zone, seg=5):
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = b - a
        if d.length < 1e-4: continue
        g.cylindre((a + b) / 2, d.normalized(), r, d.length + r * 0.8, seg, zone, bouts=True)


def incl(a):
    return Matrix.Rotation(a, 3, 'Y')


# ------------------------------------------------------------------ train de roulement
XG = (1.78, 0.62, -0.30, -1.22, -2.14)          # le grand vide après le 1er galet = signature du T-55
RG, ZG, YG = 0.405, 0.50, 1.35
AV, ZAV, RAV = 2.62, 0.70, 0.30                  # roue folle (avant)
AR, ZAR, RAR = -2.98, 0.72, 0.31                 # barbotin (arrière)


def galet(g, x, s):
    c = Vector((x, s * YG, ZG)); ax = Vector((0, s, 0))
    g.cylindre(c, ax, RG, 0.40, 16, 'caoutchouc')                                   # bandage
    g.cylindre(c + ax * 0.205, ax, RG * 0.80, 0.03, 16, 'peinture', zone_bouts='peinture')   # voile
    g.cylindre(c + ax * 0.230, ax, RG * 0.80, 0.025, 16, 'peinture', bouts=True, r2=RG * 0.74)
    for k in range(10):                                                              # alvéoles
        t = 2 * math.pi * k / 10
        g.disque(c + ax * 0.2215 + Vector((math.cos(t) * RG * 0.53, 0, math.sin(t) * RG * 0.53)), ax, 0.050, 6, 'noir')
    g.cylindre(c + ax * 0.25, ax, 0.115, 0.07, 10, 'peinture')                      # moyeu
    g.cylindre(c + ax * 0.30, ax, 0.055, 0.05, 8, 'olive_sombre')


def chemin_chenille():
    """boucle (x, z) du milieu de la chenille, échantillonnée à pas constant : liste de (point, tangente)"""
    b = [(x, 0.05) for x in XG[::-1]]                                   # brin au sol, vers l'avant
    for d in range(-55, 100, 22):
        t = math.radians(d); b.append((AV + (RAV + 0.05) * math.cos(t), ZAV + (RAV + 0.05) * math.sin(t)))
    for x, z in ((XG[0], 0.955), (1.20, 0.90), (XG[1], 0.955), (0.16, 0.925), (XG[2], 0.955), (-0.76, 0.925),
                 (XG[3], 0.955), (-1.68, 0.925), (XG[4], 0.955)):       # brin supérieur posé sur les galets
        b.append((x, z))
    for d in range(85, 270, 25):
        t = math.radians(d); b.append((AR + (RAR + 0.05) * math.cos(t), ZAR + (RAR + 0.05) * math.sin(t)))
    P = [Vector((x, 0, z)) for x, z in b]
    L = [(P[(i + 1) % len(P)] - P[i]).length for i in range(len(P))]
    tot = sum(L); nl = int(round(tot / 0.19)); pas = tot / nl
    res = []; i = 0; fait = 0.0
    for k in range(nl):
        d = (k + 0.5) * pas
        while fait + L[i] < d: fait += L[i]; i += 1
        u = (d - fait) / L[i]; a, c = P[i], P[(i + 1) % len(P)]
        res.append((a.lerp(c, u), (c - a).normalized()))
    return res, pas


def maillon(g, p, t, s, pas):
    n = Vector((t.z, 0, -t.x))
    if n.dot(p - Vector((-0.2, 0, 0.52))) < 0: n = -n
    rot = Matrix((t, Y, n)).transposed()
    if rot.determinant() < 0: rot = Matrix((t, -Y, n)).transposed()
    c = p + Vector((0, s * YG, 0))
    g.boite(c, pas * 0.45, 0.29, 0.030, 'chenille', rot)                       # patin
    g.boite(c + n * 0.035, pas * 0.14, 0.27, 0.012, 'chenille', rot)           # crampon extérieur
    g.boite(c - n * 0.075, pas * 0.20, 0.022, 0.050, 'chenille', rot)          # dent de guidage intérieure


def train():
    b = Bloc(); g = b.g
    for s in (-1, 1):
        b.repete([lambda x=x, s=s: galet(g, x, s) for x in XG])
        c = Vector((AV, s * YG, ZAV)); ax = Vector((0, s, 0))              # roue folle
        g.cylindre(c, ax, RAV, 0.40, 14, 'peinture', zone_bouts='peinture')
        g.cylindre(c + ax * 0.23, ax, 0.10, 0.07, 8, 'olive_sombre')
        for k in range(6):
            t = 2 * math.pi * k / 6
            g.disque(c + ax * 0.203 + Vector((math.cos(t) * 0.19, 0, math.sin(t) * 0.19)), ax, 0.045, 6, 'noir')
        c = Vector((AR, s * YG, ZAR))                                      # barbotin denté
        g.cylindre(c, ax, RAR - 0.05, 0.36, 14, 'olive_sombre', zone_bouts='peinture')
        for y in (0.20, -0.20):
            g.cylindre(c + ax * y, ax, RAR, 0.035, 14, 'acier')
            for k in range(14):
                t = 2 * math.pi * k / 14
                g.boite(c + ax * y + Vector((math.cos(t) * (RAR + 0.025), 0, math.sin(t) * (RAR + 0.025))), 0.040, 0.014, 0.022, 'acier', incl(-t))
        g.cylindre(c + ax * 0.24, ax, 0.13, 0.08, 8, 'olive_sombre')
    pts, pas = chemin_chenille()
    b.repete([lambda p=p, t=t, s=s: maillon(g, p, t, s, pas) for s in (-1, 1) for p, t in pts])
    return b


# ------------------------------------------------------------------ caisse
def caisse():
    b = Bloc(); g = b.g
    g.prisme([(2.15, 0.42), (2.92, 1.00), (2.90, 1.05), (-3.30, 1.05), (-3.42, 0.72), (-3.05, 0.42)], -1.04, 1.04, 'peinture')
    g.prisme([(2.92, 1.04), (1.55, 1.58), (-3.12, 1.58), (-3.34, 1.40), (-3.34, 1.04)], -1.06, 1.06, 'peinture')
    pente = math.atan2(1.58 - 1.04, 2.92 - 1.55)
    def glacis(x, dz=0.0):   # hauteur du glacis à l'abscisse x
        return 1.04 + (2.92 - x) * (1.58 - 1.04) / (2.92 - 1.55) + dz
    for s in (-1, 1):
        # brise-lames en V
        g.boite((2.32, s * 0.40, glacis(2.32, 0.045)), 0.020, 0.44, 0.040, 'peinture', Matrix.Rotation(s * math.radians(-24), 3, 'Z') @ incl(pente))
        # garde-boue plat + avant arrondi + arrière + bavettes
        g.boite((-0.30, s * 1.36, 1.085), 2.90, 0.31, 0.020, 'peinture')
        for x0, z0, x1, z1 in ((2.60, 1.085, 2.93, 1.04), (2.93, 1.04, 3.12, 0.88), (-3.20, 1.085, -3.42, 1.00), (-3.42, 1.00, -3.52, 0.86)):
            g.boite(((x0 + x1) / 2, s * 1.36, (z0 + z1) / 2), math.hypot(x1 - x0, z1 - z0) / 2 + 0.01, 0.31, 0.018, 'peinture', incl(-math.atan((z1 - z0) / (x1 - x0))))
        g.boite((-3.54, s * 1.36, 0.73), 0.015, 0.29, 0.13, 'caoutchouc')
        for x in (2.2, 1.0, -0.2, -1.4, -2.6):                                        # équerres sous le garde-boue
            g.boite((x, s * 1.12, 1.045), 0.030, 0.07, 0.025, 'olive_sombre')
        g.boite((-0.30, s * 1.665, 1.075), 2.90, 0.008, 0.035, 'olive_sombre')       # nervure de rive
        # crochets de remorquage
        for x, z in ((2.78, 0.86), (-3.40, 0.80)):
            g.boite((x, s * 0.68, z), 0.09, 0.035, 0.09, 'acier'); g.cylindre((x + (0.09 if x > 0 else -0.09), s * 0.68, z), Y, 0.055, 0.09, 8, 'acier')
        # phares protégés
        x = 2.55; z = glacis(x, 0.13)
        g.cylindre((x, s * 0.90, z), X, 0.085, 0.13, 10, 'olive_sombre'); g.disque((x + 0.067, s * 0.90, z), X, 0.066, 10, 'phare')
        tube(g, [(x - 0.10, s * 0.78, z - 0.12), (x + 0.10, s * 0.78, z + 0.10), (x + 0.10, s * 1.02, z + 0.10), (x - 0.10, s * 1.02, z - 0.12)], 0.014, 'peinture')
    # trappe du pilote + épiscopes + bouchons du glacis
    g.cylindre((1.25, 0.52, 1.605), Z, 0.28, 0.05, 14, 'peinture'); g.boite((1.12, 0.52, 1.64), 0.03, 0.14, 0.012, 'olive_sombre')
    for dy in (-0.11, 0.11):
        g.boite((1.55, 0.52 + dy, 1.615), 0.045, 0.065, 0.035, 'olive_sombre'); g.boite((1.60, 0.52 + dy, 1.615), 0.006, 0.050, 0.022, 'verre')
    # patins de rechange sur le glacis bas
    def patin(y):
        g.boite((2.80, y, glacis(2.80, -0.02) + 0.05), 0.085, 0.14, 0.025, 'rouille', incl(pente))
        g.boite((2.80, y, glacis(2.80, -0.02) + 0.085), 0.025, 0.12, 0.012, 'rouille', incl(pente))
    b.repete([lambda y=y: patin(y) for y in (-0.48, -0.16, 0.16, 0.48)])
    # couronne de tourelle
    g.cylindre((0, 0, 1.625), Z, 1.20, 0.09, 24, 'olive_sombre')
    # plage moteur : grilles encadrées, capot rond du ventilateur, trappes
    g.boite((-2.45, 0.05, 1.595), 0.55, 0.78, 0.018, 'peinture')
    for k in range(7):
        g.boite((-2.90 + k * 0.15, 0.05, 1.617), 0.042, 0.72, 0.008, 'noir')
    g.cylindre((-1.62, -0.55, 1.60), Z, 0.34, 0.05, 14, 'peinture'); g.cylindre((-1.62, -0.55, 1.63), Z, 0.10, 0.03, 8, 'olive_sombre')
    g.boite((-1.62, 0.55, 1.60), 0.30, 0.34, 0.020, 'peinture')
    for x, y in ((-1.34, 0.88), (-1.90, 0.88), (0.95, -0.80), (-3.0, -0.92), (-3.0, 0.92)):
        g.boite((x, y, 1.61), 0.06, 0.018, 0.022, 'acier')
    # réservoirs (droite, -Y) et coffres (gauche) sur les garde-boue, avec sangles et bouchons
    for x, L in ((1.55, 0.42), (0.55, 0.48), (-0.55, 0.50)):
        g.boite((x, -1.40, 1.25), L, 0.23, 0.15, 'peinture'); g.boite((x, -1.40, 1.405), L - 0.04, 0.19, 0.012, 'peinture')
        for dx in (-L * 0.6, L * 0.6):
            g.boite((x + dx, -1.40, 1.262), 0.030, 0.242, 0.165, 'olive_sombre')
        g.cylindre((x + L * 0.25, -1.45, 1.43), Z, 0.06, 0.04, 8, 'acier')
    for x, L in ((1.35, 0.55), (0.10, 0.60)):
        g.boite((x, 1.41, 1.23), L, 0.22, 0.13, 'peinture'); g.boite((x, 1.41, 1.372), L + 0.012, 0.232, 0.016, 'peinture')
        for dx in (-L * 0.5, L * 0.5):
            g.boite((x + dx, 1.645, 1.29), 0.035, 0.012, 0.045, 'acier')
    # outils : pelle et masse sur le coffre
    g.cylindre((0.05, 1.33, 1.415), X, 0.022, 0.85, 6, 'bois'); g.boite((0.55, 1.33, 1.412), 0.11, 0.085, 0.010, 'acier')
    g.cylindre((0.20, 1.48, 1.415), X, 0.022, 0.70, 6, 'bois'); g.boite((-0.18, 1.48, 1.425), 0.05, 0.10, 0.045, 'acier')
    # échappement (garde-boue gauche arrière)
    g.boite((-1.75, 1.40, 1.19), 0.62, 0.20, 0.085, 'rouille'); g.boite((-2.45, 1.45, 1.18), 0.09, 0.19, 0.070, 'rouille')
    g.boite((-2.545, 1.45, 1.18), 0.006, 0.15, 0.045, 'noir')
    for k in range(4):
        g.boite((-2.10 + k * 0.25, 1.40, 1.19), 0.020, 0.212, 0.097, 'olive_sombre')
    # câble de remorquage (côté droit puis avant)
    tube(g, [(2.75, -0.68, 0.95), (2.45, -1.00, 1.30), (1.9, -1.03, 1.52), (0.9, -1.08, 1.60), (-0.6, -1.10, 1.60),
             (-2.0, -1.08, 1.61), (-2.8, -0.90, 1.61), (-3.25, -0.70, 1.52), (-3.40, -0.68, 0.90)], 0.028, 'acier')
    # arrière : plaque, feux, fûts sanglés, rondin
    g.boite((-3.36, 0, 1.22), 0.02, 0.60, 0.11, 'olive_sombre')
    for s in (-1, 1):
        g.boite((-3.54, s * 1.10, 1.02), 0.03, 0.06, 0.04, 'olive_sombre'); g.boite((-3.575, s * 1.10, 1.02), 0.006, 0.045, 0.028, 'feu')
        c = Vector((-3.66, s * 0.53, 1.30))
        g.cylindre(c, Y, 0.27, 0.92, 16, 'peinture', zone_bouts='olive_sombre')
        for dy in (-0.30, 0.30):
            g.cylindre(c + Vector((0, dy, 0)), Y, 0.284, 0.035, 16, 'olive_sombre', bouts=True)
        for dy in (-0.45, 0.45):
            g.cylindre(c + Vector((0, dy, 0)), Y, 0.285, 0.025, 16, 'peinture', bouts=True)
        for dy in (-0.30, 0.30):
            tube(g, [(-3.34, s * 0.53 + dy, 1.00), (-3.62, s * 0.53 + dy, 1.015)], 0.030, 'olive_sombre')
    g.cylindre((-3.45, 0, 1.70), Y, 0.125, 2.70, 10, 'bois', zone_bouts='sable')
    for s in (-1, 1):
        g.cylindre((-3.45, s * 0.95, 1.70), Y, 0.137, 0.05, 10, 'acier', bouts=True)
    return b


# ------------------------------------------------------------------ tourelle (z = 0 au pivot)
def tourelle():
    b = Bloc(); g = b.g
    ANN = [(-0.08, 1.19), (0.07, 1.30), (0.24, 1.27), (0.40, 1.13), (0.53, 0.90), (0.62, 0.60)]
    SEG = 24
    def pt(t, z, r):
        c, s = math.cos(t), math.sin(t)
        return Vector((0.02 + c * r * (1.02 if c > 0 else 1.10), s * r * (0.95 if c < 0.6 else 0.95 - (c - 0.6) * 0.22), z))
    an = [[pt(2 * math.pi * k / SEG, z, r) for k in range(SEG)] for z, r in ANN]
    for i in range(len(an) - 1):
        A, B = an[i], an[i + 1]
        for k in range(SEG):
            k2 = (k + 1) % SEG
            mid = (A[k] + A[k2] + B[k] + B[k2]) / 4
            g.face((A[k], A[k2], B[k2], B[k]), 'peinture', lisse=True, normale=mid - Vector((0.02, 0, 0.05)))
    som = Vector((0.02, 0, 0.665))
    for k in range(SEG):
        g.face((an[-1][k], an[-1][(k + 1) % SEG], som), 'peinture', lisse=True, normale=Z)
    g.face(an[0], 'olive_sombre', normale=-Z)
    # masque : encadrement + bâche plissée autour du canon
    g.boite((1.17, 0, 0.26), 0.14, 0.44, 0.24, 'peinture')
    g.cylindre((1.38, 0, 0.25), X, 0.27, 0.14, 14, 'toile', r2=0.21)
    g.cylindre((1.51, 0, 0.25), X, 0.215, 0.13, 14, 'toile', r2=0.165)
    g.cylindre((1.63, 0, 0.25), X, 0.175, 0.12, 14, 'toile', r2=0.135)
    for y in (-0.36, 0.36):
        for z in (0.07, 0.45):
            g.cylindre((1.325, y, z), X, 0.030, 0.03, 6, 'acier')
    # canon de 100 mm (bouche à x = 5,0 ; z = 0,25) et évacuateur de fumées près de la bouche
    g.cylindre((2.28, 0, 0.25), X, 0.135, 1.22, 14, 'peinture', r2=0.108)
    g.cylindre((2.92, 0, 0.25), X, 0.128, 0.07, 14, 'olive_sombre')
    g.cylindre((3.68, 0, 0.25), X, 0.100, 1.50, 12, 'peinture', bouts=True, r2=0.090)
    g.cylindre((4.50, 0, 0.25), X, 0.140, 0.46, 14, 'peinture')
    for x in (4.27, 4.73):
        g.cylindre((x, 0, 0.25), X, 0.120, 0.05, 14, 'olive_sombre')
    g.cylindre((4.86, 0, 0.25), X, 0.092, 0.22, 12, 'peinture', bouts=True)
    g.cylindre((4.975, 0, 0.25), X, 0.108, 0.05, 12, 'olive_sombre', bouts=True); g.disque((4.985, 0, 0.25), X, 0.080, 12, 'noir')
    # projecteur infrarouge (droite) et son support ; mitrailleuse coaxiale
    g.cylindre((1.22, -0.66, 0.50), X, 0.175, 0.28, 14, 'olive_sombre'); g.disque((1.362, -0.66, 0.50), X, 0.145, 14, 'verre')
    g.cylindre((1.355, -0.66, 0.50), X, 0.178, 0.03, 14, 'peinture', bouts=True)
    tube(g, [(1.10, -0.66, 0.34), (1.05, -0.50, 0.26), (1.20, -0.30, 0.25)], 0.022, 'olive_sombre')
    g.cylindre((1.40, 0.30, 0.27), X, 0.030, 0.12, 8, 'noir')
    # tourelleau du chef (gauche) : collerette, épiscopes, trappe en deux volets
    cc = Vector((-0.22, 0.52, 0.0))
    g.cylindre(cc + Z * 0.58, Z, 0.37, 0.20, 18, 'peinture')
    g.cylindre(cc + Z * 0.70, Z, 0.33, 0.05, 18, 'olive_sombre')
    for d in (0, 50, -50, 110, -110):
        t = math.radians(d); dv = Vector((math.cos(t), math.sin(t), 0)); rz = Matrix.Rotation(t, 3, 'Z')
        g.boite(cc + dv * 0.34 + Z * 0.71, 0.05, 0.072, 0.040, 'peinture', rz); g.boite(cc + dv * 0.392 + Z * 0.712, 0.006, 0.055, 0.022, 'verre', rz)
    g.cylindre(cc + Z * 0.755, Z, 0.25, 0.045, 14, 'peinture'); g.boite(cc + Z * 0.782, 0.012, 0.24, 0.008, 'noir')
    g.boite(cc + Vector((-0.12, 0.10, 0.795)), 0.07, 0.014, 0.014, 'acier')
    # trappe du chargeur (droite) + DShK sur son anneau
    ch = Vector((-0.20, -0.50, 0.0))
    g.cylindre(ch + Z * 0.605, Z, 0.36, 0.08, 18, 'olive_sombre'); g.cylindre(ch + Z * 0.655, Z, 0.28, 0.04, 14, 'peinture')
    tube(g, [(-0.02, -0.55, 0.64), (0.05, -0.55, 0.90)], 0.035, 'olive_sombre')
    g.boite((0.03, -0.55, 0.96), 0.28, 0.050, 0.068, 'acier'); g.boite((-0.27, -0.55, 0.95), 0.05, 0.07, 0.035, 'noir')
    g.cylindre((0.52, -0.55, 0.975), X, 0.040, 0.45, 8, 'acier')
    for k in range(6):
        g.cylindre((0.36 + k * 0.065, -0.55, 0.975), X, 0.055, 0.018, 8, 'noir', bouts=True)
    g.cylindre((1.02, -0.55, 0.975), X, 0.022, 0.56, 6, 'acier'); g.cylindre((1.33, -0.55, 0.975), X, 0.040, 0.08, 8, 'noir')
    g.boite((0.00, -0.42, 0.91), 0.14, 0.065, 0.085, 'olive_sombre'); g.boite((0.02, -0.488, 0.97), 0.06, 0.020, 0.012, 'phare')
    # ventilateur, antenne
    g.cylindre((0.42, 0.06, 0.655), Z, 0.16, 0.08, 12, 'peinture'); g.cylindre((0.42, 0.06, 0.70), Z, 0.09, 0.03, 10, 'olive_sombre')
    g.cylindre((-0.92, -0.42, 0.55), Z, 0.05, 0.14, 8, 'olive_sombre')
    tube(g, [(-0.92, -0.42, 0.60), (-1.00, -0.45, 1.40), (-1.14, -0.49, 2.05)], 0.010, 'noir', seg=3)
    # mains courantes sur les flancs
    for s in (-1, 1):
        rail = [pt(math.radians(s * d), 0.34, 1.20 + 0.075) for d in (42, 66, 92, 118, 142)]
        tube(g, rail, 0.018, 'acier')
        for p in rail[::2]:
            tube(g, [p, Vector((p.x * 0.90, p.y * 0.90, p.z - 0.02))], 0.016, 'acier')
        # anneaux de levage
        for d in (38, 135):
            p = pt(math.radians(s * d), 0.47, 1.04)
            g.cylindre(p, Vector((math.cos(math.radians(s * d)), math.sin(math.radians(s * d)), 0.3)).normalized(), 0.055, 0.07, 8, 'acier')
    # patins de rechange sur le flanc gauche
    def patin(d):
        t = math.radians(d); p = pt(t, 0.17, 1.33); rz = Matrix.Rotation(t, 3, 'Z')
        g.boite(p, 0.030, 0.095, 0.11, 'rouille', rz); g.boite(p + Vector((math.cos(t), math.sin(t), 0)) * 0.03, 0.014, 0.085, 0.030, 'rouille', rz)
    b.repete([lambda d=d: patin(d) for d in (100, 113, 126)])
    # arrière : tube de schnorchel, panier avec bâche roulée et caisse
    g.cylindre((-1.47, 0, 0.36), Y, 0.095, 1.60, 12, 'peinture', zone_bouts='olive_sombre')
    for y in (-0.55, 0.55):
        g.cylindre((-1.47, y, 0.36), Y, 0.108, 0.05, 12, 'olive_sombre', bouts=True); g.boite((-1.38, y, 0.33), 0.09, 0.025, 0.025, 'olive_sombre')
    for z in (0.04, 0.22):
        tube(g, [(-1.05, -0.86, z), (-1.60, -0.62, z), (-1.60, 0.62, z), (-1.05, 0.86, z)], 0.018, 'acier')
    for y in (-0.62, -0.22, 0.22, 0.62):
        tube(g, [(-1.36, y, 0.02), (-1.60, y, 0.04), (-1.60, y, 0.22)], 0.015, 'acier')
    g.cylindre((-1.43, -0.12, 0.155), Y, 0.11, 0.88, 10, 'toile')
    for y in (-0.38, 0.14):
        g.cylindre((-1.43, y, 0.155), Y, 0.118, 0.04, 10, 'cuir', bouts=True)
    g.boite((-1.43, 0.47, 0.14), 0.12, 0.13, 0.095, 'peinture')
    return b


# ------------------------------------------------------------------ dépliage
def deplier(bm, inst, cote, dens=None):
    """UV par face : cartes planes (faces voisines de même zone et d'orientation proche), rangées par étagères.
    Les pièces répétées (inst) reprennent les UV de leur modèle."""
    bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.normal_update()
    zl = bm.faces.layers.int['zone']
    copie = {}
    for a, a0, n in inst:
        for k in range(n):
            copie[a + k] = a0 + k
    aretes = {}
    def cle(v): return (round(v.x, 4), round(v.y, 4), round(v.z, 4))
    for f in bm.faces:
        co = [cle(v.co) for v in f.verts]
        for i in range(len(co)):
            aretes.setdefault(frozenset((co[i], co[(i + 1) % len(co)])), []).append(f.index)
    voisins = [set() for _ in bm.faces]
    for l in aretes.values():
        for i in l:
            voisins[i].update(j for j in l if j != i)
    vu = set(); cartes = []
    for f in bm.faces:
        if f.index in vu or f.index in copie: continue
        n0 = f.normal.copy(); pile = [f.index]; vu.add(f.index); carte = []
        while pile:
            i = pile.pop(); carte.append(i)
            for j in voisins[i]:
                h = bm.faces[j]
                if j not in vu and j not in copie and h[zl] == f[zl] and h.normal.dot(n0) > 0.70:
                    vu.add(j); pile.append(j)
        nm = Vector()
        for i in carte: nm += bm.faces[i].normal * bm.faces[i].calc_area()
        nm.normalize()
        if abs(nm.z) < 0.9: u = Z.cross(nm).normalized()
        else: u = X.copy()
        v = nm.cross(u)
        pts = {i: [(l.vert.co.dot(u), l.vert.co.dot(v)) for l in bm.faces[i].loops] for i in carte}
        us = [p[0] for l in pts.values() for p in l]; vs = [p[1] for l in pts.values() for p in l]
        u0, v0 = min(us), min(vs); w, h = max(us) - u0, max(vs) - v0
        # couleurs unies et petites pièces : moins de place
        z = R.ZONES[f[zl]]; k = 0.45 if z in ('noir', 'verre', 'phare', 'feu') else 1.0
        tourne = h > w
        cartes.append((carte, pts, u0, v0, (h if tourne else w) * k, (w if tourne else h) * k, tourne, k))

    # très petites cartes (boulons, tranches) : une seule pastille par zone et par direction, partagée
    reps = {}; petites = []; gardees = []
    for c in sorted(cartes, key=lambda c: c[4] * c[5]):
        carte = c[0]; f = bm.faces[carte[0]]
        n = f.normal
        cache = n.z > 0.9 and abs(f.calc_center_median().z - 1.05) < 0.006 and c[4] > 1.5   # dessus de la caisse basse, noyé dans la haute
        if max(c[4], c[5]) / c[7] < 0.19 or n.z < -0.75 or cache:   # aussi : les dessous, jamais vus
            k = (f[zl], -1 if cache else int(round(n.z)), 0 if cache else int(round(n.x * 0.7)))
            if k not in reps: reps[k] = c; gardees.append(c)
            petites.append((c, k))
        else: gardees.append(c)
    partage = [(c, reps[k]) for c, k in petites if c is not reps[k]]
    cartes = gardees

    def ranger(ech):
        x = y = haut = 0; pos = [None] * len(cartes)
        for i in sorted(range(len(cartes)), key=lambda i: -cartes[i][5]):
            w = int(math.ceil(cartes[i][4] * ech)) + 3; h = int(math.ceil(cartes[i][5] * ech)) + 3
            if w > cote: return None
            if x + w > cote: x = 0; y += haut; haut = 0
            if y + h > cote: return None
            pos[i] = (x + 1.5, y + 1.5); x += w; haut = max(haut, h)
        return pos
    lo, hi = 1.0, 2000.0
    for _ in range(30):
        m = (lo + hi) / 2
        if ranger(m): lo = m
        else: hi = m
    pos = ranger(lo); uv = [None] * len(bm.faces)
    print('densité %.0f px/m, %d cartes' % (lo, len(cartes)))
    for (carte, pts, u0, v0, w, h, tourne, k), (px, py) in zip(cartes, pos):
        for i in carte:
            res = []
            for a, b2 in pts[i]:
                du, dv = (a - u0) * k, (b2 - v0) * k
                if tourne: du, dv = dv, du
                res.append(((px + du * lo) / cote, (py + dv * lo) / cote))
            uv[i] = res
    muettes = set()
    for c, rep in partage:
        centre = tuple(np.mean([p for i in rep[0] for p in uv[i]], axis=0))
        for i in c[0]:
            uv[i] = [centre] * len(bm.faces[i].loops); muettes.add(i)
    for i, j in copie.items():
        uv[i] = uv[j]
    return uv, set(copie) | muettes


# ------------------------------------------------------------------ peinture des texels
rng = np.random.default_rng(1955)
GRILLE = rng.random((64, 64, 64)).astype(np.float32)


def bruit3(P, ech, dec=0.0, etire=(1, 1, 1)):
    q = P * np.array(etire, np.float32) * ech + dec
    i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                r = r + GRILLE[(i[:, 0] + dx) % 64, (i[:, 1] + dy) % 64, (i[:, 2] + dz) % 64] * w
    return r


BASE = {'peinture': (96, 98, 64), 'olive_sombre': (66, 68, 46), 'chenille': (74, 68, 58), 'caoutchouc': (38, 37, 35),
        'noir': (20, 20, 20), 'bois': (112, 80, 50), 'acier': (78, 76, 70), 'verre': (46, 62, 68), 'rouille': (102, 66, 44),
        'toile': (96, 90, 62), 'phare': (206, 198, 158), 'sable': (164, 138, 100), 'feu': (140, 34, 24), 'cuir': (76, 54, 34)}


def rayons(n):
    res = []
    for k in range(n):
        r = math.sqrt((k + 0.5) / n); t = k * 2.39996
        res.append(Vector((r * math.cos(t), r * math.sin(t), math.sqrt(max(0, 1 - r * r)))))
    return res


RAY = rayons(28)


def peindre(bm, uv, copies, cote, bvh, z0):
    """image (cote x cote, rangée 0 = bas) : couleur de chaque texel d'après sa position 3D, sa normale, son occlusion"""
    zl = bm.faces.layers.int['zone']
    P = []; N = []; ZN = []; IJ = []; BORD = []
    pris = np.zeros((cote, cote), bool)
    cle = lambda v: (round(v.x, 4), round(v.y, 4), round(v.z, 4))
    # arêtes vives (angle > 35°) : la peinture s'y écaille
    adj = {}
    for f in bm.faces:
        co = [cle(v.co) for v in f.verts]
        for i in range(len(co)):
            adj.setdefault(frozenset((co[i], co[(i + 1) % len(co)])), []).append(f.normal.copy())
    vives = {k for k, l in adj.items() if len(l) > 1 and min(l[0].dot(o) for o in l[1:]) < 0.82}
    for f in bm.faces:
        if f.index in copies: continue
        t = np.array(uv[f.index]) * cote; co = [v.co for v in f.verts]
        nv = [(v.normal if f.smooth else f.normal) for v in f.verts]
        ed = []
        for i in range(len(co)):
            if frozenset((cle(co[i]), cle(co[(i + 1) % len(co)]))) in vives:
                ed.append((np.array(co[i]), np.array(co[(i + 1) % len(co)])))
        for k in range(1, len(co) - 1):
            ids = (0, k, k + 1); a, b2, c = t[0], t[k], t[k + 1]
            den = (b2[1] - c[1]) * (a[0] - c[0]) + (c[0] - b2[0]) * (a[1] - c[1])
            if abs(den) < 1e-9: continue
            x0, y0 = np.floor(np.minimum(np.minimum(a, b2), c) - 1).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b2), c) + 1).astype(int)
            xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, cote - 1) + 1), np.arange(max(y0, 0), min(y1, cote - 1) + 1))
            qx, qy = xs.ravel() + 0.5, ys.ravel() + 0.5
            l0 = ((b2[1] - c[1]) * (qx - c[0]) + (c[0] - b2[0]) * (qy - c[1])) / den
            l1 = ((c[1] - a[1]) * (qx - c[0]) + (a[0] - c[0]) * (qy - c[1])) / den
            l2 = 1 - l0 - l1
            marge = 0.9 / math.sqrt(abs(den))
            ok = (l0 > -marge) & (l1 > -marge) & (l2 > -marge)
            for n_, (i, j) in enumerate(zip(xs.ravel()[ok], ys.ravel()[ok])):
                if pris[j, i]: continue
                pris[j, i] = True
                w = np.clip(np.array((l0[ok][n_], l1[ok][n_], l2[ok][n_])), 0, 1); w /= w.sum()
                p = co[0] * w[0] + co[k] * w[1] + co[k + 1] * w[2]
                nn = (nv[0] * w[0] + nv[k] * w[1] + nv[k + 1] * w[2]).normalized()
                d = 9.0
                pa = np.array(p)
                for ea, eb in ed:
                    e = eb - ea; u = np.clip((pa - ea) @ e / (e @ e + 1e-12), 0, 1); d = min(d, float(np.linalg.norm(pa - ea - e * u)))
                P.append(p); N.append(nn); ZN.append(R.ZONES[f[zl]]); IJ.append((j, i)); BORD.append(d)
    AO = np.zeros(len(P), np.float32)
    for k, (p, n) in enumerate(zip(P, N)):
        a = n.orthogonal().normalized(); b2 = n.cross(a); o = p + n * 0.004; touche = 0.0
        for r in RAY:
            d = a * r.x + b2 * r.y + n * r.z
            hit = bvh.ray_cast(o, d, 0.55)
            dist = hit[3] if hit[0] is not None else None
            if d.z < -1e-3:   # le sol
                ds = (o.z + z0) / -d.z
                if 0 < ds < 0.55 and (dist is None or ds < dist): dist = ds
            if dist is not None: touche += 1.0 - 0.5 * dist / 0.55
        AO[k] = 1.0 - touche / len(RAY)
    Pn = np.array(P, np.float32); Nn = np.array(N, np.float32); ZN = np.array(ZN); BORD = np.array(BORD, np.float32)
    col = np.array([BASE[z] for z in ZN], np.float32)
    h = Pn[:, 2] + z0
    peint = np.isin(ZN, ('peinture', 'olive_sombre'))
    g1 = bruit3(Pn, 1.3); g2 = bruit3(Pn, 4.5, 7.0); g3 = bruit3(Pn, 14.0, 3.0)
    # plaques délavées et grain
    d = np.clip((g1 - 0.48) * 3.0, 0, 1)[:, None]
    col = np.where(peint[:, None], col * (1 - 0.5 * d) + np.array((134, 130, 92), np.float32) * 0.5 * d, col)
    col *= (0.86 + 0.22 * g2 + 0.10 * g3)[:, None]
    # coulures verticales sur les flancs
    vert = np.clip(1 - np.abs(Nn[:, 2]) * 1.6, 0, 1)
    coul = bruit3(Pn, 9.0, 11.0, (1, 1, 0.09))
    col *= (1 - 0.42 * np.clip((coul - 0.60) * 4, 0, 1) * vert * peint)[:, None]
    # rouille : taches, surtout en bas et près des arêtes
    ro = np.clip((bruit3(Pn, 3.2, 23.0) * 0.6 + g3 * 0.4 - 0.66 + 0.05 * (BORD < 0.05)) * 7, 0, 1) * (peint | (ZN == 'acier'))
    col = col * (1 - 0.8 * ro[:, None]) + np.array((112, 68, 40), np.float32) * 0.8 * ro[:, None]
    # arêtes : peinture écaillée (acier clair) et liseré de lumière
    ar = np.clip(1 - BORD / 0.035, 0, 1) * np.isin(ZN, ('peinture', 'olive_sombre', 'acier', 'chenille', 'bois'))
    col += (ar * (14 + 22 * g3))[:, None]
    ec = (ar > 0.3) & (bruit3(Pn, 22.0, 31.0) > 0.66) & peint
    col[ec] = np.array((142, 134, 112), np.float32)
    # chenille : métal poli sur les crampons
    poli = (ZN == 'chenille') & (bruit3(Pn, 11.0, 5.0) > 0.55)
    col[poli] += 22
    # occlusion, puis poussière de latérite (bas du char, creux, et un voile sur le dessus)
    col *= np.clip(0.30 + 0.82 * AO, 0, 1.08)[:, None]
    bas = np.clip((0.98 - h) * 1.35 + (g2 - 0.5) * 0.9 + (g3 - 0.5) * 0.5, 0, 0.88)
    dessus = np.clip(Nn[:, 2], 0, 1) * np.clip((g1 * 0.5 + g2 * 0.5 - 0.46) * 2.4, 0, 0.55)
    creux = np.clip((0.7 - AO) * 1.2, 0, 0.5) * np.clip(g2 * 1.6 - 0.5, 0, 1)
    p = np.clip(np.maximum(bas, np.maximum(dessus, creux)), 0, 0.9) * ~np.isin(ZN, ('verre', 'phare', 'noir', 'feu'))
    terre = np.array((148, 112, 80), np.float32) * (0.70 + 0.30 * AO)[:, None] * (0.85 + 0.3 * g3)[:, None]
    col = col * (1 - p[:, None]) + terre * p[:, None]
    # ciel : dessus un peu plus clairs, dessous plus sombres
    col *= (0.93 + 0.14 * Nn[:, 2])[:, None]
    img = np.zeros((cote, cote, 3), np.float32)
    for (j, i), c in zip(IJ, col):
        img[j, i] = c
    plein = pris.copy()
    for _ in range(4):   # débordement autour des cartes (mipmaps sans liseré noir)
        acc = np.zeros_like(img); nb = np.zeros((cote, cote), np.float32)
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(plein, (dj, di), (0, 1)); acc += np.roll(img, (dj, di), (0, 1)) * m[..., None]; nb += m
        nouv = ~plein & (nb > 0)
        img[nouv] = acc[nouv] / nb[nouv, None]; plein |= nouv
    img[~plein] = (90, 88, 62)
    print('texels peints', len(P))
    return np.clip(img / 255.0, 0, 1)


# ------------------------------------------------------------------ assemblage et export
def fabriquer(nom, blocs, z0, cotes):
    cote = 256
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for b in blocs:
        b.g.bm.normal_update()
    # arbre de rayons : toute la pièce (caisse + train se font de l'ombre)
    verts = []; polys = []
    for b in blocs:
        for f in b.g.bm.faces:
            n = len(verts); verts += [v.co.copy() for v in f.verts]; polys.append(list(range(n, len(verts))))
    bvh = BVHTree.FromPolygons(verts, polys)
    mes = []; uvs = []; mats = []; V = []; F = []; S = []; MI = []
    for m, b in enumerate(blocs):
        bm = b.g.bm
        import bmesh
        # sommets communs des faces lisses soudés avant le calcul des normales
        bmesh.ops.remove_doubles(bm, verts=list({v for f in bm.faces if f.smooth for v in f.verts}), dist=1e-4)
        cote = cotes[m]
        uv, copies = deplier(bm, b.inst, cote)
        img = peindre(bm, uv, copies, cote, bvh, z0)
        bi = bpy.data.images.new('%s_%d' % (nom, m), cote, cote, alpha=False)
        bi.pixels.foreach_set(np.dstack([img, np.ones((cote, cote))]).astype(np.float32).ravel()); bi.file_format = 'PNG'; bi.pack()
        mat = bpy.data.materials.new('%s_mat%d' % (nom, m)); mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
        it = mat.node_tree.nodes.new('ShaderNodeTexImage'); it.image = bi
        mat.node_tree.links.new(it.outputs['Color'], bsdf.inputs['Base Color']); mats.append(mat)
        bm.verts.index_update(); base = len(V); V += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            F.append([base + v.index for v in f.verts]); S.append(f.smooth); MI.append(m); uvs.append(uv[f.index])
    rot = Matrix.Rotation(-math.pi / 2, 3, 'Z')   # avant +X -> -Y (glTF +Z)
    me = bpy.data.meshes.new(nom); me.from_pydata([rot @ v for v in V], [], F)
    assert len(me.polygons) == len(F)
    lay = me.uv_layers.new(name='UVMap')
    for p, u, s, mi in zip(me.polygons, uvs, S, MI):
        p.use_smooth = s; p.material_index = mi
        for li, c in zip(p.loop_indices, u):
            lay.data[li].uv = c
    for mat in mats: me.materials.append(mat)
    for p, mi in zip(me.polygons, MI): p.material_index = mi
    ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob)
    ao = R.armature()
    R.lier(ob, ao, {'Racine': range(len(me.vertices))})
    R.action_repos(ao)
    print(nom, 'triangles', sum(len(f) - 2 for f in F))
    R.exporter(os.path.join(DOS, nom + '.glb'))


if 'feu' not in R.ZI:
    raise SystemExit('zone feu absente')
fabriquer('char_v3', [caisse(), train()], 0.0, (512, 256))
fabriquer('char_tourelle_v3', [tourelle()], H_PIVOT, (256,))
