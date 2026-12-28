# MAKILA PSP — Polissage visuel du système de feu

## Cause des grandes colonnes grises opaques
Ce n'étaient pas les particules de feu.c mais les colonnes de fumée cuites dans la carte (tubes opaques de `panache()`). Elles sont désormais supprimées de la carte Mabila (`MAKILA_PANACHE_STATIQUE=1` les remet) ; la fumée est faite à l'exécution par feu.c.

## Fumée (feu.c)
- Alpha max 100/255, profil montée douce puis dispersion ; plus sombre à la source (gris 0,17) et plus claire en hauteur (0,55).
- Chaque sprite tourne dans le plan, grossit progressivement (×4 environ), avec des tailles et rotations différentes : plus de formes rectangulaires.
- Montée de 2,6-4,2 m/s pendant 4,5-6,5 s, dérive du vent plus ondulation et petite variation de direction par particule.
- Tri en profondeur : tri par insertion du plus loin au plus près (≤ 200 éléments) avant dessin, mélange alpha normal.
- Halo vert corrigé : la couleur de la fumée additionnait un entier sur les 3 canaux d'un coup (retenue dans le vert) ; elle est maintenant calculée canal par canal.

## Flammes
Alpha max 150 → 100, hauteurs et largeurs variées par particule, cadence d'animation et décalage propres à chaque particule, dégradé jaune pâle → orange → rouge selon l'âge, mouvement vertical continu, lueur au sol réduite (rayon 2,6 → 1,9 fois, alpha -25 %), lueur verticale -25 %.

## Distance (budget de 200 particules inchangé)
- Proche (< 22 m) : flammes pleines, braises, fumée.
- Moyenne (< 45 m) : flammes à moitié, peu de braises.
- Lointaine (< 70 m) : flammes au quart, fumée réduite.
- Très lointaine (< 150 m) : fumée seule, rare.
Plus de 150 m : plus de fumée du tout.

## Tests réellement faits (émulateur PPSSPP du serveur)
Feu proche (3 foyers, un qui s'éteint), 14 foyers serrés : 60 i/s, plus de halo vert ni de ligne parasite sur ces vues ; Mabila en mission 2 : plus de colonnes opaques, feux visibles au loin avec fumée légère. Compteur décor Kivunda 45k tris / 291 appels, tas 40,6 Mo, inchangés (feu.c ne compte pas dans les triangles). Carte Mabila : 205k → 185k triangles.

## Limites
- Pas de PSP réelle ni de téléphone : FPS réel NON mesuré.
- Une fine ligne jaune verticale est apparue une fois sur une capture de Mabila (avant l'ajustement final) sans que je l'aie identifiée ; non revue ensuite.
- Pas testé : vue dégagée du ciel avec plusieurs feux lointains de Mabila depuis l'intérieur du village au-delà de ce que montrent les captures.
- Fumée au-delà de 150 m : absente.
