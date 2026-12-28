# L'EST N'OUBLIE PAS

## Plan de développement par prompts --- Godot 4

**Genre :** FPS militaire cinématographique à campagne scénarisée\
**Moteur :** Godot 4\
**Univers :** territoire fictif inspiré des paysages, de l'architecture
et des cultures de la RDC\
**Cible :** PC Ultra, PC Light, Android et Android Ultra Light

------------------------------------------------------------------------

# Vision générale du projet

Nous voulons créer un jeu vidéo FPS narratif et cinématographique qui
raconte, avec dignité, la situation des populations de l'Est de la
République démocratique du Congo.

Le jeu combinera : - Une campagne scénarisée. - Des missions d'action
fictives. - Des missions de protection des civils. - Des dialogues et
témoignages. - Des séquences cinématiques. - Une progression par
chapitres.

## Amendement du 9 décembre 2026 (validé par le responsable du projet) : vrais lieux

Ce paragraphe remplace la règle du « monde entièrement original » ci-dessous
partout où elles se contredisent (prompts 02, 03, 04, 16 et DEMO_01).

Les lieux portent leurs vrais noms (Goma, Sake, Masisi, Rutshuru, Walikale,
Lubero, Kirumba, Minova, Bweremana, Bukavu, Uvira, Kalehe, Walungu,
Nyamilima, Kibirizi, Buleusa, Pinga, Mpeti, Nyabiondo...) et les événements
historiques représentés sont réels, datés et sourcés. Les cartes, rues et
bâtiments restent des interprétations originales et ne reproduisent pas les
plans réels. Patrick Mbuyi, sa famille, le village de Kivunda (situé dans le
vrai territoire de Rutshuru) et les dix personnages principaux restent fictifs.
Document de conception : world_design/WORLD_DESIGN_PROPOSITION_vrais_noms.md.

## Décision fondamentale (texte d'origine, remplacé par l'amendement ci-dessus en cas de contradiction) : un monde entièrement original

Nous ne voulons pas reconstruire Goma, Bukavu, Beni, Butembo ou une
autre ville existante.

Nous allons imaginer notre propre territoire de jeu, créé de zéro, avec
une identité congolaise crédible : - Paysages inspirés de l'Afrique
centrale. - Montagnes, collines, vallées, forêts et rivières. - Villages
et petites villes fictifs. - Architecture inspirée des constructions
congolaises, sans copier de bâtiments réels. - Routes, marchés, écoles,
centres de santé et lieux communautaires originaux. - Personnages,
quartiers, noms et histoires fictifs.

Les lieux peuvent s'inspirer de références géographiques et culturelles
générales, mais leurs plans, leurs bâtiments et leur organisation
doivent être originaux.

## Profils de qualité

Une seule architecture commune doit prendre en charge quatre profils
: 1. `PC_ULTRA` 2. `PC_LIGHT` 3. `ANDROID` 4. `ANDROID_ULTRA_LIGHT`

Les profils adapteront les textures, ombres, distance d'affichage, LOD,
végétation, effets, nombre de personnages et autres paramètres selon les
capacités des appareils.

Les performances annoncées devront toujours être mesurées. Aucune valeur
cible ne doit être présentée comme garantie avant les tests.

------------------------------------------------------------------------

# Ordre général des 15 étapes

  Étape   Travail
  ------- ---------------------------------------------
  01      Création et sécurisation du projet
  02      Conception de l'univers géographique fictif
  03      Création du terrain 3D
  04      Création des routes et chemins
  05      Architecture des bâtiments
  06      Végétation
  07      Météo, lumière et ambiance
  08      Personnage FPS
  09      Personnages civils et animations
  10      Dialogues et narration
  11      Système de missions
  12      Gameplay et affrontements fictifs
  13      Audio et cinématiques
  14      Profils PC et Android
  15      Tests et validation finale

**Règle de travail :** une étape validée ne doit pas être reconstruite à
l'étape suivante. L'agent doit examiner le projet existant et continuer
à partir des fichiers déjà présents.

------------------------------------------------------------------------

# PROMPT 01 --- Initialisation et sécurisation du projet

## Mission : créer les fondations de L'EST N'OUBLIE PAS

Tu dois créer un nouveau projet indépendant sous Godot 4.

### Important

Il ne s'agit pas de GTA BOMA. Ne touche à aucun autre projet existant.

### Objectifs

1.  Créer le projet `L_EST_N_OUBLIE_PAS`.
2.  Configurer Godot 4.
3.  Créer une architecture modulaire.
4.  Créer les dossiers `ASSETS`, `GAME`, `WORLD`, `CAMPAIGN`, `UI`,
    `PROFILES`, `TESTS`, `REPORTS` et `DOCUMENTATION`.
