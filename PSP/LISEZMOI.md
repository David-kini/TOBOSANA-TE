# MAKILA — version PSP (vrai jeu PSP, homebrew)

Prototype jouable : **village de Kivunda, territoire de Rutshuru (Nord-Kivu), juillet 2012**.
Patrick (civil, 20 ans) chasse les 8 combattants du M23 qui occupent le village et protège les habitants.

Style « époque PSP » : **aucune texture** pour le monde et les personnages (couleurs de sommets,
lumière du soleil « cuite », brouillard). Seule petite texture : la police 8x8 du texte (domaine public).

## Jouer sur le téléphone (PPSSPP)
1. Installer **PPSSPP** (Play Store, gratuit).
2. Copier le dossier `MAKILA` (qui contient `EBOOT.PBP` et `data/`) dans le dossier `PSP/GAME/` de PPSSPP
   (ou n'importe où sur le téléphone).
3. Dans PPSSPP : onglet *Jeux* → aller jusqu'au dossier `MAKILA` → toucher `EBOOT.PBP`.

Commandes (vue 1re personne) : stick = avancer / pas de côté ; Carré / Rond = tourner ; Triangle / X = regarder haut / bas ;
Stick à fond = courir ; croix bas = s'accroupir ; croix haut = changer d'arme ; croix gauche / droite = fiche des armes ; SELECT = recharger ; L = viser (verrouille un ennemi ; appui bref = la visée reste active jusqu'au prochain appui, appui maintenu = tant qu'on tient) ; R = tirer ; L + SELECT = vue 1re / 3e personne ; START = pause.

Se mettre à couvert (v0.5) : rien à appuyer, il suffit de se coller à un obstacle.
- Derrière une voiture, un étal ou un muret : Patrick s'accroupit (« À COUVERT »). L ou R : il se relève pour tirer, puis se recache.
- Contre un mur de maison, près d'un coin : L = il se penche hors du coin (« PENCHÉ ») pour tirer sans sortir.
- À couvert, le M23 voit moins Patrick et le touche 2 fois moins souvent.

## Contenu
- `src/` : code C (pspdev / pspsdk). `make` → `EBOOT.PBP`. Squelettes animés par la puce graphique
  de la PSP (parties de 8 os, GU_WEIGHTS), sol en morceaux de 32 m, sol fin (2 m) près de la caméra.
- `data/` : données du jeu (à copier à côté de `EBOOT.PBP`).
  - `kivunda.mkw` : carte (sol, 106 bâtiments, étals, véhicules, ~1 300 arbres low-poly, collisions, points de départ).
  - `patrick.mkm`, `m23.mkm`, `homme.mkm`, `femme.mkm`, `garcon.mkm`, `vendeuse.mkm` : personnages.
- `modeles_sources/` : versions PSP allégées des personnages (glb, ~2 500 à 5 300 triangles), AJOUTÉES À CÔTÉ
  des originaux du jeu PC (rien n'est supprimé ni remplacé).
- `modeles_sources/vehicules/` : véhicules de la carte, allégés pour la PSP (~740 à 1 700 triangles, couleurs de sommets).
  Pris dans le dépôt GTA-BOMA-MAP de dev (lecture seule, rien n'y a été modifié) :
  - `toyota_ist_psp.glb` ← `models/ist_car_PHONE_FINAL.glb` (branche vehicule-test), intérieur retiré. Taxis jaunes et voitures garées.
    Licence du modèle d'origine (OBJ 3ds Max « Ist_3ds ») non indiquée dans le dépôt : à vérifier avant une publication.
  - `honda_cb750_psp.glb` ← `models/honda_cb750_ULTRA2.glb` (branche vehicule-test), guidon refait en boîtes. Licence d'origine non indiquée.
  - `kenney_suv/truck/van/delivery_psp.glb` ← kit « Car Kit » de Kenney, CC0 (branche vehicules) : 4x4 blanc, pick-up, minibus, camion
    (proportions et couleurs recalées dans `construire_monde.py`).
- `outils/`
  - `simplifier_vehicule.mjs` : allège un véhicule (soudure + meshoptimizer ; `EXCLURE=regex` retire des matériaux, ex. l’intérieur ; `GARDER=regex` ne simplifie pas les vitres, sinon elles se trouent). IST : `GARDER="^(Vitre|Vitre_Teintee)$" EXCLURE="^(Interieur_|Chrome|Logo|Clignotant|Miroir)" node simplifier_vehicule.mjs ist_car_PHONE_FINAL.glb toyota_ist_psp.glb 0.08 0.05`. Véhicules dessinés recto-verso.
  - `vehicules_psp.py` : lit un véhicule glb pour `construire_monde.py` (couleurs du matériau ou de la palette, repeinture, échelle).
  - `simplifier_glb.mjs` : allègement (gltf-transform + meshoptimizer) : `node simplifier_glb.mjs entree.glb sortie.glb 0.35 0.02 non`.
  - `glb_vers_psp.py` : glb → `.mkm` (textures « cuites » en couleurs de sommets, animations précalculées).
    Ex. : `python3 glb_vers_psp.py modeles_sources/soldat.glb data/m23.mkm --variante m23 --eclaircir 1.15 --clips debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death`
  - `construire_monde.py` : plan du jeu PC (`PLANS/zone_kivunda_plan.json`) + `monde/kivunda_terrain.json` → `data/kivunda.mkw`.
  - `monde/kivunda_terrain.json` vient du jeu PC : `godot --headless --path . res://SCENES/monde.tscn -- --psp-export=CHEMIN.json --carte=kivunda --profil=WEB` (TESTS/psp_export.gd).
  - `tester.sh` : lance le jeu dans PPSSPPHeadless avec des appuis programmés et prend des captures.

## Graphismes (v0.4)
- Image 32 bits (8888) au lieu de 16 bits : plus de dégradés en escalier (ciel, brouillard, ombres).
- Arbres et buissons en plans croisés à texture découpée (test alpha), feuilles et brins tirés des textures CC0 Poly Haven :
  `outils/textures_vegetation.py` → `monde/feuilles.png`, `feuilles_sombre.png`, `touffe.png`, `ombre.png`.
  Drapeau de texture dans MKW2 (4e champ de l'en-tête) : 1 = découpée (alpha test, deux faces), 2 = ombre mélangée.
- Ombres douces cuites dans la carte (arbres, véhicules, pied des murs) + ombre ronde sous chaque personnage (`monde_ombre`).
- Touffes d'herbe sur les zones herbeuses ; texture du sol 256 px plus contrastée ; murs/toits 128 px ; personnages `--tex-psp 128`.
- HUD : police lissée (Barlow SemiBold + Oswald, SIL OFL, `outils/police_hud.py` → `src/police_hud.h`), barre de santé,
  balles du chargeur, mini-carte ronde, réticule toujours visible en vue 1re personne, marque de touche, vignette rouge.
- Voix (espeak-ng, `outils/creer_sons.py`) : cris du M23 en swahili, Patrick et habitants en français / lingala.
- Attention : les textures CLUT de la PSP doivent garder des lignes d'au moins 16 octets (mipmaps arrêtés à 16 px).

## Murs de près (v0.5)
La PSP efface tout un triangle quand un de ses coins sort trop de l'écran : collé à un mur, la maison devenait transparente.
`construire_monde.py` découpe donc les triangles des bâtiments et véhicules en morceaux de 2,5 m au plus (`DECOUPE_M`),
pas le feuillage ni les ombres (+34 000 triangles, carte 10,8 Mo). Test : `make DEFS=-DTEST_COUVERT=1` (mur) ou `=2` (voiture).

## Moteur v0.6 : fondations de performance
Mesures in-game (START puis SELECT affiche les compteurs) sur les 4 vues du test de partie :

| | v0.5 | v0.6 |
|---|---|---|
| Triangles du décor | 56-58 k | 17-25 k |
| Triangles des personnages | 62-67 k | 7-30 k |
| Changements de texture du décor | ~240 | 14 |

- Textures de la carte swizzlées et copiées en VRAM (272 Ko dans les ~700 Ko libres après les 2 images 32 bits et la profondeur) ;
  textures des personnages swizzlées en mémoire principale, rechargées seulement si elles changent.
- `monde_dessiner` : liste des morceaux visibles (cône du champ réel, `monde_tan_h`), puis un passage par matériau
  (opaques, découpés, ombres mélangées).
- Format MKW3 (MKW2 toujours lu) : niveau de détail par groupe dans les 16 bits hauts du matériau :
  0 toujours, 1 à moins de 48 m, 2 au-delà, 3 à moins de 20 m, 4 de 20 à 48 m. Bâtiments : version découpée (murs de près)
  et d'un seul tenant au loin ; véhicules : faces réorientées vers l'extérieur de près, silhouette en 2 boîtes au loin ;
  touffes et petits bouquets des arbres de près seulement.
- Personnages : `data/*_loin.mkm` (simplifier_glb.mjs 0.3 0.04 puis glb_vers_psp.py avec les mêmes options) au-delà de 14 m,
  animations et textures partagées avec le modèle complet (`modele_charger_loin`), personnages hors champ non dessinés.

## Beauté v0.7 : éclairage et décors (tout cuit dans la carte, coût quasi nul en jeu)
- Ombres portées des bâtiments sur le sol (`ombre_portee` : enveloppe de l'emprise + emprise décalée à l'opposé du soleil,
  carreaux de 1,5 m qui suivent le relief, bord doux par la rampe de `ombre.png`). PIÈGE : un alpha qui varie par sommet
  ne s'affiche pas dans PPSSPP ; garder l'alpha des sommets constant et faire le dégradé avec les UV.
- Occlusion ambiante par sommet : bas des murs, véhicules et troncs assombris sur 2 m, avec une teinte chaude (latérite).
- Personnages : 3 lumières GU (soleil chaud, ciel bleuté à l'opposé, reflet rouge-orangé du sol), ambiance plus basse.
- Ciel en 3 bandes (bleu profond, bleu clair, voile chaud) avant la brume.
- Sol : bords de rue irréguliers (bruit), traces plus sombres sur la latérite.
- Végétation : manguiers (houppier large et sombre), palmiers à huile (palmes en cartes découpées), teintes au hasard ;
  tirages à part (`rnd_v`, `rnd_d`) pour ne pas déplacer le reste de la carte.
- Objets : bidons jaunes, chaises en plastique, sacs devant les maisons, clôtures en bois, pierres (de près seulement),
  poteaux électriques avec fils le long des rues.
- Test : `make DEFS="-DTEST_VEHICULES -DTEST_HAUT"` = vue de dessus pour vérifier les ombres.

## Deuxième passe v0.8 : personnages, sol, bâtiments, arme
- Personnages de près (< 9 m) : versions détaillées `m23_hd.mkm` / `patrick_hd.mkm` (~10 000 triangles, tirées de
  `soldat_android_normal_v9.glb` simplifié à 0,26). De 9 à 16 m : modèle normal ; au-delà : `*_loin.mkm`. Les anciens
  fichiers restent ; si un `_hd` manque, le jeu prend le modèle normal.
- Ombres des personnages : plus de rond noir. Ombre portée allongée dans le sens opposé au soleil (longueur = taille x 0,62)
  + petite ellipse de contact sous les pieds (`monde_ombre_perso`), texture `monde/ombre_douce.png` (bord très doux).
  Les arbres utilisent aussi l'ombre douce.
- Bâtiments : cadres de fenêtres et de portes, appuis, volets (1 sur 2), grilles (maison_09 + 1 sur 4), marche en ciment
  devant la porte, couleur des murs variée, soubassement peint, bandeau sous le toit, hauteur de toit variée,
  poussière rouge au pied des murs (80 cm).
- Sol : plaques de poussière claire et zones humides plus sombres, traces de pneus le long des rues et de la route,
  cailloux gris-beige (de près seulement).
- Végétation : branches sur les feuillus, acacias (tronc fourchu, houppier plat en parasol).
- Véhicules : les 4x4 et minibus blancs ont chacun leur blanc (crème, beige, gris clair, sale) ; latérite sur le bas de caisse.
- Arme 1re personne : `bras_hd.mkm` = vrai AK texturé (`fusil_ak_detaille.glb`, Quantek Studio, CC BY 4.0) greffé à la
  place du fusil intégré du soldat (`outils/greffer_ak.mjs`, même placement que le jeu Godot), textures 256 px, reflet
  spéculaire du soleil sur le métal ; dessiné sans élimination des faces (modèle double face). `bras.mkm` est gardé.
  Commandes : `node greffer_ak.mjs soldat_android_normal_v9.glb fusil_ak_detaille.glb soldat_ak.glb 0.15` puis
  `glb_vers_psp.py soldat_ak.glb bras_hd.mkm --vue-fps --tex-psp 256 --ips 15 --clips debout_tir,debout_changer_arme`.
- Mémoire : data/ ~27 Mo → `PSP_LARGE_MEMORY = 1` (PSP-2000 et plus, PPSSPP). Une PSP-1000 (24 Mo) ne suffit plus.
- Triangles visibles du décor : ~21 000 de près, ~8 500 de loin (comme la v0.7).

## Finition v0.9
- Véhicules du kit Kenney (4x4, pick-up, minibus, camion) : couleurs de la palette reclassées en vrais matériaux
  (`vehicules_psp._kenney`, par couleur + hauteur) : vitres en verre sombre avec reflet du ciel, phares avant / feux
  arrière, pneus noirs et jantes métal, plastique noir des pare-chocs, peinture laquée (capot et toit plus clairs).
  Avant, une grande partie restait grise et les vitres étaient blanches : véhicule uniforme.
- Ombres : véhicules = ombre douce décalée à l'opposé du soleil (avant : ovale dur très noir) ; corps au sol = ombre
  allongée douce (`monde_ombre_corps`).
- Habitants : versions détaillées de près `homme/femme/garcon/vendeuse_hd.mkm` (~5 500-6 000 triangles, tirées des
  `*_android_leger.glb` v9 simplifiés à 0,8), même commande que les civils. Les anciens fichiers restent.
- Animations : transition entre deux clips en courbe en S sur 0,28 s (avant : fondu linéaire de 0,2 s).
- Marché : étals refaits (plateau sur pieds, étagère, pagne wax devant, bâche qui ploie, tas de tomates, plantains,
  oignons, sacs, bassines de mangues, cagettes). Tirage à part (`rnd_e`) et mêmes tirages sur `rnd` qu'avant :
  le reste de la carte (arbres, objets, collisions) ne bouge pas.
- Textures des murs (briques, enduit) passées de 128 à 256 px (VRAM 404 Ko utilisés, tout tient en VRAM).
- Compteurs (START puis SELECT en pause) : ajout du tas utilisé (données chargées, ~28 Mo).
- Mesure au départ de la partie (même scène) : v0.8 décor 30k tri / 248 appels, persos 28k / 347 ;
  v0.9 décor 31k / 251, persos 28k / 347.

## Prototypes v1.0 (à valider avant de généraliser)
Trois prototypes seulement ; le reste du jeu est inchangé (rien de la v0.9 supprimé).
- **Personnage** : `data/m23_v10.mkm` (proche, < 9 m, à la place de m23_hd s'il a les mêmes clips ; m23_hd reste dans data/). Fait dans Blender (`outils/blender/prototype_m23.py`, depuis soldat_complet_v9.glb) : peau cachée sous les habits retirée, tête séparée avec texture de visage 512 px, casque refait (bord, bande, jugulaire), rangers remodelées (semelle 3 étages, tige, laçage), ceinturon avec boucle et 2 poches, décimation par pièce (12,4k triangles). Conversion : `glb_vers_psp.py m23_v10.glb data/m23_v10.mkm --variante m23 --ips 10 --tex-psp 128 --clips debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death`.
- **Véhicule** : `modeles_sources/vehicules/4x4_makila_v10.glb` (`outils/blender/prototype_4x4.py`), 4x4 générique sans marque, ~3,3k triangles : roues rondes 24 segments + jantes 6 branches, rétroviseurs, phares ronds, pare-chocs, portières, galerie, roue de secours, snorkel. Remplace les 4x4 Kenney dans la carte (`vehicule_4x4_blanc`), collisions forcées identiques à la v0.9 ; l'ancienne entrée est gardée (`vehicule_4x4_kenney`).
- **Maison** : `maison_briques_v10()` dans construire_monde.py (interrupteur `PROTO_MAISON_V10`) pour les 76 maisons en briques : briques texturées, soubassement, piliers d'angle, linteaux et appuis, croisillons, volets entrouverts, porte à planches, marches, chevrons, rives, faîtage, pierres sur la tôle. Mêmes tirages aléatoires que la v0.9 (la carte ne bouge pas). Petits détails en LOD 3 (< 20 m). Découpe : triangles fins (< 0,35 m) découpés seulement au-delà de 6 m.
- **Validation** : `python3 outils/valider_modeles.py` (budgets de triangles, textures, UV, os/poids, clips obligatoires, mémoire principale et VRAM séparées). Code de sortie 1 en cas d'erreur.
- **Tests caméra fixe** : `-DTEST_PORTRAIT_M23`, `-DTEST_PORTRAIT_PRES`, `-DTEST_MAISON` ; `DATA=dossier outils/tester.sh …` pour comparer avec d'anciennes données.
- **Mesures (même scène, début de partie)** : décor 31k → 37k triangles, 251 → 280 appels ; personnages 28k inchangé ; VRAM 404 Ko (inchangée) ; tas 28 → 30 Mo. FPS réel à mesurer sur téléphone/PSP.

## Lot 1 v1.0 : personnages (Patrick + civils)
- `patrick_v10.mkm`, `homme/femme/garcon/vendeuse_v10.mkm` (8,9k à 11,2k triangles, de près) : `outils/blender/prototype_m23.py` (Patrick : variable `PATRICK=1`) et `prototype_civil.py` (civils, depuis les `*_pc_normal.glb` v9 : peau cachée retirée, visage séparé 512 px, allègement par pièce). Même squelette et mêmes clips que les anciens modèles (`valider_modeles.py` le contrôle).
- Le jeu charge le `_v10` s'il existe, sinon l'`_hd` (les `_hd` restent dans data/ mais ne sont plus chargés : même tas qu'avant, ~30 Mo). Pas encore remodelés : versions `_loin` et les autres civils.
- Test : `-DTEST_PORTRAIT -DTEST_CIV=N` (0 homme, 1 femme, 2 garçon, 3 vendeuse), `outils/portrait_civ.sh N sortie`.

## Lot 2 v1.0 : véhicules
- Pickup, microbus et camion remodélisés dans Blender (`outils/blender/vehicule_v10.py -- sortie.glb pickup|microbus|camion`, ~3k triangles chacun, sans marque : roues rondes à crampons, jantes, rétroviseurs, phares, pare-chocs, portières, benne / fourgon). Entrées `pickup_gris`, `microbus`, `camion` de `construire_monde.py` ; les anciens Kenney restent (`*_kenney`). Collisions forcées aux anciennes tailles, conduite non touchée. Peinture par instance (`COULEURS_V10`). Le camion n'apparaît pas dans la zone PSP (320 m) : il est prêt mais non visible en jeu.
- Pas refaits : taxi Toyota IST (déjà un vrai modèle) et moto Honda.

## Lot 3 v1.0 : bâtiments
- La construction de `maison_briques_v10()` est généralisée (paramètre `kind`) aux maisons crépies à véranda (37), longues en adobe (35), à cuisine extérieure (26) et peintes à barreaux (58), avec soubassement, piliers, linteaux, volets entrouverts, porte à planches, marches, planches de rive, chevrons, faîtière et pierres sur la tôle. Variantes : couleur de mur et de toit, volets ouverts ou non, menuiseries peintes ou bois, barreaux. Petits détails en LOD 1 / 3 (de près seulement).
- Les tirages aléatoires du chemin v0.9 sont consommés à vide (`NullGeo`), donc arbres, collisions et le reste de la carte ne bougent pas. Interrupteur : `PROTO_MAISON_V10 = False` rend les maisons de la v0.9.
- Pas refaits : cases rondes, pisé/chaume, planches à appentis, boutiques, étages, maisons endommagées, immeubles « ville/ ».
- Mesures : carte 16,9 Mo (+1,2 Mo), décor 38k triangles / 283 appels au départ, tas ~31,7 Mo.

## Lot 4 v1.0 : cases rondes, boutiques, étages (et corrections)
- `case_ronde_v10()` (12 cases) : mur à 12 pans sur soubassement, toit de chaume en 2 étages avec débord, sous-face sombre, bouts de poutres (de près), coiffe de paille, porte à planches avec cadre et marche, petite fenêtre. `renfort_boutique_v10()` (boutiques, boutiques à étage, maisons à balcon) : soubassement, piliers d'angle, ceintures béton, rideau métallique à lames, poteaux d'auvent, enseigne lettrée. Tirages sur `rnd_c` seulement (la carte ne bouge pas) ; même interrupteur `PROTO_MAISON_V10`.
- Corrections : fenêtres de pignon (z-fighting qui laissait un triangle vert) ; `valider_modeles.py` ne compte plus les `_hd` remplacés par un `_v10` (non chargés).
- Mesures au départ : décor 41k triangles / 287 appels, tas 32,6 Mo, carte 17,8 Mo. Mesure réelle de dev sur téléphone (lots 1 à 3) : 60 i/s.
- Pas refaits : maisons en planches à appentis, pisé/chaume rectangulaires, maisons endommagées, immeubles « ville/ », végétation.

## Lot 5 v1.0 : arbres et maisons en planches
- Arbres (manguiers et arbres communs) : empattements de racines et 1 touffe de feuillage en bordure de houppier, de près seulement (< 48 m). Maisons en planches : joints verticaux, poteaux d'angle, soubassement en pierres (de près). Tout utilise des générateurs à part (`rnd_a`) : `boule()` accepte maintenant `rnd=` (sinon elle consomme le générateur global et DÉCALE toute la forêt : piège rencontré et corrigé pendant ce lot).
- Mesures au départ : décor 42k triangles / 287 appels, tas 34,2 Mo, carte 19,4 Mo.

## Lot 6 v1.0 : bâtiments de la ville (église, école, château d'eau)
- `eglise_v10()` : soubassement, contreforts, fenêtres à cadre et tête en arc, corniches, portail à double battant, ouïes du clocher. `ecole_v10()` : cadres et appuis béton, pare-soleil, piliers d'angle, ceinture, porte à encadrement, auvent et perron. Château d'eau : croisillons, cerclage, calotte, échelle, socles. Aucun tirage aléatoire (la carte ne bouge pas). Piège : vue de loin, le tampon de profondeur 16 bits est grossier, les plaques superposées doivent être décalées d'au moins 5 cm (sinon éclats blancs).
- Test : `-DTEST_MAISON -DTEST_MX=.. -DTEST_MZ=.. -DTEST_MR=rayon`.

## Compiler
Chaîne pspdev (https://github.com/pspdev/pspdev) dans `/opt/pspdev` :
`export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin; cd src; make`
(`make DEFS=-DDEBUG` affiche position/santé dans la console ; `-DTEST_VICTOIRE` ne laisse qu'un M23 ; `-DTEST_VEHICULES` fait tourner la caméra de l'écran titre autour des véhicules.)
