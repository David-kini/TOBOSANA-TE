# Mode en ligne, étape 1 : se voir marcher sur le même Wi-Fi (24/12/2026)

Branche `psp-en-ligne` (partie de `psp-reunie`). Rien sur le site, `MAKILA_PSP.zip` principal non touché.

## Ce qui existe
- Menu principal : **JOUER EN LIGNE**. On crée une salle, ou on entre dans une salle ouverte vue sur le même Wi-Fi, sans code.
- Le téléphone du créateur sert de serveur ; 4 joueurs au plus. S'il quitte, la salle ferme pour tous.
- Carte : Goma vide. On marche, on court, on s'accroupit ; ni tir, ni ennemi, ni sauvegarde. La campagne est mise de côté puis rendue telle quelle.
- À l'écran : joueurs, délai (aller-retour), pertes, images par seconde.

## Fichiers
- `src/salle.c/.h` : règles d'une salle et messages, sans rien de propre à la PSP (servira tel quel sur un serveur loué).
- `src/lan.c/.h` : fil réseau PSP (UDP, port 27312) et recherche des salles.
- `src/en_ligne.c` : écrans, entrée et sortie, affichage des autres joueurs.
- 20 messages par seconde ; les autres sont montrés avec 120 ms de retard pour glisser entre deux messages.

## Essais
- `outils/essais_salle/essai_salle.c` : règles d'une salle sur un faux réseau (retards, pertes, doublons, 400 000 messages abîmés ou forgés).
- `outils/essais_salle/reseau_local.sh` et `joueurs.sh` : plusieurs émulateurs sur un faux Wi-Fi ; pilote automatique avec `make DEFS=-DTEST_LIGNE`, mesures dans `ms0:/ligne.txt`.

Vérifié dans l'émulateur : 2 puis 3 joueurs se voient ; 60 i/s ; 2 à 19 ms de délai et 0 % de pertes (réseau virtuel parfait) ; départ et retour d'un joueur ; joueur coupé retiré après 8 s ; fermeture par le créateur ; message si le Wi-Fi est coupé ; sauvegarde identique après une partie ; mission 5 lancée ensuite.

Défauts trouvés et corrigés : un joueur pouvait être mis dehors pour un message noté 1 ms « dans le futur » ; chercher les salles trop vite faisait perdre 66 % des messages.

## Pas vérifié
- Un partage de connexion, une vraie PSP. (Deux vrais téléphones sur un Wi-Fi : essayé par dev le 24/12, « Les jeux marchent très bien ».)
- La fluidité exacte : les émulateurs d'essai ne tiennent pas tous le temps réel. Des sauts allant jusqu'à 1 m ont été mesurés avec 3 émulateurs à la fois, 0,4 m au plus avec 2.
- Réseau très mauvais (15 % de pertes, 60 ms de variation) : sauts jusqu'à 0,4 m dans l'essai ; à améliorer avant Internet.

# Étape 2 : noms et duel (24/12/2026)

La version 2 du réseau ne parle pas à la version 1 : les deux téléphones doivent installer le même zip.

## Ce qui existe
- **MON NOM** : clavier dans le jeu (12 caractères au plus). Il s'ouvre seul la première fois. Le nom est gardé dans `ms0:/PSP/SAVEDATA/MAKILA00000/NOM.TXT`, à part de la campagne.
- **CRÉER UN DUEL** (1 contre 1) ou **CRÉER UNE PROMENADE** (2 à 4 joueurs, sans tir).
- Duel : cercle de 30 m de rayon dans Goma, départs opposés et changés à chaque manche. AK-47 pour les deux, 100 points de santé sans récupération, corps 14, tête 35. Manche de 90 s ; au temps écoulé, le plus de santé gagne. Premier à 5 manches, puis revanche automatique.
- Le téléphone qui a créé la salle décide des touches : il refuse un tir hors combat, trop loin, dos tourné, trop rapide ou par un joueur mort. Une touche perdue par le Wi-Fi est renvoyée et ne compte qu'une fois.
- Une petite aide à la visée, la même pour les deux, seulement en visant. Le nom de l'adversaire disparaît quand il est caché.

## Vérifié (émulateur)
- Règles sur un faux réseau : `essai_salle.c` (pertes, doublons, triche à 100 tirs par seconde, fin de match, revanche, départ, troisième joueur refusé).
- Deux émulateurs avec pilotes automatiques : manches, chute, score identique des deux côtés, fin de match et revanche (essai raccourci à 2 manches avec `-DDUEL_MANCHES=2`), départ d'un joueur, promenade ; 60 i/s, 0 % de pertes.
- Clavier : écrire, effacer, valider, annuler, nom retrouvé. Mission 1 lancée : affichage de campagne normal.

## Pas vérifié
- Le duel sur deux vrais téléphones, avec de vrais joueurs : équilibre des dégâts, durée, sensation de visée.
- Un match complet en 5 manches gagnantes n'a été joué que dans l'essai des règles, pas à l'écran.

## Ensuite
Salles par Internet, publiques ou privées avec un code en majuscules et chiffres : il faut un petit annuaire pour que les téléphones se trouvent, et certains réseaux mobiles peuvent bloquer la liaison directe.
