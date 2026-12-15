# TEST_REPORT
- Étape 01 : aucun test exécuté. Godot n'est pas installé dans l'environnement. À ouvrir dans Godot 4.3+ et vérifier l'absence d'erreurs.

## KIVUNDA_TILE_001 (Godot 4.3, Linux)
- 44 tests logiques réussis, 0 échec (REPORTS/terrain_test_output.txt).
- Rendu logiciel des 4 profils OK, FPS relatifs seulement.
- Non effectués : Android sur appareil, GPU PC, végétation. Détails : REPORTS/RAPPORT_KIVUNDA_TILE_001.md

## Maison de village (Godot 4.3, rendu logiciel)
- Import GLB OK. 12 maisons placées sur sol plat (écart de hauteur < 1 m sous l'emprise), 355 ms de placement, 56 appels de dessin, 30,8 Mo mémoire statique.
- Non effectué : intérieur (le modèle n'en a pas), LOD manuel, mesure GPU et Android, licence des modèles.

## Véhicules militaires (Godot 4.3, rendu logiciel)
- Import OK après conversion. Aperçus : REPORTS/screens/camion_soldats_remorque_v1.png, voiture_guerre_v1.png.
- Constaté : modèles très simples (500 à 850 triangles), bâche du camion plate et surélevée. Aucune physique de véhicule, aucune collision testée en mouvement, aucune mesure GPU/Android.

## Zone 2 : Forêt de Mabila (Godot 4.3)
- 19 tests réussis, 0 échec ; terrain 001 : 44 réussis (non-régression). Voir REPORTS/RAPPORT_ZONE2_MABILA.md.
- Non effectués : GPU, Android, FPS, missions, IA du convoi.

## Menus Android (Godot 4.7.2, Linux, rendu logiciel)
- monde_autotest : Rutshuru 38/38 (PC, clavier), Goma 38/38 (avec commandes tactiles, -- --tactile=oui).
- menus_photos : les 18 écrans de menu s'ouvrent sans erreur en 1600 × 720 (téléphone 20:9) et 1280 × 720 (PC).
- hud_photos : écran de chargement, HUD tactile, pause et « Revenir en arrière » capturés sur Rutshuru (profil ANDROID_FORET_LEGERE).
- Non effectué : essai au doigt sur un vrai téléphone (multitouche, confort des boutons), FPS sur Android, réglages « aide à la visée », « indicateur des tirs » et difficulté pas encore branchés sur le jeu.
