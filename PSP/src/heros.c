/* heros.c (inclus par main.c, juste avant maj_patrick) : 28/12, demande de dev : « je veux que tu prennes les commandes de la prairie, c'est ce que tu remplaces pour celles de MAKILA ».
   C'est joueur.c et choix_arme.c de la prairie d'essai (prairie/src), reliés au jeu : murs, lac, rivière, abris, ennemis, munitions, scènes filmées.
   Stick pour marcher (à fond : courir), Carré et Rond pour tourner, Triangle et Croix pour regarder haut et bas, L pour viser, R pour tirer ou frapper, SELECT pour recharger,
   croix du bas : debout, accroupi, couché ; croix du haut : arme suivante, ou la planche des armes si on la maintient ; gauche et droite : arme précédente, suivante (dans la prairie : changer de personnage).
   Le Patrick du jeu (patrick) reste le maître : place, santé, arme, munitions ; patrick->a et tangage sont la direction de la vue. « he » est le corps que l'on voit : il tourne, marche et vise de son côté.
   À la première personne : seulement dans la lunette du Dragunov et du VSS, sur le camion et l'hélicoptère, ou si le joueur choisit cette vue dans les options. */
#include "heros.h"
#ifdef PORTABLE   /* versions navigateur et Android : l'ancien Patrick et ses commandes au doigt, pour l'instant */
static int he_actif(void) { return 0; }
static int he_vise_lunette(void) { return 0; }
static int he_couche(void) { return 0; }
static const char *he_posture_nom(void) { return accroupi ? "Accroupi" : 0; }
static int he_montre(void) { return 0; }
static int he_dessine(void) { return 0; }
static float he_cap_tir(void) { return patrick->a; }
static float he_cap_corps(void) { return patrick->a; }
static float he_yeux(void) { return 1.62f; }
static void he_neuf(void) {}
static void he_habit(int soldat) { (void)soldat; }
static void he_canon(float *x, float *y, float *z) { (void)x; (void)y; (void)z; }
static void he_main(float *x, float *y, float *z) { (void)x; (void)y; (void)z; }
static void he_arrivee(const float *vers, float *ex, float *ey, float *ez) { (void)vers; (void)ex; (void)ey; (void)ez; }
static void he_feu(float x, float y, float z, int sol) { (void)x; (void)y; (void)z; (void)sol; }
static void he_angles_tir(float *a, float *h) { (void)a; (void)h; }
#else
float pr_borner(float x, float a, float b), pr_adoucir(float x);
#define borner pr_borner
#define adoucir pr_adoucir
V3 he_soleil = {.46f, .81f, .41f}; float he_ombre_x = -.55f, he_ombre_z = -.50f; u32 he_voile = 0xffa69e96;

static Acteur he;
static int he_soldat, he_pret;                         /* habit porté ; he_pret : le corps a sa pose, on peut le dessiner */
static const struct { float dist, haut, cote, tang, fov; } HE_VUES[3] = {{3.3f, 1.72f, .62f, -.10f, 50}, {5.4f, 1.95f, .85f, -.20f, 45}, {2.15f, 1.60f, .50f, -.05f, 46}};      /* vue_choix : à l'épaule, en recul, tout près */
static int he_posture, he_corps, he_passage;          /* 0 debout, 1 accroupi, 2 couché : demandé, pris ; passage : 1 il se couche, 2 il se relève */
static V3 he_vit, he_pivot, he_cible, he_oeil, he_regard; static int he_pivot_ok, coup_n, he_joue, he_scope;      /* he_cible : le point sous le viseur ; he_joue : image menée par le joueur (sinon : he_suivre) */
static float manuel, d_vue = 3.3f, h_vue = 1.72f, s_vue = .62f, f_vue = 50, feu_t, feu_cd, tampon, haut_t, he_course_t, monte, cible_d = 40, he_libre = 9, he_dh, he_y, he_attente, he_pose_t, he_abri_t, he_vitesse, he_px, he_pz;      /* feu_t : l'arme reste levée après un tir ; he_libre : recul permis par les murs */
static int he_ecarte;                                 /* des feuillages sont cachés entre l'objectif et lui (he_feuilles) */
static int he_planche, he_ici; static float he_entree;    /* la planche des armes */
static const signed char HA_DE[NB_ARMES] = {HA_AK, HA_MACHETTE, HA_GRENADE, HA_SVD, HA_VSS, HA_POMPE, HA_SCORPION, HA_PISTOLET, HA_BOMBE, HA_AK, HA_AK}, A_DE[NB_HA] = {A_MACHETTE, A_AK, A_SVD, A_VSS, A_POMPE, A_PM, A_PISTOLET, A_GRENADE, A_BOMBE};

static float he_ecart(float a) { a = fmodf(a, 2 * PI); return a > PI ? a - 2 * PI : a < -PI ? a + 2 * PI : a; }
static float he_vers(float a, float but, float pas) { return a + borner(he_ecart(but - a), -pas, pas); }
static float he_manche(unsigned char v) { float x = (v - 127.5f) / 127.5f, y = fabsf(x); return y < .24f ? 0 : (x < 0 ? -1 : 1) * borner((y - .24f) / .74f, 0, 1); }

static int he_charger(void) {
	he_ok = 0; if (persos_charger("data/heros.bin")) return -1; if (he_armes_charger("data/heros_armes.bin", "data/heros_icones.bin")) return -2; if (tirs_charger("data/heros_tirs.bin", "data/prairie_effets.bin")) return -3;
	for (int i = 0; i < NB_HA; i++) if (est_feu(A_DE[i])) {      /* chargeur, cadence et recharge : ceux du jeu */
		const Arme *w = &ARMES[A_DE[i]]; HArme *h = &he_armes[i]; h->chargeur = w->chargeur; if (h->tir != 2) h->tir = w->auto_; h->cadence = 1 / w->cadence; h->recharge = h->tir == 2 ? w->recharge / w->chargeur : w->recharge;
	}
	memset(&he, 0, sizeof he); he.coup = -1; he.arme = he.suivante = HA_AK; he.lieu = he.tient = 1; he.sol = 1; he.ampleur = 1; he_ok = 1; return 0;
}
/* Patrick en première personne pour de bon : sur un véhicule, à la porte de l'hélicoptère, ou par choix dans les options */
static int he_actif(void) { return he_ok && vue_choix != 3 && !k12_rail && !k12_helico && !k12_volant; }
static int he_lunette(void) { return visee_on && visees[arme].type >= VISEE_OPTIQUE && visee_k > .6f; }
static void he_vue(void) { if (he_ok) vue_fps = !he_actif() || he_lunette(); }      /* à chaque image, avant les commandes et avant la caméra */
static int he_couche(void) { return he_actif() && he_corps == 2; }
static const char *he_posture_nom(void) { int k = patrick->etat == E_MORT ? 0 : !he_actif() ? accroupi : he_passage ? he_posture : he_corps; return k == 2 ? "Couché" : k ? "Accroupi" : 0; }      /* celle qu'il prend : l'affichage répond tout de suite au bouton */
static float he_yeux(void) { return he_passage == 1 || (he_corps == 2 && !he_passage) ? .42f : (he_passage ? he_posture == 1 : he_corps == 1) ? 1.02f : 1.62f; }      /* hauteur des yeux */
static int he_montre(void) { return he_ok && patrick->m == &mod_patrick; }           /* tombé en ligne, il prend la tenue que les autres lui voient (en_ligne.c) */
static int he_leve(void) {                                                      /* l'arme est à l'épaule, prête à tirer */
	const Acteur *a = &he; int g = a->geste; return !he_passage && a->change <= 0 && a->suivante == a->arme && a->recharge_t <= 0 && (g == G_VISE || g == G_VISE_MARCHE || g == G_GENOU || g == G_COUCHE) && a->melange < .30f && (a->famille != F_LONG || a->epaule > .55f);
}
/* dans la lunette : l'arme est montée à l'oeil ; ensuite on y reste, même en changeant de geste */
static int he_vise_lunette(void) { return visees[arme].type >= VISEE_OPTIQUE && he.arme == HA_DE[arme] && he.change <= 0 && (vue_fps || he_leve()); }
static void he_debout(void) { he_posture = he_corps = he_passage = he_scope = 0; he_vit = (V3){0, 0, 0}; feu_t = tampon = haut_t = 0; he_pose_t = he_abri_t = he_attente = he_course_t = 0; }
static void he_neuf(void) {   /* début de mission, reprise : debout, face à la direction donnée */
	if (!he_ok) return; he_debout(); tirs_vider(); he_ecarte = 0; he_pret = he_pivot_ok = 0; he_libre = 9; monte = 0; he_planche = 0; he.pos = (V3){patrick->x, patrick->y, patrick->z}; he.cap = patrick->a; he.visee = he.torsion = he.penche = 0; he.recul = he.recul_v = he.recul_an = he.recul_av = he.glisse = he.glisse_t = 0; he.recharge_t = 0;
	acteur_prendre(&he, HA_DE[arme], 1); acteur_changer(&he, he.famille, G_CALME, 0); he.melange = 0; tangage = HE_VUES[vue_choix % 3].tang;
}
static void he_habit(int soldat) {   /* mission 19 : le treillis FARDC de la prairie ; ailleurs : civil */
	if (!he_ok || soldat == he_soldat) return; he_soldat = soldat; if (persos_charger(soldat ? "data/heros_soldat.bin" : "data/heros.bin") && soldat) { he_soldat = 0; persos_charger("data/heros.bin"); }
}

