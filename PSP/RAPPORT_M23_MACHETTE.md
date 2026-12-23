# M23 à la machette (23 décembre 2026)

Demande de dev : d'autres ennemis, armés de machettes, viennent frapper de près ; ceux qui restent en arrière meurent à la machette.

## Ce qui est ajouté
- **Combattant du M23 à la machette** : même tenue que les autres M23, machette du jeu en main. Quatre animations nouvelles : garde, marche, course (machette levée), coup (le bras se lève 0,4 s, puis frappe).
- **Comportement** (`src/machette.c`) : il ne tire pas. Il court droit sur sa cible, contourne les obstacles, lève le bras et frappe à 2 m. On peut reculer, faire un pas de côté ou tirer pendant qu'il lève le bras. On entend son cri puis ses pas du côté d'où il vient.
- **Où** : dans chaque vague, un combattant sur trois ; plus un dans la mission 1, et quelques gardes des missions 9 et 10. Les autres M23 gardent leur fusil et leur comportement.
- **Habitants restés en arrière** : un adulte isolé à moins de 26 m peut être pris pour cible. Il essaie de fuir, les voisins aussi. Message : « Ils tuent ceux qui sont restés ! ».
- **Les hommes qui restent** : Kalume, Bahati, Tshibangu et Mwamba, voir « Morts de ceux qui restent ».

## Mort de Mwamba (deuxième demande du 23/12)
Demande de dev : au moins cinq M23 le frappent, on le voit crier, la caméra se rapproche ; à terre, il regarde le ciel, à la première personne.
1. Son chargeur se vide, six M23 lâchent leur fusil et courent sur lui, machette levée (3 s).
2. À genoux, encerclé : d'abord les coups, puis il crie, deux fois, puis il pleure (larmes, sanglots, mains qui retombent) ; la caméra vient jusqu'à son visage ; un dernier coup le met à terre (7,3 s). Ordre demandé par dev à 13 h 57.
3. Par ses yeux, couché : ses mains levées, les six hommes au-dessus qui frappent, puis ils s'en vont ; il pleure encore, seul ; il ne reste que le ciel, le cœur ralentit, ses yeux se ferment (7,4 s).
4. Retour sur Patrick, de dos, face aux collines (comme avant). START passe toujours la scène.

Fichiers : `data/mwamba_fin.mkm` (10 385 triangles, bouche fendue et os de mâchoire), sept sons à la fin de `data/sons.bin` ; reconstruction : `outils/mwamba_fin.sh`. Sans `mwamba_fin.mkm`, il tombe en plan large. Le haut du ciel est maintenant fermé (`src/climat.c`) : un rond gris se voyait en regardant droit en l'air.

## Choix de mise en scène
Depuis 20 h 29, le sang et les coupures sont montrés pour les quatre soldats qui restent, tous adultes. Aucun habitant n'est coupé, aucun enfant n'est pris pour cible par une machette.

## Réglages (en haut de `src/machette.c`)
Course 5,2 m/s (Patrick : 6 en courant, 3,6 en marchant) ; coup à 2,1 m ; 20 points de dégâts sur Patrick (100 au total) ; environ un coup toutes les 1,5 s ; pas de munitions à ramasser sur eux.

## Fichiers
`src/machette.c` ; `data/m23_machette.mkm`, `_moyen`, `_loin` ; reconstruction : `outils/m23_machette.sh` (animations : `outils/clips_machette.py`).

## Revenir en arrière
Enlever `data/m23_machette*.mkm` : tous les M23 reprennent leur fusil et la fin de Mwamba redevient celle d'avant. Aucun modèle existant n'a été modifié ni supprimé.

## Essais
- Pilote automatique, émulateur : les 13 missions vont au bout, mêmes images par seconde qu'avant (58 à 60 en moyenne ; les creux des missions 9 à 13 existaient déjà).
- Scènes vérifiées en images : assaut de trois combattants, habitant poursuivi, fin de Mwamba ; morts de Kalume et de Bahati vérifiées dans le journal de l'essai.
- Mémoire : 1,6 Mo de plus.
- Non essayé : téléphone, vraie PSP, partie jouée à la main (le pilote automatique vise trop bien pour juger la difficulté).

