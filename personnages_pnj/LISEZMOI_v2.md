# PNJ MAKILA — version 2 (nuit du 10 au 11/12)

Rien n'a été supprimé : la version 1 (23 PNJ, `modeles_jeu/`, `galerie_windows/`) est toujours là.

## Ce qui est nouveau
- **41 PNJ** au lieu de 23 (18 civils ajoutés : vendeuse forte, étudiante grande et mince, étudiant, conducteur de moto-taxi musclé, pasteur âgé, cultivateur maigre, ouvrier très musclé, vieille femme maigre, adolescente, adolescent, petit garçon et petite fille de 5-6 ans, homme corpulent, femme grande, infirmier, enseignante, jeune père, vieil homme).
- **4 versions par PNJ**, dans `modeles_jeu_v2/<nom>/` :
  | fichier | triangles | textures | pour |
  |---|---|---|---|
  | `<nom>_pc_normal.glb` | 87 000 – 124 000 | 2048 | PC correct, cinématiques |
  | `<nom>_pc_leger.glb` | ~33 000 | 1024 | PC modeste (Intel HD 4600) |
  | `<nom>_android_normal.glb` | ~15 000 | 1024 | téléphone moyen |
  | `<nom>_android_leger.glb` | ~7 000 | 512 | petit téléphone, foule lointaine |
  Le visage est protégé lors de l'allègement ; les bords des vêtements aussi.
- **32 animations dans chaque fichier** (mêmes noms partout) :
  - civiles : Attente, Marche, Course, Abri, Touche (+ Soldat_* pour Brunella et Joel)
  - guerre (captures de mouvement réelles CMU, recalées sur chaque squelette) : Courir, Courir_2, Fuir_bagage, Marche_peur, Marche_triste, Marche_prudente, Boiter, Blesse_ventre, Ramper, Panique, Peur, Triste, Pleurer_debout, Pleurer_2, Pleurer_genoux, Pleurer_sol, Parler, Parler_agite, Dispute, Faire_signe, Appeler, Se_baisser, Se_cacher, Assis_sol, Consoler_genou, Chute_face, Se_relever.
  - Toutes « sur place » : le jeu déplace le personnage (CharacterBody3D). Se_baisser, Chute_face, Se_relever se jouent une fois ; les autres bouclent.
- **Système de fuite** (Godot, `projet_godot_v2/scripts/pnj_civil.gd` + `fuite.gd`) :
  vie calme (marche, parle, attend) → tir entendu → sursaut (panique, peur ou se baisser, délai différent pour chacun) → course vers la place d'abri libre la plus proche **du côté opposé au tireur** → se cache, pleure à genoux ou au sol (les enfants pleurent plus souvent) → 12 s sans tir → retour prudent. Si le tireur change de côté, le PNJ change d'abri. Les places d'abri sont des `Marker3D` du groupe `place_abri`, enfants d'un nœud placé au centre de l'objet qui protège (mur, voiture, maison) : il suffit d'en poser dans les vraies cartes.

## Licence des animations
Base de données de captures de mouvement CMU (mocap.cs.cmu.edu), conversion BVH de B. Hahne : utilisation libre, y compris dans un jeu commercial ; interdit seulement de revendre les données elles-mêmes. Mention conseillée dans les crédits : « The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. »

## Corrections de déformation faites cette nuit
- Hauts lissés davantage : la poitrine et les muscles ne se « dessinent » plus à travers le tissu.
- Le tissu est repoussé hors du corps partout où le lissage le faisait rentrer (plus de peau qui traverse).
- Jupes/pagnes : poids mieux répartis entre les deux jambes ; blouses médicales et vestes suivent mieux les cuisses.
- Le corps caché sous les vêtements est retiré à l'export : les genoux et les coudes ne percent plus les vêtements.
- Lumière Godot réglée (AgX) : les costumes sombres ne paraissent plus gris clair.

