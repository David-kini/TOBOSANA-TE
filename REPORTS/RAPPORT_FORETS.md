# Rapport — système de forêts réutilisable (branche `forets`)

## Contenu
- `ForestMap` : carte de forêt = graine + biome (dense_jungle, light_forest, mountain_forest) + route/clairières facultatives. Utilisable pour tous les chapitres.
- `ForestScatter` : arbres (MultiMesh, 3 espèces procédurales), sous-bois, branches au sol, gros troncs/souches (points de couverture `cover_points`).
- Terrain texturé (shader `terrain_ground.gdshader`, textures Poly Haven CC0). Modèles Poly Haven CC0 : voir ASSETS/models/vegetation/SOURCES.txt.

## Tests
forest_test (3 biomes x 4 profils), terrain_test, mabila_test : 0 échec. Ex. dense_jungle PC_ULTRA : 3810 arbres, 23592 sous-bois, 7391 bois mort, 576 points de couverture ; ANDROID_ULTRA_LIGHT : 380 arbres, pas de sous-bois.

## Limites connues (honnêtes)
- Arbres procéduraux de style low-poly : lisibles mais PAS réalistes. Les arbres Poly Haven réalistes pèsent 40–90 Mo (>1 M triangles) et sont inutilisables tels quels.
- Branches au sol présentes mais peu visibles sur les captures ; sol trop clair par endroits.
- Pas de collision de troncs ni de physique de couverture.
- Rendu logiciel (xvfb) : aucune mesure FPS GPU/Android. Seule la jungle dense a été rendue en capture (rendu très lent).

## Mise à jour : vrais arbres 3D (Poly Haven CC0)
- island_tree_01 / island_tree_03 téléchargés, allégés (TOOLS/lighten_tree.py) : proche ~66–86 k triangles, loin ~10–13 k. Chargés à l'exécution (.arbre), 2 niveaux de détail par cellules de 64 m, PC_ULTRA/PC_LIGHT seulement (profil forest_real). real_tree_share du biome = 0.6.
- Défauts connus : un disque de sol blanc reste collé à la base des troncs ; les arbres procéduraux low-poly restent mélangés (jungle dense) ; couronnes éclaircies ; aucune mesure GPU. Poly Haven n'a pas d'arbre tropical : ces feuillus sont les plus réalistes disponibles en CC0.

## Monde ouvert par cellules (WorldStreamer)
WORLD/streaming/world_streamer.gd : cellules de 128 m (terrain + forêt) chargées devant le joueur, déchargées derrière (hystérésis 1 cellule), reproductibles (graine du monde + coordonnées de cellule), budget par appel. Test TESTS/world_stream_test.gd (marche de 3 km, retour) : 0 échec. PC_LIGHT : 25 cellules (640 m), pic 30, ~50 ms par cellule ; PC_ULTRA : 81 cellules (1,3 km), pic 90, ~58 ms (p95). Mémoire stable (+1 Mo sur 3 km). Premier chargement ~2,7 s (lecture des modèles, à cacher au lancement). Limites : mesures CPU sans rendu GPU ; chaque cellule se construit sur le fil principal (~50 ms = petite saccade, threads à prévoir) ; pas de recentrage du monde au-delà de ~10 km.

## Forêt PC réaliste (Forward+, 08/12)
- Sol : `forest_weight_bias` (TerrainParams, réglé par `ForestBiome.terrain_forest_bias` = 0.78 en jungle dense) : la litière domine, la latérite ne reste que sur routes/talus. Mousse plus fine et plus sombre.
- Jungle dense : grille 4,5 m, 88 % d'emplacements gardés, island_tree x8 / x6,5 (canopée fermée).
- Ambiance (`ForestEnvironment`) : la brume de hauteur était réglée à 48 m alors que le terrain est entre 20 et 60 m : la caméra était toujours dedans (voile laiteux v1 à v5). Supprimée. Brume volumétrique éclairée par le soleil seulement (pas d'ambient inject), lumière ambiante vert-olive (lumière renvoyée par les feuilles), branches tombées assombries.
- Captures : `foret_pc_dense_jungle_sol_v1.png` (avant) et `*_v7.png` (après). Rendu Vulkan logiciel (lavapipe), FPS non mesurables ici ; ~190 M triangles affichés en PC_LIGHT : à mesurer sur le PC de dev.
