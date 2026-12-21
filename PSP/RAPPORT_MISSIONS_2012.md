# MAKILA PSP v1.4 - Première partie : Kivunda, juillet 2012 (missions 01 à 08)

Ce document décrit le moteur des 8 missions scriptées, testé dans PPSSPPHeadless.
Captures : `/mnt/project-files/captures/psp/missions2012/` (mN_xx_description.png).

## Fichiers

| Fichier | Rôle |
|---|---|
| `src/kivunda2012.c` (nouveau, ~1 500 lignes) | Toute la première partie, inclus dans `main.c` (même unité de compilation) : répliques et voix, cinématiques, alliés FARDC, habitants qui suivent, vagues, engins (char, camion, motos), rivière, scripts des 8 missions, écrans (intro historique, écran de mission tapé, fin de partie), pilote automatique de test. |
| `src/main.c` | 13 missions (01-08 nouvelles, 09-13 = anciennes 2-6), champs `k_*` des personnages, type `T_FARDC`, états `E_SUIT` / `E_ABRI` / `E_SCRIPT`, scènes `S_HISTOIRE` / `S_FIN`, option Langue, chargement des nouveaux modèles (facultatifs), points de contrôle par étape. |
| `src/son.c`, `src/son.h` | 2e flux « voix » (`data/voix/<fr\|ln>/NNN.raw`, s16 mono 22 050 Hz) mixé avant la musique, volume = général x voix. |
| `src/campagne.c`, `src/campagne.h` | Sauvegarde version 2 : `terminees` en u16 (octet 19, ancien bourrage, = poids fort). La version 1 est lue et convertie. La taille reste 48 octets, et c'est bien ce qui est écrit. |
| `src/Makefile` | `main.o` dépend de `kivunda2012.c`, `scenario_textes.h` et `scenario_textes_ln.h`. |
| `src/scenario_textes.h` / `_ln.h` | Textes (fournis). Sans `_ln.h`, le lingala retombe sur le français (`__has_include`). |

## Ce qui marche sans les fichiers facultatifs

- **Modèles.** Les modèles absents ont une solution de repli : `fardc.mkm` prend le soldat M23, `fille.mkm` le garçon, et le char, le camion et les motos sont dessinés avec des boîtes de couleur. Le chargement n'échoue jamais. Les modèles livrés sont tous chargés, avec le LOD `fardc_loin`, et le clip « Chute » de la moto est utilisé.
- **Voix.** Sans fichier de voix, la réplique reste affichée 0,9 s + 0,06 s par caractère (2,2 s au minimum).

## Missions

