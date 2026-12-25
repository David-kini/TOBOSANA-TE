#!/usr/bin/env python3
"""Fabrique les contenus téléchargeables de MAKILA PSP (missions, cartes, personnages, véhicules...).

  contenus.py verifier                contrôle toutes les sources, n'écrit rien
  contenus.py construire SORTIE       (--essais : même ceux marqués « essai ») écrit le dossier à mettre en ligne : catalog.json et, à côté, tous les fichiers (ID-VERSION-NOM)

Sources : PSP/contenus/sources/<catégorie>/<id>/contenu.json et ses fichiers. Mode d'emploi : PSP/contenus/LISEZMOI.md.
Une version déjà publiée ne change jamais : si un fichier a changé, l'outil demande d'augmenter « version ».
Il refuse ce que le jeu refuserait (mêmes limites que src/contenu.c et src/mission_dl.c)."""
import datetime, hashlib, json, os, re, struct, sys, zlib
from PIL import Image

PSP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SOURCES = os.path.join(PSP, 'contenus', 'sources')
TYPES = 'mission carte personnage vehicule arme ressource'.split()
MAX_CARTE, MAX_FICHIERS, MAX_CONTENUS, MAX_JSON = 22 << 20, 24, 48, 98304
CLIMATS = 'beau couvert mabila foret plaine ruines apres_pluie goma collines lac'.split()
NOMS_JEU = ['Merveille', 'Junior', 'Grâce', 'Sgt Makwala', 'Joel', 'Kalume', 'Bahati', 'Tshibangu', 'Mwamba', 'FARDC', 'Espoir', 'Lubuaku', 'Ebembe', 'Chafu', 'Lemba', 'Zobalazo']

class Faute(Exception): pass
def exiger(ok, *m):
    if not ok: raise Faute(' '.join(str(x) for x in m))
def sha(b): return hashlib.sha256(b).hexdigest()
def police():   # caractères que la police du jeu sait dessiner
    t = open(os.path.join(PSP, 'src', 'police_hud.h'), encoding='utf-8').read(); return {chr(int(c)) for c in re.search(r'police_codes\[POLICE_NB\] = \{([^}]*)\}', t)[1].split(',')}
POLICE = police()
def texte(t, octets, quoi):
    faux = sorted(set(t) - POLICE); exiger(not faux, quoi, ': caractères absents de la police du jeu', faux); exiger(len(t.encode()) < octets, quoi, f': trop long ({len(t.encode())} octets, {octets - 1} au plus)')
def bilingue(d, cle, octets, oblig=True):
    v = d.get(cle) or {}; exiger(v.get('fr') or not oblig, cle, ': texte français absent')
    for l in ('fr', 'ln'): texte(v.get(l, ''), octets, f'{cle} ({l})')
    return {k: v[k] for k in ('fr', 'ln') if v.get(k)}
def version(v):
    m = re.fullmatch(r'(\d{1,2})\.(\d{1,3})', v or ''); exiger(m, 'version', repr(v), ': attendu « 1.0 »'); return int(m[1]) * 1000 + int(m[2])
def identifiant(i): exiger(re.fullmatch(r'[a-z0-9_]{1,31}', i or ''), 'id', repr(i), ': minuscules, chiffres et _ seulement, 31 au plus'); return i

def entete_mkm(b):
    exiger(b[:4] in (b'MKM2', b'MKM3'), 'modèle .mkm illisible'); return b[:4], *struct.unpack_from('<4I', b, 4)
