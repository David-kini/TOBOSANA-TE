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

- **Nom de la ville** : « Kasenga » est le nom d'une vraie ville de RDC (Haut-Katanga). Le projet exige un monde fictif. Le développeur a choisi le 09/12 le vrai nom **Rutshuru** (Nord-Kivu), car le jeu raconte l'histoire réelle des massacres liés au M23 ; Kasenga n'a pas été touchée par le M23.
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
