# Fuite en convoi (24/12/2026)

Demande de dev (15 h 52 et 15 h 58) : trois camions à nous, nous conduisons le dernier ; le M23 nous poursuit en motos et avec ses camions pour nous empêcher d'arriver ; plus d'enfants, tenues et corps variés ; Patrick n'est plus blessé par son ami ; la poursuite et la conduite durent.

## Ce qui change
- **Mission 6.** Nos deux camions de tête roulent devant (`src/convoi.c`, `Engin.role` 1), Patrick conduit le dernier. Les camions du M23 (rôle 2, sable) suivent, remontent à côté, tirent et cognent ; on peut les pousser hors de la route, ou nos soldats les détruisent. Un camion du M23 barre la route (rôle 3, `BARRAGE_S`) : passer à gauche. Les motos restent.
- **Route.** `outils/plan_fuite.py` : 1 632 m (avant 1 152). Première partie, au fusil sur le plateau, jusqu'à 425 m ; puis Patrick au volant jusqu'à l'accident, environ 1 min 40 à pleine vitesse.
- **Enfants** (`src/enfants.c`). Merveille, Junior et Grâce plus quatre écoliers en uniforme avec nous (missions 4 à 8), d'autres dans les camions de tête. Sept tenues, tailles et carrures différentes. Aucun enfant n'est visé ni touché par le M23 : les quatre écoliers sont invulnérables, et le compteur d'habitants perdus ne suit que les trois premiers.
- **Fin de la mission 4.** Plus de coup de crosse : un obus tombe près de Patrick, sa tête heurte la pierre, Makwala et Joel courent à lui et le font porter au camion. Choix de Claude, à confirmer par dev.
- **Mission 5.** On voit le convoi passer, puis Patrick endormi sur le plateau parmi les enfants, puis ses paupières qui s'ouvrent. Joel : « Tu as reçu un coup à la tête. Reste tranquille, repose-toi. »
- **Église de Kivunda.** Bancs plus espacés.

## Réglages
`src/mission6.c` : `M6_REPRISE`, `BARRAGE_S`, `EPAVES`, nombre de motos (14) et de camions (3 puis 5 + difficulté). `src/convoi.c` : distance entre nos camions, résistance et tirs des camions du M23.

Résistance de notre camion : table `encaisse` dans `volant_degats` ; +6 à chaque camion du M23 détruit. Point de contrôle au milieu de la conduite, après la scène de Kalume (`m6_mi`) ; il n'est pas gardé quand on quitte le jeu, la reprise se fait alors au début de la conduite.

## Essais (émulateur, pilote automatique)
- Les 13 missions, Patrick invulnérable : toutes arrivent à leur fin.
- Conduite sans invulnérabilité, pilote qui n'esquive pas les camions : avant le dernier réglage de résistance, facile finissait à 65 sur 100 (réglage légèrement durci depuis, non rejoué en facile) ; normal arrive avec 34 sur 100 ; difficile perdu à l'approche de la fin.
- 60 images par seconde en missions 1 et 6 (au plus 13,1 ms par image).
- Le zip final démarre jusqu'à l'introduction.

## Non vérifié
Téléphone, vraie PSP, équilibre avec un vrai joueur, sons à l'oreille, textes en lingala (proposés par l'IA).
