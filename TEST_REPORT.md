# TEST_REPORT
- Étape 01 : aucun test exécuté. Godot n'est pas installé dans l'environnement. À ouvrir dans Godot 4.3+ et vérifier l'absence d'erreurs.

## KIVUNDA_TILE_001 (Godot 4.3, Linux)
- 44 tests logiques réussis, 0 échec (REPORTS/terrain_test_output.txt).
- Rendu logiciel des 4 profils OK, FPS relatifs seulement.
- Non effectués : Android sur appareil, GPU PC, végétation. Détails : REPORTS/RAPPORT_KIVUNDA_TILE_001.md

## Maison de village (Godot 4.3, rendu logiciel)
- Import GLB OK. 12 maisons placées sur sol plat (écart de hauteur < 1 m sous l'emprise), 355 ms de placement, 56 appels de dessin, 30,8 Mo mémoire statique.
- Non effectué : intérieur (le modèle n'en a pas), LOD manuel, mesure GPU et Android, licence des modèles.
