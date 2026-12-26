/* en_ligne.c (inclus dans main.c après les menus) : JOUER EN LIGNE, entre téléphones du même Wi-Fi.
   Promenade : 4 joueurs, sans tir. Duel : 1 contre 1, ou en équipe de 2 à 4, même arme, 5 manches gagnantes ; la salle décide de la santé et du score. Le créateur choisit la ville.
   Défense (defense.c) : 2 à 4 joueurs tiennent les 5 quartiers de Goma contre les vagues du M23.
   Réseau : lan.c ; règles d'une salle : salle.c. La campagne est mise de côté puis rendue telle quelle, comme pour le quartier d'essai. */
static LanVue lv; static Perso *li_autres; static int li_sel, li_menu, li_menu_sel, li_attente, li_choix, li_choix_v;   /* li_choix : mode + 1 pendant le choix de la ville */ static char li_msg[2][100];

/* les villes du mode en ligne : celles de la campagne. Terrain de duel : un cercle ; à chaque manche, deux départs opposés qui ne se voient pas
   (calculés avec -DTEST_ARENE et outils/essais_salle/terrains.py : cases accessibles à pied et obstacles de chaque carte) */
typedef struct { const char *nom; int mission; float x, z, r, depart[5][2][2]; } VilleLigne;
#include "villes_en_ligne.h"
#define NB_VILLES ((int)(sizeof li_villes / sizeof li_villes[0]))
static int li_ville;   /* ville de la salle où l'on est */
#define ARENE_X (li_villes[li_ville].x)
#define ARENE_Z (li_villes[li_ville].z)
#define ARENE_R (li_villes[li_ville].r)
static void ville_choisir(int v) {   /* la case M_LIGNE prend la carte, les feux et la brume de la mission qui se passe là */
	li_ville = v >= 0 && v < NB_VILLES ? v : 0; const InfoMission *q = &info[li_villes[li_ville].mission], g = info[M_LIGNE];
	info[M_LIGNE] = *q; info[M_LIGNE].texte = g.texte; info[M_LIGNE].objectif = g.objectif; info[M_LIGNE].libere = g.libere; info[M_LIGNE].civils_max = 0; climat_ligne = li_villes[li_ville].mission; mission_ok[M_LIGNE] = mission_ok[climat_ligne];
}
static int li_manche, li_pv[SALLE_MAX]; static uint8_t li_tirs, li_tirs_vus[SALLE_MAX]; static float li_tir_t[SALLE_MAX];
#define DUEL (en_ligne && lv.d.mode == MODE_DUEL)
#define EQUIPES (DUEL && lv.d.par > 1)
#define EN_FACE(k) (lv.d.equipe[k] != lv.d.equipe[lv.moi])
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
static void clavier_ouvrir(void) { li_clavier = 1; cl_x = cl_y = 0; strcpy(cl_nom, mon_nom); }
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
	hud_texte(240, 36, "Le nom que les autres joueurs verront", 1, 0xffd0d0d0, 1);
	hud_rect(140, 54, 200, 24, 0xc0101010); hud_rect(140, 77, 200, 1, ORANGE);
	{ char b[NOM_MAX + 2]; sprintf(b, "%s%s", cl_nom, n < NOM_MAX && (int)(temps_scene * 2) % 2 ? "_" : ""); hud_texte(240 - hud_largeur(cl_nom, 2) / 2, 56, b, 2, 0xffffffff, 0); }
	for (int y = 0; y < 4; y++) for (int x = 0; x < 10; x++) {
		int ici = y == cl_y && x == cl_x, px = 106 + x * 27, py = 90 + y * 25; char b[2] = {rang[y][x], 0};
		hud_rect(px, py, 24, 22, ici ? 0xd04c54b0 : 0x90181818); hud_texte(px + 12, py + 4, b, 1, ici ? 0xffffffff : 0xffc8c8c8, 1); TOUCHER(px, py, 27, 25, (cl_x = x, cl_y = y))
	}
	for (int i = 0; i < 3; i++) { int ici = cl_y == 4 && c == i; hud_rect(106 + i * 90, 192, 87, 22, ici ? 0xd04c54b0 : 0x90181818); hud_texte(149 + i * 90, 196, cmd[i], 1, ici ? 0xffffffff : 0xffc8c8c8, 1); TOUCHER(106 + i * 90, 192, 87, 24, (cl_y = 4, cl_x = i == 0 ? 1 : i == 1 ? 5 : 8)) }
	hud_texte(240, 238, "Croix : choisir   Carré : effacer   START : valider   Rond : annuler", 1, 0xffb0b0b0, 1);
	if (ap & PSP_CTRL_CIRCLE) { li_clavier = 0; return; }
	if (valider) { while (n && cl_nom[n - 1] == ' ') cl_nom[--n] = 0; strcpy(mon_nom, cl_nom); lan_nommer(mon_nom); li_clavier = 0; if (!nom_sauver()) { snprintf(li_msg[0], 100, "Le nom n'a pas pu être enregistré."); snprintf(li_msg[1], 100, "Il sert quand même pour cette fois."); } }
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
static uint32_t li_emp[NB_VILLES]; static int li_choix_ret; static int li_creer, li_mode, li_equipe, li_par = 2, li_but = 5;   /* écran « Créer une salle » : ouvert ?, ligne choisie ; duel en équipe ?, joueurs par équipe, manches à gagner */
static uint32_t li_empreinte(int v) { if (!li_emp[v]) li_emp[v] = contenu_empreinte(info[li_villes[v].mission].mkw); return li_emp[v]; }   /* calculée une fois par passage dans le mode en ligne */
static int li_presente(int v) { return mission_ok[li_villes[v].mission]; }
static void ligne_telecharger(int v) {   /* ville absente de ce téléphone : on la télécharge, puis on revient ici */
	li_choix_ret = li_choix; li_choix = 0; li_attente = 0; lan_fermer(); images_villes_fermer(); mc_ouvrir_ville(info[li_villes[v].mission].mkw, -1, 0); scene = S_CONTENU; temps_scene = 0;
}
static void ligne_ouvrir(void) { memset(li_emp, 0, sizeof li_emp); li_sel = 0; li_attente = 0; li_choix = 0; li_creer = 0; li_msg[0][0] = 0; li_clavier = 0; nom_charger(); lan_nommer(mon_nom); lan_ouvrir(); { static int demande; if (!mon_nom[0] && !demande) { demande = 1; clavier_ouvrir(); } }   /* premier passage : on demande le nom */ scene = S_LIGNE; temps_scene = 0; }