5.  Préparer les systèmes de gestion des ressources.
6.  Préparer les paramètres généraux.
7.  Préparer les configurations PC et Android.
8.  Mettre en place Git ou un mécanisme de sauvegarde/versionnement.

### Règles

-   Ne pas créer de ville pour le moment.
-   Ne pas créer de carte complète.
-   Ne pas importer de ressources inutiles.
-   Ne pas supprimer les fichiers existants.
-   Ne pas reconstruire les modules déjà validés.
-   Utiliser GDScript typé.
-   Documenter les dépendances entre modules.

### Validation

Fournir l'arborescence complète, les fichiers créés, les paramètres
Godot et un rapport de vérification.

Ne passe pas à l'étape suivante sans validation.

------------------------------------------------------------------------

# PROMPT 02 --- Conception du monde congolais fictif

## Mission : World Design --- univers original

Conçois l'univers géographique de L'EST N'OUBLIE PAS.

### Attention

Nous ne voulons PAS reproduire une ville existante de la RDC. Nous
voulons imaginer notre propre territoire de jeu, créé entièrement de
zéro.

### Inspirations générales

-   Paysages du Congo.
-   Montagnes et collines d'Afrique centrale.
-   Forêts tropicales.
-   Rivières.
-   Vallées.
-   Zones rurales.
-   Petites villes africaines.
-   Architecture congolaise traditionnelle et contemporaine.

### Créer un univers comprenant

1.  Une région montagneuse.
2.  Une grande zone forestière.
3.  Une rivière.
4.  Un village rural.
5.  Une petite ville fictive.
6.  Une zone agricole.
7.  Un quartier résidentiel.
8.  Une zone commerciale.
9.  Des espaces communautaires.
10. Des infrastructures publiques.

Donner des noms fictifs aux régions, quartiers et villages.

Chaque zone doit avoir une identité géographique et architecturale
différente.

Ne pas copier les rues, bâtiments ou plans d'une ville réelle.

### Livrables

-   Carte conceptuelle.
-   Organisation des régions.
-   Plan des différentes zones.
-   Description des paysages.
-   Liste des ressources 3D nécessaires.
-   Proposition de circulation entre les zones.

Ne construis pas encore tous les environnements. Prépare d'abord le
document de conception et attends validation.

------------------------------------------------------------------------

# PROMPT 03 --- Construction du terrain 3D

## Mission : World Terrain System

Construire les premiers terrains de notre univers fictif.

Le terrain doit être original et ne doit pas reproduire la topographie
d'une ville réelle.

### Créer

-   Collines naturelles.
-   Vallées.
-   Pentes.
-   Plateaux.
-   Zones basses.
-   Zones rocheuses.
-   Espaces constructibles.
-   Cours d'eau.
-   Zones forestières.

### Exigences

1.  Terrain 3D avec relief naturel.
2.  Matériaux adaptés à la terre africaine.
3.  Gestion des surfaces herbeuses.
4.  Gestion des sols rouges et bruns.
5.  Gestion des rochers.
6.  Collisions adaptées au joueur.
7.  Organisation en secteurs indépendants.
8.  Préparation au chargement progressif.

### Optimisation

Prévoir différents niveaux de détail et des terrains compatibles avec
les quatre profils graphiques.

Ne pas créer toute la carte en une seule géométrie lourde.

### Livrables

-   Scène Godot du terrain.
-   Ressources utilisées.
-   Captures d'écran.
-   Mesures de performances.
-   Rapport des collisions.

Conserver les terrains originaux et leurs sources.

------------------------------------------------------------------------

# PROMPT 04 --- Création des routes et chemins

## Mission : Road System --- routes et circulation

Créer le réseau routier de notre monde fictif.

Nous voulons des routes inspirées des paysages congolais.

### Catégories

-   Routes principales.
-   Routes secondaires.
-   Routes de quartier.
-   Routes en terre.
-   Chemins villageois.
-   Sentiers forestiers.
-   Passages piétons.
-   Petits ponts.

### Caractéristiques

Les routes doivent suivre naturellement le relief.

Prévoir différentes largeurs, matériaux, textures et dégradations
visuelles.

Créer un système réutilisable pour ajouter des routes sans reconstruire
le terrain.

Prévoir les collisions et la navigation des personnages.

Ne pas reproduire le réseau routier d'une ville existante.

### Livrables

-   Scènes réutilisables.
-   Système de création des routes.
-   Matériaux.
-   Collisions.
-   Tests de circulation.

------------------------------------------------------------------------

