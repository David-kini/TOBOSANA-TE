# MAKILA - Script d'enregistrement des voix

**Première partie : Kivunda, juillet 2012.** 125 répliques (000 à 124), dans l'ordre exact de l'enum `R_...` de `src/scenario_textes.h` (français) et `src/scenario_textes_ln.h` (lingala).

> ATTENTION : le texte lingala est une traduction proposée par l'IA. Il doit être relu et corrigé par un locuteur lingala AVANT l'enregistrement. Si une phrase change, mets à jour aussi `scenario_textes_ln.h` pour que le sous-titre corresponde à la voix.

Toutes les répliques ont une voix, y compris la narration, les objectifs et les titres d'écran (« JUILLET 2012 », « Mission 2 : ... ») : la voix off les lit, comme l'intro de Call of Duty.

## Comment enregistrer

1. **Matériel** : un téléphone suffit. Pièce calme, porte et fenêtres fermées, sans ventilateur ni télé. Une pièce avec des rideaux, des matelas ou des vêtements étouffe l'écho (un placard plein d'habits marche très bien).
2. **Position** : téléphone à environ 20 cm de la bouche, un peu de côté (pas en face) pour éviter les « p » et « b » qui claquent. Même place et même distance pour toutes les répliques d'un personnage.
3. **Un fichier par réplique**, nommé avec le numéro sur 3 chiffres du tableau :
   - `NNN_fr.wav` pour le français (ex. `000_fr.wav`, `047_fr.wav`) ;
   - `NNN_ln.wav` pour le lingala (ex. `000_ln.wav`, `047_ln.wav`).
