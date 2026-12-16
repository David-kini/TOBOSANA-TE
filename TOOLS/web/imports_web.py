#!/usr/bin/env python3
"""Version navigateur : réglages d'import des textures plus légers, appliqués à une COPIE du projet.

Le projet d'origine n'est jamais modifié (les versions PC et Android gardent leurs textures 1k-2k).
Dans la copie :
  - textures 3D : taille max 512 px (couleur) ou 256 px (relief, rugosité : *_nor*, *_normal*, *_arm*, *_orm*, *_rough*),
    compressées pour la carte graphique (VRAM) ;
  - images des menus (ASSETS/ui) : 1280 px max, compression WebP avec perte.
  - personnages : animations à 15 images/s.
Usage : python3 imports_web.py /chemin/de/la/copie
"""
import os, re, sys

racine = sys.argv[1]
SECOND = re.compile(r'(_nor|_normal|_arm|_orm|_rough|_metal)', re.I)
n = 0
for dossier, _, fichiers in os.walk(racine):
    if '/.godot' in dossier or '/.git' in dossier:
        continue
    for f in fichiers:
        if not f.endswith('.import'):
            continue
        p = os.path.join(dossier, f)
        s = open(p, encoding='utf-8').read()
        if 'importer="scene"' in s and '/characters/' in p:
            # personnages : animations échantillonnées à 15 images/s au lieu de 30 (deux fois moins de données)
            s2 = re.sub(r'(?m)^animation/fps=.*$', 'animation/fps=15', s)
            if s2 != s:
                open(p, 'w', encoding='utf-8').write(s2)
                n += 1
            continue
        if 'importer="texture"' not in s:
            continue
        rel = os.path.relpath(p, racine).replace(os.sep, '/')
        if rel.startswith('ASSETS/ui/'):
            taille, mode = 1280, 1
        elif rel.startswith('ASSETS/fonts/'):
            continue
        else:
            taille, mode = (256 if SECOND.search(f) else 512), 2
        s2 = re.sub(r'(?m)^process/size_limit=.*$', 'process/size_limit=%d' % taille, s)
        s2 = re.sub(r'(?m)^compress/mode=.*$', 'compress/mode=%d' % mode, s2)
        if mode == 1:
            s2 = re.sub(r'(?m)^compress/lossy_quality=.*$', 'compress/lossy_quality=0.8', s2)
        if mode == 2:
            s2 = re.sub(r'(?m)^mipmaps/generate=.*$', 'mipmaps/generate=true', s2)
        if s2 != s:
            open(p, 'w', encoding='utf-8').write(s2)
            n += 1
print('%d réglages de textures allégés' % n)
