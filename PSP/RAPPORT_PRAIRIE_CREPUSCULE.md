# Prairie au crépuscule (petite zone à part)

Demande de dev, 27/12/2026 : créer pour la PSP la zone d'une image de référence (prairie d'herbes hautes, crépuscule rose, vallée dans la brume), jouable avec Patrick, sans chars ni soldats, avec la meilleure qualité graphique possible, puis : « construis une petite zone ».

La zone est un programme à part (`PSP/prairie/`), avec son propre EBOOT. Le code du jeu MAKILA n'est pas modifié : `perso.c`, `hud.c`, `son.c`, `gu_base.c` et `callbacks.c` sont relus tels quels depuis `PSP/src`.

## Ce qu'on y trouve

- Un plateau d'environ 10 400 m² (132 x 92 m), où Patrick marche, court, s'accroupit et lève son arme. Il peut descendre de 6 m dans la pente pour regarder la vallée. Il glisse le long du bord, sans tomber.
- 152 000 touffes d'herbe calculées brin par brin, dont des plaques de grands brins dorés qui prennent le dernier soleil, comme sur l'image. La puce graphique anime le vent elle-même. L'herbe s'écarte sur le passage de Patrick, garde sa trace quelques secondes et se couche si elle le cache à la caméra.
- La lumière de l'image : bandes dorées sur les bosses, creux vert sombre, zone d'herbe sèche à droite, premier plan dans l'ombre. L'ombre de Patrick s'allonge vers l'est.
- Autour : colline boisée, immeubles lointains, montagnes, falaise de craie et sa forêt, 900 arbres dans une mer de brume, soleil voilé à l'ouest.
- Étincelles, poussière rousse, bancs de brume qui dérivent, lueur du soir, bords de l'image assombris.
- Une ouverture de 8 secondes depuis le point de vue de l'image, trois vues de caméra, un menu pause avec les réglages de l'herbe et de la lueur.

Les couleurs ont été relevées dans l'image de référence, zone par zone (`outils/essais/mesures.py`). Aucun fichier ni logo de cette image n'est utilisé. Aucun crédit de génération 3D n'a été dépensé.

## Mesures (émulateur PPSSPP, sans écran)

| | |
|---|---|
| Images par seconde | 60 partout où Patrick est passé |
| Triangles par image | 22 000 au bord, 50 000 à 63 400 au milieu |
| Appels de dessin | 85 à 230 |
| Mémoire vidéo libre | 57 Ko |
| Taille du dossier | 27 Mo |

Essais faits : quatre longues marches jusqu'aux bords (nord, est, sud, ouest), deux courses jusqu'au bout de la pente (nord, ouest), huit points de vue au bord, marche, course, accroupi, arme levée, trois vues, rotation de la caméra, menu pause, rendu logiciel exact de la PSP à cinq endroits.

## Pas testé

- Ni vraie PSP, ni téléphone de dev. Estimation, pas une mesure : 25 à 30 images par seconde sur une vraie PSP-2000 avec l'herbe normale. Le mode automatique allège alors l'herbe.
- L'horloge du jeu ralentit avec PPSSPP : le compteur d'images et le mode automatique ne voient pas un téléphone trop lent. Il faut choisir « Herbe : légère » à la main.
- Les bruits de pas n'ont pas été écoutés.
- PSP-1000 impossible : la zone a besoin de 52 Mo.

## Refaire la zone

Dans `PSP/prairie/outils`, avec Python (numpy, Pillow) et le module Blender `bpy` pour les fichiers `*_blender.py` :

1. `herbe_blender.py` puis `herbe_atlas.py` : images des touffes. `sol_blender.py` puis `sol_tex.py` : sol.
2. `placer.py DATA ATLAS SOL` : `herbe.bin` et `terrain.bin`. Le plan est dans `carte.py` (relief, bord, zones, lumière).
3. `decor_blender.py` pour les plans `loin`, `milieu` et `proche` ; `arbres_blender.py`, `arbres_images.py`, `arbres_places.py` ; puis `decor_images.py` : `decor.bin`. La brume et le ciel se règlent dans ce dernier fichier, sans refaire les calculs de Blender.
4. `effets_tex.py`, `sons.py`, `icones.py`.
5. `make` dans `PSP/prairie/src`.
6. `livrer.sh SORTIE.zip` : le dossier `MAKILA_PRAIRIE` prêt à copier dans `PSP/GAME`.

Les calculs de Blender demandent `bpy` et les arbres de Poly Haven. Leurs résultats sont gardés dans le projet, hors du dépôt : `/mnt/project-files/psp/prairie_crepuscule/sources/rendus_blender.tar.xz` (62 Mo : `decor/`, `herbe/`, `sol/`). Avec eux, pour changer la brume, le ciel ou les couleurs du lointain : `decor_images.py DOSSIER/decor ../data/decor.bin`, environ une minute ; pour changer l'herbe ou le relief : `placer.py ../data DOSSIER/herbe/atlas.bin DOSSIER/sol/sol.bin`.

## Essayer sans téléphone

`outils/essais/` : `captures.sh`, `video.sh` et `mesures.py`, avec PPSSPPHeadless et `ppsspp_headless_prairie.patch` (celui de `PSP/outils`, plus `MK_ECHELLE` et `MK_ANISO` pour la netteté du téléphone).

Fichier d'essai facultatif `essai.cfg`, à côté de l'EBOOT : `pos x z cap`, `cam x y z cap tangage angle`, `vue n`, `stats 1`, `journal 1`, `qualite f`, `geste NOM`.

## Pièges

- Le tri des touffes se fait par bloc et seulement quand la caméra se déplace : ne pas ajouter de touffes qui dépassent de leur bloc de plus de 8 m.
- La lueur du soir s'ajoute à l'image : autour du soleil, garder le ciel peint sous (215, 170, 125), sinon il vire au jaune vert.
- Les appels de dessin directs (`perso.c`) ont besoin de `sceGumUpdateMatrix()` avant.
- Une touffe est une image plate : vue par la tranche, elle ressemble à un bâton ; couchée, à une planche. `herbe.c` efface donc les touffes proches vues par la tranche et le pied de celles qui se couchent.
- Les bandes d'herbe lointaines doivent faire face au centre du plateau, sinon on les voit par la tranche (motif de grillage).