| N° | Carte | Contenu | État |
|---|---|---|---|
| 01 | Kivunda | Machette seule, pillard de dos, AK à ramasser (« Fusil : marche dessus »), puis 4 M23 ; les habitants suivent Patrick | jouable |
| 02 | Kivunda | Escorte de 6 habitants et des 3 enfants jusqu'à l'école, puis 3 vagues (4, 5, 6) ; échec si 3 habitants protégés meurent | jouable |
| 03 | Kivunda | Survivre 45 s au char (obus à 4-7 m, rester à couvert), cinématique maison de Papa Kasereka, familles, roquette FARDC | jouable |
| 04 | Kivunda | Défense avec Makwala, Joel et 4 FARDC (60 s), camion, cinématique du refus, coup de crosse, noir | jouable |
| 05 | Mabila (route) | Cinématique seule : réveil sur le plateau du camion (regard de Patrick), motos derrière ; enchaîne sur 06 sans écran de victoire | jouable (cinématique) |
| 06 | Mabila (route) | Tir depuis le plateau (jusqu'à 9 motos, 6 abattues = camion touché), sacrifice de Kalume, fuite à pied vers la forêt | jouable |
| 07 | Pinga | Rivière (Bahati), forêt (Tshibangu et la radio, leurres), colline (Mwamba) ; jamais de mort à l'écran : les tirs s'éloignent | jouable |
| 08 | Camps | Marche vers la zone de regroupement, cinématique des camions et des visages, écran de fin de la première partie | jouable |
| 09-13 | - | Anciennes missions 2-6 inchangées (09 Mabila vérifiée jusqu'à la victoire) | inchangé |

Le joueur peut passer chaque cinématique avec START (toutes les actions restantes sont exécutées), et avancer d'une réplique avec X.
Les points de contrôle enregistrent l'étape du scénario dans `morts`, et la reprise relance la mission à cette étape.

## Tests

- **Options de test.**
  - `-DTEST_MISSION=n` lance directement la mission n.
  - `-DTEST_ETAPE=e` démarre à l'étape e.
  - `-DTEST_AUTO` active un pilote automatique : Patrick va au but de l'étape et élimine le M23 le plus proche toutes les 2,5 s.
  - `-DTEST_INVULN` rend Patrick invulnérable.
  - `-DTEST_LN` affiche les textes en lingala.
  - `-DTEST_M3VUE` place Patrick face au char.
- **Résultats.** Les missions 01 à 08 vont jusqu'au bout avec le pilote automatique.
  - La mission 09 va jusqu'à la victoire.
  - Après la mission 01, « Continuer » mène à la mission 02.
  - Une sauvegarde « mission 07, étape 1 » reprend dans la forêt.
  - Un test sur l'ordinateur relit une sauvegarde version 1 et la convertit : 1+2+3 terminées donnent 01+09+10, et la mission 3 devient la 10.

## Inventé (à valider par dev)

- **Personnages.** Âges : Kalume 19, Bahati 34, Tshibangu 46, Mwamba 38. « Papa Kasereka » vient des textes.
- **Lieux et coordonnées.**
  - Mission 01 : pillard en (-15, -51).
  - École : zone (-48, 22) ; refuge à l'ouest (-63, 38).
  - Char : chemin x = -12, de z = -110 à z = 22.
  - Camion et motos : route de Mabila parcourue à l'envers en 05.
  - Mission 07 : forêt (-38, -18), colline (30, 22), arrivée (78, 72).
  - Mission 08 : camps (0, 96).
- **Règles de jeu.** 3 habitants protégés morts = échec ; 6 motos abattues = le camion est touché ; la mission 05 enchaîne sur la 06 sans écran de victoire.
- **Rivière de Pinga.** Ce n'est pas un élément de la carte : c'est un ruban d'eau dessiné vers z = -74. On y avance à 55 % de la vitesse.
- **Petits textes.** L'aide « Fusil : marche dessus ». Les lignes de victoire des missions 04, 06 et 07.
- **Cinématiques.** Pas de clip « assis » : les enfants sur le plateau sont enfoncés de 0,45 m, ce qui cache leurs jambes sous le plancher.

## Problèmes connus

- La maison de Papa Kasereka ne s'effondre pas, parce que la géométrie de la carte est fixe. On voit seulement des explosions, du feu et de la fumée.
- Le plateau du camion est étroit, et les plans de la mission 05 sont serrés.
- Le pilote automatique ne contourne pas les murs. Les tests n'ont donc pas vérifié la difficulté réelle ni les trajets à pied.
- Le compteur « ENNEMIS RESTANTS » est recalculé à chaque image pour les missions 01-08, à cause des motos et des pilotes.
- La traduction lingala est proposée par l'IA et doit être relue (voir l'en-tête de `scenario_textes_ln.h`). Aucune voix enregistrée n'est livrée.
- `outils/installer_outils.sh` : le chemin du patch PPSSPP est mal résolu quand le script est lancé depuis un autre dossier. Il faut l'appliquer à la main avec `git apply`.
- `outils/tester.sh` : avec `EBOOT=` pointant vers un fichier qui ne s'appelle pas `EBOOT.PBP`, le script copie ce fichier sous son propre nom, et l'ancien EBOOT reste celui qui est lancé.
