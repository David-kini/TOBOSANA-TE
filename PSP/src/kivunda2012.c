/* MAKILA PSP v1.4 — Première partie : « Kivunda, juillet 2012 » (missions 01 à 08).
   Inclus dans main.c (accès direct aux personnages, au tir, aux effets) juste après la logique de campagne.
   Contenu : textes FR / lingala et voix enregistrées, cinématiques (plans, caméra, bandes noires, sous-titres),
   soldats FARDC alliés, habitants qui suivent Patrick, vagues de M23, ramassage d'arme, char, camion, motos,
   rivière, tirs qui s'éloignent, et le script des huit missions.
   Modèles facultatifs (data/) : fardc.mkm, fille.mkm, char.mkm + char_tourelle.mkm, camion_fardc.mkm, moto_m23.mkm.
   S'ils manquent, le jeu dessine des volumes simples (char, camion, moto) ou reprend un autre modèle (M23, garçon). */
#include "scenario_textes.h"
#if defined(__has_include)
#if __has_include("scenario_textes_ln.h")
#include "scenario_textes_ln.h"
#define K12_LN REPLIQUES_LN
#endif
#endif
#ifndef K12_LN
#define K12_LN REPLIQUES_FR   /* traduction lingala pas encore livrée : on reste en français */
#endif

static void exploser(float x, float y, float z);
static int projeter(float x, float y, float z, int *sx, int *sy);

/* ------------------------------------------------------------------ langue, répliques, voix */
#ifdef TEST_LN
static int langue = 1;   /* test : textes en lingala */
#else
static int langue;   /* 0 français, 1 lingala (menu Options, OPTIONS.BIN) */
#endif
/* répliques 1000 et plus : mission téléchargée (mission_dl.c) */
static const char *dl_texte(int id); static const char *dl_qui(int id); static const char *dl_voix_de(int id);
static const Replique *rep_de(int id) { return (langue ? K12_LN : REPLIQUES_FR) + (id < 0 || id >= NB_REPLIQUES ? 0 : id); }
static const char *T(int id) { if (id >= 1000) return dl_texte(id); const char *t = rep_de(id)->texte; return t ? t : REPLIQUES_FR[id].texte; }
static const char *QUI(int id) { if (id >= 1000) return dl_qui(id); return REPLIQUES_FR[id].qui; }   /* les noms ne se traduisent pas */
/* durée d'une réplique : celle de sa voix enregistrée si elle existe (data/voix/fr|ln/NNN.raw), sinon d'après la longueur du texte */
static float duree_texte(const char *t) { float d = 0.9f + strlen(t) * 0.06f; return d < 2.2f ? 2.2f : d; }
static float jouer_voix(int id) {
	if (id >= 1000) return son_voix_fichier(dl_voix_de(id));
	char ch[48]; sprintf(ch, "data/voix/%s/%03d.raw", langue ? "ln" : "fr", id);
	return son_voix_fichier(ch);
}
/* ligne affichée en bas (sous-titre) : nom du personnage + texte coupé en deux lignes au besoin */
static int k12_ligne = -1; static float k12_ligne_t, k12_ligne_d;
static float k12_dire(int id) {
	float v = jouer_voix(id), d = duree_texte(T(id));
	if (v > 0 && v + 0.4f > d) d = v + 0.4f;
	k12_ligne = id; k12_ligne_t = 0; k12_ligne_d = d; sous_titre_t = 0;
	return d;
}
/* file des répliques dites en jeu (hors cinématique) */
static int k12_file[8], k12_nfile;
static void k12_dire_ensuite(int id) { if (k12_nfile < 8) k12_file[k12_nfile++] = id; }

/* ------------------------------------------------------------------ noms */
#define K12_NOMS 20   /* noms du jeu ; les places suivantes servent aux missions téléchargées */
static const char *k12_noms[K12_NOMS + 6] = {"", "Merveille", "Junior", "Grâce", "Sgt Makwala", "Joel", "Kalume", "Bahati", "Tshibangu", "Mwamba", "FARDC", "Espoir", "Lubuaku", "Ebembe", "Chafu", "Lemba", "Zobalazo", "Cne Ilunga", "Mbayo", "Le pêcheur"};
enum { N_AUCUN, N_MERVEILLE, N_JUNIOR, N_GRACE, N_MAKWALA, N_JOEL, N_KALUME, N_BAHATI, N_TSHIBANGU, N_MWAMBA, N_FARDC, N_ESPOIR, N_LUBUAKU, N_EBEMBE, N_CHAFU, N_LEMBA, N_ZOBALAZO, N_ILUNGA, N_MBAYO, N_PECHEUR };

/* ------------------------------------------------------------------ état général du scénario */
static int k12_etape, k12_etape_depart;     /* étape atteinte (= checkpoint) ; étape à restaurer au prochain peuplement */
static int k12_fini, k12_echec_prot;        /* mission réussie ; mission perdue (habitants protégés tués) */
static int k12_prot_morts, k12_prot_max = 3;
static int k12_obj = -1;                    /* réplique de l'objectif courant (R_..._OBJ) */
static float k12_minuteur = -1;             /* compte à rebours affiché avec l'objectif (s), < 0 = aucun */
static float k12_t, k12_tp;                 /* temps de mission, temps dans l'étape */
static int k12_sans_ak;                     /* mission 01 : Patrick n'a que sa machette */
static int k12_ak_pose; static float k12_ak_x, k12_ak_z;   /* AK tombé à ramasser */
static float k12_echo_t, k12_echo_cd; static float k12_echo_x, k12_echo_z;   /* tirs qui s'éloignent */
static const char *k12_echec_txt;           /* raison affichée quand la mission est perdue (0 : les familles) */
static void camp_dessiner(float ex, float ez); static void portes_hud(void);
static int k12_enchainer;                   /* mission terminée sans écran de victoire (05 -> 06) */
static int ennemi_explose;                  /* l'explosion en cours vient d'un obus ennemi (les habitants touchés ne sont pas comptés à Patrick) */
static float k12_ralenti = 1;               /* dans la rivière */
static int k12_volant;                      /* 24/12 : Patrick conduit le camion (mission6.c) */
static void volant_degats(float d); static void m6_corde_dessiner(void); static void ami_choc(Perso *p);
static int k12_rail = 0;                    /* Patrick est sur le plateau du camion (engin k12_rail - 1) */
static float k12_but_x, k12_but_z, k12_but_r;   /* v1.5 : but affiché à l'écran (losange et distance), rayon 0 = aucun */
static void k12_but(float x, float z, float r) { k12_but_x = x; k12_but_z = z; k12_but_r = r; }
static int but_actif(void);   /* un but est posé et Patrick n'y est pas encore */
static int k12_bidon; static float k12_bidon_x, k12_bidon_z;   /* mission 08 : bidon d'eau posé au sol */
static int k12_compte, k12_compte_max;      /* 26/12 : compteur affiché avec l'objectif (0 = aucun) */
static void b_hud(void); static void b_dessiner(float ex, float ez, float dx, float dz);   /* bataille.c */
static float k12_noir_fin;                  /* fondu au noir en fin de mission */

/* ------------------------------------------------------------------ fil d'Ariane de Patrick (pour ceux qui le suivent) */
#define FIL 48
static float fil_x[FIL], fil_z[FIL]; static int fil_n, fil_i;
static void fil_reset(void) { fil_n = 0; fil_i = 0; }
static void fil_maj(void) {
	int j = (fil_i + FIL - 1) % FIL;
	if (fil_n) { float dx = patrick->x - fil_x[j], dz = patrick->z - fil_z[j]; if (dx * dx + dz * dz < 1.0f) return; }
	fil_x[fil_i] = patrick->x; fil_z[fil_i] = patrick->z; fil_i = (fil_i + 1) % FIL; if (fil_n < FIL) fil_n++;
}
static void fil_point(int k, float *x, float *z) {   /* k mètres (environ) derrière Patrick */
	if (k >= fil_n) k = fil_n - 1;
	if (k < 0) { *x = patrick->x; *z = patrick->z; return; }
	int j = (fil_i + FIL - 1 - k) % FIL; *x = fil_x[j]; *z = fil_z[j];
}

/* ------------------------------------------------------------------ clips selon le type */
static int c_att(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].attente : p->type == T_PATRICK ? cs_patrick.arme : p->type == T_FARDC ? cs_fardc.arme : cs_ennemi(p)->arme; }
static int c_mar(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].marche : p->type == T_PATRICK ? cs_patrick.marche : p->type == T_FARDC ? cs_fardc.marche : cs_ennemi(p)->marche; }
static int c_cou(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].course : p->type == T_PATRICK ? cs_patrick.course : p->type == T_FARDC ? cs_fardc.course : cs_ennemi(p)->course; }
static int c_peur(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].peur : c_att(p); }
static inline int c_tir(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].peur : p->type == T_PATRICK ? cs_patrick.tir : p->type == T_FARDC ? cs_fardc.tir : cs_ennemi(p)->tir; }
static inline int c_pan(const Perso *p) { return p->type == T_CIVIL ? cc[(int)p->vit].panique : c_cou(p); }

static Modele mod_b_fardc, mod_b_fardc_loin, mod_b_tech, mod_b_camion, mod_b_camion23, mod_b_helico, mod_b_tech23, mod_b_mi24, mod_b_blinde; static int b_tech23_ok, b_mi24_ok, b_blinde_ok, b_clip_tech23, b_clip_mi24, b_clip_blinde;   /* 26/12, soir : bataille.c : chargés pour la mission 19, rendus après */
static int b_pro, b_tech_ok, b_camion_ok, b_camion23_ok, b_helico_ok, b_clip_tech, b_clip_cam, b_clip_cam23, b_clip_vol;
/* 27/12 : allure d'un soldat FARDC : tirée au sort, ou toujours la même pour ceux qui ont un nom (kivunda2012.c, k12_fardc) */
static Modele *fardc_modele(const Perso *p) { return so_ok ? &so[p->k_tenue % SO_M23][0][0] : b_pro ? &mod_b_fardc : fardc_ok ? &mod_fardc : &mod_m23; }
/* ------------------------------------------------------------------ personnages : création, retrait */
#define CORPS_MAX 10
static Perso *k12_nouveau(int type, float x, float z, float a) {
	Perso *p = 0;
	for (int i = 0; i < nb_persos; i++) if (persos[i].etat == E_MORT && persos[i].x > 4000 && &persos[i] != patrick) { p = &persos[i]; break; }   /* place libérée */
	if (!p && type == T_M23) {   /* 24/12 : au plus CORPS_MAX combattants morts au sol : le plus ancien laisse sa place (chaque corps coûte autant qu'un vivant) */
		int n = 0; Perso *v = 0;
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat != E_MORT || q->k_mont || q->x > 4000) continue; n++; float dx = q->x - patrick->x, dz = q->z - patrick->z; if (dx * dx + dz * dz > 10 * 10 && (!v || q->sang_t > v->sang_t)) v = q; }
		if (n >= CORPS_MAX) p = v;
	}
	if (!p && nb_persos < MAX_PERSOS) p = &persos[nb_persos++];
	if (!p) {   /* plus de place : on réutilise le corps le plus éloigné de Patrick */
		float dm = type == T_M23 ? 60 * 60 : 0;   /* 24/12 : un personnage de l'histoire a toujours sa place (mission 12 : Zobalazo n'apparaissait pas quand 48 places étaient prises) */
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->etat != E_MORT || q == patrick) continue; float dx = q->x - patrick->x, dz = q->z - patrick->z; if (dx * dx + dz * dz > dm) { dm = dx * dx + dz * dz; p = q; } }
		if (!p) return 0;
	}
	memset(p, 0, sizeof *p);
	p->type = type; p->x = p->ox = p->bx = x; p->z = p->oz = p->bz = z; p->a = a; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z);
	p->t = alea() * 3.0f; p->k_ci = -2;
	if (type == T_M23) { tenue_tirer(p); p->m = m23_modele(p, 0); p->pv = DIF->pv; p->clip = cs_m23.arme; m23_restants++; nb_m23_total++; }
	else if (type == T_FARDC) { if (so_ok) p->k_tenue = so_allure_fardc(); p->m = fardc_modele(p); p->pv = 100; p->clip = cs_fardc.arme; }
	p->clip_ant = p->clip;
	return p;
}
static Perso *k12_civil(int modele, float x, float z, float a, int prot) {   /* modele : 0 homme, 1 femme, 2 garçon, 3 vendeuse, 4 fillette */
	Perso *p = k12_nouveau(T_CIVIL, x, z, a); if (!p) return 0;
	if (modele >= nb_mod_civ) modele = modele == 4 && nb_mod_civ > 2 ? 2 : 0;
	p->m = &mod_civ[modele]; p->vit = modele; p->pv = 40; p->clip = p->clip_ant = cc[modele].attente; p->k_prot = prot; enfant_varier(p, modele);
	return p;
}
static Perso *k12_m23(float x, float z, float a, int alerte) {
	Perso *p = k12_nouveau(T_M23, x, z, a); if (!p) return 0;
	if (alerte) { p->etat = E_ALERTE; p->abri = 2; p->minuterie = 1 + alea() * 2; }
	return p;
}
/* 27/12 : un compagnon garde la même tête d'une mission à l'autre : 0 béret noir, 1 béret bleu, 2 casquette (-1 : au hasard) */
static const signed char ALLURE_NOM[K12_NOMS] = {[N_AUCUN] = -1, [N_FARDC] = -1, [N_MAKWALA] = 0, [N_JOEL] = 2, [N_KALUME] = 1, [N_BAHATI] = 2, [N_TSHIBANGU] = 1, [N_MWAMBA] = 0, [N_LUBUAKU] = 2, [N_EBEMBE] = 1, [N_CHAFU] = 2, [N_LEMBA] = 0, [N_ZOBALAZO] = 1, [N_ILUNGA] = 0, [N_MBAYO] = 2};
static Perso *k12_fardc(float x, float z, float a, int nom, int invuln) {
	Perso *p = k12_nouveau(T_FARDC, x, z, a); if (!p) return 0;
	p->k_nom = nom; p->k_invuln = invuln;
	if (so_ok && nom > 0 && nom < K12_NOMS && ALLURE_NOM[nom] >= 0) { p->k_tenue = ALLURE_NOM[nom]; p->m = fardc_modele(p); }
	return p;
}
static void k12_retirer(Perso *p) {   /* sort de la scène sans mourir à l'écran (on n'affiche pas les morts des soldats qui restent) */
	if (!p || p == patrick) return;
	if (p->type == T_M23 && p->etat != E_MORT) m23_restants--;
	p->etat = E_MORT; p->x = p->z = 5000; p->sang_t = 99; p->rafale = -1; p->k_suit = 0; p->k_prot = 0; p->k_vise = 0;
}
static Perso *k12_nomme(int nom) { for (int i = 0; i < nb_persos; i++) if (persos[i].k_nom == nom && persos[i].x < 4000) return &persos[i]; return 0; }
static int k12_m23_vivants(void) { int n = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) n++; return n; }
static void k12_suivre(Perso *p, int rang) { if (!p) return; p->k_suit = rang; if (p->type == T_CIVIL) p->etat = E_SUIT; }

/* pilotage par la cinématique : aller à un point (vitesse en m/s), puis tenir un clip */
static void scr_aller(Perso *p, float x, float z, float v) {
	if (!p) return;
	p->etat = E_SCRIPT; p->bx = x; p->bz = z; p->k_sv = v; p->k_sclip = v > 3.0f ? c_cou(p) : c_mar(p); p->k_sfin = c_att(p); p->k_mont = 0;
}
static void scr_tenir(Perso *p, int clip) { if (!p) return; p->etat = E_SCRIPT; p->bx = p->x; p->bz = p->z; p->k_sv = 0; p->k_sfin = clip; p->k_sclip = clip; }
static void scr_regarder(Perso *p, float x, float z) { if (p) p->a = angle_vers(x - p->x, z - p->z); }

/* ------------------------------------------------------------------ engins : char, camion, motos */
enum { EN_CHAR, EN_CAMION, EN_MOTO, EN_JEEP, EN_PICKUP, EN_BARQUE, EN_HELICO };   /* v1.5 : 4x4 des FARDC, pick-up à mitrailleuse du M23 */
typedef struct { int type, actif, detruit, pv; float x, y, z, a, tr, v, s, lat, roul, tir_cd, t, chute; int chemin; float roue; int boucle, seul, rafale, tireur, boite; int role, ph, coups; float pt, cote, choc; } Engin;   /* role, ph... : convoi.c */
/* roue : tours de roue parcourus ; boucle : chemin fermé (motos qui tournent autour d'un point) ; seul : moto garée sans pilote ; tireur : personnage à la mitrailleuse + 1 */
#define MAX_ENGINS 22
static Engin engins[MAX_ENGINS];
static Engin *b_emi24, *b_eblinde;   /* bataille.c : hélicoptère d'attaque et blindé à roues */
static Modele mod_camion_m23; static int cm23_ok;   /* 24/12 : camion du M23 (convoi.c) */
static Modele mod_char, mod_tourelle, mod_camion, mod_moto, mod_honda, mod_pilote, mod_jeep, mod_pickup, mod_mitr, mod_barque; static int barque_ok;
static int honda_ok, jeep_ok, pickup_ok, clip_h_r, clip_h_c, clip_p_r, clip_p_c, clip_j_r, clip_pk_r, clip_cam_r;   /* v1.5 : Honda de l'APK (machine et pilote séparés), véhicules libres ; tous facultatifs */
static int char_ok, tourelle_ok, camion_ok, moto_ok, clip_moto_r = 0, clip_moto_c = -1;   /* clip_moto_c : « Chute » (moto et pilote tombent), -1 si absent */
/* chemins (routes) : points (x, z) ; positions le long du chemin par abscisse curviligne */
#define CHEMIN_MAX 280   /* la route de la forêt (mission 6) : un point tous les 6 m */
typedef struct { int n; float p[CHEMIN_MAX][2]; float l[CHEMIN_MAX]; } Chemin;
static Chemin chemins[4];
static void chemin_def(int k, int n, const float (*p)[2]) {
	Chemin *c = &chemins[k]; c->n = n; c->l[0] = 0;
	for (int i = 0; i < n; i++) { c->p[i][0] = p[i][0]; c->p[i][1] = p[i][1]; if (i) { float dx = p[i][0] - p[i - 1][0], dz = p[i][1] - p[i - 1][1]; c->l[i] = c->l[i - 1] + sqrtf(dx * dx + dz * dz); } }
}
static float chemin_long(int k) { return chemins[k].l[chemins[k].n - 1]; }
static void chemin_pos(int k, float s, float *x, float *z, float *a) {
	Chemin *c = &chemins[k]; int i = 1;
	if (s < 0) s = 0; if (s > c->l[c->n - 1]) s = c->l[c->n - 1];
	if (c->n > 20) { int b = c->n - 1; while (i < b) { int m = (i + b) / 2; if (c->l[m] < s) i = m + 1; else b = m; } } else while (i < c->n - 1 && c->l[i] < s) i++;
	float u = (s - c->l[i - 1]) / (c->l[i] - c->l[i - 1] + 1e-4f);
	float dx = c->p[i][0] - c->p[i - 1][0], dz = c->p[i][1] - c->p[i - 1][1];
	*x = c->p[i - 1][0] + dx * u; *z = c->p[i - 1][1] + dz * u;
	{   /* cap lissé : mélange avec le segment suivant près du virage */
		float a0 = atan2f(dx, dz);
		if (i < c->n - 1 && u > 0.7f) { float a1 = atan2f(c->p[i + 1][0] - c->p[i][0], c->p[i + 1][1] - c->p[i][1]); a0 += ecart_angle(a0, a1) * (u - 0.7f) / 0.6f; }
		if (i > 1 && u < 0.3f) { float am = atan2f(c->p[i - 1][0] - c->p[i - 2][0], c->p[i - 1][1] - c->p[i - 2][1]); a0 += ecart_angle(a0, am) * (0.3f - u) / 0.6f; }
		*a = a0;
	}
}
static Engin *k12_engin(int type, float x, float z, float a) {
	for (int i = 0; i < MAX_ENGINS; i++) if (!engins[i].actif) {
		Engin *e = &engins[i]; memset(e, 0, sizeof *e); e->type = type; e->actif = 1; e->x = x; e->z = z; e->a = a; e->y = monde_sol(x, z);
		e->pv = type == EN_HELICO ? 9999 : type == EN_MOTO ? 60 : type == EN_PICKUP ? 520 : 1000; e->chemin = -1; return e;
	}
	return 0;
}
static int engin_num(const Engin *e) { return (int)(e - engins); }
/* place un personnage sur le plateau d'un engin (repère local : x à droite, z vers l'avant) */
static void monter(Perso *p, Engin *e, float lx, float lz) { if (!p || !e) return; p->etat = E_SCRIPT; p->k_mont = engin_num(e) + 1; p->k_mx = lx; p->k_mz = lz; p->k_ma = 3.14159f; p->k_sv = 0; p->k_sfin = c_att(p); }
/* 27/12 (dev : « les armes bien tenues ») : le tireur du pick-up tient les deux poignées de la mitrailleuse, au lieu de garder son fusil devant lui */
static int cine_actif;
static void servir_mitr(Perso *g, const Engin *e) {
	if (!so_ok || !g || !e) return; if (!so_mains_nues(g->m)) g->m = so_mains(g->m, 1);
	g->k_mx = -sinf(e->tr) * 0.62f; g->k_mz = -0.85f - cosf(e->tr) * 0.62f; g->k_ma = e->tr;
	const int cote = fabsf(sinf(e->tr)) > (g->k_sfin == so_mitr[1][0] || g->k_sfin == so_mitr[1][1] ? 0.45f : 0.60f); g->k_sfin = so_mitr[cote][e->rafale > 0 && e->tir_cd < 0.2f && !cine_actif];   /* sur le côté, il se colle aux poignées : la benne est étroite */
}
static void engin_local(const Engin *e, float lx, float lz, float *x, float *z) { float c = cosf(e->a), s = sinf(e->a); *x = e->x + lz * s + lx * c; *z = e->z + lz * c - lx * s; }
#define PLATEAU_Y 1.3f
#define PICKUP_Y 1.05f
static float plateau_y(const Engin *e) { return e->type == EN_PICKUP ? PICKUP_Y : e->type == EN_BARQUE ? 0.32f : e->type == EN_HELICO ? 0.80f : PLATEAU_Y; }

/* ------------------------------------------------------------------ cinématiques */
typedef struct { int rep; float duree; void (*fn)(float t, float T, int debut); } Plan;
static const Plan *cine_plans; static int cine_n, cine_i, cine_actif; static float cine_t, cine_T, cine_prec;
static void (*cine_fin_fn)(void);
static float cine_e[3], cine_c[3]; static float cine_noir, cine_bandes;
static void cine_cam(float ex, float ey, float ez, float cx, float cy, float cz) { cine_e[0] = ex; cine_e[1] = ey; cine_e[2] = ez; cine_c[0] = cx; cine_c[1] = cy; cine_c[2] = cz; }
/* caméra au-dessus du sol : hauteurs données par rapport au sol sous chaque point */
static void cine_cam_sol(float ex, float hy, float ez, float cx, float ch, float cz) { cine_cam(ex, monde_sol(ex, ez) + hy, ez, cx, monde_sol(cx, cz) + ch, cz); }
static float lisse(float u) { if (u < 0) u = 0; if (u > 1) u = 1; return u * u * (3 - 2 * u); }
static void cine_cam_de(float u, const float a[6], const float b[6]) {   /* interpolation de deux caméras (hauteurs au-dessus du sol) */
	float k = lisse(u), e[6]; for (int i = 0; i < 6; i++) e[i] = a[i] + (b[i] - a[i]) * k;
	cine_cam_sol(e[0], e[1], e[2], e[3], e[4], e[5]);
}
#define EV(x) (cine_prec < (x) && t >= (x))
/* 28/12 : aucune herbe collée à l'objectif, ni devant le personnage filmé près du sol (cine_place : x, z, rayon ; 0 = rien de plus) */
static float cine_place[3];
static void cine_degager(int nouveau) {
	static float cx, cz; const float dx = cine_e[0] - cx, dz = cine_e[2] - cz; if (!nouveau && dx * dx + dz * dz < 0.7f * 0.7f) return;
	cx = cine_e[0]; cz = cine_e[2]; const float d[2][3] = {{cx, cz, cine_e[1] - monde_sol(cx, cz) < 2.6f ? 1.4f : 0}, {cine_place[0], cine_place[1], cine_place[2]}}; monde_plantes_ecarter(d, 2);
}
static void cine_plan_debut(void) {
	const Plan *p = &cine_plans[cine_i];
	cine_T = p->duree; cine_t = 0; cine_prec = -1;
	if (p->rep >= 0) { float d = k12_dire(p->rep); if (d > cine_T) cine_T = d; } else { k12_ligne = -1; }
	if (p->fn) p->fn(0, cine_T, 1);
	cine_degager(1);
}
static void cine_lancer(const Plan *p, int n, void (*fin)(void)) {
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC && persos[i].etat != E_MORT) { persos[i].k_terre = 0; persos[i].k_degats = 0; }   /* tous debout pour la scène */
	cine_plans = p; cine_n = n; cine_i = 0; cine_actif = 1; cine_fin_fn = fin; cine_noir = 0; cine_bandes = 0;
	patrick->k_invuln = 1; cible = -1; en_raf = 0; son_arreter(SON_RAFALE); recharge_t = 0;
	if (patrick->etat != E_MORT) { patrick->etat = E_SCRIPT; patrick->bx = patrick->x; patrick->bz = patrick->z; patrick->k_sv = 0; patrick->k_sfin = patrick->k_sclip = cs_patrick.arme; }
	cine_cam(cam_x, cam_y, cam_z, cam_x + sinf(patrick->a), cam_y, cam_z + cosf(patrick->a));
	cine_plan_debut();
}
static void cine_terminer(void) {
	cine_actif = 0; k12_ligne = -1; son_voix_stop(); cine_noir = 0; cine_place[2] = 0; monde_plantes_remettre();
	patrick->k_invuln = 0;
	if (patrick->etat == E_SCRIPT) { if (!patrick->k_mont) patrick->etat = E_CALME; else patrick->etat = E_CALME; }
	tangage = 0;
	if (cine_fin_fn) cine_fin_fn();
}
static void cine_maj(float dt, u32 appuye) {
	if (!cine_actif) return;
	if (cine_bandes < 1) cine_bandes += dt * 2.5f;
	if ((appuye & PSP_CTRL_START) && cine_t > 0.3f) {   /* passer : toutes les actions restantes ont lieu d'un coup */
		const Plan *p = &cine_plans[cine_i]; if (p->fn) { cine_prec = cine_t; p->fn(cine_T + 1, cine_T, 0); }
		for (cine_i++; cine_i < cine_n; cine_i++) { p = &cine_plans[cine_i]; cine_prec = -1; if (p->fn) { p->fn(0, p->duree, 1); p->fn(p->duree + 99, p->duree, 0); } }
		cine_terminer(); return;
	}
	cine_prec = cine_t; cine_t += dt;
	if ((appuye & PSP_CTRL_CROSS) && cine_t > 1.0f && k12_ligne >= 0) cine_t = cine_T;   /* X : réplique suivante */
	const Plan *p = &cine_plans[cine_i];
	if (p->fn) p->fn(cine_t, cine_T, 0);
	cine_degager(0);
	if (cine_t >= cine_T) {
		if (++cine_i >= cine_n) { cine_terminer(); return; }
		cine_plan_debut();
	}
}

/* ------------------------------------------------------------------ tirs des alliés et sur les engins */
static void k12_trace_son(float ax, float az, int pres) {
	float dx = ax - patrick->x, dz = az - patrick->z, d = sqrtf(dx * dx + dz * dz);
	float rx = -cosf(patrick->a), rz = sinf(patrick->a);
	son_jouer(d < 25 && pres ? SON_TIR : SON_TIR_LOIN, (1.0f - d / 120.0f) * (d < 25 ? 0.45f : 0.8f), -(dx * rx + dz * rz) / (d + 0.1f));
}
static void tir_fardc(Perso *p, Perso *c) {
	float bx, by, bz; bouche(p, &bx, &by, &bz);
	float dx = c->x - p->x, dz = c->z - p->z, d = sqrtf(dx * dx + dz * dz);
	float chance = (p->k_heros ? 0.62f : 0.34f) * (1.0f - d / 70.0f); if (chance < 0.06f) chance = 0.06f;   /* celui qui se sacrifie ne rate pas */
	float ex, ey, ez;
	if (alea() < chance) { blesser(c, 34, p->x, p->z); ex = c->x; ey = c->y + 1.2f; ez = c->z; if (d < 40 && alea() < 0.4f) impact(ex, ey, ez, 1); }
	else { ex = c->x + (alea() - 0.5f) * 3; ez = c->z + (alea() - 0.5f) * 3; ey = monde_sol(ex, ez) + 0.05f; if (alea() < 0.4f) impact(ex, ey, ez, 0); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa060c0a0);
	k12_trace_son(p->x, p->z, 1);
}
/* tir de Patrick : touche un engin dans l'axe ? (appelé quand aucun personnage n'est visé) ; 1 = touché, point d'impact rendu */
static int k12_tir_engin(float bx, float by, float bz, float *ex, float *ey, float *ez) {
	float cap = he_cap_tir(), fx = sinf(cap), fz = cosf(cap); int best = -1; float bd = 1e9f;
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif || e->detruit || e->role == 1 || e->type == EN_HELICO || (e->type == EN_CAMION && e->role != 2) || e->type == EN_JEEP || e->type == EN_BARQUE || e->seul) continue;
		float dx = e->x - bx, dz = e->z - bz, d = sqrtf(dx * dx + dz * dz); if (d > (camp.mission == 19 ? 130 : 90) || d < 0.5f) continue;
		float cs = (dx * fx + dz * fz) / d, larg = e->type == EN_CHAR ? 3.2f : e->type == EN_PICKUP ? 1.7f : e->type == EN_CAMION ? 1.9f : 1.3f;
		if (cs < 0 || sqrtf(1 - cs * cs) * d > larg + d * 0.03f) continue;
		if (d < bd) { bd = d; best = i; }
	}
	if (best < 0) return 0;
	Engin *e = &engins[best];
	*ex = e->x + (alea() - 0.5f) * 0.6f; *ez = e->z + (alea() - 0.5f) * 0.6f; *ey = e->y + (e->type == EN_CHAR ? 1.4f : 0.9f) + (alea() - 0.5f) * 0.4f;
	if (e->type == EN_CHAR) {
		static float dernier = -10; if (temps_scene - dernier > 6) { dernier = temps_scene; annoncer(T(R_M3_OBJ2), 2.5f); }
		impact(*ex, *ey, *ez, 0); son_jouer(SON_IMPACT, 0.6f, 0);
		return 1;
	}
	if (e->type == EN_PICKUP || e->type == EN_CAMION) { e->pv -= tir_degats; marque_touche = 0.15f; impact(*ex, *ey, *ez, 0); son_jouer(SON_IMPACT, 0.4f, 0); return 1; }   /* tôle : étincelles */
	if (alea() < (cible >= 0 ? 0.5f : 0.6f)) { e->pv -= tir_degats; marque_touche = 0.15f; impact(*ex, *ey, *ez, 1); }
	return 1;
}

