# Script : 10 maisons africaines (Blender)

`maisons_africaines.py` construit 10 maisons de village inspirées de l'Est de la RDC et les exporte en glTF pour Godot.

| N° | Fichier | Description |
|----|---------|-------------|
| 1 | maison_01_pise_chaume | Case rectangulaire en pisé, toit de chaume à quatre pans |
| 2 | maison_02_case_ronde | Case ronde en pisé, toit conique en chaume, foyer à trois pierres |
| 3 | maison_03_briques_tole | Briques cuites, tôle à deux pans avec pierres posées dessus, barreaux |
| 4 | maison_04_crepie_veranda | Crépi ocre, véranda à poteaux, tôle rouillée à quatre pans |
| 5 | maison_05_planches_appentis | Planches, toit à un pan, corde à linge avec pagnes |
| 6 | maison_06_boutique | Boutique : rideau métallique à moitié levé, comptoir, véranda (enseigne vierge, aucune marque) |
| 7 | maison_07_longue_adobe | Maison longue en briques de terre, trois logements en rangée |
| 8 | maison_08_cuisine_exterieure | Pisé + tôle, cuisine extérieure (case ronde en chaume) |
| 9 | maison_09_peinte_barreaux | Crépi bleu passé, fenêtres à barreaux, véranda, tôle neuve |
| 10 | maison_10_endommagee | Maison touchée par les combats : brèches, impacts, tôles arrachées, gravats, porte disparue |

## Lancer
```
blender -b -P TOOLS/blender/maisons_africaines.py -- --textures ASSETS/source/polyhaven/textures --out ASSETS/models/buildings/maisons_africaines --render REPORTS/screens/maisons
```
Options : `--only N` (une seule maison), `--samples N` (qualité des rendus). Dans Blender : onglet Scripting, régler TEXTURES_DIR et OUT_DIR en haut du fichier.

## Détails
- Murs épais avec vraies ouvertures (booléens), linteaux en bois, cadres, portes (parfois entrouvertes), volets ouverts au hasard, appuis, barreaux, soubassement, dalle et fondations enterrées de 0,6 m (pose sur pente).
- Textures photo Poly Haven CC0 (liste : DOWNLOADS/maisons_textures.txt), UV en mètres réels, teintes par matériau.
- 556 à 2 356 triangles par maison, 9 à 14 matériaux. Textures partagées dans `textures/` (mipmaps + compression VRAM activées dans Godot).
- Reproductible : même graine = même maison. Pour varier, changer la graine dans `build_house`.

## Limites connues
- Pas d'intérieur meublé ni de LOD (inutile à ce nombre de triangles).
- Pas de collisions générées : à ajouter dans Godot (forme simplifiée) avant le jeu.
- La tôle neuve (maison 9) brille beaucoup sous le ciel de Godot.
