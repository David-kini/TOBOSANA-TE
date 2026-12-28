# Prairie au crépuscule (petite zone à part)

Demandes de dev, 27/12/2026 :

1. dans la nuit : créer pour la PSP la zone d'une image de référence (prairie d'herbes hautes, crépuscule rose, vallée dans la brume), jouable avec Patrick, sans chars ni soldats, avec la meilleure qualité graphique possible, puis « construis une petite zone » ;
2. à 13 h 20 : y mettre les personnages de sa planche (trois soldats FARDC, trois M23, trois terroristes), au maximum de la qualité, et « pouvoir choisir qui je veux faire marcher dans la prairie ».

3. à 17 h : changer la tenue des M23 pour qu'elle soit vraiment différente de celle des FARDC, et faire de la prairie un terrain d'essai : choix de machettes, de couteaux et d'armes de guerre de plusieurs calibres « et tous ces effets qui vont avec », marcher, s'accroupir, se coucher, changer d'arme, « les armes bien touchées ». Les terroristes font équipe avec les M23.

La deuxième demande est décrite plus bas, dans « Les personnages », la troisième dans « Les armes ».

La zone est un programme à part (`PSP/prairie/`), avec son propre EBOOT. Le code du jeu MAKILA n'est pas modifié : `perso.c`, `hud.c`, `son.c`, `gu_base.c` et `callbacks.c` sont relus tels quels depuis `PSP/src`.

## Ce qu'on y trouve

- Un plateau d'environ 10 400 m² (132 x 92 m), où le personnage choisi marche, court, s'accroupit et lève son arme. Il peut descendre de 6 m dans la pente pour regarder la vallée. Il glisse le long du bord, sans tomber.
- 152 000 touffes d'herbe calculées brin par brin, dont des plaques de grands brins dorés qui prennent le dernier soleil, comme sur l'image. La puce graphique anime le vent elle-même. L'herbe s'écarte sur le passage des personnages, garde leur trace quelques secondes et se couche si elle cache à la caméra celui que l'on fait marcher.
- La lumière de l'image : bandes dorées sur les bosses, creux vert sombre, zone d'herbe sèche à droite, premier plan dans l'ombre. Les ombres des personnages s'allongent vers l'est.
- Autour : colline boisée, immeubles lointains, montagnes, falaise de craie et sa forêt, 900 arbres dans une mer de brume, soleil voilé à l'ouest.
- Étincelles, poussière rousse, bancs de brume qui dérivent, lueur du soir, bords de l'image assombris.
- Une ouverture de 8 secondes depuis le point de vue de l'image, quatre vues de caméra, un menu pause avec le choix du personnage, de l'arme et les réglages de l'herbe et de la lueur.

Les couleurs ont été relevées dans l'image de référence, zone par zone (`outils/essais/mesures.py`). Aucun fichier ni logo de cette image n'est utilisé. Aucun crédit de génération 3D n'a été dépensé.

## Les personnages

Demande de dev, 27/12 à 13 h 20 : ses personnages dans la prairie, au maximum, et pouvoir choisir lequel marche. Ce que j'ai retenu : les neuf soldats de sa planche et Patrick, tous jouables, les autres présents dans la prairie. Personne ne se bat, car dev ne l'a pas demandé.

Depuis la troisième demande, les M23 portent une chemise couleur sable à manches roulées, un gilet noir marqué M23 et un pantalon uni, sans camouflage. Les FARDC gardent leur tenue verte complète. La première tenue des M23 (camouflage vert) est gardée dans l'historique de la branche (commit `fd81b12`) et dans les sources.

### Dans le jeu

