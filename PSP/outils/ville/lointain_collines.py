"""lointain_collines.py : data/VILLAGE_loin.bin, le décor sans collision autour d'un village (lu par src/lointain.c, comme celui de Goma) :
   - panorama : collines habitées calculées dans Blender (panorama_blender.py, VILLE=...), nuages, 8 images centrées sur la caméra
   - campagne proche : de 160 à 620 m, le terrain continue celui de la carte (hauteurs du bord lues dans la carte), avec champs, haies, arbres, bananiers et maisons
   Usage : lointain_collines.py VILLAGE CARTE.mkw SORTIE.bin"""
import sys, os, struct, math, random
import numpy as np
from PIL import Image, ImageDraw
import lointain as L; from lointain import *
import relief
VILLE, CARTE, OUT = sys.argv[1:4]; LI = relief.LIEUX[VILLE]; ALT = relief.altitude(VILLE); L.SOL = np.array(LI['soleil']) / np.linalg.norm(LI['soleil']); R = random.Random(8); VIL = os.path.join(os.path.dirname(DST), 'village')
with open(CARTE, 'rb') as f: f.read(4); nm, X0, Z0, PAS, N = struct.unpack('<I3fI', f.read(20)); f.read(8); H = np.frombuffer(f.read(4 * N * N), '<f4').reshape(N, N)
E = -X0; LAC = LI.get('lac'); FORET = LI['foret'] > .9; NBM, NBA = LI.get('campagne', (230, 1300))
def carte(x, z): u, v = min(N - 1, max(0, (x - X0) / PAS)), min(N - 1, max(0, (z - Z0) / PAS)); i, j = min(N - 2, int(u)), min(N - 2, int(v)); a, b = u - i, v - j; return float((H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b)
def cible(x, z):
    """relief du panorama ; ailleurs qu'à Kivunda, adouci : les vraies pentes sont dans le panorama, ici de petites buttes suffisent"""
    a = float(ALT(x, z)); b = LI['base'] if not LAC else LAC[0] + 6; return a if VILLE == 'kivunda' else b + 15 * math.tanh((a - b) / 15) if a > b else a
def haut(x, z):
    m = max(abs(x), abs(z)); b = carte(x, z)
    if LAC and m > E: b = max(b, LAC[0] - 3)
    if m <= E: return b
    if m > E + 460: return 6.0                                                  # vu d'en haut (hélicoptère) : pas de bande de ciel sous le panorama
    t = min(1, (m - E) / 260); t = t * t * (3 - 2 * t); return b * (1 - t) + (cible(x, z)) * t
def normale(x, z, e=6): n = np.array([haut(x - e, z) - haut(x + e, z), 2 * e, haut(x, z - e) - haut(x, z + e)]); return n / np.linalg.norm(n)
def champs():
    """parcelles, sillons, haies, terre rouge : carreau de 256 points répété tous les 150 m"""
    T = 256; g = np.random.default_rng(4); n = 30; P = g.random((n, 2)) * T; yy, xx = np.mgrid[0:T, 0:T].astype(np.float32); w1 = (bruit(T, T, 22, g) - .5) * 26; w2 = (bruit(T, T, 22, g) - .5) * 26; d = np.stack([np.hypot((xx + w1 - p[0] + T / 2) % T - T / 2, (yy + w2 - p[1] + T / 2) % T - T / 2) for p in P]); o = np.sort(d, 0); k = d.argmin(0); bord = o[1] - o[0]
    if FORET: g_ = np.random.default_rng(9); q = bruit(T, T, 26, g_)[..., None]; im = (np.array([66, 88, 36]) * q + np.array([104, 118, 52]) * (1 - q)) * (.75 + .5 * bruit(T, T, 3, g_))[..., None]; return np.concatenate([np.clip(im * 1.2, 0, 255), np.full((T, T, 1), 255.)], -1)   # clairières herbues, pas de parcelles
    pal = np.array([(96, 124, 44), (122, 142, 56), (76, 104, 38), (150, 152, 74), (112, 132, 48), (174, 104, 64), (84, 112, 40), (134, 146, 62)], np.float32)[g.integers(0, 8, n)] * g.uniform(.88, 1.1, (n, 1)); an = g.uniform(0, np.pi, n); im = pal[k] * (1 + .10 * np.sin((xx * np.cos(an[k]) + yy * np.sin(an[k])) * 2 * np.pi / 7))[..., None] * (.80 + .4 * bruit(T, T, 3, g))[..., None] * (.86 + .28 * bruit(T, T, 30, g))[..., None]
    h = np.clip((4.2 - bord) / 2.5, 0, 1)[..., None] * (bruit(T, T, 9, g) > .40)[..., None]; im = im * (1 - h) + np.array([48, 74, 28]) * (.7 + .6 * bruit(T, T, 2, g))[..., None] * h; return np.concatenate([np.clip(im * 1.25, 0, 255), np.full((T, T, 1), 255.)], -1)
def atlas():
    """arbres entiers (cime photographiée sur un tronc), bananier, jacaranda ; murs et toits des maisons"""
    A = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); s = Image.open(VIL + '/arbres.png').convert('RGBA'); g = random.Random(2)
    def arbre(x, y, boite, l, h, hc, br):
        c = Image.new('RGBA', (l * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(c); cx = l; d.polygon([(cx - 7, h * 2), (cx + 8, h * 2), (cx + 4, h * .8), (cx - 4, h * .8)], fill=(*br, 255)); [d.line([(cx, h * 1.3), (cx + q * l * .55, h * .75)], fill=(*br, 255), width=5) for q in (-1, .9)]
        f = s.crop(boite).resize((l * 2, int(hc * 2)), Image.LANCZOS); c.alpha_composite(f, (0, 0)); A.alpha_composite(c.resize((l, h), Image.BOX), (x, y))
    arbre(0, 0, (0, 0, 192, 192), 128, 128, 104, (84, 66, 48)); arbre(128, 0, (192, 0, 384, 192), 128, 128, 100, (96, 78, 58)); arbre(256, 0, (0, 192, 192, 384), 128, 128, 98, (90, 74, 56)); arbre(384, 0, (192, 192, 384, 384), 128, 128, 96, (120, 104, 88))
    p = s.crop((0, 384, 256, 480)).resize((92, 34), Image.LANCZOS)              # bananier : palmes en éventail
    for q in (200, 168, 146, 122, 96, 66, 40, 14, -16): t = p.rotate(q, expand=True, center=None); a = math.radians(q); A.alpha_composite(t, (int(64 + math.cos(a) * 34 - t.width / 2), int(178 - math.sin(a) * 34 - t.height / 2)))
    ImageDraw.Draw(A).rectangle((60, 178, 68, 255), fill=(98, 104, 52, 255)); A.alpha_composite(s.crop((256, 384, 512, 512)), (128, 128))
    for n, x in (('brique', 0), ('mur', 128), ('tole_rouille', 256), ('tole', 384)): A.paste(Image.open(DST + '/%s.png' % n).convert('RGBA').resize((128, 128), Image.LANCZOS), (x, 256))
    A.paste(Image.open(DST + '/ouvertures.png').convert('RGBA').resize((128, 128), Image.LANCZOS), (0, 384)); a = np.asarray(A).copy(); m = a[..., 3] < 8; a[m, :3] = (52, 84, 30); return a
def mur(x0, y0, cible=(214, 196, 160)): return cible
def eau():
    T = 128; g = np.random.default_rng(3); yy, xx = np.mgrid[0:T, 0:T] * 2 * np.pi / T; v = sum(np.sin(k * yy + a * xx + f) / k ** .5 for k, a, f in ((3, 1, .3), (5, -1, 1.7), (8, 2, 4.0), (13, -2, 2.2), (17, 3, 5.1))); return np.concatenate([np.clip(np.array([88, 112, 122]) * (1 + .055 * v)[..., None], 0, 255), np.full((T, T, 1), 255.)], -1)
tc = tex(champs(), 4, 0); ta = tex(atlas(), 4, 1)
# ---------------------------------------------------------------- terrain : pas de 10 m au bord de la carte, 40 m au loin
def terrain():
    a = [E + 10 * i for i in range(5)] + [E + 60, E + 85, E + 115, E + 150, E + 190, E + 235, E + 290, E + 360, E + 450]; X = [-v for v in a[::-1]] + [float(v) for v in np.arange(-E + 10, E, 10)] + a; par = {}; cache = {}
    def som(x, z):
        if (x, z) not in cache:
            m = max(abs(x), abs(z)); n = normale(x, z); c = np.array([198, 200, 186]) * (.86 + .28 * br(x, z, 7, 3)); k = max(0, 1 - (m - E) / 26); c = c * (1 - k) + np.array([176, 186, 150]) * k; c = c * (1 - (.52 if FORET else .22) * min(1, max(0, (m - E - 30) / 260))) * ((.94, 1, .92) if FORET else (1, 1, 1)); cache[x, z] = (x / 150, z / 150, ab(ecl(c, n)), x, haut(x, z) - (.03 if m <= E else 0), z)
        return cache[x, z]
    for i in range(len(X) - 1):
        for j in range(len(X) - 1):
            x0, x1, z0, z1 = X[i], X[i + 1], X[j], X[j + 1]
            if min(x0, z0) >= -E and max(x1, z1) <= E: continue
            q = [som(x0, z1), som(x1, z1), som(x1, z0), som(x0, z0)]; k = int(math.floor(math.atan2(z0 + z1, x0 + x1) / (math.pi / 4))); par.setdefault(k, []).extend([q[0], q[1], q[2], q[0], q[2], q[3]])
    for S in par.values(): lot(tc, 1, S)
def lac():
    """nappe d'eau au loin, un peu sous celle du jeu (qui n'est dessinée qu'à 130 m autour du joueur)"""
    te = tex(eau(), 4, 0); y = LAC[0] - .22; X = [-E - 1700, -E - 700, -E - 300, -E - 100] + list(np.arange(-E, E + 1, 40)) + [E + 100, E + 300, E + 700, E + 1700]; Z = list(np.arange(64, E + 1, 24)) + [E + 40, E + 120, E + 300, E + 700, E + 1700]; W = lambda x, z: (x / 46, z / 46, ab((225, 230, 235)), x, y, z)
    for i in range(len(X) - 1):
        S = []
        for j in range(len(Z) - 1): q = [W(X[i], Z[j + 1]), W(X[i + 1], Z[j + 1]), W(X[i + 1], Z[j]), W(X[i], Z[j])]; S += [q[0], q[1], q[2], q[0], q[2], q[3]]
        lot(te, 1, S)
cel = {}
def quad(S, q, uv, c, n=None):
    q = [np.array(p, float) for p in q]
    if n is None: n = np.cross(q[1] - q[0], q[2] - q[0]); n = n / max(1e-9, np.linalg.norm(n))
    k = ab(ecl(c, n)); u0, v0, u1, v1 = [v / 512 for v in uv]; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; S += [(*U[i], k, *q[i]) for i in (0, 1, 2, 0, 2, 3)]
def peupler(nbm, nba):
    pris = []; nb = na = 0
    for _ in range(40000):
        if nb >= nbm and na >= nba: break
        d = E + 6 + 400 * R.random() ** 1.7; a = R.uniform(0, 2 * math.pi); q = max(abs(math.cos(a)), abs(math.sin(a))); x, z = math.cos(a) / q * d, math.sin(a) / q * d; S = cel.setdefault(int(math.floor(math.atan2(z, x) / (math.pi / 5))), []); y = haut(x, z); dens = br(x, z, 11, 9) - (.5 if FORET else 0)
        if LAC and y < LAC[0] + .7: continue
        if nb < nbm and R.random() < .3:
            if d < E + 22 or dens < (.46 if not FORET else .12) or any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 15 ** 2 for p in pris): continue
            pris.append((x, z)); nb += 1; w, l, h, hf = R.uniform(7, 11), R.uniform(5.5, 7.5), R.uniform(2.7, 3.1), R.uniform(1.1, 1.6); th = math.atan2(x, z) + R.choice([0, math.pi / 2, math.pi]) + R.uniform(-.3, .3); cs, sn = math.cos(th), math.sin(th); P = lambda u, v, k: (x + u * cs + v * sn, y + k, z - u * sn + v * cs); brq = R.random() < .6; m = (2, 258, 126, 320) if brq else (130, 258, 254, 320); c = R.choice([(255, 236, 214), (240, 214, 190)]) if brq else R.choice([(236, 222, 186), (222, 190, 144), (206, 214, 206), (238, 232, 216)]); b = .7
            for W, F in ((w, lambda u, k, e=0: P(u, l / 2 + e, k)), (l, lambda u, k, e=0: P(w / 2 + e, -u, k)), (w, lambda u, k, e=0: P(-u, -l / 2 - e, k)), (l, lambda u, k, e=0: P(-w / 2 - e, u, k))):
                quad(S, [F(-W / 2, -2.5), F(W / 2, -2.5), F(W / 2, h), F(-W / 2, h)], m, c)
                if W == w and d < E + 200: [quad(S, [F(u - q_, k0, .12), F(u + q_, k0, .12), F(u + q_, k1, .12), F(u - q_, k1, .12)], (134, 262, 140, 268), cc) for u, q_, k0, k1, cc in ((0, .5, 0, 2.1, (78, 54, 38)), (-w * .3, .5, 1.0, 2.0, (44, 48, 54)), (w * .3, .5, 1.0, 2.0, (44, 48, 54)))]
            t = (258, 258, 382, 382) if R.random() < .6 else (386, 258, 510, 382)
            for s in (1, -1): quad(S, [P(-s * (w / 2 + b), s * (l / 2 + b), h - .25), P(s * (w / 2 + b), s * (l / 2 + b), h - .25), P(s * (w / 2 + b), 0, h + hf), P(-s * (w / 2 + b), 0, h + hf)], t, (250, 246, 240)); quad(S, [P(s * w / 2, s * l / 2, h), P(s * w / 2, -s * l / 2, h), P(s * w / 2, 0, h + hf), P(s * w / 2, 0, h + hf)], m, c)
        elif na < nba:
            if dens > .60 and R.random() < .6 or any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 5.5 ** 2 for p in pris): continue
            pris.append((x, z)); na += 1; g = R.random(); case, s = ((0, 128), R.uniform(3.6, 5.2)) if g < .20 else ((384, 0), R.uniform(8, 10)) if g < .225 else ((128 * R.randrange(3), 0), R.uniform(6.5, 11.5)) if g < .84 else (None, R.uniform(3, 6)); lu = R.uniform(.78, 1.08); a0 = R.uniform(0, 3.14)
            uv, l_, h_ = ((case[0] + 2, case[1] + 2, case[0] + 126, case[1] + 127), s, s) if case else ((130, 130, 382, 254), s * 1.7, s * .85)
            for k in range(2):
                b = a0 + k * 1.571; dx, dz = math.cos(b) * l_ / 2, math.sin(b) * l_ / 2; q = [(x - dx, y - .4, z - dz), (x + dx, y - .4, z + dz), (x + dx, y + h_, z + dz), (x - dx, y + h_, z - dz)]; c1, c0 = ab([v * lu for v in (255, 255, 236)]), ab([v * lu * .62 for v in (240, 248, 224)]); u0, v0, u1, v1 = [v / 512 for v in uv]; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; C = (c0, c0, c1, c1); S += [(*U[i], C[i], *q[i]) for i in (0, 1, 2, 0, 2, 3)]
    print('campagne : %d maisons, %d arbres' % (nb, na))
p = panorama('pano_%s.npy' % VILLE); 
def boucher(p):
    """bas de l'image resté vide (la caméra du calcul est basse) : la dernière couleur du sol est prolongée, puis fondue"""
    p = p.copy(); H_ = p.shape[0]
    for x in range(p.shape[1]):
        o = np.nonzero(p[H_ // 2:, x, 3] > 250)[0]
        if len(o) and o[-1] + H_ // 2 < H_ - 1: k = o[-1] + H_ // 2; p[k + 1:, x] = p[max(0, k - 4):k, x].mean(0); p[k + 1:, x, 3] = 255
    return p
p = boucher(p); poser_panorama(p); terrain(); peupler(NBM, NBA)
if LAC: lac()
for S in cel.values(): lot(ta, 1, S)
ecrire(OUT)
