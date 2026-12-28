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

# Étape 3 : défense de Goma et choix de la ville (24/12/2026, soir)

La version 3 du réseau ne parle pas aux précédentes : tous les téléphones doivent installer le même zip.

## Choix de la ville
En créant un duel ou une promenade, on choisit parmi 7 lieux : Goma, Kivunda, Mabila, Mabila en ruines, camps de déplacés, Pinga, rive du lac. La salle montre la ville aux autres. Chaque ville a un cercle de duel de 30 m et 5 paires de départs opposés, calculés sur la carte (`-DTEST_ARENE` puis `terrains.py`, qui écrit `src/villes_en_ligne.h`).

## Défense
- 2 à 4 joueurs, même Wi-Fi ; la bataille commence dès le deuxième joueur, après 20 s. On peut arriver en cours de route.
- 20 M23 par joueur, en 5 vagues, 16 debout en même temps au plus, un quart à la machette, réglage DIFFICILE pour tous.
- 5 quartiers : centre, nord, est, sud, ouest. Des M23 dans un quartier sans joueur le font tomber en 20 à 40 s ; un quartier tombé est perdu et ses M23 vont au plus proche. Vagues 1 et 2 : autant de quartiers attaqués que de joueurs ; ensuite un de plus.
- 100 points de santé, qui reviennent après 6 s sans blessure. À zéro, le joueur est à terre 30 s : un ami le relève en restant 3 s près de lui ; sinon il revient à la vague suivante. Tous à terre ou tous les quartiers tombés : défaite. Tous les M23 éliminés : victoire.
- Chaque quartier a des sacs, des caisses, un muret et une boîte de munitions (recharge si la réserve est sous 120).
- `src/salle.c` décide de tout sauf des déplacements ; `src/defense.c` fait vivre les M23 chez le créateur (chemins dans `data/goma_voies.bin`) et les montre chez les autres. Réglages en tête de `salle.h`.

## Vérifié (émulateur, pilotes automatiques)
- Règles sur un faux réseau, avec pertes : victoire, défaite, chute des quartiers, relever, retour, arrivée et départ en pleine bataille, tricheries refusées.
- Une bataille entière à 2 : victoire en vague 5 avec un seul quartier debout, 4 minutes et demie. 4 joueurs contre 80 M23, deux premières vagues : 60 i/s, 0 % de pertes.
- Duel dans les 6 nouvelles villes. Défense ouverte puis quittée, puis mission 1 lancée : affichage de campagne normal.

## Pas vérifié
- Vrais téléphones, vrais joueurs : difficulté et chaleur du téléphone créateur, qui calcule tous les M23. Bataille entière à 4. Sons à l'oreille.

## Ensuite
Salles par Internet, publiques ou privées avec un code en majuscules et chiffres : il faut un petit annuaire pour que les téléphones se trouvent, et certains réseaux mobiles peuvent bloquer la liaison directe.

# Étape 4 : la ville se choisit en images (25/12/2026)

Demande de dev : sa maquette (vignettes en bas, grande image au-dessus) mise dans le jeu, avec les images des villes refaites.

- Écran : `ecran_villes` dans `src/en_ligne.c`, pour le duel et la promenade. Gauche / Droite choisit, Croix crée la salle, Rond revient. La défense reste à Goma.
- Images : `decors/villes/vues/*.png` (480 x 272, prises dans le jeu), mises en `data/villes_images.bin` (227 Ko, JPEG) par `outils/images_villes.py`. À refaire quand une ville change.
- Chargement : `src/images_villes.c` déplie une grande image à la fois et rend toute la mémoire (environ 2 Mo) avant le chargement de la carte.
- Vérifié (émulateur) : les 7 villes affichées, retour puis réouverture, duel à la rive du lac et promenade à Pinga à deux joueurs, créés depuis cet écran, 60 i/s, 0 perte.
- Piège d'essai : quand l'émulateur prend du retard, son temps va plus vite que la montre et « La salle ne répond pas » peut apparaître. Laisser 60 s à l'essai de la promenade.
- Pas vérifié : téléphones, vraie PSP (temps pour déplier une image), carte absente (ville grisée).

# Étape 5 : « Créer une salle » et duel en équipe (26/12/2026)

Demandes de dev : garder le 1 contre 1, ajouter un mode équipe (4 joueurs par équipe au maximum, nombre choisi par le créateur), montrer les modes seulement après « Créer une salle », retirer la promenade.

- Menu : JOUER EN LIGNE montre « Créer une salle », « Mon nom » et les salles ouvertes. « Créer une salle » : 1 contre 1, équipe (Gauche / Droite : 2, 3 ou 4 par équipe), défense de Goma ; option : 3, 5 ou 7 manches à gagner. Puis la ville en images (duels).
- La promenade n'est plus proposée. Son code reste (MODE_PROMENADE).
- Équipes (`src/salle.c`) : arrivée dans l'équipe la moins nombreuse, Gauche / Droite pour changer avant la partie (place libre, ou échange). Salle pleine : départ après 10 s. SELECT : le créateur commence sans attendre, si chaque équipe a au moins un joueur. Pas de tir ami. La manche est gagnée quand toute l'équipe d'en face est à terre ; au bout de 90 s, l'équipe qui a le plus de joueurs debout, puis la moins blessée. Un arrivant joue à la manche suivante ; un départ n'arrête pas la partie tant que les deux équipes ont quelqu'un.
- À l'écran : joueurs encore debout, santé des amis, éliminations de chacun, nom des amis visible à travers les murs, nom des adversaires en rouge et seulement s'ils sont vus. À terre, on regarde un ami jouer.
- Protocole des salles 5 : tous les téléphones doivent avoir cette version.
- Vérifié : règles de 2 contre 2 et 4 contre 4 avec un bon et un mauvais réseau (`essai_salle.c`) ; dans l'émulateur, 2 contre 2 à quatre joueurs, 1 contre 1 et défense à deux, 60 images par seconde.
- Pas vérifié : téléphones, 3 contre 3 et 4 contre 4 avec de vrais jeux (six à huit appareils), vraie PSP.

