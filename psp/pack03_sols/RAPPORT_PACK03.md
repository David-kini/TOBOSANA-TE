# Pack 03 : sols, routes et relief de Kivunda

Nouveaux sols dans le quartier d'essai seulement (`data/pack03.mkw`). Maisons A à G, plantes, tracé et largeur des routes, collisions et commandes inchangés. La carte de Kivunda n'est pas modifiée.

## Audit de l'ancien terrain
- **Fichiers** : `src/monde.c` (rendu, hauteur du sol, collisions), `outils/construire_monde.py` (fabrique les cartes), `monde/*_terrain.json` (hauteurs et types de sol), `monde/plan_*.json` et `PLANS/zone_kivunda_plan.json` (tracé des routes).
- **Format** : `.mkw`, grille de hauteurs de 4 m, morceaux de 32 m. La route n'est pas un objet : c'est une couleur peinte sur la grille.
- **Texture** : une seule pour tout le sol (grain gris de 256 x 256), même sous l'herbe.
- **Collisions** : boîtes et cercles pour murs et troncs. Joueur, habitants et véhicules prennent leur hauteur dans la même grille que le dessin.
- **Rendu** : 16 textures par carte, pas de tri, triangles trop grands écartés près de la caméra.
- **Scènes avec routes** : toutes les cartes. Les véhicules des missions suivent des chemins fixes et lisent la hauteur du sol sous eux.
- **Défauts** : route orange uniforme, bords flous sur 4 m, herbe avec un grain de gravier, sol presque plat, aucune flaque ni chemin.

## Ce qui est fait
- **Route principale** : même tracé, texture de 8,4 m sur 12 m avec ornières, six traces de pneus (légères, nettes, anciennes, à demi effacées), petites pierres peintes et bords irréguliers. Des plages claires, sombres et humides cassent la répétition.
- **Chemins** : maison, jardin, forêt, boueux, abandonné, plus des traces de véhicule seules. Le tracé évite murs, troncs et massifs.
- **Humidité** : 6 zones de boue, 11 flaques avec un reflet de ciel peint et fixe.
- **Pierres et débris** : 9 modèles, de 13 à 97 triangles (pierre petite, moyenne, plate, enterrée, cailloux, gravier, briques, racines, brindilles). Pas de collision.
- **Relief** : grille de 2 m, talus de 4 à 38 cm au bord de la route, bosses de 40 à 62 cm dans les prés, creux de 7 cm sous les flaques. Rien ne bouge à moins de 2,9 m des murs.
- **Maisons** : terre battue devant A, B, C et D ; feuilles et herbe autour de E ; terre retournée et briques autour de F ; cendre autour de G.

## Mesures (PPSSPP sur PC, même caméra)
| | Pack 02 | Pack 03 |
| --- | --- | --- |
| Vue de départ : triangles du décor | 29 511 | 33 694 |
| Vue de départ : appels de dessin | 110 | 128 |
| 24 vues calculées : médiane / maximum de triangles | 26 570 / 34 686 | 29 914 / 39 311 |
| Images par seconde | 60 | 60 |
| Nombre de textures | 14 | 15 |
| Textures en mémoire | 717 Ko | 865 Ko |
| Fichier de la carte | 9 307 Ko | 10 273 Ko |

## Vérifié
- 7 trajets joués sur les packs 02 et 03 : même point d'arrivée, aux centimètres près (route, porte de A, brèche de F, forêt, route de l'ouest, une bosse, départ).
- Collisions, points de départ et places de toutes les plantes : identiques au pack 02. Maisons identiques, posées sur le même sol.
- Le pied du joueur suit exactement le sol dessiné.
- Route : pente en travers 1,6 % au plus, creux sous un camion 7 cm au plus (8 cm avant). Calculé, pas roulé.
- Cartes `kivunda`, `pack01`, `pack02` reconstruites : identiques. Kivunda rendue avec l'ancien et le nouveau moteur : 14 vues identiques au pixel près. `main.o` du jeu normal identique.

## Pas vérifié
- Images par seconde, chargement et scintillement sur téléphone ou vraie PSP. La route est dessinée par-dessus le sol avec transparence, ce qui coûte plus cher sur une vraie PSP que sur PC.
- Véhicules en mouvement et missions sur ces sols : le quartier d'essai n'en a pas.

## Code modifié
- `src/monde.c`, `src/monde.h` : format `MKW4` (sol à 2 m, deux grains terre et herbe) et drapeau de texture 4 (posée sur le sol). Les cartes `MKW3` gardent leur chemin de rendu.
- `src/main.c` : lignes `#ifdef ESSAI_PACK03` seulement.
- `outils/construire_monde.py` : branche `pack03`. `outils/decor_sols.py` pose les sols.

La route et les flaques sont découpées sur les triangles du terrain, puis décalées très légèrement en profondeur. Elles sont donc parallèles au sol, ce qui évite le scintillement.

## Reproduire ou créer une variante
1. Textures : `python3 outils/textures_sols.py` (dossier `decors/sols/textures`). Un chemin est une bande de `BANDES`, une flaque une case de `CASES_SOL`.
2. Pierres : `python outils/blender/pierres.py` (module bpy) écrit `decors/sols/pierres/` en `.blend`, `.glb` et `.json`.
3. Tracés et places : `outils/plan_pack03.py`. Un chemin est une ligne `(variante, [points de passage])`, une tache un appel à `tache(...)`.
4. Carte : `python3 outils/plan_pack03.py`, puis `MAKILA_ZONE=pack03 python3 outils/construire_monde.py`.
5. Essai : `make DEFS="-DESSAI_MAISON -DESSAI_PACK03 -DTEST_BALADE -DTEST_PX=0.0f -DTEST_PZ=20.0f -DTEST_PA=3.14159f"`.

## Dans Kivunda, après validation
Il faudra passer sa grille à 2 m, relever la limite de 16 textures (jusqu'à 23 avec les trois packs) et contrôler chaque mission à véhicules.

## Sources
Grain tiré de photos Poly Haven (CC0) déjà dans le projet : red_dirt_mud_01, red_laterite_soil_stones, red_mud_stones, forest_ground_06, dry_decay_leaves. Le reste est peint par script.