/* ------------------------------------------------------------------ IA : soldats FARDC alliés, habitants qui suivent, personnages pilotés */
static void maj_script(Perso *p, float dt) {
	p->t += dt;
	if (p->k_mont) {
		Engin *e = &engins[p->k_mont - 1];
		float x, z; engin_local(e, p->k_mx, p->k_mz, &x, &z); p->x = x; p->z = z; p->y = e->y + plateau_y(e) - (p->type != T_CIVIL ? 0 : camp.mission == 6 || camp.mission == 16 ? 0.22f : e->type == EN_BARQUE ? 0.30f : 0.45f); p->a = e->a + p->k_ma;   /* les enfants sont assis (jambes cachées par le plancher) */
		jouer(p, p->k_sfin); return;
	}
	if (p->type == T_M23 && p->acc > 0) p->acc -= 3 * dt;
	float dx = p->bx - p->x, dz = p->bz - p->z, d = sqrtf(dx * dx + dz * dz);
	if (d > 0.35f && p->k_sv > 0) {
		tourner_vers(p, angle_vers(dx, dz), 6, dt);
		float v = p->k_sv; if (d < 1) v *= d;
		p->x += sinf(p->a) * v * dt; p->z += cosf(p->a) * v * dt;
		monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z);
		jouer(p, p->k_sclip);
	} else jouer(p, p->k_sfin);
}
static void k12_mort_monte(Perso *p) {   /* mort sur un engin : le corps reste sur le plateau */
	Engin *e = &engins[p->k_mont - 1]; float x, z; engin_local(e, p->k_mx * 0.3f, p->k_mz, &x, &z); p->x = x; p->z = z; p->y = e->y + plateau_y(e);
}
static Perso *m23_proche(float x, float z, float dmax, int vue_requise, float y0) {
	Perso *b = 0; float bd = dmax * dmax;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue;
		float dx = q->x - x, dz = q->z - z, d2 = dx * dx + dz * dz; if (d2 > bd) continue;
		if (vue_requise && !monde_vue_libre(x, y0, z, q->x, q->y + 1.3f - 0.5f * q->acc, q->z)) continue;
		bd = d2; b = q;
	}
	return b;
}
static void suivre_pas(Perso *p, float dt, float tx, float tz, int en_combat) {
	float dx = tx - p->x, dz = tz - p->z, d = sqrtf(dx * dx + dz * dz);
	float pd = sqrtf((patrick->x - p->x) * (patrick->x - p->x) + (patrick->z - p->z) * (patrick->z - p->z));
	if (d > 0.8f && pd > 1.8f) {
		float v = d > 7 ? 4.6f : d > 3 ? 3.0f : 1.5f;
		tourner_vers(p, angle_vers(dx, dz), 6, dt);
		float ox = p->x, oz = p->z;
		p->x += sinf(p->a) * v * dt; p->z += cosf(p->a) * v * dt;
		monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z);
		if (k12_ralenti < 1 && p->y > -999) p->y -= 0.0f;
		if ((p->x - ox) * (p->x - ox) + (p->z - oz) * (p->z - oz) < 1e-5f) p->a += dt * 4;   /* coincé : on contourne */
		jouer(p, v > 3.5f ? c_cou(p) : c_mar(p));
	} else {
		if (p->type == T_CIVIL) jouer(p, en_combat ? c_peur(p) : c_att(p));
		else jouer(p, c_att(p));
	}
}
static int combat_proche(float x, float z) { return m23_proche(x, z, 35, 0, 0) != 0; }
static void maj_civil_k12(Perso *p, float dt) {   /* états E_SUIT et E_ABRI ; renvoie après avoir géré */
	p->t += dt;
	if (p->etat == E_SUIT) {
		float tx, tz; fil_point(2 + p->k_suit * 2, &tx, &tz);
		tx += ((p->k_suit % 3) - 1) * 0.9f; tz += ((p->k_suit % 2) ? 0.6f : -0.6f);
		suivre_pas(p, dt, tx, tz, combat_proche(p->x, p->z));
		/* coincé derrière un mur pendant que Patrick s'éloigne : au bout de 12 s il réapparaît dans la file, sinon l'escorte ne finit jamais (vu en mission 14) */
		float ex = patrick->x - p->x, ez = patrick->z - p->z; if (ex * ex + ez * ez < 30 * 30) p->k_perdu = 0;
		else if ((p->k_perdu += dt) > 12) { p->k_perdu = 0; p->x = tx; p->z = tz; p->y = monde_sol(tx, tz); }
		return;
	}
	/* E_ABRI : court se cacher au point (bx, bz), puis reste accroupi, terrifié */
	float dx = p->bx - p->x, dz = p->bz - p->z, d = sqrtf(dx * dx + dz * dz);
	if (d > 0.6f) {
		tourner_vers(p, angle_vers(dx, dz), 6, dt);
		p->x += sinf(p->a) * 4.2f * dt; p->z += cosf(p->a) * 4.2f * dt;
		monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z);
		jouer(p, c_cou(p));
	} else { tourner_vers(p, p->cote, 4, dt); jouer(p, c_peur(p)); }   /* cote : direction regardée une fois caché */
}
static void maj_fardc(Perso *p, float dt) {
	p->t += dt;
	if (p->etat == E_MORT) return;
	if (p->k_terre > 0) { jouer(p, cs_fardc.mort); return; }   /* à terre : il attend Patrick */
	if (p->touche > 0) { p->touche -= dt; jouer(p, cs_fardc.touche); return; }
	p->k_ct -= dt;
	Perso *c = (p->k_ci >= 0 && p->k_ci < nb_persos) ? &persos[p->k_ci] : 0;
	if (c && (c->etat == E_MORT || c->type != T_M23)) c = 0;
	if (p->k_ct <= 0) { p->k_ct = 0.5f + alea() * 0.3f; c = m23_proche(p->x, p->z, 55, 1, p->y + 1.5f); p->k_ci = c ? (int)(c - persos) : -1; }
	if (c) {
		float dx = c->x - p->x, dz = c->z - p->z;
		tourner_vers(p, angle_vers(dx, dz), 5.0f, dt);
		p->tir_cd -= dt;
		if (p->tir_cd <= 0) {
			if (p->rafale <= 0) p->rafale = 2 + rand() % 3;
			tir_fardc(p, c); p->rafale--;
			p->tir_cd = p->rafale > 0 ? 0.13f : 0.8f + alea() * 1.2f;
		}
		jouer(p, cs_fardc.tir);
		return;
	}
	if (p->k_suit) {
		float tx, tz; fil_point(3 + p->k_suit * 2, &tx, &tz);
		tx += (p->k_suit & 1 ? 1.6f : -1.6f);
		suivre_pas(p, dt, tx, tz, 0);
		return;
	}
	/* tient sa position (ox, oz) */
	float dx = p->ox - p->x, dz = p->oz - p->z, d = sqrtf(dx * dx + dz * dz);
	if (d > 1.0f) {
		tourner_vers(p, angle_vers(dx, dz), 5, dt);
		p->x += sinf(p->a) * 4.0f * dt; p->z += cosf(p->a) * 4.0f * dt; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z);
		jouer(p, cs_fardc.course);
	} else { tourner_vers(p, p->bx, 1.5f, dt); jouer(p, cs_fardc.arme); }   /* bx : direction surveillée */
}

#define LAC_Y 11.8f            /* v1.6 : niveau du lac (mission 13) ; la carte descend sous ce niveau au sud de z = 78 */
static int k12_lac; static float lac_z0 = 56, lac_clair = 1;   /* rive nord de la nappe d'eau ; clarté (nuit) */
/* ------------------------------------------------------------------ engins : mise à jour */
static void obus(Engin *e, float tx, float tz) {
	float c = cosf(e->a + e->tr), s = sinf(e->a + e->tr);
	float bx = e->x + s * 5.0f, bz = e->z + c * 5.0f, by = e->y + 2.0f;
	float ty = monde_sol(tx, tz) + 0.3f;
	ajouter_trace(bx, by, bz, tx, ty, tz, 0xe060d0ff);
	for (int k = 0; k < 2; k++) impact(bx, by, bz, 0);
	ennemi_explose = 1; exploser(tx, ty, tz); ennemi_explose = 0;
	secousse = secousse < 0.6f ? 0.6f : secousse;
}
static int k12_calme(void) { return en_ligne || (K12(camp.mission) && m23_restants <= 0); }   /* v1.5 : aucun ennemi en vie : ni conseils de couvert, ni voix de combat */
static int engin_ennemi(const Engin *g) { return g->actif && !g->detruit && !g->seul && g->role != 1 && (g->role == 2 || g->type == EN_MOTO || g->type == EN_PICKUP || g->type == EN_CHAR); }   /* véhicules du M23 */
static int moto_vivantes(void) { int n = 0; for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && !engins[i].detruit && !engins[i].seul) n++; return n; }
static int motos_abattues;
/* souffle d'une explosion sur les engins légers (grenade de Patrick : appelé par exploser) */
static void k12_souffle(float x, float z) {
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif || e->detruit || e->seul || e->role == 1 || (e->type != EN_MOTO && e->type != EN_PICKUP && e->role != 2)) continue;
		float dx = e->x - x, dz = e->z - z, d = sqrtf(dx * dx + dz * dz); if (d < souffle_r) e->pv -= (int)(420 * souffle_d / 160 * (1 - d / (souffle_r + 2)));
	}
}
/* pick-up du M23 : suit son chemin, s'arrête au bout ; le tireur arrose Patrick par rafales tant qu'il est vivant */
static void maj_pickup(Engin *e, float dt) {
	if (e->detruit) return;
	Perso *g = e->tireur ? &persos[e->tireur - 1] : 0; if (g && g->etat == E_MORT) g = 0;
	if (e->pv <= 0) {
		e->detruit = 1; e->v = 0; if (g) blesser(g, 999, patrick->x, patrick->z);
		ennemi_explose = 1; exploser(e->x, e->y + 0.6f, e->z); ennemi_explose = 0; feu_ajouter(e->x, e->y + 0.9f, e->z, 1.2f, 2.4f); return;
	}
	if (e->chemin >= 0) {
		e->s += e->v * dt; e->roue += e->v * dt / 2.5f;
		float reste = chemin_long(e->chemin) - e->s; if (reste < 12 && e->v > 1.2f) e->v -= 5 * dt;
		if (reste <= 0.1f) { e->v = 0; e->chemin = -1; }
		else { float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a); e->x = x; e->z = z; e->a += ecart_angle(e->a, a) * (dt * 3 > 1 ? 1 : dt * 3); }
	}
	e->y = monde_sol(e->x, e->z) + (e->v > 0.5f ? sinf(e->t * 12) * 0.02f : 0);
	if (!g) return;
	/* la mitrailleuse tourne vers Patrick ; le tireur reste derrière elle */
	float voulu = angle_vers(patrick->x - e->x, patrick->z - e->z) - e->a, d = ecart_angle(e->tr, voulu), m = 1.6f * dt;
	e->tr += d > m ? m : d < -m ? -m : d;
	g->k_mx = -sinf(e->tr) * 0.62f; g->k_mz = -0.85f - cosf(e->tr) * 0.62f; g->k_ma = e->tr; if (!so_ok) g->k_sfin = cs_m23.tir; servir_mitr(g, e);
	if (cine_actif || fabsf(d) > 0.12f) return;
	float dx = patrick->x - e->x, dz = patrick->z - e->z, dist = sqrtf(dx * dx + dz * dz); if (dist > 75) return;
	e->tir_cd -= dt; if (e->tir_cd > 0) return;
	if (e->rafale <= 0) e->rafale = 7 + rand() % 5;
	e->rafale--; e->tir_cd = e->rafale > 0 ? 0.11f : 1.6f + alea() * 1.4f;
	float ga = e->a + e->tr, px, pz; engin_local(e, 0, -0.85f, &px, &pz);
	float bx = px + sinf(ga) * 1.35f, bz = pz + cosf(ga) * 1.35f, by = e->y + PICKUP_Y + 1.15f, ex, ey, ez;
	int vu = monde_vue_libre(bx, by, bz, patrick->x, patrick->y + cible_y, patrick->z);
	if (vu && alea() < (couvert ? 0.05f : 0.13f)) { blesser(patrick, 5 + rand() % 4, e->x, e->z); dernier_coup = 0; flash_rouge = 0.35f; ex = patrick->x; ey = patrick->y + 1.1f; ez = patrick->z; son_jouer(SON_TOUCHE, 0.8f, 0); }
	else { ex = patrick->x + (alea() - 0.5f) * 3.5f; ez = patrick->z + (alea() - 0.5f) * 3.5f; ey = patrick->y + alea() * 1.8f; if (alea() < 0.4f) impact(ex, monde_sol(ex, ez) + 0.05f, ez, 0); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xc040a0ff); k12_trace_son(e->x, e->z, 1);
}
static void ambiance_engins(float dt); static int b_engin_maj(Engin *e, float dt);   /* bataille.c */
static void maj_engins(float dt) {
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif) continue;
		e->t += dt; if (camp.mission == 19 && b_engin_maj(e, dt)) continue;
		if (e->type == EN_PICKUP) { maj_pickup(e, dt); continue; }
		if (e->type == EN_BARQUE) {   /* v1.6 : flotte ; glisse le long de son chemin une fois partie */
			if (e->chemin >= 0) { e->s += e->v * dt; float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a); e->x = x; e->z = z; e->a += ecart_angle(e->a, a) * dt * 0.8f; }
			e->roul = sinf(e->t * 1.1f + i) * 0.035f; e->y = LAC_Y - 0.22f + sinf(e->t * 0.8f + i * 2) * 0.05f; continue;
		}
		if (e->type == EN_MOTO) {
			if (e->seul) continue;
			if (e->detruit) {   /* chute : la moto glisse, se couche, puis reste au sol */
				if (e->v > 0) { e->v -= 14 * dt; if (e->v < 0) e->v = 0; e->x += sinf(e->a) * e->v * dt; e->z += cosf(e->a) * e->v * dt; }
				if (e->roul < 1.45f) e->roul += dt * 3.5f;
				e->chute += dt;
				e->y = monde_sol(e->x, e->z); continue;
			}
			if (e->pv <= 0) {
				e->detruit = 1; motos_abattues++; m23_restants--; impact(e->x, e->y + 0.9f, e->z, 1); son_jouer(SON_IMPACT, 0.8f, 0);
				e->chute = 0;
				Perso *r = (honda_ok || (moto_ok && clip_moto_c >= 0)) ? 0 : k12_nouveau(T_M23, e->x + cosf(e->a) * 1.2f, e->z - sinf(e->a) * 1.2f, e->a); if (r) { m23_restants--; nb_m23_total--; blesser(r, 999, 0, 0); r->rafale = -1; r->t = 0; }
				continue;
			}
			/* suit le camion le long de la route, en zigzag, et tire sur Patrick */
			Engin *cam = 0; for (int k = 0; k < MAX_ENGINS; k++) if (engins[k].actif && engins[k].type == EN_CAMION && !engins[k].role && (engins[k].chemin == e->chemin || k12_volant) && !engins[k].detruit) cam = &engins[k];
			float cible_s = cam ? cam->s - 14 - (i % 3) * 7 : e->s + 10; if (k12_volant && cam && e->t > 4) cible_s = cam->s + ((i & 1) ? 7.0f : 3.0f) + sinf(e->t * 0.7f + i) * 6;   /* au volant : elles remontent à sa hauteur, on peut les écraser */
			float v = cam ? cam->v + (cible_s - e->s) * 0.6f : 9; if (v < 0) v = 0; if (v > 16) v = 16;
			e->v += (v - e->v) * (dt * 2 > 1 ? 1 : dt * 2);
			e->s += e->v * dt; e->roue += e->v * dt / 2.1f;
			if (e->boucle && e->s > chemin_long(e->chemin)) e->s -= chemin_long(e->chemin) - e->boucle;   /* chemin fermé : reprend à « boucle » mètres du départ */
			float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a);
			float lat = sinf(e->t * 0.9f + i * 1.7f) * 2.4f; if (k12_volant) lat = ((i & 1) ? 2.9f : -2.9f) + sinf(e->t * 0.9f + i * 1.7f) * 0.5f; e->lat = lat;
			e->x = x + cosf(a) * lat; e->z = z - sinf(a) * lat; { float na = a + cosf(e->t * 0.9f + i * 1.7f) * 0.15f; e->roul += (-ecart_angle(e->a, na) * 2.2f - e->roul) * (dt * 5 > 1 ? 1 : dt * 5); if (e->roul > 0.45f) e->roul = 0.45f; if (e->roul < -0.45f) e->roul = -0.45f; e->a = na; }   /* se penche dans les virages */ e->y = monde_sol(e->x, e->z);
			e->tir_cd -= dt;
			float dx = patrick->x - e->x, dz = patrick->z - e->z, d = sqrtf(dx * dx + dz * dz);
			if (e->tir_cd <= 0 && d < 40 && !cine_actif) {
				e->tir_cd = 1.2f + alea() * 1.6f;
				float bx = e->x + sinf(e->a) * 0.5f, bz = e->z + cosf(e->a) * 0.5f, by = e->y + 1.5f, ex, ey, ez;
				if (alea() < 0.17f) { blesser(patrick, 6 + rand() % 5, e->x, e->z); dernier_coup = 0; flash_rouge = 0.35f; ex = patrick->x; ey = patrick->y + 1.2f; ez = patrick->z; son_jouer(SON_TOUCHE, 0.8f, 0); }
				else { ex = patrick->x + (alea() - 0.5f) * 3; ez = patrick->z + (alea() - 0.5f) * 3; ey = patrick->y + alea() * 1.5f; if (alea() < 0.3f) son_jouer(SON_IMPACT, 0.5f, 0); }
				ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); k12_trace_son(e->x, e->z, 1);
			}
			continue;
		}
		if (e->type == EN_CAMION || e->type == EN_JEEP) {
			if (e->role || e->detruit || (k12_volant && !cine_actif) || (e->type == EN_CAMION && (camp.mission == 6 || camp.mission == 16) && e->chemin < 0)) continue;
			if (e->chemin >= 0) {
				e->s += e->v * dt; e->roue += e->v * dt / (e->type == EN_JEEP ? 2.3f : 3.45f);
				float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a);
				e->x = x; e->z = z; e->a += ecart_angle(e->a, a) * (dt * 3 > 1 ? 1 : dt * 3);
			}
			e->y = monde_sol(e->x, e->z) + (e->v > 0.5f ? sinf(e->t * 11) * 0.025f : 0);
			continue;
		}
		/* char */
		if (e->chemin >= 0 && e->v > 0) {
			e->s += e->v * dt;
			if (e->s >= chemin_long(e->chemin)) { e->s = chemin_long(e->chemin); e->v = 0; }
			float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a); e->x = x; e->z = z; e->a += ecart_angle(e->a, a) * (dt * 2 > 1 ? 1 : dt * 2);
			e->y = monde_sol(e->x, e->z);
		}
	}
}
/* v1.6 : poussière derrière les roues et bruit de moteur (un diesel et une moto au plus : les engins les plus proches de la caméra) */
static float oe[3], ov[3];   /* caméra de la dernière image (main.c) */
static void ambiance_engins(float dt) {
	static const unsigned int terre[CAMP_NB_MISSIONS + 1] = {0, 0x7090b4, 0x7090b4, 0x7090b4, 0x7090b4, 0x566c8c, 0x566c8c, 0x7090a4, 0x94b0c8, 0x566c8c, 0x94b0c8, 0x969a9e, 0x7090a4, 0xa8bcc8, 0x2c3440, 0x2c3440, 0x2c3440, 0x94b0c8, 0x6c7e8c, 0x5078b0};   /* couleur du sol de chaque mission (BVR) */
	static float reste[MAX_ENGINS]; float vol[2] = {0, 0}, pan[2] = {0, 0};
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif || e->detruit || e->type == EN_BARQUE || e->type == EN_HELICO || (e->type == EN_MOTO && e->seul)) continue;
		float qx = e->x - oe[0], qz = e->z - oe[2], d = sqrtf(qx * qx + qz * qz);
		float v = e->type == EN_CHAR ? (e->chemin >= 0 ? e->v : 0) : e->v;
		if (e->type == EN_PICKUP || e->type == EN_CAMION) {   /* 27/12 : dégâts progressifs : fumée claire sous 70 %, puis noire et plus épaisse, avec des étincelles, sous 35 % */
			static float pv_max[MAX_ENGINS], fume[MAX_ENGINS]; if (e->t < 0.2f || e->pv > pv_max[i]) pv_max[i] = e->pv;
			float k = pv_max[i] > 0 ? e->pv / pv_max[i] : 1;
			if (k < 0.70f && d < 90) {
				fume[i] += dt * (k < 0.35f ? 5.5f : 2.6f) * (d < 45 ? 1 : 0.6f);
				while (fume[i] >= 1) { fume[i] -= 1; float x, z, av = e->type == EN_CAMION ? 2.3f : 1.5f, h = e->type == EN_CAMION ? 1.7f : 1.05f; engin_local(e, (alea() - 0.5f) * 0.8f, av, &x, &z);
					feu_nuage(x, e->y + h, z, sinf(e->a) * v * 0.35f, 1.1f + alea() * 0.9f, cosf(e->a) * v * 0.35f, 0.30f, 1.5f + alea(), k < 0.35f ? 0x282a2c : 0x8c9094); }
			}
		}
		if (v > 2.0f && d < 60) {
			reste[i] += dt * (v > 10 ? 10 : v) * (e->type == EN_MOTO ? 0.55f : 1.0f);
			while (reste[i] >= 1) { reste[i] -= 1; float x, z, lx = e->type == EN_MOTO ? 0 : (rand() & 1) ? 0.85f : -0.85f; engin_local(e, lx, e->type == EN_CAMION ? -2.6f : e->type == EN_CHAR ? -3.0f : e->type == EN_MOTO ? -0.8f : -1.5f, &x, &z); feu_poussiere(x, monde_sol(x, z), z, sinf(e->a) * v * 0.25f, cosf(e->a) * v * 0.25f, terre[camp.mission <= CAMP_NB_MISSIONS ? camp.mission : 1]); }
		} else reste[i] = 0;
		int m = e->type == EN_MOTO; float g = v > 0.5f ? 0.30f + (v > 12 ? 12 : v) * 0.02f : e->type == EN_CAMION && e->chemin >= 0 ? 0.12f : 0; if (d < 1) d = 1;
		g *= d < 6 ? 1 : 6 / d; if (d > 70) g = 0;
		if (g > vol[m]) { vol[m] = g; float fx = ov[0] - oe[0], fz = ov[2] - oe[2], l = sqrtf(fx * fx + fz * fz) + 1e-4f; pan[m] = d < 3 ? 0 : (-qx * fz + qz * fx) / (l * d) * 0.8f; }
	}
	son_moteur(SON_MOTEUR_DIESEL, vol[0], pan[0]); son_moteur(SON_MOTEUR_MOTO, vol[1], pan[1]);
}
/* tourelle du char vers un point ; renvoie l'écart restant (rad) */
static float tourelle_vers(Engin *e, float x, float z, float vit, float dt) {
	float voulu = angle_vers(x - e->x, z - e->z) - e->a, d = ecart_angle(e->tr, voulu), m = vit * dt;
	e->tr += d > m ? m : d < -m ? -m : d;
	return fabsf(d);
}

/* ------------------------------------------------------------------ tirs qui s'éloignent (un soldat resté en arrière) */
static void k12_echo(float x, float z, float duree) { k12_echo_t = duree; k12_echo_x = x; k12_echo_z = z; k12_echo_cd = 0.3f; }
static void maj_echo(float dt) {
	if (k12_echo_t <= 0) return;
	k12_echo_t -= dt; k12_echo_cd -= dt;
	if (k12_echo_cd <= 0) {
		float dx = k12_echo_x - patrick->x, dz = k12_echo_z - patrick->z, d = sqrtf(dx * dx + dz * dz) + 25 + (14 - k12_echo_t) * 6;
		float rx = -cosf(patrick->a), rz = sinf(patrick->a), pan = -(dx * rx + dz * rz) / (sqrtf(dx * dx + dz * dz) + 0.1f);
		float vol = 0.7f * (k12_echo_t / 14.0f); if (vol > 0.02f) son_jouer(SON_TIR_LOIN, vol, pan);
		(void)d;
		k12_echo_cd = (alea() < 0.6f ? 0.12f : 0.7f + alea() * 1.4f) * (1.6f - k12_echo_t / 14.0f);
	}
}

/* ------------------------------------------------------------------ rivière (mission 07) : bande d'eau boueuse qui suit le relief */
#define RIV_Z (-74.0f)
#define RIV_L 5.0f
static int k12_riviere;
static float riv_centre(float x) { return RIV_Z + sinf(x * 0.035f) * 6.0f + sinf(x * 0.09f) * 2.0f; }
static int dans_riviere(float x, float z) { return k12_riviere && fabsf(z - riv_centre(x)) < RIV_L; }
static void dessiner_lac(float ex, float ez) {   /* v1.6 : nappe d'eau horizontale, coupée par le terrain (la rive se dessine toute seule) */
	if (!k12_lac) return;
	float t = temps_scene, x0 = floorf((ex - 130) / 10) * 10, z0 = floorf((ez - 130) / 10) * 10; if (z0 < lac_z0) z0 = lac_z0;
	sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	/* 24/12 : sin(a + b) = sin a cos b + cos a sin b : 220 calculs par image au lieu de 2 800, vagues identiques */
	float sx[27][4], sz[27][4];
	for (int i = 0; i < 27; i++) {
		float x = x0 + i * 10, z = z0 + i * 10, a = t * 0.9f + x * 0.21f, b = t * 0.6f - x * 0.09f, c = z * 0.13f, d = z * 0.27f;
		sx[i][0] = sinf(a); sx[i][1] = cosf(a); sx[i][2] = sinf(b); sx[i][3] = cosf(b); sz[i][0] = sinf(c); sz[i][1] = cosf(c); sz[i][2] = sinf(d); sz[i][3] = cosf(d);
	}
	int ci = (int)((ex - x0) / 10), cj = (int)floorf((ez - z0) / 10); if (ci < 1) ci = 1; if (ci > 24) ci = 24;
	for (int j = 0; j < 26; j++) {
		float z = z0 + j * 10; if (z > ez + 130) break;
		SommetC *v = sceGuGetMemory(2 * 27 * sizeof(SommetC)); int n = 0;
		for (int i = 0; i <= 26; i++) for (int k = 0; k < 2; k++) {
			float x = x0 + i * 10, zz = z + k * 10, *p = sx[i], *q = sz[j + k], w = p[0] * q[1] + p[1] * q[0] + p[2] * q[3] + p[3] * q[2];
			int g = (int)(w * 7), fond = zz < lac_z0 + 34 ? 0xd0 : 0xf4;   /* reflets lents ; plus transparent près de la rive */
			u32 r = (86 + g) * lac_clair, ve = (104 + g) * lac_clair, b = (108 + g) * (lac_clair * 0.75f + 0.25f); v[n++] = (SommetC){((u32)fond << 24) | (b << 16) | (ve << 8) | r, x, LAC_Y + w * 0.03f, zz};
		}
		if (j < cj - 1 || j > cj + 1) { sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, n, 0, v); continue; }
		/* 26/12 : en barque, l'œil est à un mètre de l'eau ; un grand triangle qui passe derrière lui serait écarté par la PSP (trou dans l'eau) :
		   les 30 m autour de l'œil sont redessinés en cases de 2 m */
		if (ci > 1) sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 2 * ci, 0, v);
		if (ci < 24) sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, n - 2 * (ci + 2), 0, v + 2 * (ci + 2));
		for (int l = 0; l < 5; l++) {
			SommetC *f = sceGuGetMemory(2 * 16 * sizeof(SommetC)), *g0 = v + 2 * (ci - 1);
			for (int i = 0; i < 16; i++) for (int k = 0; k < 2; k++) {
				int c = i / 5, r = i % 5; if (c > 2) { c = 2; r = 5; } const SommetC *p = g0 + 2 * c; float u = r / 5.0f, w = (l + k) / 5.0f;   /* p[0] p[1] : bords avant et arrière, p[2] p[3] : colonne suivante */
				u32 col = 0; for (int o = 0; o < 32; o += 8) { float A = p[0].c >> o & 255, B = p[1].c >> o & 255, C = p[2].c >> o & 255, D = p[3].c >> o & 255; col |= (u32)((A * (1 - w) + B * w) * (1 - u) + (C * (1 - w) + D * w) * u) << o; }
				f[2 * i + k] = (SommetC){col, p[0].x + u * 10, (p[0].y * (1 - w) + p[1].y * w) * (1 - u) + (p[2].y * (1 - w) + p[3].y * w) * u, p[0].z + w * 10};
			}
			sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 32, 0, f);
		}
	}
	sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE);
}
static void dessiner_riviere(float ex, float ez) {   /* ruban d'eau boueuse qui épouse le terrain (4 bandes en travers) */
	if (!k12_riviere) return;
	float t = temps_scene;
	sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	for (int k = 0; k < 4; k++) {
		int n = 0; SommetC *v = sceGuGetMemory(2 * 61 * sizeof(SommetC));
		float l0 = -RIV_L + k * (RIV_L / 2), l1 = l0 + RIV_L / 2;
		for (int i = 0; i <= 60; i++) {
			float x = ex - 120 + i * 4.0f, zc = riv_centre(x);
			u32 c = 0xd8705c48 + ((u32)(10 + 8 * sinf(t * 1.3f + i * 0.7f + k)) << 8);   /* eau boueuse, reflet bleu-gris */
			v[n++] = (SommetC){c, x, monde_sol(x, zc + l0) + 0.12f, zc + l0}; v[n++] = (SommetC){c, x, monde_sol(x, zc + l1) + 0.12f, zc + l1};
		}
		sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, n, 0, v);
	}
	sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE);
	(void)ez;
}