# Étape 6 : plusieurs équipes dans une salle (26/12/2026)

Demande de dev : on rejoint une salle, puis dans la salle on crée son équipe (on en est le chef, on la nomme) ou on rejoint celle d'un autre ; plusieurs équipes, par exemple 4 de 4 ; une équipe peut être incomplète, jamais plus de 4.

- « Créer une salle », mode ÉQUIPES : 2, 3 ou 4 joueurs par équipe au plus, puis la ville. Le 1 contre 1 et la défense ne changent pas.
- Écran de la salle (`salon`, en_ligne.c) : les équipes côte à côte. Gauche / Droite, puis Croix : créer, rejoindre, ou changer le nom (chef seulement). Le créateur de la salle lance avec SELECT dès qu'il y a deux équipes ; salle pleine : départ après 10 s. Le chef qui part laisse sa place au suivant ; une équipe vide disparaît.
- Combat : la dernière équipe debout gagne la manche ; au bout de 90 s, celle qui a le plus de joueurs debout, puis le plus de santé. Fin de partie : retour à l'écran des équipes. Celui qui arrive en cours de route choisit son équipe et joue à la manche suivante.
- Terrains : 2 équipes, les départs déjà connus ; 3 ou 4 équipes, un cercle de 44 m et 4 départs éloignés (`grands_terrains.h`, calculé par `outils/essais_salle/grands_terrains.py`).
- Réseau : protocole 6, 16 joueurs, messages de 512 octets au plus. Une demande d'équipe est répétée jusqu'à la réponse de la salle (`Demande`, `REP_...`).
- Mesures (émulateur, `outils/essais_salle/joueurs_fictifs.c`) : le jeu sert de serveur à 15 autres joueurs, tous à l'écran : 51 à 56 images par seconde, aucune perte, environ 5,5 ko/s par joueur au rythme normal (85 ko/s envoyés par le créateur, calculé).
- Essayé aussi : quatre vrais jeux, 3 équipes (2, 1, 1) ; 1 contre 1 et défense à deux ; règles de 4 équipes de 2, 3 et 4 avec un bon et un mauvais réseau.
- Pas vérifié : téléphones, vraie PSP, 16 vrais jeux ensemble.

# Étape 7 : le créateur choisit le nombre d'équipes, 10 joueurs par équipe (28/12/2026)

Demandes de dev : même Wi-Fi seulement ; le créateur choisit 1 contre 1 ou combat en équipe, puis le nombre d'équipes, puis le terrain, et attend ; celui qui rejoint choisit son équipe ; le premier d'une équipe en est le chef, les suivants sont ses partenaires ; jusqu'à 10 par équipe ; ne pas dessiner ceux qu'on ne voit pas et simplifier ceux qui sont loin, sans gêner les lunettes de sniper. Remplace l'étape 6 : on ne crée plus d'équipe dans la salle.

- Menu (`ecran_creer`, `ecran_nombre`, `ecran_villes`) : COMBAT EN ÉQUIPE, 2, 3 ou 4 équipes, terrain. Le créateur entre comme chef de l'équipe A. Il lance avec SELECT dès que deux équipes ont du monde ; salle pleine : départ après 10 s.
- Écran de la salle (`salon`) : les équipes A à D existent dès le départ. Un chef qui part laisse sa place au suivant ; une équipe vide reste ouverte, sans chef.
- Réseau : protocole 7 (tous les téléphones doivent avoir cette version), 40 joueurs, messages de 1200 octets au plus. À plus de 16 joueurs : 10 envois par seconde au lieu de 20 (`SALLE_FOULE`).
- Salle pas vue du premier coup : si le Wi-Fi jette les diffusions, la recherche adresse par adresse prenait jusqu'à 32 s. Le réseau du téléphone passe maintenant en premier (9 s au plus) et les téléphones déjà entendus sont interrogés chaque seconde ; une salle silencieuse pendant un chargement est gardée 12 s. Cause trouvée en lisant le code ; l'échec d'origine n'a pas été reproduit.
- Affichage à plus de 10 joueurs (`ligne_caches`, `li_allege`) : un joueur dont aucun point du corps n'est en vue n'est pas dessiné (même calcul que pour les balles : il ne peut être ni touché ni toucher) ; les soldats passent plus tôt à leurs versions simples (les quatre distances de `soldats.bin`), de plus en plus tôt jusqu'à 40. La distance ne cache personne avant la brume de la carte ; à travers une lunette, c'est la distance vue qui compte.
- `monde_vue_libre` écarte d'abord les boîtes loin du segment : 800 000 segments au hasard, aucune différence de résultat.
- Mesures (émulateur, 1 vrai jeu serveur + 39 joueurs fictifs regroupés devant lui, 4 équipes, Goma) : images par seconde en combat, moyenne 32 à 35 avant, 49 après (minimum 30), aucun message perdu.
- Essayé aussi : trois vrais jeux et 3 équipes ; 1 contre 1 et défense à deux ; règles de 2, 3 et 4 équipes de 10 avec un bon et un mauvais réseau ; 12 arrivées sur 12 réussies, dont 6 avec les diffusions jetées.
- Pas vérifié : téléphones, vrai Wi-Fi, vraie PSP, 40 vrais jeux, lunette en ligne (l'arme est l'AK pour tous).