## Défauts connus (autocritique)
- Pagne long + personnage à genoux ou qui court : le tibia ressort derrière le pagne (il faudrait une simulation de tissu).
- Même visage de base pour tous (seules les proportions changent) ; pas de tresses ; foulards et afro un peu « casque ».
- Vêtements encore proches du corps (pas de plis).
- Pas d'objet tenu en main (canne, sac, valise) ; Fuir_bagage mime le sac sans sac.
- Les animations de guerre viennent de vrais acteurs, mais aucune n'est spécifique aux enfants.
- La scène de fuite est un terrain d'essai (boîtes) ; navigation simple, pas encore de dégâts ni de morts.

## Scripts (dossier `scripts/`)
`characters.py` (fiches des 41), `npc.py` (corps + vêtements), `build.py <nom>`, `guerre.py` + `retarget.py` (animations CMU), `export4.py <nom>` (4 versions), `runall2.sh` (tout reconstruire, 3 en parallèle), `deform_test.py <nom>` (gros plans de poses extrêmes).
Captures CMU : `git clone --filter=blob:none https://github.com/una-dinosauria/cmu-mocap` dans `/home/user/una-dinosauria/`.

# v3 (même nuit, après relecture)
- **Pagnes et robes longues** (Dola, Marie, Francine, femme, grand-mère, vendeuse, vieille femme) : 16 os de pagne (`Jupe_*`, 2 par chaîne) cuits dans chaque animation ; le tissu passe par-dessus l'enveloppe des jambes au lieu de faire un tube autour de chaque jambe. Fichiers : `modeles_jeu_v3/` (les 34 autres PNJ : `modeles_jeu_v2/`, inchangés). Script : `scripts/jupe.py` + `export5.py`.
- **Fuite** : un corps arrêté ne glisse plus ; plus de places d'abri (tous les 1,1 m + coins) ; repli sur la place la moins exposée s'il n'y a plus de place sûre ; si un PNJ ne progresse plus pendant 2 s, il change d'abri puis se cache sur place ; évitement entre PNJ actif. Essai : 21 civils sur 26 à leur place d'abri, les 5 autres accroupis sur place.
- **Appli** : `galerie_windows_v3/` (même principe : exe + pck « PC normal » à poser à côté).
- Défauts restants : pagne accroupi en forme de « tonneau » jusqu'au sol (Se_cacher) ; ourlet un peu anguleux en course ; 5 PNJ sur 26 bloqués aux coins des maisons dans l'essai ; visage de base unique ; pas d'objets en main.