/* ------------------------------------------------------------------ dessin des engins (modèles, ou volumes de repli) */
static void boite3d(float x, float y, float z, float a, float ox, float oy, float oz, float hx, float hy, float hz, u32 c) {
	/* pavé coloré dans le repère de l'engin (centre local ox, oy, oz ; demi-tailles) ; faces ombrées à la main */
	SommetC *v = sceGuGetMemory(36 * sizeof(SommetC)); int k = 0;
	float cs = cosf(a), sn = sinf(a);
	float P[8][3];
	for (int i = 0; i < 8; i++) {
		float lx = ox + (i & 1 ? hx : -hx), ly = oy + (i & 2 ? hy : -hy), lz = oz + (i & 4 ? hz : -hz);
		P[i][0] = x + lz * sn + lx * cs; P[i][1] = y + ly; P[i][2] = z + lz * cs - lx * sn;
	}
	static const int F[6][4] = {{2, 3, 7, 6}, {0, 4, 5, 1}, {4, 6, 7, 5}, {0, 1, 3, 2}, {1, 5, 7, 3}, {0, 2, 6, 4}};
	static const int L[6] = {100, 45, 80, 62, 72, 55};
	for (int f = 0; f < 6; f++) {
		u32 r = ((c & 0xff) * L[f]) / 100, g = (((c >> 8) & 0xff) * L[f]) / 100, b = (((c >> 16) & 0xff) * L[f]) / 100, cc2 = 0xff000000 | (b << 16) | (g << 8) | r;
		const int *q = F[f];
		v[k++] = (SommetC){cc2, P[q[0]][0], P[q[0]][1], P[q[0]][2]}; v[k++] = (SommetC){cc2, P[q[1]][0], P[q[1]][1], P[q[1]][2]}; v[k++] = (SommetC){cc2, P[q[2]][0], P[q[2]][1], P[q[2]][2]};
		v[k++] = (SommetC){cc2, P[q[0]][0], P[q[0]][1], P[q[0]][2]}; v[k++] = (SommetC){cc2, P[q[2]][0], P[q[2]][1], P[q[2]][2]}; v[k++] = (SommetC){cc2, P[q[3]][0], P[q[3]][1], P[q[3]][2]};
	}
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 36, 0, v);
}
static void modele_rigide(const Modele *m, float x, float y, float z, float a, float roul, int clip, float t) {
	if (m->loin) { float dx = x - oe[0], dy = y - oe[1], dz = z - oe[2]; if (dx * dx + dy * dy + dz * dz > (k12_helico ? 22 * 22 : 30 * 30)) m = m->loin; }   /* 27/12 : version allégée au loin */
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
	ScePspFVector3 tr = {x, y, z}; sceGumTranslate(&tr); sceGumRotateY(a); if (roul != 0) sceGumRotateZ(roul);
	sceGumUpdateMatrix();
	modele_dessiner(m, clip, t);
}
/* 27/12 : le motard du M23 est un des six combattants de la prairie, assis sur la Honda (chaque moto a le sien) ; touché, il est jeté à terre à côté d'elle */
static void so_pilote(const Engin *e, float d2) {
	const int a = SO_M23 + (engin_num(e) * 5 + 1) % (NB_ALLURES - SO_M23), d = d2 < 9 * 9 ? 0 : d2 < 16 * 16 ? 1 : 2;
	if (d2 < 12 * 12) sceGuDisable(GU_CULL_FACE); modele_simple(d2 > 22 * 22);
	if (e->detruit) modele_rigide(&so[a][0][d], e->x, e->y, e->z, e->a, 0, so_moto_c, e->chute); else modele_rigide(&so[a][0][d], e->x, e->y, e->z, e->a, e->roul, so_moto, e->t);
	modele_simple(0); sceGuEnable(GU_CULL_FACE);
}
static void k12_ombres_engins(float ex, float ez) {   /* v1.5 : ombre de contact sous les véhicules (ils semblaient flotter) */
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif || e->type == EN_BARQUE || e->type == EN_HELICO) continue;
		float qx = e->x - ex, qz = e->z - ez; if (qx * qx + qz * qz > 60 * 60) continue;
		static const float L[5] = {2.6f, 2.8f, 0.7f, 1.4f, 1.5f}, W[5] = {2.6f, 1.9f, 0.6f, 1.5f, 1.5f};   /* demi-longueur, rayon */
		if (climat) {   /* pack 04 : du côté opposé au soleil, et effacée peu à peu avant 60 m */
			static const float DL[5] = {3.2f, 3.4f, 0.9f, 2.0f, 2.2f}, DW[5] = {1.6f, 1.15f, 0.3f, 0.85f, 0.9f}, H[5] = {2.0f, 2.5f, 1.0f, 1.4f, 1.7f};   /* demi-longueur, demi-largeur, hauteur */
			monde_ombre_engin(e->x, e->z, e->a, DL[e->type], DW[e->type], H[e->type], monde_fondu(qx * qx + qz * qz, 46, 60)); continue;
		}
		for (int k = -1; k <= 1; k++) monde_ombre(e->x + sinf(e->a) * L[e->type] * k * 0.75f, e->z + cosf(e->a) * L[e->type] * k * 0.75f, W[e->type], 0.8f);
	}
}
static void k12_dessiner_engins(float ex, float ez, float dx, float dz) {
	for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *e = &engins[i]; if (!e->actif || e->y < -100) continue;   /* y < -100 : l'hélicoptère attend son entrée */
		float qx = e->x - ex, qz = e->z - ez; if (qx * qx + qz * qz > 110 * 110 || qx * dx + qz * dz < -8) continue;
		sceGuAmbient(e->detruit && e->type != EN_MOTO ? (e->type == EN_CHAR ? 0xff303030 : camp.mission == 19 ? 0xff24282c : 0xff50585c) : climat ? climat_ambiante(qx * qx + qz * qz, e->type == EN_CHAR ? 0 : 20) : (qx * qx + qz * qz > 18 * 18 ? 0xffd0d0d0 : e->type == EN_CHAR ? 0xff9a9a9a : 0xffb8b8b8)); if (camp.mission == 19) sceGuLightColor(0, GU_DIFFUSE, e->detruit ? 0xff182028 : climat_abgr(climat->soleil));   /* carcasse noircie */
		if (e->type == EN_CHAR) {
			if (char_ok) modele_rigide(&mod_char, e->x, e->y, e->z, e->a, 0, 0, 0);
			if (tourelle_ok) { float c = cosf(e->a), s = sinf(e->a); (void)c; (void)s; modele_rigide(&mod_tourelle, e->x, e->y + 1.75f, e->z, e->a + e->tr, 0, 0, 0); }
			if (!char_ok || !tourelle_ok) {
				sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D);
				sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
				u32 kaki = e->detruit ? 0xff202428 : 0xff3a5a4c, sombre = e->detruit ? 0xff181818 : 0xff2a3a34;
				if (!char_ok) {
					boite3d(e->x, e->y, e->z, e->a, 0, 0.75f, 0, 1.6f, 0.55f, 3.2f, kaki);          /* caisse */
					boite3d(e->x, e->y, e->z, e->a, -1.55f, 0.42f, 0, 0.32f, 0.42f, 3.3f, sombre);   /* chenilles */
					boite3d(e->x, e->y, e->z, e->a, 1.55f, 0.42f, 0, 0.32f, 0.42f, 3.3f, sombre);
				}
				if (!tourelle_ok) {
					boite3d(e->x, e->y + 1.75f, e->z, e->a + e->tr, 0, 0.0f, -0.2f, 1.05f, 0.42f, 1.3f, kaki);   /* tourelle */
					boite3d(e->x, e->y + 1.75f, e->z, e->a + e->tr, 0, 0.1f, 2.6f, 0.11f, 0.11f, 2.3f, sombre);  /* canon */
				}
				sceGuEnable(GU_LIGHTING);
			}
		} else if (e->type == EN_JEEP) {
			sceGuDisable(GU_CULL_FACE); if (jeep_ok) modele_rigide(&mod_jeep, e->x, e->y, e->z, e->a, 0, clip_j_r, e->roue); else if (camion_ok) modele_rigide(&mod_camion, e->x, e->y, e->z, e->a, 0, 0, 0); sceGuEnable(GU_CULL_FACE);
		} else if (e->type == EN_PICKUP) {
			sceGuDisable(GU_CULL_FACE);
			if (pickup_ok) {
				if (e->role == 1 && b_tech_ok) modele_rigide(&mod_b_tech, e->x, e->y, e->z, e->a, 0, b_clip_tech, e->roue); else if (b_tech23_ok) modele_rigide(&mod_b_tech23, e->x, e->y, e->z, e->a, 0, b_clip_tech23, e->roue); else modele_rigide(&mod_pickup, e->x, e->y, e->z, e->a, 0, clip_pk_r, e->roue);
				float px, pz; engin_local(e, 0, -0.85f, &px, &pz); modele_rigide(&mod_mitr, px, e->y + PICKUP_Y, pz, e->a + e->tr, 0, 0, 0);
			} else if (camion_ok) modele_rigide(&mod_camion, e->x, e->y, e->z, e->a, 0, 0, 0);
			sceGuEnable(GU_CULL_FACE);
		} else if (e->type == EN_HELICO) {
			if (b_helico_ok) { sceGuDisable(GU_CULL_FACE); if (e == b_emi24) modele_rigide(&mod_b_mi24, e->x, e->y, e->z, e->a, e->roul, b_clip_mi24, e->roue); else modele_rigide(&mod_b_helico, e->x, e->y, e->z, e->a, e->roul, b_clip_vol, e->roue); sceGuEnable(GU_CULL_FACE); }
		} else if (e->type == EN_BARQUE) {
			if (barque_ok) { sceGuDisable(GU_CULL_FACE); modele_rigide(&mod_barque, e->x, e->y, e->z, e->a, e->roul, 0, 0); sceGuEnable(GU_CULL_FACE); }
		} else if (e->type == EN_CAMION) {
			if (camp.mission == 19 && e == b_eblinde) { sceGuDisable(GU_CULL_FACE); modele_rigide(&mod_b_blinde, e->x, e->y, e->z, e->a, e->roul, b_clip_blinde, e->roue); sceGuEnable(GU_CULL_FACE); }
			else if (camp.mission == 19 && e->role == 1 && b_camion_ok) { sceGuDisable(GU_CULL_FACE); modele_rigide(&mod_b_camion, e->x, e->y, e->z, e->a, e->roul, b_clip_cam, e->roue); sceGuEnable(GU_CULL_FACE); }
			else if (camp.mission == 19 && e->role == 2 && b_camion23_ok) { sceGuDisable(GU_CULL_FACE); modele_rigide(&mod_b_camion23, e->x, e->y, e->z, e->a, e->roul, b_clip_cam23, e->roue); sceGuEnable(GU_CULL_FACE); }
			else if (camion_ok) { sceGuDisable(GU_CULL_FACE); modele_rigide(e->role >= 2 && cm23_ok ? &mod_camion_m23 : &mod_camion, e->x, e->y, e->z, e->a, e->roul, clip_cam_r, e->roue); sceGuEnable(GU_CULL_FACE); }
			else {
				sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
				u32 olive = 0xff2e4a42;
				boite3d(e->x, e->y, e->z, e->a, 0, 1.45f, 2.3f, 1.15f, 0.95f, 1.0f, olive);       /* cabine */
				boite3d(e->x, e->y, e->z, e->a, 0, 1.05f, -1.8f, 1.2f, 0.18f, 1.9f, 0xff283a36); /* plateau */
				boite3d(e->x, e->y, e->z, e->a, -1.15f, 1.5f, -1.8f, 0.06f, 0.35f, 1.9f, olive);  /* ridelles */
				boite3d(e->x, e->y, e->z, e->a, 1.15f, 1.5f, -1.8f, 0.06f, 0.35f, 1.9f, olive);
				boite3d(e->x, e->y, e->z, e->a, 0, 1.5f, -3.65f, 1.2f, 0.35f, 0.06f, olive);
				for (int r = 0; r < 3; r++) for (int sd = -1; sd <= 1; sd += 2) boite3d(e->x, e->y, e->z, e->a, sd * 1.1f, 0.5f, 2.3f - r * 2.4f + (r ? 0.3f : 0), 0.18f, 0.5f, 0.5f, 0xff1c1c1c);   /* roues */
				sceGuEnable(GU_LIGHTING);
			}
		} else {
			if (honda_ok) {   /* la Honda et son pilote : deux modèles, même mouvement */
				const Modele *h = qx * qx + qz * qz > 20 * 20 && mod_honda.loin ? mod_honda.loin : &mod_honda;
				sceGuDisable(GU_CULL_FACE);
				if (e->detruit) modele_rigide(h, e->x, e->y, e->z, e->a, 0, clip_h_c, e->chute); else modele_rigide(h, e->x, e->y, e->z, e->a, e->seul ? 0.16f : e->roul, clip_h_r, e->seul ? 0 : e->roue);
				sceGuEnable(GU_CULL_FACE);
				if (!e->seul && so_ok) so_pilote(e, qx * qx + qz * qz); else if (!e->seul) { if (e->detruit) modele_rigide(&mod_pilote, e->x, e->y, e->z, e->a, 0, clip_p_c, e->chute); else modele_rigide(&mod_pilote, e->x, e->y, e->z, e->a, e->roul, clip_p_r, e->t); }
			} else if (moto_ok) { if (e->detruit && clip_moto_c >= 0) modele_rigide(&mod_moto, e->x, e->y, e->z, e->a, 0, clip_moto_c, e->chute); else modele_rigide(&mod_moto, e->x, e->y, e->z, e->a, e->roul, clip_moto_r, e->t); }
			else {
				sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
				ScePspFVector3 tr = {e->x, e->y, e->z}; sceGumTranslate(&tr); sceGumRotateY(e->a); sceGumRotateZ(e->roul); sceGumUpdateMatrix();
				boite3d(0, 0, 0, 0, 0, 0.62f, 0, 0.17f, 0.22f, 0.95f, 0xff202020);     /* cadre */
				boite3d(0, 0, 0, 0, 0, 0.35f, 0.85f, 0.05f, 0.33f, 0.33f, 0xff101010); /* roues */
				boite3d(0, 0, 0, 0, 0, 0.35f, -0.85f, 0.05f, 0.33f, 0.33f, 0xff101010);
				if (!e->detruit) { boite3d(0, 0, 0, 0, 0, 1.25f, -0.1f, 0.22f, 0.4f, 0.16f, 0xff33503c); boite3d(0, 0, 0, 0, 0, 1.78f, -0.05f, 0.13f, 0.14f, 0.13f, 0xff2a3a4c); }   /* pilote (tenue, tête) */
				sceGuEnable(GU_LIGHTING);
			}
		}
	}
	camp_dessiner(ex, ez); if (camp.mission == 19) b_dessiner(ex, ez, dx, dz);
	if (k12_bidon == 2) {   /* v1.6 : caisse de soins (bois clair, couvercle, bande et croix vertes) */
		sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
		float x = k12_bidon_x, z = k12_bidon_z, y = monde_sol(x, z);
		boite3d(x, y, z, 0.4f, 0, 0.19f, 0, 0.34f, 0.17f, 0.22f, 0xff8fb0c4); boite3d(x, y, z, 0.4f, 0, 0.38f, 0, 0.36f, 0.03f, 0.24f, 0xffb0ccdc);
		boite3d(x, y, z, 0.4f, 0, 0.415f, 0, 0.13f, 0.006f, 0.04f, 0xff4c8a3c); boite3d(x, y, z, 0.4f, 0, 0.415f, 0, 0.04f, 0.007f, 0.13f, 0xff4c8a3c);
		boite3d(x, y, z, 0.4f, -0.22f, 0.19f, 0, 0.025f, 0.175f, 0.228f, 0xff5a7486); boite3d(x, y, z, 0.4f, 0.22f, 0.19f, 0, 0.025f, 0.175f, 0.228f, 0xff5a7486);
		sceGuEnable(GU_LIGHTING);
	}
	if (k12_bidon == 1) {   /* bidon d'eau jaune */
		sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
		float y = monde_sol(k12_bidon_x, k12_bidon_z);
		boite3d(k12_bidon_x, y, k12_bidon_z, 0.5f, 0, 0.17f, 0, 0.08f, 0.17f, 0.13f, 0xff38a8d8); boite3d(k12_bidon_x, y, k12_bidon_z, 0.5f, 0, 0.36f, 0.08f, 0.03f, 0.03f, 0.03f, 0xff3040a0);
		boite3d(k12_bidon_x, y, k12_bidon_z, 0.5f, 0, 0.38f, -0.03f, 0.02f, 0.02f, 0.07f, 0xff2c90c0);
		sceGuEnable(GU_LIGHTING);
	}
	m6_corde_dessiner();
	/* AK tombé à ramasser (mission 01) : petit fusil posé au sol */
	if (k12_ak_pose) {
		sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
		float y = monde_sol(k12_ak_x, k12_ak_z) + 0.06f;
		boite3d(k12_ak_x, y, k12_ak_z, 0.6f, 0, 0, 0, 0.05f, 0.05f, 0.45f, 0xff1c2024);
		boite3d(k12_ak_x, y, k12_ak_z, 0.6f, 0, 0, -0.55f, 0.04f, 0.06f, 0.15f, 0xff2a4a6a);
		boite3d(k12_ak_x, y, k12_ak_z, 0.6f, 0, -0.06f, 0.1f, 0.03f, 0.03f, 0.1f, 0xff1c2024);
		sceGuEnable(GU_LIGHTING);
	}
}

/* ================================================================== script des missions */
#define PI2 1.5707963f
static int zone(float x, float z, float r) { float dx = patrick->x - x, dz = patrick->z - z; return dx * dx + dz * dz < r * r; }
static float dist_p(const Perso *q) { if (!q) return 1e9f; float dx = patrick->x - q->x, dz = patrick->z - q->z; return sqrtf(dx * dx + dz * dz); }
static void k12_objectif(int id) { k12_obj = id; }
static void k12_point(int e) {   /* étape franchie = point de contrôle enregistré */
	k12_etape = e; k12_tp = 0;
	capturer_checkpoint(e > 3 ? 3 : e, 1); cp_notif = 3.0f;
}
static void k12_terminer(void) { k12_fini = 1; }
static void retirer_m23_loin(float x, float z, float r) {   /* les M23 restés près d'un soldat sacrifié disparaissent avec lui */
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue; float dx = q->x - x, dz = q->z - z; if (dx * dx + dz * dz < r * r && dist_p(q) > 35) k12_retirer(q); }
}
#define M23_MAX 16   /* combattants vivants en même temps, au plus (fluidité) */
/* 24/12, dev : « plus d'hommes » : chaque vague compte la moitié de combattants en plus */
static int plus_nombreux(int n) { int m = n + (n + 1) / 2, libre = M23_MAX - k12_m23_vivants(); if (m > libre) m = libre; return m > n ? m : n; }
static int vague_mach = 3;   /* un combattant sur « vague_mach » vient à la machette */
static Perso *vague_p[M23_MAX]; static int vague_n;   /* les combattants de la dernière vague */
static void vague(const float (*e)[2], int ne, int n, float disp) {
	vague_n = 0;
	n = (int)(plus_nombreux(n) * DIF->vagues + 0.5f); { int libre = M23_MAX - k12_m23_vivants(); if (n > libre) n = libre > 2 ? libre : 2; }
	for (int k = 0; k < n; k++) { const float *p = e[k % ne]; Perso *q = k12_m23(p[0] + (alea() - 0.5f) * disp, p[1] + (alea() - 0.5f) * disp, angle_vers(patrick->x - p[0], patrick->z - p[1]), 1);
		if (q) { vague_p[vague_n++] = q; q->k_loin = 20; if (k % 6 == 5) q->pv += q->pv / 2; }   /* 24/12 : il se bat d'abord de loin ; un sur six est plus dur que les autres */
		if (k % vague_mach == 1 && q) { a_la_machette(q); q->pv = DIF->pv * 7 / 10; }   /* il court vers nous : moins de balles pour l'arrêter */
		if (q && k >= (n + 1) / 2) q->k_retard = 5 + alea() * 6; }   /* 23/12 : dans chaque vague, un combattant sur trois vient au contact */
}
static void armer(int mun, int res, int gren) { arme = arme_voulue = 0; munitions = mun; reserve = res; grenades = gren; k12_sans_ak = 0; if (camp.mission >= 4 && camp.mission <= CAMP_NB_MISSIONS && !en_ligne) armes_donner(camp.mission == 4); }   /* 26/12 : à partir de la mission 04, Patrick combat avec les FARDC et leurs armes */
/* 24/12, dev : « on ajoute encore quelques enfants » : quatre écoliers en uniforme, de corps différents, sauvés avec les trois autres (missions 04 à 08) */
#define NB_POTES 4
static int pote_rang(const Perso *p) { return (camp.mission == 8 || camp.mission >= 14 ? 5 : 3) + p->k_pote; }
static void camarades(float x, float z, int suivre) {
	static const float C[NB_POTES][3] = {{2, 1.16f, 0.94f}, {4, 0.80f, 0.92f}, {2, 0.92f, 1.14f}, {4, 1.10f, 1.02f}};
	for (int i = 0; i < NB_POTES; i++) { Perso *p = k12_civil((int)C[i][0], x - 1.8f + i * 1.2f, z - 3.6f, 0, 0); if (!p) continue; p->m = &mod_civ[(int)p->vit]; p->k_pote = i + 1; p->k_invuln = 1; enfant_habiller(p, -1, C[i][1], C[i][2]); if (suivre) k12_suivre(p, pote_rang(p)); }
}
/* les enfants que Patrick connaît : Merveille (fillette), Junior (garçon), Grâce (fillette) */
static void enfants(float x, float z, int suivre) {
	Perso *m = k12_civil(4, x - 1, z - 1, 0, 1), *j = k12_civil(2, x + 1, z - 1.5f, 0, 1), *g = k12_civil(4, x, z - 2.5f, 0, 1);
	if (m) m->k_nom = N_MERVEILLE; if (j) j->k_nom = N_JUNIOR; if (g) g->k_nom = N_GRACE;
	enfant_habiller(m, 0, 1.04f, 0.97f); enfant_habiller(j, 1, 1.12f, 1.05f); enfant_habiller(g, 2, 0.86f, 0.95f);
	if ((camp.mission >= 4 && camp.mission <= 8) || (camp.mission >= 14 && camp.mission <= 18)) camarades(x, z, suivre);
	if (camp.mission >= 5) { if (m) m->k_invuln = 1; if (j) j->k_invuln = 1; if (g) g->k_invuln = 1; }   /* la suite de l'histoire a besoin d'eux */
	if (suivre) { k12_suivre(m, 1); k12_suivre(j, 2); k12_suivre(g, 3); }
}
static void soldats_2012(float x, float z, int suivre) {   /* Makwala, Joel et les quatre hommes de la fuite */
	static const int noms[6] = {N_MAKWALA, N_JOEL, N_KALUME, N_BAHATI, N_TSHIBANGU, N_MWAMBA};
	for (int i = 0; i < 6; i++) { Perso *p = k12_fardc(x + (i % 3 - 1) * 1.6f, z - 1.5f - (i / 3) * 1.6f, 0, noms[i], 1); if (p && suivre) p->k_suit = 4 + i; }
}
/* habitants réfugiés derrière l'école (missions 02 à 04) */
#define REF_X (-63.0f)
#define REF_Z 38.0f
static void refuge(Perso *p, int i) { if (!p) return; p->etat = E_ABRI; p->bx = REF_X - (i & 1) * 1.6f; p->bz = 28.0f + (i >> 1) * 4.2f + (i & 1) * 1.5f; p->cote = PI2; p->k_suit = 0; }
static void habitants_refugies(int adultes) {
	static const int mods[6] = {0, 1, 3, 0, 1, 3};
	int k = 0;
	for (int i = 0; i < adultes; i++) { Perso *p = k12_civil(mods[i], REF_X - 2, 26 + i * 3, PI2, 1); refuge(p, k++); if (p) { p->x = p->bx; p->z = p->bz; } }
	enfants(REF_X - 2, 40, 0);
	for (int i = 0; i < nb_persos; i++) if ((persos[i].k_nom >= N_MERVEILLE && persos[i].k_nom <= N_GRACE) || persos[i].k_pote) { refuge(&persos[i], k++); persos[i].x = persos[i].bx; persos[i].z = persos[i].bz; }
}

/* 23/12 : l'homme resté en arrière est rattrapé par trois combattants à la machette, quand Patrick est déjà loin (on ne le voit que si on se retourne) */
static void assaut_machette(Perso *r) {
	if (!r || r->etat == E_MORT || !r->k_invuln || !mod_m23m.nb_parties) return;
	r->k_invuln = 0; r->pv = 25;
	float a = angle_vers(r->x - patrick->x, r->z - patrick->z);
	for (int i = 0; i < 3; i++) { float b = a + (i - 1) * 0.5f; Perso *q = k12_m23(r->x + sinf(b) * 15, r->z + cosf(b) * 15, b + PI, 1); if (q) { a_la_machette(q); q->k_vise = r; } }
}

/* il quitte la scène quand Patrick est loin ; si on l'attaque, on laisse la scène se finir (jusqu'à 80 m) */
static int reste_fini(const Perso *r, float loin) {
	float d = dist_p(r); if (d <= loin) return 0;
	return r->k_invuln || d > 80 || (r->etat == E_MORT && r->sang_t > 1.5f);
}

/* ---------------------------------------------------------------- missions 01 et 02 : les postes à tenir */
static void m8_poser(Perso *p, float x, float z, float a); static void m4_sur(const Perso *a, const Perso *b);
static int sol_libre(float x, float z, float r);   /* ville.c */
#include "postes.c"

/* ---------------------------------------------------------------- mission 03 : le char et la maison */
#define MAISON_X (-24.4f)
#define MAISON_Z 36.7f
static Engin *m3_char; static float m3_tir;
static void m3_cine_fin(void) { if (monde_ruine_preparer(MAISON_X, MAISON_Z)) monde_ruine(1); k12_terminer(); }
static Perso *m3_fam[5];
static void m3_c_p1(float t, float T, int d) {   /* Patrick découvre le char */
	static const float a[6] = {-41, 1.7f, 27.5f, -12, 1.6f, 22}, b[6] = {-39, 1.7f, 26.5f, -12, 2.0f, 22};
	if (d) { scr_tenir(patrick, cs_patrick.arme); scr_regarder(patrick, m3_char->x, m3_char->z); }
	if (t < T * 0.4f) { cine_cam_de(t / T, a, b); return; }
	/* 22/12 : plan rapproché sur le char (dev : « améliore le char » ; de loin on ne le voyait pas), du côté dégagé */
	static const float cotes[4] = {0.65f, -0.65f, 1.1f, -1.1f};
	float ex = 0, ez = 0, k = lisse((t / T - 0.4f) / 0.6f), dist = 8.6f - 1.4f * k;
	for (int i = 0; i < 4; i++) {
		ex = m3_char->x + sinf(m3_char->a + cotes[i]) * dist; ez = m3_char->z + cosf(m3_char->a + cotes[i]) * dist;
		if (monde_vue_libre(ex, monde_sol(ex, ez) + 1.5f, ez, m3_char->x, m3_char->y + 1.8f, m3_char->z)) break;
	}
	cine_cam(ex, monde_sol(ex, ez) + 1.5f, ez, m3_char->x, m3_char->y + 1.35f, m3_char->z);
}
static void m3_c_p2(float t, float T, int d) {   /* la tourelle se tourne vers la maison et tire */
	static const float a[6] = {-36, 2.0f, 20, MAISON_X, 3, MAISON_Z};
	tourelle_vers(m3_char, MAISON_X, MAISON_Z, 0.9f, 1.0f / 60);
	cine_cam_de(0, a, a);
	if (EV(T - 0.6f)) { m3_char->tr = angle_vers(MAISON_X - m3_char->x, MAISON_Z - m3_char->z) - m3_char->a; obus(m3_char, MAISON_X, MAISON_Z); }
}
static void m3_c_k1(float t, float T, int d) {   /* la maison s'effondre dans la fumée */
	static const float a[6] = {-46, 4.0f, 18, MAISON_X, 3, MAISON_Z}, b[6] = {-42, 2.5f, 22, MAISON_X, 2, MAISON_Z};
	if (d) {
		ennemi_explose = 1; exploser(MAISON_X + 1, monde_sol(MAISON_X, MAISON_Z) + 3, MAISON_Z - 1); ennemi_explose = 0;
		feu_ajouter(MAISON_X, monde_sol(MAISON_X, MAISON_Z), MAISON_Z, 3.2f, 5.0f); feu_ajouter(MAISON_X + 2, monde_sol(MAISON_X, MAISON_Z) + 2, MAISON_Z - 2, 1.8f, 3.5f);
		static const int mods[5] = {1, 2, 0, 4, 3};
		for (int i = 0; i < 5; i++) {   /* les familles sortent en courant */
			m3_fam[i] = k12_civil(mods[i], MAISON_X - 4.5f + (i % 2), MAISON_Z - 1 - i * 0.6f, -PI2, 0);
			if (m3_fam[i]) { m3_fam[i]->etat = E_SCRIPT; scr_aller(m3_fam[i], -38 - i * 1.5f, 30 - i * 2.5f, 4.2f); m3_fam[i]->k_sfin = cc[(int)m3_fam[i]->vit].peur; }
		}
	}
	if (d) monde_ruine_preparer(MAISON_X, MAISON_Z);
	if (t > 0.25f && t < 2.6f) { monde_ruine((t - 0.25f) / 1.9f); if (((int)(t * 30)) & 1) feu_poussiere(MAISON_X + (alea() - 0.5f) * 9, monde_sol(MAISON_X, MAISON_Z) + alea() * 1.5f, MAISON_Z + (alea() - 0.5f) * 9, (alea() - 0.5f) * 5, (alea() - 0.5f) * 5, 0x8898a8); }
	if (EV(1.2f)) { ennemi_explose = 1; exploser(MAISON_X - 1, monde_sol(MAISON_X, MAISON_Z) + 1, MAISON_Z + 2); ennemi_explose = 0; }
	cine_cam_de(t / T, a, b);
}
static void m3_c_fam(float t, float T, int d, int k) {
	Perso *p = m3_fam[k]; if (!p) return;
	if (d && k == 1) { scr_tenir(p, cc[(int)p->vit].panique); }
	float ex = p->x + sinf(p->a + 0.6f) * 4.2f, ez = p->z + cosf(p->a + 0.6f) * 4.2f;
	cine_cam(ex, p->y + 2.1f, ez, p->x, p->y + 1.1f, p->z);
}
static void m3_c_k2(float t, float T, int d) { m3_c_fam(t, T, d, 0); }
static void m3_c_k3(float t, float T, int d) { m3_c_fam(t, T, d, 2); }
static void m3_c_k4(float t, float T, int d) { m3_c_fam(t, T, d, 1); }
static void m3_c_k5(float t, float T, int d) {   /* le canon se tourne vers Patrick */
	tourelle_vers(m3_char, patrick->x, patrick->z, 0.5f, 1.0f / 60);
	float ex = patrick->x + 1.0f, ez = patrick->z - 1.5f;
	float k = lisse(t / T);
	cine_cam(ex, patrick->y + 1.65f, ez, m3_char->x, m3_char->y + 2.0f + (1 - k) * 0.5f, m3_char->z);
	if (d) fov = 55;
	fov = 55 - 22 * k;
}
static Perso *m3_fardc[4];
static void m3_c_k6(float t, float T, int d) {   /* roquette des FARDC */
	if (d) {
		fov = 55; armes_donner(1);
		for (int i = 0; i < 4; i++) { m3_fardc[i] = k12_fardc(-14 + (i & 1) * 2.5f, -34 - i * 2, 0, i == 0 ? N_MAKWALA : i == 1 ? N_JOEL : N_FARDC, 1); scr_aller(m3_fardc[i], -15 + (i & 1) * 3.0f, -2 - i * 1.6f, 5.0f); }
	}
	static const float a[6] = {-11, 2.0f, -15, -12, 2.0f, 22};
	cine_cam_de(0, a, a);
	if (EV(T - 1.0f)) {
		Perso *f = m3_fardc[0] ? m3_fardc[0] : patrick;
		ajouter_trace(f->x, f->y + 1.5f, f->z, m3_char->x, m3_char->y + 1.4f, m3_char->z, 0xf060d0ff);
		for (int i = 0; i < 6; i++) impact(f->x, f->y + 1.5f, f->z, 0);
	}
	if (EV(T - 0.6f)) {
		ennemi_explose = 1; exploser(m3_char->x, m3_char->y + 1.5f, m3_char->z); ennemi_explose = 0;
		m3_char->detruit = 1; m3_char->v = 0; feu_ajouter(m3_char->x, m3_char->y + 1.2f, m3_char->z, 1.6f, 3.2f);
		for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) k12_retirer(&persos[i]);   /* l'escorte s'enfuit */
	}
}
static void m3_c_k7(float t, float T, int d) {
	Perso *m = m3_fardc[0]; if (!m) return;
	if (d) { m->x = patrick->x + 7; m->z = patrick->z - 6; m->y = monde_sol(m->x, m->z); scr_aller(m, patrick->x + 1.6f, patrick->z - 1.2f, 3.0f); scr_regarder(patrick, m->x, m->z); }
	if (t > 1.5f) scr_regarder(patrick, m->x, m->z);
	float mx = (m->x + patrick->x) / 2, mz = (m->z + patrick->z) / 2;
	cine_cam(mx + 3.5f, m->y + 1.6f, mz - 3.0f, mx, m->y + 1.3f, mz);
}
static const Plan M3_CINE[] = {
	{R_M3_P1, 2.5f, m3_c_p1}, {R_M3_P2, 3.0f, m3_c_p2}, {R_M3_K1, 3.2f, m3_c_k1}, {R_M3_K2, 2.2f, m3_c_k2}, {R_M3_K3, 2.2f, m3_c_k3},
	{R_M3_K4, 2.2f, m3_c_k4}, {R_M3_K5, 3.5f, m3_c_k5}, {R_M3_K6, 3.0f, m3_c_k6}, {R_M3_K7, 3.0f, m3_c_k7},
};
static void m3_peupler(int e) {
	armer(30, 150, 2);
	patrick->x = -42; patrick->z = 28; patrick->a = PI2 + 0.1f;
	habitants_refugies(6); ABRIS(ECOLE_NOUS); poste_abris(ECOLE_EUX + 1, 2);
	static const float ch[3][2] = {{-12, -110}, {-12, -40}, {-12, 22}};
	chemin_def(1, 3, ch);
	m3_char = k12_engin(EN_CHAR, -12, -110, 0); if (m3_char) { m3_char->chemin = 1; m3_char->v = 3.0f; }
	for (int i = 0; i < 6; i++) k12_m23(-16 + (i & 1) * 8, -100 + i * 3, 0, 1);
	k12_m23(14, 22, -PI2, 1); k12_m23(18, 40, -PI2, 1);
	m3_tir = 6; k12_minuteur = 45; k12_objectif(R_M3_OBJ1);
#ifdef TEST_M3VUE   /* test : Patrick face au char qui arrive */
	patrick->x = -6; patrick->z = -80; patrick->a = 3.14f;
#endif
	(void)e;
}
static void m3_maj(float dt) {
	if (!m3_char || cine_actif) return;
	poste_caisse(dt);
	if (k12_etape == 0) {
		k12_minuteur -= dt;
		/* la tourelle suit Patrick ; tir toutes les 5 à 7 s, l'obus tombe à 4-7 m de lui (rester à couvert) */
		float ecart = tourelle_vers(m3_char, patrick->x, patrick->z, 0.6f, dt);
		m3_tir -= dt;
		float dx = patrick->x - m3_char->x, dz = patrick->z - m3_char->z, d = sqrtf(dx * dx + dz * dz);
		if (m3_tir <= 0 && ecart < 0.1f && d < 90) {
			m3_tir = 5 + alea() * 2;
			int vu = monde_vue_libre(m3_char->x, m3_char->y + 2.0f, m3_char->z, patrick->x, patrick->y + 1.4f, patrick->z);
			float r = vu ? 4.5f + alea() * 2.5f : 2.0f, an = alea() * 6.28f;
			float tx = patrick->x + cosf(an) * r, tz = patrick->z + sinf(an) * r;
			if (!vu) { tx = patrick->x - dx / d * 3; tz = patrick->z - dz / d * 3; }   /* caché : l'obus frappe le mur devant lui */
			obus(m3_char, tx, tz);
		}
		if (k12_minuteur <= 0) {
			k12_minuteur = -1; k12_etape = 1;
			for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT && dist_p(&persos[i]) < 25) k12_retirer(&persos[i]);
			cine_lancer(M3_CINE, sizeof M3_CINE / sizeof *M3_CINE, m3_cine_fin);
		}
	}
}