/* ---- ce que l'on vise ---- */
/* distance où une droite rencontre le sol ou un mur ; sol : 1 si c'est le sol */
static float he_arret(V3 o, V3 d, float max, int *sol) {
	float l = tirs_rayon(o, d); int s = l < 299; if (l > max) { l = max; s = 0; }
	if (!monde_vue_libre(o.x, o.y, o.z, o.x + d.x * (l - .2f), o.y + d.y * (l - .2f), o.z + d.z * (l - .2f))) {
		float a = 0, b = l; for (int i = 0; i < 9; i++) { float m = (a + b) / 2; if (monde_vue_libre(o.x, o.y, o.z, o.x + d.x * m, o.y + d.y * m, o.z + d.z * m)) a = m; else b = m; } l = b; s = 0;
	}
	if (sol) *sol = s; return l;
}
/* place de la caméra pour une direction de vue, sans les murs */
static V3 he_place(float cap, float ta, float d) { float sc = sinf(cap), cc = cosf(cap), ct = cosf(ta); return (V3){he_pivot.x - cc * s_vue - sc * ct * d, he_pivot.y + h_vue - sinf(ta) * d, he_pivot.z + sc * s_vue - cc * ct * d}; }
/* direction de vue qui met un point sous le viseur */
static void he_angles(V3 c, float *cap, float *ta) {
	float y = patrick->a, t = tangage; if (vue_fps) { float dx = c.x - he_oeil.x, dz = c.z - he_oeil.z; *cap = atan2f(dx, dz); *ta = atan2f(c.y - he_oeil.y, sqrtf(dx * dx + dz * dz)); return; }
	for (int i = 0; i < 5; i++) { V3 o = he_place(y, t, fminf(d_vue, he_libre)); float dx = c.x - o.x, dz = c.z - o.z; o.y += he_dh; y = atan2f(dx, dz); t = atan2f(c.y - o.y, sqrtf(dx * dx + dz * dz)); }
	*cap = y; *ta = t;
}
/* ---- ce que le reste du jeu demande : d'où part la balle, vers où, et où elle finit ---- */
static void he_canon(float *x, float *y, float *z) { V3 p = {patrick->x, patrick->y + 1.4f, patrick->z}; if (he_pret && he_armes[he.arme].famille <= F_COURT) p = tir_bouche(&he, 0); *x = p.x; *y = p.y; *z = p.z; }
static void he_main(float *x, float *y, float *z) { if (!he_pret) return; V3 l = he_armes[he.arme].milieu, r; acteur_arme(&he, &l, &r, 1); *x = r.x; *y = r.y; *z = r.z; }
static void he_angles_tir(float *a, float *h) { float dx = he_cible.x - patrick->x - pench_x, dy = he_cible.y - patrick->y - oeil_h, dz = he_cible.z - patrick->z - pench_z; *a = atan2f(dx, dz); *h = atan2f(dy, sqrtf(dx * dx + dz * dz)); }
static float he_cap_tir(void) { float a, h; if (vue_fps || !he_actif()) return patrick->a; he_angles_tir(&a, &h); return a; }
static float he_cap_corps(void) { return he_actif() ? he_ecart(he.cap + he.torsion) : patrick->a; }      /* en ligne : le sens où les autres le voient tourné */
static void he_arrivee(const float *vers, float *ex, float *ey, float *ez) {   /* vers un point (un ennemi manqué), sinon vers ce qui est sous le viseur, à la dispersion de l'arme près */
	V3 o, v = vers ? (V3){vers[0], vers[1], vers[2]} : he_cible; he_canon(&o.x, &o.y, &o.z); V3 d = {v.x - o.x, v.y - o.y, v.z - o.z}; float l = sqrtf(d.x * d.x + d.y * d.y + d.z * d.z) + 1e-4f; d.x /= l; d.y /= l; d.z /= l;
	const HArme *r = &he_armes[he.arme]; float h = sqrtf(d.x * d.x + d.z * d.z) + 1e-4f, e = vers || r->tir == 2 ? 0 : r->ecart * sqrtf(alea()), an = alea() * 2 * PI, u = cosf(an) * e, w = sinf(an) * e; d = (V3){d.x - d.z / h * u - d.x * d.y / h * w, d.y + h * w, d.z + d.x / h * u - d.z * d.y / h * w};
	l = he_arret(o, d, camp.mission == 19 ? 160 : 120, 0); *ex = o.x + d.x * l; *ey = o.y + d.y * l; *ez = o.z + d.z * l;
}
static void he_feu(float x, float y, float z, int sol) { tir_feu(&he, (V3){x, y, z}, sol); }
/* en visant : l'ennemi verrouillé, le même choix qu'avant (maj_patrick) ; la vue glisse vers lui */
static void he_verrouiller(Perso *p, float dt) {
	const int lun = visees[arme].type >= VISEE_OPTIQUE && !en_ligne; if (!visee_on || he_armes[he.arme].famille == F_MACHETTE) { cible = -1; return; }
	if (cible >= 0 && persos[cible].etat == E_MORT) cible = -1;
	if (cible < 0) {
		float meilleur = 1e9f, fx = he_regard.x, fz = he_regard.z, l = sqrtf(fx * fx + fz * fz) + 1e-4f; fx /= l; fz /= l;
		for (int i = 0; i < nb_persos; i++) {
			Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue;
			float dx = q->x - p->x, dz = q->z - p->z, d = sqrtf(dx * dx + dz * dz); if (d > (lun ? 105 : 48)) continue;
			float c = (dx * fx + dz * fz) / (d + .01f), score = lun ? (1 - c) * 2000 + d * .1f : d * (2 - c);
			if (c > (lun ? .94f : .35f) && score < meilleur && monde_vue_libre(p->x + pench_x, p->y + oeil_h - .1f, p->z + pench_z, q->x, q->y + 1.4f, q->z)) { meilleur = score; cible = i; }
		}
	}
	if (cible < 0 || en_ligne) return;
	Perso *q = &persos[cible]; float c, t; he_angles((V3){q->x, q->y + 1.2f - .45f * q->acc, q->z}, &c, &t); patrick->a = he_vers(patrick->a, c, 2.5f * dt); tangage += (t - tangage) * borner(dt * 4, 0, 1);
}

