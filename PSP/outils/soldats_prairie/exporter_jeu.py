"""Soldats de la prairie pour les missions du jeu PSP (27/12) -> data/soldats.bin
Neuf allures (3 FARDC, 3 M23, 3 « terroristes » du même camp M23), quatre distances, deux armes en main (AK, machette), gestes communs.
Même squelette de 54 os que les autres soldats du jeu (coupe.c et les scènes ne changent pas) ; seuls 21 os sont écrits dans les gestes, les doigts suivent la main.
Sommets de 16 à 22 octets (poids 8 bits, uv et position 16 bits, normale 8 bits) en bandes ; textures partagées entre les allures.
Usage : exporter_jeu.py gestes.npz sortie.bin   (données : TRAV/psp et SRC/anim.npz, voir prairie/outils/persos/commun.py)"""
import sys, os, struct, time
ICI = os.path.dirname(os.path.abspath(__file__)); PR = os.path.abspath(os.path.join(ICI, '..', '..', 'prairie', 'outils', 'persos')); sys.path[:0] = [PR, os.path.dirname(PR)]
import numpy as np, bpy
from PIL import Image, ImageFilter
from exporter import *
import exporter as EX
LIE = A['lie']; H54 = {n: i for i, n in enumerate(NOMS)}; ARME = H54['Arme']; IA = A['P0'][ARME]
GESTES_OS = [ARME] + I                                       # os écrits dans les gestes : l'arme puis les 20 os du corps
COULEURS = 256; T_HAUT, T_AUTRE, T_TETE = 512, 256, int(os.environ.get('TETE', '256')); T_LOIN = 256
CORPS = ['fardc', 'm23', 'cagoule', 'keffieh', 'lunettes']
ALLURES = [('beret_noir', 1, 'fardc', 'fardc_1'), ('beret_bleu', 1, 'fardc', 'fardc_2'), ('casquette', 1, 'fardc', 'fardc_3'), ('beret_rouge', 0, 'm23', 'm23_1'), ('beret_vert', 0, 'm23', 'm23_2'), ('keffieh_rouge', 0, 'm23', 'm23_3'),
           ('cagoule', 0, 'cagoule', 'cagoule'), ('keffieh', 0, 'keffieh', 'keffieh'), ('lunettes', 0, 'lunettes', 'lunettes')]      # nom, camp (1 FARDC, 0 M23), corps, tête
#          près   moyen  loin  silhouette
CIBLE = {'haut': (None, 900, 480, 170), 'gilet': (None, 330, 170, 60), 'bas': (None, 620, 360, 140), 'tete': (None, 560, 260, 90), 'ak': (None, 230, 110, 40), 'machette': (None, 130, 60, 24)}
def fusion(d): v = np.arange(20); [v.__setitem__(OS.index(a), OS.index(b)) for a, b in d.items()]; return v
F_LOIN = fusion({'LeftShoulder': 'UpperChest', 'RightShoulder': 'UpperChest', 'LeftHand': 'LeftLowerArm', 'RightHand': 'RightLowerArm'})      # de loin, moins d'os : moins de calculs
F_SIL = fusion({'LeftShoulder': 'UpperChest', 'RightShoulder': 'UpperChest', 'LeftHand': 'LeftLowerArm', 'RightHand': 'RightLowerArm', 'LeftFoot': 'LeftLowerLeg', 'RightFoot': 'RightLowerLeg', 'Spine': 'Hips', 'Chest': 'UpperChest', 'Neck': 'Head'})
S20 = P0[I] @ np.linalg.inv(LIE[I]); TEX = []; PIECES = []


def texture(img, cote, nom, peau=False, niveaux=None):
    """range une texture et rend son numéro ; img : PIL"""
    im = np.asarray(img.convert('RGB'), float) / 255; im = np.concatenate([im, np.ones((*im.shape[:2], 1))], -1)
    while im.shape[0] > cote: im = psptex.reduire(im)
    n = niveaux or {512: 5, 256: 5, 128: 4, 64: 3}[cote]; nv = psptex.niveaux(im, n); px = np.concatenate([x.reshape(-1, 4) for x in nv[:2]])
    if peau: r, g, b = px[:, 0] + 1e-4, px[:, 1], px[:, 2]; k = (g / r > .42) & (g / r < .80) & (b < g) & ((r - b) / r > .34) & (r > .10); q = int(np.clip(1.7 * len(px) / max(k.sum(), 1), 1, 14)); px = np.concatenate([px, np.repeat(px[k], q, 0)])      # la peau compte davantage dans les 256 couleurs
    TEX.append((nom, nv, psptex.palette(px, COULEURS, 16))); return len(TEX) - 1