# PROMPT 05 --- Architecture congolaise fictive

## Mission : Building System --- architecture originale

Créer une collection de bâtiments entièrement originaux pour L'EST
N'OUBLIE PAS.

Nous voulons une architecture inspirée des constructions congolaises,
mais aucune reproduction exacte d'un bâtiment réel.

### Catégories

1.  Maisons familiales.
2.  Maisons en briques.
3.  Maisons en béton.
4.  Maisons avec toiture métallique.
5.  Boutiques.
6.  Marchés.
7.  Écoles.
8.  Centres de santé.
9.  Bâtiments administratifs fictifs.
10. Lieux communautaires.
11. Entrepôts.
12. Arrêts de transport.

Chaque catégorie doit proposer plusieurs variations.

### Exigences

-   Modèles 3D réalistes.
-   Textures PBR.
-   Portes et fenêtres cohérentes.
-   Intérieurs pour les bâtiments nécessaires aux missions.
-   Collisions.
-   Niveaux de détail.
-   Variantes de matériaux et de couleurs.

Créer un système modulaire permettant de combiner des éléments
architecturaux.

Ne pas créer chaque maison manuellement si des modules réutilisables
peuvent être utilisés.

Ne pas modifier les modèles originaux pendant les optimisations.

### Livrables

Bibliothèque de bâtiments, scènes Godot, matériaux et captures de
validation.

------------------------------------------------------------------------

# PROMPT 06 --- Création de la végétation

## Mission : Vegetation System

Créer une végétation inspirée de l'environnement naturel congolais.

### Catégories

-   Grands arbres.
-   Petits arbres.
-   Palmiers.
-   Bananeraies.
-   Arbustes.
-   Herbes.
-   Plantes tropicales.
-   Végétation de rivière.
-   Végétation de montagne.
-   Plantes décoratives de village.

### Exigences

Chaque modèle doit être identifié, classé et documenté.

Créer plusieurs variantes pour éviter la répétition visuelle.

Prévoir les systèmes LOD.

Prévoir les profils `PC_ULTRA`, `PC_LIGHT`, `ANDROID` et
`ANDROID_ULTRA_LIGHT`.

Optimiser les instances avec les techniques adaptées de Godot, notamment
MultiMesh lorsque cela est pertinent.

Préserver les ressources sources.

Ne pas remplacer automatiquement les modèles originaux.

### Livrables

Bibliothèque végétale, scènes de test, captures comparatives et rapport
de performances.

------------------------------------------------------------------------

# PROMPT 07 --- Météo, lumière et ambiance

## Mission : Atmosphere and Weather System

Créer un système environnemental immersif.

### Conditions

-   Journée ensoleillée.
-   Ciel couvert.
-   Pluie.
-   Brouillard.
-   Lever du soleil.
-   Coucher du soleil.
-   Nuit.
-   Variations d'éclairage.

### Le système doit contrôler

-   `WorldEnvironment`.
-   `DirectionalLight3D`.
-   Ciel.
-   Brouillard.
-   Particules de pluie.
-   Matériaux mouillés.
-   Ambiance sonore.

Prévoir des paramètres adaptés aux quatre profils graphiques.

Ne pas multiplier les effets lourds sur Android.

### Livrables

Une scène de démonstration avec plusieurs conditions météorologiques et
un rapport de performance.

------------------------------------------------------------------------

# PROMPT 08 --- Personnage FPS

## Mission : Player FPS System

Développer le personnage principal à la première personne.

### Fonctions

-   Marche.
-   Course.
-   Saut.
-   Accroupissement.
-   Caméra FPS.
-   Interactions.
-   Détection des objets.
-   Animations.
-   Sons de déplacement.
-   Gestion des commandes.

### Commandes

**PC :** clavier et souris.\
**Android :** commandes tactiles configurables.

### Architecture

Séparer le mouvement, la caméra, les interactions et les animations.

Prévoir un système d'entrée commun permettant d'utiliser PC et Android
sans dupliquer le gameplay.

### Livrables

Scène `Player.tscn`, scripts, animations, commandes et tests de
déplacement.

------------------------------------------------------------------------

# PROMPT 09 --- Civils et personnages

## Mission : Civilian and NPC System

Créer les personnages de notre univers fictif.

### Catégories

-   Adultes.
-   Enfants.
-   Parents.
-   Commerçants.
-   Enseignants.
-   Soignants.
-   Personnages communautaires.
-   Personnages secondaires.

Chaque personnage doit avoir une identité fictive, une apparence, des
animations et des dialogues adaptés.

### Comportements

