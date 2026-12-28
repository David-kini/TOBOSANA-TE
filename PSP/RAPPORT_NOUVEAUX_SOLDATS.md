# Les personnages de la prairie dans le jeu

Demandes de dev, 27/12/2026 à 17 h (Kinshasa) :

- « Tu prends tous ces personnages de la prairie. Ils vont être insérés dans mon jeu de PSP. Ils vont remplacer des autres M23 qui sont là. Et parmi les M23, les terroristes aussi, ils feront équipe avec les M23. Donc tous les deux seront considérés comme des M23. »
- Les FARDC de la prairie remplacent aussi ceux du jeu. « Les armes bien touchées » (bien tenues), effort au maximum.

Branche `psp-nouveaux-soldats` : part de `psp-prairie-crepuscule`, contient `psp-bataille-prairie` et `psp-villes-avancees` (toutes les villes refaites, voir `RAPPORT_VILLES_AVANCEES.md`). C'est donc la version réunie, à jour au 28/12. Rien n'est mis en ligne.

## Ce qui change dans le jeu

- **M23** : six allures dans un seul camp. Trois viennent des M23 de la prairie (béret rouge, béret vert, keffieh rouge) et trois des « terroristes » (cagoule, keffieh, lunettes noires). Chemise sable, gilet noir marqué M23, pantalon uni. Elles sont distribuées comme un paquet de cartes : six combattants de suite sont tous différents.
- **FARDC** : trois allures (béret noir, béret bleu, casquette), tenue camouflée verte, gilet marqué FARDC et drapeau dans le dos. Un compagnon garde le même visage d'une mission à l'autre (`ALLURE_NOM` dans `kivunda2012.c`) : Makwala, Mwamba, Lemba et Ilunga ont le béret noir ; Kalume, Tshibangu, Ebembe et Zobalazo le béret bleu ; Joel, Bahati, Lubuaku, Chafu et Mbayo la casquette.
- **Armes** : l'AK est tenu à deux mains dans tous les gestes, la main gauche sous le garde-main, l'œil dans l'axe des visées pour tirer. La machette est tenue dans le poing. Trois coups de machette différents, au même rythme qu'avant : la difficulté ne change pas.
- **Gestes** : les pas suivent la vitesse réelle, les pieds ne glissent plus. Le soldat recule et marche de côté en gardant son arme vers l'ennemi, sent le recul du tir, tire un genou à terre. S'il tombe alors qu'il est à genoux, il ne se relève pas d'abord.
- **Motards** du M23 : assis sur la Honda, les mains au guidon, jetés à terre avec elle. **Tireurs des pick-up** : les deux mains sur la mitrailleuse, ils tournent avec elle.
- **Scènes de près** (fins des missions 6 et 7) : Kalume, Bahati, Tshibangu et Mwamba gardent leur visage et leur tenue quand la caméra s'approche. Avant, l'homme changeait de tête. La bouche s'ouvre, les paupières et les sourcils bougent, les larmes s'allongent. Les scènes elles-mêmes n'ont pas changé.
- La machette de Patrick coupe les nouveaux soldats comme les anciens (`coupe.c`).
- En ligne, les joueurs sont les nouveaux FARDC et les attaquants les nouveaux M23.

Missions, positions, collisions, commandes et sauvegardes sont inchangées, sauf le trajet du convoi de la mission 5 (ci-dessous).

## Deux défauts corrigés en chemin

- **Mission 5** : le camion roulait 6 à 7 m à côté de la route, traversait une maison (défaut ancien), puis les rochers du nouveau ruisseau. Son trajet (`ROUTE` dans `kivunda2012.c`) suit maintenant la route et passe sur le pont.
- **Mission 7** : sur la nouvelle carte de Pinga, une touffe d'herbe cachait la caméra dans la scène de Bahati. Pendant une scène filmée, les herbes proches de la caméra ou de l'homme filmé au sol sont repliées, puis remises (`cine_degager`, `monde_plantes_ecarter`). Le reste de la carte ne bouge pas.

## Les fichiers

| Fichier | Contenu | Taille |
|---|---|---|
| `data/soldats.bin` | 9 allures, 4 distances, AK et machette, 29 gestes communs aux deux camps, 32 textures partagées | 6,4 Mo |
| `data/visages.bin` | 3 têtes fines pour les scènes de près, mains ouvertes, larmes, 2 gestes | 1,4 Mo (chargé seulement pour ces scènes) |

| Distance | Triangles par soldat |
|---|---|
| Moins de 9 m | 6 400 à 8 100 |
| 9 à 16 m | 2 600 |
| 16 à 30 m | 1 400 |
| Au-delà de 30 m | 500 |

**Les anciens soldats restent dans le dépôt** (`fardc*.mkm`, `m23*.mkm`, `pilote_m23*.mkm`, `mwamba_fin.mkm`). Ils ne sont plus copiés dans les zips : le jeu n'y lit plus que les nouveaux, et le zip léger dépasserait la limite de 100 Mo de GitHub. Pour revenir en arrière : enlever `data/soldats.bin` et `data/visages.bin` du dépôt et refaire les zips ; le code reprend alors tout seul les anciens.

## Mémoire (émulateur)

| Moment | Occupé |
|---|---|
| Bataille d'ouverture | 49,4 Mo |
| Kivunda, missions 1 à 4 | 51,1 Mo |
| Goma, mission 11 | 49,4 Mo |
| Autres missions | 36 à 45 Mo |
| En ligne : duel à Kivunda | 50,9 Mo |
| En ligne : défense de Goma à 4 joueurs | 50,3 Mo |
| En ligne : duel à la rive du lac | 43,5 Mo |