def drapeau_dos(img):
    """le drapeau de la RDC cousu dans le dos des FARDC, au-dessus de l'inscription (dev, 26/12 : « soldats FARDC professionnels avec drapeau dans le dos »).
    Dans l'image du gilet, le dos est couché : le haut du corps est à droite, la gauche du soldat en haut. L'inscription descend de 7 cm, juste au-dessus des deux poches."""
    im = np.asarray(img.convert('RGB'), float).copy(); k = im.shape[0] / 1024; r = lambda *v: [round(x * k) for x in v]
    y0, y1, x0, x1 = r(741, 1004, 199, 297); mot = im[y0:y1, x0:x1].copy(); a, b, c, d, bas = r(724, 1020, 196, 316, 144)
    t = im[a:b, bas:c]; t = np.concatenate([t[:, ::-1], t, t[:, ::-1]], 1)[:, :d - c]; u = np.linspace(0, 1, d - c)[None, :, None] ** 3; im[a:b, c:d] = t * (1 - u) + im[a:b, d:d + 1] * u      # tissu uni à la place de l'inscription
    e = round(69 * k); im[y0:y1, x0 - e:x1 - e] = mot; X0, X1, Y0, Y1 = r(232, 354, 790, 954); m = max(1, round(5 * k)); o = np.zeros(im.shape[:2]); o[Y0 - m:Y1 + m, X0 - m:X1 + m] = 255
    f = Image.open(os.path.join(D, '..', 'mat', 'drapeau.png')).convert('RGB').rotate(-90, expand=True).resize((X1 - X0, Y1 - Y0), Image.LANCZOS)
    im *= (1 - .45 * np.asarray(Image.fromarray(o.astype(np.uint8)).filter(ImageFilter.GaussianBlur(m * .8)), float) / 255)[..., None]; im[Y0:Y1, X0:X1] = np.asarray(f, float) * .90      # ombre autour de l'écusson
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))


def en_repos(P, N, Q, S=None):
    """de la pose de modelage à la pose de repos du squelette : inverse exact du mélange d'os, avec les poids arrondis du fichier"""
    M = np.einsum('nb,bij->nij', Q / 128., S20 if S is None else S); R = np.linalg.inv(M); return np.einsum('nij,nj->ni', R[:, :3, :3], P) + R[:, :3, 3], unit(np.einsum('nij,nj->ni', R[:, :3, :3], N))