-   Marcher.
-   Parler.
-   Attendre.
-   Travailler.
-   Interagir.
-   Suivre un personnage.
-   Rejoindre un lieu sûr.
-   Participer à une mission.

Prévoir la navigation, la détection des obstacles et la gestion des
animations.

Les personnages doivent conserver leur comportement sans provoquer une
surcharge de calcul.

### Livrables

Bibliothèque de personnages, scènes, animations et tests de navigation.

------------------------------------------------------------------------

# PROMPT 10 --- Dialogues et narration

## Mission : Narrative and Dialogue System

Créer le système narratif du jeu.

### Objectifs

-   Dialogues entre personnages.
-   Conversations avec les civils.
-   Témoignages fictifs inspirés de réalités documentées.
-   Sous-titres.
-   Choix narratifs.
-   Déclenchement de cinématiques.
-   Progression des événements.

### Langues

-   Français.
-   Lingala.
-   Swahili.
-   Possibilité d'ajouter d'autres langues locales.

Les témoignages doivent être traités avec dignité et ne jamais être
présentés comme de véritables témoignages historiques s'ils sont
fictifs.

Créer un système permettant de modifier les dialogues sans modifier le
code principal.

### Livrables

`DialogueManager`, format des dialogues, système de sous-titres et scène
de démonstration.

------------------------------------------------------------------------

# PROMPT 11 --- Gestion des missions

## Mission : Mission Management System

Développer un gestionnaire centralisé des missions.

### Fonctions

-   Début de mission.
-   Présentation des objectifs.
-   Objectifs principaux.
-   Objectifs secondaires.
-   Déclencheurs d'événements.
-   Dialogues associés.
-   Réussite.
-   Échec.
-   Conclusion.
-   Sauvegarde de progression.

Créer les six chapitres de campagne sous forme de données indépendantes
:

1.  La terre oubliée.
2.  Le dernier départ.
3.  Les voix du silence.
4.  La ville sous tension.
5.  Les témoins.
6.  L'espoir.

Chaque mission doit pouvoir charger sa propre scène et utiliser les
systèmes communs.

Prévoir les conditions de validation sans dépendre d'une carte
spécifique.

### Livrables

`MissionManager`, structure de données, scène de test et rapport de
validation.

------------------------------------------------------------------------

# PROMPT 12 --- Gameplay et action

## Mission : Gameplay and Action System

Créer les mécaniques de gameplay nécessaires à la campagne FPS.

### Fonctions

-   Gestion des interactions.
-   Système de progression.
-   Gestion des équipements fictifs.
-   Système de santé de jeu.
-   Gestion des événements scénarisés.
-   Confrontations fictives.
-   Objectifs de protection des civils.
-   Missions de secours.
-   Missions d'accompagnement.

Les affrontements doivent rester des séquences de jeu fictives,
équilibrées et non graphiques.

Le système doit être modulaire et ne pas être lié à une seule mission.

La protection des civils et la progression narrative doivent rester des
mécaniques centrales.

### Livrables

Systèmes de gameplay, scènes de test, scripts et rapports de validation.

------------------------------------------------------------------------

# PROMPT 13 --- Audio et cinématiques

## Mission : Audio and Cinematic System

Créer le système audio et cinématographique.

### Audio

-   Ambiance forestière.
-   Ambiance de village.
-   Ambiance urbaine.
-   Pluie.
-   Vent.
-   Voix des personnages.
-   Musiques originales.
-   Effets sonores.
-   Sons d'interaction.

### Cinématiques

-   Introduction des chapitres.
-   Présentation des missions.
-   Transitions.
-   Dialogues scénarisés.
-   Conclusion des épisodes.

Prévoir la spatialisation audio, les sous-titres et le réglage
indépendant des volumes.

Optimiser le système pour PC et Android.

### Livrables

`AudioManager`, `CinematicManager`, scènes de démonstration et rapport
de tests.

------------------------------------------------------------------------

# PROMPT 14 --- Profils graphiques et optimisation

## Mission : Performance and Quality Profiles

Créer les quatre profils de qualité :

1.  `PC_ULTRA`
2.  `PC_LIGHT`
3.  `ANDROID`
4.  `ANDROID_ULTRA_LIGHT`

### Gérer

-   Résolution.
-   Textures.
-   Ombres.
-   LOD.
-   Distance d'affichage.
-   Végétation.
-   Effets visuels.
-   Éclairage.
-   Nombre de personnages.
-   Qualité audio.

Créer un sélecteur automatique et manuel.

Le choix manuel doit être prioritaire sur la détection automatique.

Les changements doivent être appliqués sans redémarrage lorsque cela est
techniquement possible.

### Important

