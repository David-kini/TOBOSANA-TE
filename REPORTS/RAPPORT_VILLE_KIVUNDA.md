# Village de Kivunda et ville : rapport (nuit du 8 au 9 décembre 2026)

Objectif du développeur : reconstruire le village et la ville des deux images de référence, avec des immeubles
à 3 niveaux et des véhicules, en travaillant par autocritique (rendu, vérification, correction).

## Ce qui a été construit

| Élément | Fichier | Détail |
|---|---|---|
| Bâtiments de ville | `TOOLS/blender/batiments_ville.py` → `ASSETS/models/buildings/ville/` | 6 immeubles (R+2 ocre, R+2 blanc avec pharmacie, R+2 toit rouge, R+2 inachevé en briques, R+3 jaune avec hôtel, R+4 de bureaux), école primaire à étage avec galeries, église à clocher et fenêtres en arc, château d'eau en treillis, centre de santé, station-service, kiosque |
| Véhicules civils | `TOOLS/blender/vehicules_ville.py` → `ASSETS/models/vehicles/ville/` | 4x4 blanc (pare-buffle, galerie, snorkel), pick-up double cabine, taxi break jaune, moto 125. Sans marque ni logo. Plus le minibus et le camion déjà présents |
| Plan de la carte | `TOOLS/plan_zone_kivunda.py` → `PLANS/zone_kivunda_plan.json` + `.png` | 1 024 × 1 024 m : village sur sa colline, rivière Luhoma, pont, ville en damier |
| Carte dans Godot | `WORLD/zones/kivunda_zone.gd`, `SCENES/kivunda_walk.tscn` | ~370 bâtiments regroupés par modèle (MultiMesh), collisions en boîte, terrasses nivelées sous chaque maison |
| Pont en arc | `WORLD/town/arch_bridge.gd` | 60 m, 3 arches, piles à avant-becs, garde-corps, tablier 8 m au-dessus de l'eau, rampes d'accès |
| Rues | `WORLD/roads/street_net.gd` + `kivunda_zone.gd` | Rues en latérite rouge (sol), avenue et rue centrale goudronnées avec trottoirs et bordures |
| Petits ouvrages | `WORLD/town/town_props.gd` | Clôtures en bois, murs de parcelle avec portail (brique, crépi, parpaing), ligne électrique, buts de foot |
| Végétation de village | `WORLD/vegetation/banana_factory.gd`, `kivunda_zone.gd` | Bananiers procéduraux (feuilles déchirées), herbe et fougères hors des rues, jacaranda mauve sur la place, champs en rangées |
| Marché | `WORLD/zones/market_stall.gd` | Étals à bâches bleues et beiges, tas de produits et bassines |

Commandes :
- Marcher : ouvrir `SCENES/kivunda_walk.tscn` dans Godot 4.3 (ZQSD, Maj, Espace, C).
- Test : `godot --headless --path . -s TESTS/kivunda_test.gd`.
- Captures : `TESTS/kivunda_render.tscn -- --only=rue,aerienne,pont,avenue,ville_haut,marche_ville --tag=x`.

## Boucles d'autocritique

