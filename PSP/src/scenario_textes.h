/* MAKILA PSP — Première partie : Kivunda, juillet 2012 (8 missions).
   Textes de référence en FRANÇAIS : intro historique, écrans de mission, objectifs, dialogues des cinématiques.
   Chaque réplique a un identifiant (R_...). La traduction lingala (src/scenario_textes_ln.h) suit EXACTEMENT le même ordre.
   Voix enregistrées (facultatives, fournies par dev) : data/voix/fr/<NNN>.raw et data/voix/ln/<NNN>.raw,
   NNN = numéro de la réplique sur 3 chiffres (000 = R_INTRO_01), brut s16 mono 22050 Hz (même format que la musique).
   Une ligne fait au plus ~56 caractères (largeur de l'écran PSP avec la police du HUD). Pas de tiret long « — » (absent de la police).
   Histoire : Patrick Mbuyi, 20 ans, civil de Kivunda (village fictif du territoire de Rutshuru). Le M23 apparaît en mai 2012
   et prend Rutshuru en juillet 2012. Enfants connus de Patrick : Merveille (8 ans), Junior (10 ans), sa petite sœur Grâce (6 ans).
   Soldats FARDC de 2012 (choix recommandé, en attente de dev) : Makwala (sergent, survit), Joel (survit),
   et quatre hommes qui restent en arrière : Kalume (le jeune), Bahati (le croyant), Tshibangu (l'ancien), Mwamba (le père). */
#ifndef SCENARIO_TEXTES_H
#define SCENARIO_TEXTES_H

typedef struct { const char *qui, *texte; } Replique;   /* qui : nom affiché devant le sous-titre (0 = narration) */

enum {
	/* ---- Intro historique (voix off, texte sur fond noir et images) ---- */
	R_INTRO_01, R_INTRO_02, R_INTRO_03, R_INTRO_04, R_INTRO_05, R_INTRO_06, R_INTRO_07, R_INTRO_08,
	R_INTRO_09, R_INTRO_10, R_INTRO_11, R_INTRO_12, R_INTRO_13, R_INTRO_14,
	/* ---- Mission 1 : La première résistance ---- */
	R_M1_ECRAN1, R_M1_ECRAN2, R_M1_ECRAN3, R_M1_ECRAN4,
	R_M1_OBJ1, R_M1_OBJ2, R_M1_OBJ3,
	R_M1_P1, R_M1_C1, R_M1_P2, R_M1_C2, R_M1_P3,
	/* ---- Mission 2 : Protéger les habitants ---- */
	R_M2_ECRAN, R_M2_OBJ1, R_M2_OBJ2, R_M2_OBJ3,
	R_M2_C1, R_M2_P1, R_M2_ENF1, R_M2_P2, R_M2_VAGUE, R_M2_P3,
	/* ---- Mission 3 : Le char et la maison ---- */
	R_M3_ECRAN, R_M3_OBJ1, R_M3_OBJ2,
	R_M3_P1, R_M3_P2,
	R_M3_K1, R_M3_K2, R_M3_K3, R_M3_K4, R_M3_K5, R_M3_K6, R_M3_K7,
	/* ---- Mission 4 : Le refus d'abandonner ---- */
	R_M4_ECRAN, R_M4_OBJ1, R_M4_OBJ2,
	R_M4_K1, R_M4_K2, R_M4_K3, R_M4_K4, R_M4_K5, R_M4_K6, R_M4_K7, R_M4_K8, R_M4_K9, R_M4_K10,
	/* ---- Mission 5 : Le réveil ---- */
	R_M5_ECRAN,
	R_M5_K1, R_M5_K2, R_M5_K3, R_M5_K4, R_M5_K5, R_M5_K6, R_M5_K7, R_M5_K8, R_M5_K9,
	/* ---- Mission 6 : La fuite sans fin ---- */
	R_M6_ECRAN, R_M6_OBJ1, R_M6_OBJ2, R_M6_OBJ3,
	R_M6_C1, R_M6_C2,
	/* sacrifice 1 : Kalume, le jeune (le camion est immobilisé, les motos arrivent) */
	R_S1_1, R_S1_2, R_S1_3, R_S1_4, R_S1_5, R_S1_6, R_S1_7,
	/* ---- Mission 7 : Les hommes qui restent ---- */
	R_M7_ECRAN, R_M7_OBJ1, R_M7_OBJ2, R_M7_OBJ3,
	/* sacrifice 2 : Bahati, le croyant (traversée de la rivière) */
	R_S2_1, R_S2_2, R_S2_3, R_S2_4, R_S2_5, R_S2_6,
	/* sacrifice 3 : Tshibangu, l'ancien (la forêt, il attire les M23 avec la radio) */
	R_S3_1, R_S3_2, R_S3_3, R_S3_4, R_S3_5, R_S3_6,
	/* sacrifice 4 : Mwamba, le père de cinq enfants (la dernière colline) */
	R_S4_1, R_S4_2, R_S4_3, R_S4_4, R_S4_5, R_S4_6, R_S4_7, R_S4_8, R_S4_9, R_S4_10,
	/* ---- Mission 8 : La zone de regroupement ---- */
	R_M8_ECRAN, R_M8_OBJ1,
	R_M8_K1, R_M8_K2, R_M8_K3, R_M8_K4, R_M8_K5, R_M8_K6, R_M8_K7, R_M8_K8,
	R_FIN_1, R_FIN_2, R_FIN_3, R_FIN_4, R_FIN_5,
	NB_REPLIQUES
};

