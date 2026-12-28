# Villes avancées (27/12)

Demande de dev : amener chaque ville au niveau de la prairie, d'après ses cinq images, en commençant par Goma. Branche privée `psp-villes-avancees`. Rien n'est publié.

## Ce qui a changé

| Lieu | Missions | Contenu |
|---|---|---|
| Goma | 11 | immeubles, commerces, station, trottoirs, lac et volcan au loin |
| Kivunda | 1 à 4 | église et école refaites, château d'eau, marché aux bâches, jacarandas, clôtures de branches, collines habitées |
| Mabila | 5 | ruisseau dont l'eau descend, pont de bois, mirador et drapeau, palissade, rochers moussus, hibiscus, arbres de 8 à 10 m |
| Mabila en ruines | 9 | le même lieu, herbe sèche et feuillage roussi |
| Pinga | 7, 12 | pente herbeuse, vallée habitée, crêtes boisées |
| Rive du lac | 13 | eau jusqu'à l'horizon, îles, montagnes de l'autre rive |
| Camps | 8, 10 | plaine, volcans à cratère |
| Route de la fuite | 6 | piste en forêt, clôtures, collines boisées |

Bâtiments, collisions, routes et points de mission : inchangés (listes comparées octet par octet avec les anciennes cartes). À Mabila seulement, le sol est creusé pour le ruisseau ; la bande de la route garde sa hauteur sous le pont.

## Outils

- `outils/decor_village2.py` : décor commun des villages (arbres, sols, herbes, étals, clôtures, couleurs par lieu). `outils/decor_mabila.py` : ruisseau, pont, mirador. `outils/ombres_sol.py` : ombres du soleil au sol.
- `outils/ville/textures_village.py` : textures (`arbres`, `foret`, `ecorce`, `panneaux_lieux`…).
- `outils/ville/relief.py` : le relief lointain de chaque lieu. `panorama_blender.py` (avec `VILLE=nom ECH=40`) calcule l'horizon ; `lointain_collines.py nom carte.mkw data/nom_loin.bin` écrit le décor lointain, lu par `src/lointain.c` s'il existe.
- Carte : `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MAKILA_ZONE=nom python3 outils/construire_monde.py` (`MAKILA_RUINES=1` pour les ruines).

## Moteur

- `src/monde.c` : ombres au sol projetées (drapeau 5), eau qui coule (drapeau 6), petites plantes coupées à 100 m. `src/lointain.c` : horizon et campagne non jouable. `src/climat.c` : brume repoussée quand un horizon existe.
- Détail automatique (`src/monde.c`, `monde_detail()`) : au-dessus de 130 000 triangles dans l'image, les objets et les personnages passent plus tôt à leur version légère et les petits objets lointains ne sont plus dessinés ; tout revient sous 108 000.

## Revenir en arrière

`MAKILA_GOMA=peinte` ou `MAKILA_VILLAGE=ancien` refait l'ancienne carte ; supprimer `data/nom_loin.bin` rend l'ancien horizon.

## Choix faits sans demander

« STATION KIVU » est une marque inventée. Les montagnes, le lac lointain et la campagne autour des villes ne sont pas jouables. Pont, garde-corps, palissade et rochers n'arrêtent pas le joueur, comme les clôtures d'avant.

## Essais (émulateur PPSSPP seulement, 28/12)

- Pilote automatique, joueur invulnérable : missions internes 2 à 9 et 12 terminées ; 11 (Goma) et 13 (rive du lac) jouées jusqu'à leur dernière étape ou scène finale. Mission 1 : jouée jusqu'à la porte de l'église, où Patrick est mort (essai sans invulnérabilité), fin non vérifiée. Mission 10 (camps) : carte vue en captures, mission non rejouée.
- Mémoire : villages 44,7 à 45,3 Mo, Goma 49,5 Mo, Kivunda 51,2 Mo.
- Cadence : 58 à 60 images par seconde presque partout, 51 au plus bas à Goma. Creux à 40 par moments à Kivunda.
- Rive du lac, défense de la plage (44 personnages) : 30 à 60 images par seconde selon le moment (ancienne carte : 42 à 60). C'est le point le plus lourd du jeu.
- Maisons ouvertes : entrée et intérieur vus à Kivunda, à Pinga et à la rive du lac.

Non essayé : duel et défense en ligne sur les nouvelles cartes, enchaînement prairie puis mission 1, téléphone, vraie PSP, écoute des sons.