1. Rendus Blender des bâtiments : fronton de l'église en X (rampants inversés) corrigé ; caméras trop proches ; phares blancs invisibles sur carrosserie blanche corrigés.
2. Série 1 Godot : rues grises (texture de boue) → latérite rouge ; sol trop jaune → teinte latérite plus rouge ; montée du village trop raide → colline abaissée ; maisons perchées sur leur soubassement en pente → terrasse nivelée sous chaque maison ; lumière ambiante verte de la forêt qui verdissait le béton → lumière neutre pour les zones à découvert ; traverses de clôture et fils électriques mal orientés (mise à l'échelle dans le mauvais repère) corrigés.
3. Série 2 : herbe invisible (modèle de 20 cm) → herbe 3 à 4 fois plus grande et dense ; bananiers trop maigres → feuilles plus larges et plus nombreuses ; village trop étalé par rapport à la photo → église, château d'eau et école rapprochés du carrefour.
4. Série 3 : en vue aérienne, arbres géants de jungle alignés qui cachaient tout → arbres plus petits (manguiers de 15 à 22 m), plus d'espèces, la moitié du terrain ouvert.
5. Séries 4 et 5 : l'avenue goudronnée disparaissait sous le terrain (ruban trop grossier, terrasses de maisons qui prenaient la hauteur de la route) → ruban subdivisé tous les 1,5 m, terrasses calées sur la moyenne du sol ; fond lointain noir sous la rivière → fond placé sous le point le plus bas ; caméra du pont sous l'eau → vue depuis la berge ; école et marché en miroir par rapport à la photo (repère de Godot) → inversés.
6. Série 6 : herbes plantées sur les trottoirs de l'avenue → écartées à 4 m des rues ; tous les immeubles d'un modèle avaient la même couleur → légère variation de teinte par bâtiment ; au loin l'herbe paraissait jaune paille → sol lointain assombri et verdi.
7. Série 7 : fougères encore posées sur le goudron (la distance à la route était mesurée depuis l'axe, pas depuis le bord) → dégagement compté depuis le bord de la route et à 3 m minimum des rues.

## Ce que j'ai amélioré par rapport au document ChatGPT

- **Nom de la ville** : « Kasenga » est le nom d'une vraie ville de RDC (Haut-Katanga). Le projet exige un monde fictif. Réglé le 09/12/2026 : le WORLD_DESIGN aux vrais lieux a été validé, la ville est la cité de **Rutshuru**, Kivunda reste un village fictif du territoire de Rutshuru, et la rivière s'appelle maintenant Rutshuru (ex-« Luhoma »).
- **Ordre et taille** : le document demande 6 quartiers, banques, hôtels, supermarché, garages… d'un coup. J'ai construit un premier noyau jouable (avenue, damier de 5 × 6 îlots, marché, hôpital, école, église, station, château d'eau) à agrandir quartier par quartier après validation.
- **Tuile de 512 m** : la règle reste valable pour Kivunda seul, mais les images montrent le village, la rivière et la ville dans une même vue. La carte fait donc 1 024 m (4 tuiles) et reste chargée par cellules de 128 m.
- **Bananiers** : aucun modèle libre CC0 trouvé ; bananiers procéduraux en attendant un vrai modèle.

## Limites connues

- Pas encore de personnages (villageois, marchands, élèves) : c'est ce qui manque le plus par rapport aux images.
- Les bâtiments ont une collision en boîte : on ne peut pas encore entrer à l'intérieur.
- Les grands arbres restent les modèles Poly Haven (pas de manguier ni de palmier tropical).
- La rivière ressemble encore à un canal (berges droites, pas de rapides visibles comme sur la vue aérienne de référence).
- Les arbres à découvert ont l'air d'un verger (même silhouette grise répétée).
- Le test Mabila « aucun arbre sur la route » échoue (0 arbre compté) ; l'échec existait déjà avant les changements de cette nuit, à examiner.
- Les fils électriques fins apparaissent en pointillés dans les captures logicielles (pas d'anticrénelage ici).
- FPS non mesurés sur une vraie carte graphique (rendus faits en logiciel ici).

## Finition visuelle (9 décembre 2026, mission du développeur)

Rien n'a été reconstruit : le village, la ville, la rivière et le pont existants sont conservés.

**Rivière Rutshuru (ex-« Luhoma »)**
- Largeur différente sur chaque rive et le long du cours, berges tantôt en pente douce (plages de galets), tantôt en talus raide. Le tronçon du pont reste régulier, car le pont est techniquement correct et a été gardé.
- Lit à fosses profondes et hauts-fonds, bosses de galets. Trois rapides : l'eau y descend de 1,6 m, le lit est peu profond et des blocs dépassent.
- Nouveau shader d'eau : la couleur dépend de la profondeur réelle (eau brune peu profonde, fosses sombres), le fond est visible par réfraction, le courant défile, l'écume apparaît le long des berges, autour des blocs et dans les rapides, et le bord de l'eau est fondu.
- Rochers et galets réels Poly Haven (rock_07, rock_09, stone_01, namaqualand_stones_01) au lieu de sphères déformées. Herbes et orties sur les berges.

**Végétation**
- Trois nouvelles espèces (island_tree_02, tree_small_02, jacaranda_tree, Poly Haven CC0), allégées en 3 niveaux de détail par TOOLS/lighten_tree.py.
- Bosquets et espaces ouverts au lieu d'une répartition régulière ; espèces groupées par taches ; largeur et inclinaison propres à chaque arbre.
- Neuf plantes de sous-bois (fougère, calathea, anthurium, ortie, herbe folle, chiendent, 3 arbustes), groupées par taches. Chaque modèle Poly Haven qui contient plusieurs plantes est séparé en variantes.
- Le grand jacaranda de la place utilise maintenant le vrai modèle, avec un feuillage mauve.
- Arbres et plantes écartés des routes, distance comptée depuis le bord de la chaussée. Test Mabila réparé : il compte maintenant aussi les vrais arbres, 5 602 arbres et aucun sur la route.

**Terrain**
- Seconde terre rouge (red_mud_stones) et sol sec (dry_ground_01) en grandes plaques : la latérite n'est plus uniforme.
- Talus raides en latérite érodée. Galets de rivière (river_small_rocks) au bord de l'eau et boue caillouteuse (brown_mud_rocks_01) sur les berges.

**Architecture**
- Quatre nouveaux bâtiments (TOOLS/blender/batiments_ville.py) :
  - immeuble d'angle R+2 à galerie à arcades ;
  - immeuble R+3 à balcons et toit de tôle verte à quatre pans ;
  - rangée de 5 boutiques peintes sous auvent ;
  - maison R+1 en briques à pignons avec escalier extérieur.
- Prêts pour des intérieurs : la rangée de boutiques (une pièce par boutique) et la maison R+1 (portes ouvertes, cloisons, plancher, plafond). Elles ont une collision au maillage réel ; les autres bâtiments gardent leur collision en boîte.
- Le plan de la ville utilise ces modèles, ce qui donne 16 types de bâtiments en ville au lieu de 12.

**Sources** : tous les nouveaux éléments viennent de Poly Haven (CC0) et sont listés dans ASSETS/source/polyhaven/SOURCES.txt. Le fichier .bin du jacaranda (199 Mo) est découpé en morceaux par le workflow GitHub, car GitHub limite les fichiers à 100 Mo.

## Corrections visuelles de la rivière Rutshuru (9 décembre 2026, après-midi)

Rien n'a été reconstruit. La géométrie du terrain, du pont et des berges est inchangée.

**1. Écume des rapides : diagnostic.** Un mode de débogage du shader (`debug_mode`, et `--water_debug=1,2,3,4` dans TESTS/kivunda_render.gd) affiche séparément le poids du rapide, la profondeur, l'écume et le bruit.
- Résultat : le poids du rapide et la profondeur étaient corrects. L'écume n'était pas absente : elle valait presque 1 sur TOUT le rapide, car le seuil était trop bas pour la moyenne du bruit. Elle formait donc une couche uniforme qui se lisait comme de l'eau grise.
- Correction : l'écume suit maintenant des traînées allongées dans le sens du courant, et une collerette se forme là où l'eau est peu profonde devant un rocher ou une berge, découpée par le bruit. L'écume est blanche et mate, avec un léger apport émissif pour rester lisible à l'ombre.
- Correction précédente, toujours en place : les textures de bruit sont générées tout de suite, alors que NoiseTexture2D était vide pendant les premières images.

**2. Rochers.** Un rendu isolé (TESTS/rock_render.tscn) a montré la cause : les modèles photogrammétriques Poly Haven ont des couleurs de sommets rouge sombre, que `vertex_color_use_as_albedo` faisait ressortir. Une copie du maillage avec `surface_set_material` n'était pas non plus prise en compte par le MultiMesh.
- Correction : texture d'albédo désaturée (le grain et les détails sont gardés) et un matériau par teinte (gris, brun clair, gris foncé, brun, presque noir), posé en `material_override`.

**3. Couleur de l'eau.**
- Trois nuances selon la profondeur : brun clair au bord, vert-brun à mi-profondeur, sombre dans les fosses.
- Le reflet du ciel est atténué selon la distance ET l'angle de vue, ce qui retire l'effet « bleu piscine » en vue rasante.
- L'eau reste transparente près des berges.

**Validation.** 8 vues avant/après aux mêmes positions : pont, vue des rapides, et chacun des 3 rapides de près et de loin. Les images sont dans REPORTS/screens (`*_avant.png` et `*_apres.png`). Les tests Kivunda, Mabila et forêts passent.

**Performances.** Mesures en rendu logiciel (lavapipe), utiles seulement pour comparer avant et après :
- appels de dessin : +4 % (vue du pont : 3 608 → 3 762), à cause d'un matériau par teinte de rocher ;
- objets rendus : 3 727 → 3 881 ;
- triangles : stables (16,6 M) ;
- construction des objets : +0,3 s (désaturation de 4 textures au chargement).
