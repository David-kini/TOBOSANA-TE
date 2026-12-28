# MAKILA PSP — État actuel du jeu : version 1.6 (22/12/2026)

> **28/12 : version la plus récente, branche `psp-nouveaux-soldats` (les personnages de la prairie remplacent les soldats du jeu ; toutes les villes refaites).** Voir `RAPPORT_NOUVEAUX_SOLDATS.md` et `RAPPORT_VILLES_AVANCEES.md`.

> **27/12, soir : branche `psp-bataille-prairie` (la première mission se passe sur la prairie au crépuscule).** Voir `RAPPORT_BATAILLE_PRAIRIE.md`.

> **27/12 : branche `psp-modernisation`, 19 missions.** Voir `RAPPORT_AMELIORATION_MAKILA.md`.

> **24/12 : version à essayer, branche `psp-reperes`.** Voir `RAPPORT_REPERES.md`, `RAPPORT_EN_LIGNE.md` et `RAPPORT_VERSION_REUNIE.md`.

13 missions jouables avec cinématiques sur 7 cartes : Kivunda (1 à 4), Mabila (5, 6), Pinga (7, 12), camps (8, 10), Mabila en ruines (9), Goma (11), Minova (13). Voix de l'histoire pas encore enregistrées. Détail : `rapports/RAPPORT_V1_6.md`. Ce qui suit décrit la v1.2 et reste valable pour les commandes.

# MAKILA PSP : état du jeu

> **Version actuelle : 1.5 (22/12/2026)**, 13 missions sur 6 cartes. À jour : `RAPPORT_V1_5.md` (véhicules, fuite vers les camps, liste de ce qui reste à modifier) et `RAPPORT_MISSIONS_2012.md`. Le texte ci-dessous décrit la version 1.2 et reste pour mémoire.

Vrai jeu PSP (homebrew en C, pspdev/sceGu), joué sur téléphone avec PPSSPP. Dépôt privé `David-kini/TOBOSANA-TE`, branche `psp`, dossier `PSP/`.
Téléchargement : https://github.com/David-kini/TOBOSANA-TE/raw/psp/PSP/telecharger/MAKILA_PSP.zip (contient `MAKILA/EBOOT.PBP` et `data/`).

## Ce qui est jouable
- **Une seule carte** : Kivunda (zone de 320 m, territoire de Rutshuru). Pas d'autres cartes.
- **Héros** : Patrick, en 1re personne par défaut (style Call of Duty PSP), 3e personne possible.
- **Ennemis** : 13 combattants M23 (certains à couvert), qui tirent à distance.
- **Civils** : 13 habitants (4 modèles : homme, femme, garçon, vendeuse), animés (marche, panique, peur, chute).
- **Décor** : villages de maisons en briques, crépi, adobe et pisé (156), cases rondes, boutiques, église, école, château d'eau, véhicules (4x4, pick-up, microbus, taxi, citadine, moto), forêt, poteaux et fils, clôtures, objets.
- **Campagne (v1.2)** : menu principal (Nouvelle partie, Continuer, Options, Crédits, Quitter), 4 points de contrôle (départ, 4, 8 et 12 M23 éliminés), sauvegarde automatique sur le Memory Stick (`ms0:/PSP/SAVEDATA/MAKILA00000/DATA.BIN`), reprise au dernier point de contrôle après la mort, menu pause complet, écran « MISSION 01 TERMINÉE ». Détail : `RAPPORT_V1_2.md`.
- **Écrans** : titre (affiche plein écran), intro, jeu, pause, mort, victoire. Icône et fond du menu PSP = l'affiche de dev (logos Sony rognés).

