# Armes des FARDC et changement d'arme (26/12, branche psp-armes)

Demande de dev : ne plus bloquer sur la fiche de l'arme, changer d'arme directement, et recevoir de nouvelles armes dès l'arrivée des FARDC. Les armes du M23 ne changent pas.

## Changement d'arme
- Le blocage venait de la fiche des armes (gauche ou droite), qui suspendait le jeu. Elle est retirée (`armurerie.c` supprimé).
- Droite ou haut : arme suivante. Gauche : arme précédente. L'arme change tout de suite et peut tirer après 0,18 s (0,5 s avant), même pendant un rechargement, qui est alors abandonné.

## Nouvelles armes (table `ARMES` de `src/armes.c`, visée dans `src/visee.c`)
Dragunov (sniper), VSS (sniper silencieux), fusil à pompe, Scorpion, pistolet, bombe avec détonateur. L'AK, la machette et la grenade gardent leurs chiffres.
- Données à la fin de la mission 3, quand les FARDC arrivent, puis dès le début des missions 4 à 13, et dans les missions téléchargées avec des FARDC. Jamais dans les missions 1 et 2, ni en ligne.
- Bombe : R la pose, R la fait sauter. Souffle de 11 m, dangereux aussi pour Patrick. 3 bombes.
- La caisse de munitions remplit tout ; les corps des M23 donnent un demi-chargeur à chaque arme.

## Fabrication
`outils/blender/armes_fps.py` (modèle téléchargé vers texture 512 et maillage), résultats dans `modeles_sources/armes/`, puis `outils/armes_mkm.py` (mains + armes : `data/bras_armes_long.mkm` et `bras_armes_main.mkm`). Une seule paire de mains par type de prise. Sans ces deux fichiers, le jeu reprend les anciens bras et les trois armes d'avant. Sons : `outils/sons_armes.py`. Sources et licences : `CREDITS.txt`.

## Mesures (émulateur, mission 4)
0,8 Mo de mémoire de plus qu'avant, 58 à 60 images par seconde. Essai mémoire : `-DTEST_MEM` (ms0:/mem.txt).

## Limites
- Vu de l'extérieur (cinématiques), Patrick porte toujours l'AK.
- Pas essayé sur téléphone ni sur vraie PSP ; sons non écoutés ; équilibre à juger par un joueur.
- Versions web et Android pas refaites.
