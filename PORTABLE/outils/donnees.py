#!/usr/bin/env python3
"""donnees.py DOSSIER_JEU SORTIE : prépare les données de la version portable à partir de celles de la PSP.
DOSSIER_JEU : dossier MAKILA/data de la version PSP complète (lu, jamais modifié). Chaque fichier est compressé (gzip) ou, pour les musiques, encodé en MP3.
SORTIE/liste.json : version, ordre de démarrage, et pour chaque fichier [taille, empreinte des cartes, nom publié, octets à recevoir].
outils/laisses.txt : anciens modèles que le jeu garde comme solution de repli et n'ouvre jamais quand les nouveaux sont là ; ils restent dans le dépôt et ne voyagent pas.
outils/demarrage.txt : fichiers ouverts avant le menu, dans l'ordre."""
import gzip, hashlib, json, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PSP = os.path.join(ICI, '..', 'PSP')
LIVRE = {'1c9c514ff6b2fd6cac54d9226b886ee4b3837528e5986899c8246f4f405adbcc': 'mission_014.dat',
         'd62651dc593733bb0c826fa6416d811b2a28c279711fac662adf83f661e42951': 'patrouille_est.dat',
         '56083a34bbf3393f7b714e2f8e12d7fe1a6d46b3561fca8bf0bbbdc552858bec': 'pack03.mkw'}   # la carte du quartier est (src/contenu_port.c)


def empreinte(d):
    """La même que contenu_empreinte (PSP/src/contenu.c) : deux joueurs doivent avoir la même carte."""
    n, r = len(d), 2166136261 ^ len(d)
    for i in range(256):
        p = n * i // 256
        for b in d[p:p + 256]:
            r = (r ^ b) * 16777619 & 0xffffffff
    return r or 1


def publier(a):
    chemin, n, sortie = a
    ext = os.path.splitext(n)[1]
    d = open(chemin, 'rb').read()
    if n.startswith('musique'):
        o = n + '.mp3'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', '22050', '-ac', '1', '-i', chemin,
                        '-c:a', 'libmp3lame', '-b:a', '64k', os.path.join(sortie, o)], check=True)
    elif ext == '.jpg':
        o = n
        open(os.path.join(sortie, o), 'wb').write(d)
    else:   # pas « .gz » : l'outil d'Android enlève cette extension
        o = n + '.z'
        open(os.path.join(sortie, o), 'wb').write(gzip.compress(d, 9, mtime=0))
    return 'data/' + n, [len(d), empreinte(d) if ext == '.mkw' else 0, o, os.path.getsize(os.path.join(sortie, o))]


def main():
    src, sortie = sys.argv[1:3]
    laisses = set(open(os.path.join(ICI, 'outils', 'laisses.txt')).read().split())
    os.makedirs(sortie, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        fichiers = {n: os.path.join(src, n) for n in os.listdir(src)
                    if n.endswith(('.mkm', '.mkw', '.bin')) and n not in ('logo.bin', 'menu_fond.bin', 'photo_feu.bin')}
        for h, n in LIVRE.items():
            fichiers[n] = os.path.join(src, 'livre', h)
        subprocess.run([sys.executable, os.path.join(ICI, 'outils', 'police_hd.py'), tmp], check=True)

        def image(im, nom, l):   # images d'origine des menus, recadrées comme dans PSP/outils/logo_psp.py et PS2/outils/images_ps2.py
            l = min(l, im.width * 2)
            im.resize((l, round(l * 272 / 480)), Image.LANCZOS).save(os.path.join(tmp, nom), quality=86)
        m = os.path.join(PSP, 'monde')
        im = Image.open(os.path.join(m, 'affiche_guerre_rdc.png')).convert('RGB')
        image(im.crop((0, int(im.height * .06), im.width, im.height)), 'menu_fond.jpg', 1280)
        image(Image.open(os.path.join(m, 'photo_village_feu.png')).convert('RGB'), 'photo_feu.jpg', 1600)
        im = Image.open(os.path.join(m, 'logo_makila_affiche.jpg')).convert('RGB')
        y = int(im.height * 300 / 1402)
        image(im.crop((0, y, im.width, y + int(im.width * 272 / 480))), 'logo.jpg', 1600)
        fichiers.update({n: os.path.join(tmp, n) for n in os.listdir(tmp)})

        noms = sorted(n for n in fichiers if n not in laisses)
        with ProcessPoolExecutor(4) as e:
            liste = dict(e.map(publier, [(fichiers[n], n, sortie) for n in noms]))
    publies = {v[2] for v in liste.values()}
    for n in os.listdir(sortie):   # restes d'une version précédente
        if n.endswith(('.z', '.mp3', '.jpg')) and n not in publies:
            os.remove(os.path.join(sortie, n))
    d = os.path.join(ICI, 'outils', 'demarrage.txt')
    demarrage = [n for n in open(d).read().split() if n in liste] if os.path.exists(d) else []
    h = hashlib.sha256()
    for v in liste.values():
        h.update(open(os.path.join(sortie, v[2]), 'rb').read())
    json.dump({'version': h.hexdigest()[:10], 'demarrage': demarrage, 'fichiers': liste}, open(os.path.join(sortie, 'liste.json'), 'w'), separators=(',', ':'))
    print(len(liste), 'fichiers,', round(sum(v[3] for v in liste.values()) / 1e6, 1), 'Mo ; au démarrage', round(sum(liste[n][3] for n in demarrage) / 1e6, 1), 'Mo ; laissés', len(fichiers) - len(noms))


if __name__ == '__main__':
    main()
