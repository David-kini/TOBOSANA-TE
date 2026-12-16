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

Commandes : stick ou croix = avancer / tourner ; X = courir ; L = viser (verrouille un ennemi) ;
R = tirer ; Carré = recharger ; START = pause ; SELECT = afficher les images/seconde.

## Contenu
- `src/` : code C (pspdev / pspsdk). `make` → `EBOOT.PBP`. Squelettes animés par la puce graphique
  de la PSP (parties de 8 os, GU_WEIGHTS), sol en morceaux de 32 m, sol fin (2 m) près de la caméra.
- `data/` : données du jeu (à copier à côté de `EBOOT.PBP`).
  - `kivunda.mkw` : carte (sol, 106 bâtiments, étals, véhicules, ~1 300 arbres low-poly, collisions, points de départ).
  - `patrick.mkm`, `m23.mkm`, `homme.mkm`, `femme.mkm`, `garcon.mkm`, `vendeuse.mkm` : personnages.
- `modeles_sources/` : versions PSP allégées des personnages (glb, ~2 500 à 5 300 triangles), AJOUTÉES À CÔTÉ
  des originaux du jeu PC (rien n'est supprimé ni remplacé).
- `outils/`
  - `simplifier_glb.mjs` : allègement (gltf-transform + meshoptimizer) : `node simplifier_glb.mjs entree.glb sortie.glb 0.35 0.02 non`.
  - `glb_vers_psp.py` : glb → `.mkm` (textures « cuites » en couleurs de sommets, animations précalculées).
    Ex. : `python3 glb_vers_psp.py modeles_sources/soldat.glb data/m23.mkm --variante m23 --eclaircir 1.15 --clips debout_arme,debout_marche,debout_course,debout_tir,debout_changer_arme,HitReaction,Death`
  - `construire_monde.py` : plan du jeu PC (`PLANS/zone_kivunda_plan.json`) + `monde/kivunda_terrain.json` → `data/kivunda.mkw`.
  - `monde/kivunda_terrain.json` vient du jeu PC : `godot --headless --path . res://SCENES/monde.tscn -- --psp-export=CHEMIN.json --carte=kivunda --profil=WEB` (TESTS/psp_export.gd).
  - `tester.sh` : lance le jeu dans PPSSPPHeadless avec des appuis programmés et prend des captures.

## Compiler
Chaîne pspdev (https://github.com/pspdev/pspdev) dans `/opt/pspdev` :
`export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin; cd src; make`
(`make DEFS=-DDEBUG` affiche position/santé dans la console ; `-DTEST_VICTOIRE` ne laisse qu'un M23.)