- Écran du début, « Qui marche dans la prairie ? » : les dix personnages côte à côte dans une clairière. Gauche et droite passent de l'un à l'autre, haut et bas changent son arme, L et R le font tourner, Triangle montre son visage de près, Carré ses gestes, Croix le choisit. Le menu pause ramène à cet écran.
- En marchant, gauche et droite changent de personnage sans arrêter le jeu. Le personnage quitté reprend son poste. Les boutons sont ceux du jeu MAKILA.
- Les neuf autres vivent dans la prairie en trois groupes : FARDC et Patrick au milieu, M23 à l'ouest, terroristes à l'est. Chacun a sa routine (garde, visée debout ou un genou à terre, patrouille, course). Ils se contournent, tournent la tête vers celui qui s'approche et se retournent s'il arrive dans leur dos. Le menu pause peut les enlever.

### Les modèles

| Personnage | Triangles de près | Vers 7 m | Au-delà de 20 m |
|---|---|---|---|
| Patrick (version fine) | 9 144 | 2 898 | 899 |
| FARDC, béret noir | 7 273 | 2 657 | 906 |
| FARDC, béret bleu | 7 273 | 2 657 | 906 |
| FARDC, casquette | 7 084 | 2 641 | 889 |
| M23, béret rouge | 7 401 | 2 658 | 907 |
| M23, béret vert | 7 400 | 2 657 | 908 |
| M23, keffieh rouge | 8 088 | 2 657 | 908 |
| Terroriste, cagoule | 6 706 | 2 658 | 908 |
| Terroriste, keffieh noir | 7 361 | 2 657 | 906 |
| Terroriste, lunettes noires | 7 181 | 2 657 | 908 |

L'arme n'est pas comprise dans ces nombres. Chaque soldat porte quatre textures de 512 x 512 en 256 couleurs (tête, veste, gilet, pantalon). À titre de comparaison, celles des soldats du jeu MAKILA font 128 x 128, et celles de Patrick v13 256 x 256.

- Corps : Human ZBuilder, la même base que les autres personnages du jeu, avec un visage différent pour chacun (morphes du modèle, peau peinte).
- Vêtements : coupés autour du corps, puis plissés par une simulation de tissu dans Blender pendant que le corps prend la pose de l'image, fusil en travers. Les plis des coudes, des genoux et au-dessus des bottes viennent de cette simulation.
- Équipement : gilets, poches, bretelles, ceinturon, écussons, bérets, casquettes, cagoule, keffiehs, lunettes et bottes, modelés pièce par pièce en version détaillée et en version légère. La texture de la version légère est calculée depuis la version détaillée.
- Couleurs, camouflages, inscriptions « FARDC » et « M23 » : relevés sur la planche de dev.
- Patrick : même modèle que le v13 du jeu, exporté plus finement. Le v13 et `data/patrick.mkm` (premier Patrick de la prairie) sont gardés.
- Gestes : treize, communs aux dix personnages (calme, surveille, marche, course, accroupi, marche accroupie, visée, marche en visant, genou à terre, couché, ramper, se coucher, se relever), refaits pour quatre façons de tenir une arme. Les transitions se font en rotations, sans écraser les corps.

### Comparaison avec la planche

Chaque personnage a été mis à côté de son dessin, en pied et de près, puis corrigé : fusil penché d'environ 42 degrés, regard levé et sourcils froncés, bérets plus bas du côté de l'insigne, casquettes plus basses, keffiehs redessinés, épaules moins bouffantes, reflets sur la peau. Les couleurs des visages et des vêtements ont été mesurées dans les deux images. La planche est dessinée sous une lumière de studio ; dans le jeu, c'est le soleil couchant qui éclaire, donc les couleurs y sont plus chaudes.

Ce qui reste différent : les visages de la planche ont plus de détails que 7 000 triangles et une texture de 512 x 512 ne peuvent en montrer ; les plis des vêtements sont ceux d'une simulation, pas une copie du dessin.

Aucun crédit de génération 3D n'a été dépensé. Aucun signe religieux n'est utilisé : l'écusson des terroristes montre deux fusils croisés.

### Refaire les personnages

Dans `PSP/prairie/outils/persos`, avec Python, numpy, scipy, Pillow et `bpy`. Deux variables disent où sont les sources (`SOURCES`) et où va le travail (`TRAVAIL`).