/* ---------------------------------------------------------------- mission 04 : le refus d'abandonner */
static const float M4_ENTREES[4][2] = {{8, 30}, {10, 52}, {-6, -4}, {2, 64}};
static float m4_spawn; static Engin *m4_camion; static Perso *m4_mak, *m4_joel;
static void m4_cine_fin(void) { k12_noir_fin = 1; k12_terminer(); }
static void m4_deux(float d) {   /* plan à deux : Patrick et Makwala */
	float mx = (m4_mak->x + patrick->x) / 2, mz = (m4_mak->z + patrick->z) / 2, ax = m4_mak->x - patrick->x, az = m4_mak->z - patrick->z, l = sqrtf(ax * ax + az * az) + 0.01f;
	cine_cam(mx - az / l * d, patrick->y + 1.62f, mz + ax / l * d, mx, patrick->y + 1.45f, mz);
}
static void m8_poser(Perso *p, float x, float z, float a);
static void m4_sur(const Perso *a, const Perso *b) {   /* par-dessus l'épaule de a, vers b */
	float dx = b->x - a->x, dz = b->z - a->z, l = sqrtf(dx * dx + dz * dz) + 0.01f; dx /= l; dz /= l;
	float hb = (b->type == T_CIVIL && ((int)b->vit == 2 || (int)b->vit == 4)) ? 1.0f : 1.5f;   /* enfant : on vise plus bas */
	/* côté de l'épaule choisi pour que la vue soit libre (mur, maison) ; sinon caméra plus près */
	float rec = 1.35f, lat = 0.7f;
	for (int k = 0; k < 4; k++) {
		float cx = a->x - dx * rec + dz * lat, cz = a->z - dz * rec - dx * lat;
		if (monde_vue_libre(cx, a->y + 1.75f, cz, b->x, b->y + hb, b->z) && monde_vue_libre(a->x, a->y + 1.6f, a->z, cx, a->y + 1.75f, cz)) break;
		if (k == 0) lat = -0.7f; else if (k == 1) { rec = 0.6f; lat = 0.55f; } else { rec = 0.6f; lat = -0.55f; }
	}
	cine_cam(a->x - dx * rec + dz * lat, a->y + 1.75f, a->z - dz * rec - dx * lat, b->x, b->y + hb, b->z);
}
static void m4_c1(float t, float T, int d) { if (d) { scr_aller(m4_mak, patrick->x + 1.8f, patrick->z + 1.2f, 3.5f); scr_tenir(patrick, cs_patrick.arme); } if (t > 1) { scr_regarder(patrick, m4_mak->x, m4_mak->z); scr_regarder(m4_mak, patrick->x, patrick->z); } m4_deux(3.6f); }
static void m4_c2(float t, float T, int d) { scr_regarder(m4_mak, patrick->x, patrick->z); m4_sur(m4_mak, patrick); }
static void m4_c3(float t, float T, int d) {   /* Patrick montre les enfants ; v1.6 : par-dessus son épaule (l'ancien plan ne montrait qu'un mur) */
	Perso *g = k12_nomme(N_GRACE), *u = k12_nomme(N_JUNIOR); if (!g) g = u; if (!g) { m4_deux(3.6f); return; }
	if (d) { float a = angle_vers(m4_mak->x - patrick->x, m4_mak->z - patrick->z) + 1.7f; m8_poser(g, patrick->x + sinf(a) * 2.4f, patrick->z + cosf(a) * 2.4f, a + 3.14f); scr_tenir(g, c_peur(g)); if (u && u != g) { m8_poser(u, g->x + cosf(a) * 0.9f, g->z - sinf(a) * 0.9f, a + 3.14f); scr_tenir(u, c_peur(u)); } }
	scr_regarder(patrick, g->x, g->z); m4_sur(patrick, g);
}
static void m4_c4(float t, float T, int d) { if (d) scr_regarder(patrick, m4_mak->x, m4_mak->z); m4_sur(patrick, m4_mak); }
static void m4_c5(float t, float T, int d) { m4_sur(m4_mak, patrick); }
static void m4_c6(float t, float T, int d) { if (d) { scr_aller(m4_joel, m4_mak->x + 1.2f, m4_mak->z - 1.0f, 3); } scr_regarder(m4_joel, m4_mak->x, m4_mak->z); m4_sur(patrick, m4_joel); }
/* 24/12, dev : « son propre ami le blesse, c'est pas trop cool » : c'est un obus qui l'assomme, et les siens le portent au camion */
static float m4_ox, m4_oz;
static void m4_c7(float t, float T, int d) {   /* « À terre ! » : tous se baissent, sauf lui */
	if (d) { scr_tenir(m4_mak, cs_fardc.touche); scr_tenir(m4_joel, cs_fardc.touche); scr_regarder(patrick, m4_mak->x, m4_mak->z); }
	if (t > T + 0.5f) return; if (EV(0.2f)) son_jouer(SON_TIR_LOIN, 0.8f, 0.4f);
	m4_deux(3.0f);
}
static void m4_c8(float t, float T, int d) {   /* l'obus : le souffle le jette au sol, les deux hommes courent à lui */
	float ax = patrick->x - m4_mak->x, az = patrick->z - m4_mak->z, l = sqrtf(ax * ax + az * az) + 0.01f; ax /= l; az /= l;
	if (d) { m4_ox = ax; m4_oz = az; }
	if (EV(0.25f)) {
		float ex = m4_ox * 0.3f - m4_oz, ez = m4_oz * 0.3f + m4_ox, x = patrick->x + ex * 6.5f, z = patrick->z + ez * 6.5f;   /* de l'autre côté de lui, face à la caméra : on voit le feu */ explosion_decor = ennemi_explose = 1; exploser(x, monde_sol(x, z) + 0.3f, z); explosion_decor = ennemi_explose = 0;
		secousse = 1.4f; flash_rouge = 0.4f; patrick->a = angle_vers(ex, ez); patrick->clip = cs_patrick.mort; patrick->t = 0; scr_tenir(patrick, cs_patrick.mort);
	}
	if (t > 0.3f && t < 2.6f && rand() % 3 == 0) { float ex = m4_ox * 0.3f - m4_oz, ez = m4_oz * 0.3f + m4_ox, x = patrick->x + ex * 6.5f + (alea() - 0.5f) * 3, z = patrick->z + ez * 6.5f + (alea() - 0.5f) * 3; feu_poussiere(x, monde_sol(x, z) + 0.5f + alea() * 1.5f, z, (alea() - 0.5f) * 1.5f, (alea() - 0.5f) * 1.5f, rand() & 1 ? 0x506070 : 0x7090a4); }
	if (EV(1.5f)) { scr_aller(m4_mak, patrick->x - m4_ox * 0.9f + m4_oz * 1.1f, patrick->z - m4_oz * 0.9f - m4_ox * 1.1f, 3.2f); scr_aller(m4_joel, patrick->x - m4_ox * 1.6f - m4_oz * 1.2f, patrick->z - m4_oz * 1.6f + m4_ox * 1.2f, 3.2f); }
	if (t > 2.4f && t < T + 1) { scr_regarder(m4_mak, patrick->x, patrick->z); scr_regarder(m4_joel, patrick->x, patrick->z); }
	static const float b[3] = {2.0f, 2.8f, 3.6f}; for (int i = 0; i < 3; i++) if (EV(b[i])) son_jouer(SON_COEUR, 0.8f, 0);
	if (t > T + 0.5f) return; float k = lisse(t / T), r = 4.6f - 1.4f * k; cine_cam_sol(patrick->x + m4_oz * r - m4_ox * 1.2f, 1.7f - 0.5f * k, patrick->z - m4_ox * r - m4_oz * 1.2f, patrick->x - m4_ox * 0.6f, 0.9f - 0.3f * k, patrick->z - m4_oz * 0.6f);
	cine_noir = lisse((t - T + 0.9f) / 0.9f);
}
static void m4_noir(float t, float T, int d) {
	cine_noir = 1;
	if (d) {   /* pendant le noir : les enfants sont conduits au camion */
		for (int i = 0; i < nb_persos; i++) if (((persos[i].k_nom >= N_MERVEILLE && persos[i].k_nom <= N_GRACE) || persos[i].k_pote) && m4_camion) scr_aller(&persos[i], m4_camion->x + 1, m4_camion->z - 3, 3.5f);
	}
}
static const Plan M4_CINE[] = {
	{R_M4_K1, 2.5f, m4_c1}, {R_M4_K2, 2.0f, m4_c2}, {R_M4_K3, 2.5f, m4_c3}, {R_M4_K4, 2.5f, m4_c4}, {R_M4_K5, 2.2f, m4_c5},
	{R_M4_K6, 2.2f, m4_c6}, {R_M4_K7, 1.4f, m4_c7}, {R_M4_K8, 4.6f, m4_c8}, {R_M4_K9, 2.5f, m4_noir}, {R_M4_K10, 2.5f, m4_noir},
};
static void m4_peupler(int e) {
	armer(30, 180, 3);
	patrick->x = -40; patrick->z = 26; patrick->a = PI2;
	habitants_refugies(6); ABRIS(ECOLE_NOUS); ABRIS(ECOLE_EUX);
	m4_mak = k12_fardc(-44, 20, PI2, N_MAKWALA, 1); m4_joel = k12_fardc(-46, 31, PI2, N_JOEL, 1);
	static const float pos[4][2] = {{-38, 14}, {-34, 44}, {-30, 21}, {-42, 50}};
	for (int i = 0; i < 4; i++) k12_fardc(pos[i][0], pos[i][1], PI2, N_FARDC, 0);
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC) persos[i].bx = PI2;
	Engin *c = k12_engin(EN_CHAR, -12, 22, 0); if (c) { c->detruit = 1; c->tr = -0.9f; feu_ajouter(-12, monde_sol(-12, 22) + 1.2f, 22, 1.4f, 2.8f); }
	if (monde_ruine_preparer(MAISON_X, MAISON_Z)) monde_ruine(1);   /* la maison de la mission 03 reste en ruine */
	feu_ajouter(MAISON_X, monde_sol(MAISON_X, MAISON_Z), MAISON_Z, 3.0f, 4.5f);
	static const float ch[3][2] = {{-110, -30}, {-82, 0}, {-70, 22}};
	chemin_def(1, 3, ch); m4_camion = 0;
	m4_spawn = 2; k12_minuteur = e >= 1 ? 30 : 60; k12_objectif(e >= 1 ? R_M4_OBJ2 : R_M4_OBJ1);
	vague(M4_ENTREES, 4, 3, 5);
}
static void m4_maj(float dt) {
	if (cine_actif || k12_etape >= 2) return;
	poste_caisse(dt);
	k12_minuteur -= dt; m4_spawn -= dt;
	if (m4_spawn <= 0) { m4_spawn = 6; if (k12_m23_vivants() < 6) vague(M4_ENTREES + (rand() & 3), 1, 2, 4); }
	if (k12_etape == 0 && k12_minuteur <= 30) { k12_point(1); k12_objectif(R_M4_OBJ2); }
	if (k12_minuteur <= 12 && !m4_camion) { m4_camion = k12_engin(EN_CAMION, -110, -30, 0.8f); if (m4_camion) { m4_camion->chemin = 1; m4_camion->v = 7; } }
	if (m4_camion && m4_camion->s >= chemin_long(1)) { m4_camion->v = 0; m4_camion->chemin = -1; }
	if (k12_minuteur <= 0) {
		k12_minuteur = -1; k12_etape = 2;
		for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) k12_retirer(&persos[i]);
		cine_lancer(M4_CINE, sizeof M4_CINE / sizeof *M4_CINE, m4_cine_fin);
	}
}