static int duel_rang(int k) { int r = 0; for (int i = 0; i < k; i++) r += lv.j[i].la && lv.d.equipe[i] == lv.d.equipe[k]; return r; }   /* place de k dans son équipe */
/* départ de la place r d'une équipe autour du départ (x, z) : à côté ou derrière, sans mur entre les deux ; le même calcul sur tous les téléphones */
static void duel_depart(float *x, float *z, int r) {
	static const float E[][2] = {{2.2f, 0}, {-2.2f, 0}, {0, -2.4f}, {4.4f, 0}, {-4.4f, 0}, {2.2f, -2.4f}, {-2.2f, -2.4f}, {0, -4.8f}, {2.2f, 2.4f}, {-2.2f, 2.4f}, {6.6f, 0}, {-6.6f, 0}};
	float a = angle_vers(ARENE_X - *x, ARENE_Z - *z), fx = sinf(a), fz = cosf(a), y = monde_sol(*x, *z);
	for (int i = 0; r > 0 && i < (int)(sizeof E / sizeof E[0]); i++) {
		float px = *x + fz * E[i][0] + fx * E[i][1], pz = *z - fx * E[i][0] + fz * E[i][1], qx = px, qz = pz, h = monde_sol(px, pz);
		if ((px - ARENE_X) * (px - ARENE_X) + (pz - ARENE_Z) * (pz - ARENE_Z) > (ARENE_R - 0.5f) * (ARENE_R - 0.5f) || fabsf(h - y) > 1.5f) continue;
		monde_pousser(&qx, &qz, 0.5f); if (fabsf(qx - px) + fabsf(qz - pz) > 0.05f || !monde_vue_libre(*x, y + 0.5f, *z, px, h + 0.5f, pz)) continue;
		if (--r == 0) { *x = px; *z = pz; }
	}
}
static void duel_placer(int manche) {   /* début de manche : départ, santé et munitions remis à neuf, tourné vers le milieu */
	int moi = lv.d.equipe[lv.moi], n = manche > 0 ? manche - 1 : 0; const float *d = li_villes[li_ville].depart[n % 5][(moi + n / 5) & 1]; Perso *p = patrick; float x = d[0], z = d[1];
	duel_depart(&x, &z, duel_rang(lv.moi)); li_suivi = -1; li_mort_t = 0;
	p->x = p->ox = x; p->z = p->oz = z; p->y = monde_sol(p->x, p->z); p->a = angle_vers(ARENE_X - p->x, ARENE_Z - p->z); p->vit = 0;
	p->m = &mod_patrick; p->etat = E_CALME; p->pv = 100; p->clip = p->clip_ant = cs_patrick.arme; p->t = 0; p->melange = 0; p->tir_cd = 0; p->rafale = 0; p->sang_t = 0;
	munitions = 30; reserve = 90; recharge_t = 0; grenades = 0; arme = arme_voulue = 0; chg_t = 0; accroupi = 0; course_t = 0; tangage = 0; dernier_coup = 0; flash_rouge = 0; message_t = 0; visee_couper(); visee_k = 0;
	cam_x = p->x; cam_z = p->z; cam_y = p->y + 1.6f;
}
static void ligne_tomber(void) {   /* notre personnage tombe ; vu de dos, il a la tenue que les autres lui voient */
	patrick->etat = E_MORT; patrick->m = fardc_ok ? &mod_fardc : &mod_m23; patrick->clip = patrick->clip_ant = cs_fardc.mort; patrick->t = 0; patrick->melange = 0; recharge_t = 0; if (en_raf) { son_arreter(SON_RAFALE); en_raf = 0; raf_t = 0; }
}
static void ligne_relever(void) { Perso *p = patrick; p->m = &mod_patrick; p->etat = E_CALME; p->clip = p->clip_ant = cs_patrick.arme; p->t = 0; p->melange = 0; p->tir_cd = 0; p->rafale = 0; p->sang_t = 0; recharge_t = 0; accroupi = 0; course_t = 0; tangage = 0; arme = arme_voulue = 0; chg_t = 0; grenades = 0; visee_couper(); visee_k = 0; }
static int defense_entrer(void); static void def_fermer(void);
static void ligne_quitter(void);
static void ligne_entrer(void) {   /* la carte se charge ; le fil réseau garde la place pendant ce temps */
	camp_avant = camp; camp.mission = M_LIGNE; camp.etat_mission = MISSION_EN_COURS; en_ligne = 1; li_menu = 0; k12_etape_depart = 0; ville_choisir(lv.d.mode == MODE_DEFENSE ? 0 : lv.ville);
	nouvelle_partie(); if (carte_chargee != M_LIGNE) { li_message("La carte de cette ville est illisible.", "Réparez-la dans TÉLÉCHARGER DU CONTENU."); ligne_quitter(); return; }   /* jamais une autre carte que celle de la salle */
	if (li_villes[li_ville].mission == 13) k12_lac = 1;   /* on ne marche pas dans le lac */
	int k = lv.moi; float x0 = patrick->x, z0 = patrick->z;   /* les arrivants se placent devant le créateur, tournés vers lui */
	if (k > 0) { patrick->x = x0 + (k == 1 ? 0 : k == 2 ? 2.5f : -2.5f); patrick->z = z0 + 4.5f; patrick->a = PI; monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z); }
	li_manche = 0; li_tirs = 0; memset(li_tirs_vus, 0, sizeof li_tirs_vus); memset(li_tir_t, 0, sizeof li_tir_t); for (int i = 0; i < SALLE_MAX; i++) li_pv[i] = 100;
	if (lv.d.mode == MODE_DUEL) duel_placer(0);
	li_autres = &persos[nb_persos];
	for (int i = 0; i < SALLE_MAX; i++) {   /* une place par joueur ; hors de la carte tant qu'il n'est pas là */
		Perso *p = &persos[nb_persos++]; memset(p, 0, sizeof *p); p->type = T_FARDC; p->m = fardc_ok ? &mod_fardc : &mod_m23; p->x = 5000; p->pv = 100; p->k_invuln = lv.d.mode != MODE_DEFENSE; p->clip = p->clip_ant = cs_fardc.arme;
	}
	if (lv.d.mode == MODE_DEFENSE && !defense_entrer()) { li_message("La carte des chemins est illisible.", "Réinstallez le jeu."); ligne_quitter(); return; }
	scene = S_JEU; temps_scene = 0;
}
static void ligne_quitter(void) {   /* retour à la liste des salles */
	lan_quitter(); def_fermer(); camp = camp_avant; en_ligne = 0; scene = S_LIGNE; temps_scene = 0; li_attente = 0; li_sel = 0;
}
static void ligne_fermer(void) { lan_fermer(); scene = S_TITRE; temps_scene = 0; menu_sous = 0; }

