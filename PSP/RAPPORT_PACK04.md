# Pack 04 : climat naturel et environnement

Le ciel gris d'orage est remplacé par un climat tropical naturel dans les 7 cartes et les 13 missions. Branche `psp-pack04-climat`, sauvegarde `psp-avant-pack04`, rien sur le site.

## Ce que l'audit a trouvé
- Le ciel sombre, les fumées d'horizon et une lumière voilée étaient cuits dans chaque carte, donc impossibles à varier.
- Le brouillard commençait à 30 m et cachait tout à 115 m.
- Le moteur n'a ni pluie ni météo : rien n'a été inventé. « Après la pluie » est un état du sol et du ciel, sans averse.
- La fumée, la poussière et les flammes sont déjà locales et liées aux scénarios : gardées telles quelles. Seul le halo orange des feux, qui teintait tout l'écran, est réduit en plein jour.

## Climat de chaque mission (fixe, jamais au hasard)
| Missions | Zone | Climat | Visibilité |
| --- | --- | --- | --- |
| 1, 2 | Kivunda | journée normale, sol sec | 126 m |
| 3, 4 | Kivunda | journée couverte | 126 m |
| 5, 6 | Mabila | journée couverte | 135 m |
| 7 | Pinga | couvert, forêt d'altitude | 135 m |
| 8 | Route de la fuite | journée normale, plaine claire | 140 m |
| 9 | Mabila en ruines | légèrement couvert | 140 m |
| 10 | Camp | après la pluie, chemins sombres et humides | 140 m |
| 11 | Goma | journée couverte | 140 m |
| 12 | Pinga | journée normale | 140 m |
| 13 | Rive du lac | journée normale | 140 m |

Le climat de combat (D) garde le climat de la mission. Fumée et feu restent là où le scénario les place.

## Ce qui change
- **Ciel** : un dégradé et une seule couche de nuages (`data/nuages.bin`, 128 Ko), partagée par tous les climats. 1 024 triangles au lieu de 3 360.
- **Lumière** : soleil doux et ombres lisibles, précalculés dans les cartes. Personnages, véhicules et armes reçoivent la lumière du même climat.
- **Couleurs** : les verts trop vifs de Mabila, Goma, Pinga et de la rive du lac deviennent olive. Les teintes sont préparées au chargement, sans calcul pendant le jeu.
- **Textes à l'écran** : fond sombre discret derrière l'objectif et le nombre d'habitants, sinon illisibles sur un ciel clair.

## Mesures (émulateur PPSSPP sur PC, pilote automatique)
| Mission | Triangles, moyenne avant / après | Triangles, maximum avant / après | Appels de dessin, maximum avant / après | Images par seconde avant / après |
| --- | --- | --- | --- | --- |
| 1, Kivunda | 54 289 / 57 643 | 65 745 / 70 907 | 423 / 492 | 59 / 59 |
| 3, Kivunda | 63 616 / 67 809 | 63 880 / 68 074 | 440 / 476 | 59 / 59 |
| 8, route de la fuite | 15 149 / 17 589 | 20 189 / 25 453 | 192 / 252 | 59 / 59 |
| 9, Mabila en ruines | 36 018 / 44 102 | 48 458 / 56 950 | 241 / 289 | 59 / 59 |
| 10, camp | 16 133 / 19 848 | 19 561 / 23 699 | 198 / 246 | 59 / 59 |
| 11, Goma | 25 872 / 28 438 | 43 931 / 47 089 | 223 / 272 | 59 / 59 |

Mêmes moments de jeu avant et après, chargement exclu. Mémoire : les nuages prennent 128 Ko, mais chaque carte pèse 0,16 Mo de moins.

Les images par seconde sont plafonnées à 60 : l'émulateur PC ne montre pas ce que donnera un téléphone. Hausse des triangles (6 à 23 % en moyenne) : on voit plus loin, donc plus de décor s'affiche.

## Tests
- Compilation : sans erreur. Contenu exact du zip : menu, nouvelle partie, mission 1 et pause vérifiés.
- Les 13 missions vont jusqu'à l'écran de fin avec le pilote automatique (joueur invulnérable). Sur les missions comparées, les étapes arrivent aux mêmes secondes qu'avant.
- 7 cartes comparées avant / après : relief, textures, collisions et points de mission identiques. Seules changent les ombres, les couleurs et l'horizon.
- Anciennes sauvegardes : reprise au point de contrôle vérifiée aux missions 2 et 8.
- Quartier d'essai au couchant : image identique au pixel près.
- Retour en arrière : les 7 cartes reviennent à l'octet près.
- Vues contrôlées dans toutes les zones (ciel, maisons, arbres, routes, ombres, distance), plus fumée et feu aux missions 4 et 9.

## Problèmes restants
- **Téléphone Android : non testé ici.** C'est le test à faire en premier, surtout la fluidité à Kivunda.
- Vraie PSP : non testée.
- Les missions ont été jouées par le pilote automatique, pas à la main.
- Une porte à l'arrière de certaines boutiques scintille ; c'était déjà le cas avant ce pack.
- Le fond du menu principal montre encore des nuages sombres : c'est une image fixe, non modifiée.

## Régler ou revenir en arrière
- Réglages : une ligne par climat dans `src/climat.c` (couleurs, nuages, lumière, distance de vue).
- Si le téléphone ralentit : baisser les deux distances de Kivunda (58 et 126).
- Anciennes cartes : `MAKILA_CLIMAT=ancien python3 outils/construire_monde.py` (`MAKILA_ZONE` pour choisir la carte, `MAKILA_RUINES=1` pour Mabila en ruines), ou la branche `psp-avant-pack04`.

## Fichiers
Nouveaux : `src/climat.c`, `src/climat.h`, `outils/nuages.py`, `data/nuages.bin`. Modifiés : `src/monde.c`, `src/monde.h`, `src/main.c`, `src/feu.c`, `src/Makefile`, `outils/construire_monde.py`, `outils/decor_integration.py`, les 7 cartes de `data/`.