/* ---- arme en main ---- */
static void he_armes_jeu(int h, int vers_le_jeu) {   /* chargeur et réserve de l'arme h */
	if (h < 0 || !est_feu(A_DE[h])) return; int *m = arme_balles(A_DE[h]), *r = arme_stock(A_DE[h]);
	if (vers_le_jeu) { *m = he_balles[h]; *r = he_reserve[h]; } else { he_balles[h] = *m; he_reserve[h] = *r; }
}
static void he_recharger(void) { if (acteur_recharger(&he)) { voix_attente = 0; dire(VOIX_RECHARGE, patrick->x, patrick->z, 2.0f); } }
/* ce que l'arme fait dans le jeu : temps restant de la recharge et du changement, pour l'affichage, la lunette et les points de contrôle */
static void he_etat_arme(void) {
	const HArme *r = &he_armes[he.arme]; float T = r->tir == 2 ? r->recharge * (r->chargeur - he_balles[he.arme]) + .1f : r->recharge - he.recharge_t; recharge_t = he.recharge_t > 0 && r->famille <= F_COURT ? fmaxf(T, .02f) : 0; chg_t = he.change > 0 || he.suivante != he.arme ? .05f : 0;
}
static void he_replique(void) {   /* réplique de Patrick au début d'une rafale (1 fois sur 3, au plus toutes les 8 s) */
	static float cd = 0; int n = 0, ok[5]; for (int i = 0; i < 5; i++) if (son_existe(VOIX_PTIR0 + i)) ok[n++] = i;
	if (temps_scene < cd) cd = temps_scene - 9; if (n && temps_scene - cd > 8 && alea() < .34f) { voix_attente = 0; dire(VOIX_PTIR0 + ok[rand() % n], patrick->x, patrick->z, 2.0f); cd = temps_scene; }
}
static void frapper(Perso *p); static void maj_armes(Perso *p, u32 appuye, float dt); static void tir_patrick(int visee);
/* tirer, frapper, lancer, recharger */
static void he_se_battre(Perso *p, float dt, u32 t, u32 n, float ec) {
	Acteur *a = &he; const HArme *r = &he_armes[a->arme]; int pret = !a->vide && a->suivante == a->arme && a->change <= 0 && !he_passage; feu_t -= dt; feu_cd -= dt; tampon = (n & PSP_CTRL_RTRIGGER) ? .30f : tampon - dt;
	if ((n & PSP_CTRL_SELECT) && pret) he_recharger();
	if (r->famille >= F_MACHETTE) {      /* une lame : trois coups qui s'enchaînent ; couché, il se relève d'abord */
		if (he_corps == 2) { if (n & PSP_CTRL_RTRIGGER) he_posture = 1; maj_armes(p, 0, dt); return; }
		he_detonateur = charge.posee;
		if (a->arme != HA_MACHETTE) {      /* grenade : lancée par-dessus l'épaule ; bombe : posée un genou à terre */
			float l0 = lance_t; int posee = charge.posee; if (n & PSP_CTRL_RTRIGGER) feu_t = 1.5f; if (a->change <= 0 && a->suivante == a->arme) a->vide = a->arme == HA_GRENADE && lance_t > 0 && lance_fait; maj_armes(p, tampon > 0 && pret && a->coup < 0 ? PSP_CTRL_RTRIGGER : 0, dt);
			if (lance_t > l0) { acteur_frapper(a, 2); tampon = 0; } if (charge.posee && !posee) { he_pose_t = .8f; tampon = 0; } else if (posee && !charge.posee) tampon = 0; return;
		}
		if (tampon > 0 && pret && (a->coup < 0 || a->coup_t > coup_duree(a->famille, a->coup) * .62f)) { acteur_frapper(a, coup_n); coup_n = (coup_n + 1) % NB_COUPS; feu_t = 1.5f; tampon = 0; }
		if (a->coup < 0 && feu_t < .6f) coup_n = 0; maj_armes(p, 0, dt); return;
	}
	maj_armes(p, 0, dt);
	int veut = r->tir == 1 ? (t & PSP_CTRL_RTRIGGER) != 0 : tampon > 0; if (!veut || !pret) return;
	if (a->recharge_t > 0) { if (r->tir == 2 && he_balles[a->arme] > 0 && (n & PSP_CTRL_RTRIGGER)) a->recharge_t = 0; return; }
	if (feu_t <= 0) he_replique(); feu_t = fmaxf(feu_t, 1.1f);
	if (he_balles[a->arme] <= 0) {
		if (n & PSP_CTRL_RTRIGGER) { son_jouer(SON_VIDE, .6f, 0); if (he_reserve[a->arme] <= 0) annoncer(armes_fardc ? "Vide : change d'arme, ou ramasse les munitions des M23." : "Plus de munitions : ramasse celles des M23 tombés.", 2); }
		tampon = 0; he_recharger(); return;
	}
	int leve = (vue_fps || (he_leve() && fabsf(ec) < .22f)); if (!leve || feu_cd > 0 || a->glisse_t > 0) return;
	tir_patrick(visee_on); p->rafale = 6; he_balles[a->arme]--; feu_cd = 1 / r->cadence; tampon = 0; monte += .0075f * r->monte * (he_corps == 2 ? .55f : he_corps ? .8f : 1); patrick->a += (alea() - .5f) * .006f * r->monte;
	if (!he_balles[a->arme]) feu_cd = fmaxf(feu_cd, .35f);
}

/* ---- la planche des armes (croix du haut maintenue) : le jeu s'arrête, sauf en ligne où elle ne s'ouvre pas ---- */
static const signed char PLANCHE[9] = {A_AK, A_SVD, A_VSS, A_POMPE, A_PM, A_PISTOLET, A_MACHETTE, A_GRENADE, A_BOMBE};
static void he_planche_ouvrir(void) { if (en_ligne) return; he_planche = 1; he_entree = 0; he_ici = 0; for (int i = 0; i < 9; i++) if (PLANCHE[i] == arme) he_ici = i; son_jouer(SONP_CULASSE, .10f, 0); }
static void he_planche_maj(float dt, u32 n) {
	he_entree += dt; int c = he_ici % 3, l = he_ici / 3, av = he_ici; if (n & PSP_CTRL_RIGHT) c = (c + 1) % 3; if (n & PSP_CTRL_LEFT) c = (c + 2) % 3; if (n & PSP_CTRL_DOWN) l = (l + 1) % 3; if (n & PSP_CTRL_UP) l = (l + 2) % 3; he_ici = l * 3 + c; if (he_ici != av) son_jouer(SONP_CULASSE, .10f, 0);
	if (n & PSP_CTRL_CROSS) { int a = PLANCHE[he_ici]; if (!arme_possedee(a)) { son_jouer(SON_VIDE, .5f, 0); return; } he_planche = 0; if (a != arme) prendre_arme(a); }
	else if (n & (PSP_CTRL_CIRCLE | PSP_CTRL_START)) he_planche = 0;
}