/* le créateur choisit la ville du duel ou de la promenade : la ville en grand, les sept vignettes en bas (maquette validée par dev le 25/12) */
static const char *li_villes_court[NB_VILLES] = {"GOMA", "KIVUNDA", "MABILA", "RUINES", "CAMPS", "PINGA", "LAC"};
static const char *li_villes_texte[NB_VILLES] = {"Immeubles abîmés, boutiques fermées", "Village de briques, longue rue de terre", "Maisons en feu autour de l'église", "Murs brûlés, peu d'abris", "Tentes et terrain très ouvert", "Cases de chaume sur la colline, forêt", "Bourg clair, une grande rue au milieu"};
static int vi_avant; static float vi_t, vi_k[NB_VILLES];   /* ville quittée, temps depuis le changement, part d'agrandissement de chaque vignette */
static void villes_ouvrir(void) { images_villes_ouvrir(NB_VILLES); vi_avant = li_choix_v; vi_t = 9; for (int i = 0; i < NB_VILLES; i++) vi_k[i] = i == li_choix_v; }
static void ligne_revenir(void) { int c = li_choix_ret; li_choix_ret = 0; ligne_ouvrir(); if (c) { li_creer = 1; li_choix = c; villes_ouvrir(); } }   /* après le téléchargement d'une ville */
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
	hud_texte(14, 4, "CHOISIR LA VILLE", 2, 0xff8acadc, 0);
	{ char eq[32]; sprintf(eq, "ÉQUIPE : %d CONTRE %d", li_par, li_par); const char *m = li_equipe ? eq : li_choix == MODE_DUEL + 1 ? "1 CONTRE 1" : "PROMENADE"; int l = hud_largeur(m, 1); images_villes_penche(480 - 14 - l - 18, 7, l + 18, 18, 4, 0xff4c54b0); hud_texte(480 - 14 - 9, 9, m, 1, 0xffffffff, 2); }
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
	li_attente = 1; lan_creer(li_choix - 1, li_choix_v, li_empreinte(li_choix_v), li_equipe ? li_par : 1, li_but); li_choix = li_creer = 0;
}
#define NB_CHOIX 2   /* créer une salle, mon nom ; les salles viennent après */
/* « Créer une salle » : le mode, puis la ville (demande de dev, 26/12). La promenade n'est plus proposée ; son code reste, avec MODE_PROMENADE */
enum { CR_DUEL, CR_EQUIPE, CR_DEFENSE, CR_MANCHES, NB_CR };
static void ecran_creer(u32 ap) {
	static const char *T[NB_CR] = {"1 CONTRE 1", "ÉQUIPE", "DÉFENSE DE GOMA", "Manches à gagner"}, *D[NB_CR] = {"Un duel entre deux joueurs, dans la ville de votre choix.", "Deux équipes de 2, 3 ou 4 joueurs. Gauche / Droite : joueurs par équipe.", "2 à 4 joueurs ensemble contre le M23.", "Pour le 1 contre 1 et les équipes. Gauche / Droite : changer."};
	if (ap & PSP_CTRL_UP) { li_mode = (li_mode + NB_CR - 1) % NB_CR; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { li_mode = (li_mode + 1) % NB_CR; son_jouer(SON_VIDE, 0.3f, 0); }
	int d = ap & PSP_CTRL_RIGHT ? 1 : ap & PSP_CTRL_LEFT ? 2 : 0; if (li_mode == CR_MANCHES && (ap & PSP_CTRL_CROSS)) d = 1;
	if (d && li_mode == CR_EQUIPE) { li_par = 2 + (li_par - 2 + d) % 3; son_jouer(SON_VIDE, 0.3f, 0); }
	if (d && li_mode == CR_MANCHES) { li_but = 3 + (li_but - 3 + 2 * d) % 6; son_jouer(SON_VIDE, 0.3f, 0); }   /* 3, 5 ou 7 */
	hud_texte(90, 38, "Mode", 1, ORANGE, 0); hud_texte(90, 156, "Option", 1, ORANGE, 0);
	for (int i = 0; i < NB_CR; i++) {
		int y = i < CR_MANCHES ? 56 + i * 32 : 174, h = i < CR_MANCHES ? 28 : 22, ici = i == li_mode; char b[48] = ""; if (i == CR_DUEL) strcpy(b, "2 joueurs");
		if (i == CR_EQUIPE) sprintf(b, "<  %d contre %d  >", li_par, li_par);
		if (i == CR_MANCHES) sprintf(b, "<  %d  >", li_but);
		if (i == CR_DEFENSE) strcpy(b, li_presente(0) ? "2 à 4 joueurs" : "à télécharger");
#ifdef PORTABLE   /* le nombre à droite se change en le touchant */
		if (i == CR_EQUIPE && zone_touche(270, y, 120, h, PSP_CTRL_RIGHT)) li_mode = i;
#endif
		TOUCHER(90, y, 300, h, li_mode = i)
		hud_rect(90, y, 300, h, ici ? 0xb04c54b0 : 0x90101010); if (ici) hud_rect(90, y, 3, h, 0xff4ab0e8);
		hud_texte(102, y + (i < CR_MANCHES ? -2 : 3), T[i], i < CR_MANCHES ? 2 : 1, ici ? 0xffffffff : 0xffc8c8c8, 0); hud_texte(380, y + (i < CR_MANCHES ? 6 : 3), b, 1, ici ? 0xffffffff : 0xffd0d0d0, 2);
	}
	hud_texte(240, 208, D[li_mode], 1, 0xffd4e6f0, 1);
	hud_texte(240, 238, li_mode == CR_MANCHES ? "Croix : changer   Rond : retour" : li_mode == CR_DEFENSE ? "Croix : créer la salle   Rond : retour" : "Croix : choisir la ville   Rond : retour", 1, 0xffb0b0b0, 1);
	if (!(ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) || li_mode == CR_MANCHES) return;
	if (li_mode == CR_DEFENSE) { if (!li_presente(0)) { ligne_telecharger(0); return; } li_attente = 1; li_creer = 0; lan_creer(MODE_DEFENSE, 0, li_empreinte(0), 1, 0); return; }
	li_equipe = li_mode == CR_EQUIPE; li_choix = MODE_DUEL + 1; villes_ouvrir();
}
static void ecran_ligne(u32 ap, float dt) {   /* choix d'une salle */
	if (!li_choix) images_villes_fermer();
	lan_lire(&lv); hud_debut(); fond_sombre(0xd8); hud_texte(240, 3, li_creer ? "CRÉER UNE SALLE" : "JOUER EN LIGNE", 2, ORANGE, 1);
	if (li_msg[0][0]) {
		message_boite(li_msg[0], li_msg[1]);
		if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) { li_msg[0][0] = 0; if (lv.etat != LAN_PRET) ligne_fermer(); }
		return;
	}
	if (lv.etat == LAN_ERREUR) { li_choix = li_creer = 0; const char *suite, *e = mc_erreur(lv.erreur, &suite); int reglage = lv.erreur == RES_WIFI_COUPE || lv.erreur == RES_PROFIL; li_message(e, reglage ? suite : "Vérifiez le Wi-Fi puis réessayez."); lan_fermer(); return; }
	u32 ap_brut = ap; if (li_clavier) ap = 0;   /* le clavier a ses propres boutons */
	if (ap & PSP_CTRL_CIRCLE) { if (li_choix) { li_choix = 0; return; } if (li_creer) { li_creer = 0; return; } if (li_attente) { lan_quitter(); li_attente = 0; } else { ligne_fermer(); return; } }
	if (lv.etat != LAN_PRET) { hud_texte(240, 128, "Connexion au Wi-Fi...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : retour", 1, 0xffb0b0b0, 1); return; }
	if (li_attente) {
		if (lv.phase == CL_DEDANS) { li_attente = 0; ligne_entrer(); return; }
		if (lv.phase == CL_FINI) { li_attente = 0; li_message(li_fin(lv.fin), lv.fin == FIN_VERSION ? "Installez la même version sur les deux téléphones." : 0); lan_quitter(); return; }
		hud_texte(240, 128, "Entrée dans la salle...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : annuler", 1, 0xffb0b0b0, 1); return;
	}
	if (li_clavier) { clavier_nom(ap_brut); return; }
	if (li_choix) { ecran_villes(ap, dt); return; }
	if (li_creer) { ecran_creer(ap); return; }
	int n = NB_CHOIX + lv.nl; if (li_sel >= n) li_sel = n - 1;
	#ifdef TEST_LIGNE   /* essai : ms0:/hote.txt présent = il crée la salle (ville : le nombre écrit dedans), sinon il entre dans la première qu'il voit */
	{ static int fait; FILE *f = fait ? 0 : fopen("ms0:/hote.txt", "r"); int v = 0, par = 1; if (f) { if (fscanf(f, "%d%d", &v, &par) < 1) v = 0; fclose(f); } if (!fait && (f || lv.nl) && temps_scene > 3) { fait = 1; if (f) { li_attente = 1; lan_creer(TEST_LIGNE == 2 ? MODE_DUEL : TEST_LIGNE == 3 ? MODE_DEFENSE : MODE_PROMENADE, v, li_empreinte(v), par, 0); return; } li_sel = NB_CHOIX; ap |= PSP_CTRL_CROSS; } }
	#endif
	if (ap & PSP_CTRL_UP) { li_sel = (li_sel + n - 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { li_sel = (li_sel + 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	for (int i = 0; i < n; i++) {
		int y = i < NB_CHOIX ? 38 + i * 23 : 112 + (i - NB_CHOIX) * 17; char b[96]; const Annonce *a = i >= NB_CHOIX ? &lv.l[i - NB_CHOIX] : 0;
		hud_rect(60, y - 2, 360, i < NB_CHOIX ? 20 : 16, i == li_sel ? 0xb04c54b0 : 0x90101010); TOUCHER(60, y - 2, 360, i < NB_CHOIX ? 22 : 17, li_sel = i)
		if (!a) strcpy(b, i ? "MON NOM" : "CRÉER UNE SALLE"); else if (a->mode == MODE_DUEL && a->max > 2) sprintf(b, "Duel %d contre %d de %s", a->max / 2, a->max / 2, a->nom); else sprintf(b, "%s de %s", a->mode == MODE_DUEL ? "Duel" : a->mode == MODE_DEFENSE ? "Défense" : "Promenade", a->nom);
		hud_texte(70, y, b, 1, i == li_sel ? 0xffffffff : 0xffc8c8c8, 0);
		if (!i) strcpy(b, "1 contre 1, équipe, défense"); else if (i == 1) strcpy(b, lv.nom);
		else if (a->version != SALLE_VERSION) strcpy(b, "autre version"); else { int v = a->ville < NB_VILLES ? a->ville : 0, la = li_presente(v); sprintf(b, a->nb >= a->max ? "%s%s   pleine" : "%s%s   %d / %d", la ? li_villes[v].nom : li_villes_court[v], la ? "" : " à télécharger", a->nb, a->max); }
		hud_texte(410, y, b, 1, i == NB_CHOIX - 1 ? 0xff90d8b0 : 0xffd0d0d0, 2);
	}
	hud_texte(60, 92, "Salles ouvertes sur ce Wi-Fi :", 1, ORANGE, 0);
	if (!lv.nl) { char b[24] = "Recherche"; for (int i = (int)(temps_scene * 2) % 4; i > 0; i--) strcat(b, "."); hud_texte(70, 112, b, 1, 0xffb0b0b0, 0); }
	{ char b[80]; sprintf(b, "Adresse : %s", lv.ip[0] ? lv.ip : "inconnue"); hud_texte(240, 222, b, 1, 0xff909090, 1); }
	hud_texte(240, 238, li_sel >= NB_CHOIX ? "Croix : rejoindre   Rond : retour" : li_sel == NB_CHOIX - 1 ? "Croix : changer mon nom   Rond : retour" : "Croix : créer une salle   Rond : retour", 1, 0xffb0b0b0, 1);
	if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) {
		if (li_sel == NB_CHOIX - 1) { clavier_ouvrir(); return; }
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
	int k = ligne_balle(patrick->x + pench_x, patrick->y + oeil_h, patrick->z + pench_z, a, h, 1, &ex, &ey, &ez, &tete);
	if (visee_k > 0) { bx += cosf(patrick->a) * 0.16f * visee_k; bz -= sinf(patrick->a) * 0.16f * visee_k; by += 0.12f * visee_k; }
	ajouter_trace(bx, by, bz, ex, ey, ez, TRACE_PATRICK); impact(ex, ey, ez, 0);
	if (k >= 0) { if (li_m23 && lv.d.mode == MODE_DEFENSE) { lan_touche(k, lv.m[k].gen, tete); impact(ex, ey, ez, 1); } else lan_touche(k, 0, tete); marque_touche = tete ? 0.3f : 0.15f; }
}
static void ligne_tir_autre(int k) {   /* balle d'un autre joueur : trait et son ; les dégâts viennent de la salle */
	Perso *p = &li_autres[k]; float bx, by, bz, ex, ey, ez; int t; bouche(p, &bx, &by, &bz); by -= 0.5f * p->acc;
	ligne_balle(p->x, p->y + 1.62f - 0.6f * p->acc, p->z, p->a + (alea() - 0.5f) * 0.02f, lv.j[k].e.regard + (alea() - 0.5f) * 0.02f, 0, &ex, &ey, &ez, &t);
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); impact(ex, ey, ez, 0);
	float dx = p->x - patrick->x, dz = p->z - patrick->z, d = sqrtf(dx * dx + dz * dz), vol = 1.0f - d / 110.0f;
	son_jouer(d < 25 ? SON_TIR : SON_TIR_LOIN, vol * (d < 25 ? 0.55f : 0.9f), -(dx * -cosf(patrick->a) + dz * sinf(patrick->a)) / (d + 0.1f));
}
#include "defense.c"
static void ligne_boutons(SceCtrlData *pad) {
	if (DEFENSE) { if (lv.f.phase != F_COMBAT) pad->Buttons &= ~PSP_CTRL_RTRIGGER; return; }   /* promenade : pas d'arme ; duel : armes bloquées hors du combat, immobile avant le départ */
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
	if (patrick->etat == E_MORT) {   /* en équipe : après la chute, on regarde un ami encore debout */
		li_mort_t += dt; if (li_suivi >= 0 && (!lv.j[li_suivi].visible || li_autres[li_suivi].etat == E_MORT)) li_suivi = -1;
		if (li_suivi < 0 && li_mort_t > 2.6f) for (int i = 0; i < SALLE_MAX && li_suivi < 0; i++) if (i != moi && !EN_FACE(i) && lv.j[i].visible && li_autres[i].etat != E_MORT) li_suivi = i;
	} else { li_mort_t = 0; li_suivi = -1; }
	Perso *q = 0; float mieux = 0.15f;   /* l'adversaire le plus près de l'axe du viseur */
	for (int i = 0; i < SALLE_MAX; i++) if (i != moi && EN_FACE(i) && lv.j[i].visible && li_autres[i].etat != E_MORT) { float da = fabsf(ecart_angle(patrick->a, angle_vers(li_autres[i].x - patrick->x, li_autres[i].z - patrick->z))); if (da < mieux) { mieux = da; q = &li_autres[i]; } }
	if (visee_on && d->phase == D_COMBAT && q && patrick->etat != E_MORT) {
		float qx = q->x - patrick->x, qz = q->z - patrick->z, e = sqrtf(qx * qx + qz * qz), da = ecart_angle(patrick->a, angle_vers(qx, qz)), dh = atan2f(q->y + 1.15f - 0.4f * q->acc - patrick->y - oeil_h, e) - tangage;
		if (fabsf(da) < 0.15f && fabsf(dh) < 0.25f && e < 50 && monde_vue_libre(patrick->x + pench_x, patrick->y + oeil_h, patrick->z + pench_z, q->x, q->y + 1.2f, q->z)) {
			float m = 0.55f * dt; patrick->a += da > m ? m : da < -m ? -m : da; tangage += dh > m ? m : dh < -m ? -m : dh;
		}
	}
}

/* une fois par image, avant les déplacements : donne notre position, place les autres. Renvoie 0 si la partie est finie. */
static int ligne_maj(float dt) {
	Etat e = {patrick->x, patrick->z, patrick->a, tangage, patrick->vit, patrick->vit > 4.5f ? ANIM_COURSE : patrick->vit > 0.3f ? ANIM_MARCHE : ANIM_ARRET, accroupi, recharge_t > 0, 1, li_tirs};
	lan_position(&e); lan_lire(&lv);
	#ifdef TEST_LIGNE
	if (lv.phase != CL_DEDANS) { FILE *f = fopen("ms0:/ligne.txt", "a"); if (f) { fprintf(f, "FIN phase=%d fin=%d hote=%d t=%.1f\n", lv.phase, lv.fin, lv.hote, temps_scene); fclose(f); } }
	#endif
	if (lv.phase != CL_DEDANS) { li_message(li_fin(lv.fin), "La campagne n'a pas changé."); ligne_quitter(); return 0; }
	if (DUEL) duel_maj(dt); else if (DEFENSE) defense_maj(dt);
	for (int k = 0; k < SALLE_MAX; k++) {
		Perso *p = &li_autres[k]; if (!lv.j[k].visible) { p->x = 5000; continue; }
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
	return 1;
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
	for (int i = 0; i < SALLE_MAX; i++) { somme = somme * 3 + d->pv[i] + 500 * d->equipe[i]; if (i == lv.moi || !EN_FACE(i) || !lv.j[i].visible || li_autres[i].etat == E_MORT) continue; float e = hypotf(li_autres[i].x - patrick->x, li_autres[i].z - patrick->z); if (e < dm) { dm = e; q = &li_autres[i]; } }
	if (d->phase != ph || somme != pv0) {
		ph = d->phase; pv0 = somme; FILE *f = fopen("ms0:/ligne.txt", "a");
		if (f) { fprintf(f, "%6.1f s moi=%d eq=%d phase=%d manche=%d score %d-%d reste=%.1f balles=%d ips=%.0f ping=%.0f pertes=%d (%.1f %.1f) suivi=%d |", t, lv.moi, d->equipe[lv.moi], ph, d->manche, d->score[0], d->score[1], lv.reste, munitions, ips_lisse, lv.ping, lv.pertes, patrick->x, patrick->z, li_suivi); for (int i = 0; i < SALLE_MAX; i++) if (lv.j[i].la) fprintf(f, " %d:e%d pv%d k%d", i, d->equipe[i], d->pv[i], d->elim[i]); fprintf(f, "\n"); fclose(f); }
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
static void equipes_attente(void) {   /* salle ouverte, partie pas commencée : les deux équipes, qui manque, comment changer */
	const Duel *d = &lv.d; int moi = d->equipe[lv.moi], nb[2] = {0, 0}; char b[96], c[SALLE_NOM]; for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la) nb[d->equipe[k]]++;
	int h = 68 + 14 * d->par, y = 54; hud_rect(80, y, 320, h, 0xb0101010); hud_rect(80, y, 320, 1, ORANGE); hud_rect(239, y + 34, 1, h - 54, 0x60ffffff);
	sprintf(b, lv.reste > 0 ? "DÉBUT DANS %d" : "DUEL %d CONTRE %d", lv.reste > 0 ? (int)lv.reste + 1 : d->par, d->par); hud_texte(240, y, b, 2, 0xffffffff, 1);
	for (int e = 0; e < 2; e++) {
		int q = e ? 1 - moi : moi, x = e ? 250 : 92, l = y + 47; hud_texte(x, y + 32, e ? "En face" : "Votre équipe", 1, e ? 0xff90a0ff : 0xff90d8b0, 0);
		for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la && d->equipe[k] == q) { nom_court(c, k, 80); sprintf(b, "%s%s", c, k == lv.moi ? " (vous)" : lv.j[k].visible ? "" : " arrive..."); hud_texte(x, l, b, 1, 0xffffffff, 0); l += 14; }
		for (int i = nb[q]; i < d->par; i++, l += 14) hud_texte(x, l, "place libre", 1, 0xff808080, 0);
	}
	hud_texte(240, y + h - 17, lv.veut < 2 && lv.veut != moi ? "Changement demandé : il faut une place en face" : "Gauche / Droite : changer d'équipe", 1, 0xff4ab0e8, 1);
	if (lv.hote && nb[0] && nb[1]) { hud_rect(100, 226, 280, 18, 0xb0101010); hud_texte(240, 228, "SELECT : commencer sans attendre", 1, 0xffffffff, 1); }
	else if (lv.nb < 2 * d->par && lv.reste <= 0) { hud_rect(70, 226, 340, 18, 0xb0101010); sprintf(b, "Même Wi-Fi, puis : JOUER EN LIGNE, « Duel %d contre %d »", d->par, d->par); hud_texte(240, 228, b, 1, 0xffd0d0d0, 1); }
}
static void equipes_liste(void) {   /* à droite : santé des amis, éliminations de chacun */
	const Duel *d = &lv.d; int y = 27; char c[SALLE_NOM], b[8];
	for (int e = 0; e < 2; e++) for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la && (EN_FACE(k) != 0) == e) {
		int vif = d->pv[k] > 0; hud_rect(384, y, 92, 13, 0x80101010); hud_rect(384, y, 2, 13, e ? 0xff5060ff : 0xff70c890); nom_court(c, k, 62);
		if (!e) hud_rect(386, y + 11, 90 * d->pv[k] / 100, 2, 0xff70c890);
		hud_texte(390, y - 1, c, 1, !vif ? 0xff707070 : e ? 0xffa0b0ff : 0xffffffff, 0); sprintf(b, "%d", d->elim[k]); hud_texte(472, y - 1, b, 1, vif ? 0xffd0d0d0 : 0xff707070, 2); y += 14;
	}
}
static void duel_hud(int visee) {
	const Duel *d = &lv.d; int moi = d->equipe[lv.moi], lui = 1 - moi, eq = d->par > 1, k0 = -1; char b[96]; for (int k = 0; k < SALLE_MAX; k++) if (k != lv.moi && lv.j[k].la && EN_FACE(k)) k0 = k;
	const char *nom = eq ? "l'autre équipe" : k0 >= 0 ? lv.j[k0].nom : "...";
	hud_sante(); if (patrick->etat != E_MORT) hud_arme(visee);
	hud_rect(160, 4, 160, 42, 0x90101010); hud_rect(160, 4, 160, 1, ORANGE);
	sprintf(b, "%d - %d", d->score[moi], d->score[lui]); hud_texte(240, 4, b, 2, 0xffffffff, 1);
	hud_texte(166, 9, eq ? "Nous" : "Vous", 1, 0xffffffff, 0); { char c[SALLE_NOM] = "Eux"; if (!eq) { if (k0 >= 0) nom_court(c, k0, 48); else strcpy(c, "..."); } hud_texte(314, 9, c, 1, 0xff90a0ff, 2); }
	if (eq && d->phase != D_ATTENTE) {   /* un trait par joueur encore debout */
		int n[2] = {0, 0}, v[2] = {0, 0}; for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la) { int e = EN_FACE(k) != 0; n[e]++; v[e] += d->pv[k] > 0; }
		for (int e = 0; e < 2; e++) for (int i = 0; i < n[e]; i++) hud_rect(e ? 308 - i * 9 : 166 + i * 9, 25, 7, 4, i < v[e] ? (e ? 0xff5060ff : 0xff70c890) : 0x60808080);
		equipes_liste();
	}
	if (d->phase == D_COMBAT) { int s = (int)lv.reste; sprintf(b, "Manche %d   %d:%02d", d->score[0] + d->score[1] + 1, s / 60, s % 60); hud_texte(240, 31, b, 1, s < 10 ? 0xff6060ff : 0xffc8c8c8, 1); }
	if (eq && patrick->etat == E_MORT && d->phase == D_COMBAT) { hud_rect(130, 224, 220, 34, 0xa0101010); hud_texte(240, 226, "Vous rejouez à la prochaine manche", 1, 0xffffffff, 1); if (li_suivi >= 0) { sprintf(b, "Vous regardez %s", lv.j[li_suivi].nom); hud_texte(240, 241, b, 1, 0xff90d8b0, 1); } }
	const char *t = 0, *u = 0; u32 c = 0xffffffff; char bt[64], bu[96];
	switch (d->phase) {
	case D_ATTENTE: if (eq) { if (!li_menu) equipes_attente(); break; } t = "EN ATTENTE"; u = lv.nb < 2 ? "Même Wi-Fi, puis : JOUER EN LIGNE, « Duel de ... »" : "L'autre joueur arrive..."; break;
	case D_PREPARATION: sprintf(bt, "MANCHE %d", d->score[0] + d->score[1] + 1); t = bt; sprintf(bu, "Contre %s, dans %d", nom, (int)lv.reste + 1); u = bu; break;
	case D_COMBAT: if (lv.reste > DUEL_DUREE / 1000 - 1.2f) t = "COMBAT !"; break;
	case D_FIN_MANCHE: t = d->gagnant == moi ? "MANCHE GAGNÉE" : d->gagnant == lui ? "MANCHE PERDUE" : "ÉGALITÉ"; c = d->gagnant == moi ? 0xff90d8b0 : d->gagnant == lui ? 0xff6070ff : c; u = d->gagnant == DUEL_PERSONNE ? "La manche est rejouée." : 0; break;
	case D_FIN_MATCH: t = d->gagnant == moi ? "VICTOIRE" : "DÉFAITE"; c = d->gagnant == moi ? 0xff90d8b0 : 0xff6070ff; sprintf(bu, eq ? "%d - %d   Revanche dans %d   Gauche / Droite : changer d'équipe" : "%d - %d   Revanche dans %d   START : quitter", d->score[moi], d->score[lui], (int)lv.reste + 1); u = bu; break;
	}
	if (t && !li_menu) { int l = u && hud_largeur(u, 1) > 280 ? hud_largeur(u, 1) + 20 : 300; hud_rect(240 - l / 2, 62, l, u ? 52 : 32, 0xa0101010); hud_rect(240 - l / 2, 62, l, 1, c); hud_texte(240, 67, t, 2, c, 1); if (u) hud_texte(240, 95, u, 1, 0xffe0e0e0, 1); }
	sprintf(b, lv.ping < 0 || lv.hote ? "%.0f i/s" : "%.0f i/s   %.0f ms   %d %%", ips_lisse, lv.ping, lv.pertes); hud_texte(472, 10, b, 1, 0xc0ffffff, 2);
}
static void ligne_hud(u32 ap, int visee) {
	hud_debut(); char b[96]; int n = 0; for (int k = 0; k < SALLE_MAX; k++) n += lv.j[k].la;
	if (EQUIPES && !li_menu) {
		if ((ap & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT)) && (lv.d.phase == D_ATTENTE || lv.d.phase == D_FIN_MATCH)) { int m = lv.d.equipe[lv.moi]; lan_equipe(lv.veut < 2 && lv.veut != m ? m : 1 - m); son_jouer(SON_VIDE, 0.3f, 0); }
		if ((ap & PSP_CTRL_SELECT) && lv.hote) lan_lancer();
	}
	if (DUEL) duel_hud(visee); else if (DEFENSE) defense_hud(visee); else {
	hud_rect(8, 8, 150, 16 + 13 * n, 0x80101010); hud_rect(8, 8, 2, 16 + 13 * n, ORANGE); hud_texte(16, 10, lv.hote ? "VOTRE SALLE" : "SALLE", 1, ORANGE, 0);
	for (int k = 0, y = 23; k < SALLE_MAX; k++) if (lv.j[k].la) { sprintf(b, "%s%s%s", lv.j[k].nom, k == lv.moi ? " (vous)" : "", k != lv.moi && !lv.j[k].visible ? " : arrive..." : ""); hud_texte(16, y, b, 1, k == lv.moi ? 0xffffffff : 0xff90d8b0, 0); y += 13; }
	if (lv.ping < 0 || lv.hote) sprintf(b, "%.0f images/s", ips_lisse); else sprintf(b, "Délai %.0f ms   Pertes %d %%   %.0f images/s", lv.ping, lv.pertes, ips_lisse);
	hud_texte(472, 10, b, 1, 0xffffffff, 2);
	}
	for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].visible) {   /* nom au-dessus de la tête */
		Perso *p = &li_autres[k]; int sx, sy; float d = sqrtf((p->x - cam_x) * (p->x - cam_x) + (p->z - cam_z) * (p->z - cam_z)); if (d < 1.2f || !projeter(p->x, p->y + 2.05f - 0.45f * p->acc, p->z, &sx, &sy) || sx < 0 || sx > 480 || sy < 0 || sy > 260) continue;
		if (DEFENSE && lv.f.etat[k] == J_TERRE) continue;   /* il a déjà son repère */
		if (DUEL && p->etat == E_MORT) continue;
		if (DUEL && EN_FACE(k) && (lv.d.phase != D_COMBAT || !monde_vue_libre(cam_x, cam_y, cam_z, p->x, p->y + 1.4f, p->z))) continue;   /* en duel, le nom ne trahit pas une cachette */
		if (d < 12) strcpy(b, lv.j[k].nom); else sprintf(b, "%s  %.0f m", lv.j[k].nom, d); hud_texte(sx, sy - 12, b, 1, DUEL && EN_FACE(k) ? 0xff8090ff : 0xff90d8b0, 1);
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