/* ---------------------------------------------------------------- missions 05 et 06 : le convoi (route de Mabila) */
static const float ROUTE[11][2] = {{-108, -158}, {-102, -128}, {-88, -90}, {-70, -60}, {-52, -30}, {-40, -10}, {-18.2f, 20}, {3.6f, 50}, {33.5f, 91}, {47, 114}, {62, 150}};   /* 28/12 : dans l'axe de la route et sur le pont (avant, 6 m à côté : le camion traversait une maison) */
static Engin *conv; static int m5_dehors;   /* Patrick vu du dehors pendant son sommeil */ static Perso *m5_joel, *m5_kal;
static void enfants_plateau(void) {   /* les quatre écoliers sur le plateau de notre camion, contre la cabine */
	static const float P[NB_POTES][2] = {{0.28f, -0.55f}, {-0.55f, -1.15f}, {0.02f, -1.2f}, {0.6f, -1.2f}};
	for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (!p->k_pote || p->etat == E_MORT) continue; monter(p, conv, P[p->k_pote - 1][0], P[p->k_pote - 1][1]); p->k_sfin = c_peur(p); }
}
static void plateau(int avec_patrick) {   /* Patrick, Joel, Kalume et les enfants sur le plateau du camion */
	enfants(0, 0, 0);
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i];
		if (p->k_nom == N_MERVEILLE) { monter(p, conv, -0.8f, -1.9f); p->k_sfin = c_peur(p); }
		if (p->k_nom == N_JUNIOR) { monter(p, conv, 0.8f, -2.0f); p->k_sfin = c_peur(p); }
		if (p->k_nom == N_GRACE) { monter(p, conv, -0.8f, -2.4f); p->k_sfin = c_peur(p); }
	}
	enfants_plateau();
	m5_dehors = 0;
	m5_joel = k12_fardc(0, 0, 0, N_JOEL, 1); monter(m5_joel, conv, 0.85f, -2.9f);
	m5_kal = k12_fardc(0, 0, 0, N_KALUME, 1); monter(m5_kal, conv, -0.8f, -3.15f); if (m5_kal) m5_kal->k_sfin = cs_fardc.tir;
	if (avec_patrick) k12_rail = engin_num(conv) + 1;
}
static float rail_lz = -2.2f;   /* place de Patrick sur le plateau (m) */
static void b_rail(void);   /* bataille.c : à la porte de l'hélicoptère */
static void maj_rail(void) {   /* Patrick suit le plateau ; rotation libre de la vue */
	if (!k12_rail) return; if (k12_helico) { b_rail(); return; }
	Engin *e = &engins[k12_rail - 1]; float x, z; engin_local(e, 0.0f, rail_lz, &x, &z);
	patrick->x = patrick->ox = x; patrick->z = patrick->oz = z; patrick->y = e->y + plateau_y(e) - (e->type == EN_BARQUE ? 0.35f : 0); patrick->vit = 0;   /* dans une barque, il tire accroupi */
	static float a_cam; static int rail_av; float da = ecart_angle(a_cam, e->a); a_cam = e->a;   /* la vue tourne avec le camion, sinon chaque virage laisse Patrick face aux murs */
	if (rail_av == k12_rail && fabsf(da) < 0.3f) patrick->a += da; rail_av = k12_rail;
}
/* mission 05 : réveil sur le plateau (cinématique seule) */
static float m5_vue_a, m5_vue_h;
static void m5_oeil(float cible_a, float cible_h, float k) {   /* regard de Patrick adossé à la cabine (yeux à 0,95 m du plateau) */
	m5_vue_a += (cible_a - m5_vue_a) * k; m5_vue_h += (cible_h - m5_vue_h) * k;
	float x, z; engin_local(conv, 0.0f, -0.55f, &x, &z); float y = conv->y + PLATEAU_Y + 0.95f + sinf(temps_scene * 9) * 0.02f;
	float a = conv->a + m5_vue_a;
	cine_cam(x, y, z, x + sinf(a) * 4, y + m5_vue_h * 4, z + cosf(a) * 4);
}
static void convoi_creer(float s); static void convoi_maj(float dt);
/* 24/12, dev : le réveil. D'abord vu du dehors : il dort sur le plateau, les enfants autour de lui, le convoi roule ; puis ses yeux s'ouvrent */
static void m5_couche(void) { m5_dehors = 1; patrick->etat = E_SCRIPT; patrick->k_sv = 0; patrick->k_sfin = patrick->k_sclip = patrick->clip = cs_patrick.mort; patrick->melange = 0; patrick->t = 9; patrick->a = conv->a; float x, z; engin_local(conv, 0, -2.55f, &x, &z); patrick->x = x; patrick->z = z; patrick->bx = x; patrick->bz = z; patrick->y = conv->y + PLATEAU_Y + 0.03f; }
static void m5_s0(float t, float T, int d) {   /* au bord de la route : les trois camions passent */
	static float px, pz; if (d) { float x, z; engin_local(conv, 5.0f, 27, &x, &z); px = x; pz = z; } if (t > T + 0.5f) return; m5_couche();
	cine_cam_sol(px, 1.5f, pz, conv->x, 1.6f, conv->z); cine_noir = 1 - lisse(t / 1.4f) + lisse((t - T + 0.5f) / 0.5f);
}
static void m5_s1(float t, float T, int d) {   /* au-dessus du plateau : Patrick endormi parmi les enfants */
	if (t > T + 0.5f) { m5_dehors = 0; return; } m5_couche(); float k = lisse(t / T), x, z, x2, z2; engin_local(conv, 1.0f - 0.7f * k, -5.0f + 0.7f * k, &x, &z); engin_local(conv, 0, -1.9f, &x2, &z2);
	cine_cam(x, conv->y + PLATEAU_Y + 2.1f - 0.3f * k, z, x2, conv->y + PLATEAU_Y + 0.35f, z2); cine_noir = 1 - lisse(t / 0.5f) + lisse((t - T + 0.7f) / 0.7f); static const float b[3] = {1.0f, 1.9f, 2.8f}; for (int i = 0; i < 3; i++) if (EV(b[i])) son_jouer(SON_COEUR, 0.5f, 0);
}
static void m5_yeux(float t, float T, int d) {   /* ses paupières : deux clignements, puis la lumière */
	if (d) { m5_dehors = 0; maj_rail(); m5_vue_a = 3.14f; m5_vue_h = 0.9f; } if (t > T + 0.5f) { fov = 55; return; }
	float o = 0; if (t > 0.4f && t < 1.3f) o = sinf(3.1416f * (t - 0.4f) / 0.9f) * 0.5f; if (t > 1.7f && t < 2.9f) o = sinf(3.1416f * (t - 1.7f) / 1.2f) * 0.75f; if (t > 3.2f) o = lisse((t - 3.2f) / 1.2f);
	cine_noir = 1 - o; m5_oeil(3.14f + 0.12f * sinf(t * 1.3f), 0.9f - 0.5f * lisse(t / T), 0.05f);
}
static void m5_c_repos(float t, float T, int d) { cine_noir = 0.75f * lisse(t / 0.9f) * (1 - lisse((t - T + 0.8f) / 0.8f)); m5_oeil(3.14f, 0.55f, 0.03f); }   /* il ferme les yeux un moment */
static void m5_c1(float t, float T, int d) { cine_noir = 0.25f - 0.15f * lisse(t / T) + 0.08f * sinf(t * 2); m5_oeil(3.45f, 0.45f, 0.02f); }
static void m5_c_joel(float t, float T, int d) { if (d && m5_joel) { m5_joel->k_ma = -0.35f; m5_joel->k_sfin = c_att(m5_joel); } cine_noir = 0.15f * (1 - lisse(t / T)); m5_oeil(2.8f, 0.18f, 0.05f); }
static void m5_c_enf(float t, float T, int d) { m5_oeil(3.7f, -0.3f, 0.04f); }
static void m5_c_kal(float t, float T, int d) { m5_oeil(3.44f, -0.1f, 0.06f); }
static void m5_c_route(float t, float T, int d) { if (d && m5_joel) { m5_joel->k_ma = 3.14159f; m5_joel->k_sfin = c_tir(m5_joel); } m5_oeil(3.14f, 0.05f, 0.04f); }
static void m5_c_motos(float t, float T, int d) {
	if (d && moto_vivantes() == 0) for (int k = 0; k < 2; k++) { Engin *m = k12_engin(EN_MOTO, conv->x, conv->z, conv->a); if (m) { m->chemin = 2; m->s = conv->s - 40 - k * 8; m->v = conv->v; m23_restants++; } }
	if (EV(0.3f) || EV(1.1f) || EV(1.6f)) k12_trace_son(conv->x - sinf(conv->a) * 40, conv->z - cosf(conv->a) * 40, 0);
	m5_oeil(3.14f, 0.0f, 0.06f);
}
static void m5_fin(void) { k12_enchainer = 1; k12_terminer(); }
static const Plan M5_CINE[] = {
	{-1, 4.6f, m5_s0}, {-1, 4.2f, m5_s1}, {-1, 4.6f, m5_yeux}, {R_M5_K1, 2.8f, m5_c1}, {R_M5_K2, 2.5f, m5_c_joel}, {R_M5_K3, 2.0f, m5_c_joel}, {R_M5_K4, 2.5f, m5_c_enf},
	{R_M5_K5, 3.4f, m5_c_joel}, {-1, 2.4f, m5_c_repos}, {R_M5_K6, 2.2f, m5_c_route}, {R_M5_K7, 3.0f, m5_c_kal}, {-1, 1.8f, m5_c_motos}, {R_M5_K8, 2.0f, m5_c_motos}, {R_M5_K9, 2.5f, m5_c_route},
};
static void m5_peupler(int e) {
	static float inv[11][2]; for (int i = 0; i < 11; i++) { inv[i][0] = ROUTE[10 - i][0]; inv[i][1] = ROUTE[10 - i][1]; }
	chemin_def(2, 11, (const float (*)[2])inv);
	conv = k12_engin(EN_CAMION, inv[0][0], inv[0][1], 0); conv->chemin = 2; conv->s = 10; conv->v = 4.5f;
	{ float x, z, a; chemin_pos(2, conv->s, &x, &z, &a); conv->x = x; conv->z = z; conv->a = a; }
	chemin_def(0, 11, (const float (*)[2])inv); convoi_creer(conv->s);
	plateau(1); maj_rail(); patrick->a = conv->a + 3.14f;
	armer(30, 150, 0); k12_objectif(-1);
	(void)e;
}
static void m5_maj(float dt) { if (!m5_dehors) maj_rail(); convoi_maj(dt); if (!cine_actif && !k12_fini && k12_t > 0.05f) cine_lancer(M5_CINE, sizeof M5_CINE / sizeof *M5_CINE, m5_fin); }
static void ami_charger(void) {   /* les quatre hommes qui restent, vus de tout près : chacun garde son visage et sa tenue (visages.bin) ; sans ce fichier, un seul modèle pour tous, comme avant */
	if (visages_charger()) { cl_cri = modele_clip(&so_vis[0], "mw_cri"); cl_sol = modele_clip(&so_vis[0], "mw_sol"); return; }
	if (!mod_mwamba.nb_parties && modele_charger(&mod_mwamba, "data/mwamba_fin.mkm") == 0) { cl_cri = modele_clip(&mod_mwamba, "mw_cri"); cl_sol = modele_clip(&mod_mwamba, "mw_sol"); }
}
static Modele *ami_modele(const Perso *p) { return vis_ok ? &so_vis[p->k_tenue % SO_M23] : &mod_mwamba; }
static int m7_de_pres(void); static int ami_pret(const Perso *r); static void ami_mourir(Perso *r, int coupe, int cri0, int cri1, int phrase);   /* scène de mort, plus bas */
/* ---------------------------------------------------------------- mission 07 : les hommes qui restent (forêt et collines de Pinga) */
static Perso *m7_reste; static float m7_combat;
static Perso *m7_leurres[6]; static int m7_nl;
static void m7_groupe_avance(float x, float z) {   /* pendant les cinématiques, le groupe se remet en marche */
	for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (p->x > 4000 || p->etat == E_MORT || p == patrick || p == m7_reste) continue; if (p->k_nom >= N_MERVEILLE || p->k_suit) scr_aller(p, x + (alea() - 0.5f) * 4, z + (alea() - 0.5f) * 4, 3.0f); }
}
static void m7_reprendre(void) {   /* fin de cinématique : tout le monde reprend son rôle */
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i]; if (p->x > 4000 || p->etat == E_MORT || p == patrick) continue;
		if (p == m7_reste) { if (p->k_nom == N_TSHIBANGU) continue; p->etat = E_ALERTE; p->ox = p->x; p->oz = p->z; p->bx = p->a; p->k_suit = 0; continue; }
		if (p->k_nom >= N_MERVEILLE && p->k_nom <= N_GRACE) k12_suivre(p, p->k_nom); else if (p->k_pote) k12_suivre(p, pote_rang(p));
		else if (p->type == T_FARDC && p->etat == E_SCRIPT) { p->etat = E_ALERTE; p->k_suit = 4 + p->k_nom; }
	}
}
/* Bahati, à la rivière */
static void m7_b1(float t, float T, int d) {
	if (d) { float x = m7_reste->x, z = riv_centre(x) - RIV_L - 2.5f; scr_aller(m7_reste, x, z, 4.5f); m7_reste->k_sfin = cs_fardc.tir; }
	float x = patrick->x, zc = riv_centre(x); cine_cam_sol(x + 6, 2.2f, zc + 9, x - 1, 1.0f, zc - 6);
}
static void m7_b2(float t, float T, int d) { scr_regarder(patrick, m7_reste->x, m7_reste->z); m4_sur(patrick, m7_reste); }
static void m7_b3(float t, float T, int d) {   /* la prière : gros plan, lent */
	if (d) { scr_regarder(m7_reste, patrick->x, patrick->z); scr_tenir(m7_reste, cs_fardc.arme); }
	float dx = sinf(m7_reste->a), dz = cosf(m7_reste->a), k = lisse(t / T);
	cine_cam(m7_reste->x + dx * (1.9f - 0.5f * k) - dz * 0.4f, m7_reste->y + 1.6f, m7_reste->z + dz * (1.9f - 0.5f * k) + dx * 0.4f, m7_reste->x, m7_reste->y + 1.5f, m7_reste->z);
}
static void m7_b5(float t, float T, int d) {   /* « Allez ! » : il se retourne ; les enfants traversent */
	if (d) { m7_reste->a += 3.14f; scr_tenir(m7_reste, cs_fardc.tir); m7_groupe_avance(patrick->x - 2, riv_centre(patrick->x) + RIV_L + 10); }
	float zc = riv_centre(m7_reste->x); cine_cam_sol(m7_reste->x - 3, 1.2f, zc - RIV_L - 8, m7_reste->x + 2, 1.0f, zc + 6);
}
static const Plan M7_BAHATI[] = { {R_S2_1, 2.2f, m7_b1}, {R_S2_2, 1.8f, m7_b2}, {R_S2_3, 3.0f, m7_b3}, {R_S2_4, 3.0f, m7_b3}, {R_S2_5, 2.2f, m7_b5} };
/* Tshibangu, dans la forêt : il part avec la radio pour attirer les M23 */
static void m7_t1(float t, float T, int d) {
	if (d) scr_tenir(m7_reste, cs_fardc.arme);
	float k = lisse(t / T); cine_cam(m7_reste->x - 2.5f, m7_reste->y + 0.7f + k * 0.3f, m7_reste->z - 2.0f, m7_reste->x + 6, m7_reste->y + 1.8f, m7_reste->z + 5);
}
static void m7_t2(float t, float T, int d) { if (d) scr_regarder(m7_reste, patrick->x, patrick->z); m4_sur(patrick, m7_reste); }
static void m7_t4(float t, float T, int d) { scr_regarder(patrick, m7_reste->x, m7_reste->z); m4_sur(m7_reste, patrick); }
static void m7_t5(float t, float T, int d) {   /* il court vers l'ouest */
	if (d) { scr_aller(m7_reste, m7_reste->x - 70, m7_reste->z + 25, 5.0f); son_jouer(SON_VIDE, 0.7f, 0); }
	cine_cam_sol(patrick->x + 1, 1.7f, patrick->z + 1, m7_reste->x, 1.3f, m7_reste->z);
}
static const Plan M7_TSHI[] = { {R_S3_1, 2.2f, m7_t1}, {R_S3_2, 2.2f, m7_t2}, {R_S3_3, 3.0f, m7_t2}, {R_S3_4, 1.8f, m7_t4}, {R_S3_5, 3.0f, m7_t5} };
/* Mwamba, sur la dernière colline */
static void m7_w1(float t, float T, int d) {
	if (d) { m8_poser(m7_reste, patrick->x - 1.7f, patrick->z - 1.7f, 0); m8_poser(patrick, patrick->x, patrick->z, patrick->a); scr_tenir(m7_reste, cs_fardc.arme); scr_regarder(m7_reste, patrick->x, patrick->z); scr_tenir(patrick, cs_patrick.arme); scr_regarder(patrick, m7_reste->x, m7_reste->z); }
	m4_sur(patrick, m7_reste);
}
static void m7_w_enf(float t, float T, int d) {   /* les visages des enfants, lentement */
	Perso *m = k12_nomme(t < T * 0.5f ? N_MERVEILLE : N_GRACE); if (!m) return;
	scr_regarder(m, m7_reste->x, m7_reste->z);
	float k = lisse(t / T), dx = sinf(m->a), dz = cosf(m->a);
	cine_cam(m->x + dx * (1.6f - k * 0.3f) + dz * 0.3f, m->y + 1.0f, m->z + dz * (1.6f - k * 0.3f) - dx * 0.3f, m->x, m->y + 0.9f, m->z);
}
static void m7_w_gros(float t, float T, int d) {
	float dx = sinf(m7_reste->a), dz = cosf(m7_reste->a), k = lisse(t / T);
	cine_cam(m7_reste->x + dx * (1.7f - k * 0.4f) + dz * 0.35f, m7_reste->y + 1.62f, m7_reste->z + dz * (1.7f - k * 0.4f) - dx * 0.35f, m7_reste->x, m7_reste->y + 1.52f, m7_reste->z);
}
static void m7_w_prof(float t, float T, int d) {   /* v1.6 : de profil, en contre-plongée */
	float dx = sinf(m7_reste->a), dz = cosf(m7_reste->a), k = lisse(t / T);
	cine_cam(m7_reste->x + dz * 1.9f + dx * (0.9f - k * 0.5f), m7_reste->y + 1.05f, m7_reste->z - dx * 1.9f + dz * (0.9f - k * 0.5f), m7_reste->x, m7_reste->y + 1.55f, m7_reste->z);
}
static void m7_w_ecoute(float t, float T, int d) { if (d) scr_regarder(patrick, m7_reste->x, m7_reste->z); m4_sur(m7_reste, patrick); }
static void m7_w_trois(float t, float T, int d) {   /* v1.6 : les trois enfants ensemble */
	Perso *m = k12_nomme(N_JUNIOR); if (!m) { m7_w_enf(t, T, d); return; }
	if (d) { float a = angle_vers(m7_reste->x - m->x, m7_reste->z - m->z); m->a = a; static const int q[2] = {N_MERVEILLE, N_GRACE}; for (int i = 0; i < 2; i++) { Perso *e = k12_nomme(q[i]); if (e) { float l = i ? 0.75f : -0.75f; m8_poser(e, m->x + cosf(a) * l, m->z - sinf(a) * l, a); scr_tenir(e, c_att(e)); } } }
	float k = lisse(t / T), dx = sinf(m->a), dz = cosf(m->a); cine_cam(m->x + dx * (3.0f - k * 0.7f), m->y + 1.15f, m->z + dz * (3.0f - k * 0.7f), m->x, m->y + 0.85f, m->z);
}
static void m7_w_pat(float t, float T, int d) { if (d) { scr_aller(patrick, patrick->x + (m7_reste->x - patrick->x) * 0.3f, patrick->z + (m7_reste->z - patrick->z) * 0.3f, 1.5f); } m4_sur(m7_reste, patrick); }
static void m7_w_fin(float t, float T, int d) {   /* il se retourne vers les combattants ; la caméra s'élève, le groupe part */
	if (d) { scr_aller(m7_reste, m7_reste->x - 6, m7_reste->z - 6, 2.0f); m7_reste->k_sfin = cs_fardc.tir; m7_groupe_avance(patrick->x + 10, patrick->z + 10); }
	float k = lisse(t / T); cine_cam_sol(m7_reste->x + 4 + k * 6, 2 + k * 9, m7_reste->z + 4 + k * 6, m7_reste->x, 1.0f, m7_reste->z);
}
static const Plan M7_MWAMBA[] = {
	{R_S4_1, 2.2f, m7_w1}, {R_S4_2, 3.0f, m7_w_enf}, {R_S4_3, 2.6f, m7_w_gros}, {R_S4_4, 2.4f, m7_w_ecoute}, {R_S4_5, 3.0f, m7_w_enf},
	{R_S4_6, 3.6f, m7_w_trois}, {R_S4_7, 3.0f, m7_w_prof}, {R_S4_8, 3.4f, m7_w_gros}, {R_S4_9, 1.8f, m7_w_pat}, {R_S4_10, 3.6f, m7_w_fin},
};
#define M7_FIN_X 78.0f
#define M7_FIN_Z 72.0f
/* v1.6 : la fin de Mwamba, sans un mot : il tient seul, Patrick entend les tirs s'arrêter */
#define M7_NF 6   /* combattants autour de Mwamba */
#define M7_INSTANT 0.47f   /* comme MACH_INSTANT et MACH_DUREE (machette.c, inclus plus loin) */
#define M7_DUREE 1.0f
static Perso *m7_f[M7_NF]; static float m7_f_cd;
static void m7_tirs(float cadence, int riposte) {   /* échanges de tirs entre Mwamba et les M23 qui montent */
	m7_f_cd -= 1 / 60.0f; if (m7_f_cd > 0) return; m7_f_cd = cadence;
	Perso *g = m7_f[mod_m23m.nb_parties ? (rand() & 1) * 2 : rand() % 4]; if (!g || !m7_reste) return; float x, y, z;
	if (!riposte || (rand() & 1)) { bouche(m7_reste, &x, &y, &z); ajouter_trace(x, y, z, g->x + alea() - 0.5f, g->y + 0.8f + alea() * 0.8f, g->z + alea() - 0.5f, 0xa0a0e0ff); }
	else { bouche(g, &x, &y, &z); ajouter_trace(x, y, z, m7_reste->x + alea() * 1.6f - 0.8f, m7_reste->y + 0.6f + alea() * 1.3f, m7_reste->z + alea() * 1.6f - 0.8f, 0xa040a0ff); }
	son_jouer(SON_TIR, 0.5f, alea() * 0.6f - 0.3f);
}
static void m7_f1(float t, float T, int d) {   /* par-dessus son épaule : ils montent */
	if (d) {
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_FARDC && q != m7_reste && q->etat != E_MORT && q->x < 4000) { m8_poser(q, M7_FIN_X, M7_FIN_Z, 0); scr_tenir(q, c_att(q)); } }
		m7_f_cd = 0.4f; m7_reste->k_invuln = 0; m7_reste->a = -2.0f; scr_tenir(m7_reste, cs_fardc.tir); int n = 0;
		for (int i = 0; i < nb_persos && n < M7_NF; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT && persos[i].x < 4000) m7_f[n++] = &persos[i];
		while (n < M7_NF) m7_f[n++] = k12_nouveau(T_M23, 0, 0, 0);
		for (int i = 0; i < M7_NF; i++) if (i & 1 || i > 3) a_la_machette(m7_f[i]); else au_fusil(m7_f[i]);
		for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { m8_poser(m7_f[i], m7_reste->x - 19 - (i % 2) * 4, m7_reste->z - 14 + i * 4.2f, 1.2f); scr_aller(m7_f[i], m7_reste->x - 9 - (i % 2) * 2.5f, m7_reste->z - 7 + i * 2.4f, 1.6f); m7_f[i]->k_sfin = c_tir(m7_f[i]); }
	}
	static Perso *g[3]; if (d) for (int i = 0; i < 3; i++) { g[i] = k12_nouveau(T_M23, 0, 0, 0); if (g[i]) { m8_poser(g[i], m7_reste->x - 15 - i * 2, m7_reste->z - 7 + i * 3.4f, 1.2f); scr_aller(g[i], m7_reste->x - 6.5f - i, m7_reste->z - 4.5f + i * 2.0f, 2.4f); g[i]->k_sfin = c_tir(g[i]); } }
	for (int i = 0; i < 3; i++) if (g[i] && g[i]->etat != E_MORT && (EV(0.9f + i * 0.85f) || t > T)) { float x, y, z; bouche(m7_reste, &x, &y, &z); ajouter_trace(x, y, z, g[i]->x, g[i]->y + 1.1f, g[i]->z, 0xa0a0e0ff); impact(g[i]->x, g[i]->y + 1.2f, g[i]->z, 1); g[i]->etat = E_ALERTE; blesser(g[i], 999, m7_reste->x, m7_reste->z); }   /* il en abat encore trois */
	m7_tirs(0.17f, 1); float k = lisse(t / T);
	cine_cam(m7_reste->x + 2.3f - k * 0.4f, m7_reste->y + 1.95f, m7_reste->z + 0.3f, m7_reste->x - 9, m7_reste->y + 0.9f, m7_reste->z - 3.6f);
}
#define M7_VUE_X 60.0f   /* clairière choisie sur la carte : 8 m sans arbre, face aux collines */
#define M7_VUE_Z 84.0f
static float m7_ux, m7_uz;   /* direction de la colline de Mwamba */
static void m7_place(Perso *q, float av, float la) { if (q) m8_poser(q, M7_VUE_X + m7_ux * av - m7_uz * la, M7_VUE_Z + m7_uz * av + m7_ux * la, angle_vers(-m7_ux, -m7_uz)); }
static void m7_f2(float t, float T, int d) {   /* loin de là, Patrick s'arrête et se retourne */
	if (d) {
		m7_ux = m7_reste->x - M7_VUE_X; m7_uz = m7_reste->z - M7_VUE_Z; float l = sqrtf(m7_ux * m7_ux + m7_uz * m7_uz) + 0.01f; m7_ux /= l; m7_uz /= l;
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->etat == E_MORT && q != m7_reste && (q->x - M7_VUE_X) * (q->x - M7_VUE_X) + (q->z - M7_VUE_Z) * (q->z - M7_VUE_Z) < 200) k12_retirer(q); }   /* pas de corps dans le plan */
		m7_place(patrick, 1.4f, 0); scr_aller(patrick, M7_VUE_X - m7_ux * 0.6f, M7_VUE_Z - m7_uz * 0.6f, 1.5f); patrick->k_sfin = cs_patrick.arme;
		for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); if (q) { m7_place(q, -1.6f - (i & 1) * 0.5f, 1.2f - i * 1.2f); scr_tenir(q, c_att(q)); } }
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->k_pote && q->etat != E_MORT) { m7_place(q, -2.5f - (q->k_pote & 1) * 0.6f, 1.8f - q->k_pote * 0.9f); scr_tenir(q, c_att(q)); } }
		m7_place(k12_nomme(N_MAKWALA), -3.2f, 2.0f); m7_place(k12_nomme(N_JOEL), -3.6f, -2.2f); for (int i = N_MAKWALA; i <= N_JOEL; i++) { Perso *q = k12_nomme(i); if (q) scr_tenir(q, c_att(q)); }
		m7_f_cd = 0.3f;
	}
	if (t > 1.5f) for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q == patrick || (q->k_nom >= N_MERVEILLE && q->k_nom <= N_JOEL && q->etat != E_MORT)) tourner_vers(q, angle_vers(m7_ux, m7_uz), 3.5f, 1 / 60.0f); }
	m7_f_cd -= 1 / 60.0f; if (m7_f_cd <= 0 && t < T - 1.0f) { m7_f_cd = 0.14f + alea() * 0.12f; son_jouer(SON_TIR_LOIN, 0.4f, -0.5f); }   /* puis plus rien */
	float k = lisse(t / T), av = 4.0f - k * 0.8f; cine_cam_sol(M7_VUE_X + m7_ux * av - m7_uz * 1.0f, 1.55f, M7_VUE_Z + m7_uz * av + m7_ux * 1.0f, M7_VUE_X - m7_ux, 1.2f, M7_VUE_Z - m7_uz);
}
/* 23/12, demande de dev : six M23 l'entourent et le frappent, il crie, puis il pleure, la caméra se rapproche ; puis il est à terre et on voit le ciel par ses yeux.
   Depuis 20 h 29 (dev : « criée et atroce ») : le deuxième coup lui tranche la main, le sang gicle. Sans data/mwamba_fin.mkm ou sans la machette, il tombe en plan large comme avant. */
static int m7_de_pres(void) { return cl_cri >= 0 && cl_sol >= 0 && mod_m23m.nb_parties; }
static float m7_ra;   /* direction vers laquelle il est tourné, gardée pendant les trois plans */
static const float M7_AUTOUR[M7_NF] = {-0.95f, 0.95f, -1.75f, 1.75f, -2.6f, 2.6f};   /* autour de lui ; le devant reste libre pour la caméra */
/* réglages de la scène pour l'homme en cours : ce qui est coupé, ses deux cris */
static int ami_coupe = C_MAIN, ami_cri0 = SON_CRI0, ami_cri1 = SON_CRI1;
static void ami_choc(Perso *p) { gicler(p->x, p->y + 0.25f, p->z, alea() * 2 - 1, alea() * 2 - 1, 14, 1.3f); }
static void ami_sang(int n) { gicler(m7_reste->x + (alea() - 0.5f) * 0.3f, m7_reste->y + 0.5f + alea() * 0.6f, m7_reste->z + (alea() - 0.5f) * 0.3f, alea() * 2 - 1, alea() * 2 - 1, n, 1.4f); tacher(m7_reste->x + (alea() - 0.5f) * 1.1f, m7_reste->z + (alea() - 0.5f) * 1.1f, 0.12f + alea() * 0.12f); }
static void ami_retrouver(void) {   /* fin de la scène : son modèle normal, mort, au sol */
	if (!m7_reste || m7_reste->etat == E_MORT) return;
	m7_reste->m = fardc_modele(m7_reste); m7_reste->clip = m7_reste->clip_ant = cs_fardc.mort; m7_reste->t = 9; m7_reste->melange = 0; m7_reste->k_invuln = 0; m7_reste->pv = 0; m7_reste->etat = E_MORT; m7_reste->sang_t = 2;
}
static void m7_cercle(float r) {
	for (int i = 0; i < M7_NF; i++) { Perso *q = m7_f[i]; if (!q) continue;
		float a = m7_ra + M7_AUTOUR[i]; q->x = q->ox = m7_reste->x + sinf(a) * r; q->z = q->oz = m7_reste->z + cosf(a) * r; q->y = monde_sol(q->x, q->z); q->a = a + PI2 * 2;
		scr_tenir(q, cs_m23m.tir); q->clip = cs_m23m.tir; q->melange = 0; q->t = 9; }
}
/* chaque coup de la liste est porté par deux hommes face à face ; rend 1 à l'instant où il touche */
static int m7_coups(float t, const float *c, int n) {
	int touche = 0;
	for (int k = 0; k < n; k++) {
		if (EV(c[k] - 0.10f)) son_jouer(SON_SWISH, 0.9f, k & 1 ? 0.35f : -0.35f);
		if (EV(c[k])) { touche = 1; son_jouer(SON_IMPACT, 0.75f, 0); ami_sang(18); }
	}
	for (int i = 0; i < M7_NF; i++) { Perso *q = m7_f[i]; if (!q) continue;
		float u = M7_DUREE + 1, dec = i > 3 ? 0.16f : i > 1 ? 0.07f : 0;
		for (int k = i % 2; k < n; k += 2) { float w = t - dec - c[k] + M7_INSTANT; if (w >= 0) u = w; }
		q->t = u > M7_DUREE ? M7_DUREE : u; q->melange = 0; }
	return touche;
}
static void m7_f3(float t, float T, int d) {   /* plus de balles : ils lâchent les fusils et courent sur lui */
	static int fait; if (d) { fait = 0; m7_f_cd = 0; ami_coupe = C_MAIN; ami_cri0 = SON_CRI0; ami_cri1 = SON_CRI1; if (!m7_de_pres()) cine_T = 5.2f; cine_place[0] = m7_reste->x; cine_place[1] = m7_reste->z; cine_place[2] = 4.2f; }
	if (!mod_m23m.nb_parties) {   /* sans le modèle à la machette : la fin d'avant */
		if (t < 1.1f) m7_tirs(0.13f, 1); else if (!fait) { fait = 1; blesser(m7_reste, 999, m7_f[0] ? m7_f[0]->x : 0, m7_f[0] ? m7_f[0]->z : 0); }
	} else {
		static const float cle[4] = {0.5f, 0.6f, 1.95f, 2.42f};   /* chargeur vide, ils s'élancent, le bras se lève, le coup */
		static const float la[M7_NF] = {-1.0f, 1.0f, -2.4f, 2.4f, -0.2f, 0.4f}, re[M7_NF] = {0, 0.4f, 0.5f, 0.9f, 1.9f, 3.2f};   /* place de chacun dans la course */
		if (t < cle[0]) m7_tirs(0.13f, 0);
		else if (fait == 0) { fait = 1; son_jouer(SON_VIDE, 0.8f, 0); }
		float ux = -0.83f, uz = -0.56f;   /* d'où ils viennent */
		if (fait == 1 && t > cle[1]) { fait = 2; groupe_serre = 1; for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { a_la_machette(m7_f[i]); float r = 8.6f + re[i], e = 1.45f + re[i] * 0.5f;
			m8_poser(m7_f[i], m7_reste->x + ux * r - uz * la[i] * 1.6f, m7_reste->z + uz * r + ux * la[i] * 1.6f, 1.2f); scr_aller(m7_f[i], m7_reste->x + ux * e - uz * la[i], m7_reste->z + uz * e + ux * la[i], 5.2f); m7_f[i]->k_sfin = cs_m23m.arme; } }
		if (fait == 2 && t > cle[2]) { fait = 3; for (int i = 0; i < 4; i++) if (m7_f[i]) { scr_regarder(m7_f[i], m7_reste->x, m7_reste->z); scr_tenir(m7_f[i], cs_m23m.tir); m7_f[i]->t = 0; } }
		if (fait == 3 && t > cle[3]) { fait = 4; son_jouer(SON_SWISH, 0.8f, 0); son_jouer(SON_IMPACT, 0.7f, 0);
			if (m7_de_pres()) { son_jouer(SON_GEMI, 0.9f, 0); jouer(m7_reste, cs_fardc.touche); m7_reste->k_sfin = cs_fardc.touche; } else { blesser(m7_reste, 999, m7_reste->x - 1, m7_reste->z); m7_reste->sang_t = -9; } }
	}
	float k = lisse(t / T), r = 6.4f - k * 0.7f; cine_cam_sol(m7_reste->x + r * 0.45f, 1.5f, m7_reste->z + r * 0.89f, m7_reste->x - 1.6f, 1.0f, m7_reste->z - 0.7f);
}
static void m7_f3b(float t, float T, int d) {   /* à genoux, encerclé : d'abord les coups, puis il crie, puis il pleure ; la caméra vient jusqu'à son visage */
	if (!m7_de_pres()) { cine_T = 0; return; }   /* plan sauté */
	static const float c[5] = {0.55f, 1.25f, 2.20f, 3.10f, 7.00f};   /* COUPS_CRI, CRIS et PLEURE de mwamba_glb.py ; le dernier coup le met à terre */
	if (d) { groupe_serre = 1; m7_ra = 0.47f; m7_reste->a = m7_ra; m7_reste->m = ami_modele(m7_reste); scr_tenir(m7_reste, cl_cri); m7_reste->clip = cl_cri; m7_reste->melange = 0; m7_cercle(1.4f); }
	m7_reste->t = t < 7.1f ? t : 7.1f; m7_reste->melange = 0; visage_larmes(m7_reste->m, (t - 4.2f) / 2.0f);
	if (t > T + 0.5f) return;   /* scène passée avec START */
	int h = m7_coups(t, c, 5); static float sec; if (d) sec = 0; if (h) sec = 1; else sec *= 0.9f;
	if (EV(1.25f) && (ami_coupe & (C_MAIN | C_BRAS))) { Perso av = *m7_reste; couper_membre(m7_reste, &av, ami_coupe & (C_MAIN | C_BRAS), sinf(m7_ra + 1.2f), cosf(m7_ra + 1.2f)); }   /* le deuxième coup tranche ; il hurle */
	if (EV(0.60f)) son_jouer(SON_GEMI, 1, 0);
	if (EV(1.38f)) son_jouer(ami_cri0, 1, 0);
	if (EV(3.22f)) son_jouer(ami_cri1, 1, 0);
	if (EV(4.45f)) son_jouer(SON_PLEURS0, 1, 0);
	float k = lisse(t / 3.4f), q = lisse((t - 4.2f) / 1.6f), r = 3.3f - 2.2f * k - 0.05f * q, dx = sinf(m7_ra), dz = cosf(m7_ra), l = 0.35f * (1 - k);
	fov = 55 - 14 * k - 5 * q;
	cine_cam(m7_reste->x + dx * r + dz * l, m7_reste->y + 1.5f - 0.42f * k - 0.16f * q + sinf(t * 47) * 0.03f * sec, m7_reste->z + dz * r - dx * l, m7_reste->x + dx * 0.15f + dz * sinf(t * 39) * 0.03f * sec, m7_reste->y + 0.95f + 0.2f * k - 0.03f * q, m7_reste->z + dz * 0.15f);
	cine_noir = lisse((t - T + 0.18f) / 0.18f);
}
static void m7_f3c(float t, float T, int d) {   /* à terre, par ses yeux : eux au-dessus, puis seulement le ciel */
	if (!m7_de_pres()) { cine_T = 0; return; }
	static const float c[3] = {0.47f, 1.35f, 2.30f};   /* COUPS_SOL de mwamba_glb.py */
	static float sec; static int partis;
	if (d) { sec = 0; partis = 0; groupe_serre = 1; m7_reste->a = m7_ra; m7_reste->m = ami_modele(m7_reste); visage_larmes(m7_reste->m, 1); scr_tenir(m7_reste, cl_sol); m7_reste->clip = cl_sol; m7_reste->melange = 0; m7_reste->k_saigne = 0; m7_cercle(1.25f); }
	m7_reste->t = t < 5.8f ? t : 5.8f; m7_reste->melange = 0;   /* mw_sol dure 6 s : il ne bouge plus ensuite */
	if (t > T + 0.5f) return;
	if (!partis) { if (m7_coups(t, c, 3)) sec = 1; }
	if (EV(0.55f)) son_jouer(SON_CRI2, 0.9f, 0);
	if (EV(3.5f)) son_jouer(SON_PLEURS1, 0.9f, 0);   /* ils s'en vont, il pleure encore, seul */
	if (!partis && t > 3.3f) { partis = 1; for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { float a = m7_ra + M7_AUTOUR[i]; scr_aller(m7_f[i], m7_reste->x + sinf(a) * 14, m7_reste->z + cosf(a) * 14, 1.7f); } }
	static const float b[] = {0.25f, 0.95f, 1.65f, 2.4f, 3.2f, 4.1f, 5.1f, 6.3f};   /* le cœur ralentit */
	for (int i = 0; i < 8; i++) if (EV(b[i])) son_jouer(SON_COEUR, i > 5 ? 0.6f : 0.9f, 0);
	sec *= 0.93f;
	float dx = sinf(m7_ra), dz = cosf(m7_ra), k = lisse((t - 3.2f) / 2.5f), s = sinf(t * 1.3f) * 0.05f + sinf(t * 33) * 0.05f * sec;
	float av = 0.55f - 0.25f * k, la = 0.10f * sinf(t * 0.8f) + 0.22f * k + sinf(t * 29) * 0.06f * sec;   /* le regard : un peu vers ses pieds, puis droit vers le haut, la tête roule */
	fov = 74; roulis = s; plan_proche = 0.2f;
	float x = m7_reste->x - dx * 0.68f, z = m7_reste->z - dz * 0.68f, y = m7_reste->y + 0.38f + sinf(t * 2.1f) * 0.008f;
	cine_cam(x, y, z, x + dx * av + dz * la, y + 1, z + dz * av - dx * la);
	float n = 1 - lisse(t / 0.35f), f = lisse((t - T + 1.9f) / 1.7f), cl = t > 4.4f && t < 4.8f ? sinf((t - 4.4f) / 0.4f * PI2 * 2) : 0;   /* il ouvre les yeux, un battement de paupières, puis le noir */
	if (sec * 0.45f > n) n = sec * 0.45f; if (cl > n) n = cl; cine_noir = f > n ? f : n;
}
/* 23/12, 20 h 29, demande de dev : la mort de chaque ami de Patrick qui reste pour que les autres survivent est montrée, criée et atroce.
   Kalume (mission 6), Bahati et Tshibangu (mission 7) : trois plans, quand Patrick est déjà loin. Six M23 l'encerclent, le deuxième coup tranche, il hurle ; puis au ras du sol.
   Pendant la scène, le reste de la carte est figé (cine_seuls, main.c) : personne n'est blessé ailleurs. */