def controle_mkw(nom, b):   # parcourt la carte en entier comme le fait monde_charger
    exiger(len(b) <= MAX_CARTE, nom, ': carte trop lourde pour la mémoire de la PSP (22 Mo au plus)'); v = b[:4]; exiger(v in (b'MKW2', b'MKW3', b'MKW4'), nom, ': pas une carte .mkw'); o = 4
    def u(n=1):
        nonlocal o; r = struct.unpack_from('<%dI' % n, b, o); o += 4 * n; return r if n > 1 else r[0]
    try:
        nm = u(); u(3); n = u(); v4 = v == b'MKW4'
        if v4: u(2)
        o += 4 * n * n + ((n - 1) ** 2 if v4 else 0)
        for _ in range(u()): w, h, niv, _d = struct.unpack_from('<4H', b, o); o += 1032 + sum((w >> l) * (h >> l) for l in range(niv))
        for _ in range(nm):
            nsv, nsi, ng = struct.unpack_from('<HHI', b, o + 16); o += 24 + (8 if v4 else 0) + 24 * nsv + 2 * (nsi + (nsi & 1))
            for _ in range(ng): m, k = u(2); o += 4 + 12 * k if v != b'MKW2' and m & 0x80000000 else 24 * k
        for t in (16, 28, 12): k = u(); o += t * k   # horizon, boîtes, cercles
        k = u(); pts = [struct.unpack_from('<I', b, o + 16 * i)[0] for i in range(k)]; o += 16 * k
    except struct.error: raise Faute(nom, ': carte incomplète')
    exiger(o == len(b), nom, ': carte abîmée (taille inattendue)'); exiger(0 in pts, nom, ": la carte n'a pas de point de départ")

def controle_mission(t):
    """Mêmes règles que dl_ligne() dans src/mission_dl.c."""
    ls = t.split('\n'); exiger(ls[0].strip() == 'MAKILA-MISSION 1', 'première ligne : MAKILA-MISSION 1'); etapes = []; carte = None; noms = []; rep = civ = al = app = 0; titre = depart = False
    def nom(n, i):
        if n in NOMS_JEU or n in noms: return
        exiger(len(noms) < 6 and len(n.encode()) < 24, i, ': au plus 6 noms nouveaux, 23 octets chacun'); noms.append(n)
    def ici(i, *p): exiger(all(-160 <= x <= 160 for x in p), i, ': position hors de la carte')
    def bil(i, s, n):
        for p in s.split('|', 1): texte(p.strip(), n, i)
        exiger(s.split('|')[0].strip(), i, ': texte français absent')
    exiger(len(ls) <= 400, '400 lignes au plus')
    for n, l in enumerate(ls[1:], 2):
        i = f'ligne {n}'; l = l.strip(); exiger(len(l.encode()) < 298, i, ': trop longue')
        if not l or l[0] == '#': continue
        k, _, s = l.partition(' '); s = s.strip(); w = s.split()
        try:
            if k == 'carte': carte = s
            elif k == 'feux': pass
            elif k == 'climat': exiger(s in CLIMATS, i, ': climat parmi', ', '.join(CLIMATS))
            elif k == 'lieu': texte(s, 64, i)
            elif k in ('titre', 'fin'): bil(i, s, 64); titre |= k == 'titre'
            elif k == 'depart': x, z, a = map(float, w); ici(i, x, z); exiger(abs(a) <= 7, i, ': cap en radians'); depart = True
            elif k == 'arme': b, r, g = map(int, w); exiger(0 <= b <= 30 and 0 <= r <= 300 and 0 <= g <= 6, i, ': balles 0-30, réserve 0-300, grenades 0-6')
            elif k == 'perdus_max': exiger(1 <= int(s) <= 14, i, ': 1 à 14')
            elif k == 'civil':
                exiger(w[0] in ('homme', 'femme', 'garcon', 'vendeuse', 'fillette'), i, ': modèle inconnu'); ici(i, float(w[1]), float(w[2])); exiger(re.fullmatch(r'abri|debout|suivre([1-9]\d?)?', w[3]), i, ': abri, debout ou suivreN'); civ += 1
                if len(w) > 4: nom(' '.join(w[4:]), i)
            elif k == 'allie':
                ici(i, float(w[0]), float(w[1])); exiger(w[2] in ('suivre', 'garde'), i, ': suivre ou garde'); al += 1
                if len(w) > 3: nom(' '.join(w[3:]), i)
            elif k == 'etape':
                if w[0] == 'tenir': exiger(5 <= float(w[1]) <= 600, i, ': 5 à 600 secondes')
                elif w[0] in ('atteindre', 'escorter'): x, z, r = map(float, w[1:4]); ici(i, x, z); exiger(2 <= r <= 30, i, ': rayon 2 à 30 m')
                else: exiger(w[0] == 'eliminer', i, ': étape inconnue')
                etapes.append({'t': w[0], 'm23': 0, 'obj': 0, 'dit': 0, 'n': n})
            else:
                exiger(etapes, i, ': une étape doit être ouverte avant cette ligne'); e = etapes[-1]
                if k == 'objectif': bil(i, s, 112); exiger(not e['dit'], i, ": l'objectif s'écrit avant les répliques"); exiger(all(len(p.strip().encode()) < 80 for p in s.split('|')), i, ': objectif trop long'); rep += 1; e['obj'] = 1
                elif k == 'dit':
                    q, _, r = s.partition(' : '); exiger(r, i, ': dit Nom : texte | lingala'); q == 'Patrick' or nom(q, i); bil(i, r, 112); rep += 1; e['dit'] += 1; exiger(e['dit'] <= 6, i, ': 6 répliques par étape au plus')
                elif k == 'm23': ici(i, float(w[0]), float(w[1])); exiger(set(w[2:]) <= {'alerte', 'machette'}, i, ': alerte et/ou machette'); app += 1; e['m23'] += 1
                elif k == 'vague': t_, m, x, z = float(w[0]), int(w[1]), float(w[2]), float(w[3]); ici(i, x, z); exiger(0 <= t_ <= 600 and 1 <= m <= 8, i, ': secondes 0-600, 1 à 8 combattants'); app += 1; e['m23'] += 1; exiger(e['t'] != 'tenir' or t_ < float(ls[e['n'] - 1].split()[2]), i, ": vague après la fin de l'étape")
                else: exiger(False, i, ': mot inconnu', k)
        except (ValueError, IndexError): raise Faute(i, ': valeur absente ou illisible :', l)
    exiger(titre and depart and carte and etapes, 'il faut titre, carte, depart et au moins une étape'); exiger(len(etapes) <= 12 and civ <= 14 and al <= 6 and app <= 40 and rep <= 48, 'au plus 12 étapes, 14 habitants, 6 alliés, 40 apparitions, 48 textes')
    for e in etapes: exiger(e['obj'], f"ligne {e['n']} : étape sans objectif"); exiger(e['t'] != 'eliminer' or e['m23'], f"ligne {e['n']} : rien à éliminer")
    return carte

