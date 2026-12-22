# Pack 01 : maisons low-poly de Kivunda (A à G)

La maison A est gardée telle quelle (modèle et textures inchangés). Six maisons ont été ajoutées à côté, dans un quartier d'essai séparé. Aucune maison existante n'est supprimée ; Kivunda et le jeu normal ne changent pas.

## Les maisons

| Maison | Triangles (Blender) | Affichés de près | Affichés à plus de 48 m |
| --- | --- | --- | --- |
| A, validée | 542 | 714 | 360 |
| B, petite maison familiale | 406 | 486 | 254 |
| C, véranda | 846 | 1 028 | 468 |
| D, bois et terre | 508 | 641 | 240 |
| E, abandonnée | 554 | 676 | 334 |
| F, touchée par les combats | 804 | 950 | 634 |
| G, brûlée | 1 011 | 1 103 | 835 |

« De près » est plus haut que dans Blender parce que les grands triangles sont coupés à 2,5 m (la PSP les efface sinon quand la caméra est tout près).
Maison A : seul changement, ses petits détails ne sont plus dessinés au-delà de 48 m (404 triangles avant, 360 maintenant).
Textures : les trois de la maison A, plus une seule nouvelle, `decors/commun/mur_terre.png` (terre, fissures, bois brûlé, gravats). Les herbes de E utilisent la texture d'herbe du jeu.
Maison G : pas de feu dans le modèle, les flammes restent au système d'effets.

## Mesures (PPSSPP sur PC, mêmes places et même caméra)

| | Maisons actuelles | Pack 01 |
| --- | --- | --- |
| Vue sur A, B, C, D : triangles du décor / appels de dessin | 19 539 / 117 | 18 320 / 110 |
| Vue sur E, F, G : triangles du décor / appels de dessin | 16 739 / 88 | 17 838 / 89 |
| Images par seconde | 60 | 60 |
| Textures en mémoire | 568 Ko | 717 Ko |
| Fichier de la carte | 4 109 Ko | 4 297 Ko |

Les trois maisons abîmées coûtent environ 7 % de triangles de plus que les actuelles, qui sont des boîtes sans intérieur.

## Vérifié
- `kivunda.mkw` reconstruit : identique à l'octet près. `main.o` du jeu normal : identique.
- Le joueur entre dans la maison F par la brèche et s'arrête contre le mur du fond.
- Le zip d'essai réduit démarre et affiche le quartier.

## Pas vérifié
- Images par seconde et temps de chargement sur le téléphone ou une vraie PSP (l'émulateur du PC ne dit rien là-dessus ; la carte pèse 188 Ko de plus).
- Combat et ennemis autour de ces maisons ; collisions testées à la marche seulement sur F (et A au premier essai).

## Mettre le pack dans Kivunda (après validation)
Le moteur accepte 16 textures par carte et Kivunda en utilise 14 ; le pack en demande 4. Les anciennes `brique` et `tole` servent aussi à l'église, à l'école et aux boutiques : on ne peut pas les retirer. Il faut donc passer la limite de 16 à 20 dans `monde.c` (petite modification, tableau `tex[16]` et ses boucles), puis remplacer les maisons quartier par quartier.
Le rapport de la maison A disait que les nouvelles textures remplaceraient les anciennes : c'est inexact, pour cette raison.

## Refaire ou créer une variante
1. Dans `outils/blender/maisons_pack01.py`, copier la fonction de la maison la plus proche, changer son nom, `Maison(nom, largeur, profondeur, hauteur, graine, teinte=...)`, les ouvertures `(gauche, droite, bas, haut)` et la pente `hf`, puis l'ajouter à `TOUTES`.
2. `python outils/blender/maisons_pack01.py b` (module bpy) écrit `decors/maison_b/` : `.blend`, `.glb`, `.json` (collisions).
3. Ajouter la maison dans `outils/plan_pack01.py`, le lancer, puis `MAKILA_ZONE=pack01 python3 outils/construire_monde.py`.
4. Compiler l'essai : `make DEFS="-DESSAI_MAISON -DESSAI_PACK01 -DTEST_BALADE -DTEST_PX=0.0f -DTEST_PZ=20.0f -DTEST_PA=3.14159f"`.

Retouche à la main dans Blender : ouvrir le `.blend`, garder les noms de matériaux, mettre `_pres` dans le nom des objets à ne montrer que de près, exporter en `.glb` au même endroit. 1 unité = 1 m, façade vers -Y. Une ouverture où l'on marche fait au moins 1,2 m (rayon du joueur : 0,5 m). Relancer le script écrase une retouche faite à la main : lui donner un autre nom.

Couleur : l'attribut « Teinte » multiplie la texture (usure, suie). Une même texture sert ainsi à plusieurs états.
