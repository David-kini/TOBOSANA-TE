# Postes à tenir, abris et vagues (24/12, demande de dev)

Branche privée `psp-fuite`, après `RAPPORT_FUITE_SACRIFICES.md`. Rien sur le site.

## Mission 1
1. Le pillard et son AK, comme avant.
2. L'avenue : combat à distance derrière l'épave et les sacs, deux vagues.
3. Le carrefour : tenir pendant que neuf habitants courent vers l'église, au bout de l'avenue.
4. Tout le monde entre dans l'église (carte `kivunda.mkw` refaite : porte, bancs, autel). Patrick reste à la porte.
5. Trois vagues, chacune avec un renfort, un point de sauvegarde à chaque vague. Une partie des M23 court vers la porte : la barre PORTE baisse tant qu'ils y sont, à zéro c'est perdu. La porte se répare un peu entre deux vagues.

## Mission 2
Départ de l'église avec les familles, puis trois vagues derrière les sacs de l'école.

## Autres missions
- Abris et caisse de munitions aux postes tenus des missions 3, 4, 7 (rivière et colline), 9, 10 et 13 (`poste_autour` les place face aux entrées de l'ennemi, là où la place est libre).
- Mission 7 : on voit le groupe fuir et Bahati rester ; il se bat au moins 15 s de plus avant sa mort.

## Ennemis
- Résistance : 90 / 135 / 165 points selon le niveau (3, 4 ou 5 balles d'AK au corps), un sur six a la moitié en plus. Une rafale ne les cloue plus sur place ; touchés, ils retournent à couvert.
- Ils ouvrent le feu de loin (jusqu'à 60 m) et se rapprochent peu à peu. Un sur trois a une machette (moins résistant).
- `m23_egare` : quand il en reste trois au plus, celui qui ne voit personne pendant 9 s revient par un coin de rue. Avant, une vague pouvait ne jamais finir. Sauf missions 6 et 7.

## Réglages
- `src/postes.c` : abris, vagues, porte. `src/abris.c` : les cinq abris. `src/main.c` : `DIFF[]`, `maj_assaut`, `m23_egare`.
- Essais : `-DTEST_TIREUR` (joueur simulé moyen), `-DTEST_DIFF=0/1/2`, `-DTEST_SANS3D` (rien à dessiner, plus rapide), `-DTEST_SAUT` (dessin autour de chaque seconde ronde, pour les captures).

## Vérifié (émulateur)
- Pilote automatique, Patrick invulnérable, niveau normal : les 13 missions vont à leur fin.
- Joueur simulé qui ne quitte pas ses sacs, siège de l'église, un essai par niveau : facile, il gagne en 4 minutes ; normal, il passe les deux premières vagues (porte descendue à 49 %), un autre essai le voit tomber à la troisième ; difficile, il tombe à la première, après 40 s.
- Fluidité des étapes les plus chargées des missions 1 et 2 (jusqu'à 13 M23) : au pire 14,4 ms par image pour 16,7 disponibles, 60 images par seconde.

## Non vérifié
Téléphone, vraie PSP, équilibre avec un vrai joueur, sons à l'oreille. Textes en lingala à relire.