static Perso *lu_g[4]; static int lu_fait;
static int ami_dans_scene(const Perso *p) { if (p == m7_reste) return 1; for (int i = 0; i < 4; i++) if (p == lu_g[i]) return 1; for (int i = 0; i < M7_NF; i++) if (p == m7_f[i]) return 1; return 0; }
static int ami_engin(float x, float z) {   /* un camion ou une moto à cet endroit ? */
	for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].type) for (int k = -1; k <= 1; k++) { float ex, ez; engin_local(&engins[i], 0, k * 2.6f, &ex, &ez); if ((x - ex) * (x - ex) + (z - ez) * (z - ez) < 2.6f * 2.6f) return 1; }
	return 0;
}
static float ami_libre(float a, float r) { for (float u = 1.5f; u <= r; u += 1.5f) if (ami_engin(m7_reste->x + sinf(a) * u, m7_reste->z + cosf(a) * u)) return 0; return monde_vue_libre(m7_reste->x + sinf(a) * r, m7_reste->y + 1.3f, m7_reste->z + cosf(a) * r, m7_reste->x, m7_reste->y + 1.0f, m7_reste->z); }
static void ami_preparer(void) {
	cine_seuls = 1; groupe_serre = 1; m7_reste->k_invuln = 1;
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && !q->k_mont && (q->x - m7_reste->x) * (q->x - m7_reste->x) + (q->z - m7_reste->z) * (q->z - m7_reste->z) < 40 * 40 && dist_p(q) > 14) k12_retirer(q); }   /* ses poursuivants : remplacés par les six */
	if (m7_reste->k_nom == N_KALUME && conv) { float x, z; engin_local(conv, -4.5f, -9.5f, &x, &z); m7_reste->x = m7_reste->ox = x; m7_reste->z = m7_reste->oz = z; m7_reste->y = monde_sol(x, z); }   /* sorti de derrière le camion, qui cacherait tout */
	m7_ra = m7_reste->a; float mieux = -1;   /* côté d'où la caméra voit bien : pas d'arbre ni de mur devant */
	for (int k = 0; k < 12; k++) { float a = k * PI / 6 + 0.2f, n = ami_libre(a, 6.4f) * 3 + ami_libre(a, 3.3f) * 2 + ami_libre(a + 0.45f, 6.4f) + ami_libre(a - 0.45f, 6.4f) + ami_libre(a + PI, 8); if (n > mieux) { mieux = n; m7_ra = a; } }
	m7_reste->a = m7_ra + PI; scr_tenir(m7_reste, cs_fardc.tir); cine_place[0] = m7_reste->x; cine_place[1] = m7_reste->z; cine_place[2] = 4.2f;
}
static void ami_0(float t, float T, int d) {   /* la phrase du scénario, sur lui : il tient encore, seul */
	static const float c[4] = {0.9f, 1.05f, 1.9f, 2.6f};
	if (d) ami_preparer();
	if (t > T + 0.5f) return;
	for (int i = 0; i < 4; i++) if (EV(c[i])) son_jouer(SON_TIR, 0.6f, 0);
	float a = m7_ra + 0.75f - 0.25f * lisse(t / T), r = 4.4f; fov = 55;
	cine_cam_sol(m7_reste->x + sinf(a) * r, 1.5f, m7_reste->z + cosf(a) * r, m7_reste->x - sinf(m7_ra), 1.15f, m7_reste->z - cosf(m7_ra));
	cine_noir = 1 - lisse(t / 0.3f);
}
static void ami_1(float t, float T, int d) {   /* plan large : ils courent sur lui */
	static int fait; static const float la[M7_NF] = {-0.9f, 0.9f, -2.2f, 2.2f, -0.2f, 0.5f}, re[M7_NF] = {0, 0.4f, 0.5f, 0.9f, 1.8f, 3.0f};
	if (d) {
		fait = 0; if (!cine_seuls) ami_preparer();
		for (int i = 0; i < M7_NF; i++) { m7_f[i] = k12_nouveau(T_M23, 0, 0, 0); if (m7_f[i]) a_la_machette(m7_f[i]); }
		float ux = -sinf(m7_ra), uz = -cosf(m7_ra);
		for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { float r = 9.0f + re[i], e = 1.45f + re[i] * 0.5f; m8_poser(m7_f[i], m7_reste->x + ux * r - uz * la[i] * 1.6f, m7_reste->z + uz * r + ux * la[i] * 1.6f, m7_ra);
			scr_aller(m7_f[i], m7_reste->x + ux * e - uz * la[i], m7_reste->z + uz * e + ux * la[i], 5.2f); m7_f[i]->k_sfin = cs_m23m.arme; }
	}
	if (t > T + 0.5f) return;
	if (EV(0.15f) || EV(0.32f)) son_jouer(SON_TIR, 0.6f, 0);
	if (EV(0.55f)) son_jouer(SON_VIDE, 0.9f, 0);
	if (fait == 0 && t > 1.45f) { fait = 1; for (int i = 0; i < 4; i++) if (m7_f[i]) { scr_regarder(m7_f[i], m7_reste->x, m7_reste->z); scr_tenir(m7_f[i], cs_m23m.tir); m7_f[i]->t = 0; } }
	if (fait == 1 && t > 1.92f) { fait = 2; son_jouer(SON_SWISH, 0.9f, 0); son_jouer(SON_IMPACT, 0.8f, 0); son_jouer(SON_GEMI, 1, 0); ami_sang(24); jouer(m7_reste, cs_fardc.touche); m7_reste->k_sfin = cs_fardc.touche; }
	float k = lisse(t / T), r = 6.2f - k * 1.2f, a = m7_ra + 0.25f; fov = 55;
	cine_cam_sol(m7_reste->x + sinf(a) * r, 1.45f, m7_reste->z + cosf(a) * r, m7_reste->x - sinf(m7_ra) * 1.2f, 1.05f, m7_reste->z - cosf(m7_ra) * 1.2f);
	cine_noir = cine_i == 0 ? 1 - lisse(t / 0.3f) : 0;
}
static void ami_2(float t, float T, int d) {   /* encerclé, à genoux : le même plan que Mwamba, sans les pleurs */
	if (d) { float a = m7_ra; m7_f3b(0, 99, 1); m7_ra = a; m7_reste->a = a; m7_cercle(1.4f); return; }
	if (t > T + 0.5f) return;
	m7_f3b(t, 99, 0); cine_noir = lisse((t - T + 0.12f) / 0.12f);
}
/* 24/12, dev : « l'autre doit perdre la tête ». À genoux, tenu, un seul coup de côté ; le corps reste droit un instant, puis tombe ; la caméra finit sur la tête, au sol. */
static void ami_tete(float t, float T, const float *c) {
	static const float *b; static int partis; Perso *p = m7_reste; if (t < 0.05f) { b = 0; partis = 0; }
	if (t < 2.2f) m7_coups(t, c, 3);
	if (EV(1.05f)) { Perso av = *p; b = couper_tete(p, &av, sinf(m7_ra + 1.3f), cosf(m7_ra + 1.3f)); son_arreter(ami_cri1); }
	if (t < 1.75f) { p->clip = cl_cri; p->t = 3.4f + (t < 1 ? t * 0.8f : 0.8f); p->melange = 0; }
	else { float k = (t - 1.75f) / 0.6f; p->clip_ant = cl_cri; p->t_ant = 4.2f; p->clip = cl_sol; p->t = 5.8f; p->melange = k < 1 ? 1 - k * k : 0; if (EV(2.3f)) { son_jouer(SON_PAS1, 1, 0); tacher(p->x, p->z, 0.35f); } }
	if (!partis && t > 2.6f) { partis = 1; for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { float a = m7_ra + M7_AUTOUR[i]; if (cosf(a - m7_ra) > 0.3f) a = m7_ra + (i & 1 ? 1.9f : -1.9f); scr_aller(m7_f[i], p->x + sinf(a) * 14, p->z + cosf(a) * 14, 1.9f); } }
	float k = b ? lisse((t - 2.0f) / 1.4f) : 0, a = m7_ra + 0.2f, r = 3.1f - 0.3f * lisse(t / T); fov = 52 - 8 * k;
	float ex = p->x + sinf(a) * r, ez = p->z + cosf(a) * r, cx = p->x, cz = p->z, ch = 0.95f - 0.35f * lisse((t - 1.6f) / 0.8f);
	if (b) { cx += (b[0] - cx) * k; cz += (b[2] - cz) * k; ch += (0.12f - ch) * k; float f = 1.35f; ex += (b[0] + sinf(a) * f - ex) * k; ez += (b[2] + cosf(a) * f - ez) * k; }
	cine_cam_sol(ex, 1.0f - 0.55f * k, ez, cx, ch, cz); cine_noir = lisse((t - T + 0.9f) / 0.8f);
}
static void ami_3(float t, float T, int d) {   /* au ras du sol : les derniers coups, puis ils s'en vont */
	static const float c[3] = {0.40f, 1.05f, 1.70f}; static float sec; static int partis;
	if (d) {
		sec = 0; partis = 0; m7_reste->k_saigne = 0;
		m7_reste->clip = m7_reste->k_sfin = m7_reste->k_sclip = ami_coupe & (C_CORPS | C_TETE) ? cl_cri : cl_sol;
		m7_reste->melange = 0; m7_cercle(1.35f);
		if (!(ami_coupe & (C_CORPS | C_TETE))) for (int i = 4; i < M7_NF; i++) if (m7_f[i]) {   /* les deux derniers laissent la vue libre du côté de la tête */
			float b = m7_ra + (i & 1 ? 2.05f : -2.05f); m7_f[i]->x = m7_f[i]->ox = m7_reste->x + sinf(b) * 1.7f; m7_f[i]->z = m7_f[i]->oz = m7_reste->z + cosf(b) * 1.7f; m7_f[i]->y = monde_sol(m7_f[i]->x, m7_f[i]->z); m7_f[i]->a = b + PI2 * 2; }
	}
	if (t > T + 0.5f) return;
	if (ami_coupe & C_TETE) { ami_tete(t, T, c); return; }
	m7_reste->melange = 0; m7_reste->t = ami_coupe & C_CORPS ? 3.4f + (t < 1.0f ? t * 0.8f : 0.8f) : t < 3.3f ? 2.0f + t * 1.15f : 5.8f;
	if (!partis && m7_coups(t, c, 3)) sec = 1;
	sec *= 0.92f;
	if ((ami_coupe & C_CORPS) && EV(1.05f)) { Perso av = *m7_reste; couper_corps(m7_reste, &av, sinf(m7_ra + 1.9f), cosf(m7_ra + 1.9f)); }
	if (!partis && t > 2.75f) { partis = 1; for (int i = 0; i < M7_NF; i++) if (m7_f[i]) { float a = m7_ra + (i > 3 && !(ami_coupe & C_CORPS) ? (i & 1 ? 1.9f : -1.9f) : M7_AUTOUR[i]); scr_aller(m7_f[i], m7_reste->x + sinf(a) * 14, m7_reste->z + cosf(a) * 14, 1.9f); } }
	if (ami_coupe & C_CORPS) {   /* coupé en deux : de face, près du sol */
		float a = m7_ra + 0.18f, r = 3.0f - 0.5f * lisse(t / T); fov = 50;
		cine_cam_sol(m7_reste->x + sinf(a) * r, 0.42f + sinf(t * 47) * 0.02f * sec, m7_reste->z + cosf(a) * r, m7_reste->x, 0.50f - 0.2f * lisse((t - 1.2f) / 1.2f), m7_reste->z);
	} else {   /* couché sur le dos : du côté de la tête, penché sur lui */
		float a = m7_ra + PI - 0.22f, r = 2.5f - 0.5f * lisse(t / T); fov = 55;
		cine_cam_sol(m7_reste->x + sinf(a) * r, 1.45f + sinf(t * 47) * 0.02f * sec, m7_reste->z + cosf(a) * r, m7_reste->x, 0.2f, m7_reste->z);
	}
	cine_noir = lisse((t - T + 0.9f) / 0.8f);
}
static void ami_fin(void) {
	for (int i = 0; i < M7_NF; i++) { if (m7_f[i]) k12_retirer(m7_f[i]); m7_f[i] = 0; }
	ami_retrouver(); fov = 55; roulis = 0; groupe_serre = 0; cine_seuls = 0;
}
static Plan ami_plans[4];
static const Plan AMI_MORT[4] = { {-1, 3.2f, ami_0}, {-1, 2.5f, ami_1}, {-1, 4.35f, ami_2}, {-1, 4.6f, ami_3} };
static int ami_pret(const Perso *r) { return r && r->x < 4000 && r->etat != E_MORT && r->k_invuln && m7_de_pres() && !cine_actif && k12_ligne < 0; }
/* phrase : ligne du scénario dite sur le premier plan, ou -1 (la scène commence alors à la course des M23) */
static void ami_mourir(Perso *r, int coupe, int cri0, int cri1, int phrase) {
	m7_reste = r; ami_coupe = coupe; ami_cri0 = cri0; ami_cri1 = cri1; int n = phrase < 0;
	for (int i = 0; i < 4; i++) ami_plans[i] = AMI_MORT[i];
	if (coupe & C_TETE) ami_plans[3].duree = 5.8f;
	ami_plans[0].rep = phrase; cine_lancer(ami_plans + n, 4 - n, ami_fin); cine_noir = 1;
}
#include "mission6.c"
static void m7_f4(float t, float T, int d) {   /* de dos, face aux collines ; la caméra s'élève */
	if (d) {
		scr_tenir(patrick, cs_patrick.arme); fov = 55; roulis = 0; plan_proche = 0.3f; groupe_serre = 0;
		ami_retrouver();
		if (mod_m23m.nb_parties) m7_reste->sang_t = -9;
	}
	float k = lisse(t / T), av = -7.0f - k * 1.5f; cine_cam_sol(M7_VUE_X + m7_ux * av + m7_uz * 0.8f, 1.9f + k * 2.6f, M7_VUE_Z + m7_uz * av - m7_ux * 0.8f, M7_VUE_X + m7_ux * 6, 1.4f - k * 0.7f, M7_VUE_Z + m7_uz * 6);
	cine_noir = lisse((t - T + 1.4f) / 1.4f); if (m7_de_pres() && t < 0.9f) cine_noir = 1 - lisse(t / 0.9f);
}
static void m7_f_fin(void) { k12_noir_fin = 1; k12_terminer(); }
static const Plan M7_FINALE[] = { {-1, 3.4f, m7_f1}, {-1, 3.8f, m7_f2}, {-1, 3.0f, m7_f3}, {-1, 7.25f, m7_f3b}, {-1, 7.4f, m7_f3c}, {-1, 4.4f, m7_f4} };
#define M7_NB_PLANS ((int)(sizeof M7_FINALE / sizeof M7_FINALE[0]))
#define M7_FORET_X (-38.0f)
#define M7_FORET_Z (-18.0f)
#define M7_COL_X 30.0f
#define M7_COL_Z 22.0f
static void m7_peupler(int e) {
	ami_charger();
	armer(30, 210, 2); k12_riviere = 1; m7_reste = 0; m7_combat = 0; m7_nl = 0;
	float sx = e == 0 ? -104 : e == 1 ? -88 : -20, sz = e == 0 ? -128 : e == 1 ? -52 : -5;
	patrick->x = sx; patrick->z = sz; patrick->a = e == 2 ? 0.8f : 0.1f;
	enfants(sx - 1, sz - 3, 1);
	static const int noms[5] = {N_MAKWALA, N_JOEL, N_BAHATI, N_TSHIBANGU, N_MWAMBA};
	for (int i = 0; i < 5; i++) {
		if ((e >= 1 && noms[i] == N_BAHATI) || (e >= 2 && noms[i] == N_TSHIBANGU)) continue;
		Perso *f = k12_fardc(sx + (i % 3 - 1) * 1.8f, sz - 5 - (i / 3) * 1.8f, 0.1f, noms[i], 1); if (f) f->k_suit = 4 + noms[i];
	}
	{ static const float ent[3][2] = {{-14, -16}, {70, 0}, {74, 26}}; poste_autour(M7_COL_X, M7_COL_Z, ent, 3, 0, 0); }   /* la dernière colline */
	{ static const AbriPlan rive[] = {{AB_TRONC, -103.5f, -97, 3.0f}, {AB_TRONC, -92, -97.5f, 3.3f}}; if (e == 0) ABRIS(rive); }   /* troncs couchés devant la rivière : Bahati et nous face à la forêt */
	k12_objectif(e == 0 ? R_M7_OBJ1 : e == 1 ? R_M7_OBJ2 : R_M7_OBJ3);
}
static void m7_cine_fin(void) { m7_reprendre(); lu_fait = 0; if (m7_reste) m7_reste->k_heros = 1; }
static void m7_maj(float dt) {
	if (cine_actif) return;
	/* 24/12, dev : il reste ; nous fuyons ; quelques mètres plus loin, on le voit se battre ; les M23 tirent toujours sur Patrick ; plus loin encore, sa mort */
	lu_depuis += dt; poste_caisse(dt);
	if (m7_reste && m7_reste->x < 4000 && m7_de_pres() && m7_combat < 600) {
		int n = m7_reste->k_nom; float d = dist_p(m7_reste);
		if (!lu_fait && d > (n == N_TSHIBANGU ? 20 : 13) && ami_pret(m7_reste)) { ami_lutter(m7_reste, n == N_BAHATI ? 1 : n == N_TSHIBANGU ? 2 : 3, 0); return; }
		if (lu_fait && n == N_BAHATI && ((lu_depuis > 15 && d > 34) || d > 78) && ami_pret(m7_reste)) { ami_mourir(m7_reste, C_TETE, SON_BAHATI0, SON_BAHATI1, R_S2_6); return; }
		if (lu_fait && n == N_TSHIBANGU && ((lu_depuis > 13 && d > 38) || d > 78) && ami_pret(m7_reste)) { m7_nl = 0; ami_mourir(m7_reste, C_MAIN | C_CORPS, SON_TSHIBANGU0, SON_TSHIBANGU1, R_S3_6); return; }
	} else if (m7_reste && m7_reste->k_nom == N_BAHATI && m7_reste->x < 4000 && dist_p(m7_reste) > 24) assaut_machette(m7_reste);
	/* étape 0 : la rivière */
	if (k12_etape == 0) {
		if (!m7_reste && patrick->z > riv_centre(patrick->x) - 18 && m7_combat == 0) {
			m7_combat = 0.01f;
			static const float e[3][2] = {{-120, -150}, {-100, -158}, {-82, -148}};
			vague(e, 3, 6, 6);
			k12_m23(-60, -46, -PI2, 1);
		}
		if (m7_combat > 0 && !m7_reste) {
			m7_combat += dt;
			if (m7_combat > 7) { m7_reste = k12_nomme(N_BAHATI); if (m7_reste) cine_lancer(M7_BAHATI, 5, m7_cine_fin); }
		}
		if (m7_reste && patrick->z > riv_centre(patrick->x) + RIV_L + 14) { k12_point(1); k12_objectif(R_M7_OBJ2); }
		return;
	}
	/* sacrifice resté en arrière : quand Patrick est loin, il disparaît, on entend les tirs s'éloigner */
	if (m7_reste && m7_reste->k_nom != N_MWAMBA && m7_reste->x < 4000 && reste_fini(m7_reste, m7_de_pres() ? 85 : 46)) {
		if (m7_reste->etat != E_MORT) k12_echo(m7_reste->x, m7_reste->z, 14);
		retirer_m23_loin(m7_reste->x, m7_reste->z, 50);
		for (int i = 0; i < m7_nl; i++) if (m7_leurres[i]->type == T_M23 && m7_leurres[i]->etat != E_MORT) k12_retirer(m7_leurres[i]);
		int n = m7_reste->k_nom, vu = m7_reste->etat == E_MORT && m7_de_pres(); k12_retirer(m7_reste); m7_reste = 0; m7_nl = 0;
		if (!vu && n == N_BAHATI) k12_dire_ensuite(R_S2_6);   /* scène vue : la phrase y a déjà été dite */
		if (!vu && n == N_TSHIBANGU) k12_dire_ensuite(R_S3_6);
	}
	if (k12_etape == 1) {
		if (m7_combat < 100 && zone(M7_FORET_X, M7_FORET_Z, 24)) {
			m7_combat = 100;
			static const float a[2][2] = {{-12, -44}, {-16, -36}}, b[2][2] = {{-72, 2}, {-66, 8}};
			vague(a, 2, 4, 5);
			m7_nl = 0; for (int k = 0; k < 4; k++) { Perso *q = k12_m23(b[k & 1][0] + (alea() - 0.5f) * 5, b[k & 1][1] + (alea() - 0.5f) * 5, 0, 1); if (q) m7_leurres[m7_nl++] = q; }
		}
		if (m7_combat >= 100 && m7_combat < 200) {
			m7_combat += dt;
			if (m7_combat > 109) {
				m7_combat = 200; m7_reste = k12_nomme(N_TSHIBANGU);
				if (m7_reste) { cine_lancer(M7_TSHI, 5, m7_cine_fin); }
			}
		}
		if (m7_combat >= 200) {
			if (m7_reste && m7_reste->etat == E_ALERTE && !lu_fait) { m7_reste->etat = E_SCRIPT; m7_reste->k_sv = 5; m7_reste->k_sclip = cs_fardc.course; m7_reste->k_sfin = cs_fardc.tir; }   /* il continue sa course */
			for (int i = 0; i < m7_nl; i++) if (m7_reste) m7_leurres[i]->k_vise = m7_reste;
			int restants = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && !q->k_vise) restants++; }
			if (restants == 0 && k12_tp > 0) { k12_point(2); k12_objectif(R_M7_OBJ3); m7_combat = 300; }
		}
		return;
	}
	if (k12_etape == 2) {
#ifdef TEST_FIN7   /* essais : aller droit à la fin de la mission 7 (Mwamba) */
		if (m7_combat < 400 && k12_tp > 0.5f) { patrick->x = M7_COL_X; patrick->z = M7_COL_Z + 6; m7_combat = 409.9f; }
		else if (m7_combat >= 500 && m7_combat < 600) { patrick->x = M7_FIN_X; patrick->z = M7_FIN_Z; }
#endif
		if (m7_combat < 400 && zone(M7_COL_X, M7_COL_Z, 30)) {
			m7_combat = 400;
			static const float a[3][2] = {{-14, -16}, {-8, -26}, {-22, -6}};
			vague(a, 3, 7, 6); k12_m23(70, 0, -PI2, 1); k12_m23(74, 8, -PI2, 1);
		}
		if (m7_combat >= 400 && m7_combat < 500) {
			m7_combat += dt;
			if (m7_combat > 410) { m7_combat = 500; m7_reste = k12_nomme(N_MWAMBA); if (m7_reste) cine_lancer(M7_MWAMBA, sizeof M7_MWAMBA / sizeof *M7_MWAMBA, m7_cine_fin); }
		}
		if (m7_combat >= 500) {
			for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && m7_reste && q->x < M7_COL_X - 5) q->k_vise = m7_reste; }
			if (zone(M7_FIN_X, M7_FIN_Z, 14)) { if (m7_reste && m7_combat < 600) { m7_combat = 600; cine_lancer(M7_FINALE, M7_NB_PLANS, m7_f_fin); return; } if (!cine_actif && !k12_fini) k12_terminer(); }
		}
	}
}

/* ---------------------------------------------------------------- mission 08 : la zone de regroupement (camps) */
static Engin *m8_c[2]; static Perso *m8_sold[5];
static int k12_fin_partie;
static void m8_fin(void) { k12_terminer(); }   /* 26/12 : la première partie s'arrête au camp assiégé (partie_camp.c) */
static void m8_c0(float t, float T, int d) {
	if (d) {
		for (int k = 0; k < 2; k++) if (m8_c[k]) { m8_c[k]->chemin = 1 + k; m8_c[k]->v = 6; }
		/* le groupe se resserre autour de Patrick (en demi-cercle, face à lui) */
		static const int noms[5] = {N_MAKWALA, N_JOEL, N_MERVEILLE, N_JUNIOR, N_GRACE};
		static const float pos[5][2] = {{-2.2f, -1.2f}, {2.4f, -1.6f}, {-1.0f, -2.2f}, {1.1f, -2.5f}, {0.1f, -2.9f}};
		for (int i = 0; i < 5; i++) { Perso *q = k12_nomme(noms[i]); if (!q) continue;
			q->x = patrick->x + pos[i][0]; q->z = patrick->z + pos[i][1]; monde_pousser(&q->x, &q->z, 0.35f); q->y = monde_sol(q->x, q->z);
			scr_tenir(q, c_att(q)); scr_regarder(q, patrick->x, patrick->z); }
		patrick->a = 3.14159f;
	}
	for (int k = 0; k < 2; k++) if (m8_c[k] && m8_c[k]->s >= chemin_long(1 + k)) { m8_c[k]->v = 0; m8_c[k]->chemin = -1; }
	cine_cam_sol(patrick->x - 4, 2.2f, patrick->z + 3, m8_c[0] ? m8_c[0]->x : 0, 1.5f, m8_c[0] ? m8_c[0]->z : 100);
}
static void m8_c1(float t, float T, int d) {
	m8_c0(t, T, 0);
	if (d) for (int i = 0; i < 5; i++) { Engin *c = m8_c[i & 1]; if (!c) continue; float x, z; engin_local(c, (i % 3 - 1) * 1.0f, -4.5f, &x, &z); m8_sold[i] = k12_fardc(x, z, c->a + 3.14f, N_FARDC, 1); scr_aller(m8_sold[i], x + (i - 2) * 2.0f, z + 4, 1.2f); }
	Perso *m = k12_nomme(N_MAKWALA); if (m) m4_sur(patrick, m);
}
static void m8_c2(float t, float T, int d) {   /* Patrick cherche les visages */
	if (!m8_sold[0]) return;
	int k = (int)(t / T * 4.99f); if (k > 4) k = 4; Perso *s = m8_sold[k] ? m8_sold[k] : m8_sold[0];
	scr_regarder(patrick, s->x, s->z); m4_sur(patrick, s);
}
static void m8_sur(int nom, int vers) { Perso *a = k12_nomme(nom); if (!a) return; if (vers) { scr_regarder(patrick, a->x, a->z); scr_regarder(a, patrick->x, patrick->z); m4_sur(patrick, a); } else m4_sur(a, patrick); }
static void m8_c3(float t, float T, int d) { m8_sur(N_JOEL, 1); }
static void m8_c4(float t, float T, int d) { m8_sur(N_GRACE, 1); }
static void m8_c5(float t, float T, int d) { m8_sur(N_GRACE, 0); }
static void m8_c6(float t, float T, int d) { m8_sur(N_MERVEILLE, 1); }
static void m8_c7(float t, float T, int d) { m8_sur(N_MERVEILLE, 0); }
static void m8_c8(float t, float T, int d) { m8_sur(N_MAKWALA, 1); float k = lisse((t - T + 1.5f) / 1.5f); cine_noir = k; }
static const Plan M8_CINE[] = {
	{-1, 4.0f, m8_c0}, {R_M8_K1, 2.5f, m8_c1}, {R_M8_K2, 4.5f, m8_c2}, {R_M8_K3, 2.5f, m8_c3}, {R_M8_K4, 2.6f, m8_c4}, {R_M8_K5, 2.8f, m8_c5},
	{R_M8_K6, 2.2f, m8_c6}, {R_M8_K7, 2.0f, m8_c7}, {R_M8_K8, 3.6f, m8_c8},
};
/* v1.5 : la fuite vers les camps. Étapes (= points de contrôle) :
   0 marche avec la colonne ; 1 attaque des motos et du pick-up ; 2 l'eau pour Grâce ; 3 Espoir cherche sa mère ; 4 les camions du regroupement */
