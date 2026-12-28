# Les commandes de la prairie dans MAKILA (28 décembre 2026)

Demande de dev : prendre ce qui est dans la prairie d'essai (commandes, marche, animations, sons) et le mettre dans MAKILA à la place de l'ancien, sans rien réécrire.

## Ce qui vient de la prairie, tel quel

- Le corps de Patrick, ses gestes (debout, accroupi, couché, ramper, viser, recharger, changer d'arme, trois coups de machette), ses pas dans l'herbe, les bruits d'armes, la flamme, la fumée et les douilles.
- Sa vue : par-dessus l'épaule, plus près quand il vise, dans la lunette avec le Dragunov et le VSS.
- Ses fichiers : `data/heros*.bin` et onze bruits à la suite de `data/sons.bin` (`outils/heros/exporter_heros.py` les recopie). Son code : `src/he_persos.c`, `he_armes.c`, `he_tirs.c`, `heros.c`.

## Boutons à pied

| Bouton | Action |
|---|---|
| Stick | marcher, courir |
| Carré, Rond, Triangle, Croix | regarder à gauche, à droite, en haut, en bas |
| L | viser (appui bref : garder la visée) |
| R | tirer ou frapper |
| Croix directionnelle bas | accroupi, puis couché, puis debout |
| Croix directionnelle haut | arme suivante ; maintenu : planche des armes |
| Croix directionnelle gauche, droite | arme précédente, arme suivante |
| SELECT | recharger |
| START | pause |

## Boutons qui se contredisaient

- Gauche et droite changeaient de personnage dans la prairie. MAKILA n'a que Patrick : ils changent d'arme.
- L + SELECT changeait la vue. SELECT recharge toujours ; la vue se choisit dans OPTIONS (à l'épaule, en recul, tout près, première personne).
- Quartier d'essai : la vue de haut passe de Triangle à SELECT.
- Conduite, barques, hélicoptère, mitrailleuse du camion, scènes filmées et menus : inchangés.

## Changé en plus, pour que cela marche dans les villes

- Caméra : les feuillages, un compagnon, un mur, un linteau ou un plafond ne cachent plus Patrick ; elle reste dans la grotte.
- Les bras de la première personne ne sont chargés que lorsqu'ils servent : 3,3 Mo libres dans Kivunda au lieu de 0,9 (l'ancienne mesure de mémoire était fausse).
- En ligne, Patrick porte le treillis du début à la fin, comme les autres joueurs le voyaient déjà.
- L'AK de Patrick a le bruit de tir de la prairie.

## Essais (émulateur PPSSPP, sans téléphone)

- Les 19 missions, une minute chacune avec un pilote automatique, captures regardées ; passages bataille vers Kivunda et Kivunda vers la fuite en camion, puis conduite.
- Au stick simulé : Kivunda, Goma, porte de l'église, intérieur d'une maison. Toutes les armes, toutes les postures, lunette, machette, grenade, bombe, chute et reprise au point de contrôle.
- En ligne, deux émulateurs : deux duels de quatre manches complètes ; défense de Goma, première vague et début de la deuxième (à terre, relevé par l'ami).
- La mise à jour posée par-dessus le jeu livré le matin donne exactement les mêmes fichiers que le nouveau jeu complet, et elle a été jouée au début de la bataille.
- Cadence : 58 à 60 images par seconde presque partout, 42 à 60 dans la bataille, une baisse à 38 au début de la mission interne 2. Plus grand bloc de mémoire libre : 2,3 Mo au plus bas (Goma).

## Limites

- Ni le téléphone de dev, ni une vraie PSP. Les sons n'ont pas été écoutés.
- En ligne, un joueur couché est vu accroupi par les autres : les soldats n'ont pas de geste couché.
- Les armes propres à la prairie (M4, G3, panga, coupe-coupe, trois couteaux) ne sont pas ajoutées.
- Versions navigateur, Android et PS2 : pas refaites.

## Fichiers

`/mnt/project-files/psp/commandes_prairie/` : `MAKILA_MISE_A_JOUR.zip` (à installer par-dessus MAKILA complet du 28 décembre), `MAKILA_PSP_complet.zip` (tout le jeu avec ces commandes), captures. Refaire : `make` dans `src/`, puis remplacer dans le zip `EBOOT.PBP`, `CREDITS.txt`, `CREDITS_SONS.txt`, `data/heros*.bin` et `data/sons.bin`.

## Ajout du 28/12 : l'affichage au choix (fusion de `psp-hud`)

- Pause (ou menu), OPTIONS, « HUD » : trois formes (le drapeau, les deux cadrans, les plaques) et huit pièces à afficher ou cacher. Le choix est gardé dans OPTIONS.BIN (14 octets ; un fichier plus court d'avant reste accepté).
- `data/hud.bin` est obligatoire dans les zips : sans lui, les dessins de l'affichage manquent (vu à l'émulateur).
- Corrigé après la fusion : un cri (« Au secours ! ») s'écrivait par-dessus une réplique de l'histoire ; il lui laisse maintenant la place.
- Essayé à l'émulateur après la fusion : bataille d'ouverture, mission 2 avec les trois formes et la planche des armes, page HUD, duel (quatre manches) et défense de Goma à deux joueurs. Plus grand bloc libre : 3 320 Ko en mission 2. Au premier essai du duel, le joueur 2 n'a pas trouvé la salle ; au deuxième essai, avec le même programme, si. Cause non cherchée.
- Pas essayé : téléphone, vraie PSP, écoute des sons, toutes les missions avec chaque forme.