4. **2 secondes de silence avant** chaque réplique (lance l'enregistrement, attends 2 secondes, puis parle). Arrête l'enregistrement environ 1 seconde après la fin.
5. Si tu te trompes, recommence toute la réplique dans un nouveau fichier ; garde la meilleure prise.
6. Les cris : recule un peu le téléphone (40 cm) pour que le son ne sature pas. Les murmures : rapproche-le (10 cm).
7. Les répliques en combat (« crié, essoufflé ») : fais quelques flexions ou cours sur place avant, la voix sera plus vraie.

### Conversion pour le jeu

Le jeu attend des fichiers bruts **s16 mono 22050 Hz** (même format que la musique) :

- `data/voix/fr/NNN.raw` pour le français ;
- `data/voix/ln/NNN.raw` pour le lingala.

Commande de conversion (une par fichier) :

```
ffmpeg -i NNN_fr.wav -ac 1 -ar 22050 -f s16le data/voix/fr/NNN.raw
ffmpeg -i NNN_ln.wav -ac 1 -ar 22050 -f s16le data/voix/ln/NNN.raw
```

Pour tout convertir d'un coup (bash, depuis le dossier des .wav) :

```
mkdir -p data/voix/fr data/voix/ln
for f in *_fr.wav; do n=${f%_fr.wav}; ffmpeg -y -i "$f" -ac 1 -ar 22050 -f s16le data/voix/fr/$n.raw; done
for f in *_ln.wav; do n=${f%_ln.wav}; ffmpeg -y -i "$f" -ac 1 -ar 22050 -f s16le data/voix/ln/$n.raw; done
```

Une voix manquante n'empêche pas le jeu de tourner : le sous-titre s'affiche seul.

## Distribution suggérée des rôles

Au minimum **10 voix différentes** (idéalement 12 à 14). Une même personne peut doubler un petit rôle si elle change nettement sa voix et que les deux personnages ne se parlent pas.

| Voix | Rôles | Nombre de répliques | Profil |
|---|---|---|---|
| 1 | Narrateur (voix off) : intro, titres d'écran, objectifs, narration, écran de fin | 53 | Homme ou femme âgé(e), voix grave de témoin, posée |
| 2 | Patrick | 21 | Jeune homme d'environ 20 ans |
| 3 | Sergent Makwala | 9 | Homme d'environ 40 ans, autoritaire mais humain |
| 4 | Joel | 6 | Homme d'environ 30 ans, calme, doux |
| 5 | Kalume | 6 | Très jeune homme (19 ans), voix claire |
| 6 | Bahati | 4 | Homme de 34 ans, chaleureux, peut chanter |
| 7 | Tshibangu | 4 | Homme de 46 ans, voix usée, lente |
| 8 | Mwamba | 9 | Homme de 38 ans, voix de père, profonde |
| 9 | Enfants : Merveille (8 ans, 2), Junior (10 ans, 1), Grâce (6 ans, 1), Un enfant (1) | 5 | 2 ou 3 enfants (une fille pour Merveille et Grâce, un garçon pour Junior et Un enfant) |
| 10 | Habitants : Habitant (3), Habitante (1), Une mère (1), Un père (1), Soldat FARDC (1), Chauffeur (1) | 8 | 2 à 4 adultes (au moins une femme pour Habitante et Une mère) |

Les enfants doivent être enregistrés avec l'accord de leurs parents, en présence d'un adulte, et sans forcer les cris.

## Répliques par mission

Colonne « Personnage » : quand le nom affiché change en lingala, les deux sont donnés (FR / lingala).

### Intro historique

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 000 | Narrateur (voix off) | Au cœur de l'Afrique se trouve un pays immense : | Na motema ya Afrika ezali na mboka moko monene : | voix grave de témoin, lente, pauses |
| 001 | Narrateur (voix off) | la République démocratique du Congo. | Republiki Demokratiki ya Kongo. | voix grave de témoin, lente, pauses |
| 002 | Narrateur (voix off) | Cuivre, cobalt, or, diamant, coltan... Sa terre est riche. | Cuivre, cobalt, wolo, diamant, coltan... Mabele ezali na bomengo. | voix grave de témoin, lente, pauses |
| 003 | Narrateur (voix off) | Le 30 juin 1960, le Congo devient indépendant. | Na mokolo ya 30 juin 1960, Kongo ezwi lipanda. | voix grave de témoin, lente, pauses |
| 004 | Narrateur (voix off) | Le peuple rêve de liberté, de dignité, d'un avenir. | Bato bazali kolota bonsomi, lokumu mpe lobi ya malamu. | voix grave de témoin, lente, pauses |
| 005 | Narrateur (voix off) | Mais les richesses attirent les convoitises. | Kasi bomengo yango ebendaka lokoso ya bato. | voix grave de témoin, lente, pauses |
| 006 | Narrateur (voix off) | Dans l'Est, des groupes armés se disputent la terre. | Na ngambo ya Est, bituluku ya mandoki babundaka mpo na mabele. | voix grave de témoin, lente, pauses |
| 007 | Narrateur (voix off) | Massacres. Villages brûlés. Familles séparées. | Bato babomami. Bamboka etumbami. Mabota ekabwani. | voix grave de témoin, lente, pauses |
| 008 | Narrateur (voix off) | Des mères appellent leurs enfants sans réponse. | Bamama bazali kobenga bana na bango, moto moko te ayanoli. | voix grave de témoin, lente, pauses |
| 009 | Narrateur (voix off) | Des pères partent défendre les leurs et ne reviennent pas. | Batata bakendaka kobatela bato na bango, mpe bazongaka te. | voix grave de témoin, lente, pauses |
| 010 | Narrateur (voix off) | En 2012, une nouvelle rébellion naît : le M23. | Na 2012, botomboki ya sika ebimi : M23. | voix grave de témoin, lente, pauses |
| 011 | Narrateur (voix off) | Dans les villages isolés, l'armée est débordée. | Na bamboka ya mosika, basoda bazali moke, bakoki lisusu te. | voix grave de témoin, lente, pauses |
| 012 | Narrateur (voix off) | Quand personne ne vient, un civil doit choisir : | Soki moto moko te ayei, mwana mboka asengeli kopona : | voix grave de témoin, lente, pauses |
| 013 | Narrateur (voix off) | fuir pour sauver sa vie... ou rester pour défendre les siens. | kokima mpo na bomoi na ye... to kotikala kobatela bato na ye. | voix grave de témoin, lente, pauses |

### Mission 1 : La première résistance

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 014 | Narrateur (voix off) | JUILLET 2012 | SANZA YA NSAMBO 2012 | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 015 | Narrateur (voix off) | TERRITOIRE DE RUTSHURU - KIVUNDA | TERITWARE YA RUTSHURU - KIVUNDA | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 016 | Narrateur (voix off) | Le M23 entre dans le village. | M23 ekoti na mboka. | voix off grave, sobre |
| 017 | Narrateur (voix off) | Patrick, 20 ans, n'est pas soldat. Mais il ne fuira pas. | Patrick, mibu 20, azali soda te. Kasi akokima te. | voix off grave, ferme sur « il ne fuira pas » |
| 018 | Narrateur (voix off) | Défends-toi avec ce que tu trouves | Bundela bomoi na yo na eloko nyonso okomona | voix off neutre, claire, rythme normal (objectif affiché) |
| 019 | Narrateur (voix off) | Ramasse le fusil du combattant tombé | Zwa fusil ya mobundi oyo akwei | voix off neutre, claire, rythme normal (objectif affiché) |
| 020 | Narrateur (voix off) | Repousse les premiers combattants du M23 | Bengana babundi ya liboso ya M23 | voix off neutre, claire, rythme normal (objectif affiché) |
| 021 | Patrick | Ils sont entrés dans Kivunda... Mama, cache-toi ! | Bakoti na Kivunda... Mama, bombana ! | crié, essoufflé, panique |
| 022 | Habitant / Mwana mboka | Patrick ! Ils tirent sur tout le monde ! | Patrick ! Bazali kobeta masasi na bato nyonso ! | hurlé de terreur, en courant |
| 023 | Patrick | Restez derrière moi ! Ne vous dispersez pas ! | Botikala sima na ngai ! Bopalangana te ! | crié, ordre, essoufflé |
| 024 | Habitante / Mwasi ya mboka | Patrick, on te suit ! Ne nous laisse pas ! | Patrick, tozali kolanda yo ! Kotika biso te ! | suppliant, crié, voix tremblante |
| 025 | Patrick | Ils comptent sur moi... Je ne peux plus reculer. | Bazali kotia motema na ngai... Nakoki lisusu kozonga sima te. | bas, pour lui-même, décision qui se forme |

### Mission 2 : Protéger les habitants

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 026 | Narrateur (voix off) | Mission 2 : Protéger les habitants | Misio 2 : Kobatela bato ya mboka | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 027 | Narrateur (voix off) | Conduis les habitants jusqu'à l'école | Kamba bato ya mboka tii na kelasi | voix off neutre, claire, rythme normal (objectif affiché) |
| 028 | Narrateur (voix off) | Tiens la position : protège les familles | Tikala na esika : batela mabota | voix off neutre, claire, rythme normal (objectif affiché) |
| 029 | Narrateur (voix off) | Ne laisse pas les combattants atteindre les familles | Kotika te babundi bakoma epai ya mabota | voix off neutre, claire, rythme normal (objectif affiché) |
| 030 | Habitant / Mwana mboka | L'école ! Les murs sont épais, on peut tenir là-bas ! | Kelasi ! Bifelo na yango ezali makasi, tokoki kotelema kuna ! | crié, espoir soudain |
| 031 | Patrick | Merveille, Junior, Grâce ! Venez, tenez-vous la main ! | Merveille, Junior, Grâce ! Boya, bosimbana maboko ! | crié mais doux pour les enfants, pressé |
| 032 | Merveille | Grand frère Patrick... j'ai peur. | Yaya Patrick... nazali kobanga. | enfant de 8 ans, petite voix, tremblante, presque murmurée |
| 033 | Patrick | Je suis là. Personne ne vous touchera. | Nazali awa. Moto moko te akosimba bino. | calme, rassurant, voix basse et chaude |
| 034 | Habitant / Mwana mboka | Ils reviennent ! Ils sont nombreux ! | Bazali kozonga ! Bazali ebele ! | crié, alarme |
| 035 | Patrick | Baissez la tête ! Je tiens la porte ! | Bokitisa mitu ! Nasimbi ekuke ! | crié, essoufflé, sous les tirs |

### Mission 3 : Le char et la maison

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 036 | Narrateur (voix off) | Mission 3 : Le char et la maison | Misio 3 : Char mpe ndako | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 037 | Narrateur (voix off) | Survis au char : reste à couvert | Bika liboso ya char : bombama sima ya eloko | voix off neutre, claire, rythme normal (objectif affiché) |
| 038 | Narrateur (voix off) | Les balles ne percent pas le blindage | Masasi ekotobola ebende na yango te | voix off neutre, claire, rythme normal (objectif affiché) |
| 039 | Patrick | Un char... Ils ont amené un char contre un village ! | Char... Bamemi char mpo na kobundisa mboka moko ! | incrédule, souffle coupé, puis crié |
| 040 | Patrick | Non ! Pas la maison de Papa Kasereka ! Il y a des gens ! | Te ! Ndako ya Papa Kasereka te ! Bato bazali na kati ! | hurlé, désespéré |
| 041 | Narrateur (voix off) | La maison s'effondre dans la fumée. | Ndako ekweyi na kati ya molinga. | narration lente, grave, pause |
| 042 | Une mère / Mama moko | Mon enfant ! Où est mon enfant ?! | Mwana na ngai ! Mwana na ngai azali wapi ?! | cri déchirant de mère |
| 043 | Un père / Tata moko | Aidez-moi ! Ma femme est restée dedans ! | Bosalisa ngai ! Mwasi na ngai atikali na kati ! | crié, sanglots |
| 044 | Un enfant / Mwana moko | Maman ! Maman, réponds-moi ! | Mama ! Mama, yanola ngai ! | enfant, pleurs, crié |
| 045 | Narrateur (voix off) | Le canon du char se tourne vers Patrick. | Kanio ya char ebaluki epai ya Patrick. | narration tendue, rapide |
| 046 | Soldat FARDC / Soda FARDC | Roquette ! Feu ! | Roquette ! Beta ! | crié, bref, militaire |
| 047 | Sergent Makwala | FARDC ! Toi, le civil ! Tu es encore vivant ? | FARDC ! Yo, civil ! Ozali naino na bomoi ? | crié, autoritaire, surpris |

### Mission 4 : Le refus d'abandonner

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 048 | Narrateur (voix off) | Mission 4 : Le refus d'abandonner | Misio 4 : Koboya kotika bato | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 049 | Narrateur (voix off) | Couvre l'évacuation avec les FARDC | Batela bato bazali kokima elongo na FARDC | voix off neutre, claire, rythme normal (objectif affiché) |
| 050 | Narrateur (voix off) | Tiens jusqu'à l'arrivée des camions | Tikala makasi tii bakamio bakoya | voix off neutre, claire, rythme normal (objectif affiché) |
| 051 | Sergent Makwala | On ne peut plus tenir. Tout le monde se replie ! | Tokoki lisusu kotelema te. Bato nyonso, bozonga sima ! | crié, autoritaire, essoufflé |
| 052 | Patrick | Je ne partirai pas ! Regardez ces gens ! | Nakokende te ! Botala bato oyo ! | crié, colère |
| 053 | Patrick | Vous voulez que je les abandonne ici ? | Bolingi natika bango awa ? | colère, voix qui se brise |
| 054 | Sergent Makwala | Patrick, si nous restons, personne ne sortira vivant ! | Patrick, soki totikali, moto moko te akobima na bomoi ! | crié, désespéré, autoritaire |
| 055 | Patrick | Alors partez ! Moi, je reste avec eux ! | Bongo bokende ! Ngai, natikali elongo na bango ! | crié, obstiné |
| 056 | Joel | Sergent, il ne nous écoutera pas... | Sergent, akoyoka biso te... | bas, résigné |
| 057 | Sergent Makwala | Pardonne-moi, mon frère. | Limbisa ngai, ndeko na ngai. | murmuré, voix brisée, sincère |
| 058 | Narrateur (voix off) | Un coup de crosse. Tout devient noir. | Mbeta moko ya crosse. Nyonso ekomi molili. | narration très lente, sèche, puis silence |
| 059 | Sergent Makwala | Prenez les enfants ! Les petits d'abord ! | Bozwa bana ! Bana mike liboso ! | crié, urgent (son étouffé, entendu de loin) |
| 060 | Joel | Merveille, Junior, Grâce... montez, vite ! | Merveille, Junior, Grâce... bomata, noki ! | pressé, doux pour les enfants |

### Mission 5 : Le réveil

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 061 | Narrateur (voix off) | Mission 5 : Le réveil | Misio 5 : Kolamuka | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 062 | Patrick | Où suis-je ? Qu'est-ce qui s'est passé ? | Nazali wapi ? Nini esalemi ? | faible, groggy, voix pâteuse |
| 063 | Joel | Tu es avec nous. Nous avons dû quitter la position. | Ozali elongo na biso. Tosengelaki kotika esika na biso. | doux, bas, fatigué |
| 064 | Patrick | Les habitants ? Les enfants ? | Bato ya mboka ? Bana ? | inquiet, faible |
| 065 | Joel | Les enfants sont avec nous. Merveille dort contre toi. | Bana bazali elongo na biso. Merveille alali pembeni na yo. | doux, presque murmuré |
| 066 | Joel | Repose-toi. Tu es blessé. | Pema. Ozoki. | doux, protecteur |
| 067 | Patrick | Et les autres ? | Mpe basusu ? | faible, inquiet, petite pause avant |
| 068 | Narrateur (voix off) | Joel baisse les yeux. Il ne répond pas. | Joel akitisi miso. Ayanoli te. | narration lente, lourde, silence après |
| 069 | Kalume | Motos ! Derrière nous ! M23 ! | Bamoto ! Sima na biso ! M23 ! | hurlé, alarme |
| 070 | Sergent Makwala | Patrick, tu sais tirer. Prends ce fusil ! | Patrick, oyebi kobeta masasi. Zwa fusil oyo ! | crié, ordre rapide |

### Mission 6 : La fuite sans fin (sacrifice de Kalume)

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 071 | Narrateur (voix off) | Mission 6 : La fuite sans fin | Misio 6 : Kokima oyo esilaka te | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 072 | Narrateur (voix off) | Abats les motos du M23 qui poursuivent le convoi | Kweisa bamoto ya M23 oyo bazali kolanda bakamio | voix off neutre, claire, rythme normal (objectif affiché) |
| 073 | Narrateur (voix off) | Le camion est touché : protège les enfants | Kamio ezoki : batela bana | voix off neutre, claire, rythme normal (objectif affiché) |
| 074 | Narrateur (voix off) | Fuis à pied vers la forêt | Kima na makolo tii na zamba | voix off neutre, claire, rythme normal (objectif affiché) |
| 075 | Junior | Patrick ! Ils sont trop nombreux ! | Patrick ! Bazali ebele koleka ! | enfant de 10 ans, crié, terrifié |
| 076 | Chauffeur / Shofele | Le moteur ! Il est touché, on n'avance plus ! | Moteur ! Ezoki, tokoki lisusu kotambola te ! | crié, paniqué, bruit de moteur |
| 077 | Kalume | Ma jambe... Je ne peux plus courir. Partez. | Lokolo na ngai... Nakoki lisusu kopota mbangu te. Bokende. | douleur, essoufflé, voix qui lâche |
| 078 | Patrick | On te porte ! On reste ensemble ! | Tokomema yo ! Totikala elongo ! | crié, refus, essoufflé |
| 079 | Kalume | Maman m'attend à la maison. | Mama azali kozela ngai na ndako. | doux, voix brisée, presque un sourire |
| 080 | Kalume | Elle croit que je reviendrai sur mes deux jambes. | Akanisi ete nakozonga na makolo na ngai mibale. | voix brisée, presque murmurée |
| 081 | Kalume | Faites-moi une promesse : ne laissez pas mon nom disparaître. | Bolakela ngai elaka : botika te kombo na ngai ebunga. | supplication, voix brisée, lente |
| 082 | Kalume | Je m'appelle Kalume ! Dites-le à ma mère ! | Kombo na ngai Kalume ! Boyebisa mama na ngai ! | crié, fier, en larmes |
| 083 | Sergent Makwala | Kalume... Tout le monde, à la forêt ! | Kalume... Bato nyonso, na zamba ! | gorge serrée, puis crié, ordre |

### Mission 7 : Les hommes qui restent (Bahati, Tshibangu, Mwamba)

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 084 | Narrateur (voix off) | Mission 7 : Les hommes qui restent | Misio 7 : Mibali oyo batikalaka | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 085 | Narrateur (voix off) | Traverse la rivière avec les enfants | Katisa ebale elongo na bana | voix off neutre, claire, rythme normal (objectif affiché) |
| 086 | Narrateur (voix off) | Avance dans la forêt avec les soldats | Kende liboso na zamba elongo na basoda | voix off neutre, claire, rythme normal (objectif affiché) |
| 087 | Narrateur (voix off) | Atteins la colline de regroupement | Koma na ngomba ya bosangani | voix off neutre, claire, rythme normal (objectif affiché) |
| 088 | Bahati | Passez la rivière ! Je les retiens sur la rive ! | Bokatisa ebale ! Nakosimba bango awa na libongo ! | crié, sous les tirs, ferme |
| 089 | Patrick | Bahati, viens avec nous ! | Bahati, yaka elongo na biso ! | crié, suppliant |
| 090 | Bahati | Le Seigneur est mon berger... je ne manquerai de rien. | Nkolo azali mobateli na ngai... nakozanga eloko te. | chanté-parlé, calme au milieu des tirs |
| 091 | Bahati | Dites au pasteur que, pour une fois, je suis resté jusqu'à la fin. | Boyebisa pasteur ete, mbala oyo, natikali tii na suka. | sourire dans la voix, humour malgré tout |
| 092 | Bahati | Allez ! Ne vous retournez pas ! | Bokende ! Botala sima te ! | crié, dernier ordre, ferme |
| 093 | Narrateur (voix off) | Sur la rive, la voix de Bahati chante encore. Puis plus rien. | Na libongo, mongongo ya Bahati ezali naino koyemba. Sima, nye. | narration lente, grave, longue pause avant « Puis plus rien » |
| 094 | Tshibangu | Ils nous encerclent. Il faut les attirer ailleurs. | Bazingi biso. Tosengeli kobenda bango esika mosusu. | bas, tendu, rapide (on chuchote en forêt) |
| 095 | Tshibangu | J'ai déjà vu trop de familles fuir. | Namoni mabota ebele bazali kokima. | grave, las, lent |
| 096 | Tshibangu | Aujourd'hui, je veux au moins sauver celles qui sont derrière nous. | Lelo, nalingi ata kobikisa baye bazali sima na biso. | grave, déterminé, calme |
| 097 | Patrick | Tshibangu, non ! Pas toi aussi ! | Tshibangu, te ! Yo mpe te ! | chuchoté-crié, désespéré |
| 098 | Tshibangu | Je prends la radio. Ils suivront le bruit. Courez ! | Nazwi radio. Bakolanda makelele. Bopota mbangu ! | chuchoté, ferme, puis « Courez ! » plus fort |
| 099 | Narrateur (voix off) | Au loin, la radio grésille. Les tirs s'éloignent de vous. | Mosika, radio ezali kosala makelele. Masasi ezali kokende mosika. | narration lente, voix basse |
| 100 | Mwamba | Patrick. Regarde ces enfants derrière nous. | Patrick. Tala bana oyo bazali sima na biso. | calme, grave, essoufflé |
| 101 | Mwamba | Ils ne savent même pas pourquoi on leur fait vivre tout ça. | Bayebi ata te mpo na nini bazali komona pasi oyo nyonso. | doux, amer, lent |
| 102 | Mwamba | Allez... partez ! Ne les laissez pas grandir en croyant | Bokende... bokende ! Botika te bakola na makanisi | pressant, voix qui monte |
| 103 | Mwamba | que personne ne s'est battu pour eux. | ete moto moko te abundaki mpo na bango. | pressant, voix qui se brise |
| 104 | Mwamba | Leur âge n'est pas celui de la guerre. | Mibu na bango ezali mibu ya bitumba te. | lent, grave, chaque mot posé (phrase-signature) |
| 105 | Mwamba | C'est l'âge de vivre, de rire, d'apprendre et de rêver. | Ezali mibu ya kozala na bomoi, koseka, koyekola mpe kolota. | lent, chaleureux, presque souriant (phrase-signature) |
| 106 | Mwamba | Si je ne rentre pas, dites à ma femme que je l'aime. | Soki nazongi te, boyebisa mwasi na ngai ete nalingaka ye. | voix brisée, presque murmurée |
| 107 | Mwamba | Dites à mes cinq enfants que leur père s'est battu pour la paix. | Boyebisa bana na ngai mitano ete tata abundaki mpo na kimia. | voix brisée, fier, larmes retenues |
| 108 | Patrick | Non ! On part ensemble ! | Te ! Tokende elongo ! | crié, en larmes |
| 109 | Mwamba | Cette fois, mon frère... laisse-moi leur offrir une chance de vivre. | Mbala oyo, ndeko... tika ngai napesa bango libaku ya kobika. | doux, calme, voix brisée, adieu |

### Mission 8 : La zone de regroupement et fin

| N° | Personnage | Texte FR | Texte lingala | Indication de jeu |
|---|---|---|---|---|
| 110 | Narrateur (voix off) | Mission 8 : La zone de regroupement | Misio 8 : Esika ya bosangani | voix off, posée, détachée, comme un titre (pause d'1 s après) |
| 111 | Narrateur (voix off) | Rejoins la zone de regroupement des FARDC | Koma na esika ya bosangani ya FARDC | voix off neutre, claire, rythme normal (objectif affiché) |
| 112 | Sergent Makwala | On est arrivés. On est vivants. | Tokomi. Tozali na bomoi. | épuisé, souffle, soulagement |
| 113 | Patrick | Kalume... Bahati... Tshibangu... Mwamba... | Kalume... Bahati... Tshibangu... Mwamba... | murmuré, lent, une pause entre chaque nom |
| 114 | Joel | Ils ne reviendront pas, Patrick. | Bakozonga lisusu te, Patrick. | doux, grave, bas |
| 115 | Grâce | Grand frère, ils sont partis où, les soldats ? | Yaya, basoda bakei wapi ? | enfant de 6 ans, innocent, petite voix |
| 116 | Patrick | Ils sont restés pour que tu puisses grandir. | Batikalaki mpo ete okoka kokola. | doux, voix qui tremble, retenue |
| 117 | Merveille | Tu m'apprendras encore à lire ? | Okoteya ngai lisusu kotanga ? | enfant de 8 ans, timide, espoir |
| 118 | Patrick | Oui. Je te le promets. | Iyo. Nalakeli yo yango. | doux, sourire triste, ferme |
| 119 | Sergent Makwala | L'armée a besoin d'hommes comme toi, Patrick. Pense-y. | Armée ezali na posa ya mibali lokola yo, Patrick. Kanisa yango. | calme, grave, sérieux |
| 120 | Narrateur (voix off) | Kalume, 19 ans. Bahati, 34 ans. Tshibangu, 46 ans. Mwamba, 38 ans. | Kalume mibu 19. Bahati mibu 34. Tshibangu mibu 46. Mwamba mibu 38. | voix off, très lente, pause après chaque nom et âge |
| 121 | Narrateur (voix off) | Ils ne sont jamais revenus. | Bazongaki lisusu te. | voix off grave, silence après |
| 122 | Narrateur (voix off) | Leur âge n'est pas celui de la guerre. | Mibu na bango ezali mibu ya bitumba te. | voix grave de témoin, lente, pauses |
| 123 | Narrateur (voix off) | C'est l'âge de vivre, de rire, d'apprendre et de rêver. | Ezali mibu ya kozala na bomoi, koseka, koyekola mpe kolota. | voix grave de témoin, lente, pauses, un peu de lumière à la fin |
| 124 | Narrateur (voix off) | FIN DE LA PREMIÈRE PARTIE - KIVUNDA, 2012 | SUKA YA ETENI YA LIBOSO - KIVUNDA, 2012 | voix off, posée, détachée, comme un titre (pause d'1 s après) |

## Ajout v1.5 : mission 8, fuite vers les camps

Lingala proposé par Claude, à relire avant d'enregistrer.

| N° | Qui | Français | Lingala |
|---|---|---|---|
| 125 | Narrateur / texte écran | Ils ont marché toute la nuit. Ils ne sont plus seuls. | Batamboli butu mobimba. Bazali lisusu bango moko te. |
| 126 | Narrateur / texte écran | Des familles entières fuient vers les camps. | Mabota mobimba ezali kokima na ba camps. |
| 127 | Grâce | Grand frère, on rentre quand à la maison ? | Yaya, tokozonga na ndako ntango nini ? |
| 128 | Patrick | Quand on pourra y dormir sans avoir peur. | Ntango tokoki kolala kuna na kobanga te. |
| 129 | Sergent Makwala | Les camps sont derrière cette plaine. Restez groupés. | Ba camps ezali nsima ya esobe oyo. Botikala esika moko. |
| 130 | Narrateur / texte écran | Marche avec les familles | Tambola na mabota |
| 131 | Merveille | J'ai mal aux pieds, Patrick. | Makolo ezali kosala ngai mpasi, Patrick. |
| 132 | Patrick | Encore un peu. Tu vois les tentes, là-bas ? | Etikali moke. Omoni ba tente kuna ? |
| 133 | Joel | Des moteurs... derrière nous, dans la forêt ! | Ba moteurs... nsima na biso, na zamba ! |
| 134 | Sergent Makwala | Ils ont une mitrailleuse ! Tous derrière l'épave ! | Bazali na mitrailleuse ! Bino nyonso nsima ya motuka ! |
| 135 | Patrick | Prenez les enfants ! Baissez la tête ! | Bokamata bana ! Bokitisa mitu ! |
| 136 | Narrateur / texte écran | Protège les familles | Batela mabota |
| 137 | Sergent Makwala | Vise le tireur, ou fais sauter le pick-up ! | Beta mobeti masasi, to panza pick-up ! |
| 138 | Joel | Il en vient encore, entre les arbres ! | Basusu bazali koya, na kati ya banzete ! |
| 139 | Soldat FARDC | FARDC ! Ne tirez pas ! On vient du camp ! | FARDC ! Bobeta masasi te ! Touti na camp ! |
| 140 | Sergent Makwala | Vous tombez bien. On a des enfants avec nous. | Boyei malamu. Tozali na bana. |
| 141 | Soldat FARDC | Le camp déborde, mais vous y serez à l'abri. Montez ! | Camp etondi, kasi bokobatelama kuna. Bomata ! |
| 142 | Narrateur / texte écran | Derrière les tentes, d'autres familles. D'autres villages. | Nsima ya ba tente, mabota mosusu. Bamboka mosusu. |
| 143 | Narrateur / texte écran | Grâce a soif : trouve de l'eau | Grâce ayoki mposa ya mai : luka mai |
| 144 | Narrateur / texte écran | Rapporte l'eau à Grâce | Memela Grâce mai |
| 145 | Grâce | Merci, grand frère. J'en garde pour les autres. | Matondi, yaya. Nabombeli basusu ndambo. |
| 146 | Narrateur / texte écran | Va voir l'enfant qui pleure | Kende kotala mwana oyo azali kolela |
| 147 | Espoir | J'ai lâché la main de maman quand ils ont tiré... | Natikaki loboko ya mama ntango babetaki masasi... |
| 148 | Patrick | Viens. On va la retrouver. | Yaka. Tokoluka ye. |
| 149 | Narrateur / texte écran | Retrouve la mère d'Espoir | Salisa Espoir amona mama na ye |
| 150 | La mère | Espoir ! Mon fils... tu es vivant ! | Espoir ! Mwana na ngai... ozali na bomoi ! |
| 151 | Espoir | Maman ! | Mama ! |
| 152 | Junior | Patrick... et nous, qui nous cherche ? | Patrick... mpe biso, nani azali koluka biso ? |
| 153 | Patrick | Moi. Tant que je serai debout, moi. | Ngai. Soki nazali naino ya kotelema, ngai. |
| 154 | Narrateur / texte écran | Va à l'entrée du camp | Kende na ekuke ya camp |

## Ajout v1.6 : missions 9 à 13 (155 à 246)

Histoire et répliques proposées par l'IA, à valider par dev ; lingala à relire avant d'enregistrer.

### Mission 9 : Les portes de l'église

| N° | Qui | Français | Lingala (à relire) |
|---|---|---|---|
| 155 | Narrateur / texte écran | LES PORTES DE L'ÉGLISE | BIKUKE YA NDAKO-NZAMBE |
| 156 | Narrateur / texte écran | Quelques mois plus tard. Mabila brûle depuis l'aube. | Sanza moke na nsima. Mabila ezali kopela banda ntongo. |
| 157 | Lubuaku | Une dizaine d'hommes sur la place. Les habitants sont enfermés dans l'église. | Bato lokola zomi na libanda. Bato ya mboka bakangami na ndako-nzambe. |
| 158 | Sergent Makwala | Tu es sûr qu'ils sont vivants ? | Oyebi malamu ete bazali na bomoi ? |
| 159 | Lubuaku | Je les ai entendus chanter. | Nayokaki bango koyemba. |
| 160 | Patrick | Alors on ouvre cette porte. | Boye tofungola ekuke wana. |
| 161 | Narrateur / texte écran | Dégage la place de l'église | Bengana banguna na libanda ya ndako-nzambe |
| 162 | Narrateur / texte écran | Va à la porte de l'église | Kende na ekuke ya ndako-nzambe |
| 163 | Une femme | Ils ont fermé la porte. Puis ils ont mis le feu à nos maisons. | Bakangaki ekuke. Na nsima batumbaki bandako na biso. |
| 164 | Un habitant | Tout le monde n'est pas là. Trois des nôtres se sont cachés près des maisons. | Bato nyonso bazali awa te. Bato misato babombani pene ya bandako. |
| 165 | Patrick | Où ? | Wapi ? |
| 166 | Une femme | Suis la fumée. Mon fils est là-bas ! | Landa milinga. Mwana na ngai azali kuna ! |
| 167 | Narrateur / texte écran | Trouve les habitants cachés | Luka bato babombani |
| 168 | Narrateur / texte écran | Ramène-les à l'église | Zongisa bango na ndako-nzambe |
| 169 | Un rescapé | Je te suis ! Ne me laisse pas ! | Nazali kolanda yo ! Kotika ngai te ! |
| 170 | Lubuaku | Moteurs ! Ils reviennent par la route du sud ! | Mituka ! Bazali kozonga na nzela ya sudi ! |
| 171 | Narrateur / texte écran | Protège l'église | Batela ndako-nzambe |
| 172 | Une femme | Ils reviendront. | Bakozonga. |
| 173 | Patrick | Oui. Mais ce soir, vos enfants sont avec vous. | Iyo. Kasi na mpokwa oyo, bana na bino bazali na bino. |
| 174 | Sergent Makwala | Les familles partent vers les camps. On marche avec elles. | Mabota bazali kokende na bacamp. Tokotambola na bango. |

### Mission 10 : Sous les tentes

| N° | Qui | Français | Lingala (à relire) |
|---|---|---|---|
| 175 | Narrateur / texte écran | SOUS LES TENTES | NA NSE YA BATENTE |
| 176 | Ebembe | Quarante blessés, et plus un seul bandage. | Bazoki ntuku minei, mpe bandage ata moko te. |
| 177 | Patrick | Il reste une caisse à la distribution. J'y vais. | Etikali kesi moko na esika ya kokabola. Nakei. |
| 178 | Grâce | Grand frère... pourquoi les gens du nord courent ? | Yaya... mpo na nini bato ya nord bazali kopota mbango ? |
| 179 | Narrateur / texte écran | Trouve la caisse de soins | Luka kesi ya nkisi |
| 180 | Narrateur / texte écran | Rapporte la caisse à Ebembe | Memela Ebembe kesi |
| 181 | Lubuaku | Le M23 descend l'allée du nord ! Les familles ne savent rien ! | M23 bazali kokita na nzela ya nord ! Mabota bayebi eloko te ! |
| 182 | Sergent Makwala | Ils seront là dans deux minutes. Personne ne peut les prévenir à temps. | Bakozala awa na miniti mibale. Moto moko te akoki koyebisa bango na ntango. |
| 183 | Patrick | Moi, je cours. | Ngai, nakopota mbango. |
| 184 | Narrateur / texte écran | Cours prévenir les familles | Pota mbango kokebisa mabota |
| 185 | Patrick | Au poste de santé ! Vite, sans rien emporter ! | Na lopitalo ! Noki, bomema eloko te ! |
| 186 | Une mère | Les enfants ! Tenez-vous la main ! | Bana ! Bosimbana maboko ! |
| 187 | Narrateur / texte écran | Défends le poste de santé | Batela lopitalo |
| 188 | Ebembe | Je ne bouge pas d'ici. Tenez-les loin des blessés ! | Nakolongwa awa te. Bopekisa bango na bazoki ! |
| 189 | Lubuaku | Des motos ! Et un pick-up dans l'allée ! | Bamoto ! Mpe pick-up na nzela ! |
| 190 | Ebembe | Les tentes ont tenu. | Batente eyiki mpiko. |
| 191 | Merveille | Et demain ? | Mpe lobi ? |
| 192 | Patrick | Demain, on sera encore là. | Lobi, tokozala kaka awa. |
| 193 | Sergent Makwala | On nous appelle à Goma. La ville va tomber. | Bazali kobenga biso na Goma. Engumba elingi kokwea. |

### Mission 11 : Traverser Goma

| N° | Qui | Français | Lingala (à relire) |
|---|---|---|---|
| 194 | Narrateur / texte écran | TRAVERSER GOMA | KOKATISA GOMA |
| 195 | Chafu | L'avenue est barrée. Un pick-up, une mitrailleuse. Tout droit, c'est la mort. | Balabala ekangami. Pick-up moko, mitrailleuse moko. Soki okei semba, liwa. |
| 196 | Sergent Makwala | Des familles attendent au marché. Le camion ne passera pas tant qu'il tire. | Mabota bazali kozela na zando. Kaminyo ekoleka te soki ye azali kobeta. |
| 197 | Patrick | Alors je passe par les rues de derrière. | Boye nakoleka na babalabala ya nsima. |
| 198 | Narrateur / texte écran | Détruis le pick-up du barrage | Boma pick-up ya barrage |
| 199 | Chafu | Barrage détruit ! Va au marché, je garde le camion ! | Barrage ebukani ! Kende na zando, nakengeli kaminyo ! |
| 200 | Narrateur / texte écran | Rejoins les familles au marché | Kende epai ya mabota na zando |
| 201 | Une vendeuse | On nous a dit que personne ne viendrait. | Balobaki na biso ete moto moko te akoya. |
| 202 | Narrateur / texte écran | Conduis les familles au camion | Memela mabota na kaminyo |
| 203 | Chafu | Montez ! Les petits au milieu ! | Bomata ! Bana mike na katikati ! |
| 204 | Sergent Makwala | La route de l'ouest est coupée. Il faut traverser la ville. | Nzela ya ouest ekatani. Esengeli kokatisa engumba. |
| 205 | Patrick | Roule. Je couvre l'arrière. | Kumba. Nakobatela nsima. |
| 206 | Narrateur / texte écran | Protège le camion | Batela kaminyo |
| 207 | Chafu | Accrochez-vous ! Le pick-up nous suit ! | Bosimba makasi ! Pick-up ezali kolanda biso ! |
| 208 | Une vendeuse | Je n'ai même pas fermé ma porte. | Nakangaki kutu ekuke na ngai te. |
| 209 | Patrick | Vous la fermerez vous-même, un jour. | Mokolo mosusu, bokokanga yango bino moko. |

### Mission 12 : La voix sur la colline

| N° | Qui | Français | Lingala (à relire) |
|---|---|---|---|
| 210 | Narrateur / texte écran | LA VOIX SUR LA COLLINE | MONGONGO LIKOLO YA NGOMBA |
| 211 | Lemba | De là-haut, la radio porte jusqu'à l'état-major. D'ici, je parle tout seul. | Wuta likolo kuna, radio ekokoma na bakonzi. Awa, nazali koloba ngai moko. |
| 212 | Zobalazo | Il y a des guetteurs dans le hameau. Au premier tir, les autres arrivent. | Bakengeli bazali na mboka moke. Soki lisasi moko ebeti, basusu bakoya. |
| 213 | Patrick | Alors pas un tir. | Boye lisasi moko te. |
| 214 | Narrateur / texte écran | Prends le hameau, sans bruit : machette | Zwa mboka, na nye : mopanga |
| 215 | Narrateur / texte écran | Repéré ! Des renforts arrivent. | Bamoni yo ! Basusu bazali koya. |
| 216 | Lemba | C'est bon, j'arrive avec la radio ! | Malamu, nazali koya na radio ! |
| 217 | Narrateur / texte écran | Protège Lemba pendant qu'il émet | Batela Lemba ntango azali koloba |
| 218 | Lemba | Trop près ! Je ne peux plus émettre ! | Bazali pene ! Nakoki koloba lisusu te ! |
| 219 | Lemba | Ils m'ont entendu. Ils disent... de nous replier. Personne ne viendra. | Bayoki ngai. Balobi... tozonga nsima. Moto moko te akoya. |
| 220 | Sergent Makwala | Où est Zobalazo ? | Zobalazo azali wapi ? |
| 221 | Lemba | Il gardait la maison de l'ouest, près de la route. Il ne répond plus. | Azalaki kokengela ndako ya ouest, pene ya nzela. Azali koyanola lisusu te. |
| 222 | Narrateur / texte écran | Retrouve Zobalazo | Luka Zobalazo |
| 223 | Zobalazo | Patrick ? Je n'ai plus de balles... | Patrick ? Nazali lisusu na masasi te... |
| 224 | Narrateur / texte écran | Ramène Zobalazo au 4x4 | Zongisa Zobalazo na 4x4 |
| 225 | Zobalazo | Vous êtes revenus pour moi. | Bozongi mpo na ngai. |
| 226 | Patrick | J'ai déjà laissé quatre hommes derrière moi. Plus jamais. | Natika bato minei na nsima na ngai. Lisusu te. |
| 227 | Sergent Makwala | Il reste une route ouverte. Celle du lac. | Nzela moko etikali ya kofungwama. Oyo ya lac. |

### Mission 13 : La dernière barque

| N° | Qui | Français | Lingala (à relire) |
|---|---|---|---|
| 228 | Narrateur / texte écran | LA DERNIÈRE BARQUE | BWATO YA NSUKA |
| 229 | Narrateur / texte écran | Au bout de la route, il y a le lac. | Na nsuka ya nzela, ezali lac. |
| 230 | Ebembe | Trois barques attendent à la plage. Il en faudrait trente. | Mabwato misato bazali kozela na libongo. Esengelaki ntuku misato. |
| 231 | Sergent Makwala | Ils tiennent la grande rue. Les familles sont au marché, juste derrière. | Bakangi balabala monene. Mabota bazali na zando, kaka na nsima. |
| 232 | Narrateur / texte écran | Ouvre la grande rue | Fungola balabala monene |
| 233 | Narrateur / texte écran | Rejoins les familles au marché | Kende epai ya mabota na zando |
| 234 | Merveille | Patrick ! On t'a attendu ! | Patrick ! Tozelaki yo ! |
| 235 | Narrateur / texte écran | Conduis les familles à la plage | Memela mabota na libongo |
| 236 | Le passeur | Trois départs. Pas un de plus, les rameurs sont à bout. | Kokende mbala misato. Koleka te, bato ya nkai balembi. |
| 237 | Patrick | Les plus petits d'abord. | Bana mike liboso. |
| 238 | Narrateur / texte écran | Tiens la plage jusqu'au départ | Batela libongo tii bwato ekokende |
| 239 | Le passeur | La première est partie ! | Ya liboso ekei ! |
| 240 | Le passeur | Et de deux ! Tenez encore ! | Ya mibale ekei ! Boyika mpiko ! |
| 241 | Grâce | Tu montes, grand frère ? | Ozali komata, yaya ? |
| 242 | Patrick | Non. Pas cette fois. | Te. Mbala oyo te. |
| 243 | Merveille | Tu avais promis. | Olakaki. |
| 244 | Patrick | J'ai promis que vous vivriez. | Nalakaki ete bokozala na bomoi. |
| 245 | Sergent Makwala | Viens. Plus comme un civil. Comme l'un des nôtres. | Yaka. Lokola civil lisusu te. Lokola moko na biso. |
| 246 | Narrateur / texte écran | Ce soir-là, trois barques ont traversé le lac. Patrick est resté sur la rive. | Na mpokwa wana, mabwato misato ekatisaki lac. Patrick atikalaki na libongo. |
