# MAKILA PSP — Rapport final v1.1 (refonte graphique)

Base de référence : v1.0 lot 7 (commit e96e745). Version finale : commit 8d7f376, branche `psp`.
Zip : https://github.com/David-kini/TOBOSANA-TE/raw/psp/PSP/telecharger/MAKILA_PSP.zip

## A. Fichiers modifiés
- Moteur C : `src/main.c` (armes, voix, marche fluide, arme en espace caméra, ciel, ambiance), `src/monde.c` (ordre du sol près du joueur, dôme de ciel), `src/hud.c/.h` (affiche titre), `src/son.c/.h`, `src/Makefile` (ICON0/PIC1).
- Outils : `construire_monde.py` (éclairage hémisphérique, ciel couvert, ombres), `textures_vegetation.py`, `creer_sons.py`, `greffer_arme.mjs`, `grenade_glb.mjs`, `logo_psp.py`, scripts de test (`vues_test.sh`, `marche_test.sh`, `installer_outils.sh`, patch PPSSPP headless).
- Données : `kivunda.mkw`, `sons.bin`, `logo.bin`, `bras_machette.mkm`, `bras_grenade.mkm`, textures de végétation.
- Rien n'a été supprimé : anciens modèles et logo conservés.

## B. Améliorations visibles
- Éclairage hémisphérique cuit, ombres adoucies, ciel couvert « guerre » (nuages, fumées au loin), brume assortie.
- Ombres et traces au sol qui ne s'effacent plus près du joueur.
- Marche en 1re personne plus fluide (accélération lissée, caméra filtrée) ; arme qui ne tremble plus (dessinée dans le repère de la caméra).
- Armes : AK, machette, grenade (touche SELECT), explosion avec boule de feu, fumée, secousse.
- Sons réels (pas, tir, rafale), voix lingala de dev (recharge, blessé, tir, « aucun ennemi »).
- Écran titre avec l'affiche en plein écran.
- Feuillages et touffes en textures plus fines ; personnages lointains éclaircis.

## C. Avant / après
| Mesure | v1.0 (téléphone de dev) | v1.1 (émulateur du serveur) |
|---|---|---|
| Triangles décor | 42k | 44k |
| Appels de dessin décor | 276 | 288 |
| Triangles personnages | 26k | 32k |
| Appels personnages | 177 | 373 |
| Mémoire principale (tas) | 31 706 Ko | 38 688 Ko |
| VRAM textures | 404 Ko (libre 283) | 568 Ko (libre 119) |
| Images/s | 60 (mesuré sur téléphone) | 60 dans l'émulateur serveur |

Les chiffres v1.1 ne sont PAS mesurés sur le téléphone ni sur une vraie PSP : l'émulateur du serveur n'est pas représentatif. Le FPS v1.1 réel reste à mesurer avec les compteurs (START, SELECT, START). Les appels personnages ont augmenté (plus de modèles détaillés et de poses d'ambiance).

## D. Compilation
Compilé avec pspdev (`make -C src`), EBOOT normal sans option de test, zip reconstruit. `valider_modeles.py` : 0 erreur, 4 alertes (normales non unitaires sur les M23, PSP-1000 hors budget). Lancé dans PPSSPP headless : le jeu démarre et joue. Les sons n'ont pas pu être écoutés ici : seulement vérifiés au chargement.

## E. Captures avant / après (même caméra)
Dans `/mnt/project-files/captures/psp/` : `ombre_sol_zoom_avant_apres.png`, `arme_avant_apres.png`, `feuillages_avant_apres.png`, `contraste_persos_avant_apres.png`, `ciel_couvert_vues.png`, `armes_cycle_ak_machette_grenade.png`, dossier `v11_heure1_2` (référence v1.0).

## F. Problèmes restants
- Gain des feuillages modeste à l'œil ; le contraste des persos lointains reste subtil.
- Tremblement de l'arme et fluidité de marche non reproductibles en émulateur : à confirmer par dev sur son téléphone.
- Mémoire : 38,7 Mo de tas sur 40 Mo de budget, VRAM libre 119 Ko. Peu de marge.
- Autres voix encore en synthèse vocale ; une seule réplique par catégorie (tir / bas / cherche) au lieu de 5.
- Licences des sons et voix fournis par dev à confirmer.
- Pas d'effets de pluie, de poussière de véhicule ni d'étincelles (non faits).

## G. Suite proposée
1. dev valide sur téléphone : fluidité, arme, ciel (trop sombre ?), compteurs.
2. Recevoir les autres répliques (jusqu'à 5 par catégorie) et le GIF (où l'afficher).
3. Éventuelle pluie en particules (coût FPS) et effets de poussière, si le FPS réel le permet.