## Commandes
- Stick : avancer et pas de côté ; poussé à fond vers l'avant 0,4 s : courir. Carré / rond : tourner. Triangle / croix (X) : regarder haut/bas.
- Croix directionnelle (24/12, demande de dev) : bas = s'accroupir / se relever, haut = changer d'arme, gauche / droite = fiche des armes (`src/armurerie.c`). SELECT : recharger. R : tirer (AK en rafale, coup de machette, lancer de grenade).
- L : viser (se relever du couvert), appui bref = activer / désactiver, appui maintenu = tant qu'on tient ; visée par arme dans `src/visee.c` ; L + SELECT : bascule 1re/3e personne.
- START : menu pause. Menus : haut/bas, Croix, Rond. Compteurs de performance : START, SELECT, START.
- Difficulté facile / normal / difficile : à chaque nouvelle partie, dans les options, dans le choix du niveau (table `DIFF` de `src/main.c`).
- Ville : foule, blessés, bataille autour (`src/ville.c`), maisons ouvertes (`src/maisons.c`). Voir RAPPORT_VILLE_GUERRE.md.
- Couvert automatique derrière un obstacle bas (accroupi) ; se pencher près d'un coin avec L.

## Son
- Pas (sons réels), tir et rafale (sons de dev), impacts, explosion, machette.
- Voix lingala de dev pour Patrick : recharge, blessé (≤ 50 % puis ≤ 20 % de vie), tir, « aucun ennemi en vue ». Une seule réplique par catégorie pour l'instant (dev veut jusqu'à 5).
- Voix des M23 et des habitants : synthèse vocale (espeak-ng), pas de vraies voix.
- Pas de son d'ambiance (retiré à la demande de dev). Les sons n'ont jamais été écoutés côté développement (pas d'audio sur le serveur).

## Graphismes
- Textures 8 bits (palette) avec mipmaps, éclairage cuit hémisphérique, ombres portées et ombres de personnages, ciel couvert « de guerre » avec fumées, brume, végétation en plans croisés texturés, 3 niveaux de détail pour décor et personnages, personnages « v10 » remodélisés (Patrick, M23, civils).

## Mesures (à lire avec prudence)
| | v1.0 (téléphone de dev) | v1.1 (émulateur du serveur) |
|---|---|---|
| Images/s | 60 | 60 (non représentatif d'une vraie PSP) |
| Décor | 42k triangles, 276 appels | 44k, 288 |
| Personnages | 26k, 177 appels | 32k, 373 |
| Mémoire principale | 31,7 Mo | 38,7 Mo |
| VRAM textures | 404 Ko | 568 Ko (119 Ko libres) |
Le FPS réel de la v1.1 sur téléphone n'est pas encore mesuré. Les données pèsent ~55 Mo : ne tient pas sur une PSP-1000 (mémoire large requise, PSP-2000 et suivantes, ou PPSSPP).

## Limites connues
- Une seule carte et une seule mission (« Libère Kivunda ») ; le système de campagne est prêt pour d'autres missions mais aucune n'existe.
- Sauvegarde : fichier simple sans PARAM.SFO (non visible dans le menu natif de la PSP) ; non testée sur vraie PSP. Les M23 vivants repartent de leur position de départ à la reprise.
- Peu de marge mémoire (tas et VRAM).
- Une réplique de voix par catégorie ; autres voix robotiques.
- Licences des sons et voix fournis par dev à confirmer (voir `outils/sons_libres/CREDITS_SONS.md` et `/mnt/project-files/credits/CREDITS_ASSETS.md`). Licence du Toyota IST et de la Honda (venus du dépôt GTA-BOMA-MAP) inconnue : à vérifier avant toute publication.
- Fluidité de la marche et tremblement de l'arme corrigés mais seulement vérifiés en émulateur serveur.
- Ajouté le 19/12 : étincelles aux impacts durs, recul lissé de l'arme, sous-titres français. Non fait : pluie, poussière de véhicules (ils sont tous garés), végétation animée, GIF de dev, autres cartes, refonte du HUD.

## Pour reconstruire
`bash outils/installer_outils.sh` (conteneur neuf), puis `export PSPDEV=/opt/pspdev PATH=$PATH:/opt/pspdev/bin; make -C src; bash outils/livrer.sh`. Tests : `outils/tester.sh`, `outils/vues_test.sh`. Après toute reconstruction de la carte, vérifier : arbres 1301, M23 13, civils 13, boîtes 118, cercles 1097.
Rapport détaillé v1.1 : `/mnt/project-files/psp/rapports/RAPPORT_V1_1.md`.