-   Ne jamais détruire les ressources originales.
-   Ne jamais déclarer une optimisation réussie sans mesure et
    comparaison.
-   Effectuer les tests PC dans un premier temps.
-   Préparer les tests Android pour la phase matérielle dédiée.

### Livrables

Gestionnaire de profils, interface de sélection, mesures comparatives et
rapport technique.

------------------------------------------------------------------------

# PROMPT 15 --- Tests finaux et validation

## Mission : Final QA and Project Validation

Effectuer un audit complet de L'EST N'OUBLIE PAS.

### Vérifier

-   Structure du projet.
-   Erreurs Godot.
-   Scripts.
-   Scènes.
-   Modèles 3D.
-   Textures.
-   Matériaux.
-   Animations.
-   Collisions.
-   Navigation des personnages.
-   Dialogues.
-   Missions.
-   Sauvegardes.
-   Audio.
-   Interface.
-   Profils graphiques.
-   Performances.

### Tester

1.  Démarrage du jeu.
2.  Menu principal.
3.  Chargement d'une mission.
4.  Déplacement du joueur.
5.  Interactions.
6.  Dialogues.
7.  Protection des civils.
8.  Fin de mission.
9.  Sauvegarde.
10. Rechargement.
11. Changement de profil graphique.

Produire un rapport détaillé avec les tests réussis, échoués et non
effectués.

Ne pas masquer les erreurs.

Ne pas déclarer le projet terminé si des fonctionnalités essentielles ne
fonctionnent pas.

Conserver tous les fichiers originaux et les rapports de validation.

------------------------------------------------------------------------

# PROMPT 16 --- Directive permanente de continuité

## Mission : ne jamais reconstruire le projet

Tu travailles sur le projet existant L'EST N'OUBLIE PAS.

Avant chaque intervention :

1.  Examiner l'état actuel du projet.
2.  Identifier les modules déjà développés.
3.  Identifier les modules validés.
4.  Lire la documentation et les rapports précédents.
5.  Vérifier les fichiers et leurs dépendances.

### Règles absolues

-   Ne jamais recréer le projet à chaque étape.
-   Ne jamais supprimer un module fonctionnel pour le remplacer sans
    justification.
-   Ne jamais écraser les modèles originaux.
-   Ne jamais reconstruire une ville réelle.
-   Conserver l'univers fictif défini dans le document World Design.
-   Ajouter uniquement les fonctionnalités demandées.
-   Réutiliser les scènes et scripts existants.
-   Préserver la compatibilité avec les quatre profils.
-   Effectuer les tests après chaque modification.

### Gestion des versions

Avant une modification importante, créer un point de sauvegarde ou un
commit Git.

Après chaque étape, mettre à jour : - `PROJECT_STATUS.md` -
`CHANGELOG.md` - `TEST_REPORT.md` - `ASSET_REGISTRY.md` -
`WORLD_DESIGN.md` si nécessaire.

### À la fin de chaque étape, fournir

1.  Travail effectué.
2.  Fichiers créés.
3.  Fichiers modifiés.
4.  Tests exécutés.
5.  Résultats.
6.  Problèmes restants.
7.  Prochaine étape proposée.

ATTENDRE LA VALIDATION DU RESPONSABLE DU PROJET AVANT DE PASSER À
L'ÉTAPE SUIVANTE.

La continuité, la préservation des ressources et la stabilité du projet
sont prioritaires.

------------------------------------------------------------------------

# Première démonstration jouable --- DEMO_01

Avant de construire toute la campagne, créer une démonstration complète
dans une petite zone fictive inspirée du Nord-Kivu, sans reproduire un
lieu réel.

La démonstration devra contenir : - Une petite zone 3D originale. - Un
personnage jouable en première personne. - Une caméra immersive. - Des
bâtiments et une végétation réalistes. - Cinq à dix personnages civils
de démonstration. - Des dialogues. - Un objectif de protection des
civils. - Une mission complète avec début et fin. - Un système de
sauvegarde. - Un menu de paramètres graphiques. - Un sélecteur des
quatre profils.

Cette démonstration servira de référence pour mesurer la qualité
visuelle et les performances avant de construire les six chapitres.

## Ordre conseillé pour démarrer

Commencer par les étapes 01, 02 et 03 : 1. Fondations Godot 4. 2.
Univers géographique fictif. 3. Terrain 3D.

Ne commencer ni les personnages ni la campagne complète avant validation
de la base géographique.

**Principe directeur : nous ne reconstruisons pas une ville congolaise
existante. Nous inventons un territoire qui pourrait réellement exister
au Congo, avec sa propre identité, son histoire et sa géographie.**
