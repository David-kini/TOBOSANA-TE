# CHANGELOG
## Étape 01
- Arborescence, project.godot, autoloads Settings et QualityProfiles, 4 profils, .gitignore, Git LFS.

## KIVUNDA_TILE_001
- WORLD/terrain : params, générateur, secteur, tuile. 5 clés terrain_* ajoutées aux 4 profils.
- TESTS/terrain_test.gd et terrain_render_test. Rapport dans REPORTS.

## Maison de village (zone 1)
- Import de maison_village et microbus, scènes avec pivot au sol, collision simplifiée, plinthe, BuildingStyle (teinte non destructive).
- WORLD/buildings/village_layout.gd : placement reproductible sur sol plat. Tests : TESTS/village_render_test, asset_preview.

## Véhicules militaires
- Workflow de téléchargement 3dassets, convertisseur TOOLS/dequantize_glb.py, scènes camion, voiture de guerre, remorque par code, camion+remorque.

## Zone 2 : Forêt de Mabila
- WORLD/roads/road_spec.gd, WORLD/vegetation/forest_scatter.gd, WORLD/zones/{mabila_zone,checkpoint}.gd. Terrain : route facultative, planchers de résolution par zone (min_cells_per_sector, min_collision_cells).
- Tests : TESTS/mabila_test.gd, mabila_render_test. Rapport REPORTS/RAPPORT_ZONE2_MABILA.md.
