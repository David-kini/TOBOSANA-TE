# Rapport d'amélioration de MAKILA PSP (nuit du 27/12)

Branche privée `psp-modernisation`, partie de `psp-bataille-kibati`. Point de retour : étiquette locale `avant-modernisation-27-12` (commit 23b9953). Rien n'a été mis sur le site.

## A. État initial

**Architecture.** Jeu PSP en C (PSPSDK, sceGu) : `src/main.c` inclut les modules de jeu (`kivunda2012.c`, `bataille.c`, `partie_camp.c`...) ; `monde.c` dessine les cartes `.mkw`, `perso.c` les modèles `.mkm`, `climat.c` le ciel, `feu.c` les particules, `hud.c` l'écran 2D, `campagne.c` la sauvegarde. Les cartes sont fabriquées par `outils/construire_monde.py`.

**Mesure de départ.** Les 19 missions ont été lancées à l'émulateur avant tout changement : aucun plantage, 58 à 60 images/s le plus souvent, minimum 50 en mission 2. Neuf missions (8 à 10, 12 à 17 et 19) étaient en pause pendant une partie de cette mesure.

| Système | État trouvé | Fichiers | Amélioration faite |
|---|---|---|---|
| Moteur, rendu | sain, 60 i/s à l'émulateur | `main.c`, `monde.c`, `perso.c` | aucun changement de moteur |
| Packs 01 à 03 (maisons, végétation, sols) | déjà dans Kivunda, la fuite, les camps et les villes | `outils/decor_*.py` | vérifiés ; complétés dans la plaine de Kibati |
| Climat | gris dans les missions 3 à 7, orange saturé dans la bataille | `climat.c` | cinq climats refaits ou ajoutés, un ciel par mission |
| HUD | lisible mais panneaux noirs, radar sans camps ni nord | `main.c`, `bataille.c`, `postes.c` | santé, radar, objectif, ennemis et arme refaits |
| Combat | grande étoile jaune au tir, disques plats aux explosions | `feu.c`, `main.c`, `ville.c` | flammes courtes, boule de feu puis fumée, poussière d'impact |
| Véhicules | modèles simples, aucune trace de dégâts | `kivunda2012.c`, `bataille.c` | modèles téléchargés, fumée progressive |
| Personnages | Patrick en civil dans la bataille | `bataille.c`, `armes.c` | tenue de soldat, bras et gants ; modèles d'origine gardés |
| Missions, sauvegardes, commandes | en ordre | `campagne.c`, `kivunda2012.c` | inchangées |
| Sons | en ordre | `son.c`, `data/sons.bin` | deux sons discrets d'objectif |

## B. Travail effectué

**Bataille d'ouverture (demandes de dev, 03h38 à 03h40).**
- Elle est annoncée comme une scène du futur : « Ceci n'est pas encore arrivé. Dans un an, Patrick sera soldat. »
- Deux scènes où le M23 tue des soldats à la machette : avant la bataille, et après la tâche 4. En jeu, un coup de machette du M23 peut aussi couper un soldat anonyme. Aucun civil, aucun enfant.
- L'arme laser est retirée. La lumière des tirs est petite, douce et brève.
- L'hélicoptère est détaillé ; Patrick y tient une mitrailleuse PKP avec ses mains gantées. Un Mi-24 l'escorte.
- Pick-up, camions et blindé téléchargés, allégés, repeints : camouflage et drapeau pour les FARDC, peinture ternie pour le M23.

**Tout le jeu.**
- Climat : matin bleu (1, 2), voile léger (3, 4), fin d'après-midi (5, 6), soir doré (7), puis la nuit des barques. Goma et le camp assiégé passent de couvert à voilé. Plaine de Kibati : soleil bas, brume pêche, bleu pâle, d'après l'image de référence.
- HUD : santé à quatre segments qui change de couleur et tressaille au coup reçu ; radar avec nord, ennemis en losange rouge, alliés en carré vert, habitants en point blanc ; sous-titres longs au-dessus du cadre de l'arme ; une ligne d'objectif avec les points de contrôle passés et la distance ; annonces qui glissent, avec un son.
- Combat : explosions en boule de feu puis fumée, moins de particules au loin ; éclats fins ; véhicules touchés qui fument clair sous 70 %, noir sous 35 %.

**Nouveaux fichiers de données.** `patrick_soldat` (3 distances), `bras_soldat_long`, `bras_soldat_main`, `hilux_fardc`, `hilux_m23`, `camion2_rdc`, `camion2_m23` (2 distances chacun), `helico2_fardc`, `helico_mi24`, `blinde_fardc`. Modifiés : `kibati.mkw`, `sons.bin`. Les anciens fichiers sont tous gardés.