/* ---- la marche ---- */
static void maj_couvert(Perso *p, int visee, int tire, float dt); static void patrick_suite(Perso *p, float dt);
static void heros_maj(SceCtrlData *pad, u32 n, float dt) {
	Perso *p = patrick; Acteur *a = &he; const u32 t = pad->Buttons; he_joue = 1;
	if (he_scope != vue_fps) { he_scope = vue_fps; if (vue_fps) he_oeil = (V3){p->x + pench_x, p->y + oeil_h, p->z + pench_z}; float y, z; he_angles(he_cible, &y, &z); p->a = y; tangage = z; }      /* l'oeil entre dans la lunette, ou en sort : le même point reste au milieu */
	if (a->suivante != HA_DE[arme] && !(lance_t > 0 && a->arme == HA_GRENADE)) acteur_prendre(a, HA_DE[arme], 0);
	he_armes_jeu(a->arme, 0); const HArme *r = &he_armes[a->arme]; int lame = r->famille >= F_MACHETTE;
	float ax = he_manche(pad->Lx), ay = he_manche(pad->Ly);
	/* caméra : Carré et Rond tournent la vue, Triangle et Croix la lèvent et la baissent ; plus lente en visant */
	float tour = ((t & PSP_CTRL_CIRCLE) ? 1 : 0) - ((t & PSP_CTRL_SQUARE) ? 1 : 0), leve = ((t & PSP_CTRL_TRIANGLE) ? 1 : 0) - ((t & PSP_CTRL_CROSS) ? 1 : 0), lent = visee_on && !lame ? .55f : 1, vh = 2.3f * lent, vv = 1.2f * lent;
	if (vue_fps) { vh = visee_arme()->rotation; vv = vh * .6f; }
	static float vt, vl; vt += (tour * vh - vt) * borner(dt * 10, 0, 1); vl += (leve * vv - vl) * borner(dt * 10, 0, 1);
	p->a -= vt * dt; tangage = borner(tangage + vl * dt, -.72f, .60f); monte -= monte * borner(dt * 7, 0, 1);
	if (tour || leve) manuel = 1.6f; else manuel -= dt;
	/* croix du bas : debout, accroupi, couché, debout ; croix du haut : arme suivante, planche si on la maintient */
	if ((n & PSP_CTRL_DOWN) && !he_passage) he_posture = (he_posture + 1) % 3;
	if (t & PSP_CTRL_UP) { if (haut_t > 0 || (n & PSP_CTRL_UP)) haut_t += dt; if (haut_t > .36f && haut_t < 9) { haut_t = 10; he_planche_ouvrir(); } } else { if (haut_t > 0 && haut_t < 9) changer_arme(1); haut_t = 0; }
	/* abris du jeu : arrêté contre un obstacle bas, il se baisse tout seul ; L ou R le fait se relever pour tirer par-dessus */
	he_abri_t = couvert == 1 && he_vitesse < .4f && !visee_on && !(t & PSP_CTRL_RTRIGGER) && feu_t <= 0 ? he_abri_t + dt : 0; he_pose_t -= dt;
	int veut = he_pose_t > 0 && he_posture != 2 ? 1 : he_posture == 0 && he_abri_t > .30f ? 1 : he_posture == 1 && couvert == 1 && (visee_on || feu_t > 0 || (t & PSP_CTRL_RTRIGGER)) ? 0 : he_posture;
	if (!he_passage && he_corps != veut) {
		if (veut == 2) { he_passage = 1; acteur_changer(a, a->famille, G_SE_COUCHER, he_corps == 1 ? .40f : 0); } else if (he_corps == 2) { he_passage = 2; acteur_changer(a, a->famille, G_SE_LEVER, 0); } else he_corps = veut;
	} else if (he_passage == 1 && (a->geste != G_SE_COUCHER || acteur_fini(a))) { he_passage = 0; he_corps = 2; }
	else if (he_passage == 2 && (a->geste != G_SE_LEVER || acteur_fini(a) || (veut == 1 && a->temps > .84f))) { he_passage = 0; he_corps = veut == 2 ? 1 : veut; }
	/* déplacement voulu */
	const int corps = he_corps, passage = he_passage;
	float l = sqrtf(ax * ax + ay * ay); if (l > 1) { ax /= l; ay /= l; l = 1; }
	int tire = (t & PSP_CTRL_RTRIGGER) && !lame, vise = (visee_on || feu_t > 0) && !passage; he_course_t = l > .93f && !corps && !passage && !(vise && !lame) ? he_course_t + dt : 0; int court = he_course_t > .45f && !(lame && visee_on);
	float sx = sinf(p->a), cx = cosf(p->a), dx = sx * -ay - cx * ax, dz = cx * -ay + sx * ax;     /* avant = (s, c), droite = (-c, s) */
	float vmax = passage ? 0 : corps == 2 ? (tire ? 0 : .42f) : corps == 1 ? (tire || (feu_t > .7f && !lame) ? 0 : 1.0f) : court ? 6.0f : vise && !lame ? 1.35f : 1.80f; if (l > .02f && !court) vmax *= .55f + .45f * l;
	if (he_pose_t > 0) vmax = 0; vmax *= k12_ralenti;      /* dans la rivière */
	V3 but = {l > .02f ? dx / l * vmax : 0, 0, l > .02f ? dz / l * vmax : 0};
	if (corps == 2 && vmax > 0 && l > .02f) { float v = vmax * fmaxf(0, cosf(he_ecart(atan2f(dx, dz) - a->cap))); but = (V3){sinf(a->cap) * v, 0, cosf(a->cap) * v}; }      /* il rampe dans le sens du corps */
	float k = borner(dt * (l > .02f ? 5.5f : 8.0f), 0, 1); he_vit.x += (but.x - he_vit.x) * k; he_vit.z += (but.z - he_vit.z) * k;
	/* sur la carte : murs, lac ; allongé, la tête et les pieds comptent aussi */
	float x0 = p->x, z0 = p->z; p->x += he_vit.x * dt; p->z += he_vit.z * dt;
	if (k12_lac && monde_sol(p->x, p->z) < LAC_Y - .45f) { p->x = x0; p->z = z0; if (monde_sol(p->x, p->z) < LAC_Y - .45f) p->z -= 2 * dt; }
	monde_pousser(&p->x, &p->z, .5f);
	if (corps == 2) for (int i = -1; i <= 1; i += 2) { float hx = p->x + sinf(a->cap) * .70f * i, hz = p->z + cosf(a->cap) * .70f * i, qx = hx, qz = hz; monde_pousser(&qx, &qz, .22f); p->x += borner(qx - hx, -1.5f * dt, 1.5f * dt); p->z += borner(qz - hz, -1.5f * dt, 1.5f * dt); }
	p->y = monde_sol(p->x, p->z) - (k12_ralenti < 1 ? .35f : 0);
	{ float rx = (p->x - x0) / (dt + 1e-4f), rz = (p->z - z0) / (dt + 1e-4f), v2 = he_vit.x * he_vit.x + he_vit.z * he_vit.z; if (v2 > .04f && rx * rx + rz * rz < v2 * .72f) { float q = borner(dt * 14, 0, 1); he_vit.x += (rx - he_vit.x) * q; he_vit.z += (rz - he_vit.z) * q; } }      /* un mur l'arrête : les jambes aussi */
	/* contre un mur, en visant près du coin, il fait un pas de côté (pench, réglé par maj_couvert) */
	float mx = p->x + pench_x, mz = p->z + pench_z; V3 vu = {he_vit.x + (pench_x - he_px) / (dt + 1e-4f), 0, he_vit.z + (pench_z - he_pz) / (dt + 1e-4f)}; he_px = pench_x; he_pz = pench_z;
	he_vitesse = sqrtf(vu.x * vu.x + vu.z * vu.z); p->vit = sqrtf(he_vit.x * he_vit.x + he_vit.z * he_vit.z); int bouge = he_vitesse > (corps == 2 ? .12f : .35f);
	/* ce que l'on vise : l'ennemi verrouillé, sinon ce qu'il y a au milieu de l'image */
	he_verrouiller(p, dt);
	{ float s0 = vue_fps ? .5f : fminf(d_vue, he_libre) + 1; V3 o = {he_oeil.x + he_regard.x * s0, he_oeil.y + he_regard.y * s0, he_oeil.z + he_regard.z * s0}; static int im; im++;
	  if (vise || (im & 3) == 0) { float d = he_arret(o, he_regard, camp.mission == 19 ? 160 : 120, 0), cd = s0 + fmaxf(d, 1.5f); cible_d += (cd - cible_d) * (fabsf(cd - cible_d) > 12 && feu_t > 0 ? 1 : borner(dt * 12, 0, 1)); }
	  he_cible = (V3){he_oeil.x + he_regard.x * cible_d, he_oeil.y + he_regard.y * cible_d, he_oeil.z + he_regard.z * cible_d}; }
	V3 point = he_cible; if (cible >= 0) point = (V3){persos[cible].x, persos[cible].y + 1.2f - .45f * persos[cible].acc, persos[cible].z};
	float hx = point.x - mx, hz = point.z - mz, hh = p->y + (corps == 2 ? .30f : corps ? 1.02f : 1.46f), hd = fmaxf(sqrtf(hx * hx + hz * hz), 1.5f), vers = lame ? p->a : atan2f(hx, hz);
	if (a->arme == HA_MACHETTE && feu_t > 0) {      /* la lame va vers l'ennemi à portée, s'il est devant */
		float dm = 3.0f; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue; float qx = q->x - p->x, qz = q->z - p->z, d = sqrtf(qx * qx + qz * qz); if (d < dm && fabsf(he_ecart(atan2f(qx, qz) - p->a)) < 1.2f) { dm = d; vers = atan2f(qx, qz); } }
	}
	/* le corps se tourne vers sa marche ; en visant, le buste reste vers la cible et les jambes vont où il marche, en reculant s'il le faut */
	float avant = a->cap, sens = 1, tors = 0, cap = a->cap; int feu = vise && !lame;
	if (corps == 2) { if (l > .02f && !tire && !passage) cap = he_vers(cap, atan2f(dx, dz), dt * 1.5f); else if (feu) cap = he_vers(cap, vers, dt * 1.7f * borner(fabsf(he_ecart(vers - cap)) * 4, .1f, 1)); if (feu) tors = borner(he_ecart(vers - cap), -.38f, .38f); }
	else if (feu && (!court || !bouge)) {
		float c = vers; if (bouge) { float m = atan2f(vu.x, vu.z), e = he_ecart(m - vers); if (fabsf(e) > 1.85f) { sens = -1; e = he_ecart(m + PI - vers); } c = vers + borner(e, -1.1f, 1.1f); }
		float e = fabsf(he_ecart(c - cap)); cap = he_vers(cap, c, dt * (bouge ? 7 : 6.5f * borner(e * 2.5f, 0, 1))); tors = borner(he_ecart(vers - cap), -1.25f, 1.25f);
	} else if (lame && feu_t > 0 && a->coup >= 0) cap = he_vers(cap, vers, dt * 9 * borner(fabsf(he_ecart(vers - cap)) * 3, 0, 1));
	else if (he_vitesse > .25f && l > .02f) { float c = atan2f(vu.x, vu.z), e = fabsf(he_ecart(c - cap)); cap = he_vers(cap, c, dt * (2.5f + 5.5f * e)); }
	else if (vise && !bouge) { float e = fabsf(he_ecart(p->a - cap)); cap = he_vers(cap, p->a, dt * 5 * borner(e * 2, 0, 1)); }
	float tv = borner((cap - avant) / (dt + 1e-4f), -4, 4) * he_vitesse; a->penche += ((feu ? 0 : borner(-tv * .010f, -.13f, .13f)) - a->penche) * borner(dt * 6, 0, 1); a->torsion += (tors - a->torsion) * borner(dt * 14, 0, 1);
	/* la caméra revient doucement derrière lui quand on ne la tourne pas */
	if (manuel <= 0 && he_vitesse > .6f && !feu) { float e = he_ecart(cap - p->a); p->a += sinf(e) * borner(he_vitesse / 4, .25f, 1) * .95f * dt; }
	if (p->a > PI) p->a -= 2 * PI; if (p->a < -PI) p->a += 2 * PI;
	/* couché, le corps suit la pente */
	if (corps == 2 || passage) { float s = sinf(cap), c = cosf(cap), pa = atanf((monde_sol(mx + s * .8f, mz + c * .8f) - monde_sol(mx - s * .8f, mz - c * .8f)) / 1.6f), pc = atanf((monde_sol(mx + c * .35f, mz - s * .35f) - monde_sol(mx - c * .35f, mz + s * .35f)) / .7f), q = borner(dt * 7, 0, 1); a->pente_av += (borner(pa, -.6f, .6f) - a->pente_av) * q; a->pente_cote += (borner(pc, -.6f, .6f) - a->pente_cote) * q; }
	/* gestes ; laissé seul un moment, il surveille les alentours */
	he_attente = bouge || tour || leve || n || vise || corps || passage || a->change > 0 || he_attente > 9 + geste_duree(G_SURVEILLE) ? 0 : he_attente + dt;
	if (fabsf(p->y - he_y) > 1.5f) he_y = p->y; else he_y += (p->y - he_y) * borner(dt * 18, 0, 1); a->pos = (V3){mx, he_y, mz}; a->cap = he_ecart(cap); a->vitesse = he_vitesse * sens;
	if (!passage) acteur_geste(a, corps == 2 ? (bouge ? G_RAMPE : G_COUCHE) : corps ? (bouge ? G_ACC_MARCHE : vise ? G_GENOU : G_ACCROUPI) : bouge ? (he_vitesse > 3.1f ? G_COURSE : vise ? G_VISE_MARCHE : G_MARCHE) : vise ? G_VISE : he_attente > 9 ? G_SURVEILLE : G_CALME);
	float tang = atan2f(point.y - hh, hd); a->visee += ((feu ? borner(tang, -.55f, .50f) : 0) - a->visee) * borner(dt * 12, 0, 1);
	V3 loin = {mx + sinf(p->a) * 12, p->y + 1.62f + 12 * tanf(borner(tangage + .16f, -.4f, .4f)), mz + cosf(p->a) * 12}; acteur_regarder(a, dt, !vise && !passage && a->geste != G_SURVEILLE && he_vitesse < 3, loin);
	he_se_battre(p, dt, t, n, he_ecart(vers - cap - a->torsion)); { int h = a->arme; acteur_armes_maj(a, dt); he_armes_jeu(h, 1); if (a->arme != h) he_armes_jeu(a->arme, 0); }
	if (acteur_animer(a, dt)) { static int d; d = !d; son_jouer(SON_HERBE0 + (int)(alea() * 3.99f), a->geste == G_COURSE ? .55f : corps ? .16f : .30f, d ? .15f : -.15f); }      /* pas */
	{ static float froisse; froisse = a->geste == G_RAMPE || passage ? froisse + dt : .4f; if (froisse > .62f) { froisse = 0; son_jouer(SON_HERBE0 + (int)(alea() * 3.99f), .20f, 0); } }      /* froissement sous le corps */
	if (a->coup >= 0 && a->arme == HA_MACHETTE && tir_lame(a)) { float v = p->a; p->a = cap; frapper(p); p->a = v; }
	/* ce que le reste du jeu regarde : posture, hauteur des yeux, geste */
	accroupi = he_corps >= 1 || he_passage; maj_couvert(p, visee_on, (t & PSP_CTRL_RTRIGGER) != 0 || feu_t > 0, dt); if (p->rafale > 0) p->rafale--; p->tir_cd = feu_cd; he_etat_arme();
	jouer(p, vise ? (p->vit > .5f ? cs_patrick.marche : cs_patrick.tir) : p->vit > 4.5f ? cs_patrick.course : p->vit > .3f ? cs_patrick.marche : cs_patrick.arme); p->t += dt;
	patrick_suite(p, dt);
}
/* Le Patrick du jeu mené par autre chose que le joueur : scène filmée, chute, véhicule. Le corps suit sa place, sa vitesse et son geste */
static void he_suivre(float dt) {
	Perso *p = patrick; Acteur *a = &he; float dx = p->x - a->pos.x, dz = p->z - a->pos.z, d = sqrtf(dx * dx + dz * dz), v = d > 3 || dt <= 0 ? 0 : d / dt; const int mort = p->etat == E_MORT || p->clip == cs_patrick.mort;
	if (!mort) he_debout(); else { he_passage = 0; feu_t = 0; } if (d > 3) { he_pivot_ok = 0; he_vitesse = 0; } else he_vitesse += (fminf(v, 7) - he_vitesse) * borner(dt * 10, 0, 1);
	a->pos = (V3){p->x, p->y, p->z}; he_y = p->y; he_px = pench_x; he_pz = pench_z; a->vitesse = he_vitesse; cible_d = 40;
	if (a->suivante != HA_DE[arme]) acteur_prendre(a, HA_DE[arme], 1); he_armes_jeu(a->arme, 0); if (a->recharge_t > 0) a->recharge_t = 0; float q = borner(dt * 8, 0, 1); a->torsion -= a->torsion * q; a->visee -= a->visee * q; a->penche -= a->penche * q; a->tete_cap -= a->tete_cap * q; a->tete_tang -= a->tete_tang * q;
	if (mort) {
		if (a->geste != G_MORT) {      /* touché à terre, il y reste ; accroupi, il finit de tomber */
			const float fin = geste_duree(G_MORT) - .01f; const int bas = a->geste == G_SE_COUCHER ? a->temps > .55f : a->geste == G_SE_LEVER ? a->temps < .80f : a->geste == G_COUCHE || a->geste == G_RAMPE;
			acteur_changer(a, a->famille, G_MORT, fminf(fmaxf(p->t, bas ? fin : accroupi ? 1.85f : 0), fin)); if (p->t > 1) { a->melange = 0; a->couche = 1; } if (p->etat != E_MORT) a->cap = p->a; a->coup = -1; }
		float s = sinf(a->cap), c = cosf(a->cap); a->pente_av += (borner(atanf((monde_sol(p->x + s * .8f, p->z + c * .8f) - monde_sol(p->x - s * .8f, p->z - c * .8f)) / 1.6f), -.5f, .5f) - a->pente_av) * q;
	} else {
		a->cap = he_vers(a->cap, p->a, d > 3 ? 9 : dt * 9); int bas = p->acc > .5f && !p->k_mont; float w = he_vitesse;
		acteur_geste(a, w > 3.1f && !p->k_mont ? G_COURSE : w > .35f && !p->k_mont ? (bas ? G_ACC_MARCHE : p->clip == cs_patrick.tir ? G_VISE_MARCHE : G_MARCHE) : p->clip == cs_patrick.tir ? (bas ? G_GENOU : G_VISE) : bas ? G_ACCROUPI : G_CALME);
	}
	acteur_armes_maj(a, dt); acteur_animer(a, dt); if (cine_actif || mort) { recharge_t = 0; chg_t = 0; }
}
/* une fois par image, après les déplacements et avant la caméra */
static void he_image(float dt) {
	static int menait; if (!he_ok) return; if (!he_joue) he_suivre(dt); else if (!menait && !vue_fps) tangage = HE_VUES[vue_choix % 3].tang;      /* la main revient au joueur : regard de la prairie */
	menait = he_joue; he_joue = 0; he_pret = 1; if (cine_actif) he_ecarte = 0;      /* une scène filmée écarte et remet les plantes elle-même */ tirs_maj(dt, temps_scene); he_vue();
}

