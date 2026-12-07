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