static const Replique REPLIQUES_FR[NB_REPLIQUES] = {
	/* Intro historique (environ 80 secondes de voix) */
	{0, "Au cœur de l'Afrique se trouve un pays immense :"},
	{0, "la République démocratique du Congo."},
	{0, "Cuivre, cobalt, or, diamant, coltan... Sa terre est riche."},
	{0, "Le 30 juin 1960, le Congo devient indépendant."},
	{0, "Le peuple rêve de liberté, de dignité, d'un avenir."},
	{0, "Mais les richesses attirent les convoitises."},
	{0, "Dans l'Est, des groupes armés se disputent la terre."},
	{0, "Massacres. Villages brûlés. Familles séparées."},
	{0, "Des mères appellent leurs enfants sans réponse."},
	{0, "Des pères partent défendre les leurs et ne reviennent pas."},
	{0, "En 2012, une nouvelle rébellion naît : le M23."},
	{0, "Dans les villages isolés, l'armée est débordée."},
	{0, "Quand personne ne vient, un civil doit choisir :"},
	{0, "fuir pour sauver sa vie... ou rester pour défendre les siens."},
	/* Mission 1 */
	{0, "JUILLET 2012"},
	{0, "TERRITOIRE DE RUTSHURU - KIVUNDA"},
	{0, "Le M23 entre dans le village."},
	{0, "Patrick, 20 ans, n'est pas soldat. Mais il ne fuira pas."},
	{0, "Défends-toi avec ce que tu trouves"},
	{0, "Ramasse le fusil du combattant tombé"},
	{0, "Repousse les premiers combattants du M23"},
	{"Patrick", "Ils sont entrés dans Kivunda... Mama, cache-toi !"},
	{"Habitant", "Patrick ! Ils tirent sur tout le monde !"},
	{"Patrick", "Restez derrière moi ! Ne vous dispersez pas !"},
	{"Habitante", "Patrick, on te suit ! Ne nous laisse pas !"},
	{"Patrick", "Ils comptent sur moi... Je ne peux plus reculer."},
	/* Mission 2 */
	{0, "Mission 2 : Protéger les habitants"},
	{0, "Conduis les habitants jusqu'à l'école"},
	{0, "Tiens la position : protège les familles"},
	{0, "Ne laisse pas les combattants atteindre les familles"},
	{"Habitant", "L'école ! Les murs sont épais, on peut tenir là-bas !"},
	{"Patrick", "Merveille, Junior, Grâce ! Venez, tenez-vous la main !"},
	{"Merveille", "Grand frère Patrick... j'ai peur."},
	{"Patrick", "Je suis là. Personne ne vous touchera."},
	{"Habitant", "Ils reviennent ! Ils sont nombreux !"},
	{"Patrick", "Baissez la tête ! Je tiens la porte !"},
	/* Mission 3 */
	{0, "Mission 3 : Le char et la maison"},
	{0, "Survis au char : reste à couvert"},
	{0, "Les balles ne percent pas le blindage"},
	{"Patrick", "Un char... Ils ont amené un char contre un village !"},
	{"Patrick", "Non ! Pas la maison de Papa Kasereka ! Il y a des gens !"},
	{0, "La maison s'effondre dans la fumée."},
	{"Une mère", "Mon enfant ! Où est mon enfant ?!"},
	{"Un père", "Aidez-moi ! Ma femme est restée dedans !"},
	{"Un enfant", "Maman ! Maman, réponds-moi !"},
	{0, "Le canon du char se tourne vers Patrick."},
	{"Soldat FARDC", "Roquette ! Feu !"},
	{"Sergent Makwala", "FARDC ! Toi, le civil ! Tu es encore vivant ?"},
	/* Mission 4 */
	{0, "Mission 4 : Le refus d'abandonner"},
	{0, "Couvre l'évacuation avec les FARDC"},
	{0, "Tiens jusqu'à l'arrivée des camions"},
	{"Sergent Makwala", "On ne peut plus tenir. Tout le monde se replie !"},
	{"Patrick", "Je ne partirai pas ! Regardez ces gens !"},
	{"Patrick", "Vous voulez que je les abandonne ici ?"},
	{"Sergent Makwala", "Patrick, si nous restons, personne ne sortira vivant !"},
	{"Patrick", "Alors partez ! Moi, je reste avec eux !"},
	{"Joel", "Sergent, il ne nous écoutera pas..."},
	{"Sergent Makwala", "Pardonne-moi, mon frère."},
	{0, "Un coup de crosse. Tout devient noir."},
	{"Sergent Makwala", "Prenez les enfants ! Les petits d'abord !"},
	{"Joel", "Merveille, Junior, Grâce... montez, vite !"},
	/* Mission 5 */
	{0, "Mission 5 : Le réveil"},
	{"Patrick", "Où suis-je ? Qu'est-ce qui s'est passé ?"},
	{"Joel", "Tu es avec nous. Nous avons dû quitter la position."},
	{"Patrick", "Les habitants ? Les enfants ?"},
	{"Joel", "Les enfants sont avec nous. Merveille dort contre toi."},
	{"Joel", "Repose-toi. Tu es blessé."},
	{"Patrick", "Et les autres ?"},
	{0, "Joel baisse les yeux. Il ne répond pas."},
	{"Kalume", "Motos ! Derrière nous ! M23 !"},
	{"Sergent Makwala", "Patrick, tu sais tirer. Prends ce fusil !"},
	/* Mission 6 */
	{0, "Mission 6 : La fuite sans fin"},
	{0, "Abats les motos du M23 qui poursuivent le convoi"},
	{0, "Le camion est touché : protège les enfants"},
	{0, "Fuis à pied vers la forêt"},
	{"Junior", "Patrick ! Ils sont trop nombreux !"},
	{"Chauffeur", "Le moteur ! Il est touché, on n'avance plus !"},
	{"Kalume", "Ma jambe... Je ne peux plus courir. Partez."},
	{"Patrick", "On te porte ! On reste ensemble !"},
	{"Kalume", "Maman m'attend à la maison."},
	{"Kalume", "Elle croit que je reviendrai sur mes deux jambes."},
	{"Kalume", "Faites-moi une promesse : ne laissez pas mon nom disparaître."},
	{"Kalume", "Je m'appelle Kalume ! Dites-le à ma mère !"},
	{"Sergent Makwala", "Kalume... Tout le monde, à la forêt !"},
	/* Mission 7 */
	{0, "Mission 7 : Les hommes qui restent"},
	{0, "Traverse la rivière avec les enfants"},
	{0, "Avance dans la forêt avec les soldats"},
	{0, "Atteins la colline de regroupement"},
	{"Bahati", "Passez la rivière ! Je les retiens sur la rive !"},
	{"Patrick", "Bahati, viens avec nous !"},
	{"Bahati", "Le Seigneur est mon berger... je ne manquerai de rien."},
	{"Bahati", "Dites au pasteur que, pour une fois, je suis resté jusqu'à la fin."},
	{"Bahati", "Allez ! Ne vous retournez pas !"},
	{0, "Sur la rive, la voix de Bahati chante encore. Puis plus rien."},
	{"Tshibangu", "Ils nous encerclent. Il faut les attirer ailleurs."},
	{"Tshibangu", "J'ai déjà vu trop de familles fuir."},
	{"Tshibangu", "Aujourd'hui, je veux au moins sauver celles qui sont derrière nous."},
	{"Patrick", "Tshibangu, non ! Pas toi aussi !"},
	{"Tshibangu", "Je prends la radio. Ils suivront le bruit. Courez !"},
	{0, "Au loin, la radio grésille. Les tirs s'éloignent de vous."},
	{"Mwamba", "Patrick. Regarde ces enfants derrière nous."},
	{"Mwamba", "Ils ne savent même pas pourquoi on leur fait vivre tout ça."},
	{"Mwamba", "Allez... partez ! Ne les laissez pas grandir en croyant"},
	{"Mwamba", "que personne ne s'est battu pour eux."},
	{"Mwamba", "Leur âge n'est pas celui de la guerre."},
	{"Mwamba", "C'est l'âge de vivre, de rire, d'apprendre et de rêver."},
	{"Mwamba", "Si je ne rentre pas, dites à ma femme que je l'aime."},
	{"Mwamba", "Dites à mes cinq enfants que leur père s'est battu pour la paix."},
	{"Patrick", "Non ! On part ensemble !"},
	{"Mwamba", "Cette fois, mon frère... laisse-moi leur offrir une chance de vivre."},
	/* Mission 8 */
	{0, "Mission 8 : La zone de regroupement"},
	{0, "Rejoins la zone de regroupement des FARDC"},
	{"Sergent Makwala", "On est arrivés. On est vivants."},
	{"Patrick", "Kalume... Bahati... Tshibangu... Mwamba..."},
	{"Joel", "Ils ne reviendront pas, Patrick."},
	{"Grâce", "Grand frère, ils sont partis où, les soldats ?"},
	{"Patrick", "Ils sont restés pour que tu puisses grandir."},
	{"Merveille", "Tu m'apprendras encore à lire ?"},
	{"Patrick", "Oui. Je te le promets."},
	{"Sergent Makwala", "L'armée a besoin d'hommes comme toi, Patrick. Pense-y."},
	{0, "Kalume, 19 ans. Bahati, 34 ans. Tshibangu, 46 ans. Mwamba, 38 ans."},
	{0, "Ils ne sont jamais revenus."},
	{0, "Leur âge n'est pas celui de la guerre."},
	{0, "C'est l'âge de vivre, de rire, d'apprendre et de rêver."},
	{0, "FIN DE LA PREMIÈRE PARTIE - KIVUNDA, 2012"},
};
#endif