1. `corps.py humain_rig.blend soldat.glb SOURCES/corps.npz` et `anim.py soldat.glb SOURCES/anim.npz` : le corps et les gestes.
2. `matieres.py` : camouflages, inscriptions, écussons, keffiehs.
3. `tissu.py pantalon`, `tissu.py veste`, `tissu.py chemise` : simulation du tissu, environ 2 minutes chacune.
4. `cuisson.py tete NOM`, `cuisson.py haut TENUE`, `cuisson.py bas tous` : versions légères et textures. Noms des têtes : `fardc_1` à `fardc_3`, `m23_1` à `m23_3`, `cagoule`, `keffieh`, `lunettes` ; tenues : `fardc`, `m23`, `cagoule`, `keffieh`, `lunettes`.
5. `fusil.py source_500k.glb` : le fusil. `patrick_fin.py -- patrick_fin.glb psp` : Patrick.
6. `exporter.py ../../data/persos.bin patrick_fin.glb` : le fichier du jeu, environ 30 secondes. `emblemes.py ../../data/emblemes.bin` : les écussons de l'écran de choix.

Les résultats des étapes 1 à 5 sont gardés hors du dépôt, dans `/mnt/project-files/psp/prairie_crepuscule/sources/personnages.tar.xz`. Avec eux, l'étape 6 suffit pour changer les finesses ou les gestes.

## Les armes

Quinze armes, que chaque personnage peut porter.

| Arme | Calibre ou lame | Chargeur | Tir |
|---|---|---|---|
| Machette | lame de 43 cm | | trois coups qui s'enchaînent |
| Panga | lame large de 44 cm | | trois coups |
| Coupe-coupe | lame courbe de 35 cm | | trois coups |
| Couteau de combat | lame de 19 cm | | trois coups |
| Baïonnette M9 | lame de 18 cm | | trois coups |
| Couteau de boucher | lame de 23 cm | | trois coups |
| AK-47 | 7,62 x 39 mm | 30 | automatique, 600 coups par minute |
| M4 | 5,56 x 45 mm | 30 | automatique, 780 |
| G3 | 7,62 x 51 mm | 20 | automatique, 530 |
| PKP Petcheneg | 7,62 x 54 mm R | 100 | automatique, 660 |
| Dragunov | 7,62 x 54 mm R | 10 | coup par coup, lunette |
| VSS | 9 x 39 mm | 10 | automatique, silencieux, lunette |
| Fusil à pompe | calibre 12 | 6 | la pompe avance entre deux coups |
| Scorpion | 7,65 x 17 mm | 20 | automatique, 840 |
| Pistolet | .45 ACP | 7 | coup par coup |

### Bien tenues

- Une arme n'a qu'un point fixe : le milieu de sa poignée, dans la main droite. Le programme calcule ensuite, à chaque image, où se trouvent l'épaule, la crosse et l'endroit que tient la main gauche, puis plie les coudes et les poignets pour y arriver. La main gauche suit donc la garde de chaque modèle, la pompe quand elle recule, et le chargeur pendant la recharge.
- Quatre façons de tenir : arme longue, arme courte (une main au repos, deux en visée), machette, couteau. Une lame est tenue comme un marteau, tranchant vers l'avant.
- Quatre postures et leurs passages : debout, accroupi, couché, ramper. Couché, le corps suit la pente et l'herbe se couche sous lui.
- Changer d'arme se voit : la main porte l'ancienne au dos ou à la hanche, puis revient avec la nouvelle (0,7 seconde).
- Recharger se voit : le chargeur sort, disparaît vers la ceinture, un autre arrive, puis la culasse. Le fusil à pompe se recharge cartouche par cartouche.
- En visant, on peut marcher de côté et à reculons : le buste reste vers la cible.

### Effets

