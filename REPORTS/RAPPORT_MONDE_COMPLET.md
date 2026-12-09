# Rapport : toutes les cartes de la campagne (9 décembre 2026, session de 2 h en autonomie)

Demande du dev : construire d'abord toutes les villes et étapes du jeu, sans animer les scénarios ; chaque étape peut
charger une autre carte (pas de chemin obligatoire) ; construire des villages de cases à toit de chaume « en triangle ».

## Ce qui a été fait

| Zone | Carte | Contenu | Test |
|---|---|---|---|
| 1 | Territoire de Rutshuru (Kivunda + cité de Rutshuru) | déjà construite | `kivunda_test.gd` |
| 2 | Forêts de Walikale, axe Buleusa | déjà construite | `mabila_test.gd` |
| 3 | Sites de déplacés de l'ouest de Goma | 2 sites FICTIFS, 3 273 abris (bâches, tentes, abris d'herbe), 20 blocs de latrines, 8 points d'eau, 4 grandes tentes, village de bord de route, route Goma–Sake goudronnée, sol de lave noire, lac Kivu, volcan à l'horizon | `camps_test.gd` OK |
| 4 | Goma | quartiers inventés : 2 avenues goudronnées avec trottoirs, rond-point, damier de rues en lave, 787 bâtiments, 615 parcelles murées, marché (30 étals), hôpital, école Saint-Joseph, hôtel de ville (tous fictifs), gare routière à l'entrée ouest, 66 véhicules, lac, volcan | `goma_test.gd` OK |
| 5 | Hauteurs de Pinga | petit centre (interprétation) + 6 hameaux FICTIFS : 153 cases de chaume, enclos, greniers, cuisines, champs en pente, cases abandonnées (retour des habitants), ruisseau sans nom et passerelle | `pinga_test.gd` OK |
| 6 | Rive du lac : Minova–Kalehe | ville de bord de lac (interprétation), plage-port avec 9 embarcations, collines en terrasses, 5 hameaux FICTIFS | `sud_kivu_test.gd` OK |

Nouveaux modèles (Blender, scripts dans `TOOLS/blender/`, textures Poly Haven CC0) :
- `cases_chaume.py` : 8 cases (deux pans très pentus, longue, ronde petite et grande, torchis abîmé, grenier sur pilotis, cuisine extérieure, case abandonnée au toit affaissé).
- `abris_camp.py` : 8 éléments de camp (3 abris de bâches, abri d'herbe bâché, tente familiale, latrines, point d'eau à réservoirs, grande tente). Aucun logo d'organisation.
- `batiments_ville.py` : + hôtel de ville (portique, mât sans emblème, parking) et hôpital (deux ailes, urgences, galerie).
- `bateaux_lac.py` : pirogue, barque à moteur, pirogue de pêche.

## Enchaînement des cartes
- `CAMPAIGN/campagne.json` : 23 étapes (prologue + 6 chapitres, d'après WORLD_DESIGN §4), chacune liée à une carte.
- `GAME/core/campaign.gd` (autoload `Campaign`) : `finish_mission()` affiche l'écran de liaison (chapitre, lieu, date, phrase « Retour à la base… »), charge la carte suivante en arrière-plan puis la remplace ; même carte = pas de rechargement ; sauvegarde de l'étape (`user://`).
- `GAME/core/transition_screen.gd` : écran noir, textes, barre ; place prévue pour une cinématique.
- Provisoire : touche F9 dans les scènes de marche = « mission terminée ». Lancer : `godot --path . -- --campagne` (ou `--continuer`).
- `campaign_test.gd` : 6 cartes prêtes, ordre correct, chargement réel de Pinga par la transition (11 s en headless).

## Captures (Godot 4.3, Forward+, rendu logiciel lavapipe)
`REPORTS/screens/pinga_*`, `camps_*`, `goma_*` : entrée, cour d'enclos, hameau vu d'en haut, passerelle, hameau abandonné,
vue aérienne (Pinga) ; route, allée, vue haute, volcan (camps) ; entrée, marché, hôpital, vue haute (Goma).
Temps d'image lavapipe 10 à 45 s (comparaison seulement), 2 000 à 5 200 objets rendus selon la vue.

Corrections faites après les premières captures : pisé des cases plus clair ; clôtures d'enclos en perches de branches ;
relief de Pinga plus marqué ; bâches moins blanches et sans motif en chevrons ; site est des camps « spontané » ;
murs en pierre de lave à Goma ; sol des camps et de Goma moins brun.

## Autocritique (ce qui n'est pas encore bon)
- Pinga : la forêt était clairsemée (aspect savane) à cause d'un seuil de canopée lu à l'envers (même erreur dans le réglage de Kivunda). Corrigé : forêt dense (capture `pinga_aerienne_d`), mais elle paraît encore régulière (même espèce répétée) et cache une partie des hameaux vus d'en haut.
- Pisé des cases encore brun-rouge sombre dans Godot (plus clair dans Blender).
- Camps et Goma : le sol est brun-gris foncé, pas encore le noir de la lave ; il faudra une vraie texture de lave.
- Les cartes de Goma et des camps sont très régulières (damier, rangées) : il faudra casser les alignements.
- Les bâches des abris paraissent trop propres et trop blanches ; pas de texture de plastique (aucune CC0 trouvée ici).
- Goma : pas encore de murs en pierre de lave (les parcelles utilisent brique/crépi), pas de fumées, pas d'intérieurs jouables (hôpital, école, mairie à préparer comme dans Kivunda).
- Le lac est un plan d'eau simple (pas le shader de la rivière Rutshuru).
- Le chargement d'une carte bloque ~11 s pendant la construction des objets (l'écran de transition reste affiché, mais la barre ne bouge plus).
- Zone 6 : seule la rive Minova–Kalehe est faite ; Bukavu, Walungu (Kamanyola/Kaziba) et Uvira restent à construire si le dev veut une carte par lieu.
- Aucun PNJ, aucune mission jouable : ce sera l'étape « scénarios ».
- Rendu vérifié sur lavapipe (logiciel) uniquement : FPS réels non mesurés.

## Règles respectées
Lieux réels cités seulement là où le WORLD_DESIGN validé les prévoit ; tous les plans sont des interprétations
originales ; sites, hameaux, hôpital, école, mairie FICTIFS et indiqués comme tels ; aucune violence mise en scène.