#define M8_COL 10
#define M8_EPX (-66.0f)
#define M8_EPZ 70.0f          /* épave du camion : seul abri au milieu de la plaine */
#define M8_GX (-21.0f)
#define M8_GZ 41.0f           /* là où Grâce attend, devant le poste de santé */
static Perso *m8_col[M8_COL], *m8_espoir, *m8_mere, *m8_chef; static Engin *m8_pick, *m8_jeep, *m8_cam;
static int m8_vu, m8_vague, m8_eau; static float m8_pas, m8_danger;
static const float M8_LISIERE[3][2] = {{-34, 110}, {-54, 111}, {-14, 106}};
static float m8_zroute(float x) {   /* tracé de la marche à travers la plaine */
	static const float r[5][2] = {{-128, 62}, {-92, 70}, {-62, 78}, {-36, 74}, {-12, 56}};
	for (int i = 1; i < 5; i++) if (x < r[i][0] || i == 4) { float u = (x - r[i - 1][0]) / (r[i][0] - r[i - 1][0]); return r[i - 1][1] + (r[i][1] - r[i - 1][1]) * (u < 0 ? 0 : u > 1 ? 1 : u); }
	return 56;
}
static float m8_lat(int i) { return (float)((i * 7) % 5 - 2) * 1.5f; }
static void m8_poser(Perso *p, float x, float z, float a) { if (!p) return; p->x = p->ox = x; p->z = p->oz = z; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z); p->a = a; p->k_mont = 0; }
static void m8_reprendre(int suivre) {   /* après une cinématique : enfants et soldats reviennent derrière Patrick (ou restent sur place) */
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->etat == E_MORT || q == patrick || (!q->k_pote && (!q->k_nom || q->k_nom > N_JOEL))) continue;
		if (q->type == T_CIVIL) { q->etat = suivre ? E_SUIT : E_SCRIPT; q->k_suit = !suivre ? 0 : q->k_pote ? pote_rang(q) : q->k_nom; if (!suivre) scr_tenir(q, c_att(q)); }
		else { q->etat = E_ALERTE; q->k_suit = suivre ? q->k_nom : 0; q->ox = q->x; q->oz = q->z; } }
	fil_reset(); fil_maj();
}
static void m8_colonne(float x0, float ecart) {
	static const int mods[M8_COL] = {1, 3, 0, 1, 0, 3, 1, 0, 2, 1};
	for (int i = 0; i < M8_COL; i++) { float x = x0 - i * ecart; m8_col[i] = k12_civil(mods[i], x, m8_zroute(x) + m8_lat(i), PI2, 1); }
}
static void m8_marcher(float v) {   /* la colonne avance, chacun à son pas ; elle attend Patrick s'il traîne */
	for (int i = 0; i < M8_COL; i++) { Perso *q = m8_col[i]; if (!q || q->etat == E_MORT) continue;
		if (q->x > -50 || q->x > patrick->x + 18) { scr_tenir(q, c_att(q)); continue; }
		float x = q->x + 6; scr_aller(q, x, m8_zroute(x) + m8_lat(i), v + (i % 3) * 0.08f); }
}
static void m8_epaves(void) {   /* un camion et un 4x4 abandonnés au milieu de la plaine */
	Engin *c = k12_engin(EN_CAMION, M8_EPX, M8_EPZ, 2.45f), *j = k12_engin(EN_JEEP, -76.0f, 77.0f, 1.0f);
	if (c) { c->detruit = 1; c->roul = 0.05f; monde_boite_ajouter(c->x, c->z, 1.3f, 3.4f, c->a, 2.3f); feu_ajouter(c->x + 2.0f, c->y + 1.2f, c->z - 1.8f, 0.6f, 1.2f); }
	if (j) { j->detruit = 1; monde_boite_ajouter(j->x, j->z, 0.9f, 2.0f, j->a, 1.6f); }
}
static void m8_se_cacher(void) {
	int k = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_CIVIL || q->etat == E_MORT || q->x > 4000) continue;
		q->etat = E_ABRI; q->k_suit = 0; q->k_mont = 0; q->bx = -70.5f - (k % 5) * 1.3f; q->bz = 66.5f - (k / 5) * 1.5f - (k % 5) * 0.5f; q->cote = PI2 - 0.8f + (k % 3) * 0.4f; k++; }
}
static void m8_ennemis(int arrives) {   /* trois motos puis le pick-up, par la piste de la forêt ; arrives : déjà dans la plaine (reprise au point de contrôle) */
	static const float tour[12][2] = {{0, 156}, {0, 116}, {-28, 99}, {-42, 82}, {-43, 60}, {-60, 48}, {-82, 49}, {-95, 64}, {-92, 86}, {-72, 98}, {-52, 95}, {-42, 82}};
	static const float pk[4][2] = {{0, 158}, {0, 118}, {-26, 100}, {-49, 84}};
	chemin_def(1, 12, tour); chemin_def(2, 4, pk);
	for (int i = 0; i < 3; i++) { Engin *m = k12_engin(EN_MOTO, 0, 156, 3.14f); if (!m) continue; m->chemin = 1; m->boucle = (int)chemins[1].l[3]; m->s = (arrives ? 60 : 24) - i * 7; m->v = 9; m->tir_cd = 3 + i; chemin_pos(1, m->s, &m->x, &m->z, &m->a); m->y = monde_sol(m->x, m->z); nb_m23_total++; }
	m8_pick = k12_engin(EN_PICKUP, 0, 158, 3.14f); if (!m8_pick) return;
	m8_pick->chemin = 2; m8_pick->s = arrives ? 30 : 0; m8_pick->v = arrives ? 9 : 0; m8_pick->tir_cd = 2.5f; m8_pick->a = 3.14f;
	Perso *g = k12_m23(0, 150, 3.14f, 0); if (g) { monter(g, m8_pick, 0, -1.45f); m8_pick->tireur = (int)(g - persos) + 1; servir_mitr(g, m8_pick); }
}
/* --- cinématique d'ouverture : la colonne des déplacés */
static void m8_a1(float t, float T, int d) {
	if (d) { for (int i = 0; i < M8_COL; i++) if (m8_col[i]) { float x = m8_col[i]->x + 26; scr_aller(m8_col[i], x, m8_zroute(x) + m8_lat(i), 1.05f); }
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q == patrick || (q->k_nom && q->k_nom <= N_JOEL)) scr_aller(q, q->x + 26, m8_zroute(q->x + 26) + (q->z - m8_zroute(q->x)), 1.05f); } }
	float k = lisse(t / T); cine_cam_sol(-95.5f + k * 1.5f, 1.2f + k * 0.4f, 72.5f, -106, 1.2f, 66.5f);
}
static void m8_a2(float t, float T, int d) {   /* le long de la colonne, à hauteur d'enfant */
	Perso *q = m8_col[4] ? m8_col[4] : patrick; cine_cam_sol(q->x + 3.2f - t * 0.25f, 1.15f, q->z - 5.0f, q->x - 1.0f, 1.0f, q->z + 1);
}
static void m8_duo(int a, int b) {   /* a parle, b écoute ; ils marchent toujours : caméra devant eux */
	Perso *p = a ? k12_nomme(a) : patrick, *q = b ? k12_nomme(b) : patrick; if (!p || !q) return;
	float h = p->type == T_CIVIL ? 0.95f : 1.5f, mx = p->x * 0.65f + q->x * 0.35f, mz = p->z * 0.65f + q->z * 0.35f;
	cine_cam_sol(mx + 2.7f, h + 0.15f, mz + 0.9f, mx, h, mz);
}
static void m8_a3(float t, float T, int d) { if (d) { Perso *g = k12_nomme(N_GRACE); if (g) { m8_poser(g, patrick->x + 0.1f, patrick->z + 1.0f, PI2); scr_aller(g, g->x + 20, g->z, 1.05f); } } m8_duo(N_GRACE, 0); }
static void m8_a4(float t, float T, int d) { m8_duo(0, N_GRACE); }
static void m8_a5(float t, float T, int d) { m8_duo(N_MAKWALA, 0); }
static void m8_a_fin(void) { m8_reprendre(1); k12_objectif(R_M8_OBJ_A); k12_but(-62, 78, 9); k12_dire_ensuite(R_M8_V1); k12_dire_ensuite(R_M8_V2); k12_tp = 0; }
static const Plan M8_CINE_A[] = {{R_M8_A1, 5.0f, m8_a1}, {R_M8_A2, 4.0f, m8_a2}, {R_M8_A3, 3.0f, m8_a3}, {R_M8_A4, 3.0f, m8_a4}, {R_M8_A5, 3.4f, m8_a5}};
/* --- cinématique de l'attaque */
static void m8_b1(float t, float T, int d) {
	if (d) {
		m8_poser(patrick, -66, 78.5f, 1.2f); scr_tenir(patrick, cs_patrick.arme);
		static const float pos[5][2] = {{-68.5f, 77.5f}, {-69.6f, 79.0f}, {-68.0f, 80.2f}, {-63.8f, 76.6f}, {-64.4f, 80.6f}};
		for (int i = 0; i < 5; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); m8_poser(q, pos[i][0], pos[i][1], 1.2f); scr_tenir(q, q ? c_att(q) : 0); }
		for (int i = 0; i < M8_COL; i++) if (m8_col[i] && m8_col[i]->etat != E_MORT) { m8_poser(m8_col[i], -59.0f - (i % 5) * 2.2f, 74.0f + (i / 5) * 7.5f + (i % 2), 1.2f); scr_tenir(m8_col[i], c_att(m8_col[i])); }
		son_jouer(SON_TIR_LOIN, 0.5f, 0.3f);
	}
	Perso *j = k12_nomme(N_JOEL); if (!j) return; if (t > 0.6f) { scr_regarder(j, 0, 116); scr_regarder(patrick, 0, 116); }
	cine_cam_sol(j->x + 2.2f, 1.6f, j->z + 1.5f, j->x, 1.55f, j->z);
}
static void m8_b2(float t, float T, int d) {   /* les Honda sortent de la forêt */
	if (d) m8_ennemis(0);
	Engin *m = 0; for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO) { m = &engins[i]; break; }
	if (m) cine_cam_sol(-5.5f, 0.8f, 113, m->x, 0.9f, m->z);
}
static void m8_b3(float t, float T, int d) {   /* le pick-up et sa mitrailleuse */
	if (d && m8_pick) { m8_pick->s = 12; m8_pick->v = 8; }
	if (m8_pick) { float k = lisse(t / T); cine_cam_sol(m8_pick->x - 5.5f + k * 1.5f, 1.3f, m8_pick->z - 6.5f, m8_pick->x, 1.4f, m8_pick->z); }
}
static void m8_b4(float t, float T, int d) { if (d) m8_se_cacher(); if (t > 0.2f) scr_regarder(patrick, -40, 95); cine_cam_sol(-72, 2.3f, 87, -68, 0.9f, 72); }
static void m8_combat(void) {
	m8_vague = 0; m8_danger = 5; k12_tp = 0;
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_FARDC || q->etat == E_MORT || q->x > 4000) continue; q->etat = E_ALERTE; q->k_suit = 0; int m = q->k_nom == N_MAKWALA; q->ox = m ? -68.8f : -79.0f; q->oz = m ? 75.0f : 78.5f; q->bx = 0.9f; }
	vague(M8_LISIERE, 3, 4, 4); k12_objectif(R_M8_OBJ_B); k12_but_r = 0; fil_reset(); fil_maj();
	k12_dire_ensuite(R_M8_V3);
}
static void m8_b_fin(void) { if (m8_pick && m8_pick->s < 30) m8_pick->s = 30; m8_poser(patrick, -72.8f, 75.0f, 1.05f); k12_point(1); m8_combat(); }
static const Plan M8_CINE_B[] = {{R_M8_B1, 3.0f, m8_b1}, {-1, 3.4f, m8_b2}, {R_M8_B2, 3.6f, m8_b3}, {R_M8_B3, 3.0f, m8_b4}};
/* --- cinématique des renforts : 4x4 et camion venus du camp */
static void m8_c1b(float t, float T, int d) {
	if (d) {
		static const float r[4][2] = {{-14, 42}, {-18, 61}, {-38, 73}, {-53, 76}}; chemin_def(3, 4, r);
		m8_jeep = k12_engin(EN_JEEP, r[0][0], r[0][1], 0); if (m8_jeep) { m8_jeep->chemin = 3; m8_jeep->s = 12; m8_jeep->v = 9; }
		m8_cam = k12_engin(EN_CAMION, r[0][0], r[0][1], 0); if (m8_cam) { m8_cam->chemin = 3; m8_cam->s = 1; m8_cam->v = 8.4f; }
		scr_regarder(patrick, -40, 74);
	}
	if (m8_jeep) cine_cam_sol(-46, 1.1f, 69.5f, m8_jeep->x, 1.2f, m8_jeep->z);
}
static void m8_convoi(void) {
	if (m8_jeep && m8_jeep->s >= chemin_long(3)) m8_jeep->v = 0;
	if (m8_cam && m8_cam->s >= chemin_long(3) - 9) m8_cam->v = 0;
}
static void m8_c2b(float t, float T, int d) {
	if (d) {
		if (m8_jeep) m8_jeep->s = chemin_long(3); if (m8_cam) m8_cam->s = chemin_long(3) - 9; m8_convoi();
		m8_chef = k12_fardc(-54.5f, 78.6f, -PI2, N_FARDC, 1); Perso *m = k12_nomme(N_MAKWALA); m8_poser(m, -58.0f, 78.4f, PI2); m8_poser(patrick, -59.0f, 80.2f, PI2);
		if (m8_chef) scr_tenir(m8_chef, c_att(m8_chef)); if (m) { scr_tenir(m, c_att(m)); scr_regarder(m, -54.5f, 78.6f); }
	}
	Perso *m = k12_nomme(N_MAKWALA); if (m && m8_chef) { scr_regarder(m8_chef, m->x, m->z); m4_sur(m, m8_chef); }
}
static void m8_c3b(float t, float T, int d) { Perso *m = k12_nomme(N_MAKWALA); if (m && m8_chef) m4_sur(m8_chef, m); }
static void m8_camp(int e);
static void m8_c4b(float t, float T, int d) {   /* le camp vu d'en haut, des tentes jusqu'à l'horizon */
	if (d) m8_camp(2);
	float k = lisse(t / T); static const float a[6] = {-26, 6.5f, 74, 6, 1.0f, 18}, b[6] = {-17, 9.0f, 66, 8, 1.0f, 4}; cine_cam_de(k, a, b);
	cine_noir = lisse((t - T + 0.8f) / 0.8f);
}
static void m8_c_fin(void) { k12_point(2); cine_noir = 0; }
static const Plan M8_CINE_C[] = {{R_M8_C1, 4.6f, m8_c1b}, {R_M8_C2, 3.2f, m8_c2b}, {R_M8_C3, 3.6f, m8_c3b}, {R_M8_C4, 5.4f, m8_c4b}};
/* --- Espoir et sa mère */
static void m8_d1(float t, float T, int d) {
	if (d && m8_mere && m8_espoir) { m8_poser(m8_espoir, m8_mere->x + 4.2f, m8_mere->z + 1.6f, -PI2); scr_aller(m8_espoir, m8_mere->x + 0.75f, m8_mere->z + 0.25f, 3.2f); m8_poser(patrick, m8_mere->x + 6.0f, m8_mere->z + 2.6f, -PI2); scr_tenir(patrick, cs_patrick.arme); }
	if (!m8_mere || !m8_espoir) return; scr_regarder(m8_mere, m8_espoir->x, m8_espoir->z);
	cine_cam_sol(m8_mere->x + 2.6f, 1.35f, m8_mere->z - 1.8f, m8_mere->x + 0.2f, 1.15f, m8_mere->z + 0.1f);
}
static void m8_d2(float t, float T, int d) { if (!m8_mere) return; if (d && m8_espoir) { m8_poser(m8_espoir, m8_mere->x + 0.55f, m8_mere->z + 0.2f, -PI2); scr_tenir(m8_espoir, c_att(m8_espoir)); scr_regarder(m8_espoir, m8_mere->x, m8_mere->z); } cine_cam_sol(m8_mere->x + 1.2f, 1.0f, m8_mere->z + 2.6f - t * 0.1f, m8_mere->x + 0.3f, 0.95f, m8_mere->z); }
static void m8_d3(float t, float T, int d) {
	Perso *j = k12_nomme(N_JUNIOR); if (!j) return;
	if (d) { static const float o[3][2] = {{1.6f, -0.9f}, {1.5f, 0.3f}, {1.9f, 1.3f}}; for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); m8_poser(q, patrick->x + o[i][0], patrick->z + o[i][1], 0); if (q) { scr_tenir(q, c_att(q)); scr_regarder(q, patrick->x, patrick->z); } } scr_regarder(patrick, j->x, j->z); }
	m4_sur(patrick, j);
}
static void m8_d4(float t, float T, int d) { Perso *j = k12_nomme(N_JUNIOR); if (j) m4_sur(j, patrick); cine_noir = lisse((t - T + 0.6f) / 0.6f); }
static void m8_d_fin(void) {
	cine_noir = 0; k12_point(4); if (m8_espoir) { m8_espoir->k_suit = 0; scr_tenir(m8_espoir, c_att(m8_espoir)); }
	for (int i = 0; i < 2; i++) { Perso *q = k12_nomme(N_MAKWALA + i); m8_poser(q, patrick->x + 2.5f + i, patrick->z + 2.5f, 0); }
	m8_reprendre(1); k12_objectif(R_M8_OBJ_G); k12_but(-14, 60, 8);
}
static const Plan M8_CINE_D[] = {{R_M8_D1, 3.4f, m8_d1}, {R_M8_D2, 2.4f, m8_d2}, {R_M8_D3, 3.2f, m8_d3}, {R_M8_D4, 3.8f, m8_d4}};

static void m8_camp(int e) {   /* le camp : habitants entre les tentes, 4x4 et camion garés à l'entrée */
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 || (persos[i].type == T_CIVIL && !persos[i].k_nom && !persos[i].k_pote)) k12_retirer(&persos[i]);
	for (int i = 0; i < nb_persos; i++) if (persos[i].k_pote) m8_poser(&persos[i], M8_GX - 1.0f + (persos[i].k_pote & 1) * 2.4f, M8_GZ + 1.6f + persos[i].k_pote * 0.7f, 2.6f + persos[i].k_pote);
	k12_retirer(m8_chef); m8_chef = 0; memset(engins, 0, sizeof engins); monde_boites_reset(); feu_vider_extra(); m8_pick = m8_jeep = m8_cam = 0; m23_restants = 0; nb_m23_total = 0;
	static const float gar[2][3] = {{-24, 66, 0.5f}, {-33, 71, 0.9f}};
	for (int i = 0; i < 2; i++) { Engin *g = k12_engin(i ? EN_CAMION : EN_JEEP, gar[i][0], gar[i][1], gar[i][2]); if (g) monde_boite_ajouter(g->x, g->z, i ? 1.3f : 0.9f, i ? 3.4f : 2.0f, g->a, i ? 2.3f : 1.7f); }
	static const float civ[12][3] = {{0, 20, 1}, {3, 27, 0}, {-5, 28, 3}, {12, 22, 1}, {20, 42, 0}, {23, 43, 1}, {14, 40, 3}, {-12, 14, 0}, {-32, 40, 1}, {-6, 46, 3}, {-20, 4, 1}, {8, 4, 0}};
	for (int i = 0; i < 12; i++) k12_civil((int)civ[i][2], civ[i][0], civ[i][1], alea() * 6, 0);
	Perso *s = k12_fardc(-20.5f, 62.5f, 2.6f, N_FARDC, 1); if (s) s->bx = 2.6f; s = k12_fardc(-10, 63, 0, N_FARDC, 1); if (s) s->bx = 0;
	m8_poser(k12_nomme(N_GRACE), M8_GX, M8_GZ, 0.6f); m8_poser(k12_nomme(N_MERVEILLE), M8_GX - 1.2f, M8_GZ + 0.5f, 0.9f); m8_poser(k12_nomme(N_JUNIOR), M8_GX - 0.4f, M8_GZ - 1.3f, 0.3f);
	m8_poser(k12_nomme(N_MAKWALA), -15, 57, 3.0f); m8_poser(k12_nomme(N_JOEL), -17.5f, 58, 2.6f);
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC && persos[i].k_nom < N_FARDC) persos[i].bx = persos[i].a;
	for (int i = 0; i < nb_persos; i++) persos[i].k_prot = 0;   /* à l'abri : plus de compteur d'habitants */
	m8_reprendre(0); m8_poser(patrick, -14, 52, 3.4f); patrick->pv = 100;
	m8_eau = 0; m8_mere = k12_civil(1, -40, 20, 0.8f, 0); if (m8_mere) scr_tenir(m8_mere, c_att(m8_mere));
	m8_espoir = k12_civil(2, 5, 12, 0.4f, 0); if (m8_espoir) { m8_espoir->k_nom = N_ESPOIR; m8_espoir->k_invuln = 1; scr_tenir(m8_espoir, c_peur(m8_espoir)); }
	if (e == 2) { k12_bidon = 1; k12_bidon_x = 17.5f; k12_bidon_z = 44.0f; k12_objectif(R_M8_OBJ_C); k12_but(17.5f, 44, 2); }
	if (e == 3) { m8_poser(patrick, M8_GX + 1.5f, M8_GZ - 1.5f, 1.6f); k12_objectif(R_M8_OBJ_E); k12_but(5, 12, 3); }
	if (e == 4) { m8_poser(patrick, -34, 22.6f, 1.2f); m8_poser(m8_espoir, -39.4f, 20.2f, -PI2); scr_tenir(m8_espoir, c_att(m8_espoir)); m8_poser(k12_nomme(N_MERVEILLE), -32, 23, 0); m8_poser(k12_nomme(N_JUNIOR), -32, 21, 0); m8_poser(k12_nomme(N_GRACE), -33, 24, 0); m8_poser(k12_nomme(N_MAKWALA), -31, 25, 0); m8_poser(k12_nomme(N_JOEL), -30, 24, 0); m8_reprendre(1); k12_objectif(R_M8_OBJ_G); k12_but(-14, 60, 8); }
	fil_reset(); fil_maj();
}
static void m8_peupler(int e) {
	armer(30, 150, 3); k12_prot_max = 4; m8_vu = e > 0; m8_vague = 0; m8_pas = 0; m8_pick = m8_jeep = m8_cam = 0; m8_c[0] = m8_c[1] = 0; m8_chef = m8_espoir = m8_mere = 0; memset(m8_col, 0, sizeof m8_col); memset(m8_sold, 0, sizeof m8_sold);
	patrick->x = -112; patrick->z = m8_zroute(-112) - 1; patrick->a = PI2;
	enfants(-115, 66, 1);
	Perso *m = k12_fardc(-110, 63, PI2, N_MAKWALA, 1), *j = k12_fardc(-118, 67, PI2, N_JOEL, 1); if (m) m->k_suit = 4; if (j) j->k_suit = 5;
	if (e >= 2) { m8_camp(e); return; }
	m8_colonne(e ? -60 : -101, e ? 1.8f : 2.3f); m8_epaves(); k12_objectif(R_M8_OBJ_A);
	if (e == 1) { patrick->x = -72.8f; patrick->z = 75.0f; patrick->a = 1.05f; m8_poser(m, -68.8f, 75.0f, 0.9f); m8_poser(j, -79.0f, 78.5f, 0.9f); m8_se_cacher(); for (int i = 0; i < nb_persos; i++) if (persos[i].etat == E_ABRI) { persos[i].x = persos[i].bx; persos[i].z = persos[i].bz; persos[i].y = monde_sol(persos[i].x, persos[i].z); } m8_ennemis(1); m8_combat(); }
}
static void m8_maj(float dt) {
	if (cine_actif) { m8_convoi(); return; }
	if (!m8_vu) { m8_vu = 1; cine_lancer(M8_CINE_A, sizeof M8_CINE_A / sizeof *M8_CINE_A, m8_a_fin); return; }
	switch (k12_etape) {
	case 0:
		m8_pas -= dt; if (m8_pas <= 0) { m8_pas = 0.7f; m8_marcher(1.25f); }
		if (zone(-62, 78, 9) || patrick->x > -60) cine_lancer(M8_CINE_B, sizeof M8_CINE_B / sizeof *M8_CINE_B, m8_b_fin);
		break;
	case 1: {
		int n = k12_m23_vivants() + moto_vivantes();
		if (!m8_vague && (k12_tp > 24 || n <= 2)) { m8_vague = 1; vague(M8_LISIERE, 3, 4, 4); k12_dire_ensuite(R_M8_V4); n += 4; }
		m8_danger -= dt;
		if (m8_danger <= 0) {   /* un tireur qui approche des familles tire sur elles */
			m8_danger = 3.5f; Perso *g = m23_proche(-73, 65, 17, 0, 0), *v[M8_COL]; int k = 0;
			for (int i = 0; i < M8_COL; i++) if (m8_col[i] && m8_col[i]->etat != E_MORT) v[k++] = m8_col[i];
			if (g && k) { Perso *c = v[rand() % k]; float bx, by, bz; bouche(g, &bx, &by, &bz); ajouter_trace(bx, by, bz, c->x, c->y + 0.8f, c->z, 0xa040a0ff); blesser(c, 20, g->x, g->z); impact(c->x, c->y + 0.8f, c->z, 1); k12_trace_son(g->x, g->z, 1); }
		}
		if (m8_vague && n == 0 && k12_tp > 6) { k12_nfile = 0; cine_lancer(M8_CINE_C, sizeof M8_CINE_C / sizeof *M8_CINE_C, m8_c_fin); }
		break; }
	case 2:
		if (k12_bidon && zone(k12_bidon_x, k12_bidon_z, 1.9f)) { k12_bidon = 0; m8_eau = 1; annoncer("Bidon d'eau ramassé", 2); k12_objectif(R_M8_OBJ_D); k12_but(M8_GX, M8_GZ, 3); }
		if (m8_eau && zone(M8_GX, M8_GZ, 3.2f)) { m8_eau = 0; Perso *g = k12_nomme(N_GRACE); if (g) scr_regarder(g, patrick->x, patrick->z); k12_bidon = 1; k12_bidon_x = M8_GX + 0.7f; k12_bidon_z = M8_GZ + 0.5f;
			k12_point(3); k12_dire_ensuite(R_M8_V5); k12_objectif(R_M8_OBJ_E); k12_but(5, 12, 3); }
		break;
	case 3:
		if (m8_espoir && m8_espoir->etat == E_SCRIPT && zone(m8_espoir->x, m8_espoir->z, 3.2f)) { k12_suivre(m8_espoir, 1); fil_reset(); fil_maj(); k12_dire_ensuite(R_M8_V6); k12_dire_ensuite(R_M8_V7); k12_objectif(R_M8_OBJ_F); k12_but(-40, 20, 5); }
		if (m8_espoir && m8_espoir->etat == E_SUIT && zone(-40, 20, 5.5f)) { k12_nfile = 0; k12_but_r = 0; cine_lancer(M8_CINE_D, sizeof M8_CINE_D / sizeof *M8_CINE_D, m8_d_fin); }
		break;
	case 4:
		if (zone(-14, 60, 8)) {
			static const float c1[3][2] = {{0, 152}, {-2, 112}, {-12, 86}}, c2[3][2] = {{0, 158}, {2, 120}, {-2, 94}};
			chemin_def(1, 3, c1); chemin_def(2, 3, c2); m8_c[0] = k12_engin(EN_CAMION, c1[0][0], c1[0][1], 3.1f); m8_c[1] = k12_engin(EN_CAMION, c2[0][0], c2[0][1], 3.1f);
			for (int k = 0; k < 2; k++) if (m8_c[k]) m8_c[k]->s = 38;
			k12_etape = 5; k12_but_r = 0; cine_lancer(M8_CINE, sizeof M8_CINE / sizeof *M8_CINE, m8_fin);
		}
	}
}

#include "partie2.c"
#include "partie_camp.c"   /* 26/12 : missions 14 à 18, jouées entre la 07 et la fin de la première partie */

/* ================================================================== aiguillage */

static void ruban(float ax, float ay, float az, float bx, float by, float bz, float l, float l2, u32 c, float dx, float dz); static int foule_vue; static float b_us;   /* temps de calcul de la bataille */
#include "bataille.c"      /* 26/12, soir : mission 19, la grande bataille d'ouverture */
#include "mission_dl.c"   /* missions téléchargées */
static void k12_peupler(void) {
	memset(engins, 0, sizeof engins); monde_boites_reset(); feu_vider_extra(); k12_prot_max = 3; k12_but_r = 0; k12_bidon = 0; k12_lac = 0; lac_z0 = 56; lac_clair = 1; postes_reset(); camp_reset();
	k12_fini = k12_echec_prot = 0; k12_prot_morts = 0; k12_obj = -1; k12_minuteur = -1; k12_t = 0; k12_tp = 0; k12_sans_ak = 0; k12_ak_pose = 0;
	k12_echo_t = 0; k12_nfile = 0; k12_ligne = -1; k12_enchainer = 0; k12_rail = 0; k12_volant = 0; k12_riviere = 0; k12_ralenti = 1; k12_noir_fin = 0; k12_fin_partie = 0; k12_compte = k12_compte_max = 0; k12_helico = 0; if (camp.mission == 19) b_charger(); else b_rendre();
	cine_actif = 0; cine_noir = 0; fov = 55; son_voix_stop(); rail_lz = -2.2f; cine_place[2] = 0; monde_plantes_remettre();
	k12_etape = k12_etape_depart;
	patrick->k_invuln = 0;
	switch (camp.mission) {
	case 1: m1_peupler(k12_etape); break; case 2: m2_peupler(k12_etape); break; case 3: m3_peupler(k12_etape); break; case 4: m4_peupler(k12_etape); break;
	case 5: m5_peupler(k12_etape); break; case 6: m6_peupler(k12_etape); break; case 7: m7_peupler(k12_etape); break; case 8: m8_peupler(k12_etape); break;
	case 9: m9_peupler(k12_etape); break; case 10: m10_peupler(k12_etape); break; case 11: m11_peupler(k12_etape); break; case 12: m12_peupler(k12_etape); break; case 13: m13_peupler(k12_etape); break;
	case 14: m14_peupler(k12_etape); break; case 15: m15_peupler(k12_etape); break; case 16: m16_peupler(k12_etape); break; case 17: m17_peupler(k12_etape); break; case 18: m18_peupler(k12_etape); break; case 19: m19_peupler(k12_etape); break; case M_DL: dl_peupler(k12_etape); break;
	}
	k12_prot_max += DIF->pertes;
	monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z); patrick->ox = patrick->x; patrick->oz = patrick->z;
	fil_reset(); fil_maj();
	for (int i = 0; i < nb_persos; i++) if (persos[i].etat == E_SUIT || persos[i].k_suit) { /* déjà derrière lui */ }
}
#ifdef TEST_AUTO
/* test : pilote automatique (Patrick marche vers le but de l'étape et élimine le M23 le plus proche toutes les 2,5 s) */
static float auto_cd;
/* chemin vers un but en contournant les murs : distances calculées sur une grille de 2 m depuis le but (missions 09 à 13) */
#define AG 160
static u16 ag_d[AG * AG]; static u8 ag_b[AG * AG]; static float ag_gx = 1e9f, ag_gz; static int ag_m;
static void auto_chemin(float *gx, float *gz) {
	static int file[AG * AG];
	if (ag_m != camp.mission) { ag_m = camp.mission; ag_gx = 1e9f; for (int j = 0; j < AG; j++) for (int i = 0; i < AG; i++) { float x = i * 2 - 159, z = j * 2 - 159, ax = x, az = z; monde_pousser(&ax, &az, 0.5f); ag_b[j * AG + i] = fabsf(ax - x) + fabsf(az - z) > 0.05f || (k12_lac && monde_sol(x, z) < LAC_Y - 0.4f); } }
	if (fabsf(ag_gx - *gx) + fabsf(ag_gz - *gz) > 2) {
		ag_gx = *gx; ag_gz = *gz; memset(ag_d, 0xff, sizeof ag_d); int q0 = 0, q1 = 0, bi = -1; float bd = 1e9f;
		for (int j = 0; j < AG; j++) for (int i = 0; i < AG; i++) if (!ag_b[j * AG + i]) { float dx = i * 2 - 159 - *gx, dz = j * 2 - 159 - *gz; if (dx * dx + dz * dz < bd) { bd = dx * dx + dz * dz; bi = j * AG + i; } }
		if (bi < 0) return; ag_d[bi] = 0; file[q1++] = bi;
		while (q0 < q1) { int c = file[q0++], ci = c % AG, cj = c / AG; static const int V[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
			for (int k = 0; k < 4; k++) { int i = ci + V[k][0], j = cj + V[k][1], n = j * AG + i; if (i < 0 || j < 0 || i >= AG || j >= AG || ag_b[n] || ag_d[n] != 0xffff) continue; ag_d[n] = ag_d[c] + 1; file[q1++] = n; } }
	}
	int pi = (int)((patrick->x + 160) / 2), pj = (int)((patrick->z + 160) / 2), best = 0xffff, bi = pi, bj = pj;
	for (int j = pj - 1; j <= pj + 1; j++) for (int i = pi - 1; i <= pi + 1; i++) if (i >= 0 && j >= 0 && i < AG && j < AG && ag_d[j * AG + i] < best) { best = ag_d[j * AG + i]; bi = i; bj = j; }
	if (best > 1 && best != 0xffff) { *gx = bi * 2 - 159; *gz = bj * 2 - 159; }
}
static void k12_test_auto(float dt) {
	{ static float der = -9; if (fabsf(k12_t - der) > 2) { der = k12_t; FILE *fa = fopen("ms0:/auto.txt", "a"); if (fa) { fprintf(fa, "AUTO m%d e%d ph%d t=%.1f tp=%.1f pos=%.0f,%.0f but=%.0f,%.0f m23=%d pv=%d perdus=%d cine=%d min=%.0f persos=%d ips=%.0f tues=%d bat=%.0f persos=%d/%d decor=%d/%d foule=%d\n", camp.mission, k12_etape, p2_phase, k12_t, k12_tp, patrick->x, patrick->z, k12_but_x, k12_but_z, p2_ennemis(), patrick->pv, k12_prot_morts, cine_actif, k12_minuteur, nb_persos, ips_lisse, b_tues, b_us, perso_stat_tris, perso_stat_appels, monde_stat_tris, monde_stat_appels, foule_vue); fclose(fa); } } }
	if (camp.mission == 19) m19_auto(dt);
	if (cine_actif || k12_fini || k12_rail || k12_volant) {
		if (k12_rail && camp.mission == 14) m14_auto(dt);
		else if (k12_rail && (camp.mission == 6 || camp.mission == 11)) {   /* rail : abattre les motos */
			auto_cd -= dt; if (auto_cd <= 0) { auto_cd = 1.2f; for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && !engins[i].detruit && engins[i].s > conv->s - 40) { engins[i].pv -= 34; impact(engins[i].x, engins[i].y + 0.9f, engins[i].z, 1); son_jouer(SON_TIR, 0.5f, 0); break; } }
		}
		return;
	}
	float gx = patrick->x, gz = patrick->z; int bouger = 1;
	Perso *m = m23_proche(patrick->x, patrick->z, 60, 0, 0);
	switch (camp.mission) {
	case 1: if (k12_etape == 0) { if (k12_ak_pose) { gx = k12_ak_x; gz = k12_ak_z; } else if (m1_pillard) { gx = m1_pillard->x; gz = m1_pillard->z - 1.5f; } }
		else if (k12_etape == 1) { gx = -9; gz = -55; } else if (k12_etape == 2 && k12_obj != R_E_OBJ2) { gx = -8.5f; gz = 5.5f; } else { gx = EG_X; gz = 70.8f; }
#ifdef TEST_TIREUR
		if (k12_etape >= 3) { gx = -13.6f; gz = 66.6f; }
#endif
		if (k12_etape == 2 && fabsf(gx - patrick->x) + fabsf(gz - patrick->z) > 1.5f) auto_chemin(&gx, &gz); break;
	case 2: if (k12_etape == 0) { gx = -48; gz = 22; } else { gx = -43; gz = 31; } if (fabsf(gx - patrick->x) + fabsf(gz - patrick->z) > 1.5f) auto_chemin(&gx, &gz); break;
#ifdef TEST_FUITE_X   /* essai : rejoindre la forêt ailleurs qu'au repère */
	case 6: gx = TEST_FUITE_X; gz = TEST_FUITE_Z; break;
#else
	case 6: gx = FORET_X; gz = FORET_Z; break;
#endif
	case 7: if (k12_etape == 0) { gx = -88; gz = -40; } else if (k12_etape == 1) { gx = M7_FORET_X; gz = M7_FORET_Z; } else if (m7_combat < 500) { gx = M7_COL_X; gz = M7_COL_Z; } else { gx = M7_FIN_X; gz = M7_FIN_Z; } break;
	case 8: if (k12_etape == 1) { bouger = 0; for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && !engins[i].detruit && k12_tp > 9 + i * 3) engins[i].pv = 0; } else if (k12_but_r > 0) { gx = k12_but_x; gz = k12_but_z; } else bouger = 0; break;
	default:   /* missions 09 à 13 : va au but affiché ; les véhicules tombent après un délai */
		if (k12_but_r > 0 && (k12_but_r < 20 || but_actif())) { gx = k12_but_x; gz = k12_but_z; } else bouger = 0;
		for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && !engins[i].detruit && !engins[i].seul && engins[i].role != 1 && (engins[i].type == EN_MOTO || engins[i].type == EN_PICKUP)) { float ax = engins[i].x - patrick->x, az = engins[i].z - patrick->z; if (ax * ax + az * az < 45 * 45 && engins[i].t > 9 + i) engins[i].pv = 0; }
		if (bouger && (fabsf(gx - patrick->x) + fabsf(gz - patrick->z) > 1.5f)) auto_chemin(&gx, &gz);
		{ static float bx, bz, bt; bt += dt; if (bt > 1.5f) { if (fabsf(bx - patrick->x) + fabsf(bz - patrick->z) < 0.6f && bouger) { patrick->x = gx; patrick->z = gz; } bx = patrick->x; bz = patrick->z; bt = 0; } }
	}
	float dx = gx - patrick->x, dz = gz - patrick->z, d = sqrtf(dx * dx + dz * dz);
	if (bouger && d > 1.0f) {
		float v = 5.0f * k12_ralenti * dt; if (v > d) v = d;
		patrick->x += dx / d * v; patrick->z += dz / d * v; patrick->a = angle_vers(dx, dz);
		monde_pousser(&patrick->x, &patrick->z, 0.4f); patrick->y = monde_sol(patrick->x, patrick->z) - (k12_ralenti < 1 ? 0.35f : 0);
		jouer(patrick, c_cou(patrick));
	}
	else if (m) patrick->a += ecart_angle(patrick->a, angle_vers(m->x - patrick->x, m->z - patrick->z)) * (dt * 4 > 1 ? 1 : dt * 4);