Flamme et lueur brève sur l'herbe et sur le tireur (modérées, comme dev l'a demandé pour la bataille), fumée, douilles qui retombent (laiton, ou cartouche rouge pour le calibre 12), traits de balles, terre et brins qui sautent à l'impact, traînée de la lame, herbe coupée pour de bon par une machette, recul de l'arme et de la vue. Chaque arme a sa propre force. Les balles ne touchent que le sol : personne n'est blessé, c'est un terrain d'essai.

### Boutons

Ceux du jeu MAKILA : stick pour marcher et courir, Carré et Rond pour tourner, Triangle et Croix pour regarder haut et bas, L viser, R tirer ou frapper, SELECT recharger, bas pour s'accroupir, se coucher, se relever, haut pour l'arme suivante. Ajoutés pour l'essai : haut maintenu ouvre la liste des quinze armes, gauche et droite changent de personnage. La page « Les boutons » du menu pause les rappelle.

### Refaire les armes

1. `armes.py TÉLÉCHARGEMENTS ARMES_DU_JEU nom...` : chaque modèle est tourné, mis à l'échelle, allégé et sa texture refaite. Les modèles et leurs auteurs sont dans `livraison/CREDITS.txt`. Le panga, le coupe-coupe et le couteau de boucher sont dessinés par ce programme.
2. `gestes.py` : les gestes avec chaque famille d'arme, à partir de `anim.npz`.
3. `exporter_armes.py ../../data/armes.bin` et `icones_armes.py ../../data/icones.bin` ; `../tirs_tex.py ../../data/tirs.bin` ; `../sons.py ../../data/sons.bin`.
4. `exporter.py` : les personnages et leurs gestes (étape 6 plus haut).

Les réglages de chaque arme (cadence, recul, dispersion, flamme, fumée, recharge, volume) sont dans la table en haut de `src/armes.c`.

## Mesures (émulateur PPSSPP, sans écran)

| | |
|---|---|
| Images par seconde | 60 partout où les personnages sont passés |
| Triangles par image, en marchant | 18 800 à 84 400 (le plus haut en courant au milieu des groupes) |
| Triangles par image, écran de choix | 72 800 à 84 700 |
| Appels de dessin | 80 à 400 en marchant, 251 à 316 à l'écran de choix |
| Calcul du processeur par image | 7,3 ms en moyenne, 10,8 ms au plus, pour 16,7 ms disponibles |
| Mémoire utilisée | 41,0 Mo sur les 52 Mo d'une PSP-2000 (38,2 avant les armes) |
| Mémoire vidéo libre | 57 Ko |
| Taille du dossier | 39 Mo |

Essais faits pour la zone : quatre longues marches jusqu'aux bords (nord, est, sud, ouest), deux courses jusqu'au bout de la pente, huit points de vue au bord, rotation de la caméra, menu pause.

Essais faits pour les personnages : l'écran de choix avec les dix, de plein pied et de près ; le choix au départ, depuis le menu pause et en marchant ; les neuf gestes ; les trois finesses ; deux courses de 26 secondes qui traversent la prairie d'un bord à l'autre en passant dans les groupes ; le rendu logiciel, qui imite exactement la puce graphique de la PSP.

Essais faits pour les armes : les quinze armes prises l'une après l'autre, en visée ou en garde ; tirs, recharges et coups de lame ; les postures et leurs passages avec un fusil et une machette ; marche de côté et à reculons en visant ; ramper ; changement d'arme debout et couché ; course avec un pistolet, une machette et un fusil à pompe ; menu des armes, écran de choix, page des boutons ; tir en rafale au milieu des dix personnages (60 images par seconde, 84 000 triangles, 292 appels, 6 à 9 ms de libres par image) ; démarrage depuis le zip décompressé.

## Pas testé

