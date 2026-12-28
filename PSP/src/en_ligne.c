/* en_ligne.c (inclus dans main.c après les menus) : JOUER EN LIGNE, entre téléphones du même Wi-Fi.
   Promenade : 4 joueurs, sans tir. Duel : 1 contre 1, ou combat entre 2, 3 ou 4 équipes (A, B, C, D) de 10 joueurs au plus ; le créateur choisit le nombre d'équipes puis le terrain et mène l'équipe A, chaque arrivant choisit son équipe ; même arme ; la salle décide de la santé et du score. Le créateur choisit la ville.
   Défense (defense.c) : 2 à 4 joueurs tiennent les 5 quartiers de Goma contre les vagues du M23.
   Réseau : lan.c ; règles d'une salle : salle.c. La campagne est mise de côté puis rendue telle quelle, comme pour le quartier d'essai. */
static LanVue lv; static Perso *li_autres; static int li_sel, li_menu, li_menu_sel, li_attente, li_choix, li_choix_v;   /* li_choix : mode + 1 pendant le choix de la ville */ static char li_msg[2][100];

/* les villes du mode en ligne : celles de la campagne. Terrain de duel : un cercle ; à chaque manche, deux départs opposés qui ne se voient pas
   (calculés avec -DTEST_ARENE et outils/essais_salle/terrains.py : cases accessibles à pied et obstacles de chaque carte) */
typedef struct { const char *nom; int mission; float x, z, r, depart[5][2][2]; } VilleLigne;
#include "villes_en_ligne.h"
#include "grands_terrains.h"
#define NB_VILLES ((int)(sizeof li_villes / sizeof li_villes[0]))
static int li_ville, li_grand;   /* ville de la salle où l'on est ; li_grand : plus de deux équipes, terrain plus large et quatre départs */
#define ARENE_X (li_grand ? li_grands[li_ville].x : li_villes[li_ville].x)
#define ARENE_Z (li_grand ? li_grands[li_ville].z : li_villes[li_ville].z)
#define ARENE_R (li_grand ? li_grands[li_ville].r : li_villes[li_ville].r)
static void ville_choisir(int v) {   /* la case M_LIGNE prend la carte, les feux et la brume de la mission qui se passe là */
	li_ville = v >= 0 && v < NB_VILLES ? v : 0; const InfoMission *q = &info[li_villes[li_ville].mission], g = info[M_LIGNE];
	info[M_LIGNE] = *q; info[M_LIGNE].texte = g.texte; info[M_LIGNE].objectif = g.objectif; info[M_LIGNE].libere = g.libere; info[M_LIGNE].civils_max = 0; climat_ligne = li_villes[li_ville].mission; mission_ok[M_LIGNE] = mission_ok[climat_ligne];
}
static int li_manche, li_pv[SALLE_MAX]; static uint8_t li_tirs, li_tirs_vus[SALLE_MAX]; static float li_tir_t[SALLE_MAX];
#define DUEL (en_ligne && lv.d.mode == MODE_DUEL)
#define EQUIPES (DUEL && lv.d.par > 1)
#define EN_FACE(k) (lv.d.equipe[k] != lv.d.equipe[lv.moi])
#define SALON (EQUIPES && (lv.d.phase == D_ATTENTE || lv.d.equipe[lv.moi] >= NB_EQUIPES))   /* écran des équipes : avant la partie, ou pour celui qui arrive en cours de route */
static int li_salon_sel, li_rep_n; static float li_rep_t;   /* écran des équipes : carte choisie, réponses de la salle déjà montrées, temps d'affichage de la dernière */
static int li_suivi = -1; static float li_mort_t;   /* duel en équipe, à terre : l'ami que l'on regarde jouer, et depuis quand */

/* ---- nom du joueur, gardé dans ms0:/PSP/SAVEDATA/MAKILA00000/NOM.TXT */
#define F_NOM "ms0:/PSP/SAVEDATA/MAKILA00000/NOM.TXT"
#define NOM_MAX 12
static char mon_nom[NOM_MAX + 1]; static int nom_lu, li_clavier, cl_x, cl_y; static char cl_nom[NOM_MAX + 1];
static void nom_charger(void) {
	if (nom_lu) return; nom_lu = 1; FILE *f = fopen(F_NOM, "rb"); if (!f) return;
	char b[NOM_MAX + 1] = ""; int n = fread(b, 1, NOM_MAX, f), k = 0; fclose(f);
	for (int i = 0; i < n; i++) if (b[i] > 32 || (b[i] == 32 && k)) if (b[i] < 127) mon_nom[k++] = b[i];
	mon_nom[k] = 0;
}
static int nom_sauver(void) {
	sceIoMkdir("ms0:/PSP", 0777); sceIoMkdir("ms0:/PSP/SAVEDATA", 0777); sceIoMkdir("ms0:/PSP/SAVEDATA/MAKILA00000", 0777);
	FILE *f = fopen(F_NOM, "wb"); if (!f) return 0; int n = strlen(mon_nom), ok = (int)fwrite(mon_nom, 1, n, f) == n; return (fclose(f) == 0) && ok;
}
enum { CLAVIER_MOI = 1, CLAVIER_NOMMER };   /* mon nom ; celui de mon équipe */
static void clavier_ouvrir(int quoi, const char *nom) { li_clavier = quoi; cl_x = cl_y = 0; snprintf(cl_nom, sizeof cl_nom, "%s", nom); }
/* clavier : 4 rangées de 10 signes, puis ESPACE, EFFACER, VALIDER */
static void clavier_nom(u32 ap) {
	static const char *rang[4] = {"ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ0123", "456789-_.!"}; static const char *cmd[3] = {"ESPACE", "EFFACER", "VALIDER"};
	int n = strlen(cl_nom), valider = 0, effacer = 0; char signe = 0;
	if (ap & PSP_CTRL_UP) cl_y = (cl_y + 4) % 5;
	if (ap & PSP_CTRL_DOWN) cl_y = (cl_y + 1) % 5;
	if (cl_y < 4) { if (ap & PSP_CTRL_LEFT) cl_x = (cl_x + 9) % 10; if (ap & PSP_CTRL_RIGHT) cl_x = (cl_x + 1) % 10; }
	else { int c = cl_x < 4 ? 0 : cl_x < 7 ? 1 : 2; if (ap & PSP_CTRL_LEFT) c = (c + 2) % 3; if (ap & PSP_CTRL_RIGHT) c = (c + 1) % 3; if (ap & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT)) cl_x = c == 0 ? 1 : c == 1 ? 5 : 8; }
	int c = cl_x < 4 ? 0 : cl_x < 7 ? 1 : 2;
	if (ap & (PSP_CTRL_UP | PSP_CTRL_DOWN | PSP_CTRL_LEFT | PSP_CTRL_RIGHT)) son_jouer(SON_VIDE, 0.25f, 0);
	if (ap & PSP_CTRL_CROSS) { if (cl_y < 4) signe = rang[cl_y][cl_x]; else if (c == 0) signe = ' '; else if (c == 1) effacer = 1; else valider = 1; }
	if (ap & PSP_CTRL_SQUARE) effacer = 1;
	if (ap & PSP_CTRL_START) valider = 1;
	if (signe && n < NOM_MAX && !(signe == ' ' && !n)) { cl_nom[n] = signe; cl_nom[++n] = 0; }
	if (effacer && n) cl_nom[--n] = 0;
	hud_texte(240, 36, li_clavier == CLAVIER_MOI ? "Le nom que les autres joueurs verront" : "Le nom de votre équipe", 1, 0xffd0d0d0, 1);
	hud_rect(140, 53, 200, 31, 0xc0101010); hud_rect(140, 84, 200, 1, ORANGE);
	{ char b[NOM_MAX + 2]; sprintf(b, "%s%s", cl_nom, n < NOM_MAX && (int)(temps_scene * 2) % 2 ? "_" : ""); hud_texte(240 - hud_largeur(cl_nom, 2) / 2, 56, b, 2, 0xffffffff, 0); }
	for (int y = 0; y < 4; y++) for (int x = 0; x < 10; x++) {
		int ici = y == cl_y && x == cl_x, px = 106 + x * 27, py = 90 + y * 25; char b[2] = {rang[y][x], 0};
		hud_rect(px, py, 24, 22, ici ? 0xd04c54b0 : 0x90181818); hud_texte(px + 12, py + 4, b, 1, ici ? 0xffffffff : 0xffc8c8c8, 1); TOUCHER(px, py, 27, 25, (cl_x = x, cl_y = y))
	}
	for (int i = 0; i < 3; i++) { int ici = cl_y == 4 && c == i; hud_rect(106 + i * 90, 192, 87, 22, ici ? 0xd04c54b0 : 0x90181818); hud_texte(149 + i * 90, 196, cmd[i], 1, ici ? 0xffffffff : 0xffc8c8c8, 1); TOUCHER(106 + i * 90, 192, 87, 24, (cl_y = 4, cl_x = i == 0 ? 1 : i == 1 ? 5 : 8)) }
	hud_texte(240, 238, "Croix : choisir   Carré : effacer   START : valider   Rond : annuler", 1, 0xffb0b0b0, 1);
	if (ap & PSP_CTRL_CIRCLE) { li_clavier = 0; return; }
	if (valider) { while (n && cl_nom[n - 1] == ' ') cl_nom[--n] = 0; if (li_clavier != CLAVIER_MOI) { lan_equipe(EQ_NOMMER, 0, cl_nom); li_clavier = 0; return; } strcpy(mon_nom, cl_nom); lan_nommer(mon_nom); li_clavier = 0; if (!nom_sauver()) { snprintf(li_msg[0], 100, "Le nom n'a pas pu être enregistré."); snprintf(li_msg[1], 100, "Il sert quand même pour cette fois."); } }
}

static const char *li_fin(int f) {
	switch (f) {
	case FIN_PLEINE: return "La salle est pleine.";
	case FIN_VERSION: return "Vous n'avez pas la même version du jeu.";
	case FIN_SANS_REPONSE: return "La salle ne répond pas.";
	case FIN_FERMEE: return "La salle a été fermée par son créateur.";
	}
	return "La connexion avec la salle est perdue.";
}
static void li_message(const char *a, const char *b) { snprintf(li_msg[0], 100, "%s", a); snprintf(li_msg[1], 100, "%s", b ? b : ""); }
static uint32_t li_emp[NB_VILLES]; static int li_choix_ret; static int li_creer, li_mode, li_equipe, li_nb = 2, li_but = 5;   /* « Créer une salle » : 1 = le mode, 2 = le nombre d'équipes ; ligne choisie ; combat en équipe ?, nombre d'équipes, manches à gagner */
static uint32_t li_empreinte(int v) { if (!li_emp[v]) li_emp[v] = contenu_empreinte(info[li_villes[v].mission].mkw); return li_emp[v]; }   /* calculée une fois par passage dans le mode en ligne */
static int li_presente(int v) { return mission_ok[li_villes[v].mission]; }
static void ligne_telecharger(int v) {   /* ville absente de ce téléphone : on la télécharge, puis on revient ici */
	li_choix_ret = li_choix; li_choix = 0; li_attente = 0; lan_fermer(); images_villes_fermer(); mc_ouvrir_ville(info[li_villes[v].mission].mkw, -1, 0); scene = S_CONTENU; temps_scene = 0;
}
static void ligne_ouvrir(void) { memset(li_emp, 0, sizeof li_emp); li_sel = 0; li_attente = 0; li_choix = 0; li_creer = 0; li_msg[0][0] = 0; li_clavier = 0; nom_charger(); lan_nommer(mon_nom); lan_ouvrir(); { static int demande; if (!mon_nom[0] && !demande) { demande = 1; clavier_ouvrir(CLAVIER_MOI, mon_nom); } }   /* premier passage : on demande le nom */ scene = S_LIGNE; temps_scene = 0; }