/* ---- la caméra de la prairie, tenue hors des murs ---- */
static void grotte_camera(float *x, float *y, float *z);      /* partie_camp.c : mission 15, l'objectif reste dans la grotte */
static float he_passe(V3 a, V3 b) {   /* part libre du trajet de a vers b */
	if (monde_vue_libre(a.x, a.y, a.z, b.x, b.y, b.z)) return 1; float u = 0, v = 1; for (int i = 0; i < 6; i++) { float m = (u + v) / 2; if (monde_vue_libre(a.x, a.y, a.z, a.x + (b.x - a.x) * m, a.y + (b.y - a.y) * m, a.z + (b.z - a.z) * m)) u = m; else v = m; } return u;
}
/* rien entre l'objectif et lui : les branches et les buissons qui s'y trouvent ne se dessinent pas (la prairie a sa propre herbe, qui s'écarte déjà) */
static void he_feuilles(V3 o) {
	static V3 he_vu_de;
	const V3 t = {he.pos.x, he.pos.y + (he_corps == 2 ? .7f : he_corps ? 1.2f : 1.5f), he.pos.z}; float a = o.x - he_vu_de.x, b = o.y - he_vu_de.y, c = o.z - he_vu_de.z; static V3 tete; float d = t.x - tete.x, h = t.y - tete.y, g = t.z - tete.z;
	if (pr_active || (he_ecarte && a * a + b * b + c * c < .04f && d * d + h * h + g * g < .04f)) return; he_vu_de = o; tete = t; he_ecarte = 1;
	float s[5][4]; for (int i = 0; i < 5; i++) { static const float U[5] = {0, .22f, .44f, .64f, .82f}, R[5] = {1.0f, .80f, .60f, .45f, .35f}; s[i][0] = o.x + (t.x - o.x) * U[i]; s[i][1] = o.y + (t.y - o.y) * U[i]; s[i][2] = o.z + (t.z - o.z) * U[i]; s[i][3] = R[i]; }
#ifdef TEST_MEM   /* test : durée de la recherche des feuillages, la plus longue notée dans ms0:/feuilles.txt */
	u64 t0, t1; sceRtcGetCurrentTick(&t0); monde_feuilles_ecarter(s, 5); sceRtcGetCurrentTick(&t1); static int nb, tot, max, us; us = (int)(t1 - t0); nb++; tot += us; if (us > max) max = us; if (nb % 60 == 0) { FILE *f = fopen("ms0:/feuilles.txt", "a"); if (f) { fprintf(f, "%d fois, moyenne %d us, au plus %d us\n", nb, tot / nb, max); fclose(f); } }
#else
	monde_feuilles_ecarter(s, 5);
#endif
}
static void he_feuilles_remettre(void) { if (he_ecarte) { he_ecarte = 0; monde_plantes_remettre(); } }
/* 28/12 : regard vers le bas sous une porte ou dans une maison : l'oeil monte, il s'arrête sous le linteau, le plafond ou le toit */
static float he_plafond(V3 a, V3 b) {
	if (b.y - he_pivot.y < 1.95f || !monde_pres_mur(a.x, a.z, 2.5f)) return 1;
#ifdef TEST_MEM   /* test : durée, notée dans ms0:/plafond.txt */
	u64 t0, t1; sceRtcGetCurrentTick(&t0); const float u = monde_plein(&a.x, &b.x); sceRtcGetCurrentTick(&t1); static int nb, tot, max; const int us = (int)(t1 - t0); nb++; tot += us; if (us > max) max = us;
	if (nb % 60 == 0) { FILE *g = fopen("ms0:/plafond.txt", "a"); if (g) { fprintf(g, "%d fois, moyenne %d us, max %d us\n", nb, tot / nb, max); fclose(g); } } return u;
#else
	return monde_plein(&a.x, &b.x);
#endif
}
static void he_camera(float dt, float *e, float *c) {
	const Acteur *a = &he; const int vivant = patrick->etat != E_MORT, w = vue_choix > 2 ? 0 : vue_choix, posture = !vivant ? 1 : he_posture ? he_posture : he_corps == 1 ? 1 : 0; int v = vivant && visee_on && he_armes[a->arme].famille <= F_COURT && !he_passage; float k = borner(dt * (v ? 7 : 4), 0, 1), bas = posture == 2 ? .62f : posture ? .42f : 0;
	d_vue += ((v ? (posture == 2 ? 3.3f : 2.15f) : HE_VUES[w].dist) - d_vue) * k; h_vue += ((v ? 1.68f : HE_VUES[w].haut) - bas - h_vue) * k; s_vue += ((v ? .56f : HE_VUES[w].cote) - s_vue) * k;
	f_vue += ((v ? (posture == 2 ? 46 : 40) : HE_VUES[w].fov + (he_vitesse > 3.5f ? 3 : 0)) - f_vue) * borner(dt * (v ? 7 : 3), 0, 1);
	V3 p = {a->pos.x, a->pos.y, a->pos.z}; if (!he_pivot_ok || fabsf(p.x - he_pivot.x) + fabsf(p.z - he_pivot.z) > 4) { he_pivot = p; he_pivot_ok = 1; he_libre = 9; he_dh = 0; }
	float q = borner(dt * 9, 0, 1); he_pivot.x += (p.x - he_pivot.x) * q; he_pivot.y += (p.y - he_pivot.y) * borner(dt * 5, 0, 1); he_pivot.z += (p.z - he_pivot.z) * q;
	float ta = tangage + monte;
	/* murs : l'épaule d'abord, puis le recul ; la caméra s'avance tout de suite et repart doucement */
	V3 t = {he_pivot.x, he_pivot.y + h_vue, he_pivot.z}, s = he_place(patrick->a, ta, 0), o; float u = he_passe(t, s); if (u < 1) { u = fmaxf(0, u - .30f / s_vue); s = (V3){t.x + (s.x - t.x) * u, t.y, t.z + (s.z - t.z) * u}; }
	V3 dir = {sinf(patrick->a) * cosf(ta), sinf(ta), cosf(patrick->a) * cosf(ta)}, f = {s.x - dir.x * (d_vue + .30f), s.y - dir.y * (d_vue + .30f), s.z - dir.z * (d_vue + .30f)}; u = fminf(he_passe(s, f), he_plafond(s, f));
	float libre = u < 1 ? fmaxf(.30f, u * (d_vue + .30f) - .30f) : 9;
	if (libre < he_libre) he_libre = libre; else he_libre += (fminf(libre, d_vue + .5f) - he_libre) * borner(dt * 4, 0, 1); float d = fminf(d_vue, he_libre); o = (V3){s.x - dir.x * d, s.y - dir.y * d, s.z - dir.z * d};
	/* jamais dans le sol ; sur la prairie, l'oeil passe au-dessus des grandes herbes et se penche vers le personnage */
	float sol = monde_sol(o.x, o.z) + (pr_active ? 1.15f + .80f * adoucir((pr_bord(o.x, o.z) + 15) / 9) : .35f), leve = o.y < sol ? sol - o.y : 0; he_dh += (leve - he_dh) * borner(dt * 7, 0, 1); if (he_dh < leve - .35f) he_dh = leve - .35f;
	float g = tirs_secousse * .010f, tang = ta - (v ? 0 : atan2f(he_dh * .50f, fmaxf(d, 1))) + g * (alea() - .5f), cap = patrick->a + g * (alea() - .5f); o.y += he_dh;
	if (camp.mission == 15) grotte_camera(&o.x, &o.y, &o.z);
	he_oeil = o; he_regard = (V3){sinf(patrick->a) * cosf(tang), sinf(tang), cosf(patrick->a) * cosf(tang)}; if (secousse > 0) o.y += ((rand() & 255) / 128.0f - 1) * secousse * .07f; fov = f_vue; roulis = 0;
	he_feuilles(o);
	e[0] = o.x; e[1] = o.y; e[2] = o.z; c[0] = o.x + sinf(cap) * cosf(tang); c[1] = o.y + sinf(tang); c[2] = o.z + cosf(cap) * cosf(tang);
}
static float he_viseur(float ex, float ey, float ez) {   /* l'oeil dans la lunette : rend la hauteur du regard, recul compris */
	he_feuilles_remettre(); float t = tangage + monte * fov / 50; he_oeil = (V3){ex, ey, ez}; he_regard = (V3){sinf(patrick->a) * cosf(t), sinf(t), cosf(patrick->a) * cosf(t)}; he_pivot = he.pos; he_dh = 0; return t;
}

