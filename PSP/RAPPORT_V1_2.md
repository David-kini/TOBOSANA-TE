# MAKILA PSP — Rapport v1.2 (système de campagne, checkpoints, sauvegarde)

Base : v1.1. Version finale : branche `psp`. EBOOT : `PSP/src/EBOOT.PBP` ; archive : `PSP/telecharger/MAKILA_PSP.zip` (copie dans `/mnt/project-files/psp/`).
Lien : https://github.com/David-kini/TOBOSANA-TE/raw/psp/PSP/telecharger/MAKILA_PSP.zip

## A. État initial et systèmes réutilisés
La v1.1 avait déjà : un écran titre (affiche plein écran), une introduction, la scène de jeu, une pause (texte « PAUSE » seulement), l'écran de mort (X = recommencer toute la carte), l'écran de victoire (condition réelle : `m23_restants == 0`), le chargement de Patrick et de la carte (`nouvelle_partie()` à partir des points de la carte), la mort de Patrick (`blesser()`), l'objectif « Libère Kivunda ». Tout est conservé et réutilisé : un checkpoint restaure l'état en rappelant `nouvelle_partie()`, puis applique les données sauvegardées. Aucun deuxième chargeur de carte, aucune nouvelle mécanique de mort, ni changement de commandes ou de graphismes. Aucune mission 2 n'a été créée.

## B. Fichiers modifiés
- `src/campagne.c`, `src/campagne.h` (nouveaux) : structure de campagne, états, sérialisation, sauvegarde sûre sur Memory Stick. Logique pure, sans rendu.
- `src/main.c` : menu principal, menu pause, options, crédits, confirmations, checkpoints, reprise, victoire/mort branchées sur la campagne ; crochets de test (`TEST_PREELIMINE`, `TEST_MOURIR`, `TEST_GAGNER`, `TEST_ECHELLE`, tous désactivés par défaut).
- `src/son.c`, `src/son.h` : `son_volume()` (volume général et volume des voix pour le menu Options).
- `src/Makefile` : ajout de `campagne.o` et de la dépendance `campagne.h`.
- `outils/tester.sh` : efface la sauvegarde avant chaque test (sauf `KEEP_SAVE=1`).
- `ETAT_DU_JEU.md`, `RAPPORT_V1_2.md`.

## C. Système de campagne
États de campagne : `CAMP_NOUVELLE`, `CAMP_ACTIVE`, `CAMP_MISSION_TERMINEE`. États de mission : `MISSION_NON_COMMENCEE`, `MISSION_BRIEFING`, `MISSION_EN_COURS`, `MISSION_EN_PAUSE`, `MISSION_ECHOUEE`, `MISSION_TERMINEE` (le briefing est déclaré mais l'introduction existante reste gérée par la scène `S_INTRO`).
Transitions : Nouvelle partie → introduction → mission en cours (checkpoint 0 écrit) ; pause ↔ en cours ; mort → échouée → reprise au checkpoint → en cours ; plus aucun M23 → terminée (écrite sur le disque).
La campagne contient : identifiant, version du format, mission (01), état de campagne, état de mission, dernier checkpoint, objectifs validés (bit « Libère Kivunda »), masque des missions terminées.

## D. Checkpoints
Quatre checkpoints : 0 = départ de mission ; 1, 2, 3 = 4, 8 et 12 combattants M23 éliminés. Un checkpoint n'est pris que si Patrick est vivant, ne recharge pas et qu'aucun M23 alerté n'est à moins de 40 m (sinon il est repoussé jusqu'à ce que ce soit calme). Ce choix des seuils est une décision de conception de cette version, à valider.
Données : position, cap, santé, arme, munitions, réserve, grenades, masque des M23 éliminés, habitants touchés, objectifs. Aucun pointeur.
Reprise : `nouvelle_partie()` puis les M23 éliminés le restent (et ne redonnent pas de munitions), Patrick est replacé (poussé hors des obstacles), santé/munitions/arme restaurées. Les M23 vivants repartent à leur position de départ en état calme (le moteur ne mémorise pas leur état individuel : limite connue).
Notification « POINT DE CONTRÔLE ENREGISTRÉ » (bandeau discret, bruit de rechargement existant).

## E. Sauvegarde
Fichier `ms0:/PSP/SAVEDATA/MAKILA00000/DATA.BIN`, 48 octets : en-tête `MKSV`, version (1), taille, puis les champs de la section D, puis un CRC-32.
Écriture : `DATA.NEW` écrit, relu et vérifié ; `DATA.BIN` devient `DATA.OLD`, `DATA.NEW` devient `DATA.BIN`, `DATA.OLD` est supprimé. Lecture : `DATA.BIN`, sinon `DATA.OLD` (coupure entre deux renommages). L'ancienne sauvegarde n'est jamais détruite avant qu'une nouvelle soit valide. Contrôles : en-tête, version, taille, CRC, valeurs plausibles. Messages clairs en cas d'échec. Écritures seulement aux checkpoints, au début de mission et à la victoire.
Limite : fichiers simples, sans `PARAM.SFO` signé : le menu de la PSP n'affiche pas cette sauvegarde (à vérifier sur une vraie PSP : l'écriture directe dans SAVEDATA y est possible mais n'a pas été testée sur matériel).