static int duel_rang(int k) { int r = 0; for (int i = 0; i < k; i++) r += lv.j[i].la && lv.d.equipe[i] == lv.d.equipe[k]; return r; }   /* place de k dans son équipe */
/* départ de la place r d'une équipe autour du départ (x, z) : à côté ou derrière, sans mur entre les deux ; le même calcul sur tous les téléphones */
static void duel_depart(float *x, float *z, int r) {
	static const float E[][2] = {{2.2f, 0}, {-2.2f, 0}, {0, -2.4f}, {4.4f, 0}, {-4.4f, 0}, {2.2f, -2.4f}, {-2.2f, -2.4f}, {0, -4.8f}, {2.2f, 2.4f}, {-2.2f, 2.4f}, {6.6f, 0}, {-6.6f, 0},
		{4.4f, -2.4f}, {-4.4f, -2.4f}, {2.2f, -4.8f}, {-2.2f, -4.8f}, {4.4f, -4.8f}, {-4.4f, -4.8f}, {0, 2.4f}, {4.4f, 2.4f}, {-4.4f, 2.4f}, {0, -7.2f}, {2.2f, -7.2f}, {-2.2f, -7.2f},
		{1.1f, -1.2f}, {-1.1f, -1.2f}, {1.1f, 1.2f}, {-1.1f, 1.2f}, {3.3f, -1.2f}, {-3.3f, -1.2f}, {0, 4.8f}, {2.2f, 4.8f}, {-2.2f, 4.8f}};   /* 10 par équipe : assez de places même entre des murs */
	float a = angle_vers(ARENE_X - *x, ARENE_Z - *z), fx = sinf(a), fz = cosf(a), y = monde_sol(*x, *z);
	for (int i = 0; r > 0 && i < (int)(sizeof E / sizeof E[0]); i++) {
		float px = *x + fz * E[i][0] + fx * E[i][1], pz = *z - fx * E[i][0] + fz * E[i][1], qx = px, qz = pz, h = monde_sol(px, pz);
		if ((px - ARENE_X) * (px - ARENE_X) + (pz - ARENE_Z) * (pz - ARENE_Z) > (ARENE_R - 0.5f) * (ARENE_R - 0.5f) || fabsf(h - y) > 1.5f) continue;
		monde_pousser(&qx, &qz, 0.5f); if (fabsf(qx - px) + fabsf(qz - pz) > 0.05f || !monde_vue_libre(*x, y + 0.5f, *z, px, h + 0.5f, pz)) continue;
		if (--r == 0) { *x = px; *z = pz; }
	}
}
static void duel_placer(int manche) {   /* début de manche : départ, santé et munitions remis à neuf, tourné vers le milieu */
	int moi = lv.d.equipe[lv.moi], n = manche > 0 ? manche - 1 : 0, joue[NB_EQUIPES] = {0}, nq = 0, rang = 0; Perso *p = patrick;
	if (!EQUIPES) rang = moi; else for (int k = 0; k < SALLE_MAX; k++) if (manche > 0 && lv.d.equipe[k] < NB_EQUIPES && lv.d.pv[k] > 0) joue[lv.d.equipe[k]] = 1;   /* équipes de cette manche : le même calcul sur tous les téléphones */
	for (int e = 0; e < NB_EQUIPES; e++) { if (e < moi) rang += joue[e]; nq += joue[e]; }
	li_grand = nq > 2; const float *d = li_grand ? li_grands[li_ville].depart[n % 3][(rang + n) & 3] : li_villes[li_ville].depart[n % 5][(rang + n / 5) & 1]; float x = d[0], z = d[1];
	duel_depart(&x, &z, duel_rang(lv.moi)); li_suivi = -1; li_mort_t = 0;
	p->x = p->ox = x; p->z = p->oz = z; p->y = monde_sol(p->x, p->z); p->a = angle_vers(ARENE_X - p->x, ARENE_Z - p->z); p->vit = 0;
	p->m = &mod_patrick; p->etat = E_CALME; p->pv = 100; p->clip = p->clip_ant = cs_patrick.arme; p->t = 0; p->melange = 0; p->tir_cd = 0; p->rafale = 0; p->sang_t = 0;
	munitions = 30; reserve = 90; recharge_t = 0; grenades = 0; arme = arme_voulue = 0; chg_t = 0; accroupi = 0; course_t = 0; tangage = 0; dernier_coup = 0; flash_rouge = 0; message_t = 0; visee_couper(); visee_k = 0;
	cam_x = p->x; cam_z = p->z; cam_y = p->y + 1.6f; he_neuf();
}
static void ligne_tomber(void) {   /* notre personnage tombe ; vu de dos, il a la tenue que les autres lui voient */
	patrick->etat = E_MORT; if (he_ok) patrick->clip = patrick->clip_ant = cs_patrick.mort; else { patrick->k_tenue = lv.moi; patrick->m = fardc_modele(patrick); patrick->clip = patrick->clip_ant = cs_fardc.mort; } patrick->t = 0; patrick->melange = 0; recharge_t = 0;
	if (en_raf) { son_arreter(SON_RAFALE); en_raf = 0; raf_t = 0; }
}
static void ligne_relever(void) { Perso *p = patrick; p->m = &mod_patrick; p->etat = E_CALME; p->clip = p->clip_ant = cs_patrick.arme; p->t = 0; p->melange = 0; p->tir_cd = 0; p->rafale = 0; p->sang_t = 0; recharge_t = 0; accroupi = 0; course_t = 0; tangage = 0; arme = arme_voulue = 0; chg_t = 0; grenades = 0; visee_couper(); visee_k = 0; he_neuf(); }
static int defense_entrer(void); static void def_fermer(void);
static void ligne_quitter(void);
static void ligne_entrer(void) {   /* la carte se charge ; le fil réseau garde la place pendant ce temps */
	camp_avant = camp; camp.mission = M_LIGNE; camp.etat_mission = MISSION_EN_COURS; en_ligne = 1; li_menu = 0; k12_etape_depart = 0; ville_choisir(lv.d.mode == MODE_DEFENSE ? 0 : lv.ville);
	nouvelle_partie(); if (carte_chargee != M_LIGNE) { li_message("La carte de cette ville est illisible.", "Réparez-la dans TÉLÉCHARGER DU CONTENU."); ligne_quitter(); return; }   /* jamais une autre carte que celle de la salle */
	if (li_villes[li_ville].mission == 13) k12_lac = 1;   /* on ne marche pas dans le lac */
	li_clavier = 0; li_grand = 0; li_salon_sel = -1; li_rep_n = lv.rep_n; li_rep_t = 0; int k = lv.moi; float x0 = patrick->x, z0 = patrick->z;   /* les arrivants se placent devant le créateur, tournés vers lui */
	if (k > 0) { patrick->x = x0 + (k == 1 ? 0 : k == 2 ? 2.5f : -2.5f); patrick->z = z0 + 4.5f; patrick->a = PI; monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z); }
	li_manche = 0; li_tirs = 0; memset(li_tirs_vus, 0, sizeof li_tirs_vus); memset(li_tir_t, 0, sizeof li_tir_t); for (int i = 0; i < SALLE_MAX; i++) li_pv[i] = 100;
	if (lv.d.mode == MODE_DUEL) duel_placer(0);
	li_autres = &persos[nb_persos];
	for (int i = 0; i < SALLE_MAX; i++) {   /* une place par joueur ; hors de la carte tant qu'il n'est pas là */
		Perso *p = &persos[nb_persos++]; memset(p, 0, sizeof *p); p->type = T_FARDC; p->k_tenue = i; p->m = fardc_modele(p); p->x = 5000; p->pv = 100; p->k_invuln = lv.d.mode != MODE_DEFENSE; p->clip = p->clip_ant = cs_fardc.arme;
	}
	if (lv.d.mode == MODE_DEFENSE && !defense_entrer()) { li_message("La carte des chemins est illisible.", "Réinstallez le jeu."); ligne_quitter(); return; }
	scene = S_JEU; temps_scene = 0;
}
static void ligne_quitter(void) {   /* retour à la liste des salles */
	li_clavier = 0; lan_quitter(); def_fermer(); camp = camp_avant; en_ligne = 0; li_allege = 0; scene = S_LIGNE; temps_scene = 0; li_attente = 0; li_sel = 0;
}
static void ligne_fermer(void) { lan_fermer(); scene = S_TITRE; temps_scene = 0; menu_sous = 0; }

