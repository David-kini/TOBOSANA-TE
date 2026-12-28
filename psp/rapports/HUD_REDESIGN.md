# MAKILA PSP — Refonte du HUD de combat (v1.2.x)

Seule l'interface 2D a changé (src/main.c : `dessiner_hud`, `radar`, un lissage du viseur ; src/hud.c/.h : compteur de primitives). Monde 3D, IA, tir, collisions, commandes, armes, missions, sauvegarde et caméra : inchangés.

## Audit (données réelles utilisées)
Santé `patrick->pv` (0-100) ; chargeur `munitions` (30 max) et `reserve` ; arme `arme` (0 AK-47, 1 machette, 2 grenade) ; `grenades` ; `recharge_t` (2 s) ; `m23_restants` ; `camp.mission` ; état des persos (`E_ALERTE`…) ; `couvert`. Dessin existant : `hud_rect`, `hud_degrade`, `hud_disque`, `hud_anneau`, `hud_texte` (sceGu, 2D). Aucune texture ni bibliothèque ajoutée.

## Ce qui est refait
- **Santé** (haut gauche) : barre verte → jaune → rouge selon la vraie santé ; la perte reste en blanc cassé puis se résorbe ; sous 25 la barre et le cadre clignotent doucement ; valeur numérique.
- **Arme** (bas droite) : silhouette dessinée (AK-47, machette, grenade), nom, chargeur / réserve, rangée de 30 balles ; chargeur ≤ 8 : chiffre et cadre rouges qui pulsent ; rechargement : barre jaune de progression et « RECHARGEMENT » sous le viseur. Change tout seul avec SELECT.
- **Viseur** : même forme minimaliste ; son écart s'ouvre vite au tir ou en mouvement et revient progressivement (lissage). Le système de tir n'est pas touché.
- **Radar** (bas gauche) : plus petit, repères avant/arrière/côtés, cône de vue, pointe de Patrick. Portée réelle 50 m. Seuls les M23 en ALERTE (détectés par le jeu) sont rouges ; les M23 calmes ne sont plus affichés (avant, ils l'étaient) ; civils en blanc.
- **Compteur** (haut droit) : « ENNEMIS RESTANTS » + nombre réel de M23 vivants, vert à 0.
- **Objectifs** : ligne jaune discrète « OBJECTIF Libérer Kivunda/Mabila » sous la santé ; notification « NOUVEL OBJECTIF » (4 s) et « OBJECTIF ACCOMPLI » (3,5 s) en haut au centre, avec fondu ; elles ne couvrent ni le viseur ni la zone centrale. Remarque : la mission se termine dès le dernier M23, l'écran de victoire prend ensuite le relais.
- **Équipement** : grenades réellement disponibles (pastilles, au-dessus du panneau d'arme quand l'arme n'est pas la grenade). Trousses médicales et arme secondaire n'existent pas dans le jeu : non affichées.
- **Style** : fond noir translucide, contour d'1 pixel, blanc/gris, vert santé, rouge alertes, jaune objectifs.

## Captures (/mnt/project-files/captures/psp/v12_hud/)
1 plein (1_plein), 2 blessé 60 (2_blesse), 3 critique 15 (3_critique, 3b_critique), 4 AK plein (1_plein), 5 presque vide (5_presque_vide), 6 rechargement, 7 changement d'arme (7a_machette, 7b_grenade), 8 ennemis détectés (8_ennemis_detectes : Patrick placé à 14 m d'un M23, tous en alerte par le crochet de test), 9 objectif accompli, 10 pause, plus nouvel_objectif. Crochet de test : `-DTEST_HUD=1..4`.

## Mesures (émulateur PPSSPP du serveur, pas de PSP réelle)
| | avant | après |
|---|---|---|
| primitives 2D du HUD (AK plein, jeu) | 68 | 101 |
| images/s | 60 | 60 |
| tas | 40 617 Ko | 40 617 Ko |
| VRAM / triangles du monde | inchangés | inchangés |
Le HUD coûte donc 33 primitives de plus ; l'émulateur ne montre aucune baisse d'images/s mais n'est pas représentatif d'une vraie PSP : FPS réel NON mesuré.

## Limites
- Les rectangles de la rangée de balles sont 30 primitives : on pourrait les regrouper si la mesure sur PSP le demande.
- Vérification de chevauchement faite à l'œil sur les captures (aucun élément ne masque le viseur) ; l'étiquette « À COUVERT » n'a pas été recapturée sous la nouvelle disposition.
- Notification « objectif accompli » visible brièvement avant l'écran de victoire.
