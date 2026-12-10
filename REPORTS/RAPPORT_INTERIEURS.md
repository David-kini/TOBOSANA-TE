# Bâtiments où l'on entre : intérieurs et escaliers (09/12)

Demande : « continuer à créer des maisons où on peut entrer, comme église, les hôpitaux… et des 3 maisons.
Tu crées l'intérieur, tu mets les escaliers ». Lecture retenue : église + hôpital + trois maisons différentes,
toutes avec au moins un étage et un escalier intérieur praticable.

## Modèles (TOOLS/blender/batiments_interieurs.py -> ASSETS/models/buildings/ville/)

| Modèle | Niveaux | Intérieur | Escalier | Triangles |
|---|---|---|---|---|
| eglise_interieur | nef + tribune | portail ouvert, 20 bancs, allée centrale, chœur surélevé (autel, ambon, croix, tambours), entraits apparents, porte latérale | droit, 18 marches, vers la tribune en bois (garde-corps) | 7 934 |
| hopital_interieur | R+1 | hall d'accueil, couloir traversant (sorties est/ouest), consultation, pharmacie, soins, urgences (porte sur rue + auvent), laboratoire, bureau, maternité, réserve ; à l'étage salles des hommes / des femmes, pédiatrie, poste infirmier, bureau du médecin | cage à deux volées ouverte sur le couloir | 16 666 |
| maison_r1_salon | R+1 | salon-séjour, salle à manger, cuisine (porte de service), chambre ; à l'étage palier et deux chambres | droit, le long du mur, garde-corps à l'étage | 5 814 |
| maison_boutique_r1 | R+1 | boutique d'alimentation (rideau levé, comptoir, étagères, sacs, casiers) et réserve ; logement à l'étage (séjour, deux chambres) | cage à deux volées derrière une porte sur rue | 6 346 |
| maison_r2_interieur | R+2 | séjour, cuisine ; 1er : deux chambres et balcon sur rue ; 2e : atelier de couture et dortoir | cage à deux volées sur trois niveaux | 7 406 |

Tout est fictif et générique (enseignes « HOPITAL », « URGENCES », « ALIMENTATION », « ACCUEIL »).
Passages sans battant d'au moins 0,9 m de large libre.

## Comment le joueur monte

Le joueur est un CharacterBody3D (capsule 0,35 × 1,8 m) qui ne monte pas les marches tout seul.
Chaque volée porte donc une **rampe invisible** (matériau `rampe_invisible`) posée 2 cm au-dessus du nez des marches,
de même devant chaque porte extérieure (le terrain peut être plus bas que la dalle). Dans Godot
(`WORLD/zones/kivunda_zone.gd`) : `interior_shape()` fait la collision au maillage réel (murs, cloisons, dalles,
mobilier, rampes) et `visible_mesh()` retire la rampe de l'affichage.

## Vérifications

- `TESTS/interieurs_test.gd` : 11 trajets avec la capsule du joueur, tous réussis : entrer par le portail et aller
  au chœur (0,57 m) puis à la tribune (3,12 m) ; hôpital : hall -> cage d'escalier -> pédiatrie à l'étage (3,42 m),
  aller-retour jusqu'en bas et ressortir, urgences -> sortie est ; maisons : étage (3,12 m), 2e étage de la R+2
  (6,12 m), redescendre et ressortir par la porte de service.
- Tests des cartes toujours au vert : kivunda, goma, pinga, sud_kivu, camps.
- Captures Forward+ : `TESTS/interieurs_render.tscn` -> `REPORTS/screens/interieurs/`.

## Placement dans les cartes

- Toutes les églises (Kivunda, Rutshuru, Goma, Pinga, Minova) sont maintenant `eglise_interieur`.
- Goma : l'hôpital est `hopital_interieur`.
- Rutshuru et Goma : un immeuble sur trois de même gabarit (R+2 ocre, R+3 jaune, R+2 toit rouge) est remplacé
  par une maison visitable (Rutshuru 3, Goma 8). Le tracé des villes ne change pas.

## Corrections au passage

- `batiments_ville.py`, `arch_details` : les encadrements, vitraux et croisillons des baies en arc étaient tous posés
  au milieu du mur (l'église d'origine avait des baies vides). Corrigé, `eglise_clocher` régénérée.
- `maisons_africaines.py` : style `rideau_entree` (pas de fond sombre ni de comptoir collés au rideau) ;
  `rangee_boutiques` régénérée : on entre vraiment dans les 5 boutiques.

## Limites (autocritique)

- Les rampes rendent la montée fluide mais les pieds « flottent » de quelques centimètres au-dessus des marches.
- Pas de portes à ouvrir (passages ouverts) ; pas d'éclairage intérieur (lampes) : les pièces du fond sont sombres.
- Clocher non visitable ; murs intérieurs des façades de la même couleur que l'extérieur.
- Mobilier en boîtes simples (lits, bancs, étagères) : lisible mais peu détaillé.

## Allègement (10/12) : coque et intérieur séparés

Chaque bâtiment visitable (les 5 nouveaux + rangee_boutiques + maison_etage_interieur) est exporté en deux parties :
la coque (murs, toit, dalles, fenêtres, toujours dessinée, en MultiMesh) et `<modèle>_dedans` (cloisons, mobilier,
escaliers, revêtements), dessinée seulement à moins de 40 m de la caméra (`KivundaZone.interior_draw_distance`).
La collision reste complète (forme partagée par toutes les copies d'un modèle).

Goma, Forward+ (lavapipe), intérieurs toujours dessinés -> coupés au-delà de 40 m :

| Vue | Appels de dessin | Triangles |
|---|---|---|
| avenue | 3 667 -> 3 377 | 11,30 M -> 11,25 M |
| hôpital (à ~40 m) | 2 887 -> 2 758 | 10,86 M -> 10,81 M |
| vue haute | 4 286 -> 4 082 | 12,23 M -> 12,18 M |

Le gros du coût reste la forêt et le terrain (plus de 10 M de triangles), pas les bâtiments.
