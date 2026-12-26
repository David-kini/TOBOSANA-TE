"""grands_terrains.py DOSSIER : lit terrain_<n>.txt (jeu compilé avec -DTEST_ARENE) et écrit src/grands_terrains.h :
  terrain de chaque ville quand plus de deux équipes jouent : un cercle de 44 m autour du terrain de duel, 3 jeux de 4 départs éloignés qui se voient le moins possible."""
import functools, itertools, math, os, re, sys
from multiprocessing import Pool
from terrains import Carte, VILLES, PSP
D = sys.argv[1] if len(sys.argv) > 1 else '.'; R = 44
duels = [tuple(map(int, m)) for m in re.findall(r'", \d+, (-?\d+), (-?\d+), 30', open(os.path.join(PSP, 'src/villes_en_ligne.h'), encoding='utf8').read())]

def ville(v):
    c = Carte(f'{D}/terrain_{v}.txt'); vue = functools.lru_cache(None)(c.vue); best = None; dx, dz = duels[v]
    for cx, cz in itertools.product(range(dx - 20, dx + 21, 10), range(dz - 20, dz + 21, 10)):
        if not c.libre(cx, cz, 0) or max(abs(cx), abs(cz)) + R > 150: continue
        pied = c.chemins(cx, cz, lambda x, z: math.hypot(x - cx, z - cz) < R); pos = {}
        for t in range(0, 360, 10):
            for r in (38, 35, 32, 29):
                a = tuple(2 * round(k / 2) for k in (cx + r * math.cos(math.radians(t)), cz + r * math.sin(math.radians(t))))
                if c.libre(*a) and c.case(*a) in pied: pos[t] = a; break
        jeux = []
        for t in range(0, 90, 10):   # quatre départs à peu près à angle droit
            choix = [[pos[(t + 90 * k + d) % 360] for d in (0, 10, -10, 20, -20) if (t + 90 * k + d) % 360 in pos] for k in range(4)]
            for z in itertools.product(*choix):
                p = list(itertools.combinations(z, 2)); m = min(math.dist(a, b) for a, b in p)
                if m >= 34: jeux.append((sum(vue(min(q), max(q)) for q in p), -m, z))
        jeux.sort(); pris = []
        for j in jeux:   # trois jeux bien différents
            if all(sum(min(math.dist(a, b) for b in p[2]) for a in j[2]) > 24 for p in pris): pris.append(j)
            if len(pris) == 3: break
        if len(pris) < 3: continue
        n = sum(j[0] for j in pris) - len(pied) / 300 + math.dist((cx, cz), (dx, dz)) / 40
        if best is None or n < best[0]: best = (n, cx, cz, [j[2] for j in pris], [j[0] for j in pris], len(pied))
    return best

if __name__ == '__main__':
    with Pool(4) as p: res = p.map(ville, range(len(VILLES)), 1)
    out = '/* écrit par outils/essais_salle/grands_terrains.py : ne pas modifier à la main */\nstatic const struct { float x, z, r, depart[3][4][2]; } li_grands[] = {   /* plus de deux équipes, dans l\'ordre de li_villes : centre, rayon, 3 jeux de 4 départs */\n'
    for (nom, _), b in zip(VILLES, res):
        print(nom, 'centre', b[1:3], 'paires qui se voient (sur 6)', b[4], 'cases', b[5])
        out += '\t{%d, %d, %d, {%s}},   /* %s */\n' % (b[1], b[2], R, ', '.join('{%s}' % ', '.join('{%d, %d}' % a for a in j) for j in b[3]), nom)
    open(os.path.join(PSP, 'src/grands_terrains.h'), 'w', encoding='utf8').write(out + '};\n')