La limite pratique est d'environ 52 Mo. Kivunda est donc la carte à surveiller.

Les chiffres sont en Mo de 1 000 Ko.

## Fluidité (émulateur, pas une vraie PSP)

Bataille d'ouverture jouée d'une traite par le pilote automatique, 48 personnages au plus à la fois :

| Passage | Avant, moyenne | Maintenant, moyenne | Maintenant, minimum |
|---|---|---|---|
| Tâche 1, première vague | 39 | 53 | 43 |
| Tâche 2, tireurs embusqués | 33 | 49 | 37 |
| Tâche 3, camion barrage | 42 | 48 | 31 |
| Tâches 4 et 5 | 51 à 54 | 57 à 60 | 52 |
| Tâche 6, renforts | 38 | 58 | 51 |
| Poursuite | 49 | 48 | 41 |
| Hélicoptère | 33 | 43 | 30 |
| Scènes filmées | 40 à 59 | 47 à 58 | 30 |

Missions 1 à 18, sur les nouvelles villes : 55 à 60 images par seconde en moyenne, avec de courts creux à 40 dans les missions 2 et 3. Le point le plus lourd est la défense de la plage (mission interne 13) : 53 en moyenne, 38 au plus bas. En ligne : 55 à 60.

Quand l'image est très chargée, `monde_detail()` fait passer plus tôt les personnages à leur version légère. Les nouveaux soldats, déjà légers, gardent leur forme jusqu'à 21 m au moins.

## Essais faits

- Pilote automatique dans l'émulateur : bataille entière puis passage à Kivunda, missions 1 à 18, fin de la mission 7, scènes de Kalume, Bahati et Tshibangu, machette de Patrick, duel et défense en ligne avec des joueurs fictifs.
- Sur la version finale : mission 1 de la première image à sa dernière scène, missions 4 et 13 jusqu'à la fin. Juste avant la dernière fusion (détail automatique) : missions 3 et 5 et fin de la mission 7 jusqu'au bout, les autres pendant deux minutes. Joueur invulnérable dans tous ces essais.
- En ligne : duel à Kivunda et à la rive du lac, défense de Goma (la défense se joue toujours à Goma).

## Corrigé le 28/12 au matin : villes déjà téléchargées

Une ville téléchargée avec un ancien jeu (dossier `telech` de la carte mémoire) passait devant la même ville refaite dans `data/` : on voyait l'ancienne Goma dans le nouveau jeu. Les deux portaient « 1.0 ». Les sept villes refaites sont maintenant en « 2.0 » (`contenus/sources/cartes/ville_*/contenu.json`) et `contenu.c` ne prend une ville téléchargée que si elle est au moins aussi récente que celle du jeu. Rien n'est effacé du téléphone. Essayé avec la vraie ville en ligne : avant, ancienne Goma ; après, nouvelle Goma ; une ville marquée 3.0 passe toujours devant.

Le jeu complet (146 Mo) dépasse la limite d'un fichier sur GitHub : `outils/partager_deux_zips.py` le coupe en deux zips indépendants. Installés l'un après l'autre par le vrai installateur de PPSSPP 1.19.3, dans un ordre ou dans l'autre, par-dessus un ancien jeu, ils redonnent tous les fichiers ; la sauvegarde reste. Accord de dev pour un lien public de cette version : dépôt `Boma-c-boma-apk-`, branche `jeu-makila-complet`. Pas sur la page du site.

## Refaire les fichiers

```
# stockage du projet : psp/prairie_crepuscule/sources/personnages.tar.xz et armes_et_tenue_m23.tar.xz (corps, tissus, textures, armes, gestes),
#                      psp/nouveaux_soldats/sources/gestes.npz (gestes du jeu, déjà calculés)
#                      modeles_3d/soldats_variantes/modeles_v9/soldat_complet_v9.glb (soldat.glb), modeles_3d/human_zbuilder_v1/TEXTURES/h-afro.jpg (peau)
cd outils/soldats_prairie
python gestes_jeu.py soldat.glb anim.npz gestes.npz          # Python de Blender (module bpy)
python exporter_jeu.py gestes.npz ../../data/soldats.bin
python visage_cri.py ../../data/mwamba_fin.mkm ../../data/visages.bin
python3 verifier_soldats.py ../../data/soldats.bin           # relit tout et mesure le contact des pieds
```

`src/soldats.c` lit les deux fichiers. Essais : `-DTEST_SOLDATS` (banc de poses), `-DTEST_FIN7` (fin de la mission 7), `-DTEST_COUPE=1.6` avec la mission 12 (machette de Patrick).

## Limites

- Émulateur seulement : ni le téléphone de dev, ni une vraie PSP. Les sons n'ont pas été écoutés et la difficulté n'a pas été essayée par un joueur.
- Versions navigateur, Android et PS2 pas refaites : elles gardent les anciens soldats.
- L'essai de tenue téléchargeable « FARDC, saison sèche » (`contenus/`, jamais publié) recolore l'ancien soldat : il n'a plus d'effet et serait à refaire à partir de `soldats.bin`.
- Patrick n'a pas changé dans le jeu.
- Un des trois « terroristes » (keffieh gris) porte du vert, comme sur la planche de dev : de loin il ressemble un peu à un FARDC. À voir avec dev avant de changer sa tenue.
