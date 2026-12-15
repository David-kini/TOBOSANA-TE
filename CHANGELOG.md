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

## Menus Android (maquette validée par dev le 15/12/2026)
- GAME/ui/theme_makila.gd : charte commune (fond sombre, accent terre rouge #e0602f, titres Oswald, textes Barlow ; polices OFL dans ASSETS/fonts, images des menus dans ASSETS/ui/menus, hors LFS).
- GAME/ui/menu_base.gd réécrit : pages plein écran (Retour + titre), fenêtres, pages communes Charger / Sauvegarder (+ frise « Revenir en arrière »), Missions et cartes (mission ou exploration libre), lieux, Personnages (Patrick + 7 compagnons), Armurerie, Paramètres (Graphismes avec les 4 versions, Contrôles, Audio, Accessibilité, Langue), Crédits.
- GAME/ui/menu_principal.gd : écran titre, accueil avec Patrick en grand à droite et navigation à gauche, Campagne (chapitres de CAMPAIGN/campagne.json, missions par chapitre), Nouvelle partie (difficulté), Quitter.
- GAME/ui/menu_pause.gd : pause et « Patrick est tombé » au même style (navigation à gauche, mission et bilan à droite).
- GAME/monde/monde.gd : écran de chargement (photo de la carte, mission, conseil, vraie progression par étapes), commandes tactiles, vibration quand Patrick est touché, arme de départ choisie dans l'Armurerie, option « Retour en arrière ».
- GAME/ui/hud.gd restylé ; GAME/ui/commandes_tactiles.gd (nouveau) : joystick flottant ou fixe, tir (glisser pour viser), viser, s'accroupir, sauter, recharger, changer d'arme, interagir, pause, courir, regard au doigt ; en voiture : gaz/volant/frein.
- GAME/core/partie.gd : nouveaux réglages enregistrés dans options.json (difficulté, tactile, joystick, sensibilité tactile, vibrations, volumes, sous-titres, langue, arme de départ…).
- Tests : TESTS/menus_photos.tscn (capture de tous les menus), TESTS/hud_photos.gd (-- --photos-hud=DOSSIER : chargement, HUD tactile, pause).

## 15/12 — Menus Android : rapprochement avec la maquette (comparaison écran par écran)
- Fonds de page floutés et plus sombres ; focus invisible au doigt ; « Retour » en casse normale.
- Écran titre : les deux lignes du logo serrées. Menu : « Continuer » rappelle où l'on reprend, carte « Reprendre » avec chapitre / zone.
- Campagne : chapitres verrouillés en noir et blanc avec cadenas, pastille « Terminé ».
- Interrupteurs à glissière (au lieu de OUI/NON). Armurerie : étiquettes « En main » / « Bientôt » alignées à droite.
- Personnages : onglets Famille (Emmanuel, Marie, Jeannette, deuxième sœur, petit frère) et Civils (8 habitants), portraits tirés des planches PNJ.
- HUD : mini-carte tournante (M23, habitants, points de sauvegarde), objectif à droite de la carte, bande de boussole, témoin « Sauvegarde auto », bulle d'action avec pastille orange, santé et munitions placées comme la maquette.
- Commandes tactiles : icônes de la maquette (main, accroupi, machette), bouton machette ajouté.
- Pause : image du jeu prise SANS le HUD ni les boutons, floutée et assombrie ; vignettes aux bonnes proportions (20:9).
- Panneau 3D des points de sauvegarde : plus petit et caché de près (il couvrait le haut de l'écran).

## 15/12 (après-midi) — Vue en jeu plus réaliste
- 1re personne : le vrai modèle de Patrick (chemise, mains, AK détaillé) tient l'arme, accroché à la caméra ; tête et cou réduits à zéro (SkeletonModifier3D TeteCachee), bras gauche caché avec la machette. Les anciens bras en capsules ne s'affichent plus (gardés en secours si le modèle manque). Test : TESTS/bras_fps_photos.tscn.
- Correction : le fusil intégré au modèle des soldats v9 restait affiché sous l'arme chargée (et pendant la machette) ; il est retiré du rendu par ses calques.
- Lumière « cinéma » : exposition 0,9, contraste 1,16, saturation 0,86, étalonnage (ombres bleutées, blancs chauds), brume de chaleur plus dense, ambiance plus sombre, soleil plus chaud ; vignette dans le HUD. Heure d'arrivée par défaut 07 h 15 (l'ancien 10 h 30 par défaut est migré).
- Boutons tactiles : ombre douce autour des boutons ronds.

## 15/12 (soir) — Version PC de test
- Touches PC réglables : Paramètres > Touches (PC) (18 actions, touche ou bouton de souris, échange si déjà prise, « Touches par défaut »), enregistrées dans options.json et appliquées à l'InputMap au lancement. Joueur, véhicules et monde lisent les actions au lieu des touches fixes ; les consignes (« E : parler ») et l'aide en bas d'écran affichent la touche choisie. Échap ouvre toujours la pause.
- Compteur FPS (version de test) affiché par défaut : FPS, minimum sur 2 s, ms par image, carte graphique ; touche F2.
- LANCER_SUR_PC.md : ouvrir le projet dans Godot 4.7 sur PC.

## 15/12 — Démo PC (première mission)
- Mode démo (étiquette d'export « demo » ou -- --demo) : seulement Rutshuru / Kivunda et la première mission du prologue ; autres cartes et chapitres affichés « version complète », Partie.aller ramène toujours sur Kivunda ; écran titre « DÉMO · PREMIÈRE MISSION ».
- export_presets.cfg : préréglage « Windows démo » (Godot 4.7.2, x86_64, pck à côté de l'exe), sans ASSETS/source, camps, cases du village, bateaux, rapports et tests ; inclut les .arbre/.bin (arbres chargés hors import). Exe 109 Mo + pck 534 Mo, zip 495 Mo. Chargement de Kivunda vérifié depuis le pck (aucune ressource manquante).
- Jeu complet en exe (préréglages « Windows complet » + « Windows bâtiments ») : MAKILA.exe + MAKILA.pck (441 Mo) + MAKILA_batiments.pck (177 Mo, chargé par l'autoload Settings dans _init, à côté de l'exe) pour rester sous 500 Mo par fichier. 6 cartes chargées depuis les paquets sans fichier manquant (avertissements « invalid UID » du 2e paquet : sans effet, chemin texte utilisé).
- HUD : messages déplacés sous la mini-carte et l'objectif (ils les chevauchaient).

## Profil PC_MODESTE (15/12)
- Mesuré sur l'Intel HD 4600 de dev : 2-5 FPS en PC_FORET_LEGERE (rendu Compatibility via ANGLE). Cause n°1 : plantes et pierres
  Poly Haven en pleine définition (shrub_01 = 156 000 triangles) qu'aucun profil n'allégeait ; n°2 : ombres en 4 tranches jusqu'à 140 m ;
  champs (3 700 plants de 4 pieds) ; maisons en un seul lot pour toute la carte (jamais écartées hors écran).
- Nouveau profil PC_MODESTE (les autres sont inchangés), choisi une fois tout seul sur Intel HD/UHD/Iris (Partie._profil_auto) :
  plantes simplifiées à la volée (ModelBatch.simplifie, LOD meshoptimizer, original intact), 1/3 des plantes, sans ombre ; champs 1 plant
  sur 2, 1 pied sur 4 ; maisons en lots par carré de 96 m ; ombres 1 tranche à 35 m ; vue 320 m + brume ; image 3D à 75 % ; 8 habitants max.
- Rutshuru : 2 500 → 780 appels de dessin, 2,9 M → 0,74 M triangles. Goma : 1 760 → 820 appels, 2,7 M → 1,3 M. 6 cartes : autotest 38/38.
