# ASSET_REGISTRY

Terrain : entièrement procédural (code), couleurs de sommets.

| Ressource | Fichier source (intact) | Utilisé dans le jeu | Triangles | Licence / provenance |
|---|---|---|---|---|
| Maison de village (brique, toit en tôle) | ASSETS/source/originals/african-village-house.glb | ASSETS/models/buildings/maison_village.tscn | 18 806 | NON VÉRIFIÉE : fichier fourni par dev, aucune métadonnée de licence dans le fichier. À confirmer avant publication. |
| Microbus blanc à galerie | ASSETS/source/originals/egyptian-microbus.glb | ASSETS/models/vehicles/microbus.tscn | 19 398 | NON VÉRIFIÉE (même remarque). Véhicule nommé « égyptien » : à adapter ou remplacer pour Kivunda-Nord. |

Les deux fichiers : 1 maillage, 1 matériau PBR (diffuse, orm, normal en JPEG), pas d'animation, taille d'origine ~2 m, redimensionnés dans les scènes (maison x3,3, microbus x2,8).
Le fichier source n'est jamais modifié : le style (teinte, plinthe, collision) est ajouté dans la scène.

## Véhicules militaires (catalogue 3dassets.dev, CC0 1.0 Universal selon le catalogue, générés par IA)
| Ressource | Source (intacte, non lisible par Godot 4.3) | Fichier converti | Triangles | Scène |
|---|---|---|---|---|
| Camion de ravitaillement 6x6 à bâche | ASSETS/source/downloads/armoured-column-and-field-camp-supply-truck-a0414d94.glb | ASSETS/models/vehicles/camion_ravitaillement.glb | 744 | camion_ravitaillement.tscn |
| Voiture blindée (voiture de guerre) | ...armoured-car-152ca19b.glb | voiture_blindee.glb | 536 | voiture_guerre.tscn |
| Transport blindé à 6 roues | ...wheeled-apc-10bee541.glb | transport_blinde.glb | 736 | (pas encore de scène) |
| Remorque | aucune : construite par code (TrailerBuilder) | n/a | environ 150 | camion_soldats_remorque.tscn |
| Étal de marché | ...market-stall-with-awni-064ed223.glb | non converti | 892 | aucune |

Les fichiers du catalogue utilisent KHR_mesh_quantization, que Godot 4.3 et 4.4 refusent : TOOLS/dequantize_glb.py les convertit en flottants (le fichier source n'est pas modifié). Les couleurs sont repeintes par VehicleStyle (olive générique, sans insigne ni identité d'armée réelle). Téléchargement : workflow GitHub .github/workflows/telecharger-3dassets.yml (le réseau de la session bloque cdn.3dassets.dev).

## Zone 2
Arbres, poste de contrôle et route : construits par code, sans ressource importée. Convoi : camion+remorque et voiture de guerre ci-dessus.

## Vrais arbres Poly Haven (CC0) — island_tree_01 et island_tree_03
- Source : Poly Haven (CC0), téléchargés par GitHub Actions (branche polyhaven-arbres), originaux dans ASSETS/source/polyhaven/models/ (hors import Godot).
- Version jeu : ASSETS/models/vegetation/island_tree_0X/*_lod0.arbre (proche, ~66–86 k triangles) et *_lod1.arbre (loin, ~10–13 k). Fabriquées par TOOLS/lighten_tree.py (une feuille sur N, agrandie ; branches éclaircies ; tronc simplifié).
- Extension .arbre = glTF non importé, chargé à l'exécution par ModelBatch.parts_runtime (l'import Godot standard était trop lent). À inclure dans les exports (filtre « ressources non importées »).
- Utilisés uniquement sur PC_ULTRA et PC_LIGHT (profil forest_real). Android garde les arbres procéduraux.

## Interface (menus Android, 15/12/2026)
- ASSETS/fonts : Oswald (variable) et Barlow Medium / SemiBold, Google Fonts, SIL Open Font License 1.1 (OFL.txt).
- ASSETS/ui/menus : images tirées des captures du jeu (cartes, Patrick détouré, compagnons FARDC, armes Quantek Studio CC BY 4.0 / modèles du projet).
