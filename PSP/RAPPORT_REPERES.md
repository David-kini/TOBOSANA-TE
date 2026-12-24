# Repères d'objectif et radar corrigé (24/12)

Demande de dev : « mettre dans le radar un truc qui indique où aller ». Branche `psp-reperes`, partie de `psp-en-ligne` : elle contient tout (ville en guerre, téléchargement, mode en ligne).

## Ce qui change
- **Flèche ocre sur le radar** vers le but, avec la distance en mètres ; un losange quand le but est à moins de 45 m.
- **Losange dans le décor**, plus grand, avec la distance. Hors champ, une pointe à gauche ou à droite dit de quel côté tourner.
- **Derniers M23** : quand il n'y a nulle part où aller, une flèche rouge montre le plus proche s'il en reste 3 au plus, ou si aucun n'est visible sur le radar.
- **Véhicules du M23** (motos, pick-up, char) : carrés rouges sur le radar.
- **Radar inversé, corrigé** : un ennemi à gauche s'affichait à droite, et l'inverse.
- Rien de tout cela ne s'affiche en ligne.

## Étapes qui n'avaient aucun repère
| Mission | But montré maintenant |
|---|---|
| 1 | le pillard, puis son fusil |
| 2 | l'école, puis les familles si on s'en éloigne |
| 3, 4 | les familles près de l'école, si on s'en éloigne |
| 6 | la forêt, après la panne du camion |
| 7 | l'autre rive, la forêt, la colline, le regroupement |
| 8 | la colonne à protéger, si on s'en éloigne |
| 9, 10, 13 | la position à défendre à la fin, si on s'en éloigne |

Les autres étapes des missions 8 à 13 avaient déjà leur losange. Réglages : `reperes_maj` et `repere_ennemi` (`src/kivunda2012.c`), `radar` (`src/main.c`).

## Essais
Émulateur, pilote automatique, Patrick invulnérable, vitesse x 3.
- Jouées jusqu'à leur fin : 1, 2, 3, 6, 9, 10, 11, 12, 13. La 4 jusqu'à sa dernière scène. La 7 en deux fois (reprise à son dernier point de contrôle). La 8 rejouée depuis son premier point de contrôle après correction : le nouveau repère effaçait celui du bidon d'eau. La 5 est une scène sans étape à rejoindre : non rejouée.
- 60 images par seconde, sauf quelques secondes de la mission 3 (43 et 49), comme avant.
- En ligne, après la réunion : clavier du nom, entrée dans la salle, une manche de duel gagnée, départ d'un joueur, entre deux émulateurs.

## Non vérifié
- Vrai téléphone. La promenade en ligne et une mission lancée juste après une partie en ligne n'ont pas été rejouées après la réunion.
- La flèche va en ligne droite : elle ne contourne pas les maisons.

## Suite, 24/12 : la fin de la mission 6

Retour de dev, avec la version sans repères : « je suis dans la forêt, je vois l'église, mais rien ne se déclenche ».

- Cause : la mission ne finissait que dans un cercle de 13 m centré en (92, 70), une clairière derrière l'église, sans un seul arbre. On pouvait parcourir toute la forêt sans le toucher.
- Correction (`dans_la_foret`, `src/kivunda2012.c`) : la mission finit partout où il y a au moins 6 troncs à moins de 14 m de Patrick, à plus de 30 m du camion. L'ancien cercle reste accepté. Les troncs sont comptés par `monde_troncs` (`src/monde.c`).
- Le repère mène maintenant à de vrais arbres, le bois le plus proche derrière l'église (74, 88).
- Essais (émulateur, pilote automatique, Patrick invulnérable, temps x3) : mission entière, puis reprise au camion vers le repère, vers la forêt de l'autre côté de la route, vers la forêt au sud et vers l'ancien cercle. La scène de Kalume passe avant la fin à chaque fois.
- Pour refaire un essai vers un autre endroit : `-DTEST_FUITE_X=... -DTEST_FUITE_Z=...`.
- Non vérifié : téléphone.
