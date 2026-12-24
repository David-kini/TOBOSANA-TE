"""terrains.py DOSSIER : lit terrain_<n>.txt (jeu compilé avec -DTEST_ARENE) et écrit
  src/villes_en_ligne.h   terrain de duel de chaque ville : le cercle qui offre le plus de départs opposés sans vue directe, avec des obstacles au milieu ;
  data/goma_voies.bin     passages ouverts de chaque case de 2 m de Goma (160 x 160 octets, 2 cases par octet) : chemins des M23 dans la défense (les 5 quartiers sont dans src/salle.c)."""
import sys, math, os
D = sys.argv[1] if len(sys.argv) > 1 else '.'; ICI = os.path.dirname(os.path.abspath(__file__)); PSP = os.path.join(ICI, '..', '..')
VILLES = [('GOMA', 11), ('KIVUNDA', 1), ('MABILA', 5), ('MABILA EN RUINES', 9), ('CAMPS DE DÉPLACÉS', 10), ('PINGA', 12), ('RIVE DU LAC', 13)]
VOIS = [(1, 0), (-1, 0), (0, 1), (0, -1)]

class Carte:
    def __init__(s, f):
        L = open(f, encoding='utf8').read().split('\n'); assert 'FIN' in L[-3:], f
        s.g = [[int(c, 16) for c in l] for l in L[1:161]]; s.B = []; s.T = {}
        for l in L[161:]:
            if l.startswith('B '): s.B.append(tuple(map(float, l.split()[1:])))
            if l.startswith('T '): x, z, n = map(int, l.split()[1:]); s.T[x, z] = n
        s.hautes = [b for b in s.B if b[6] >= 1.5]
    def case(s, x, z): return round(x / 2) + 80, round(z / 2) + 80
    def libre(s, x, z, m=1):
        i, j = s.case(x, z)
        return all(0 <= i + a < 160 and 0 <= j + b < 160 and s.g[j + b][i + a] for a in range(-m, m + 1) for b in range(-m, m + 1))
    def vue(s, a, b):
        for cx, cz, hx, hz, c, si, h in s.hautes:
            if abs(cx - (a[0] + b[0]) / 2) > 45 or abs(cz - (a[1] + b[1]) / 2) > 45: continue
            t0, t1, ok = 0, 1, True
            loc = lambda p: ((p[0] - cx) * c - (p[1] - cz) * si, (p[0] - cx) * si + (p[1] - cz) * c)
            p, q = loc(a), loc(b)
            for k, H in ((0, hx), (1, hz)):
                d = q[k] - p[k]
                if abs(d) < 1e-6:
                    if abs(p[k]) > H: ok = False; break
                    continue
                u, v = sorted(((-H - p[k]) / d, (H - p[k]) / d)); t0 = max(t0, u); t1 = min(t1, v)
            if ok and t0 < t1: return False
        return True
    def chemins(s, x, z, dedans=lambda x, z: True):
        """distance à pied (en cases) depuis (x, z)"""
        dep = s.case(x, z); dist = {dep: 0}; file = [dep]
        for i, j in file:
            for q, (a, b) in enumerate(VOIS):
                n = (i + a, j + b)
                if s.g[j][i] >> q & 1 and n not in dist and dedans((n[0] - 80) * 2, (n[1] - 80) * 2): dist[n] = dist[i, j] + 1; file.append(n)
        return dist

def duel(c, R=30):
    best = None
    for cx in range(-120, 121, 5):
        for cz in range(-120, 121, 5):
            if not c.libre(cx, cz, 0): continue
            ob = sum(1 for b in c.B if math.hypot(b[0] - cx, b[1] - cz) < 24); P = []
            tr = sum(n for (x, z), n in c.T.items() if math.hypot(x - cx, z - cz) < 24)
            if ob + tr < 3: continue
            atteint = c.chemins(cx, cz, lambda x, z: math.hypot(x - cx, z - cz) < R)
            if len(atteint) < 420: continue      # terrain coupé en deux ou trop encombré
            for t in range(0, 180, 6):
                for r in (24, 22, 20):
                    a = tuple(2 * round(v / 2) for v in (cx + r * math.cos(math.radians(t)), cz + r * math.sin(math.radians(t)))); b = (2 * cx - a[0], 2 * cz - a[1]); b = tuple(2 * round(v / 2) for v in b)
                    if c.libre(*a) and c.libre(*b) and c.case(*a) in atteint and c.case(*b) in atteint and (not c.vue(a, b)): P.append((t, a, b)); break
            if len(P) < 5:                        # carte ouverte (forêt, tentes) : départs éloignés, même s'ils se voient
                for t in range(0, 180, 12):
                    a = tuple(2 * round(v / 2) for v in (cx + 26 * math.cos(math.radians(t)), cz + 26 * math.sin(math.radians(t)))); b = tuple(2 * round(v / 2) for v in (2 * cx - a[0], 2 * cz - a[1]))
                    if c.libre(*a) and c.libre(*b) and c.case(*a) in atteint and c.case(*b) in atteint and all(abs(t - u[0]) > 6 for u in P): P.append((t, a, b, 1))
            caches = sum(1 for p in P if len(p) == 3)
            if len(P) < 5: continue
            m = sum(1 for b in c.hautes if b[2] > 1.2 and b[3] > 1.2 and math.hypot(b[0] - cx, b[1] - cz) < 28)   # maisons : on se bat dans la ville, pas dans un champ
            n = min(caches, 10) * 2 + min(m, 9) * 3 + min(ob + tr * 0.5, 14) * 0.5 - math.hypot(cx, cz) / 30
            if best is None or n > best[0]: best = (n, cx, cz, P, ob, tr, caches, m)
    n, cx, cz, P, ob, tr, caches, m = best
    P.sort(key=lambda p: (len(p), p[0])); src = P if caches < 5 else P[:caches]
    ch = [src[int(k * len(src) / 5)] for k in range(5)]; ch = [ch[i] for i in (0, 2, 4, 1, 3)]
    return cx, cz, R, [(p[1], p[2]) for p in ch], dict(obstacles=ob, troncs=tr, departs_caches=caches, maisons=m)

if __name__ == '__main__':
    out = '/* écrit par outils/essais_salle/terrains.py : ne pas modifier à la main */\nstatic const VilleLigne li_villes[] = {   /* nom, mission de la campagne qui se passe là, centre et rayon du terrain de duel, 5 paires de départs */\n'
    goma = None
    for v, (nom, mission) in enumerate(VILLES):
        c = Carte(f'{D}/terrain_{v}.txt')
        if v == 0:
            goma = c; cx, cz, R = -110, -5, 30; P = [((-90, 4), (-130, -14)), ((-110, 16), (-110, -28)), ((-126, 10), (-94, -20)), ((-96, 12), (-124, -22)), ((-118, 16), (-102, -26))]; info = 'terrain déjà essayé'
        else: cx, cz, R, P, info = duel(c)
        print(nom, cx, cz, info, P)
        out += '\t{"%s", %d, %d, %d, %d, {%s}},\n' % (nom, mission, cx, cz, R, ', '.join('{{%d, %d}, {%d, %d}}' % (*a, *b) for a, b in P))
    open(os.path.join(PSP, 'src/villes_en_ligne.h'), 'w', encoding='utf8').write(out + '};\n')
    o = bytearray()
    for j in range(160):
        for i in range(0, 160, 2): o.append(goma.g[j][i] | goma.g[j][i + 1] << 4)
    open(os.path.join(PSP, 'data/goma_voies.bin'), 'wb').write(o)