- Mort de Mwamba : mission 7 menée jusqu’à son écran de fin par le pilote automatique (59 images par seconde pendant la scène), START essayé pendant le cri et pendant la vue du ciel, repli sans `mwamba_fin.mkm` essayé. Cris choisis par mesure du signal, pas à l’oreille. Les pleurs sont refaits par calcul à partir de sa voix (aucun enregistrement libre trouvé), donc provisoires.
- Audios de dev : poser un .wav 16 bits dans `outils/sons_libres/mwamba_dev/` (noms en tête de `outils/sons_mwamba.py`), puis lancer `outils/sons_mwamba.py`.

## La machette de Patrick coupe (demande de dev, 23/12 à 16 h 41)
- Premier coup : la main qui tient l'arme est coupée et tombe avec l'arme. L'homme crie, ne se bat plus, s'éloigne en saignant et tombe après 5 s.
- Deuxième coup, ou combattant déjà blessé : le corps est coupé à la taille, le buste tombe à part.
- Sang : gouttes fines, saccades de moins en moins fortes, traces au sol (64 au plus), flaque.
- Seulement les combattants du M23 (tous adultes) : ni habitants, ni enfants, ni soldats alliés, ni personnages sur un véhicule. Les dégâts de la machette n'ont pas changé.
- Code : `src/coupe.c` (réglages en haut, `COUPE_ACTIVE` à 0 pour tout retirer) et `modele_couper` dans `src/perso.c`. Aucun modèle ajouté.
- Essais (émulateur) : mission 1 menée au bout ; mission 2, sept M23 à la fois attaqués à la machette pendant 20 s : 54 à 60 images par seconde. Non essayé : téléphone, partie jouée à la main.

## Morts de ceux qui restent (demande de dev, 23/12 à 20 h 29 : « criée et atroce »)
- **Kalume (mission 6)**, **Bahati** et **Tshibangu (mission 7)** : quand Patrick est assez loin (24 m, 36 m pour Tshibangu), le jeu montre leur mort, 11 à 16 s. Six M23 courent sur l'homme, l'encerclent, le deuxième coup tranche, il hurle deux fois en gros plan, puis la caméra reste au sol jusqu'à leur départ.
- Ce qui est tranché : Kalume, la main ; Bahati, le bras au coude ; Tshibangu, la main puis le corps en deux ; Mwamba, la main (le reste de sa scène ne change pas).
- Chacun a ses deux cris (HaelDB, CC0). Pour mettre d'autres voix : `kalume_1.wav`, `kalume_2.wav`, `bahati_1.wav`, `bahati_2.wav`, `tshibangu_1.wav`, `tshibangu_2.wav` dans `outils/sons_libres/mwamba_dev/`, puis `outils/sons_mwamba.py`.
- Les phrases « Sur la rive, la voix de Bahati… » et « Au loin, la radio grésille… » sont dites au début de leur scène, et non plus après.
- Pendant la scène, le reste de la carte attend : Patrick et les habitants ne perdent rien. START la passe.
- Les quatre hommes ont le même visage de près : c'est le modèle de Mwamba, seul à avoir une bouche qui s'ouvre.
- Code : `AMI_MORT`, `ami_mourir` dans `src/kivunda2012.c` ; `C_BRAS` dans `src/coupe.c`. Sans `data/mwamba_fin.mkm`, retour à l'assaut vu de loin.
- Essais (émulateur) : mission 6 depuis sa dernière étape et mission 7 par étapes, au pilote automatique, jusqu'aux écrans de fin ; 58 à 60 images par seconde ; START essayé pour Kalume, Tshibangu et Mwamba. Non essayé : téléphone, vraie PSP, partie jouée à la main ; les sons n'ont pas été écoutés.
