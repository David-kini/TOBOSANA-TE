# Effets réalistes (28/12/2026), branche psp-effets-realistes

Demande de dev : 12 techniques de rendu, « dans les zones où il le faut ». Base : psp-graphismes (84f8315).
Code : `src/realisme.c`, plus des appels dans `monde.c`, `kivunda2012.c`, `main.c`, `graphismes.c`.

| Technique | Sur PSP | Où |
|---|---|---|
| Bruit procédural | calculé au chargement (couleurs des sommets) | sols |
| Normal mapping | cuit dans les textures au chargement, pas en temps réel | murs, sols, routes |
| Rugosité | imitée : reflet du soleil | véhicules |
| Occlusion ambiante | existait déjà, cuite (lumiere04.py) | villes |
| Ombres douces | existaient déjà | villes |
| Subsurface scattering | imité sur les feuilles à contre-jour ; pas fait sur la peau | végétation |
| Réflexions planes | image de l'écran retournée, projetée sur l'eau | flaques, ruisseau de Mabila, lac, rivière |
| Caustiques | imitées | bord du lac |
| Fresnel | calculé par sommet | lac, rivière |
| Brouillard volumétrique | rayons du soleil seulement (règle de dev : pas de brouillard épais) | extérieurs |
| Bloom | vrai, en basse définition, avant le HUD | feux, lumières, soleil |
| ACES | courbe approchée | toute l'image |

La prairie garde ses propres effets, inchangés.

Réglage graphique : « Faible » coupe reflets, rayons et halo ; « Normal » et « Élevé » les activent.

Essais, à l'émulateur seulement : missions internes 1, 5, 6, 7, 10, 11, 13, 14, 15, 19. Environ 60 i/s
(prairie : 43 à 60, comme avant). Environ 10 % de calcul en plus. Mémoire inchangée. Chargement : environ 0,8 s de plus par carte.

Pas essayé : téléphone, vraie PSP, salles en ligne avec les effets, « Élevé » avec les effets,
brillance des véhicules de près. Versions web, APK et PS2 pas refaites.

Pièges : VRAM réservée par `rl_reserver` avant les textures ; reflets limités à ce qui est à l'écran ;
remettre le spéculaire à zéro après les véhicules. Essai avec et sans effets : touche de test `rl=`.