**Outils ajoutés.** `textures_kibati.py`, `sons_interface.py`, `patrick_soldat.sh`, `vehicules_telecharges.sh`, `blender/vehicule_telecharge.py`.

**Silhouettes.** Six modèles `*_silhouette.mkm` pour les soldats éloignés des FARDC et du M23, fabriqués par `outils/silhouettes_mkm.py` ; les versions détaillées restent.

**Licences.** Six modèles CC BY 4.0, crédités dans `CREDITS.txt` ; originaux et licences dans `modeles_sources/vehicules/telecharges/`. Un Mi-8 et un BTR-80 ont été écartés, faute de licence sûre.

## C. Résultats graphiques

Voir `captures_modernisation/avant_apres.png`. La plaine de Kibati a des sacs de sable arrondis en toile, 13 500 touffes d'herbe dorée et un sol ocre plus clair. Les grandes herbes sont plus basses là où l'on se bat, pour ne cacher personne. Collisions, dimensions et coordonnées des missions inchangées.

## D. Technique

- **Compilation** : `make` sans erreur avec PSPSDK.
- **Triangles des personnages et véhicules, par image (bataille)** : 71 000 en moyenne, 97 000 au plus avant les travaux ; environ 47 000 en moyenne sur le front à la fin. En vol, 62 000 en moyenne et 92 000 au plus, avant un dernier allégement non remesuré. Soldats au-delà de 30 m : silhouettes de 666 à 764 triangles.
- **Décor de la bataille** : 24 000 à 41 000 triangles par image, 72 000 au plus, davantage qu'avant (herbes, sacs).
- **Mémoire occupée** : bataille 35,4 Mo avant, 42,2 Mo après ; Kivunda 50,4 Mo avant, 50,7 Mo après. Kivunda reste proche de la limite : tout ajout sur cette carte doit être compensé.
- **Images par seconde (émulateur)** : 58 au minimum, 59,3 à 59,9 en moyenne. L'émulateur ne reproduit pas la vitesse du processeur graphique de la PSP.
- **Temps de chargement** : non mesuré, l'émulateur lit les fichiers trop vite pour que le chiffre ait un sens. La carte de Kibati passe de 5,9 à 8,6 Mo, son chargement sera donc plus long.
- **PPSSPP** : testé avec la version sans écran, sur ordinateur. **Vraie PSP : non testée.**

## E. Essais

Tous joués par un pilote automatique, sans mort possible du joueur.

| Essai | Résultat |
|---|---|
| 19 missions lancées une par une, deux passages | réussi, aucun plantage |
| Passage de la bataille à la mission 1 | échoué d'abord, réussi après correction |
| Sauvegarde, puis reprise au point de contrôle 1 | réussi |
| Deux scènes de machettes, tir, vol en hélicoptère | vus à l'écran, réussi |
| Archives légère et complète | contrôle d'intégrité réussi |

**Bug trouvé et corrigé.** Après la bataille, la mission 1 était injouable : la carte de Kivunda se chargeait alors que les nouveaux modèles de la bataille occupaient encore la mémoire. Ils sont maintenant libérés avant (`charger_carte`, `main.c`). Vérifié avec et sans la correction. Les deux passages des 19 missions datent d'avant cette correction et d'avant le déplacement des longs sous-titres ; seuls la bataille et la mission 1 ont été relancées depuis.

**Non fait.** Téléphone ; vraie PSP ; écoute des sons ; difficulté jouée par une personne ; missions jouées en entier d'un bout à l'autre ; versions web, Android et PS2.

## F. Captures

`captures_modernisation/` : `avant_apres.png` (six comparaisons), `bataille.png`, `machettes.png`, `missions.png`.

## G. Installation

1. Décompresser `MAKILA_PSP_complet.zip` (tout le jeu) ou `MAKILA_PSP_leger.zip` (villes à télécharger).
2. PPSSPP : ouvrir `MAKILA/EBOOT.PBP`. PSP : copier le dossier `MAKILA` dans `ms0:/PSP/GAME/`.
3. Compiler : `cd PSP/src && make`. Carte : `MAKILA_ZONE=kibati python3 outils/construire_monde.py`.

## H. Reste à faire

- Essai par dev sur téléphone : difficulté, sons, confort de l'hélicoptère.
- Animations : les gestes de marche, de tir et de mort sont ceux d'avant ; seuls les gestes des scènes de machettes sont nouveaux.
- Versions web, Android et PS2 à refaire si cette version est validée.
- À relire : les six nouvelles répliques, surtout en lingala (écrites par une IA).
- Choix à valider : l'hélicoptère de transport est un UH-60 (le Mi-24, lui, est bien utilisé par les FARDC).