def vignette(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; k = min(w / 2, h); im = im.crop((int(w / 2 - k), int(h / 2 - k / 2), int(w / 2 + k), int(h / 2 + k / 2))).resize((128, 64), Image.LANCZOS).quantize(256, method=Image.MEDIANCUT)
    pal = (im.getpalette() + [0] * 768)[:768]; return b'VIGN' + b''.join(bytes(pal[3 * i:3 * i + 3]) + b'\xff' for i in range(256)) + im.tobytes()

def lire(chemin):
    d = json.load(open(chemin, encoding='utf-8')); base = os.path.dirname(chemin); i = identifiant(d.get('id')); exiger(d.get('type') in TYPES, 'type inconnu'); version(d.get('version')); version(d.get('jeu_min'))
    exiger(d.get('licences'), 'champ « licences » absent : origine et licence de chaque élément'); r = {'d': d, 'id': i, 'fichiers': []}
    nom, desc, raison = bilingue(d, 'nom', 64), bilingue(d, 'description', 240), bilingue(d, 'raison', 96, False)
    for f in d['fichiers']:
        exiger(re.fullmatch(r'[A-Za-z0-9_.-]{1,47}', f['nom']) and '..' not in f['nom'], 'nom de fichier', f['nom']); p = os.path.normpath(os.path.join(base, f.get('source', f['nom']))); exiger(os.path.isfile(p), 'fichier absent :', p); b = open(p, 'rb').read(); exiger(b, f['nom'], ': vide')
        if f['nom'].endswith('.mkw'): controle_mkw(f['nom'], b)
        elif f['nom'].endswith('.mkm'): entete_mkm(b)
        elif not re.search(r'\.(dat|bin|raw)$', f['nom']): raise Faute(f['nom'], ': seuls .mkw .mkm .dat .bin .raw sont lus par le jeu')
        r['fichiers'].append((f['nom'], b))
    exiger(1 <= len(r['fichiers']) <= MAX_FICHIERS and len({n for n, _ in r['fichiers']}) == len(r['fichiers']), f'1 à {MAX_FICHIERS} fichiers, noms différents'); par = dict(r['fichiers'])
    for x in d.get('remplace', []):
        exiger(re.fullmatch(r'data/[A-Za-z0-9_.-]+\.mkm', x['base']) and x['fichier'] in par, 'remplace :', x); o = open(os.path.join(PSP, x['base']), 'rb').read(); a, b = entete_mkm(o), entete_mkm(par[x['fichier']])
        exiger(a[0] == b[0] and a[2:4] == b[2:4], x['fichier'], ": squelette ou animations différents de", x['base']); exiger(len(par[x['fichier']]) <= len(o) * 1.3, x['fichier'], ": plus de 1,3 fois l'original (mémoire de la PSP)")
    if i.startswith('ville_'):   # ville du jeu : le jeu la cherche sous le nom qu'elle a dans data/
        v = i[6:]; exiger(d['type'] == 'carte' and f'{v}.mkw' in par and set(par) <= {f'{v}.mkw', f'{v}_feux.bin', f'{v}_voies.bin'}, f'une ville contient {v}.mkw et, au plus, {v}_feux.bin et {v}_voies.bin')
    r['carte'] = None
    if d['type'] == 'mission': exiger(d.get('entree') in par, 'entree : nom du fichier de mission'); r['carte'] = controle_mission(par[d['entree']].decode('utf-8'))
    for q in d.get('dependances', []): identifiant(q['id']); version(q['min'])
    exiger(len(d.get('dependances', [])) <= 4, '4 dépendances au plus'); r['image'] = vignette(os.path.join(base, d['image'])) if d.get('image') else None; r.update(nom=nom, desc=desc, raison=raison); return r

def voyage(b):   # les fichiers qui gagnent plus d'un dixième voyagent compressés (zlib) ; le jeu les décompresse et contrôle les deux empreintes
    z = zlib.compress(b, 9); return z if len(z) < len(b) * .9 else None

def main():
    essais = '--essais' in sys.argv; sys.argv = [x for x in sys.argv if x != '--essais']; exiger(len(sys.argv) in (2, 3) and sys.argv[1] in ('verifier', 'construire') and (sys.argv[1] == 'verifier') == (len(sys.argv) == 2), __doc__); tous = {}
    for r, _, fs in sorted(os.walk(SOURCES)):
        if 'contenu.json' in fs:
            try: c = lire(os.path.join(r, 'contenu.json'))
            except Faute as e: raise Faute(os.path.relpath(r, SOURCES), ':', *e.args)
            exiger(c['id'] not in tous, 'id en double', c['id']); tous[c['id']] = c
    exiger(tous, 'aucune source'); exiger(len(tous) <= MAX_CONTENUS, f'{MAX_CONTENUS} contenus au plus')
    for c in tous.values():
        d = c['d']; fich = {n for n, _ in c['fichiers']}
        for q in d.get('dependances', []): exiger(q['id'] in tous, c['id'], ': dépendance inconnue', q['id']); exiger(version(tous[q['id']]['d']['version']) >= version(q['min']), c['id'], ': version trop récente demandée pour', q['id']); fich |= {n for n, _ in tous[q['id']]['fichiers']}
        exiger(not c['carte'] or c['carte'] in fich, c['id'], ': la carte', c['carte'], "n'est ni dans le contenu ni dans ses dépendances")
        t = d.get('condition', {}).get('terminer'); exiger(not t or t in tous, c['id'], ': condition inconnue', t)
        def tourne(i, vus): exiger(i not in vus, 'dépendances en boucle :', i); [tourne(q['id'], vus | {i}) for q in tous[i]['d'].get('dependances', [])]
        tourne(c['id'], frozenset())
    if sys.argv[1] == 'verifier': print(len(tous), 'contenus corrects'); return
    S = sys.argv[2]; cat = []; ecrits = []
    for c in tous.values():
        if c['d'].get('essai') and not essais: continue   # pas prêt à être publié (licence à confirmer...)
        d = c['d']; rel = f"{c['id']}-{d['version']}"; fs = []; recu = 0   # une Release GitHub n'a pas de dossiers : tout est dans le nom
        for n, b in c['fichiers']:
            z = voyage(b); e = {'nom': n, 'taille': len(b), 'sha256': sha(b), 'url': f'{rel}-{n}' + ('.z' if z else '')}; recu += len(z or b)
            if z: e['compresse'] = {'taille': len(z), 'sha256': sha(z)}
            fs.append((e, z or b))
        m = {'format': 1, 'id': c['id'], 'type': d['type'], 'version': d['version'], 'jeu_min': d['jeu_min'], 'ordre': d.get('ordre', 999), 'nom': c['nom'], 'description': c['desc'], 'taille': recu, 'place': sum(len(b) for _, b in c['fichiers']), 'dependances': d.get('dependances', []),
             'fichiers': [e for e, _ in fs], 'licences': d['licences']}
        if d.get('entree'): m['entree'] = d['entree']
        if d.get('remplace'): m['remplace'] = d['remplace']
        mb = (json.dumps(m, ensure_ascii=False, indent=1) + '\n').encode(); exiger(len(mb) < MAX_JSON, c['id'], ': manifeste trop gros'); sorties = [(e['url'], b) for e, b in fs] + [(f'{rel}-manifest.json', mb)] + ([(f'{rel}-vignette.bin', c['image'])] if c['image'] else [])
        for p, b in sorties:
            q = os.path.join(S, p); exiger(not os.path.exists(q) or open(q, 'rb').read() == b, p, ': déjà publié et différent. Augmentez « version » dans contenu.json.'); ecrits.append((q, b))
        w = lambda n, b: {'url': f'{rel}-{n}', 'taille': len(b), 'sha256': sha(b)}
        e = {'id': c['id'], 'type': d['type'], 'ordre': m['ordre'], 'nom': c['nom'], 'description': c['desc'], 'version': d['version'], 'jeu_min': d['jeu_min'], 'taille': m['taille'], 'place': m['place'], 'manifeste': w('manifest.json', mb), 'dependances': m['dependances'], 'acces': d.get('acces', 'gratuit'), 'actif': d.get('actif', True)}
        exiger(e['acces'] in ('gratuit', 'progression', 'supplement'), c['id'], ': acces inconnu')
        if c['image']: e['image'] = w('vignette.bin', c['image'])
        if d.get('condition'): e['condition'] = d['condition']
        if c['raison']: e['raison'] = c['raison']
        cat.append(e)
    cat.sort(key=lambda e: (e['ordre'], e['id'])); cb = (json.dumps({'format': 1, 'date': datetime.date.today().strftime('%d/%m/%Y'), 'contenus': cat}, ensure_ascii=False, indent=1) + '\n').encode(); exiger(len(cb) < MAX_JSON, 'catalogue trop gros')
    for q, b in ecrits + [(os.path.join(S, 'catalog.json'), cb)]:   # le catalogue en dernier : il ne montre que des fichiers déjà là
        os.makedirs(os.path.dirname(q), exist_ok=True); open(q + '.tmp', 'wb').write(b); os.replace(q + '.tmp', q)
    print(len(cat), 'contenus,', sum(len(b) for _, b in ecrits) >> 10, 'Ko dans', S)

if __name__ == '__main__':
    try: main()
    except Faute as e: print('ERREUR :', ' '.join(str(x) for x in e.args), file=sys.stderr); sys.exit(1)
