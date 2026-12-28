/* armes.c (inclus par main.c, avant visee.c) : 26/12, demande de dev.
   1. Changer d'arme est immédiat : plus de fiche de caractéristiques qui arrête le jeu (l'ancien armurerie.c). Haut ou droite = arme suivante, gauche = précédente.
   2. Dès que les FARDC sont là (fin de la mission 03), Patrick a neuf armes : deux fusils de précision, fusil à pompe, pistolet, pistolet-mitrailleur, bombe.
   Une arme = une ligne dans ARMES[] et une ligne dans visees[] (visee.c). L'AK garde exactement ses chiffres d'avant.
   munitions / reserve restent celles de l'AK (sauvegarde, en ligne, ramassage) ; balles[] / stock[] sont celles des autres armes. */
enum { A_AK, A_MACHETTE, A_GRENADE, A_SVD, A_VSS, A_POMPE, A_PM, A_PISTOLET, A_BOMBE,
       A_LASER, A_MITR,   /* 26/12, soir : bataille d'ouverture seulement : fusil à visée laser, et mitrailleuse à la porte de l'hélicoptère (cartouches sans fin) */
       NB_ARMES };
#define CHG_DUREE 0.18f   /* l'arme est déjà la nouvelle ; elle finit de monter à l'écran */
typedef struct {
	const char *nom;
	int court, num;            /* fichier de mains (0 = deux mains, 1 = une main) et numéro de l'arme dans ce fichier */
	int chargeur, stock;       /* 0 = pas une arme à feu */
	int auto_;                 /* tire tant qu'on appuie */
	float cadence, recharge;   /* secondes entre deux coups, durée du rechargement */
	int degats; float portee;
	float ch, dh, cv, dv;      /* chance de toucher = ch - distance / dh (hanche), cv - distance / dv (en visant) */
	float bruit;               /* rayon où les ennemis entendent (m) */
	int son; float vol;
	float recul;               /* 1 = AK */
	float bx, by, bz;          /* bouche du canon dans le repère des mains (éclair) */
	float ox, oy, oz;          /* place des mains à l'écran, sans viser */
} Arme;
static const Arme ARMES[NB_ARMES] = {
	{"AK-47",         0, 1, 30, 150, 1, 0.11f, 2.0f,  34,  70, 0.60f, 70, 0.88f, 95,  65, SON_RAFALE, 0.8f, 1.0f, -0.139f, -0.117f, 1.10f, -0.02f, -0.07f, -0.05f},
	{"MACHETTE",      1, 1,  0,   0, 0, 0.65f, 0,     70, 2.3f, 0, 1, 0, 1, 0, -1, 0, 0, 0, 0, 0, -0.13f, 0.13f, 0.32f},
	{"GRENADE",       1, 2,  0,   0, 0, 0.90f, 0,    160,  20, 0, 1, 0, 1, 0, -1, 0, 0, 0, 0, 0, -0.13f, 0.13f, 0.42f},
	{"DRAGUNOV",      0, 2, 10,  40, 0, 0.55f, 2.6f, 150, 130, 0.35f, 60, 1.00f, 900, 80, SON_TIR_SNIPER, 1.0f, 2.2f, -0.1445f, -0.135f, 1.20f, -0.02f, -0.07f, -0.05f},
	{"VSS SILENCIEUX", 0, 3, 10,  40, 0, 0.26f, 2.4f,  75, 100, 0.40f, 50, 0.98f, 500, 10, SON_TIR_SILENCE, 0.7f, 1.0f, -0.1445f, -0.150f, 0.78f, -0.02f, -0.07f, -0.05f},
	{"FUSIL À POMPE", 0, 4,  7,  35, 0, 0.80f, 2.8f, 170,  24, 0.98f, 90, 1.00f, 110, 60, SON_TIR_POMPE, 1.0f, 2.4f, -0.1445f, -0.108f, 1.00f, -0.02f, -0.05f, -0.05f},
	{"SCORPION",      1, 5, 20, 120, 1, 0.075f, 1.7f, 26,  38, 0.74f, 60, 0.92f, 70,  45, SON_TIR_PM, 0.8f, 0.7f, -0.153f, -0.303f, 0.45f, 0.0f, 0.20f, 0.22f},
	{"PISTOLET",      1, 3,  8,  48, 0, 0.17f, 1.4f,  45,  42, 0.72f, 60, 0.95f, 80,  45, SON_TIR_PISTOLET, 0.9f, 1.1f, -0.153f, -0.315f, 0.36f, 0.0f, 0.20f, 0.25f},
	[A_BOMBE] = {"BOMBE",         1, 4,  0,   0, 0, 0.60f, 0,    320,  11, 0, 1, 0, 1, 0, -1, 0, 0, 0, 0, 0, -0.10f, 0.13f, 0.36f},
	{"FUSIL LASER",   0, 5, 30, 210, 1, 0.10f, 1.9f,  42,  95, 0.92f, 170, 1.00f, 260, 65, SON_TIR_LASER, 0.55f, 0.7f, -0.139f, -0.117f, 1.10f, -0.02f, -0.07f, -0.05f},
	{"MITRAILLEUSE PKP", 0, 6, 30, 999, 1, 0.085f, 2.0f, 80, 170, 1.0f, 900, 1.0f, 900, 90, SON_TIR_MITR, 0.75f, 0.8f, -0.1445f, -0.106f, 1.06f, -0.02f, -0.07f, -0.05f},
};
#define NUM_DETONATEUR 6   /* une fois la bombe posée, la main tient le détonateur */
/* ordre à la croix : armes à feu, puis lame et explosifs */
static const signed char ORDRE[NB_ARMES] = {A_LASER, A_AK, A_SVD, A_VSS, A_POMPE, A_PM, A_PISTOLET, A_MACHETTE, A_GRENADE, A_BOMBE, A_MITR};
static int balles[NB_ARMES], stock[NB_ARMES], bombes;
static struct { int posee; float x, y, z, a, t; } charge;   /* la bombe au sol */
static int armes_fardc;                                     /* 1 : les FARDC ont armé Patrick */
static float armes_annonce;                                 /* message d'arrivée, attend la fin des cinématiques */
static int bras_neufs;                                      /* data/bras_armes_long.mkm et bras_armes_main.mkm sont là ; sinon : les trois armes d'avant */
/* 28/12 : Patrick se voit par-dessus l'épaule (heros.c) : les mains de la 1re personne ne servent plus qu'à bord d'un véhicule, à la porte de l'hélicoptère, ou si le joueur choisit cette vue.
   Le reste du temps elles quittent la mémoire (2,6 Mo : Kivunda en a besoin). bataille.c */