- Ni vraie PSP, ni téléphone de dev. L'émulateur ne dit pas la vitesse d'une vraie PSP : il compte le processeur, mais pas le temps de la puce graphique. Estimation, pas une mesure : 20 à 30 images par seconde sur une vraie PSP-2000 avec l'herbe normale, moins au milieu des groupes. Le mode automatique allège alors l'herbe, et le menu pause peut enlever les autres personnages.
- L'horloge du jeu ralentit avec PPSSPP : le compteur d'images et le mode automatique ne voient pas un téléphone trop lent. Il faut choisir « Herbe : légère » à la main.
- Aucun son n'a été écouté : pas, tirs, recharges, coups de lame.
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

Fichier d'essai facultatif `essai.cfg`, à côté de l'EBOOT, une ligne par réglage :

- `pos x z cap` : place du personnage ; `perso n` : lequel marche (0 Patrick, 1 à 3 FARDC, 4 à 6 M23, 7 à 9 terroristes) ; `choix n` : ouvre l'écran de choix sur lui ; `seul 1` : sans les autres.
- `geste n` : force un geste (0 calme, 1 surveille, 2 marche, 3 course, 4 accroupi, 5 marche accroupie, 6 vise, 7 marche en visant, 8 genou à terre, 9 couché, 10 ramper) ; `vise 1` : arme levée ; `arme n` : son arme, dans l'ordre du tableau, de 0 à 14 ; `posture n` : 0 debout, 1 accroupi, 2 couché ; `menu 1` : ouvre la liste des armes ; `finesse n` : force une des trois finesses.
- `cam x y z cap tangage angle` : caméra fixe ; `suivre cap distance hauteur écart tangage angle` : caméra qui accompagne ; `vue n` : une des quatre vues ; `studio f` : lumière d'appoint sur les personnages.
- `sans n` : enlève l'herbe (1), la lueur (2), le nom affiché (4), à additionner ; `qualite f` : quantité d'herbe ; `stats 1` : chiffres à l'écran ; `journal 1` : relevé dans `journal.txt`, avec le temps de chaque partie de l'image.

## Pièges

- Le tri des touffes se fait par bloc et seulement quand la caméra se déplace : ne pas ajouter de touffes qui dépassent de leur bloc de plus de 8 m.
- La lueur du soir s'ajoute à l'image : autour du soleil, garder le ciel peint sous (215, 170, 125), sinon il vire au jaune vert.
- Les appels de dessin directs (`perso.c`) ont besoin de `sceGumUpdateMatrix()` avant.
- Une touffe est une image plate : vue par la tranche, elle ressemble à un bâton ; couchée, à une planche. `herbe.c` efface donc les touffes proches vues par la tranche et le pied de celles qui se couchent.
- Les bandes d'herbe lointaines doivent faire face au centre du plateau, sinon on les voit par la tranche (motif de grillage).
- Les faces cachées de la veste sont enlevées pour gagner de la place. Un fourreau sombre sous le gilet (`doublure` dans `exporter.py`) bouche les jours qui s'ouvrent quand le corps bouge, et deux cloisons ferment l'espace derrière le panneau du dos.
- L'ombre calculée sous le bas de la veste faisait une bande noire sur le pantalon dès que la jambe se levait : `cuisson.py bas` éclaircit cette zone (`clair`).
- L'herbe autour d'un personnage immobile n'est pas recalculée à chaque image. Sans cela, dix personnages coûtent huit fois plus cher.
- Sous PPSSPPHeadless avec `--graphics=gles`, la mémoire de l'ordinateur monte d'environ 1 Go toutes les 3 secondes de jeu : au plus deux essais de 14 secondes à la fois. Le mode `null` n'a pas ce défaut et suffit pour les mesures.
- L'écran de choix ignore les boutons pendant les 0,9 premières secondes.
- `exporter.py` garde des morceaux déjà préparés (`bloc_*.bin`) et ne les refait que si leur source ou le programme a changé.
- Avec la caméra `suivre`, le personnage vise ce que voit la caméra du joueur, pas celle de l'essai.
- Une texture n'a que 256 couleurs. Un keffieh blanc et rouge prenait presque toute la palette et le nez virait au rose : `bloc` compte donc la peau plusieurs fois dans les textures des têtes.
