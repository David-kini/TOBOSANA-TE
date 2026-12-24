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
- Deux vrais téléphones, un vrai Wi-Fi, un partage de connexion, une vraie PSP.
- La fluidité exacte : les émulateurs d'essai ne tiennent pas tous le temps réel. Des sauts allant jusqu'à 1 m ont été mesurés avec 3 émulateurs à la fois, 0,25 m au plus avec 2.
- Réseau très mauvais (15 % de pertes, 60 ms de variation) : sauts jusqu'à 0,4 m dans l'essai ; à améliorer avant Internet.

## Ensuite
Salles par Internet, publiques ou privées avec un code en majuscules et chiffres : il faut un petit annuaire pour que les téléphones se trouvent, et certains réseaux mobiles peuvent bloquer la liaison directe.