static int bras_la = 1;                                     /* en mémoire */
static int bras_utiles(int mission) { return !he_ok || vue_choix == 3 || mission == 5 || mission == 6 || mission == 11 || mission == 14 || mission == 19; }
static void bras_rendre(void), bras_prendre(void), patrick_bras(int soldat);

static int bras_soldat;                                     /* 27/12 : bras en treillis (data/bras_soldat_*.mkm) chargés à la place, avec la PKP : mission 19 */
static int armes_laser;                                     /* 1 : Patrick a le fusil laser. 27/12, dev : « enlève l'arme laser » : plus jamais mis à 1, le code reste */
static int est_feu(int a) { return ARMES[a].chargeur > 0; }
static int *arme_balles(int a) { return a == A_AK ? &munitions : &balles[a]; }
static int *arme_stock(int a) { return a == A_AK ? &reserve : &stock[a]; }
static void armes_remplir(void) {   /* début de mission, reprise, caisse de munitions */
	for (int a = 0; a < NB_ARMES; a++) if (a != A_AK && est_feu(a)) { balles[a] = ARMES[a].chargeur; stock[a] = ARMES[a].stock; }
	bombes = 3;
}
static void armes_fin(void) { armes_fardc = armes_laser = 0; armes_annonce = 0; bombes = 0; memset(&charge, 0, sizeof charge); memset(balles, 0, sizeof balles); memset(stock, 0, sizeof stock); }
static void armes_donner(int prevenir) {
	if (!bras_neufs) return;
	if (!armes_fardc) { armes_remplir(); if (grenades < 4) grenades = 4; }
	armes_fardc = 1; if (prevenir) armes_annonce = 6;
}
static int arme_possedee(int a) {
	if (k12_helico) return a == A_MITR;
	switch (a) {
	case A_MITR: return 0;
	case A_LASER: return armes_fardc && armes_laser;
	case A_AK: return !k12_sans_ak;
	case A_MACHETTE: return bras_m_ok;
	case A_GRENADE: return bras_g_ok && grenades > 0;
	case A_BOMBE: return armes_fardc && (bombes > 0 || charge.posee);
	default: return armes_fardc;
	}
}
static int armes_basses(void) {   /* une arme à feu à moins de la moitié, ou plus de bombe : la caisse sert */
	if (!armes_fardc) return 0; if (bombes <= 0) return 1;
	for (int a = 0; a < NB_ARMES; a++) if (a != A_AK && est_feu(a) && balles[a] + stock[a] < (ARMES[a].chargeur + ARMES[a].stock) / 2) return 1;
	return 0;
}
static int tir_degats = 34;   /* de l'arme qui vient de tirer (engins : kivunda2012.c) */
static float souffle_r, souffle_d;