#ifdef TEST_TIREUR   /* essai d'équilibre : un joueur moyen, 3 balles par seconde, 45 % au but, il recharge, il s'accroupit entre deux rafales */
	{ static float ch, rec, rep; static int n, fin; if (rec > 0) { rec -= dt; accroupi = 1; return; } rep -= dt; accroupi = rep < 0; if (rep < -1.5f) rep = 2.5f; if (accroupi) return;
	  if ((ch -= dt) > 0) return; ch = 0.33f; float bx, by, bz; bouche(patrick, &bx, &by, &bz); Perso *v = m23_proche(patrick->x, patrick->z, 60, 1, patrick->y + 1.5f); if (!v || k12_sans_ak) { if (m && m == m1_pillard && dist_p(m) < 3) blesser(m, 999, patrick->x, patrick->z); return; }
	  float d = dist_p(v); if (alea() < 0.62f - d / 130) blesser(v, 34, patrick->x, patrick->z); ajouter_trace(bx, by, bz, v->x, v->y + 1.2f, v->z, 0xa0a0e0ff); fin++; if (++n >= 30) { n = 0; rec = 2.6f; FILE *f = fopen("ms0:/tireur.txt", "a"); if (f) { fprintf(f, "t=%.0f balles=%d pv=%d porte=%.0f vivants=%d etape=%d\n", k12_t, fin, patrick->pv, postes_porte, k12_m23_vivants(), k12_etape); fclose(f); } } return; }
#endif
	auto_cd -= dt;
	if (auto_cd <= 0 && m && (camp.mission != 1 || !k12_sans_ak || m == m1_pillard) && !(camp.mission == 1 && k12_sans_ak && dist_p(m) > 3)) {
		auto_cd = 2.5f; float bx, by, bz; bouche(patrick, &bx, &by, &bz);
		ajouter_trace(bx, by, bz, m->x, m->y + 1.2f, m->z, 0xa0a0e0ff); blesser(m, 999, patrick->x, patrick->z); son_jouer(SON_TIR, 0.6f, 0);
	}
}
#endif
/* 24/12, dev : « mettre dans le radar un truc qui indique où aller ». But des missions 01 à 08, recalculé à chaque image d'après l'état du scénario
   (les missions 09 à 13 posent le leur par p2_obj). Un grand rayon = une position à tenir : le repère ne sert que si Patrick s'en éloigne. */
static void reperes_maj(void) {
	switch (camp.mission) {
	case 1:
		if (k12_etape == 0 && k12_ak_pose) k12_but(k12_ak_x, k12_ak_z, 1.5f);
		else if (k12_etape == 0 && m1_pillard && m1_pillard->etat != E_MORT) k12_but(m1_pillard->x, m1_pillard->z, 1.5f);
		else if (k12_etape == 2) { if (k12_obj == R_E_OBJ2) k12_but(EG_X, 70.5f, 4.2f); else k12_but(-9, 8, 9); }   /* le carrefour, puis l'église */
		else if (k12_etape >= 3 && k12_etape <= 5) k12_but(EG_X, EG_Z, 12);
		else k12_but_r = 0;
		break;
	case 2: if (k12_etape == 0) k12_but(-48, 22, 9); else k12_but(-43, 32, 16); break;                 /* l'école, puis les familles à défendre */
	case 3: case 4: k12_but(-43, 31, 20); break;                              /* rester près de l'école */
	case 6: if (k12_etape == 3) k12_but(FORET_X, FORET_Z, 13); else k12_but_r = 0; break;
	case 7:
		if (k12_etape == 0) k12_but(-88, -40, 4);                             /* l'autre rive */
		else if (k12_etape == 1) k12_but(M7_FORET_X, M7_FORET_Z, 23);
		else if (m7_combat < 500) k12_but(M7_COL_X, M7_COL_Z, 28);
		else k12_but(M7_FIN_X, M7_FIN_Z, 13);
		break;
	case 8: if (k12_etape == 1 && !cine_actif) k12_but(-72.8f, 75, 24); break;   /* protéger la colonne ; la cinématique du camp pose déjà le but suivant */
	}
}
static int but_actif(void) { return k12_but_r > 0 && !zone(k12_but_x, k12_but_z, k12_but_r); }
/* pas de but à rejoindre : direction du M23 le plus proche quand il en reste 3 au plus, ou quand aucun n'est visible sur le radar (sinon on tourne en rond) */
static int repere_ennemi(float *ex, float *ez) {
	if (but_actif()) return 0;
	int n = 0, vus = 0; float bd = 1e9f;
	for (int i = 0; i < nb_persos + MAX_ENGINS; i++) {
		float x, z; int alerte = 1;
		if (i < nb_persos) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || q->k_vise) continue; x = q->x; z = q->z; alerte = q->etat == E_ALERTE; }
		else { Engin *g = &engins[i - nb_persos]; if (!engin_ennemi(g)) continue; x = g->x; z = g->z; }
		float dx = x - patrick->x, dz = z - patrick->z, d = dx * dx + dz * dz; n++; if (alerte && d < 45 * 45) vus++;
		if (d < bd) { bd = d; *ex = x; *ez = z; }
	}
	return n > 0 && (n <= 3 || !vus);
}
/* 24/12, dev : « mes hommes doivent aussi être touchés et réanimés, sauf si trop de balles ».
   Un soldat allié touché plusieurs fois tombe ; Patrick le relève en restant 2 s à côté de lui. Au bout de TERRE_MAX secondes, ou à la troisième chute, il meurt ;
   ceux dont la suite de l'histoire a besoin se relèvent seuls, mais tard. */
#define TERRE_SANTE 60      /* dégâts encaissés avant de tomber (une balle : 8 à 13) */
#define TERRE_MAX 40.0f
static int allie_utile(const Perso *c) { return c->k_invuln || (c->k_nom && c->k_nom != N_FARDC); }
static void allie_touche(Perso *c, int d) {   /* appelé par tir_m23_sur : 1 balle */
	if (c->k_terre > 0 || c->etat == E_MORT || cine_actif || c->k_heros || c->k_mont || c->etat == E_SCRIPT) return;
	c->k_degats += d; impact(c->x, c->y + 1.2f, c->z, 1); c->k_repit = 0; if (c->k_degats < TERRE_SANTE) return;
	if (camp.mission == 19) { if (allie_utile(c)) c->k_degats = 0; else blesser(c, 999, c->x, c->z); return; }   /* la grande bataille : les hommes tombent, d'autres arrivent */
	if (++c->k_chutes > 2 && !allie_utile(c)) { c->k_invuln = 0; blesser(c, 999, c->x, c->z); annoncer("Un de tes hommes est mort.", 3); return; }
	c->k_terre = 0.01f; c->k_soin = 0; c->t = 0; jouer(c, cs_fardc.mort); son_jouer(SON_GEMI, dist_p(c) < 40 ? 0.9f : 0.4f, 0); if (dist_p(c) < 60) { char b[80]; sprintf(b, "%s est à terre ! Reste près de lui pour le relever.", c->k_nom ? k12_noms[c->k_nom] : "Un soldat"); annoncer(b, 4); }
}
static void allies_maj(float dt) {
#ifdef TEST_TERRE   /* essai : le compagnon le plus proche tombe, puis Patrick va le relever */
	{ static Perso *v; static int e; if (e == 0 && k12_t > 5) { float m = 1e9f; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC && persos[i].etat != E_MORT && persos[i].x < 4000 && dist_p(&persos[i]) < m) { m = dist_p(&persos[i]); v = &persos[i]; } if (v) { patrick->x = v->x + 4.5f; patrick->z = v->z; patrick->a = -PI / 2; allie_touche(v, 100); e = 1; } } if (e == 1 && k12_t > 9) { e = 2; patrick->x = v->x + 1.6f; patrick->z = v->z; patrick->a = -PI / 2; tangage = -0.5f; } if (e == 2 && k12_t < 11) tangage = -0.5f; }
#endif
	for (int i = 0; i < nb_persos; i++) {
		Perso *c = &persos[i]; if (c->type != T_FARDC || c->etat == E_MORT || c->x > 4000) continue;
		c->k_repit += dt; if (c->k_terre <= 0) { if (c->k_repit > 5 && c->k_degats > 0) c->k_degats -= 10 * dt; continue; }
		c->k_terre += dt; float d = dist_p(c); if (d < 2.3f && !k12_volant && patrick->etat != E_MORT) { c->k_soin += dt; if (c->k_soin >= 2) { static float merci = -99; if (temps_scene - merci > 12 || merci > temps_scene) { merci = temps_scene; k12_dire_ensuite(R_F_MERCI); } } } else if (c->k_soin > 0) c->k_soin -= dt;
		int seul = allie_utile(c) && (d > 45 || c->k_terre > TERRE_MAX || cine_actif);
		if (c->k_soin >= 2 || seul) { c->k_terre = 0; c->k_soin = 0; c->k_degats = 0; jouer(c, cs_fardc.arme); c->melange = 1; if (!seul) son_jouer(SON_RECHARGE, 0.5f, 0); }
		else if (c->k_terre > TERRE_MAX) { c->k_terre = 0; c->k_invuln = 0; blesser(c, 999, c->x, c->z); annoncer("Un de tes hommes est mort.", 3); }
	}
}
static void k12_maj(float dt, u32 appuye) {
	k12_t += dt; k12_tp += dt;
	fil_maj();
	maj_engins(dt); ambiance_engins(dt); allies_maj(dt);
	maj_echo(dt); orage_maj(dt);
	cine_maj(dt, appuye);
	son_voix_maj();
	/* répliques en jeu */
	if (k12_ligne >= 0) { k12_ligne_t += dt; if (k12_ligne_t > k12_ligne_d && !cine_actif) k12_ligne = -1; }
	if (k12_ligne < 0 && k12_nfile > 0 && !cine_actif) { k12_dire(k12_file[0]); for (int i = 1; i < k12_nfile; i++) k12_file[i - 1] = k12_file[i]; k12_nfile--; }
	/* habitants protégés */
	int morts = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].k_prot && persos[i].etat == E_MORT && persos[i].x < 4000) morts++;
	k12_prot_morts = morts; if (morts >= k12_prot_max && !k12_fini) k12_echec_prot = 1;
	k12_ralenti = dans_riviere(patrick->x, patrick->z) ? 0.55f : 1.0f;
	/* compteur d'ennemis : recalculé (motos et pilotes apparaissent et disparaissent avec le script) */
	{ int n = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT && persos[i].x < 4000) n++;
	  for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && !engins[i].detruit) n++;
	  m23_restants = n; if (nb_m23_total < n) nb_m23_total = n; }
	if (k12_fini) return;
	switch (camp.mission) {
	case 1: m1_maj(dt); break; case 2: m2_maj(dt); break; case 3: m3_maj(dt); break; case 4: m4_maj(dt); break;
	case 5: m5_maj(dt); break; case 6: m6_maj(dt); break; case 7: m7_maj(dt); break; case 8: m8_maj(dt); break;
	case 9: m9_maj(dt); break; case 10: m10_maj(dt); break; case 11: m11_maj(dt); break; case 12: m12_maj(dt); break; case 13: m13_maj(dt); break;
	case 14: m14_maj(dt); break; case 15: m15_maj(dt); break; case 16: m16_maj(dt); break; case 17: m17_maj(dt); break; case 18: m18_maj(dt); break; case 19: m19_maj(dt); break; case M_DL: dl_maj(dt); break;
	}
	reperes_maj();
	if (k12_rail) maj_rail();
	if (k12_sans_ak && arme == 0 && bras_m_ok) { arme = arme_voulue = 1; }
}

/* ================================================================== affichage : bandes noires, sous-titres, noms, objectif */
static void hud_coupe_e(const char *t, int y, u32 c, int ech, int lmax, int ecart) {   /* texte centré coupé en deux lignes si trop large */
	int w = hud_largeur(t, ech);
	if (w <= lmax) { hud_texte(240, y, t, ech, c, 1); return; }
	char a[160]; strncpy(a, t, 159); a[159] = 0; int n = strlen(a), coupe = -1;
	for (int i = n / 2, j = n / 2; i > 0 || j < n; i--, j++) { if (i > 0 && a[i] == ' ') { coupe = i; break; } if (j < n && a[j] == ' ') { coupe = j; break; } }
	if (coupe < 0) { hud_texte(240, y, t, ech, c, 1); return; }
	a[coupe] = 0; hud_texte(240, y - ecart, a, ech, c, 1); hud_texte(240, y + ecart, a + coupe + 1, ech, c, 1);
}
static void hud_coupe_e2(const char *t, int x, int y, u32 c, int ecart) {   /* deux lignes centrées en x, coupées à l'espace le plus proche du milieu */
	char a[160]; strncpy(a, t, 159); a[159] = 0; int n = strlen(a), c0 = -1;
	for (int d = 0; d < n / 2 && c0 < 0; d++) { if (a[n / 2 - d] == ' ' && !strchr(":!?;", a[n / 2 - d + 1])) c0 = n / 2 - d; else if (a[n / 2 + d] == ' ' && !strchr(":!?;", a[n / 2 + d + 1])) c0 = n / 2 + d; }
	if (c0 < 0) { hud_texte(x, y, t, 1, c, 1); return; }
	a[c0] = 0; hud_texte(x, y, a, 1, c, 1); hud_texte(x, y + ecart, a + c0 + 1, 1, c, 1);
}
static void hud_coupe(const char *t, int y, u32 c) { hud_coupe_e(t, y, c, 1, 450, 8); }
static void k12_sous_titre(int bas) {
	if (k12_ligne < 0) return;
	int lmax = cine_actif ? 450 : 330;   /* en jeu : entre le radar et le cadre de l'arme */
	const char *qui = QUI(k12_ligne), *t = T(k12_ligne);
	float a = k12_ligne_t < 0.25f ? k12_ligne_t * 4 : 1;
	if (!cine_actif) a *= k12_ligne_t > k12_ligne_d - 0.3f ? (k12_ligne_d - k12_ligne_t) / 0.3f : 1;
	if (a < 0) a = 0;
	u32 al = (u32)(a * 255) << 24;
	if (!qui) { hud_coupe_e(t, bas, al | 0xd8e8f0, 1, lmax, 8); return; }   /* narration : italique impossible, couleur plus froide */
	char b[180]; snprintf(b, sizeof b, "%s : %s", qui, t);
	int w = hud_largeur(b, 1); if (w > lmax) w = lmax;
	if (!cine_actif && bas > 200 && w > 176) bas = w >= lmax ? 183 : 191;   /* réplique longue : au-dessus du cadre de l'arme, jamais dessus */
	if (!cine_actif) hud_rect(240 - w / 2 - 8, bas - (w >= lmax ? 10 : 2), w + 16, w >= lmax ? 34 : 18, (u32)(a * 0x90) << 24);
	/* nom en couleur (Patrick ocre, soldats vert olive, civils sable), puis la réplique */
	u32 cn = !strcmp(qui, "Patrick") ? 0x6894e0 : (strstr(qui, "Makwala") || !strcmp(qui, "Joel") || !strcmp(qui, "Kalume") || !strcmp(qui, "Bahati") || !strcmp(qui, "Tshibangu") || !strcmp(qui, "Mwamba") || strstr(qui, "FARDC") || !strcmp(qui, "Lubuaku") || !strcmp(qui, "Ebembe") || !strcmp(qui, "Chafu") || !strcmp(qui, "Lemba") || !strcmp(qui, "Zobalazo") || strstr(qui, "Ilunga") || strstr(qui, "Mbayo")) ? 0x80c8a0 : 0x90c8e8;
	if (hud_largeur(b, 1) <= lmax) {
		char n[40]; snprintf(n, sizeof n, "%s : ", qui); int wn = hud_largeur(n, 1), wt = hud_largeur(t, 1), x0 = 240 - (wn + wt) / 2;
		hud_texte(x0, bas, n, 1, al | cn, 0); hud_texte(x0 + wn, bas, t, 1, al | 0xffffff, 0);
	} else { hud_texte(240, bas - 9, qui, 1, al | cn, 1); hud_coupe_e(t, bas + 8, al | 0xffffff, 1, lmax, 8); }
}
static void k12_hud_noms(void) {   /* noms au-dessus des enfants et des soldats proches ; chevron vert au-dessus des FARDC */
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i]; if (p->etat == E_MORT || p->x > 4000 || (!p->k_nom && p->type != T_FARDC)) continue;
		float d = dist_p(p);
		if (p->k_terre > 0 && p->k_soin > 0) { hud_rect(170, 176, 140, 24, 0x90000000); hud_texte(240, 178, "Tu le relèves", 1, 0xf0ffffff, 1); hud_rect(180, 193, 120, 4, 0x60ffffff); hud_rect(180, 193, (int)(60 * p->k_soin), 4, 0xff80c8a0); continue; }   /* même place à l'écran quel que soit le regard */
		if (d > (p->type == T_FARDC ? 40 : 18) || d < 1.2f) continue;
		int sx, sy; if (!projeter(p->x, p->y + (p->type == T_CIVIL && (p->k_nom == N_MERVEILLE || p->k_nom == N_GRACE || p->k_nom == N_JUNIOR) ? 1.45f : 2.05f), p->z, &sx, &sy)) continue;
		if (sx < 0 || sx > 480 || sy < 0 || sy > 272) continue;
		if (k12_volant && p->k_mont) continue;   /* sur le camion, les noms se superposent */
		u32 a = d > 25 ? 0x90 : 0xe0;
		if (p->k_terre > 0) {   /* à terre : croix rouge, puis la barre des soins */
			if (!projeter(p->x, p->y + 0.9f, p->z, &sx, &sy)) continue; hud_rect(sx - 7, sy - 2, 14, 4, 0xf04048e0); hud_rect(sx - 2, sy - 7, 4, 14, 0xf04048e0); hud_texte(sx, sy + 9, "À terre", 1, 0xf0ffffff, 1);
			continue; }
		if (p->type == T_FARDC) { hud_rect(sx - 3, sy + 2, 6, 2, (a << 24) | 0x60b080); hud_rect(sx - 1, sy + 4, 2, 2, (a << 24) | 0x60b080); }
		if (p->k_nom && p->k_nom != N_FARDC && d < 18) hud_texte(sx, sy - 10, k12_noms[p->k_nom], 1, (a << 24) | (p->type == T_FARDC ? 0x90d8b0 : 0xb0e0f0), 1);
	}
	if (but_actif()) {   /* but : losange ocre et distance, collé au bord de l'écran s'il est hors champ */
		float dx = k12_but_x - patrick->x, dz = k12_but_z - patrick->z, d = sqrtf(dx * dx + dz * dz), ec = ecart_angle(patrick->a, angle_vers(dx, dz)); int sx, sy;
		int cote = 0; if (fabsf(ec) > 0.70f || !projeter(k12_but_x, monde_sol(k12_but_x, k12_but_z) + 3.4f, k12_but_z, &sx, &sy)) { cote = ec > 0 ? -1 : 1; sx = 240 + cote * 216; sy = 120; }
		if (sx < 24) sx = 24; if (sx > 456) sx = 456; if (sy < 70) sy = 70; if (sy > 180) sy = 180; if (sx > 205 && sx < 275 && sy > 100 && sy < 170) sy = 100;   /* jamais sur le viseur */
		for (int p = 0; p < 2; p++) for (int k = 0; k < (p ? 7 : 9); k++) {   /* contour sombre, puis losange ; hors champ, une pointe montre le côté où tourner */
			int m = p ? 6 : 8, w = m - k; u32 c = p ? 0xf04cb0e8 : 0x90000000;
			if (!cote) { hud_rect(sx - w, sy - k, 2 * w + 1, 1, c); if (k) hud_rect(sx - w, sy + k, 2 * w + 1, 1, c); }
			else { int x0 = cote < 0 ? sx - m + k : sx + m - k; hud_rect(x0, sy - k, 1, 2 * k + 1, c); }
		}
		char b[16]; sprintf(b, "%d m", (int)d); hud_texte(sx, sy + 9, b, 1, 0xf0ffffff, 1);
	}
	if (camp.mission == 19) b_hud();
	if (k12_ak_pose) {
		int sx, sy; if (projeter(k12_ak_x, monde_sol(k12_ak_x, k12_ak_z) + 0.4f, k12_ak_z, &sx, &sy) && dist_p(patrick) >= 0) {
			float dx = k12_ak_x - patrick->x, dz = k12_ak_z - patrick->z; if (dx * dx + dz * dz < 20 * 20) { hud_disque(sx, sy, 3, 0xe04cc8e8, 0x004cc8e8); hud_texte(sx, sy - 16, "Fusil : marche dessus", 1, 0xe0ffffff, 1); }
		}
	}
}
static void k12_hud_cine(void) {   /* bandes noires 16:9 et fondu */
	int h = (int)(34 * (cine_bandes > 1 ? 1 : cine_bandes));
	if (cine_noir > 0.001f) { u32 a = (u32)(cine_noir * 255); if (a > 255) a = 255; hud_rect(0, 0, 480, 272, a << 24); }
	hud_rect(0, 0, 480, h, 0xff000000); hud_rect(0, 272 - h, 480, h, 0xff000000);
	k12_sous_titre(272 - 26);
	if (cine_t > 0.5f) hud_texte(474, 4, "START : passer   X : suite", 1, 0x60ffffff, 2);
}
static const char *k12_objectif_txt(char *b) {
	if (k12_obj < 0) return info[camp.mission].objectif;
	if (k12_compte_max > 0) { sprintf(b, "%s  %d/%d", T(k12_obj), k12_compte, k12_compte_max); return b; }
	if (k12_minuteur > 0) { sprintf(b, "%s (%d s)", T(k12_obj), (int)k12_minuteur + 1); return b; }
	return T(k12_obj);
}

/* ================================================================== écrans : intro historique, écran de mission, fin de la première partie */
#define K12_INTRO_N 14
static float k12_intro_d[K12_INTRO_N]; static int k12_intro_i = -1; static float k12_intro_t;
static void k12_intro_reset(void) { k12_intro_i = -1; k12_intro_t = 0; }
/* renvoie 1 quand l'intro est finie */
static int ecran_histoire(float dt, u32 ap) {
	hud_debut(); hud_rect(0, 0, 480, 272, 0xff000000);
	if (k12_intro_i < 0) { k12_intro_i = 0; k12_intro_t = 0; k12_intro_d[0] = k12_dire(R_INTRO_01) + 0.8f; }
	k12_intro_t += dt;
	if (k12_intro_t > k12_intro_d[k12_intro_i] || ((ap & PSP_CTRL_CROSS) && k12_intro_t > 0.8f)) {
		if (++k12_intro_i >= K12_INTRO_N) { son_voix_stop(); k12_ligne = -1; return 1; }
		k12_intro_t = 0; k12_intro_d[k12_intro_i] = k12_dire(R_INTRO_01 + k12_intro_i) + 0.8f;
	}
	son_voix_maj();
	/* images (affiche, village en feu) très assombries qui glissent lentement */
	int slot = k12_intro_i < 5 ? 1 : 2;
	float u = (k12_intro_i % 5 + k12_intro_t / k12_intro_d[k12_intro_i]) / 5.0f;
	float zoom = 1.05f + 0.08f * u; int w = (int)(480 * zoom), h = (int)(272 * zoom);
	hud_image(slot, -(w - 480) / 2 - (int)(u * 18), -(h - 272) / 2, w, h, 120);
	monde_tex_oublier(); perso_tex_oublier();
	hud_rect(0, 0, 480, 272, 0x70000000);
	float d = k12_intro_d[k12_intro_i], t = k12_intro_t, a = t < 0.6f ? t / 0.6f : t > d - 0.6f ? (d - t) / 0.6f : 1; if (a < 0) a = 0;
	u32 al = (u32)(a * 255) << 24;
	const char *l = T(R_INTRO_01 + k12_intro_i);
	hud_coupe_e(l, 126, al | 0xe8e8e8, 2, 460, 14);
	if (k12_intro_i == K12_INTRO_N - 1 || k12_intro_i == 10) hud_rect(200, 160, 80, 1, (u32)(a * 140) << 24 | 0x6894b0);
	hud_texte(474, 261, "X : suite   START : passer", 1, 0x60ffffff, 2);
	if (ap & PSP_CTRL_START) { son_voix_stop(); k12_ligne = -1; return 1; }
	return 0;
}
/* écran de mission façon « carnet » : texte tapé lettre par lettre */
static void hud_tape(int x, int y, const char *t, float n, int ech, u32 c, int align) {
	char b[160]; int i = 0, k = 0; const unsigned char *s = (const unsigned char *)t;
	while (s[i] && k < (int)n && i < 158) { i++; while ((s[i] & 0xc0) == 0x80) i++; k++; }   /* n caractères UTF-8 */
	memcpy(b, t, i); b[i] = 0; hud_texte(x, y, b, ech, c, align);
}
static void ecran_mission_k12(int m, float t) {
	hud_debut(); hud_rect(0, 0, 480, 272, 0xff000000);
	float v = 22;   /* caractères par seconde */
	if (m == M_DL) ecran_mission_dl(t);
	else if (m == 1) {
		hud_tape(40, 56, T(R_M1_ECRAN1), t * v, 2, 0xffe8e8e8, 0);
		hud_tape(40, 84, T(R_M1_ECRAN2), (t - 0.8f) * v, 1, 0xff6894b0, 0);
		hud_tape(40, 104, T(R_M1_ECRAN3), (t - 2.4f) * v, 1, 0xffd0d0d0, 0);
		hud_tape(40, 120, T(R_M1_ECRAN4), (t - 3.6f) * v, 1, 0xffd0d0d0, 0);
		if (t > 6.0f) {
			hud_texte(240, 160, "COMMANDES", 1, 0xff6894b0, 1);
#ifdef PORTABLE
			const char *const *c = port_commandes();
#else
			const char *c[] = {"Stick : avancer, à fond : courir   Carré / Rond : tourner", "Triangle / X : regarder haut / bas   SELECT : recharger",
				"L : viser (bref : garder)   R : tirer / frapper   START : pause", he_ok && vue_choix != 3 ? "Croix : bas = accroupi, couché   haut = arme (maintenir : choisir)" : "Croix : gauche / droite = arme, bas = s'accroupir"};
#endif
			for (int i = 0; i < 4; i++) hud_texte(240, 176 + i * 14, c[i], 1, 0xffe0e0e0, 1);
		}
	} else {
		static const int ecran[CAMP_NB_MISSIONS + 1] = {0, 0, R_M2_ECRAN, R_M3_ECRAN, R_M4_ECRAN, R_M5_ECRAN, R_M6_ECRAN, R_M7_ECRAN, R_M8_ECRAN, R_M9_ECRAN, R_M10_ECRAN, R_M11_ECRAN, R_M12_ECRAN, R_M13_ECRAN, R_M14_ECRAN, R_M15_ECRAN, R_M16_ECRAN, R_M17_ECRAN, R_M18_ECRAN, R_M19_ECRAN};
		static const char *lieu[CAMP_NB_MISSIONS + 1] = {0, 0, "KIVUNDA - JUILLET 2012", "KIVUNDA - JUILLET 2012", "KIVUNDA - JUILLET 2012", "SUR LA ROUTE - JUILLET 2012", "ROUTE DE MABILA - JUILLET 2012", "FORÊT - JUILLET 2012", "ZONE DE REGROUPEMENT FARDC - JUILLET 2012", "MABILA", "CAMPS DE DÉPLACÉS - OUEST DE GOMA", "GOMA", "HAUTEURS DE PINGA", "RIVE DU LAC KIVU - MINOVA", "PRÈS DU LAC - LA NUIT", "SOUS LA COLLINE - AVANT L'AUBE", "PISTE DE LA FORÊT - LA NUIT SUIVANTE", "LE CAMP DES FARDC - LE LENDEMAIN", "LE CAMP DES FARDC - À L'AUBE", "NORD DE GOMA - 28 AOÛT 2013, AU COUCHER DU SOLEIL"};
		chapitre_titre(m, t);
		hud_tape(40, 70, lieu[m], t * v, 1, 0xff6894b0, 0);
		hud_tape(40, 92, T(ecran[m]), (t - 1.2f) * v, 2, 0xffe8e8e8, 0);
	}
	if (t > 3.0f && (((int)(t * 2)) & 1)) hud_texte(240, 248, "X ou START pour commencer", 1, 0xffffffff, 1);
}
static float k12_fin_t; static int k12_fin_i;
static int ecran_fin_partie(float dt, u32 ap) {   /* texte sur noir, lent ; renvoie 1 quand on le quitte */
	hud_debut(); hud_rect(0, 0, 480, 272, 0xff000000);
	k12_fin_t += dt;
	static const float quand[5] = {1.0f, 5.5f, 9.5f, 13.0f, 18.5f};
	for (int i = 0; i < 5; i++) {
		float t = k12_fin_t - quand[i]; if (t < 0) continue;
		if (i > k12_fin_i) { k12_fin_i = i; k12_dire(R_FIN_1 + i); k12_ligne = -1; }
		u32 a = t > 1.5f ? 255 : (u32)(t / 1.5f * 255);
		int y = i < 2 ? 70 + i * 22 : i < 4 ? 140 + (i - 2) * 22 : 226;
		hud_coupe(T(R_FIN_1 + i), y, (a << 24) | (i == 4 ? 0x6894b0 : i >= 2 ? 0xf0f0f0 : 0xc0c0c0));
	}
	son_voix_maj();
	if (k12_fin_t > 21 && (((int)(k12_fin_t * 2)) & 1)) hud_texte(240, 254, "X : continuer", 1, 0xa0ffffff, 1);
	return k12_fin_t > 3 && (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) && k12_fin_t > 21;
}
