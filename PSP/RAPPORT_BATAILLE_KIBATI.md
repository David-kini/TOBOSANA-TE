# La grande bataille d'ouverture : la plaine de Kibati (26/12)

Branche privée `psp-bataille-kibati` = `psp-histoire-camp` + ce travail. Rien sur le site.

> **27/12** : la bataille est une scène du futur (Patrick soldat), avec deux scènes de machettes, des véhicules téléchargés et un terrain refait. Voir `RAPPORT_AMELIORATION_MAKILA.md`.

## Place dans le jeu
Mission interne 19, affichée « Prologue » (00 dans la liste des niveaux). NOUVELLE PARTIE l'ouvre ; à la fin, le jeu enchaîne sur l'introduction historique puis Kivunda, juillet 2012 (« un an plus tôt »). Les autres missions gardent leur numéro. Une ancienne sauvegarde reste lisible ; la mission 19 y est jouable par CHOISIR UN NIVEAU.

## Faits et invention
- 28 août 2013 : les FARDC, avec hélicoptères et artillerie, attaquent le M23 entre Kibati et Kibumba ; hauteurs de Kibati prises le 30. https://www.strategypage.com/qnd/congo/20130909.aspx
- 30 août : le M23 annonce son retrait ; les FARDC occupent les collines le 31. https://www.aljazeera.com/news/2013/8/31/congolese-armed-forces-occupy-rebel-positions
- Inventés : la présence de Patrick, tous les dialogues, les six tâches, le terrain exact.

## Déroulement (`src/bataille.c`)
| Étape | Contenu |
|---|---|
| 0 | cinématique, puis tâche 1 : tenir la ligne 50 s |
| 1 | tâche 2 : quatre snipers sur les collines (reflet, puis tir) |
| 2 | tâche 3 : le camion en travers de la route (bombe ou balles) |
| 3 | tâche 4 : deux voitures à mitrailleuse |
| 4 | tâche 5 : trois hommes au mortier, colline ouest |
| 5 | tâche 6 : tenir jusqu'aux renforts ; le chronomètre complète à 5 minutes de combat (60 s au moins) |
| 6 | le char et l'hélicoptère arrivent, le M23 fuit, poursuite jusqu'à l'hélicoptère |
| 7 | Patrick tire de la porte : quatre véhicules et les fuyards, 66 à 95 s, puis la fin |

Chaque étape est un point de contrôle. Le M23 et les FARDC reçoivent des renforts sans fin jusqu'à l'étape 6. Aucun civil.

## Réglages (haut de `bataille.c`)
`B_COMBAT_MIN` (300 s), `B_LIGNE`, `B_VOL`, `B_M23` (M23 vivants autour de Patrick : 8, 13, 16 selon la difficulté), `FIG_MAX` (26 figurants au loin), `B_FRONT` (ligne de front par étape).
Armes de départ : AK-47, Dragunov, VSS, fusil à pompe, Scorpion, pistolet, machette, grenades, bombe. L'arme laser a été retirée le 27/12 à la demande de dev.

## Fichiers
- Carte : `outils/plan_kibati.py`, puis `MAKILA_ZONE=kibati python3 outils/construire_monde.py` (`outils/decor_kibati.py` pour le décor). Climat « couchant » : `climat.c`.
- Soldats : `outils/fardc_pro.sh`. Véhicules : `outils/vehicules_kibati.sh`. Sons : `outils/sons_bataille.py`.
- Textes : `R_M19_*` (français et lingala).

## Essais
`make DEFS="-DTEST_AUTO -DTEST_MISSION=19 -DTEST_ETAPE=k"` ; `TEST_VOL_T` (avancer le vol), `TEST_COURT` (durée de la tâche 6), `TEST_INVULN`.
Piège trouvé : sur PSP, `sinf` devient très lente au-delà de 200 radians (le drapeau faisait tomber le jeu à 30 i/s après 40 s) ; ramener l'angle avec `fmodf`.

## Limites
- Joué par un pilote automatique à l'émulateur ; jamais par un joueur, ni sur téléphone, ni sur vraie PSP. Sons non écoutés, difficulté à régler après essai.
- Dialogues écrits par Claude, lingala écrit par une IA : à relire.
- Versions web, Android et PS2 pas refaites.