/* le créateur choisit la ville du duel ou de la promenade : la ville en grand, les sept vignettes en bas (maquette validée par dev le 25/12) */
static const char *li_villes_court[NB_VILLES] = {"GOMA", "KIVUNDA", "MABILA", "RUINES", "CAMPS", "PINGA", "LAC"};
static const char *li_villes_texte[NB_VILLES] = {"Immeubles abîmés, boutiques fermées", "Village de briques, longue rue de terre", "Maisons en feu autour de l'église", "Murs brûlés, peu d'abris", "Tentes et terrain très ouvert", "Cases de chaume sur la colline, forêt", "Bourg clair, une grande rue au milieu"};
static int vi_avant; static float vi_t, vi_k[NB_VILLES];   /* ville quittée, temps depuis le changement, part d'agrandissement de chaque vignette */
static void villes_ouvrir(void) { images_villes_ouvrir(NB_VILLES); vi_avant = li_choix_v; vi_t = 9; for (int i = 0; i < NB_VILLES; i++) vi_k[i] = i == li_choix_v; }
static void ligne_revenir(void) { int c = li_choix_ret; li_choix_ret = 0; ligne_ouvrir(); if (c) { li_creer = li_equipe ? 2 : 1; li_choix = c; villes_ouvrir(); } }   /* après le téléchargement d'une ville */
static void ecran_villes(u32 ap, float dt) {
	int d = ap & PSP_CTRL_RIGHT ? 1 : ap & PSP_CTRL_LEFT ? NB_VILLES - 1 : 0;
	if (d) { vi_avant = li_choix_v; vi_t = 0; li_choix_v = (li_choix_v + d) % NB_VILLES; son_jouer(SON_VIDE, 0.3f, 0); }
	else if (vi_t > 0.3f || !images_villes_prete(li_choix_v)) images_villes_avancer(li_choix_v);
	vi_t += dt; float f = vi_t < 0.25f ? vi_t / 0.25f : 1, z = vi_t < 0.6f ? 1 + 0.06f * (1 - vi_t / 0.6f) * (1 - vi_t / 0.6f) : 1;
	int la = li_presente(li_choix_v);
	hud_rect(0, 0, 480, 272, 0xff080605);
	if (f < 1) images_villes_grande(vi_avant, 1, 255);
	images_villes_grande(li_choix_v, z, (int)(255 * f));
	hud_degrade(0, 0, 480, 52, 0xb0000000, 0); hud_degrade(0, 116, 480, 84, 0, 0xb4060403); hud_degrade(0, 200, 480, 56, 0xb4060403, 0xff080605);
#ifdef PORTABLE
	hud_rect(0, 256, 480, 16, 0xff080605);   /* la photo descend plus bas que sur la PSP */
#endif
	hud_texte(14, 4, "CHOISIR LE TERRAIN", 2, 0xff8acadc, 0);
	{ char eq[32]; sprintf(eq, "%d ÉQUIPES", li_nb); const char *m = li_equipe ? eq : li_choix == MODE_DUEL + 1 ? "1 CONTRE 1" : "PROMENADE"; int l = hud_largeur(m, 1); images_villes_penche(480 - 14 - l - 18, 7, l + 18, 18, 4, 0xff4c54b0); hud_texte(480 - 14 - 9, 9, m, 1, 0xffffffff, 2); }
	hud_texte(14, 128, li_villes[li_choix_v].nom, 3, la ? 0xffffffff : 0xffa0a0a0, 0);
	{ char m[96]; if (la) strcpy(m, li_villes_texte[li_choix_v]); else { int k = contenu_ville(info[li_villes[li_choix_v].mission].mkw); char t[24]; if (k >= 0) { mc_taille(t, contenu_reste(k)); sprintf(m, "Pas encore sur votre carte mémoire : %s à télécharger", t); } else strcpy(m, "Pas encore sur votre carte mémoire"); }
	hud_texte(15, 172, m, 1, la ? 0xffd4e6f0 : 0xff4cc8e8, 0); }
	float s = 0, x = 12; for (int i = 0; i < NB_VILLES; i++) { float c = i == li_choix_v, p = dt * 12; vi_k[i] += (c - vi_k[i]) * (p > 1 ? 1 : p); s += 1 + 0.3f * vi_k[i]; }
	const float pente = 9, pas = (456 + (NB_VILLES - 1) * (pente - 2)) / s;   /* les bords penchés se suivent à 2 pixels */
	for (int i = 0; i < NB_VILLES; i++) {
		float l = pas * (1 + 0.3f * vi_k[i]), h = 44 + 11 * vi_k[i], y = 251 - h; int ici = i == li_choix_v, ok = li_presente(i);
#ifdef PORTABLE   /* toucher une ville la montre, la toucher encore la choisit */
		if (port_touche((int)x, (int)y, (int)l, (int)h)) { if (ici) port_appuyer(PSP_CTRL_CROSS); else { vi_avant = li_choix_v; vi_t = 0; li_choix_v = i; } }
#endif
		images_villes_penche(x, y, l, h, pente, ici ? 0xff4ab0e8 : 0xff53626d);
		images_villes_vignette(i, x + 2, y + 1.5f, l - 4, h - 3, pente - 0.5f, !ok ? 0xff404040 : ici ? 0xffffffff : 0xffb4b4b4);
		if (ici) images_villes_penche(x + 2, 251 - 16, l - 4 - pente + 3, 14.5f, 3, 0xe64c54b0);
		hud_texte((int)(x + (l - pente) / 2), 251 - 15, li_villes_court[i], 1, ici ? 0xffffffff : ok ? 0xffd0d8e0 : 0xff808080, 1);
		x += l - pente + 2;
	}
	hud_texte(240, 255, la ? "Gauche / Droite : choisir     Croix : créer la salle     Rond : retour" : "Gauche / Droite : choisir     Croix : télécharger cette ville     Rond : retour", 1, 0xffb0b0b0, 1);
	monde_tex_oublier(); perso_tex_oublier();
	if (!(ap & (PSP_CTRL_CROSS | PSP_CTRL_START))) return;
	if (!la) { ligne_telecharger(li_choix_v); return; }
	li_attente = 1; lan_creer(li_choix - 1, li_choix_v, li_empreinte(li_choix_v), li_equipe ? li_nb : 0, li_but); li_choix = li_creer = 0;
}
#define NB_CHOIX 2   /* créer une salle, mon nom ; les salles viennent après */
/* « Créer une salle » : le mode, puis la ville (demande de dev, 26/12). La promenade n'est plus proposée ; son code reste, avec MODE_PROMENADE */
enum { CR_DUEL, CR_EQUIPE, CR_DEFENSE, CR_MANCHES, NB_CR };
static void ecran_creer(u32 ap) {
	static const char *T[NB_CR] = {"1 CONTRE 1", "COMBAT EN ÉQUIPE", "DÉFENSE DE GOMA", "Manches à gagner"}, *D[NB_CR] = {"Un duel entre deux joueurs, dans la ville de votre choix.", "2, 3 ou 4 équipes, jusqu'à 10 joueurs dans chacune. Chacun choisit la sienne.", "2 à 4 joueurs ensemble contre le M23.", "Pour le 1 contre 1 et le combat en équipe. Gauche / Droite : changer."};
	if (ap & PSP_CTRL_UP) { li_mode = (li_mode + NB_CR - 1) % NB_CR; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { li_mode = (li_mode + 1) % NB_CR; son_jouer(SON_VIDE, 0.3f, 0); }
	int d = ap & PSP_CTRL_RIGHT ? 1 : ap & PSP_CTRL_LEFT ? 2 : 0; if (li_mode == CR_MANCHES && (ap & PSP_CTRL_CROSS)) d = 1;
	if (d && li_mode == CR_MANCHES) { li_but = 3 + (li_but - 3 + 2 * d) % 6; son_jouer(SON_VIDE, 0.3f, 0); }   /* 3, 5 ou 7 */
	hud_texte(90, 38, "Mode", 1, ORANGE, 0); hud_texte(90, 156, "Option", 1, ORANGE, 0);
	for (int i = 0; i < NB_CR; i++) {
		int y = i < CR_MANCHES ? 56 + i * 32 : 174, h = i < CR_MANCHES ? 28 : 22, ici = i == li_mode; char b[48] = ""; if (i == CR_DUEL) strcpy(b, "2 joueurs");
		if (i == CR_EQUIPE) strcpy(b, "2 à 4 équipes");
		if (i == CR_MANCHES) sprintf(b, "<  %d  >", li_but);
		if (i == CR_DEFENSE) strcpy(b, li_presente(0) ? "2 à 4 joueurs" : "à télécharger");
		TOUCHER(90, y, 300, h, li_mode = i)
		hud_rect(90, y, 300, h, ici ? 0xb04c54b0 : 0x90101010); if (ici) hud_rect(90, y, 3, h, 0xff4ab0e8);
		hud_texte(102, y + (i < CR_MANCHES ? -2 : 3), T[i], i < CR_MANCHES ? 2 : 1, ici ? 0xffffffff : 0xffc8c8c8, 0); hud_texte(380, y + (i < CR_MANCHES ? 6 : 3), b, 1, ici ? 0xffffffff : 0xffd0d0d0, 2);
	}
	hud_texte(240, 208, D[li_mode], 1, 0xffd4e6f0, 1);
	hud_texte(240, 238, li_mode == CR_MANCHES ? "Croix : changer   Rond : retour" : li_mode == CR_DEFENSE ? "Croix : créer la salle   Rond : retour" : li_mode == CR_EQUIPE ? "Croix : choisir le nombre d'équipes   Rond : retour" : "Croix : choisir le terrain   Rond : retour", 1, 0xffb0b0b0, 1);
	if (!(ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) || li_mode == CR_MANCHES) return;
	if (li_mode == CR_DEFENSE) { if (!li_presente(0)) { ligne_telecharger(0); return; } li_attente = 1; li_creer = 0; lan_creer(MODE_DEFENSE, 0, li_empreinte(0), 0, 0); return; }
	li_equipe = li_mode == CR_EQUIPE; if (li_equipe) { li_creer = 2; return; }
	li_choix = MODE_DUEL + 1; villes_ouvrir();
}
/* combat en équipe : combien d'équipes ? Elles existent dès l'ouverture de la salle (demande de dev, 28/12) */
static void ecran_nombre(u32 ap) {
	static const u32 C[NB_EQUIPES] = {0xff90d8b0, 0xff8090ff, 0xff40b8ff, 0xffffa8c8}; char b[96];
	if (ap & PSP_CTRL_LEFT) { li_nb = li_nb > 2 ? li_nb - 1 : NB_EQUIPES; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_RIGHT) { li_nb = li_nb < NB_EQUIPES ? li_nb + 1 : 2; son_jouer(SON_VIDE, 0.3f, 0); }
	hud_texte(240, 38, "Combien d'équipes ?", 2, 0xffffffff, 1);
	for (int n = 2; n <= NB_EQUIPES; n++) {
		int x = 40 + (n - 2) * 137, y = 72, ici = n == li_nb; TOUCHER(x, y, 126, 112, li_nb = n)
		hud_rect(x - 2, y - 2, 130, 116, ici ? 0xff4ab0e8 : 0x60505860); hud_rect(x, y, 126, 112, ici ? 0xf0302418 : 0xe0181410);
		sprintf(b, "%d", n); hud_texte(x + 63, y + 10, b, 3, ici ? 0xffffffff : 0xffa0a0a0, 1); hud_texte(x + 63, y + 52, "équipes", 1, ici ? 0xffffffff : 0xffa0a0a0, 1);
		for (int e = 0; e < n; e++) { int q = x + 63 - n * 13 + e * 26; hud_rect(q + 1, y + 76, 24, 22, 0xc0101010); hud_rect(q + 1, y + 76, 24, 2, C[e]); sprintf(b, "%c", 'A' + e); hud_texte(q + 13, y + 80, b, 1, ici ? C[e] : 0xffa0a0a0, 1); }
	}
	hud_texte(240, 196, "Jusqu'à 10 joueurs par équipe. Vous serez le chef de l'équipe A.", 1, 0xffd4e6f0, 1);
	hud_texte(240, 238, "Gauche / Droite : choisir   Croix : choisir le terrain   Rond : retour", 1, 0xffb0b0b0, 1);
	if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) { li_choix = MODE_DUEL + 1; villes_ouvrir(); }
}
static void ecran_ligne(u32 ap, float dt) {   /* choix d'une salle */
	if (!li_choix) images_villes_fermer();
	lan_lire(&lv); hud_debut(); fond_sombre(0xd8); hud_texte(240, 3, li_creer == 2 ? "COMBAT EN ÉQUIPE" : li_creer ? "CRÉER UNE SALLE" : "JOUER EN LIGNE", 2, ORANGE, 1);
	if (li_msg[0][0]) {
		message_boite(li_msg[0], li_msg[1]);
		if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) { li_msg[0][0] = 0; if (lv.etat != LAN_PRET) ligne_fermer(); }
		return;
	}
	if (lv.etat == LAN_ERREUR) { li_choix = li_creer = 0; const char *suite, *e = mc_erreur(lv.erreur, &suite); int reglage = lv.erreur == RES_WIFI_COUPE || lv.erreur == RES_PROFIL; li_message(e, reglage ? suite : "Vérifiez le Wi-Fi puis réessayez."); lan_fermer(); return; }
	u32 ap_brut = ap; if (li_clavier) ap = 0;   /* le clavier a ses propres boutons */
	if (ap & PSP_CTRL_CIRCLE) { if (li_choix) { li_choix = 0; return; } if (li_creer) { li_creer--; return; } if (li_attente) { lan_quitter(); li_attente = 0; } else { ligne_fermer(); return; } }
	if (lv.etat != LAN_PRET) { hud_texte(240, 128, "Connexion au Wi-Fi...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : retour", 1, 0xffb0b0b0, 1); return; }
	if (li_attente) {
		if (lv.phase == CL_DEDANS) { li_attente = 0; ligne_entrer(); return; }
		if (lv.phase == CL_FINI) { li_attente = 0; li_message(li_fin(lv.fin), lv.fin == FIN_VERSION ? "Installez la même version sur les deux téléphones." : 0); lan_quitter(); return; }
		hud_texte(240, 128, "Entrée dans la salle...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : annuler", 1, 0xffb0b0b0, 1); return;
	}
	if (li_clavier) { clavier_nom(ap_brut); return; }
	if (li_choix) { ecran_villes(ap, dt); return; }
	if (li_creer) { if (li_creer == 2) ecran_nombre(ap); else ecran_creer(ap); return; }
	int n = NB_CHOIX + lv.nl; if (li_sel >= n) li_sel = n - 1;
	#ifdef TEST_LIGNE   /* essai : ms0:/hote.txt présent = il crée la salle (ville : le nombre écrit dedans), sinon il entre dans la première qu'il voit */
	{ static int fait; FILE *f = fait ? 0 : fopen("ms0:/hote.txt", "r"); int v = 0, par = 1; if (f) { if (fscanf(f, "%d%d", &v, &par) < 1) v = 0; fclose(f); } if (!fait && (f || lv.nl) && temps_scene > 3) { fait = 1; if (f) { li_attente = 1; lan_creer(TEST_LIGNE == 2 ? MODE_DUEL : TEST_LIGNE == 3 ? MODE_DEFENSE : MODE_PROMENADE, v, li_empreinte(v), par, 0); return; } li_sel = NB_CHOIX; ap |= PSP_CTRL_CROSS; } }
	#endif
	if (ap & PSP_CTRL_UP) { li_sel = (li_sel + n - 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { li_sel = (li_sel + 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	for (int i = 0; i < n; i++) {
		int y = i < NB_CHOIX ? 38 + i * 23 : 112 + (i - NB_CHOIX) * 17; char b[96]; const Annonce *a = i >= NB_CHOIX ? &lv.l[i - NB_CHOIX] : 0;
		hud_rect(60, y - 2, 360, i < NB_CHOIX ? 20 : 16, i == li_sel ? 0xb04c54b0 : 0x90101010); TOUCHER(60, y - 2, 360, i < NB_CHOIX ? 22 : 17, li_sel = i)
		if (!a) strcpy(b, i ? "MON NOM" : "CRÉER UNE SALLE"); else if (a->mode == MODE_DUEL && a->max > 2) sprintf(b, "Combat à %d équipes, salle de %s", a->max / EQUIPE_MAX, a->nom); else sprintf(b, "%s de %s", a->mode == MODE_DUEL ? "1 contre 1, salle" : a->mode == MODE_DEFENSE ? "Défense" : "Promenade", a->nom);
		hud_texte(70, y, b, 1, i == li_sel ? 0xffffffff : 0xffc8c8c8, 0);
		if (!i) strcpy(b, "1 contre 1, combat en équipe, défense"); else if (i == 1) strcpy(b, lv.nom);
		else if (a->version != SALLE_VERSION) strcpy(b, "autre version"); else { int v = a->ville < NB_VILLES ? a->ville : 0, la = li_presente(v); sprintf(b, a->nb >= a->max ? "%s%s   pleine" : "%s%s   %d / %d", la ? li_villes[v].nom : li_villes_court[v], la ? "" : " à télécharger", a->nb, a->max); }
		hud_texte(410, y, b, 1, i == NB_CHOIX - 1 ? 0xff90d8b0 : 0xffd0d0d0, 2);
	}
	hud_texte(60, 92, "Salles ouvertes sur ce Wi-Fi :", 1, ORANGE, 0);
	if (!lv.nl) { char b[24] = "Recherche"; for (int i = (int)(temps_scene * 2) % 4; i > 0; i--) strcat(b, "."); hud_texte(70, 112, b, 1, 0xffb0b0b0, 0); }
	{ char b[80]; sprintf(b, "Adresse : %s", lv.ip[0] ? lv.ip : "inconnue"); hud_texte(240, 222, b, 1, 0xff909090, 1); }
	hud_texte(240, 238, li_sel >= NB_CHOIX ? "Croix : rejoindre   Rond : retour" : li_sel == NB_CHOIX - 1 ? "Croix : changer mon nom   Rond : retour" : "Croix : créer une salle   Rond : retour", 1, 0xffb0b0b0, 1);
	if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) {
		if (li_sel == NB_CHOIX - 1) { clavier_ouvrir(CLAVIER_MOI, mon_nom); return; }
		if (!li_sel) { li_creer = 1; li_mode = 0; return; }
		const Annonce *a = &lv.l[li_sel - NB_CHOIX]; int v = a->ville < NB_VILLES ? a->ville : 0;
		if (a->version == SALLE_VERSION) {
			if (!li_presente(v)) { ligne_telecharger(v); return; }
			if (a->carte && a->carte != li_empreinte(v)) { li_message("Vous n'avez pas la même version de cette ville.", "Mettez-la à jour sur les deux téléphones."); return; }
		}
		li_attente = 1; lan_entrer(a);
	}
}

/* ------------------------------------------------------------------ duel : tir */
static Perso *li_m23;   /* defense.c : les DEF_PLACES combattants du M23 */
/* suit une balle : renvoie le point d'arrivée et qui est touché (-1 : personne ; un joueur en duel, un M23 en défense), tete = 1 si c'est la tête */
static int ligne_balle(float ox, float oy, float oz, float a, float h, int chercher, float *ex, float *ey, float *ez, int *tete) {
	float cx = sinf(a) * cosf(h), cy = sinf(h), cz = cosf(a) * cosf(h), L = 70; int k = -1; *tete = 0;
	int def = lv.d.mode == MODE_DEFENSE; float large = def ? 0.36f : 0.30f;   /* défense : un peu de marge, les M23 bougent beaucoup et on joue au pouce */
	if (chercher) for (int i = 0; i < (def ? DEF_PLACES : SALLE_MAX); i++) {
		Perso *p = def ? &li_m23[i] : &li_autres[i]; if (p->etat == E_MORT || (def ? p->x > 4000 : i == lv.moi || !lv.j[i].visible || (DUEL && !EN_FACE(i)))) continue;   /* pas de tir ami */
		float qx = p->x - ox, qz = p->z - oz, pl = cx * cx + cz * cz, u = (qx * cx + qz * cz) / (pl > 0.01f ? pl : 0.01f); if (u < 0.3f || u > L) continue;
		float lat = fabsf(qx * cz - qz * cx) / sqrtf(pl > 0.01f ? pl : 0.01f), y = oy + cy * u - p->y, haut = 1.78f - 0.58f * p->acc;
		if (lat > large || y < 0.05f || y > haut) continue;
		int t = y > haut - 0.27f; if (t && lat > 0.16f) continue;
		if (!monde_vue_libre(ox, oy, oz, ox + cx * u, oy + cy * u, oz + cz * u)) continue;
		L = u; k = i; *tete = t;
	}
	if (k < 0) {   /* mur ou sol : recherche par moitiés */
		if (!monde_vue_libre(ox, oy, oz, ox + cx * L, oy + cy * L, oz + cz * L)) { float b = 0, c = L; for (int i = 0; i < 8; i++) { float m = (b + c) / 2; if (monde_vue_libre(ox, oy, oz, ox + cx * m, oy + cy * m, oz + cz * m)) b = m; else c = m; } L = b; }
		if (cy < 0) for (float u = 1; u < L; u += 1) if (oy + cy * u < monde_sol(ox + cx * u, oz + cz * u)) { L = u; break; }
	}
	*ex = ox + cx * L; *ey = oy + cy * L; *ez = oz + cz * L; return k;
}
static void ligne_tir(int visee) {   /* une balle de notre arme : elle part de l'œil, dans l'axe du viseur */
	float bx, by, bz, ex, ey, ez; int tete; bouche(patrick, &bx, &by, &bz); li_tirs++;
	float disp = visee ? 0.006f : 0.024f; if (patrick->vit > 0.5f) disp += visee ? 0.006f : 0.018f; if (accroupi) disp *= 0.7f;
	float a = patrick->a + (alea() - alea()) * disp, h = tangage + (alea() - alea()) * disp;
	const int he_tire = he_actif(); if (he_tire && !vue_fps) { float da = a - patrick->a, dh = h - tangage; he_angles_tir(&a, &h); a += da; h += dh; }   /* 28/12 : vu par-dessus l'épaule : de l'œil de Patrick vers le point sous le viseur */
	int k = ligne_balle(patrick->x + pench_x, patrick->y + oeil_h, patrick->z + pench_z, a, h, 1, &ex, &ey, &ez, &tete);
	if (he_tire) he_feu(ex, ey, ez, k < 0); else {
	if (visee_k > 0) { bx += cosf(patrick->a) * 0.16f * visee_k; bz -= sinf(patrick->a) * 0.16f * visee_k; by += 0.12f * visee_k; }
	ajouter_trace(bx, by, bz, ex, ey, ez, TRACE_PATRICK); impact(ex, ey, ez, 0); }
	if (k >= 0) { if (li_m23 && lv.d.mode == MODE_DEFENSE) { lan_touche(k, lv.m[k].gen, tete); impact(ex, ey, ez, 1); } else lan_touche(k, 0, tete); marque_touche = tete ? 0.3f : 0.15f; }
}
static void ligne_tir_autre(int k) {   /* balle d'un autre joueur : trait et son ; les dégâts viennent de la salle */
	Perso *p = &li_autres[k]; float bx, by, bz, ex, ey, ez; int t; if (!p->cache) { bouche(p, &bx, &by, &bz); if (!p->m->rang) by -= 0.5f * p->acc;   /* caché : seul le bruit arrive jusqu'à nous */
	ligne_balle(p->x, p->y + 1.62f - 0.6f * p->acc, p->z, p->a + (alea() - 0.5f) * 0.02f, lv.j[k].e.regard + (alea() - 0.5f) * 0.02f, 0, &ex, &ey, &ez, &t);
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); impact(ex, ey, ez, 0); }
	float dx = p->x - patrick->x, dz = p->z - patrick->z, d = sqrtf(dx * dx + dz * dz), vol = 1.0f - d / 110.0f;
	son_jouer(d < 25 ? SON_TIR : SON_TIR_LOIN, vol * (d < 25 ? 0.55f : 0.9f), -(dx * -cosf(patrick->a) + dz * sinf(patrick->a)) / (d + 0.1f));
}
#include "defense.c"
static void ligne_boutons(SceCtrlData *pad) {
	if (DEFENSE) { if (lv.f.phase != F_COMBAT) pad->Buttons &= ~PSP_CTRL_RTRIGGER; return; }   /* promenade : pas d'arme ; duel : armes bloquées hors du combat, immobile avant le départ */
	if (SALON) { pad->Buttons = 0; pad->Lx = pad->Ly = 128; return; }   /* on choisit son équipe */
	int fige = DUEL && (lv.d.phase == D_PREPARATION || lv.d.phase == D_FIN_MATCH);
	if (!DUEL || lv.d.phase != D_COMBAT) pad->Buttons &= ~(PSP_CTRL_RTRIGGER | PSP_CTRL_SELECT | (DUEL ? 0 : PSP_CTRL_LTRIGGER));
	if (fige) pad->Lx = pad->Ly = 128;
}
static void duel_maj(float dt) {
	const Duel *d = &lv.d; int moi = lv.moi;
	if (d->manche != li_manche && d->phase != D_ATTENTE) { li_manche = d->manche; duel_placer(d->manche); for (int i = 0; i < SALLE_MAX; i++) li_pv[i] = 100; }
	if (d->phase == D_ATTENTE && patrick->etat == E_MORT) duel_placer(0);
	if (d->pv[moi] < li_pv[moi]) { flash_rouge = 0.35f; son_jouer(SON_TOUCHE, 0.8f, 0); }
	for (int i = 0; i < SALLE_MAX; i++) li_pv[i] = d->pv[i];
	patrick->pv = d->pv[moi]; dernier_coup = 0; patrick->sang_t = 0;   /* la santé ne revient pas pendant une manche */
	if (d->pv[moi] <= 0 && patrick->etat != E_MORT) ligne_tomber();
	if (patrick->etat == E_MORT) patrick->t += dt * 0.8f;   /* la chute dure 2,4 s au lieu de 4,4 : la manche suivante arrive vite */
	float dx = patrick->x - ARENE_X, dz = patrick->z - ARENE_Z, l = sqrtf(dx * dx + dz * dz);
	if (l > ARENE_R) { patrick->x = ARENE_X + dx / l * ARENE_R; patrick->z = ARENE_Z + dz / l * ARENE_R; patrick->y = monde_sol(patrick->x, patrick->z); annoncer("Limite du terrain", 1); }
	/* petite aide, la même pour tous : en visant presque sur l'adversaire, le viseur ralentit vers lui (stick et boutons imprécis d'un téléphone) */
	if (patrick->etat == E_MORT) {   /* en équipes : après la chute, on regarde un ami encore debout */
		li_mort_t += dt; if (li_suivi >= 0 && (!lv.j[li_suivi].visible || li_autres[li_suivi].etat == E_MORT)) li_suivi = -1;
		if (li_suivi < 0 && li_mort_t > 2.6f) for (int i = 0; i < SALLE_MAX && li_suivi < 0; i++) if (i != moi && !EN_FACE(i) && lv.j[i].visible && li_autres[i].etat != E_MORT) li_suivi = i;
		if (EQUIPES && li_suivi < 0 && li_mort_t > 2.6f) for (int i = 0; i < SALLE_MAX && li_suivi < 0; i++) if (i != moi && lv.j[i].visible && li_autres[i].x < 4000 && li_autres[i].etat != E_MORT) li_suivi = i;   /* toute l'équipe est à terre : on regarde les autres finir */
	} else { li_mort_t = 0; li_suivi = -1; }
	Perso *q = 0; float mieux = 0.15f;   /* l'adversaire le plus près de l'axe du viseur */
	for (int i = 0; i < SALLE_MAX; i++) if (i != moi && EN_FACE(i) && lv.j[i].visible && li_autres[i].etat != E_MORT) { float da = fabsf(ecart_angle(patrick->a, angle_vers(li_autres[i].x - patrick->x, li_autres[i].z - patrick->z))); if (da < mieux) { mieux = da; q = &li_autres[i]; } }
	if (visee_on && d->phase == D_COMBAT && q && patrick->etat != E_MORT) {
		float qx = q->x - patrick->x, qz = q->z - patrick->z, e = sqrtf(qx * qx + qz * qz), da = ecart_angle(patrick->a, angle_vers(qx, qz)), dh = atan2f(q->y + 1.15f - 0.4f * q->acc - patrick->y - oeil_h, e) - tangage;
#ifndef PORTABLE
		if (he_actif()) { float c, t; he_angles((V3){q->x, q->y + 1.15f - 0.4f * q->acc, q->z}, &c, &t); da = ecart_angle(patrick->a, c); dh = t - tangage; }   /* sous le viseur de la caméra */
#endif
		if (fabsf(da) < 0.15f && fabsf(dh) < 0.25f && e < 50 && monde_vue_libre(patrick->x + pench_x, patrick->y + oeil_h, patrick->z + pench_z, q->x, q->y + 1.2f, q->z)) {
			float m = 0.55f * dt; patrick->a += da > m ? m : da < -m ? -m : da; tangage += dh > m ? m : dh < -m ? -m : dh;
		}
	}
}

/* une fois par image, avant les déplacements : donne notre position, place les autres. Renvoie 0 si la partie est finie. */
/* plus de 10 joueurs (dev, 28/12) : on garde la position de tout le monde, mais on ne dessine que ceux dont un point du corps est en vue de la caméra.
   C'est le même calcul que pour les balles : un joueur caché ne peut ni toucher ni être touché. Les points sont larges, pour qu'il apparaisse un peu avant de sortir d'un coin de mur.
   La distance n'y fait rien : à travers une lunette, un joueur lointain mais en vue est toujours dessiné. */
static void ligne_caches(float dt) {
	static int tour; int n = 0, rayons = 28; for (int k = 0; k < SALLE_MAX; k++) n += lv.j[k].la;
	li_allege = n <= 10 ? 0 : n >= SALLE_MAX ? 1 : (n - 10) / (float)(SALLE_MAX - 10);
	for (int k = 0; k < SALLE_MAX; k++) { li_autres[k].t_vu += dt; if (n <= 10) li_autres[k].cache = 0; else if (SALON) li_autres[k].cache = 1; }
	if (n <= 10 || SALON) return;
	const float dx = vu_dx, dz = vu_dz;
	for (int i = 0; i < SALLE_MAX && rayons > 0; i++) {
		tour = (tour + 1) % SALLE_MAX; Perso *p = &li_autres[tour]; if (p->x > 4000) continue;
		float qx = p->x - vu_x, qz = p->z - vu_z, l = sqrtf(qx * qx + qz * qz); if (l < 6) { p->cache = 0; p->t_vu = 0; continue; }
		if (qx * dx + qz * dz < -0.3f * l) { p->cache = 0; continue; }   /* derrière nous : déjà écarté par l'affichage, et prêt si l'on se retourne */
		static const float P[5][2] = {{0, 1.6f}, {1.1f, 1.1f}, {-1.1f, 1.1f}, {0, 0.5f}, {0, 2.0f}}; const float cx = -qz / l, cz = qx / l; int vu = 0;
		for (int q = 0; q < 5 && !vu; q++, rayons--) { if (p->etat == E_MORT && q == 4) break; vu = monde_vue_libre(vu_x, vu_y, vu_z, p->x + cx * P[q][0], p->y + P[q][1], p->z + cz * P[q][0]); }
		if (vu) { p->cache = 0; p->t_vu = 0; } else if (p->t_vu > 0.4f) p->cache = 1;
	}
}
static int ligne_maj(float dt) {
	Etat e = {patrick->x, patrick->z, he_cap_corps(), tangage, patrick->vit, patrick->vit > 4.5f ? ANIM_COURSE : patrick->vit > 0.3f ? ANIM_MARCHE : ANIM_ARRET, accroupi, recharge_t > 0, 1, li_tirs};
	lan_position(&e); lan_lire(&lv);
	#ifdef TEST_LIGNE
	if (lv.phase != CL_DEDANS) { FILE *f = fopen("ms0:/ligne.txt", "a"); if (f) { fprintf(f, "FIN phase=%d fin=%d hote=%d t=%.1f\n", lv.phase, lv.fin, lv.hote, temps_scene); fclose(f); } }
	#endif
	if (lv.phase != CL_DEDANS) { li_message(li_fin(lv.fin), "La campagne n'a pas changé."); ligne_quitter(); return 0; }
	if (DUEL) duel_maj(dt); else if (DEFENSE) defense_maj(dt);
	for (int k = 0; k < SALLE_MAX; k++) {
		Perso *p = &li_autres[k]; if (!lv.j[k].visible || (EQUIPES && lv.d.phase != D_ATTENTE && lv.d.equipe[k] >= NB_EQUIPES)) { p->x = 5000; continue; }   /* celui qui choisit encore son équipe n'est pas sur le terrain */
		int mort = DEFENSE ? lv.f.etat[k] != J_DEBOUT : DUEL && lv.d.pv[k] <= 0 && lv.d.phase != D_ATTENTE;
		const Etat *q = &lv.j[k].e; float px = p->x, pz = p->z; int neuf = px > 4000;
		p->x = p->ox = q->x; p->z = p->oz = q->z; p->a = q->a; p->vit = q->vit; float h = monde_sol(p->x, p->z);
		if (neuf) { p->y = h; p->acc = q->accroupi; } else { float r = dt * 12 > 1 ? 1 : dt * 12; p->y += (h - p->y) * r; p->acc += ((q->accroupi ? 1.0f : 0.0f) - p->acc) * (dt * 8 > 1 ? 1 : dt * 8); }
		if (mort) { if (p->etat != E_MORT) { p->etat = E_MORT; jouer(p, cs_fardc.mort); p->melange = 0.3f; } p->sang_t = 0; p->t += dt * 1.8f; if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; } li_tirs_vus[k] = q->tirs; continue; }
		if (p->etat == E_MORT) { p->etat = E_CALME; p->melange = 0; p->clip = p->clip_ant = cs_fardc.arme; p->t = 0; }
		if (neuf) li_tirs_vus[k] = q->tirs;
		if (li_tir_t[k] > -1) li_tir_t[k] -= dt;
		{ uint8_t n = q->tirs - li_tirs_vus[k]; if (n > 8) { li_tirs_vus[k] = q->tirs; n = 0; } if (n && li_tir_t[k] <= 0) { li_tirs_vus[k]++; li_tir_t[k] = n > 2 ? 0.05f : 0.1f; ligne_tir_autre(k); } }
		int tire = li_tir_t[k] > -0.3f && (DUEL || DEFENSE);
		jouer(p, q->recharge && q->anim == ANIM_ARRET && cs_fardc.recharge >= 0 ? cs_fardc.recharge : tire && q->anim == ANIM_ARRET && cs_fardc.tir >= 0 ? cs_fardc.tir : q->anim == ANIM_COURSE ? cs_fardc.course : q->anim == ANIM_MARCHE ? cs_fardc.marche : cs_fardc.arme);
		float v = q->anim == ANIM_COURSE ? q->vit / 5.0f : q->anim == ANIM_MARCHE ? q->vit / 1.6f : 1.0f;
		if (!neuf && q->anim == ANIM_MARCHE && (p->x - px) * sinf(p->a) + (p->z - pz) * cosf(p->a) < -0.002f) v = -v * 0.8f;   /* il recule */
		p->t += dt * v; if (p->t < 0) p->t += clip_duree(p->m, p->clip);
		if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
	}
	ligne_caches(dt); return 1;
}
static int ligne_camera(float dt) {   /* à terre en équipe : derrière l'ami suivi ; 0 s'il n'y a personne à suivre */
	static int avant = -1; if (!DUEL || li_suivi < 0) { avant = -1; return 0; }
	Perso *q = &li_autres[li_suivi]; float fx = sinf(q->a), fz = cosf(q->a), px = q->x - fz * 0.35f, pz = q->z + fx * 0.35f, vx = px - fx * 3.6f, vz = pz - fz * 3.6f, vy = q->y + 2.2f;
	if (!monde_vue_libre(px, q->y + 1.6f, pz, vx, vy, vz)) { vx = px - fx * 1.2f; vz = pz - fz * 1.2f; }
	float sv = monde_sol(vx, vz) + 0.6f, k = dt * 8; if (vy < sv) vy = sv; if (k > 1 || avant != li_suivi) k = 1;
	avant = li_suivi; cam_x += (vx - cam_x) * k; cam_y += (vy - cam_y) * k; cam_z += (vz - cam_z) * k; dessiner_3d(cam_x, cam_y, cam_z, px + fx * 6, q->y + 1.4f, pz + fz * 6); return 1;
}
#ifdef TEST_LIGNE   /* essai du duel (TEST_LIGNE=2) : le pilote cherche l'adversaire, vise à peu près et tire par rafales */
static void duel_pilote(SceCtrlData *pad, float dt) {
	static float bloque, detour, sens, t, vx, vz; static int ph = -1, pv0; t += dt; const Duel *d = &lv.d; Perso *q = 0; float dm = 1e9f; int somme = 0;
	for (int i = 0; i < SALLE_MAX; i++) { somme = somme * 3 + d->pv[i] + 500 * d->equipe[i]; if (i == lv.moi || !EN_FACE(i) || !lv.j[i].visible || li_autres[i].etat == E_MORT || li_autres[i].x > 4000) continue; float e = hypotf(li_autres[i].x - patrick->x, li_autres[i].z - patrick->z); if (e < dm) { dm = e; q = &li_autres[i]; } }
	if (d->phase != ph || somme != pv0) {
		ph = d->phase; pv0 = somme; FILE *f = fopen("ms0:/ligne.txt", "a");
		if (f) { fprintf(f, "%6.1f s moi=%d eq=%d phase=%d manche=%d score %d-%d-%d-%d reste=%.1f balles=%d ips=%.0f ping=%.0f pertes=%d (%.1f %.1f) suivi=%d |", t, lv.moi, d->equipe[lv.moi], ph, d->manche, d->score[0], d->score[1], d->score[2], d->score[3], lv.reste, munitions, ips_lisse, lv.ping, lv.pertes, patrick->x, patrick->z, li_suivi); for (int i = 0; i < SALLE_MAX; i++) if (lv.j[i].la) fprintf(f, " %d:e%d pv%d k%d", i, d->equipe[i], d->pv[i], d->elim[i]); fprintf(f, "\n"); fclose(f); }
	}
	if (!q) return;
	if (ph != D_COMBAT || patrick->etat == E_MORT) return;
	float dx = q->x - patrick->x, dz = q->z - patrick->z, l = sqrtf(dx * dx + dz * dz), but = angle_vers(dx, dz);
	int vue = monde_vue_libre(patrick->x, patrick->y + oeil_h, patrick->z, q->x, q->y + 1.2f, q->z);
	if (vue) { pad->Buttons |= PSP_CTRL_LTRIGGER; tourner_vers(patrick, but + 0.03f * sinf(t * 3 + lv.moi), 2.5f, dt); tangage += (atan2f(q->y + 1.1f - patrick->y - oeil_h, l) - tangage) * 0.2f; if (fabsf(ecart_angle(patrick->a, but)) < 0.1f && fmodf(t, 1.0f) < 0.6f) pad->Buttons |= PSP_CTRL_RTRIGGER; pad->Lx = sinf(t * 1.3f + lv.moi * 2) > 0 ? 200 : 56; return; }
	float av = sqrtf((patrick->x - vx) * (patrick->x - vx) + (patrick->z - vz) * (patrick->z - vz)); vx = patrick->x; vz = patrick->z;
	if (av < 1.0f * dt) bloque += dt; else bloque = 0;
	if (bloque > 0.4f) { bloque = 0; detour = 1.6f; sens = alea() < 0.5f ? 1.3f : -1.3f; } if (detour > 0) { detour -= dt; but += sens; }
	tourner_vers(patrick, but, 4, dt); pad->Ly = 0;
}
/* essai : un pilote marche à la place du joueur (celui de la salle attend 25 s) ; mesures dans ms0:/ligne.txt */
static void ligne_pilote(SceCtrlData *pad, float dt) {
	if (DUEL) { duel_pilote(pad, dt); return; }
	if (DEFENSE) { defense_pilote(pad, dt); return; }
	FILE *f; static float t, saut[SALLE_MAX], ax[SALLE_MAX], az[SALLE_MAX]; static int im, s_ant; static float dt_max;
	if (temps_scene < dt * 1.5f) t = 0;
	t += dt; im++; if (dt > dt_max) dt_max = dt;
	float c = fmodf(t, 16); int bouge = t > (lv.hote ? 25 : 5);
	if (bouge && c < 13) { pad->Ly = c < 6 ? 70 : 0; patrick->a += dt * (c < 6 ? 0.45f : 0.8f); }   /* marche, course, puis arrêt */
	if (bouge) accroupi = c > 14;
	for (int k = 0; k < SALLE_MAX; k++) {   /* accélération d'une image à l'autre des autres joueurs : un à-coup se voit ici */
		Perso *p = &li_autres[k]; if (!lv.j[k].visible) { ax[k] = az[k] = 0; continue; }
		static float px[SALLE_MAX], pz[SALLE_MAX]; float vx = (p->x - px[k]) / dt, vz = (p->z - pz[k]) / dt, d = sqrtf((vx - ax[k]) * (vx - ax[k]) + (vz - az[k]) * (vz - az[k])) * dt;
		px[k] = p->x; pz[k] = p->z; if (ax[k] != 0 || az[k] != 0) if (d > saut[k] && d < 100) saut[k] = d;
		ax[k] = vx; az[k] = vz;
	}
	if ((int)t != s_ant) {
		s_ant = (int)t; f = fopen("ms0:/ligne.txt", "a");
		if (f) {
			fprintf(f, "%3d s moi=%d phase=%d nb=%d images=%d pire_image=%.0fms ping=%.0f pertes=%d moi(%.1f %.1f)", s_ant, lv.moi, lv.phase, lv.nb, im, dt_max * 1000, lv.ping, lv.pertes, patrick->x, patrick->z);
			for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].visible) { fprintf(f, " | j%d(%.1f %.1f) saut=%.2fm", k, li_autres[k].x, li_autres[k].z, saut[k]); saut[k] = 0; }
			fprintf(f, "\n"); fclose(f);
		}
		im = 0; dt_max = 0;
	}
}
#endif
static void nom_court(char *c, int k, int large) { strcpy(c, lv.j[k].nom); while (c[0] && hud_largeur(c, 1) > large) c[strlen(c) - 1] = 0; }
/* ---- équipes : noms, couleurs (la mienne toujours verte), écran de la salle */
static void equipe_nom(char *b, int e, int large) {   /* b : 32 octets */
	if (e < 0 || e >= NB_EQUIPES) { strcpy(b, "..."); return; }
	if (lv.d.eq[e].nom[0]) strcpy(b, lv.d.eq[e].nom); else sprintf(b, "ÉQUIPE %c", 'A' + e);
	while (hud_largeur(b, 1) > large && strlen(b) > 1 && lv.d.eq[e].nom[0]) b[strlen(b) - 1] = 0;
}
static u32 equipe_couleur(int e) {
	static const u32 c[NB_EQUIPES - 1] = {0xff8090ff, 0xff40b8ff, 0xffffa8c8}; int moi = lv.d.equipe[lv.moi], r = 0;
	if (e == moi) return 0xff90d8b0;
	if (e >= NB_EQUIPES) return 0xffc0c0c0;
	for (int i = 0; i < e; i++) r += i != moi; return c[r % (NB_EQUIPES - 1)];
}
static int equipe_joueurs(int e, int debout) { int n = 0; for (int k = 0; k < SALLE_MAX; k++) n += lv.j[k].la && lv.d.equipe[k] == e && (!debout || lv.d.pv[k] > 0); return n; }
static void salon(u32 ap) {   /* dans la salle : les équipes sont déjà là, côte à côte ; chacun choisit la sienne, le premier entré en est le chef */
	static const char *R[] = {"", "", "Cette équipe est pleine.", "Cette équipe n'existe pas.", "Seul le chef peut changer le nom.", "La partie a commencé : vous restez dans votre équipe."};
	const Duel *d = &lv.d; int moi = d->equipe[lv.moi], attente = d->phase == D_ATTENTE, n = 0; char b[128], c[40];
	while (n < NB_EQUIPES && d->eq[n].la) n++;
	if (!n) return;
	if (li_salon_sel < 0 || li_salon_sel >= n) { li_salon_sel = moi < n ? moi : 0; for (int e = n - 1; e >= 0 && moi >= n; e--) if (d->eq[e].chef >= SALLE_MAX) li_salon_sel = e; }   /* l'arrivant est d'abord devant une équipe sans chef */
	if (lv.rep_n != li_rep_n) { li_rep_n = lv.rep_n; li_rep_t = temps_scene; if (lv.rep == REP_FAIT && moi < n) li_salon_sel = moi; }
	hud_rect(0, 0, 480, 272, 0xc80c0a08);
#ifdef TEST_LIGNE   /* essai : ms0:/equipe.txt = numéro de l'équipe à rejoindre */
	{ static float fait; FILE *f = moi >= NB_EQUIPES && !lv.demande && temps_scene > 2 && fabsf(temps_scene - fait) > 1 ? fopen("ms0:/equipe.txt", "r") : 0; int q; if (f) { fait = temps_scene; if (fscanf(f, "%d", &q) == 1 && q >= 0 && q < n) lan_equipe(EQ_REJOINDRE, q, 0); fclose(f); } }
#endif
	if (li_clavier) { hud_texte(240, 3, "VOTRE ÉQUIPE", 2, ORANGE, 1); clavier_nom(ap); return; }
	if (li_menu) ap = 0; else if (ap & (PSP_CTRL_START | PSP_CTRL_CIRCLE)) { li_menu = 1; li_menu_sel = 0; ap = 0; }
	if (ap & PSP_CTRL_LEFT) { li_salon_sel = (li_salon_sel + n - 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_RIGHT) { li_salon_sel = (li_salon_sel + 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	if (attente && lv.reste > 0) sprintf(b, "DÉBUT DANS %d", (int)lv.reste + 1); else sprintf(b, "SALLE DE %s", lv.j[0].nom);
	hud_texte(14, 4, b, 2, ORANGE, 0); sprintf(b, "%s   %d / %d joueurs", li_villes_court[li_ville], lv.nb, d->par * n); hud_texte(466, 10, b, 1, 0xffd0d0d0, 2);
	hud_texte(14, 31, moi >= n ? "Combat en équipe : dans quelle équipe voulez-vous aller ?" : lv.hote ? "Vous êtes dans l'équipe A. Les autres joueurs choisissent la leur en arrivant." : "Vous pouvez encore changer d'équipe.", 1, 0xffd4e6f0, 0);
	const int w = n == 2 ? 226 : n == 3 ? 149 : 111, h = 20 + EQUIPE_MAX * 13 + 2, y = 49; int x = 240 - (n * (w + 6) - 6) / 2;
	for (int e = 0; e < n; e++, x += w + 6) {
		int ici = e == li_salon_sel, l = y + 19, nb = equipe_joueurs(e, 0), chef = d->eq[e].chef; TOUCHER(x, y, w, h, li_salon_sel = e)
		hud_rect(x - 2, y - 2, w + 4, h + 4, ici ? 0xff4ab0e8 : 0x60505860); hud_rect(x, y, w, h, ici ? 0xf0302418 : 0xe0181410); hud_rect(x, y, w, 3, equipe_couleur(e));
		sprintf(b, "%d / %d", nb, d->par); hud_texte(x + w - 5, y + 5, b, 1, nb >= d->par ? 0xff6080ff : 0xffa0a0a0, 2);
		if (d->eq[e].nom[0]) { sprintf(c, "%c. ", 'A' + e); int l0 = strlen(c); equipe_nom(c + l0, e, w - 16 - hud_largeur(b, 1) - hud_largeur(c, 1)); } else equipe_nom(c, e, w);
		hud_texte(x + 5, y + 5, c, 1, equipe_couleur(e), 0);
		if (!nb) { hud_texte(x + w / 2, y + 62, "Pas encore de chef", 1, ici ? 0xffffffff : 0xff909090, 1); if (ici) hud_texte(x + w / 2, y + 76, "Soyez le chef !", 1, 0xff4ab0e8, 1); continue; }
		for (int q = -1; q < SALLE_MAX; q++) {   /* le chef d'abord, puis ses partenaires */
			int k = q < 0 ? chef : q; if (k >= SALLE_MAX || (q >= 0 && q == chef) || !lv.j[k].la || d->equipe[k] != e) continue;
			const char *role = q < 0 ? "chef" : n < 4 ? "partenaire" : ""; hud_rect(x + 3, l, w - 6, 12, k == lv.moi ? 0x6070c890 : 0x40808080); nom_court(c, k, w - 14 - hud_largeur(role, 1));
			hud_texte(x + 6, l - 2, c, 1, k == lv.moi || lv.j[k].visible ? 0xffffffff : 0xffa0a0a0, 0); hud_texte(x + w - 6, l - 2, role, 1, q < 0 ? 0xff4ab0e8 : 0xff909090, 2); l += 13;
		}
	}
	int e = li_salon_sel, chef = moi < n && d->eq[moi].chef == lv.moi, pretes = 0, sans = 0, ne = equipe_joueurs(e, 0); for (int i = 0; i < n; i++) pretes += equipe_joueurs(i, 0) > 0;
	for (int k = 0; k < SALLE_MAX; k++) sans += k != lv.moi && lv.j[k].la && d->equipe[k] >= NB_EQUIPES;
	if (sans) sprintf(b, sans > 1 ? "%d joueurs choisissent leur équipe..." : "%d joueur choisit son équipe...", sans); else b[0] = 0;
	if (li_rep_t > 0 && temps_scene - li_rep_t < 3 && lv.rep > REP_FAIT && lv.rep <= REP_PARTIE) { hud_texte(240, 212, R[lv.rep], 1, 0xff6080ff, 1); b[0] = 0; }
	else if (lv.demande) { hud_texte(240, 212, "...", 1, 0xffffffff, 1); b[0] = 0; }
	else if (moi >= n) {   /* il choisit : ce qu'il sera dans l'équipe montrée */
		if (ne >= d->par) sprintf(b, "Cette équipe est pleine."); else if (!ne) sprintf(b, "Équipe %c : personne encore, vous serez le chef.", 'A' + e); else { nom_court(c, d->eq[e].chef < SALLE_MAX ? d->eq[e].chef : 0, 120); sprintf(b, "Équipe %c : le chef est %s, vous serez son partenaire.", 'A' + e, c); }
		hud_texte(240, 212, b, 1, 0xffffffff, 1); strcpy(b, attente ? "" : "La partie est en cours : vous jouerez à la prochaine manche.");
	} else if (attente && lv.nb < 2) { int p = (int)(temps_scene * 2) % 4; hud_texte(170, 209, "En attente des autres joueurs", 1, 0xffffffff, 0); hud_texte(172 + hud_largeur("En attente des autres joueurs", 1), 209, "..." + 3 - p, 1, 0xffffffff, 0); strcpy(b, "Sur le même Wi-Fi, ils ouvrent JOUER EN LIGNE et choisissent votre salle."); }
	else if (attente && pretes < 2) hud_texte(240, 209, "En attente d'une deuxième équipe pour commencer.", 1, 0xffd0d0d0, 1);
	else if (attente && lv.hote) {
		hud_rect(120, 205, 240, 18, 0xe04c54b0); hud_texte(240, 207, "SELECT : COMMENCER LA PARTIE", 1, 0xffffffff, 1);
#ifdef PORTABLE
		zone_touche(120, 202, 240, 24, PSP_CTRL_SELECT);
#endif
	} else if (attente) { nom_court(c, 0, 120); sprintf(b + 64, "%s va lancer la partie.", c); hud_texte(240, 209, b + 64, 1, 0xffd0d0d0, 1); }
	if (b[0]) hud_texte(240, 224, b, 1, 0xffb0b0b0, 1);
	sprintf(b, "Gauche / Droite : choisir     %sSTART : quitter", e != moi ? ne ? "Croix : rejoindre     " : "Croix : devenir chef     " : chef ? "Croix : changer le nom     " : ""); hud_texte(240, 242, b, 1, 0xffb0b0b0, 1);
#ifdef PORTABLE
	zone_touche(300, 238, 180, 30, PSP_CTRL_START);
#endif
	if (lv.demande) return;
	if ((ap & PSP_CTRL_SELECT) && attente && lv.hote && pretes > 1) { lan_lancer(); son_jouer(SON_VIDE, 0.3f, 0); }
	if (!(ap & PSP_CTRL_CROSS)) return;
	if (e != moi) lan_equipe(EQ_REJOINDRE, e, 0);
	else if (chef) clavier_ouvrir(CLAVIER_NOMMER, d->eq[moi].nom);
}
static void equipes_scores(void) {   /* en haut : chaque équipe, ses manches gagnées, un trait par joueur encore debout ; la mienne d'abord */
	const Duel *d = &lv.d; int moi = d->equipe[lv.moi], n = 0, o[NB_EQUIPES]; char b[32]; o[n++] = moi; for (int e = 0; e < NB_EQUIPES; e++) if (e != moi && d->eq[e].la && (d->score[e] || equipe_joueurs(e, 0))) o[n++] = e;   /* une équipe où personne n'est allé ne prend pas de place */
	int w = n > 3 ? 55 : n > 2 ? 70 : 86, x = 272 - n * w / 2;
	for (int i = 0; i < n; i++, x += w) {
		u32 c = equipe_couleur(o[i]); int nb = equipe_joueurs(o[i], 0), v = equipe_joueurs(o[i], 1);
		hud_rect(x, 4, w - 2, 42, 0x90101010); hud_rect(x, 4, w - 2, 2, c); equipe_nom(b, o[i], w - 8); if (hud_largeur(b, 1) > w - 6) sprintf(b, "%c", 'A' + o[i]);
		hud_texte(x + w / 2 - 1, 5, b, 1, v ? c : 0xff808080, 1); sprintf(b, "%d", d->score[o[i]]); hud_texte(x + w / 2 - 1, 14, b, 2, v ? 0xffffffff : 0xff909090, 1);
		int pas = nb > 5 ? (w - 6) / nb : 9; for (int q = 0; q < nb; q++) hud_rect(x + w / 2 - 1 - nb * pas / 2 + q * pas, 40, pas > 5 ? pas - 2 : pas - 1, 3, q < v ? c : 0x60808080);
	}
}
static void equipes_liste(void) {   /* à droite : santé et éliminations des amis */
	const Duel *d = &lv.d; int y = 27; char c[32], b[8];
	for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la && !EN_FACE(k)) {
		int vif = d->pv[k] > 0; hud_rect(384, y, 92, 13, 0x80101010); hud_rect(384, y, 2, 13, 0xff70c890); nom_court(c, k, 62); hud_rect(386, y + 11, 90 * d->pv[k] / 100, 2, 0xff70c890);
		hud_texte(390, y - 1, c, 1, vif ? 0xffffffff : 0xff707070, 0); sprintf(b, "%d", d->elim[k]); hud_texte(472, y - 1, b, 1, vif ? 0xffd0d0d0 : 0xff707070, 2); y += 14;
	}
}
static void duel_hud(int visee) {
	const Duel *d = &lv.d; int moi = d->equipe[lv.moi], eq = d->par > 1, k0 = -1, total = 1; char b[96], g[32] = ""; for (int k = 0; k < SALLE_MAX; k++) if (k != lv.moi && lv.j[k].la && EN_FACE(k)) k0 = k;
	for (int e = 0; e < NB_EQUIPES; e++) total += d->score[e];
	hud_sante(); if (patrick->etat != E_MORT) hud_arme(visee);
	if (eq) { equipes_scores(); equipes_liste(); }
	else {
		int lui = 1 - moi; hud_rect(160, 4, 160, 42, 0x90101010); hud_rect(160, 4, 160, 1, ORANGE); sprintf(b, "%d - %d", d->score[moi], d->score[lui]); hud_texte(240, 4, b, 2, 0xffffffff, 1);
		hud_texte(166, 9, "Vous", 1, 0xffffffff, 0); char c[32]; if (k0 >= 0) nom_court(c, k0, 48); else strcpy(c, "..."); hud_texte(314, 9, c, 1, 0xff90a0ff, 2);
	}
	if (d->phase == D_COMBAT) { int s = (int)lv.reste; sprintf(b, "Manche %d   %d:%02d", total, s / 60, s % 60); if (eq) hud_rect(222, 47, 100, 14, 0x80101010); hud_texte(eq ? 272 : 240, eq ? 47 : 31, b, 1, s < 10 ? 0xff6060ff : 0xffc8c8c8, 1); }
	if (eq && patrick->etat == E_MORT && d->phase == D_COMBAT) { hud_rect(130, 224, 220, 34, 0xa0101010); hud_texte(240, 226, "Vous rejouez à la prochaine manche", 1, 0xffffffff, 1); if (li_suivi >= 0) { sprintf(b, "Vous regardez %s", lv.j[li_suivi].nom); hud_texte(240, 241, b, 1, equipe_couleur(d->equipe[li_suivi]), 1); } }
	const char *t = 0, *u = 0; u32 c = 0xffffffff; char bt[64], bu[128]; int gagne = d->gagnant == moi, nulle = d->gagnant == DUEL_PERSONNE;
	if (eq && !nulle) equipe_nom(g, d->gagnant, 120);
	switch (d->phase) {
	case D_ATTENTE: t = "EN ATTENTE"; u = lv.nb < 2 ? "Même Wi-Fi, puis : JOUER EN LIGNE, « 1 contre 1, salle de ... »" : "L'autre joueur arrive..."; break;
	case D_PREPARATION: { int n = 0, e1 = -1; for (int e = 0; e < NB_EQUIPES; e++) if (e != moi && equipe_joueurs(e, 1)) { n++; e1 = e; }
		if (eq && n > 1) sprintf(g, "%d équipes", n); else if (eq) equipe_nom(g, e1, 120); else sprintf(g, "%s", k0 >= 0 ? lv.j[k0].nom : "...");
		sprintf(bt, "MANCHE %d", total); t = bt; sprintf(bu, "Contre %s, dans %d", g, (int)lv.reste + 1); u = bu; break; }
	case D_COMBAT: if (lv.reste > DUEL_DUREE / 1000 - 1.2f) t = "COMBAT !"; break;
	case D_FIN_MANCHE: t = gagne ? "MANCHE GAGNÉE" : nulle ? "ÉGALITÉ" : "MANCHE PERDUE"; c = gagne ? 0xff90d8b0 : nulle ? c : 0xff6070ff; if (nulle) u = "La manche est rejouée."; else if (eq && !gagne) { sprintf(bu, "%s gagne la manche", g); u = bu; } break;
	case D_FIN_MATCH: t = gagne ? "VICTOIRE" : "DÉFAITE"; c = gagne ? 0xff90d8b0 : 0xff6070ff;
		if (eq) sprintf(bu, "%s gagne la partie. Retour aux équipes dans %d", g, (int)lv.reste + 1); else sprintf(bu, "%d - %d   Revanche dans %d   START : quitter", d->score[moi], d->score[1 - moi], (int)lv.reste + 1);
		u = bu; break;
	}
	if (t && !li_menu) { int l = u && hud_largeur(u, 1) > 280 ? hud_largeur(u, 1) + 20 : 300; hud_rect(240 - l / 2, 62, l, u ? 52 : 32, 0xa0101010); hud_rect(240 - l / 2, 62, l, 1, c); hud_texte(240, 67, t, 2, c, 1); if (u) hud_texte(240, 95, u, 1, 0xffe0e0e0, 1); }
	sprintf(b, lv.ping < 0 || lv.hote ? "%.0f i/s" : "%.0f i/s   %.0f ms   %d %%", ips_lisse, lv.ping, lv.pertes); hud_texte(472, 10, b, 1, 0xc0ffffff, 2);
}
static void ligne_hud(u32 ap, int visee) {
	hud_debut(); char b[96]; int n = 0; for (int k = 0; k < SALLE_MAX; k++) n += lv.j[k].la;
	if (SALON) { salon(ap); if (li_menu) goto menu; return; }
	li_clavier = 0;
	if (DUEL) duel_hud(visee); else if (DEFENSE) defense_hud(visee); else {
	hud_rect(8, 8, 150, 16 + 13 * n, 0x80101010); hud_rect(8, 8, 2, 16 + 13 * n, ORANGE); hud_texte(16, 10, lv.hote ? "VOTRE SALLE" : "SALLE", 1, ORANGE, 0);
	for (int k = 0, y = 23; k < SALLE_MAX; k++) if (lv.j[k].la) { sprintf(b, "%s%s%s", lv.j[k].nom, k == lv.moi ? " (vous)" : "", k != lv.moi && !lv.j[k].visible ? " : arrive..." : ""); hud_texte(16, y, b, 1, k == lv.moi ? 0xffffffff : 0xff90d8b0, 0); y += 13; }
	if (lv.ping < 0 || lv.hote) sprintf(b, "%.0f images/s", ips_lisse); else sprintf(b, "Délai %.0f ms   Pertes %d %%   %.0f images/s", lv.ping, lv.pertes, ips_lisse);
	hud_texte(472, 10, b, 1, 0xffffffff, 2);
	}
	float faits = 0, pl[24][2]; int npl = 0;   /* du plus proche au plus lointain ; à plus de 10 joueurs, un nom qui en couvrirait un autre n'est pas écrit */
	for (;;) {   /* nom au-dessus de la tête */
		int k = -1; float dk = 1e9f; for (int i = 0; i < SALLE_MAX; i++) if (lv.j[i].visible && !(li_allege > 0 && li_autres[i].cache)) { float e = hypotf(li_autres[i].x - cam_x, li_autres[i].z - cam_z) + i * 1e-4f; if (e > faits && e < dk) { dk = e; k = i; } }
		if (k < 0) break; faits = dk; Perso *p = &li_autres[k]; int sx, sy; float d = sqrtf((p->x - cam_x) * (p->x - cam_x) + (p->z - cam_z) * (p->z - cam_z)); if (d < 1.2f || !projeter(p->x, p->y + 2.05f - 0.45f * p->acc, p->z, &sx, &sy) || sx < 0 || sx > 480 || sy < 0 || sy > 260) continue;
		if (DEFENSE && lv.f.etat[k] == J_TERRE) continue;   /* il a déjà son repère */
		if (DUEL && (p->etat == E_MORT || p->x > 4000)) continue;
		if (DUEL && EN_FACE(k) && (lv.d.phase != D_COMBAT || !monde_vue_libre(cam_x, cam_y, cam_z, p->x, p->y + 1.4f, p->z))) continue;   /* en duel, le nom ne trahit pas une cachette */
		if (d < 12) strcpy(b, lv.j[k].nom); else sprintf(b, "%s  %.0f m", lv.j[k].nom, d); int w = hud_largeur(b, 1), pris = 0; if (li_allege > 0) { if (npl == 24) break; for (int i = 0; i < npl; i++) pris |= abs(sy - (int)pl[i][1]) < 11 && fabsf(sx - pl[i][0]) < (w + 60) / 2; if (pris) continue; pl[npl][0] = sx; pl[npl++][1] = sy; }
		hud_texte(sx, sy - 12, b, 1, EQUIPES ? equipe_couleur(lv.d.equipe[k]) : DUEL && EN_FACE(k) ? 0xff8090ff : 0xff90d8b0, 1);
	}
	if (DUEL || DEFENSE) hud_messages();
	else if (lv.hote && n < 2) { hud_rect(70, 214, 340, 36, 0x90101010); hud_texte(240, 217, "Votre salle est ouverte. En attente d'un ami...", 1, 0xffffffff, 1); hud_texte(240, 232, "Même Wi-Fi, puis : JOUER EN LIGNE, « Promenade de ... »", 1, 0xffd0d0d0, 1); }
	else if (temps_scene < 7 && !li_menu) hud_texte(240, 250, 
#ifdef PORTABLE
		"Vous êtes en ligne avec vos amis"
#else
		"Stick : marcher   Carré / Rond : tourner   START : quitter"
#endif
		, 1, 0xffe0e0e0, 1);
menu:
	if (li_menu) {   /* la partie continue derrière ce menu */
		static const char *t[2] = {"REPRENDRE", "QUITTER LA SALLE"}; static const int act[2] = {1, 1};
		if (ap & (PSP_CTRL_UP | PSP_CTRL_DOWN)) li_menu_sel ^= 1;
		hud_rect(130, 90, 220, 84, 0xe0201810); hud_rect(130, 90, 220, 2, ORANGE); liste_menu(160, 106, 21, t, act, 2, li_menu_sel, 0); TOUCHER_LISTE(160, 106, 200, 21, 2, li_menu_sel)
		if (lv.hote && li_menu_sel) hud_texte(240, 152, "La salle fermera pour tous.", 1, 0xffb0b0b0, 1);
		if (li_menu == 1) li_menu = 2;   /* l'appui qui a ouvert le menu ne compte pas */
		else if (ap & (PSP_CTRL_CIRCLE | PSP_CTRL_START)) li_menu = 0;
		else if (ap & PSP_CTRL_CROSS) { li_menu = 0; if (li_menu_sel) ligne_quitter(); }
	}
}