## F. Menu
Menu principal sur l'affiche : NOUVELLE PARTIE, CONTINUER (grisé sans sauvegarde valide, affiche « Point de contrôle n/3 » ou « Mission 01 terminée »), OPTIONS (volume général, volume des voix, vue 1re/3e personne), CRÉDITS (informations réelles, licences à jour dans les fichiers CREDITS), QUITTER. Haut/bas, Croix, Rond. Confirmation avant d'écraser une progression (ou un fichier invalide). Menu pause : REPRENDRE, RECOMMENCER AU CHECKPOINT, RECOMMENCER LA MISSION (avec confirmation), OPTIONS, RETOUR AU MENU PRINCIPAL ; le jeu est réellement suspendu. Écran de mort : X = reprise au dernier checkpoint, Rond = menu. Victoire : « MISSION 01 TERMINÉE », X = rejouer, Rond = menu.
Non fait : sons de navigation dédiés (un son existant est réutilisé), les options ne sont pas sauvegardées entre deux lancements, pas de réglage de sensibilité (non configurable dans le moteur).

## G. Tests (PPSSPP headless sur le serveur, captures dans `captures/psp/v12_campagne/`)
Pour atteindre vite les situations, des options de compilation de test (désactivées dans le jeu livré) éliminent des M23 ou tuent Patrick à un instant donné ; la logique testée est la vraie.
1. Premier lancement : menu, CONTINUER grisé : OK.
2. Nouvelle partie : intro, Kivunda, Patrick initialisé, DATA.BIN créé (checkpoint 0) : OK.
3. Checkpoint : notification, fichier écrit (cp=1, 5 M23 éliminés) : OK.
4. Mort : écran de mort, X, reprise au checkpoint (8 M23 restants, santé 100, 30 munitions) : OK.
5. Fermeture : fichier présent après la fin du processus : OK.
6. Continuer après relance : CONTINUER actif, « Point de contrôle 1/3 », reprise au bon état : OK.
7. Pause, reprise, recommencer au checkpoint, retour au menu : OK.
8. Recommencer la mission : confirmation, 13 M23 de nouveau, sauvegarde remise au départ : OK.
9. Victoire (condition réelle) : écran « MISSION 01 TERMINÉE », fichier (état terminée), menu « Mission 01 terminée », rejouer : OK.
10. Sauvegardes invalides : tronquée, autre version, CRC faux, fichier vide : CONTINUER refusé avec explication, fichier non écrasé ; DATA.BIN abîmé + DATA.OLD valide : récupération : OK.
11. Répétition : 3 checkpoints, 2 morts, 2 reprises, retour au menu, continuer : OK, mémoire principale identique avant/après (38 688 Ko).
Aussi : QUITTER termine le jeu ; options : volumes réglables (descente 100 → 70 % vérifiée à l'écran). `vues_test.sh` relancé : les 8 vues ont le même rendu que la v1.1 (aucune modification graphique).
Non testé : vraie PSP, téléphone de dev, audio (rien n'est écoutable sur le serveur), option « volume des voix ».

## H. Performances
| | v1.1 | v1.2 |
|---|---|---|
| Mémoire principale (compteur du jeu) | 38 688 Ko | 38 688 Ko |
| VRAM textures | 568 Ko (119 Ko libres) | 568 Ko (119 Ko libres) |
| Décor / personnages (même scène) | 44k tri, 288 appels / 32k, 373 | identique |
| Taille EBOOT.PBP | 613 454 octets | 625 262 octets |
Aucune allocation ajoutée pendant la partie. Les 60 i/s sont ceux de l'émulateur du serveur, non représentatifs d'une PSP. Le FPS réel de la v1.2 n'a pas été mesuré. La PSP-1000 reste hors budget mémoire (≈ 38,7 Mo pour 32 Mo de RAM, dont une partie système).

## I. Défauts restants
- Les M23 vivants ne gardent pas leur position après un checkpoint.
- Sauvegarde non visible dans le menu natif de la PSP (pas de PARAM.SFO) ; non testée sur matériel.
- Options non persistantes ; pas de sensibilité de caméra.
- Seuils des checkpoints (4/8/12) à valider avec dev.
- Après une victoire, CONTINUER relance la mission depuis le début (la réussite est mémorisée).

## J. Livraison
EBOOT : `PSP/src/EBOOT.PBP`. Archive : `PSP/telecharger/MAKILA_PSP.zip`.