/* ---- dessin ---- */
static float he_d2 = -1;      /* carré de la distance de Patrick, s'il est à dessiner dans cette image */
static void lumieres(void);
static void he_lumiere(void) {   /* soleil de la carte : ombre couchée au sol, reflets des douilles */
	V3 s = {.45f, .8f, .4f}; if (climat && climat->dir[1] > 0) s = (V3){climat->dir[0], climat->dir[1], climat->dir[2]}; float l = sqrtf(s.x * s.x + s.y * s.y + s.z * s.z), h = sqrtf(s.x * s.x + s.z * s.z) + 1e-4f, L = fminf(h / fmaxf(s.y, .05f), 2.9f); he_soleil = (V3){s.x / l, s.y / l, s.z / l}; he_ombre_x = -s.x / h * L; he_ombre_z = -s.z / h * L; he_voile = BRUME;
}
static int he_dessine(void) { return he_d2 >= 0; }
/* un compagnon ou un habitant entre l'objectif et Patrick, ou collé à l'objectif, ne se dessine pas ; un ennemi, si : le joueur doit le voir venir */
static int he_masque(const Perso *p) {
	if (p == patrick || p->type == T_M23 || p->etat == E_MORT || cine_actif || vue_fps || !he_actif() || !he_dessine()) return 0;
	float ax = he.pos.x - he_oeil.x, az = he.pos.z - he_oeil.z, d = sqrtf(ax * ax + az * az) + 1e-3f, px = p->x - he_oeil.x, pz = p->z - he_oeil.z, u = (px * ax + pz * az) / d, l = fabsf(px * az - pz * ax) / d;
	return px * px + pz * pz < 1.45f * 1.45f || (u > 0 && u < d - .60f && l < .55f);
}
static void he_preparer(float ex, float ez) {   /* il se voit dans les scènes filmées, à terre, et par-dessus l'épaule ; pas quand la caméra est son regard, ni au volant */
	const Perso *p = patrick; float dx = p->x - ex, dz = p->z - ez, d2 = dx * dx + dz * dz; he_d2 = -1;
	if (!he_pret || !he_montre() || k12_volant || p->x > 4000 || d2 > vue_m * vue_m || (cine_actif && camp.mission == 5 && !m5_dehors) || (vue_fps && !cine_actif && p->etat != E_MORT)) { acteurs_preparer(0, 0); return; }
	Acteur *l[1] = {&he}; he_d2 = d2; he_lumiere(); acteurs_preparer(l, 1);
}
static void he_dessiner(void) {
	lumieres(); sceGuAmbient(balade ? 0xff808088 : climat ? climat_ambiante(he_d2, 0) : 0xff9a9a9a); acteurs_dessiner(); sceGuDisable(GU_TEXTURE_2D); perso_tex_oublier(); monde_tex_oublier(); lumieres(); if (pr_active) sceGuFog(14, 330, BRUME);
}

