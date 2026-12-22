# Décors low-poly PSP : audit du moteur et prototype « maison A »

22 décembre 2026. Phases 1 et 2 de la consigne de refonte. Rien n'est changé dans le jeu : la maison A n'existe que dans une scène d'essai.

## Résultat

La maison A s'affiche dans le vrai moteur. De près, elle demande moins de travail à la PSP que la maison en briques actuelle.

| Mesure (émulateur PPSSPP) | Maison actuelle | Maison A |
|---|---:|---:|
| Triangles modélisés dans Blender | faite par script | 542 |
| Triangles affichés de près | environ 976 | 714 |
| Triangles affichés à plus de 48 m | environ 302 | 404 |
| Textures utilisées par les murs, le toit et les menuiseries | 5 | 3 |
| Même vue, scène entière : triangles du décor | 17 887 | 17 648 |
| Même vue, scène entière : appels de dessin | 133 | 111 |
| Images par seconde | 60 | 60 |

- Le nombre de près dépasse 542 parce que les grands triangles sont découpés à 2,5 m : sans cela, la PSP les efface quand la caméra touche le mur.
- La maison A coûte environ 100 triangles de plus de loin. C'est à réduire avant de remplir un village.
- Les 60 images par seconde de l'émulateur ne prouvent rien pour une vraie PSP. Le téléphone et la console restent à mesurer.

## Audit du moteur

**Architecture.** Jeu en C avec pspdev, dessin par sceGu, image de 480 × 272 en 32 bits. Une carte est découpée en morceaux de 32 m. Le moteur écarte ceux qui sont hors du champ, puis dessine matériau par matériau pour changer de texture le moins possible.

**Fichiers concernés**

| Rôle | Fichier |
|---|---|
| Chargement et dessin de la carte, collisions | `src/monde.c`, `src/monde.h` |
| Mémoire vidéo, démarrage de sceGu | `src/gu_base.c` |
| Caméra, lumières, brouillard, liste des cartes | `src/main.c` |
| Personnages et véhicules animés | `src/perso.c` |
| Fabrication des cartes | `outils/construire_monde.py` |
| Cartes prêtes | `data/*.mkw` |

**Formats de modèles.** Le jeu lit seulement ses propres formats : `.mkw` pour les cartes et leurs bâtiments, `.mkm` pour les personnages et objets animés. Il ne lit ni `.blend`, ni `.obj`, ni `.fbx`, ni `.glb`.

**Formats de textures.** 256 couleurs avec palette, côtés en puissance de 2 (16 à 512 pixels), jusqu'à 4 niveaux réduits. La transparence est soit découpée (feuillage), soit mélangée (ombres).

**Ce qui se réutilise tel quel.** Les collisions, les ombres au sol, le brouillard, les niveaux de détail à 20 et 48 m, et la lumière cuite dans les sommets.

**Contraintes et risques**

- **16 textures par carte au maximum**, et Kivunda en utilise déjà 14. Pour généraliser, les textures de la maison A devront remplacer les anciennes (brique, tôle, tôle rouillée), pas s'y ajouter.
- **Mémoire vidéo presque pleine.** Les 3 textures de la maison A pèsent environ 215 Ko, contre 130 Ko pour les trois qu'elles remplaceraient. Ce qui déborde va en mémoire normale, plus lente à lire.
- **PSP-1000 exclue** : le jeu demande déjà la mémoire étendue des PSP-2000, 3000 et Go.
- **Tirages aléatoires de Kivunda** : changer une maison peut déplacer toute la forêt si l'on n'y prend pas garde. Après ma modification de l'outil, la carte Kivunda reconstruite est identique à l'octet près.

## Le prototype

Maison rurale de 7,2 × 6,3 m, avec les mêmes dimensions et la même collision que la maison actuelle : briques d'argile, soubassement en pierres de lave, toit de tôle rouillée, une porte et deux fenêtres en retrait, volets, auvent sur quatre poteaux, banc.

| Texture | Taille | Contenu |
|---|---|---|
| `mur_brique` | 256 × 256 | toute la hauteur du mur, salissures comprises |
| `toit_tole` | 256 × 128 | tout le pan du toit, trois feuilles différentes |
| `menuiserie` | 256 × 256 | porte, volet, fenêtre, bois, ciment |

Les trois textures sont dessinées par un script du projet, sans aucune image extérieure : pas de licence à vérifier.

## Pipeline de Blender vers la PSP

1. Blender : `maison_a.blend`, exporté en `.glb`.
2. `outils/decor_essai_maison.py` lit le `.glb`, découpe les grands triangles et calcule la lumière, les ombres et les coins sombres.
3. `outils/construire_monde.py` écrit la carte `.mkw` que le jeu charge.

Une maison faite à la main dans Blender passe par le même chemin si elle suit ces règles : 1 unité = 1 m, origine au sol au centre, façade vers -Y, trois matériaux nommés `mur_brique`, `toit_tole` et `menuiserie`, et les petits détails dans des objets dont le nom finit par `_pres`.

## Refaire le prototype

Depuis le dossier `PSP/`, après `outils/installer_outils.sh` :

```
python3 outils/textures_maison_a.py
/tmp/bpyenv/bin/python outils/blender/maison_a.py
python3 outils/plan_essai_maison.py
MAKILA_ZONE=essai_maison python3 outils/construire_monde.py
make -C src clean
make -C src DEFS="-DESSAI_MAISON -DTEST_BALADE -DTEST_PX=0.0f -DTEST_PZ=15.0f -DTEST_PA=3.14159f"
```

Le premier script réécrit les textures : après une retouche à la main dans Blender, partir de l'export `.glb`. Recompiler ensuite sans `DEFS` pour retrouver le jeu normal.

## Plan d'intégration, après validation

1. Mettre les 3 textures à la place des anciennes dans Kivunda et alléger la version éloignée.
2. Remplacer une seule maison du village, puis mesurer sur le téléphone.
3. Créer les maisons B, C et D avec les mêmes textures, puis les clôtures et dépendances.
4. Continuer avec la végétation et le sol.

## Pas vérifié

- La fluidité sur le téléphone et sur une vraie PSP.
- La maison dans le village, avec les combats.