# v4 (même nuit, 2e relecture)
- **Visages** : chaque PNJ reçoit une combinaison propre de formes de tête, nez, bouche, yeux et oreilles (`scripts/faces.py`, tirage fixé par son nom ; les choix faits à la main dans la fiche sont gardés). Les 41 PNJ ont été reconstruits : `modeles_jeu_v4/` (4 versions, 32 animations), fichiers Blender dans `originaux_blender_v4/`. v1, v2 et v3 sont gardées.
- **Pagne** : accroupi, le tissu rentre vers les jambes au lieu de tomber droit jusqu'au sol ; ourlet lissé (5 passes) en course.
- **Fuite** : le blocage se mesure sur le chemin restant (contourner une maison n'est plus pris pour un blocage), les PNJ ne partent plus contre un mur, marge de navigation 0,5 m. Essais : 21 à 24 civils sur 26 à leur place d'abri, les autres accroupis sur place.
- **Objets en main** : valise marron ou bidon jaune à la main droite (marche et « Fuir_bagage »), dans `pnj_civil.gd` (pas dans les .glb).
- Appli : `galerie_windows_v4/` (exe + pck PC normal).
- Limites : les visages restent proches (même sculpture de base, seules les proportions changent) ; pas encore d'enfant porté.

# v5 (11/12, 3e relecture : contrôle automatique des déformations + visages plus marqués)
- **Contrôle automatique** (`scripts/deform_check2.py`) sur les .glb exportés, c'est-à-dire ce que le jeu reçoit : au repos, il note chaque point de peau ou de tissu recouvert par un autre vêtement ; dans chaque animation (6 instants × 32 animations), il compte les points qui passent DEVANT ce qui les couvrait et qui sont visibles de l'extérieur. Résultats dans `captures/v5/controle_deformations_v4_v5.txt`.
- **Défauts trouvés sur v4 et corrigés** :
  - mains des versions Android : 0 triangle (doigts écrasés en pointes) → tête+cou (28 % du budget) et mains (10 %) allégées à part puis recousues (`export7.py`) ;
  - ligne des cheveux déchiquetée (cheveux collés à la peau) → bord décollé, lissé ;
  - lunettes trop larges / décollées du visage → posées 1,2 cm devant les yeux, largeur prise devant les oreilles ;
  - ceinture et cravate traversées par le pantalon / la veste → elles prennent les poids du vêtement porteur ;
  - chemise rentrée ou t-shirt qui ressortait à travers le pantalon ou le gilet → le tissu intérieur du tronc entièrement caché est retiré (`hide_inner.py`) ;
  - robe de la 2e sœur : drapée par les os de jupe comme les pagnes (jambes couvertes assise/accroupie). Essayé aussi sur les 5 autres jupes courtes : pire couché sur le dos (jupe à plat comme un drap) → réglage v4 gardé pour elles.
- **Essayé puis retiré** : os de jupe sur les pans de blouse (Eve, médecin) : la blouse s'ouvrait en éventail, pire que v4. Le pantalon peut encore traverser un peu les pans de blouse en marchant.
- **Visages** : amplitude plus forte (0,95 pour les 10 personnages du scénario, 0,85 pour les autres) avec un plafond par forme (yeux bridés, oreilles pointues, nez pincé deviennent caricaturaux au-delà de ~0,3-0,4). Planches : `captures/v5/visages_v5_41.jpg`, `visages_10_importants_v4_v5.jpg`.
- Fichiers : `modeles_jeu_v5/` (41 × 4 versions, 32 animations), `originaux_blender_v5/`, `galerie_windows_v5/` (exe + pck PC normal), `projet_godot_v5/`. v1 à v4 gardées.
- Essai fuite avec les modèles v5 : 22 civils sur 26 à leur place d'abri.
- Chiffres du contrôle (somme des points visibles) : PC normal 32 913 → 20 012, Android léger 56 687 → 19 879 ; 54 fichiers sur 82 améliorés.
- Limites (autocritique) : même sculpture de base (le visage change de forme, pas de « caractère ») ; cheveux courts en forme de calotte ; barbes en coque lisse qui font masque ; « chaussures » qui gardent la forme des orteils ; pont des lunettes qui rentre un peu dans le nez ; poses « Se_relever » encore les plus difficiles (pli bassin/cuisse).

# v6 (11/12 matin, 4e relecture : « viser zéro déformation »)
- Méthode : au lieu d'ajouter des os, on **cache ce qui est caché** (`scripts/hide_inner.py`, appelé par `export8.py`) :
  - tissu intérieur du tronc, des bras et du haut des cuisses entièrement recouvert (chemise sous veste ou pantalon, manches de chemise sous manches de veste) : retiré ;
  - peau du crâne sous cheveux, afro, foulard ou chapeau : retirée ;
  - cuisse (pantalon, tunique, peau) sous les pans de blouse ou de veste : retirée ; les pans de blouse suivent chaque cuisse (Eve, médecin reconstruits) ;
  - tout point encore caché est reculé de 10 mm sous la couche qui le couvre, avant et après chaque allègement (ordre des couches mémorisé ; pieds et chaussures exclus : essayé, ça abîmait les sandales).
- Contrôle (`captures/v6/controle_deformations_v5_v6.txt`, portée portée de 3 à 6 cm car il ratait le pantalon sous la blouse) sur les **4 versions des 41 PNJ** : 57 719 → 43 035 points visibles (−25 %) ; **10 personnages du scénario : 22 786 → 12 633 (−45 %)** ; 102 fichiers sur 164 améliorés.
- Encore pires qu'en v5 : pasteur (toutes versions), moto-taxi, jeune père et homme en Android léger, petit garçon : à reprendre.
- Fichiers : `modeles_jeu_v6/` (41 × 4 versions), `originaux_blender_v6/` (Eve et médecin, seuls reconstruits ; les autres = v5). Pas d'exe de test (demande de dev).
- Limites : « Se_relever » reste la pose la plus difficile ; cravate qui passe sous le revers de veste (naturel, compté quand même) ; cheveux en calotte, barbes « masque », chaussures avec orteils.

## v7 (11/12, fin de matinée) : plus aucun fichier pire qu'en v5

- Cause des régressions v6 trouvée : l'allègement déchirait ou enfonçait les brides des sandales dans le pied. Correction : les pieds sont allégés à part (6 % du budget), les sandales/chaussures gardent au moins 35 % de leurs triangles et sont repoussées hors du pied après chaque allègement.
- Nouvelle mesure du contrôle (« vue caméra ») : un point n'est compté que s'il se voit depuis au moins une des 9 directions de caméra (8 autour, 1 au-dessus). Les plis cachés sous la cuisse ne comptent plus.
- Résultat sur les 4 versions des 41 PNJ : **41 434 points visibles en v5 → 20 785 livrés en v7 (−50 %)** ; 10 personnages du scénario : 17 545 → 7 290 (−58 %). PC normal 14 165 → 6 822, PC léger 5 572 → 3 447, Android normal 5 070 → 3 137, Android léger 16 627 → 7 379.
- Filet de sécurité : 123 fichiers viennent de la v7, 41 où la v7 restait pire sont repris tels quels de la v5 (liste dans `modeles_jeu_v7/SOURCE_DES_FICHIERS.txt`). Aucun fichier livré n'est pire qu'en v5.
- Détail : `captures/v7/controle_deformations_v5_v7.txt`. Captures : `pieds_v5_v7.jpg`, `joel_se_relever_v5_v7.jpg`.
- Limites : pasteur encore le plus touché (≈ 2 500 points, robe longue + Se_relever), moto-taxi Android léger (peau qui passe par la manche du t-shirt en levant le bras, d'où la reprise de la v5), « Se_relever » reste la pose la plus difficile (points surtout sous l'ourlet du gilet ou dans le pli de la hanche). Chaussures avec orteils, cheveux en calotte, barbes « masque » toujours là.
- Scripts : `export9.py`, `hide_inner.py`, `deform_check2.py` (VIS=cam), `runv7.sh`. Pas d'exe de test.

## v8 (11/12, midi) : pasteur, chaussures sans orteils

- **Pasteur** : ses lunettes étaient fixées à l'os de la tête alors que la peau autour des yeux suit en partie le cou → la monture s'enfonçait dans la joue. Les lunettes prennent maintenant les poids de la peau du visage (`hide_inner.stick` sur `Corps`) ; pans de veste plus longs sur les cuisses (legs 1,0). **2 474 → 1 260 points (−50 %)** sur ses 4 versions.
- **Chaussures fermées** (25 PNJ reconstruits) : l'avant de la chaussure est lissé sous contrainte (membrane tendue au-dessus des orteils, `npc._shoe_round`) → plus d'orteils dessinés. Restent de légères bosses au bout.
- **Moto-taxi Android léger** : 5 essais (hauts écartés de la peau, moins d'allègement des hauts, peau retirée sous les hauts) : aucun ne bat la v5 → c'est la v5 qui est livrée pour ce fichier. Le défaut (peau qui passe le bord de la manche quand il lève les bras) reste à reprendre.
- Total livré sur les 164 fichiers : **20 785 (v7) → 16 690 (v8)**, 10 personnages du scénario 7 290 → 6 315. Sources : 120 fichiers v8, 9 v7, 35 v5 (liste dans `modeles_jeu_v8/SOURCE_DES_FICHIERS.txt`) ; aucun fichier pire que la v5. Pour les PNJ à chaussures, la v8 est gardée si elle est à moins de 5 % + 5 points de la meilleure (8 fichiers, +25 points au total) pour avoir les chaussures arrondies.
- Fichiers : `modeles_jeu_v8/`, `originaux_blender_v8/` (les 25 reconstruits), `captures/v8/` (rapport `controle_deformations_v7_v8.txt`, `lunettes_pasteur_v7_v8.jpg`, `chaussures_v7_v8.jpg`, `chaussure_moto_taxi_v7_v8.jpg`). Scripts : `export10.py`, `npc.py`, `hide_inner.py`. Pas d'exe.

## v9 (11/12, après-midi) : visage écrasé quand la tête se penche (remarque de dev)

- Cause : les captures CMU recibles pliaient la tête jusqu'à 65-80° sur le cou (Attente, Peur, Chute_face…) → le menton rentrait dans le cou, joues gonflées. En plus, le poids automatique liait 20-30 % de la bouche et du menton au cou.
- Correction : `headfix.py` plafonne l'orientation de la tête par rapport à la poitrine à 50° et la répartit (60 % cou, 40 % tête) ; `npc._rigid_head` rend le visage et le crâne rigides au-dessus de l'articulation de la tête. Les 41 PNJ sont reconstruits (`originaux_blender_v9/`).
- Les fichiers repris d'anciennes versions (ils comptaient moins de points) ont reçu la même correction d'animation (`refix_glb.py`) : **les 164 fichiers ont le cou corrigé**.
- Contrôle : 16 690 (v8) → **14 138 points visibles (−15 %)** ; 10 du scénario 6 315 → 6 144. 15 fichiers comptent 1 à 7 points de plus qu'en v5 (effet de la correction du cou, gardée car le visage écrasé est bien plus visible).
- Fichiers : `modeles_jeu_v9/` (source de chaque fichier dans `SOURCE_DES_FICHIERS.txt`), `captures/v9/` (`visage_pasteur_v8_v9.jpg`, `visages_cynthia_creole_v8_v9.jpg`, `controle_deformations_v8_v9.txt`). Pas d'exe.
- Limites : petits plis sur la joue près du nez (morphs du visage), barbes « masque », moto-taxi Android léger (version v5 corrigée).
- Vérification (demande de relecture « plis de joue près du nez ») : ce n'est PAS une déformation. Le visage reste rigide dans la pose (écart mesuré 0,0 mm au-dessus de la bouche, `scripts/face_rigid_test.py`) ; le trait est l'ombre portée du nez par la lumière rasante du rendu de test (il disparaît quand on coupe les ombres : `captures/v9/pli_joue_cynthia_ombre_du_nez.jpg`). Aucun modèle à changer, pas de v10.

## v10 (11/12, soir) : animations pour raconter les drames (parler, crier, rire, écouter)

- **7 nouvelles animations** dans chaque .glb (39 au total) : `Raconter` (debout, gestes d'explication), `Parler_assis` (témoignage assis sur une chaise ~45 cm, à poser dans la scène), `Ecouter_assis`, `Parler_emu` (parle en pleurant), `Ecouter` (debout, hochements de tête), `Crier`, `Rire`. Captures CMU 19_08, 86_15, 80_46, 19_10, 79_70 (même licence que les autres). Les anciennes `Parler`, `Parler_agite`, `Dispute`, `Appeler`, pleurs… sont gardées.
- **Mâchoire** : nouvel os `Jaw` (nom du profil humanoïde Godot) ; la bouche du modèle d'origine était soudée → fente entre les lèvres + cavité sombre (`bouche.py`). Bouche animée discrètement dans les animations qui parlent, fermée dans toutes les autres. Dev a précisé que la bouche n'est pas prioritaire : elle reste discrète (ouverture divisée par ~2, `jaw_scale.py`).
- **Voix plus tard** : `godot_v10/bouche_parole.gd` fait suivre la mâchoire au volume d'une voix jouée par un AudioStreamPlayer3D (bus « Voix » + AudioEffectSpectrumAnalyzer). Sans voix, la bouche de l'animation reste.
- Contrôle (`captures/v10/controle_deformations_v10.txt`) : 19 456 points visibles sur 39 animations (v9 : 14 138 sur 32). Les nouvelles positions assises ajoutent ~1 300 points (chemise/blouse qui passe dans le pantalon/pagne assis) ; et la v10 ne peut pas reprendre les anciens fichiers v5/v7/v8 (ils n'ont pas les nouvelles animations). **La v9 reste la version la moins déformée** pour les animations qu'elle contient.
- Fichiers : `modeles_jeu_v10/`, `originaux_blender_v10/` (41), `captures/v10/` (planches `paroles_marie.jpg`, `paroles_emmanuel.jpg`). Pas d'exe. Espace projet : ~9,1 Go / 10.
- Limites : rire avec la tête rejetée en arrière (visage un peu tordu de près), coins de bouche un peu bosselés bouche ouverte, pas de dents.