/* ---- HUD ---- */
static void he_reticule(int visee) {   /* quatre traits qui s'écartent quand l'arme bouge ; un point pour la lame */
	const HArme *r = &he_armes[he.arme]; int x = 240, y = 136; u32 c = 0xe6f4f8ff; float e = 5 + r->ecart * 160 + tirs_secousse * 30 + he_vitesse * 2; if (r->famille >= F_MACHETTE) { if (visee || feu_t > 0) hud_rect(239, 135, 3, 3, 0xb0f0f0f0); return; }
	if (!visee && feu_t <= 0) { hud_rect(239, 135, 2, 2, 0x90f0f0f0); return; } if (cible >= 0 && visee) c = 0xff4c54ff; int d = (int)e;
	for (int k = 0; k < 2; k++) { u32 q = k ? c : 0x70000000; int b = k ? 0 : 1; hud_rect(x - d - 7 - b, y - b, 7 + 2 * b, 1 + 2 * b, q); hud_rect(x + d + 1 - b, y - b, 7 + 2 * b, 1 + 2 * b, q); hud_rect(x - b, y - d - 6 - b, 1 + 2 * b, 6 + 2 * b, q); hud_rect(x - b, y + d + 1 - b, 1 + 2 * b, 6 + 2 * b, q); }
	hud_rect(x, y, 1, 1, c); if (cible >= 0 && visee) { char t[16]; float dx = persos[cible].x - patrick->x, dz = persos[cible].z - patrick->z; sprintf(t, "%d m", (int)sqrtf(dx * dx + dz * dz)); hud_texte(x + 16, y + 8, t, 1, 0xff9ca0ff, 0); }
}
static void he_planche_ecran(void) {
	static const char *RANGS[3] = {"Fusils", "De près", "Sans balle"}, *TIRS[3] = {"Coup par coup", "Tir automatique", "À pompe"}; float a = borner(he_entree * 6, 0, 1); u32 o = (u32)(255 * a) << 24, o2 = (u32)(150 * a) << 24; char t[64];
	hud_debut(); hud_rect(0, 0, 480, 272, (u32)(150 * a) << 24 | 0x0a0608); hud_texte(16, 14, "Choisir l’arme", 2, o | 0xd6e2ee, 0);
	for (int i = 0; i < 9; i++) { int x = 88 + i % 3 * 82, y = 62 + i / 3 * 54, s = i == he_ici; hud_rect(x, y, 78, 50, s ? (u32)(130 * a) << 24 | 0x5a86b0 : (u32)(70 * a) << 24 | 0x2a2226); if (s) hud_rect(x, y + 48, 78, 2, o | 0x7ab8f0); }
	for (int l = 0; l < 3; l++) hud_texte(82, 79 + l * 54, RANGS[l], 1, (l == he_ici / 3 ? o : o2) | (l == he_ici / 3 ? 0xe6eef6 : 0xa0aab4), 2);
	int g = PLANCHE[he_ici]; const HArme *r = &he_armes[HA_DE[g]]; hud_texte(344, 62, r->nom, 1, o | 0xffffff, 0); hud_texte(344, 124, r->calibre, 1, o | 0xc8d6e6, 0);
	if (!arme_possedee(g)) hud_texte(344, 142, g == A_GRENADE && grenades <= 0 ? "Plus de grenades" : g == A_BOMBE && armes_fardc ? "Plus de bombes" : "Tu ne l’as pas encore", 1, o | 0x7078ff, 0);
	else if (est_feu(g)) { hud_texte(344, 142, TIRS[r->tir], 1, o | 0xc8d6e6, 0); sprintf(t, "Balles : %d / %d", *arme_balles(g), *arme_stock(g)); hud_texte(344, 160, t, 1, o | 0xc8d6e6, 0); if (visees[g].type >= VISEE_OPTIQUE) hud_texte(344, 178, "Lunette", 1, o | 0xc8d6e6, 0); }
	else if (g == A_MACHETTE) hud_texte(344, 142, "Trois coups enchaînés", 1, o | 0xc8d6e6, 0); else { sprintf(t, "Reste : %d", g == A_GRENADE ? grenades : bombes); hud_texte(344, 142, t, 1, o | 0xc8d6e6, 0); }
	hud_texte(16, 250, "Croix directionnelle : changer     Croix : la prendre     Rond : fermer", 1, o | 0xd6dee8, 0);
	for (int i = 0; i < 9; i++) if (!arme_possedee(PLANCHE[i])) hud_rect(88 + i % 3 * 82, 62 + i / 3 * 54, 78, 48, (u32)(110 * a) << 24);
	for (int i = 0; i < 9; i++) he_arme_icone(HA_DE[(int)PLANCHE[i]], 90 + i % 3 * 82, 68 + i / 3 * 54, 74, !arme_possedee(PLANCHE[i]) ? (u32)(110 * a) << 24 | 0x808890 : i == he_ici ? o | 0xffffff : (u32)(215 * a) << 24 | 0xc4ccd4);
	he_arme_icone(HA_DE[g], 344, 78, 92, arme_possedee(g) ? o | 0xffffff : o2 | 0x808890); monde_tex_oublier(); perso_tex_oublier(); hud_debut();
}
#undef borner
#undef adoucir
#endif