def piece(nom, P, N, W, F, U, tex, fus=None, autres=None):
    """découpe un maillage en morceaux de 8 os au plus et les range ; rend leurs numéros. W : 20 os, ou None pour une arme (P, N dans son repère) ;
    autres : os en plus après les 20, (matrices de la pose de modelage, numéros) : visage_cri.py"""
    if W is None:
        g = LIE[ARME]; p = P[F.reshape(-1)] @ g[:3, :3].T + g[:3, 3]; n = N.reshape(-1, 3) @ g[:3, :3].T; Q = np.zeros((len(p), 21), int); Q[:, 20] = 128; num = I + [ARME]
    else:
        if fus is not None: V = np.zeros_like(W); np.add.at(V.T, fus, W.T); W = V
        q = poids8(W); fp = F.reshape(-1); p, n = en_repos(P[fp], N[fp] if N.ndim == 2 else N.reshape(-1, 3), q[fp], None if autres is None else np.concatenate([S20, autres[0]])); Q = np.c_[q[fp], np.zeros(len(fp), int)]; num = I + (autres[1] if autres else []) + [ARME]
    u = np.clip(np.round(U.reshape(-1, 2) * 32768), 0, 32767).astype(int); p = np.clip(np.round(p / ECH * 32768), -32767, 32767).astype(int); n = np.clip(np.round(n * 127), -127, 127).astype(int)
    S, inv = np.unique(np.c_[Q, u, n, p], axis=0, return_inverse=True); T = inv.reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; r = []
    for g, os_ in morceaux(T, S[:, :Q.shape[1]]):
        t = T[g]; ids, rg = [], {}; b = bandes(t)
        for k in b:
            if k not in rg: rg[k] = len(ids); ids.append(k)
        v = S[ids]; nw = max(2, (len(os_) + 1) // 2 * 2); w = np.zeros((len(v), nw), np.uint8); w[:, :len(os_)] = v[:, os_]; assert (w.sum(1) == 128).all()
        s = np.zeros(len(v), np.dtype([('w', 'u1', nw), ('u', '<i2', 2), ('n', 'i1', 4), ('p', '<i2', 3)])); s['w'] = w; s['u'] = v[:, -8:-6]; s['n'][:, :3] = v[:, -6:-3]; s['p'] = v[:, -3:]
        PIECES.append((nom, [num[o] for o in os_], nw, s, np.array([rg[k] for k in b], '<u2'), len(g), tex)); r.append(len(PIECES) - 1)
    return r


def arme(nom, d):
    q = np.load(D + 'arme_%s.npz' % nom); P, F, U = q['P'], q['F'], q['U'].copy(); U[..., 1] = 1 - U[..., 1]; c = CIBLE[nom][d]
    if c and len(F) > c: P, F, U = alleger(P, F, c, None, U)
    return P, angles_francs(P, F, 46), F, U


def allure(m, ips):
    """vitesse d'un geste de marche ou de course (m/s) : recul du pied posé par rapport au bassin"""
    v = []
    for c in ('Left', 'Right'):
        p = m[:, H54[c + 'Toes'], :3, 3]; q = m[:, H54[c + 'Foot'], :3, 3]; y = np.minimum(p[:, 1], q[:, 1] - .06); d = -(np.roll(p[:, 2], -1) - p[:, 2]) * ips; k = (y < y.min() + .018) & (np.roll(y, -1) < y.min() + .018); v += d[k].tolist()
    return float(np.median(v))


def assembler(L):
    """réunit des maillages (P, N, W, F, U)"""
    k = 0; R = [[], [], [], [], []]
    for P, N, W, F, U in L: [R[i].append(x) for i, x in enumerate((P, N, W, F + k, U))]; k += len(P)
    return [np.concatenate(x) for x in R]


def ecrire_formes(f):
    """les textures puis les morceaux ; rend les deux positions de fin"""
    for nom, nv, pal in TEX: psptex.ecrire_t8(f, nv, pal, 1., .010)
    n1 = f.tell()
    for nom, os_, nw, s, ix, tri, tex in PIECES:
        f.write(struct.pack('<8B5Hh', *(os_ + [0] * 8)[:8], len(os_), nw, len(s), len(ix), tri, tex))
        for o in (s.tobytes(), ix.tobytes()): f.write(o + b'\0' * (-len(o) % 4))
    return n1, f.tell()


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); GE = np.load(sys.argv[1]); allures = {a[0]: [[] for _ in range(4)] for a in ALLURES}
    def donner(corps, d, r, arm, tete=None): [allures[a[0]][d].extend((k, arm) for k in r) for a in ALLURES if (corps is None or a[2] == corps) and (tete is None or a[3] == tete)]
    # ---- armes : la même texture à toutes les distances
    for k, n in enumerate(('ak', 'machette')):
        t = texture(Image.open(D + 'arme_%s.png' % n), 256, n, niveaux=4)
        for d in range(4): P, N, F, U = arme(n, d); donner(None, d, piece(n, P, N, None, F, U, t), k + 1)
    # ---- images de loin : un atlas par corps (veste au-dessus, gilet et pantalon dessous), un seul pour toutes les têtes
    TETES = [a[3] for a in ALLURES]; at = Image.new('RGB', (256, 256)); [at.paste(Image.open(D + 'tete_%s.png' % n).convert('RGB').resize((64, 64), Image.BOX), (i % 4 * 64, i // 4 * 64)) for i, n in enumerate(TETES)]; t_tetes = texture(at.crop((0, 0, 256, 256)), 256, 'tetes_loin', True, 3)
    for c in CORPS:
        E = {s: lire(s, c) for s in ('haut', 'gilet', 'bas')}; dire(c, 'lu', round(time.time() - t0))
        if c == 'fardc': E['gilet'].img = drapeau_dos(E['gilet'].img)
        im = {s: texture(E[s].img, T_HAUT if s == 'haut' else T_AUTRE, s + '_' + c) for s in E}
        at = Image.new('RGB', (256, 256)); at.paste(E['haut'].img.resize((256, 128), Image.BOX), (0, 0)); at.paste(E['gilet'].img.resize((128, 128), Image.BOX), (0, 128)); at.paste(E['bas'].img.resize((128, 128), Image.BOX), (128, 128)); loin = texture(at, T_LOIN, 'loin_' + c, niveaux=4); zone = {'haut': (0, 0, 1, .5), 'gilet': (0, .5, .5, .5), 'bas': (.5, .5, .5, .5)}
        for s, e in E.items():                                 # de près : les mains à part (poignée et garde-main pour le fusil, poing et main relâchée pour la machette)
            P, N, W, F, U = finesse(e, None)
            if e.mains:
                k = np.ones(len(F), bool); k[:len(e.F)] = ~np.any([m[2] for m in e.mains], 0); F, U = F[k], U[k]
                for a, l in ((1, (0, 2)), (2, (1, 3))): donner(c, 0, piece('mains_' + c, *assembler([(e.mains[j][0], e.mains[j][1], e.W, e.F[e.mains[j][2]], e.U[e.mains[j][2]]) for j in l]), im[s]), a)
            donner(c, 0, piece(s + '_' + c, P, N, W, F, U, im[s]), 0); donner(c, 1, piece(s + '_' + c, *finesse(e, CIBLE[s][1]), im[s]), 0)
        for d, f in ((2, F_LOIN), (3, F_SIL)):
            L = []
            for s, e in E.items(): P, N, W, F, U = finesse(e, CIBLE[s][d]); z = zone[s]; L.append((P, N, W, F, np.clip(U, .01, .99) * [z[2], z[3]] + [z[0], z[1]]))
            donner(c, d, piece('corps_' + c, *assembler(L), loin, f), 0)
    for i, n in enumerate(TETES):
        e = lire('tete', n); t = texture(e.img, T_TETE, 'tete_' + n, True)
        for d in range(4): P, N, W, F, U = finesse(e, CIBLE['tete'][d]); donner(None, d, piece('tete_' + n, P, N, W, F, U if d < 2 else (np.clip(U, .02, .98) + [i % 4, i // 4]) / 4, t if d < 2 else t_tetes, None if d < 2 else F_SIL if d == 3 else None), 0, n)
    # ---- fichier
    rang = np.array([GESTES_OS.index(H54[OS[VERS[i]]]) if n != 'Arme' else 0 for i, n in enumerate(NOMS)], np.uint8); noms = [str(n) for n in GE['clips']]
    with open(sys.argv[2], 'wb') as f:
        f.write(b'SOL1' + struct.pack('<5If', len(TEX), len(PIECES), len(ALLURES), len(noms), len(GESTES_OS), ECH) + rang.tobytes() + b'\0' * 14); n0 = f.tell()
        n1, n2 = ecrire_formes(f)
        for nom, camp, c, t in ALLURES:
            f.write(struct.pack('<16sI', nom.encode(), camp))
            for l in allures[nom]: f.write(struct.pack('<I', len(l)) + b''.join(struct.pack('<2H', k, a) for k, a in l))
        IL = np.linalg.inv(LIE[GESTES_OS]); n3 = f.tell()
        for n in noms: m = GE['m_' + n][:, GESTES_OS] @ IL; ips, bo = GE['i_' + n]; v = allure(GE['m_' + n], round(ips)) if 'marche' in n or 'course' in n else 0; f.write(struct.pack('<16s4H', n.encode(), len(m), int(round(ips)), int(bo), int(v * 1000)) + m[:, :, :3].astype('<f4').tobytes()); v and dire(n, 'vitesse naturelle %.2f m/s' % v)
        dire('soldats.bin', f.tell(), 'octets : textures', n1 - n0, 'maillages', n2 - n1, 'gestes', f.tell() - n3)
    for a in ALLURES:
        r = []
        for d in range(4): l = [k for k, m in allures[a[0]][d] if m in (0, 1)]; r.append('%d morceaux %d tri %d os' % (len(l), sum(PIECES[k][5] for k in l), sum(len(PIECES[k][1]) for k in l)))
        dire(a[0], ' | '.join(r))
    dire('%.0f s' % (time.time() - t0))
