/* bataille.c (inclus dans kivunda2012.c) : 26/12, soir, demande de dev : « une guerre légendaire connue pour débuter le jeu », dans l'esprit de la première mission
   de Black Ops II, avec un contenu original. Mission 19 (numéro interne), jouée AVANT toutes les autres (ORDRE_JEU, main.c). 27/12, dev : « on met celui de la prairie » : carte prairie
   (pr_*.c, outils/prairie_bataille/carte_bataille.py), au crépuscule ; l'ancienne carte kibati reste dans data/ et monde/.
   La vraie bataille : 28 août 2013, plaine de Kibati, au nord de Goma ; le 30 août, le M23 annonce son retrait. Les personnages et les dialogues sont inventés.
   Déroulement : six tâches pendant que les deux camps reçoivent des renforts sans fin (au moins cinq minutes de combat), puis la fuite du M23, la poursuite,
   et l'hélicoptère : Patrick tire à la mitrailleuse de porte. Aucun civil dans cette mission.
   Trois sortes de soldats : les personnages du jeu (ils visent Patrick et les nôtres), les « figurants » (b_figs : la bataille au loin, des deux côtés), les équipages. */

static void obus_tomber(float x, float z);   /* ville.c */
static void tir_patrick(int bombe);
/* ================================================================ réglages */
#define B_COMBAT_MIN 300.0f   /* durée du combat avant l'arrivée des renforts (s) : dev, « au minimum 5 minutes » */
#define B_LIGNE 50.0f         /* tâche 1 : tenir la ligne */
#define B_VOL 95.0f           /* séquence en hélicoptère, au plus */
#define FIG_MAX 26            /* figurants ; le nombre dessiné suit la fluidité */
static const float B_FRONT[8] = {60, 54, 40, 29, 19, 13, -6, -20};   /* ligne de front (z) à chaque étape : elle ne bouge presque pas pendant les six tâches */
static const int B_M23[3] = {8, 13, 16};                              /* M23 vivants autour de Patrick, selon la difficulté */
#define B_LZ_X 0.0f
#define B_LZ_Z (-18.0f)
#define B_MORT_X (-51.0f)
#define B_MORT_Z (-5.0f)
/* la prairie : la crête du nord est vers z = -35 ; au-delà, la pente descend dans la brume. Le M23 en sort et s'y enfuit */
#define B_NORD (-62.0f)
#define B_SUD 117.0f
#define B_LARGE 60.0f

/* ================================================================ modèles : chargés pour cette mission, rendus après */
static int b_tex_de(const TexPerso *t, const Modele *m) { if (m) for (int i = 0; i < m->nb_tex; i++) if (m->tex[i].clut == t->clut) return 1; return 0; }
static void b_vider(Modele *m, const Modele *a, const Modele *b, int clips) {   /* a, b : modèles dont les textures sont partagées */
	for (int i = 0; i < m->nb_parties; i++) { free(m->p[i].s); free(m->p[i].index); } free(m->p);
	for (int i = 0; i < m->nb_tex; i++) if (!b_tex_de(&m->tex[i], a) && !b_tex_de(&m->tex[i], b)) { free(m->tex[i].clut); for (int k = 0; k < m->tex[i].niv; k++) free(m->tex[i].px[k]); } free(m->tex);
	if (clips) { for (int i = 0; i < m->nb_clips; i++) free(m->clips[i].m); free(m->clips); }
	memset(m, 0, sizeof *m);
}
static int b_mod;
static int b_engin_charger(Modele *m, const char *nom) {   /* data/<nom>.mkm et, s'il existe, data/<nom>_loin.mkm (au-delà de 30 m) */
	char c[48]; sprintf(c, "data/%s.mkm", nom); if (modele_charger(m, c)) return 0; sprintf(c, "data/%s_loin.mkm", nom);
	Modele *l = calloc(1, sizeof *l); if (modele_charger(l, c) == 0) m->loin = l; else free(l); return 1;
}
static void b_engin_rendre(Modele *m) { if (m->loin) { b_vider(m->loin, 0, 0, 1); free(m->loin); } b_vider(m, 0, 0, 1); }
/* 27/12, dev : « Patrick en soldat, c'est comme un futur qu'on nous montre avant la première mission ». Il s'engage en 2013 : treillis, casque, gilet et gants
   (outils/patrick_soldat.sh), pour cette mission seulement. patrick_v13 reste chargé et revient après. */
static Modele b_ps, b_psm, b_psl;
static int bras_treillis;   /* tenue voulue */
static void bras_rendre(void) { if (!bras_neufs || !bras_la) return; b_vider(&mod_bras, 0, 0, 1); b_vider(&mod_bras_m, 0, 0, 1); bras_la = bras_soldat = 0; clip_bras = -1; perso_tex_oublier(); }
static void bras_prendre(void) {
	const int soldat = bras_treillis; if (!bras_neufs || (bras_la && soldat == bras_soldat)) return; bras_rendre(); bras_la = 1;
	if (soldat) { bras_soldat = modele_charger(&mod_bras, "data/bras_soldat_long.mkm") == 0; if (bras_soldat && modele_charger(&mod_bras_m, "data/bras_soldat_main.mkm")) { b_vider(&mod_bras, 0, 0, 1); bras_soldat = 0; } }
	if (!bras_soldat) { modele_charger(&mod_bras, "data/bras_armes_long.mkm"); modele_charger(&mod_bras_m, "data/bras_armes_main.mkm"); }
	clips_soldat(&mod_bras, &cs_bras); clip_bras_m = modele_clip(&mod_bras_m, "debout_machette"); clip_bras = -1;
}
static void patrick_bras(int soldat) { bras_treillis = soldat; if (bras_la) bras_prendre(); }
static void patrick_soldat(int oui) {
	if (oui && !b_ps.nb_parties && mod_patrick.proche == &mod_patrick_v10) {
		const Modele *t[2] = {&b_ps, &b_psm};
		if (modele_charger_tenue(&b_ps, "data/patrick_soldat.mkm", &mod_patrick_v10, 0, 0) == 0) {
			if (modele_charger_tenue(&b_psm, "data/patrick_soldat_moyen.mkm", &mod_patrick_v10, t, 1) == 0) { b_ps.moyen = &b_psm; if (modele_charger_tenue(&b_psl, "data/patrick_soldat_loin.mkm", &mod_patrick_v10, t, 2) == 0) b_psm.loin = &b_psl; }
			mod_patrick.proche = &b_ps; }
	} else if (!oui && b_ps.nb_parties) { mod_patrick.proche = &mod_patrick_v10; if (b_psl.nb_parties) b_vider(&b_psl, &b_ps, &b_psm, 0); if (b_psm.nb_parties) b_vider(&b_psm, &b_ps, 0, 0); b_vider(&b_ps, 0, 0, 0); }
	he_habit(oui); patrick_bras(oui);
}
static Modele b_fardc_sil;
static void b_charger(void) {
	if (b_mod) return; b_mod = 1;
	const Modele *deja[2] = {&mod_fardc, &mod_b_fardc};
	if (!so_ok && fardc_ok && modele_charger_tenue(&mod_b_fardc, "data/fardc_pro.mkm", &mod_fardc, deja, 1) == 0) {
		b_pro = 1; if (modele_charger_tenue(&mod_b_fardc_loin, "data/fardc_pro_loin.mkm", &mod_fardc, deja, 2) == 0) mod_b_fardc.loin = &mod_b_fardc_loin;
		if (mod_b_fardc.loin && modele_charger_tenue(&b_fardc_sil, "data/fardc_pro_silhouette.mkm", &mod_fardc, deja, 2) == 0) { b_fardc_sil.arme = mod_b_fardc_loin.arme; mod_b_fardc_loin.loin = &b_fardc_sil; } }   /* 27/12 : silhouette au-delà de 30 m */
	/* 27/12 (dev : « voitures : télécharge des modèles 3D, modifie le rendu, chaque objet réel mais léger ») : outils/vehicules_telecharges.sh ; les premiers modèles restent dans data/ et servent de repli */
	b_tech_ok = pickup_ok && (b_engin_charger(&mod_b_tech, "hilux_fardc") || modele_charger(&mod_b_tech, "data/pickup_fardc.mkm") == 0); b_camion_ok = b_engin_charger(&mod_b_camion, "camion2_rdc") || modele_charger(&mod_b_camion, "data/camion_rdc.mkm") == 0;
	b_camion23_ok = b_engin_charger(&mod_b_camion23, "camion2_m23") || modele_charger(&mod_b_camion23, "data/camion_m23.mkm") == 0; b_helico_ok = b_engin_charger(&mod_b_helico, "helico2_fardc") || modele_charger(&mod_b_helico, "data/helico_fardc.mkm") == 0;
	b_tech23_ok = pickup_ok && b_engin_charger(&mod_b_tech23, "hilux_m23"); b_mi24_ok = b_engin_charger(&mod_b_mi24, "helico_mi24"); b_blinde_ok = b_engin_charger(&mod_b_blinde, "blinde_fardc");
	if (b_tech23_ok) b_clip_tech23 = modele_clip(&mod_b_tech23, "Rouler"); if (b_mi24_ok) b_clip_mi24 = modele_clip(&mod_b_mi24, "Voler"); if (b_blinde_ok) b_clip_blinde = modele_clip(&mod_b_blinde, "Rouler");
	patrick_soldat(1);
	if (b_tech_ok) b_clip_tech = modele_clip(&mod_b_tech, "Rouler"); if (b_camion_ok) b_clip_cam = modele_clip(&mod_b_camion, "Rouler"); if (b_camion23_ok) b_clip_cam23 = modele_clip(&mod_b_camion23, "Rouler"); if (b_helico_ok) b_clip_vol = modele_clip(&mod_b_helico, "Voler");
	perso_tex_oublier();
}
static void b_rendre(void) {
	if (!b_mod) return; b_mod = 0; perso_tex_oublier();
	if (b_fardc_sil.nb_parties) b_vider(&b_fardc_sil, &mod_fardc, &mod_b_fardc, 0);
	if (mod_b_fardc.loin) b_vider(&mod_b_fardc_loin, &mod_fardc, &mod_b_fardc, 0); if (b_pro) b_vider(&mod_b_fardc, &mod_fardc, 0, 0);
	if (b_tech_ok) b_engin_rendre(&mod_b_tech); if (b_camion_ok) b_engin_rendre(&mod_b_camion); if (b_camion23_ok) b_engin_rendre(&mod_b_camion23); if (b_helico_ok) b_engin_rendre(&mod_b_helico);
	if (b_tech23_ok) b_engin_rendre(&mod_b_tech23); if (b_mi24_ok) b_engin_rendre(&mod_b_mi24); if (b_blinde_ok) b_engin_rendre(&mod_b_blinde);
	patrick_soldat(0); b_tech23_ok = b_mi24_ok = b_blinde_ok = 0;
	b_pro = b_tech_ok = b_camion_ok = b_camion23_ok = b_helico_ok = 0;
}

/* ================================================================ état de la bataille */
static float b_front, b_combat, b_force;   /* ligne de front ; temps de combat ; rapport de forces affiché (0 = M23, 1 = FARDC) */
static int b_fuite;                        /* le M23 s'enfuit */
static float b_cd_m23, b_cd_all, b_cd_obus, b_cd_mort;
static float b_off[MAX_PERSOS][2];         /* place de chaque soldat FARDC par rapport au front */
static Perso *b_snip[4]; static float b_snip_t[4]; static Perso *b_serv[3];
static Engin *b_barrage, *b_char, *b_tech[2], *b_enn[4], *b_hel; static int b_nenn;
static float b_vol_t;
static float b_alea(float a, float b) { return a + (b - a) * alea(); }
static float b_route(float z) {   /* x de la route à la hauteur z (plan_kibati.py) */
	static const float R[11][2] = {{150, 1}, {118, 3}, {103, 3}, {86, 0}, {67, -3}, {33, 0}, {6, 4}, {-12, 9}, {-28, 10}, {-46, 6}, {-64, 4}};
	for (int i = 0; i < 10; i++) if (z >= R[i + 1][0]) { float u = (R[i][0] - z) / (R[i][0] - R[i + 1][0]); if (u < 0) u = 0; return R[i][1] + (R[i + 1][1] - R[i][1]) * u; }
	return 4;
}
static float b_couloir(int est, float z) {   /* x d'un blindé à la hauteur z : il passe entre les épaves, les cratères et les sacs */
	static const float C[2][6][2] = {{{70, -21}, {54, -20.5f}, {36, -16}, {22, -14.5f}, {4, -14.5f}, {-10, -8}}, {{70, 23}, {54, 21}, {36, 20.5f}, {20, 24.5f}, {6, 21}, {-10, 18}}}; const float (*c)[2] = C[est];
	if (z >= c[0][0]) return c[0][1]; for (int i = 0; i < 5; i++) if (z >= c[i + 1][0]) return c[i][1] + (c[i + 1][1] - c[i][1]) * (c[i][0] - z) / (c[i][0] - c[i + 1][0]); return c[5][1];
}
static float b_borner(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static int b_visible(float x, float z) {   /* un soldat qui apparaît là se verrait */
	float ux = ov[0] - oe[0], uz = ov[2] - oe[2], l = sqrtf(ux * ux + uz * uz) + 1e-4f, qx = x - oe[0], qz = z - oe[2], av = (qx * ux + qz * uz) / l, lat = fabsf(qx * uz - qz * ux) / l;
	if (!(av > 0 && lat < av * 1.05f + 2 && av < 63)) return 0;
	float y = monde_sol(x, z) + 1.6f; if (av > 22) for (int i = 2; i < 10; i++) { float u = i * 0.1f; if (monde_sol(oe[0] + qx * u, oe[2] + qz * u) + 0.55f > oe[1] + (y - oe[1]) * u) return 0; }   /* un pli du terrain le cache : il en sortira en courant */
	return monde_vue_libre(oe[0], oe[1], oe[2], x, y - 0.2f, z);
}

/* ================================================================ les figurants : la bataille autour, des deux côtés */
enum { FG_COURT, FG_TIRE, FG_MORT };
typedef struct { Perso p; int actif, eq, etat, rafale; float t, cd, bx, bz; } Fig;   /* eq : 0 M23, 1 FARDC */
static Fig b_figs[FIG_MAX];
static void b_fig_but(Fig *f) {
	float z = f->eq ? b_front + b_alea(1, 18) : b_front - b_alea(8, 27); if (b_fuite && !f->eq) { f->bx = b_borner(f->p.x * 0.7f + b_alea(-16, 16), -46, 46); f->bz = B_NORD - 4; return; }
	f->bx = f->p.x + b_alea(-12, 12); f->bz = f->p.z + (z - f->p.z) * (fabsf(z - f->p.z) > 30 ? 0.6f : 1);
	f->bx = b_borner(f->bx, -B_LARGE, B_LARGE); f->bz = b_borner(f->bz, B_NORD, B_SUD); if (!sol_libre(f->bx, f->bz, 0.5f)) { f->bx += 3; f->bz += f->eq ? 2 : -2; }
}
static void b_fig_naitre(Fig *f, int debut) {
	for (int e = 0; e < 10; e++) {
		float x = (alea() < 0.7f ? patrick->x * 0.8f + b_alea(-48, 48) : b_alea(-58, 58)), z;
		if (b_fuite && !f->eq) { x = (alea() < 0.5f ? -1 : 1) * b_alea(14, 56); z = k12_helico ? b_alea(-16, 46) : patrick->z - b_alea(8, 44); }
		else z = f->eq ? b_front + (debut ? b_alea(2, 26) : b_alea(34, 52)) : b_front - (debut ? b_alea(10, 40) : b_alea(46, 66));
		x = b_borner(x, -B_LARGE, B_LARGE); if (z > B_SUD) z = B_SUD; if (z < B_NORD + 2) z = B_NORD + 2 + alea() * 5;
		float dx = x - patrick->x, dz = z - patrick->z; if (dx * dx + dz * dz < 17 * 17 || !sol_libre(x, z, 0.5f) || (!debut && !k12_helico && b_visible(x, z))) continue;
		int eq = f->eq; memset(f, 0, sizeof *f); f->eq = eq; f->actif = 1; Perso *p = &f->p; p->type = eq ? T_FARDC : T_M23; p->x = x; p->z = z; p->y = monde_sol(x, z); p->a = eq ? PI : 0; p->t = alea() * 3; p->pv = 100; p->taille = 0.97f + alea() * 0.06f;
		if (eq) { if (so_ok) p->k_tenue = so_allure_fardc(); p->m = fardc_modele(p); } else { tenue_tirer(p); p->m = m23_modele(p, 0); }
		p->clip = p->clip_ant = eq ? cs_fardc.course : cs_m23.course; b_fig_but(f); f->t = 6; f->cd = alea() * 2; if (debut) { f->etat = FG_TIRE; f->t = b_alea(1, 6); }
		return;
	}
}
static void b_fig_tomber(Fig *f) {
	if (!f->actif || f->etat == FG_MORT) return;
	f->etat = FG_MORT; f->t = b_alea(8, 14); f->p.etat = E_MORT; f->p.sang_t = 0; if (!so_ok) f->p.acc = 0; jouer(&f->p, f->eq ? cs_fardc.mort : cs_m23.mort); impact(f->p.x, f->p.y + 1.1f, f->p.z, 1);
}
static void b_fig_maj(Fig *f, float dt) {
	Perso *p = &f->p; ClipsSoldat *c = f->eq ? &cs_fardc : &cs_m23; p->t += dt; if (p->melange > 0) { p->melange -= dt * 4; p->t_ant += dt; } f->t -= dt;
	if (f->etat == FG_MORT) { p->sang_t += dt; if (f->t <= 0) f->actif = 0; return; }
	if (f->etat == FG_COURT) {
		float dx = f->bx - p->x, dz = f->bz - p->z, d = sqrtf(dx * dx + dz * dz), v = b_fuite && !f->eq ? 5.0f : 4.1f; if (p->acc > 0) p->acc -= 4 * dt;
		tourner_vers(p, angle_vers(dx, dz), 5, dt); p->x += sinf(p->a) * v * dt; p->z += cosf(p->a) * v * dt; monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z); jouer(p, c->course);
		if (b_fuite && !f->eq) { if (p->z < B_NORD + 1 || f->t < -34) f->actif = 0; }
		else if (d < 1.2f || f->t <= -3) { f->etat = FG_TIRE; f->t = b_alea(4, 10); f->cd = b_alea(0.2f, 1.2f); }
		return;
	}
	if (b_fuite && !f->eq) { f->etat = FG_COURT; b_fig_but(f); f->t = 6; return; }
	if (p->acc < 0.85f) p->acc += 3 * dt; jouer(p, c->tir); tourner_vers(p, f->eq ? PI : 0, 3, dt);
	if ((f->cd -= dt) <= 0) {   /* une rafale vers l'autre camp */
		if (f->rafale <= 0) f->rafale = 3 + rand() % 4; f->rafale--; f->cd = f->rafale > 0 ? 0.12f : b_alea(0.5f, 1.7f);
		float s = f->eq ? -1 : 1, bx = p->x + sinf(p->a) * 0.75f, by = p->y + 1.0f, bz = p->z + cosf(p->a) * 0.75f, ex = p->x + b_alea(-14, 14), ez = p->z + s * b_alea(34, 60); if (so_ok) bouche(p, &bx, &by, &bz);
		ajouter_trace(bx, by, bz, ex, monde_sol(ex, ez) + b_alea(0, 2), ez, f->eq ? 0x7060c0a0 : 0x7040a0ff); if (f->rafale == 0 && alea() < 0.35f) k12_trace_son(p->x, p->z, 0);
	}
	if (f->t <= 0) { if (alea() < 0.45f) b_fig_tomber(f); else { f->etat = FG_COURT; f->t = 6; b_fig_but(f); } }   /* touché, ou bond en avant */
}
static void b_figs_maj(float dt) {
	static int im; im++;
	for (int i = 0; i < FIG_MAX; i++) { Fig *f = &b_figs[i]; f->eq = i % 5 < 2 ? 1 : 0; if (k12_helico) f->eq = i % 6 == 0; if (!f->actif) { if (((im + i) & 15) == 0) b_fig_naitre(f, 0); continue; } b_fig_maj(f, dt); }
}
static int b_fig_visibles(Perso **l, float ex, float ez, float dx, float dz) {   /* les plus proches, dans le champ ; 16 à 26 selon la fluidité */
	static float d2[FIG_MAX]; int n = 0, max = foule_vue * 2; if (max < 16) max = 16; if (max > FIG_MAX) max = FIG_MAX;
	for (int i = 0; i < FIG_MAX; i++) {
		Fig *f = &b_figs[i]; if (!f->actif) continue; float qx = f->p.x - ex, qz = f->p.z - ez, d = qx * qx + qz * qz, av = qx * dx + qz * dz;
		if (d > vue_m * vue_m || av < -1.5f || fabsf(qx * dz - qz * dx) > av * (monde_tan_h * 1.08f + 0.05f) + 2.5f || (cine_actif && d < 36)) continue;
		int k; if (n < max) k = n++; else if (n && d < d2[n - 1]) k = n - 1; else continue;
		while (k > 0 && d2[k - 1] > d) { d2[k] = d2[k - 1]; l[k] = l[k - 1]; k--; } d2[k] = d; l[k] = &f->p;
	}
	return n;
}
static int b_fig_balle(float ax, float az, float *bx, float *by, float *bz) {   /* balle de Patrick */
	float sx = *bx - ax, sz = *bz - az, L = sqrtf(sx * sx + sz * sz) + 1e-3f; Fig *t = 0; float tu = 1e9f;
	for (int i = 0; i < FIG_MAX; i++) { Fig *f = &b_figs[i]; if (!f->actif || f->eq || f->etat == FG_MORT) continue; float qx = f->p.x - ax, qz = f->p.z - az, u = (qx * sx + qz * sz) / L; if (u < 0.6f || u > L + 0.5f || u > tu || fabsf(qx * sz - qz * sx) / L > 0.45f + u * 0.007f) continue; tu = u; t = f; }
	if (!t || alea() > 0.7f || !monde_vue_libre(ax, patrick->y + 1.3f, az, t->p.x, t->p.y + 1.2f, t->p.z)) return 0;
	*bx = t->p.x; *bz = t->p.z; *by = t->p.y + 1.1f; b_fig_tomber(t); b_tues++; marque_touche = 0.15f; return 1;
}
static void b_fig_souffle(float x, float z, int de_patrick) { for (int i = 0; i < FIG_MAX; i++) { Fig *f = &b_figs[i]; if (!f->actif || f->etat == FG_MORT) continue; float dx = f->p.x - x, dz = f->p.z - z; if (dx * dx + dz * dz < 6 * 6 && (!de_patrick || !f->eq)) { b_fig_tomber(f); if (de_patrick) b_tues++; } } }

/* ================================================================ les renforts sans fin autour de Patrick */
static int b_role_fixe(const Perso *q) { for (int i = 0; i < 4; i++) if (b_snip[i] == q) return 1; for (int i = 0; i < 3; i++) if (b_serv[i] == q) return 1; return 0; }
static void b_fuir(Perso *q) { if (q->k_mach) au_fusil(q); q->acc = 0; q->touche = 0; scr_aller(q, b_borner(q->x * 0.8f + b_alea(-14, 14), -46, 46), B_NORD - 4, b_alea(4.3f, 5.2f)); }
static void b_m23_maj(float dt) {
	int n = 0; for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || q->k_mont || b_role_fixe(q)) continue; n++;
		if (q->etat == E_SCRIPT ? q->z < B_NORD + 1 : dist_p(q) > 98) { k12_retirer(q); continue; }
		if (b_fuite && q->etat == E_ALERTE && q->k_nom == 0 && (q->k_soin += dt) > 3.5f) { q->k_soin = 0; if (alea() < 0.8f) b_fuir(q); }   /* il s'est retourné pour tirer, puis il repart */
	}
	if ((b_cd_m23 -= dt) > 0 || n >= B_M23[difficulte]) return;
	b_cd_m23 = 0.4f + alea() * 0.7f;
	for (int e = 0; e < 8; e++) {
		float x = patrick->x + b_alea(-46, 46), z = (patrick->z < b_front ? patrick->z : b_front) - b_alea(24, 46);
		if (e >= 4) z = patrick->z - b_alea(64, 74);   /* tout est en vue : il arrive de plus loin, dans la brume */
		if (b_fuite) { x = patrick->x + (alea() < 0.5f ? -1 : 1) * b_alea(14, 44); z = patrick->z - b_alea(20, 48); }
		if (z < B_NORD + 2) z = B_NORD + 2 + alea() * 5; if (fabsf(x) > B_LARGE || !sol_libre(x, z, 0.6f) || b_visible(x, z)) continue;
		Perso *q = k12_m23(x, z, 0, 1); if (!q) return;
		if (b_fuite && alea() < 0.72f) { b_fuir(q); return; }
		q->k_loin = b_alea(9, 23); if (alea() < 0.36f) { a_la_machette(q); q->pv = DIF->pv * 7 / 10; }
		return;
	}
}
static Perso *b_soldat(float x, float z, float ox, float oz) {   /* un soldat FARDC anonyme et sa place */
	Perso *q = k12_fardc(x, z, PI, 0, 0); if (!q) return 0; q->etat = E_ALERTE; b_off[q - persos][0] = ox; b_off[q - persos][1] = oz; q->bx = PI; return q;
}
static void b_allies_maj(float dt) {
	int n = 0, corps = 0; Perso *vieux = 0;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (q->type != T_FARDC || q->x > 4000 || q->k_mont) continue;
		if (!cine_actif && !k12_rail && q->etat != E_MORT) { float dx = q->x - patrick->x, dz = q->z - patrick->z, d = sqrtf(dx * dx + dz * dz); if (d < 1.7f && d > 0.01f) { float k = (1.7f - d) * (dt * 6 > 1 ? 1 : dt * 6) / d; q->x += dx * k; q->z += dz * k; monde_pousser(&q->x, &q->z, 0.35f); } }   /* personne ne bouche la vue de Patrick */
		if (q->k_nom) continue;
		if (q->etat == E_MORT) { corps++; if (dist_p(q) > 9 && (!vieux || q->sang_t > vieux->sang_t)) vieux = q; continue; }
		n++; if (q->etat != E_ALERTE) continue; q->ox = b_off[i][0]; q->oz = b_front + b_off[i][1]; q->bx = PI; if (dist_p(q) > 95) k12_retirer(q);
	}
	if (corps > 5 && vieux) k12_retirer(vieux);
	if ((b_cd_all -= dt) > 0 || n >= (k12_helico ? 3 : 10)) return; b_cd_all = 0.9f + alea() * 1.2f;
	for (int e = 0; e < 8; e++) { float x = patrick->x + b_alea(-36, 36), z = b_front + b_alea(30, 46); if (z < patrick->z + 12) z = patrick->z + b_alea(12, 24); if (z > B_SUD || fabsf(x) > B_LARGE || !sol_libre(x, z, 0.6f) || b_visible(x, z)) continue; b_soldat(x, z, x + b_alea(-10, 10), b_alea(-2, 16)); return; }
}

/* ================================================================ les engins de la bataille */
static Fig *b_fig_proche(float x, float z, float dmax, int eq) { Fig *b = 0; float bd = dmax * dmax; for (int i = 0; i < FIG_MAX; i++) { Fig *f = &b_figs[i]; if (!f->actif || f->eq != eq || f->etat == FG_MORT) continue; float dx = f->p.x - x, dz = f->p.z - z, d = dx * dx + dz * dz; if (d < bd) { bd = d; b = f; } } return b; }
static void b_tech_tirer(Engin *e, float dt) {   /* la mitrailleuse de nos voitures */
	Perso *g = e->tireur ? &persos[e->tireur - 1] : 0; if (!g || g->etat == E_MORT || cine_actif) return;
	e->pt -= dt; static Perso *cib[MAX_ENGINS]; static float cx[MAX_ENGINS], cz[MAX_ENGINS]; int k = engin_num(e);
	if (e->pt <= 0) { e->pt = 1.1f; cib[k] = m23_proche(e->x, e->z, 74, 1, e->y + 2.2f); if (cib[k]) { cx[k] = cib[k]->x; cz[k] = cib[k]->z; } else { Fig *f = b_fig_proche(e->x, e->z, 95, 0); if (f) { cx[k] = f->p.x; cz[k] = f->p.z; } else { cx[k] = e->x + b_alea(-20, 20); cz[k] = e->z - 60; } } }
	if (cib[k] && cib[k]->etat != E_MORT && cib[k]->x < 4000) { cx[k] = cib[k]->x; cz[k] = cib[k]->z; } else cib[k] = 0;
	float d = tourelle_vers(e, cx[k], cz[k], 1.8f, dt); g->k_mx = -sinf(e->tr) * 0.62f; g->k_mz = -0.85f - cosf(e->tr) * 0.62f; g->k_ma = e->tr; if (!so_ok) g->k_sfin = cs_fardc.tir; servir_mitr(g, e);
	if (d > 0.14f || (e->tir_cd -= dt) > 0) return;
	if (e->rafale <= 0) e->rafale = 7 + rand() % 6; e->rafale--; e->tir_cd = e->rafale > 0 ? 0.105f : b_alea(0.8f, 1.8f);
	float ga = e->a + e->tr, px, pz; engin_local(e, 0, -0.85f, &px, &pz); float bx = px + sinf(ga) * 1.35f, bz = pz + cosf(ga) * 1.35f, by = e->y + PICKUP_Y + 1.15f, ex = cx[k] + b_alea(-2, 2), ez = cz[k] + b_alea(-2, 2), ey = monde_sol(ex, ez) + b_alea(0, 1.6f);
	if (cib[k] && alea() < 0.22f) { blesser(cib[k], 45, e->x, e->z); ex = cib[k]->x; ez = cib[k]->z; ey = cib[k]->y + 1.2f; impact(ex, ey, ez, 1); } else if (!cib[k] && alea() < 0.08f) { Fig *f = b_fig_proche(ex, ez, 4, 0); if (f) b_fig_tomber(f); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0x8060d0a0); k12_trace_son(e->x, e->z, 1);
}
static void b_rouler(Engin *e, float x, float z, float vmax, float dt) {   /* avance vers un point, ralentit en arrivant */
	float dx = x - e->x, dz = z - e->z, d = sqrtf(dx * dx + dz * dz), v = d < 1 ? 0 : d < 8 ? vmax * d / 8 : vmax; e->v += (v - e->v) * (dt * 1.5f > 1 ? 1 : dt * 1.5f);
	{ float px = patrick->x - e->x, pz = patrick->z - e->z, av = px * sinf(e->a) + pz * cosf(e->a), la = fabsf(px * cosf(e->a) - pz * sinf(e->a)); if (!k12_rail && av > 0 && av < 8 && la < 2.1f) { e->v = 0; return; } }   /* Patrick est devant : on s'arrête */
	if (d > 1.5f) e->a += ecart_angle(e->a, angle_vers(dx, dz)) * (dt * 1.2f > 1 ? 1 : dt * 1.2f);
	e->x += sinf(e->a) * e->v * dt; e->z += cosf(e->a) * e->v * dt; e->roue += e->v * dt / 2.6f; e->y = monde_sol(e->x, e->z) + (e->v > 0.5f ? sinf(e->t * 12) * 0.02f : 0);
}
static void b_brule(Engin *e, float r, float h) { e->detruit = 1; e->v = 0; ennemi_explose = 1; exploser(e->x, e->y + 0.8f, e->z); ennemi_explose = 0; obus_tomber(e->x, e->z); feu_ajouter(e->x, e->y + 1.0f, e->z, r, h); }
static void b_solide(const Engin *e, float L, float l) {   /* un véhicule est solide */
	float px = patrick->x - e->x, pz = patrick->z - e->z, s = sinf(e->a), c = cosf(e->a), av = px * s + pz * c, la = px * c - pz * s;
	if (fabsf(av) < L && fabsf(la) < l) { float ea = L - fabsf(av), el = l - fabsf(la); if (el < ea) la += la > 0 ? el : -el; else av += av > 0 ? ea : -ea; patrick->x = e->x + av * s + la * c; patrick->z = e->z + av * c - la * s; }
}
static void b_blinde_tirer(Engin *e, float dt) {   /* la mitrailleuse du blindé à roues : de courtes rafales vers les lignes du M23 */
	if ((e->tir_cd -= dt) > 0) return; static float tx, tz; if (e->rafale <= 0) { e->rafale = 5 + rand() % 5; Fig *f = b_fig_proche(e->x, e->z, 90, 0); tx = f ? f->p.x : e->x + b_alea(-20, 20); tz = f ? f->p.z : e->z - 60; if (f && alea() < 0.3f) b_fig_tomber(f); }
	e->rafale--; e->tir_cd = e->rafale > 0 ? 0.12f : b_alea(1.4f, 3.0f); float bx, bz; engin_local(e, 0, 1.2f, &bx, &bz); float ex = tx + b_alea(-1.6f, 1.6f), ez = tz + b_alea(-1.6f, 1.6f); ajouter_trace(bx, e->y + 2.1f, bz, ex, monde_sol(ex, ez) + b_alea(0, 1.4f), ez, 0x8060d0a0); if (e->rafale & 1) k12_trace_son(e->x, e->z, 1);
}
static int b_engin_maj(Engin *e, float dt) {   /* 1 : mouvement réglé ici, pas par maj_engins */
	if (e->type == EN_HELICO) { e->roue += dt; return 1; }
	if (e == b_eblinde) { float z = b_front + 13; if (k12_etape < 3 && z < 47) z = 47; b_rouler(e, b_couloir(0, z), z, 4, dt); if (!cine_actif) b_blinde_tirer(e, dt); if (!k12_rail && !cine_actif) b_solide(e, 3.0f, 1.6f); return 1; }
	if (e->type == EN_CAMION && e->role == 2) {   /* camion du M23 : le barrage, ou en fuite */
		if (e->detruit) {   /* la carcasse du barrage est soufflée hors de la route : nos voitures passent */
			if (e == b_barrage && e->ph < 2) { e->pt += dt / 0.7f; float u = e->pt > 1 ? 1 : e->pt, k = 1 - (1 - u) * (1 - u); e->x = 1 - 9 * k; e->z = 25 - 5 * k; e->a = 1.42f - 1.0f * k; e->y = monde_sol(e->x, e->z) + 4 * u * (1 - u) * 1.3f; e->roul = 0.10f * k; if (u >= 1) { e->ph = 2; monde_boite_ajouter(e->x, e->z, 1.3f, 3.6f, e->a, 2.4f); feu_ajouter(e->x, e->y + 1, e->z, 1.8f, 3.2f); } }
			return 1;
		}
		if (e->pv <= 0) { if (e == b_barrage) { monde_boite_retirer(); e->pt = 0; e->ph = 1; e->detruit = 1; ennemi_explose = 1; exploser(e->x, e->y + 0.8f, e->z); ennemi_explose = 0; obus_tomber(e->x, e->z); } else b_brule(e, 1.8f, 3.4f); return 1; }
		if (e->chemin >= 0) { e->s += e->v * dt; e->roue += e->v * dt / 3.45f; float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a); e->x = x; e->z = z; e->a += ecart_angle(e->a, a) * (dt * 3 > 1 ? 1 : dt * 3); if (e->s >= chemin_long(e->chemin)) { e->chemin = -1; e->v = 0; } }
		e->y = monde_sol(e->x, e->z); return 1;
	}
	if (e->role != 1) return 0;
	if (e->chemin >= 0) { e->s += e->v * dt; if (e->s >= chemin_long(e->chemin) - (e->type == EN_CAMION ? e->choc : 0)) { e->chemin = -1; e->v = 0; } else { float x, z, a; chemin_pos(e->chemin, e->s, &x, &z, &a); e->x = x + cosf(a) * e->lat; e->z = z - sinf(a) * e->lat; e->a += ecart_angle(e->a, a) * (dt * 3 > 1 ? 1 : dt * 3); e->roue += e->v * dt / 2.8f; } e->y = monde_sol(e->x, e->z); }
	else if (e->type == EN_PICKUP) { float av = e == b_tech[0] ? 6 : 17, z = b_front + av; if (k12_etape < 3 && z < 39 + av * 0.5f) z = 39 + av * 0.5f; if (z < e->z - 1.5f) b_rouler(e, b_route(z) + (e == b_tech[0] ? 2.4f : -2.2f), z, 5, dt); else e->v = 0; }   /* elle n'avance que vers le nord */
	else if (e->type == EN_CHAR) { float z = b_front + 20; if (z > 71) z = 71; b_rouler(e, b_couloir(1, z), z, 3.2f, dt); }
	if (!k12_rail && !cine_actif) b_solide(e, e->type == EN_CHAR ? 3.9f : e->type == EN_CAMION ? 3.9f : 2.9f, e->type == EN_CHAR ? 2.2f : 1.55f);
	if (e->type == EN_PICKUP) b_tech_tirer(e, dt);
	if (e->type == EN_CHAR && !cine_actif) {   /* un obus toutes les neuf secondes, loin de Patrick et des nôtres */
		if (e->tir_cd < 2 && e->coups == 0) { e->coups = 1; e->cote = e->x + b_alea(-45, 45); e->choc = b_front - b_alea(34, 62); }
		if (e->coups) tourelle_vers(e, e->cote, e->choc, 0.7f, dt);
		if ((e->tir_cd -= dt) <= 0) { float dx = e->cote - patrick->x, dz = e->choc - patrick->z; if (dx * dx + dz * dz > 20 * 20) { obus(e, e->cote, e->choc); b_fig_souffle(e->cote, e->choc, 0); son_jouer(SON_BOUM, dist_p(patrick) < 1 ? 0.6f : 0.4f, 0); } e->coups = 0; e->tir_cd = b_alea(7, 11); }
	}
	return 1;
}
static Engin *b_pickup_ennemi(int c, int n, const float (*p)[2], float s, float v) { chemin_def(c, n, p); Engin *e = p2_pickup(c, s, v); if (e) { e->role = 0; e->pv = 460; if (b_nenn < 4) b_enn[b_nenn++] = e; } return e; }
static Engin *b_voiture(float x, float z, int nom) {   /* une des nôtres, drapeau de la RDC, et son mitrailleur */
	Engin *e = k12_engin(EN_PICKUP, x, z, PI); if (!e) return 0; e->role = 1; e->tir_cd = 2 + alea(); Perso *g = k12_fardc(x, z, PI, nom, 1); if (g) { monter(g, e, 0, -1.45f); e->tireur = (int)(g - persos) + 1; servir_mitr(g, e); } return e;
}

/* ================================================================ snipers, mortier, obus */
static void b_snipers_creer(void) {
	static const float P[4][2] = {{57, -11.8f}, {52, -12.8f}, {24, -23.3f}, {28.5f, -23.9f}};
	for (int i = 0; i < 4; i++) { Perso *q = k12_m23(P[i][0], P[i][1], 0, 0); b_snip[i] = q; if (!q) continue; q->pv = 60; scr_tenir(q, cs_m23.tir); scr_regarder(q, patrick->x, patrick->z); b_snip_t[i] = 5 + i * 2.2f; }
}
static int b_vivant(const Perso *q) { return q && q->type == T_M23 && q->etat != E_MORT && q->x < 4000; }
static int b_snipers_reste(void) { int n = 0; for (int i = 0; i < 4; i++) if (b_vivant(b_snip[i])) n++; return n; }
static void b_snipers_maj(float dt) {
	for (int i = 0; i < 4; i++) {
		Perso *q = b_snip[i]; if (!b_vivant(q)) { b_snip[i] = 0; continue; }
		if (q->etat != E_SCRIPT) scr_tenir(q, cs_m23.tir); scr_regarder(q, patrick->x, patrick->z); b_snip_t[i] -= dt; if (b_snip_t[i] > 0) continue;
		b_snip_t[i] = b_alea(6, 9.5f) * DIF->attente; float bx, by, bz, ex, ey, ez; bouche(q, &bx, &by, &bz); float ch = (patrick->vit > 4 ? 0.22f : patrick->vit > 0.5f ? 0.42f : 0.62f) * (couvert || accroupi ? 0.4f : 1) * DIF->precision;
		if (monde_vue_libre(bx, by, bz, patrick->x, patrick->y + cible_y, patrick->z) && alea() < ch) { blesser(patrick, 26, q->x, q->z); dernier_coup = 0; flash_rouge = 0.45f; ex = patrick->x; ey = patrick->y + 1.2f; ez = patrick->z; son_jouer(SON_TOUCHE, 0.9f, 0); }
		else { ex = patrick->x + b_alea(-1.6f, 1.6f); ez = patrick->z + b_alea(-1.6f, 1.6f); ey = monde_sol(ex, ez) + 0.05f; impact(ex, ey, ez, 0); son_jouer(SON_IMPACT, 0.6f, 0); }
		ajouter_trace(bx, by, bz, ex, ey, ez, 0xa060a0ff); son_jouer(SON_TIR_SNIPER, 0.45f, 0);
	}
}
static void b_mortier_creer(void) { static const float P[3][2] = {{1.5f, 0.6f}, {-1.4f, 0.9f}, {0.3f, -1.7f}}; for (int i = 0; i < 3; i++) { Perso *q = k12_m23(B_MORT_X + P[i][0], B_MORT_Z + P[i][1], 0, 0); b_serv[i] = q; if (q) { q->pv = 70; scr_tenir(q, i ? cs_m23.arme : cs_m23.tir); scr_regarder(q, B_MORT_X + 20, B_MORT_Z + 30); } } b_cd_mort = 3; }
static int b_servants(void) { int n = 0; for (int i = 0; i < 3; i++) if (b_vivant(b_serv[i])) n++; return n; }
static struct { float t, x, z; } b_tombe[3];   /* obus de mortier en l'air */
static void b_mortier_maj(float dt) {
	for (int i = 0; i < 3; i++) if (!b_vivant(b_serv[i])) b_serv[i] = 0; else if (b_serv[i]->etat != E_SCRIPT) scr_tenir(b_serv[i], cs_m23.tir);      /* un mort est oublié tout de suite : son corps peut resservir à un nouveau combattant */
	for (int i = 0; i < 3; i++) if (b_tombe[i].t > 0 && (b_tombe[i].t -= dt) <= 0) { float x = b_tombe[i].x, z = b_tombe[i].z, y = monde_sol(x, z); ajouter_trace(x - 6, y + 42, z - 5, x, y, z, 0xc0a0d0ff); ennemi_explose = 1; exploser(x, y + 0.2f, z); ennemi_explose = 0; obus_tomber(x, z); }
	if (!b_servants() || (b_cd_mort -= dt) > 0) return; b_cd_mort = b_alea(4.2f, 6.5f) * DIF->attente;
	for (int i = 0; i < 3; i++) if (b_tombe[i].t <= 0) { float a = alea() * 6.28f, r = b_alea(5.5f, 12); b_tombe[i].t = 1.7f; b_tombe[i].x = patrick->x + sinf(patrick->a) * patrick->vit + sinf(a) * r; b_tombe[i].z = patrick->z + cosf(patrick->a) * patrick->vit + cosf(a) * r; son_jouer(SON_BOUM, 0.18f, -0.5f); impact(B_MORT_X, monde_sol(B_MORT_X, B_MORT_Z) + 1.6f, B_MORT_Z, 0); break; }
}
static void b_obus_maj(float dt) {   /* le fracas : des obus tombent partout, à distance */
	if ((b_cd_obus -= dt) > 0) return; b_cd_obus = b_alea(1.5f, 3.6f);
	float a = patrick->a + b_alea(-1.0f, 1.0f), d = b_alea(30, 85), x = patrick->x + sinf(a) * d, z = patrick->z + cosf(a) * d; if (fabsf(x) > 66 || z < -40 || z > B_SUD) return;
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->etat == E_MORT || q->type == T_M23 || q->x > 4000) continue; float dx = q->x - x, dz = q->z - z; if (dx * dx + dz * dz < 100) return; }
	obus_tomber(x, z); b_fig_souffle(x, z, 0);
}
static void b_perdues(float dt) {   /* balles perdues : le ciel au-dessus de la ligne n'est jamais vide */
	static float cd; if (b_fuite || (cd -= dt) > 0) return; cd = b_alea(0.04f, 0.16f); static int salve; static float sx, sz, tx, tz; static int s;
	if (salve-- <= 0) { salve = 3 + rand() % 5; s = alea() < 0.6f; float x = patrick->x + b_alea(-45, 45); sx = x; tx = x + b_alea(-22, 22); sz = s ? b_front - b_alea(30, 55) : b_front + b_alea(6, 26); tz = s ? b_front + b_alea(10, 40) : b_front - b_alea(30, 60); }
	float qx = tx - patrick->x, qz = tz - patrick->z; if (qx * qx + qz * qz < 9) { salve = 0; return; } float ex = tx + b_alea(-1.5f, 1.5f), ez = tz + b_alea(-1.5f, 1.5f), h = alea() < 0.5f ? 0.1f : b_alea(1, 5); ajouter_trace(sx, monde_sol(sx, sz) + 1.4f, sz, ex, monde_sol(ex, ez) + h, ez, s ? 0x804090ff : 0x8060c890);
	if (h < 0.2f && qx * qx + qz * qz < 30 * 30) impact(ex, monde_sol(ex, ez) + 0.05f, ez, 0); if (salve == 0) k12_trace_son(sx, sz, s);
}
static void b_monde(float dt) {   /* tout ce qui vit autour de Patrick, à chaque image, cinématiques comprises */
	float but = B_FRONT[k12_etape > 7 ? 7 : k12_etape], m = 1.6f * dt; b_front += but - b_front > m ? m : but - b_front < -m ? -m : but - b_front;
	b_figs_maj(dt); b_perdues(dt); b_allies_maj(dt); if (!cine_actif) b_m23_maj(dt); b_obus_maj(dt);
	float f = b_fuite ? 0.93f : 0.40f + 0.022f * k12_etape + 0.035f * sinf(k12_t * 0.31f) + 0.02f * sinf(k12_t * 0.83f); b_force += (f - b_force) * dt * 0.6f;
}

/* ================================================================ l'hélicoptère */
static void b_helico_place(float t) {   /* t : temps depuis le décollage ; grand ovale au-dessus de la fuite, porte de Patrick vers le centre */
	Engin *e = b_hel; if (!e) return; float sol = monde_sol(B_LZ_X, B_LZ_Z), k = lisse(t / 7), tour = t < 3 ? 0 : t < 9 ? (t - 3) * (t - 3) / 12 : t - 6, th = -1.5708f - tour * 0.235f, l = sqrtf(44 * 44 * sinf(th) * sinf(th) + 36 * 36 * cosf(th) * cosf(th));
	e->x = 44 * cosf(th); e->z = B_LZ_Z + 36 + 36 * sinf(th); e->a = -1.5708f + ecart_angle(-1.5708f, atan2f(44 * sinf(th) / l, -36 * cosf(th) / l)); e->y = sol + 16.5f * k + sinf(t * 0.7f) * 0.5f * k; e->roul = (-0.13f + sinf(t * 0.9f) * 0.02f) * k; e->v = t < 3 ? 0 : 11;
}
/* 27/12 : le Mi-24 des FARDC ouvre la route : même ovale, plus large, plus haut et en avance ; des roquettes par paires sur les fuyards, loin de l'appareil de Patrick */
static void b_mi24_place(float t) {
	Engin *e = b_emi24; if (!e) return; if (t < 5) { e->y = -200; return; }
	float th = -1.5708f - (t - 6) * 0.235f - 0.95f + 0.12f * sinf(t * 0.23f), l = sqrtf(66 * 66 * sinf(th) * sinf(th) + 50 * 50 * cosf(th) * cosf(th)); e->x = 66 * cosf(th); e->z = B_LZ_Z + 36 + 50 * sinf(th);
	e->a = atan2f(66 * sinf(th) / l, -50 * cosf(th) / l); e->y = monde_sol(B_LZ_X, B_LZ_Z) + 21 + sinf(t * 0.5f) * 1.2f + (t < 12 ? (12 - t) * 3 : 0); e->roul = -0.16f + sinf(t * 0.8f) * 0.03f; e->v = 14;
}
static void b_mi24_tirer(float dt) {
	static float cd; static int reste; Engin *e = b_emi24; if (!e || e->y < -100 || (cd -= dt) > 0) return; if (reste <= 0) reste = 4; reste--; cd = reste ? 0.28f : b_alea(5.5f, 8.5f);
	static float tx, tz; if (reste == 3) { Fig *f = b_fig_proche(e->x * 0.4f, -14, 60, 0); tx = f ? f->p.x : b_alea(-40, 40); tz = f ? f->p.z : -22; } float x = tx + b_alea(-5, 5), z = tz + b_alea(-5, 5), dx = x - patrick->x, dz = z - patrick->z; if (dx * dx + dz * dz < 24 * 24) return;
	float bx, bz; engin_local(e, reste & 1 ? 2.2f : -2.2f, 1.0f, &bx, &bz); ajouter_trace(bx, e->y + 1.3f, bz, x, monde_sol(x, z), z, 0xa070b0f0); for (int i = 0; i < 3; i++) feu_nuage(bx, e->y + 1.3f, bz, 0, 0, 0, 0.35f, 1.2f, 0x909498); obus_tomber(x, z); b_fig_souffle(x, z, 0);
}
static void b_rail(void) {   /* Patrick, assis à la porte */
	Engin *e = b_hel; if (!e) return; float x, z; engin_local(e, 1.26f, 0.2f, &x, &z); patrick->x = patrick->ox = x; patrick->z = patrick->oz = z; patrick->y = e->y + 0.80f - 0.56f; patrick->vit = 0; accroupi = 0;
	static float ap; static int av; if (av) patrick->a += ecart_angle(ap, e->a); ap = e->a; av = k12_helico; float n = e->a + 1.5708f, d = ecart_angle(n, patrick->a); if (fabsf(d) > 0.85f) patrick->a = n + (d > 0 ? 0.85f : -0.85f); if (tangage > 0.35f) tangage = 0.35f;
}
static int b_tir_helico(float bx, float by, float bz) {   /* la balle va où l'on regarde, jusqu'au sol ; gros calibre : tout ce qui est à deux mètres est touché */
	float a = patrick->a + b_alea(-0.007f, 0.007f), t = tangage + b_alea(-0.007f, 0.007f), c = cosf(t), fx = sinf(a) * c, fy = sinf(t), fz = cosf(a) * c, ey0 = patrick->y + oeil_h, d = 5, px = patrick->x, py = ey0, pz = patrick->z;
	for (; d < 175; d += 1.5f) { px = patrick->x + fx * d; py = ey0 + fy * d; pz = patrick->z + fz * d; if (fabsf(px) > 94 || pz < B_NORD - 2 || pz > 142 || py < monde_sol(px, pz) + 0.8f) break; }
	int touche = 0; ajouter_trace(bx, by, bz, px, py - 0.6f, pz, TRACE_MITR);
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000) continue; float dx = q->x - px, dz = q->z - pz, r = 1.5f + d * 0.009f; if (dx * dx + dz * dz < r * r && fabsf(q->y - py) < 5) { blesser(q, tir_degats, patrick->x, patrick->z); impact(q->x, q->y + 1.1f, q->z, 1); touche = 1; } }
	Fig *f = b_fig_proche(px, pz, 1.7f + d * 0.009f, 0); if (f) { b_fig_tomber(f); b_tues++; touche = 1; }
	for (int i = 0; i < MAX_ENGINS; i++) { Engin *e = &engins[i]; if (!engin_ennemi(e)) continue; float dx = e->x - px, dz = e->z - pz; if (dx * dx + dz * dz < 3.2f * 3.2f) { e->pv -= 34; impact(px, py, pz, 0); touche = 1; } }
	if (touche) marque_touche = 0.15f; else { impact(px, py - 0.6f, pz, 0); for (int k = 0; k < 2; k++) feu_poussiere(px + b_alea(-0.6f, 0.6f), py, pz + b_alea(-0.6f, 0.6f), 0, 0, 0x5078a0); }
	return touche;
}
static void b_embarquer(void) {   /* étape 7 */
	b_fuite = 1; k12_but_r = 0; b_vol_t = 0; if (!b_hel) return; b_helico_place(0); k12_helico = 1; k12_rail = engin_num(b_hel) + 1; patrick->a = b_hel->a + 1.5708f; tangage = -0.28f; arme = arme_voulue = A_MITR; chg_t = 0; visee_on = 0; balles[A_MITR] = 30; stock[A_MITR] = 999; b_rail();
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_FARDC && (q->k_nom == N_MAKWALA || q->k_nom == N_JOEL)) { q->k_suit = 0; q->ox = q->k_nom == N_JOEL ? 6 : 3; q->oz = B_LZ_Z + 8; q->bx = PI; } }
	for (int i = 0; i < b_nenn; i++) if (b_enn[i] && b_enn[i]->detruit) b_enn[i] = 0; b_nenn = 0; memset(b_enn, 0, sizeof b_enn); k12_compte = 0; k12_compte_max = 4; p2_ph(0); p2_obj(R_M19_OBJ8, 0, 0, 0); k12_dire_ensuite(R_M19_H1);
}
static void b_vol_fuyards(float dt) {   /* sous l'hélicoptère : des groupes traversent la plaine vers le nord, quelques-uns s'arrêtent pour tirer en l'air */
	int n = 0, t = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || q->k_mont) continue; n++; if (q->z < B_NORD + 1) { k12_retirer(q); continue; }
		if (q->etat != E_SCRIPT) { if ((q->k_soin += dt) > 0.6f) { q->k_soin = 0; b_fuir(q); } continue; } if (q->k_sv <= 0) { t++; camp_tirer(q, dt, 110, 0.02f); if ((q->k_soin += dt) > 9) { q->k_soin = 0; b_fuir(q); } } }
	if ((b_cd_m23 -= dt) > 0 || n >= 14) return; b_cd_m23 = 0.45f;
	float cote = alea() < 0.5f ? -1 : 1, x = cote * b_alea(10, 52), z = b_alea(-6, 48); if (!sol_libre(x, z, 0.6f)) return;
	Perso *q = k12_m23(x, z, PI, 0); if (!q) return; b_fuir(q); q->bx = -cote * b_alea(-6, 22); q->bz = z - 40; if (t < 4 && alea() < 0.4f) { scr_tenir(q, cs_m23.tir); q->tir_cd = 1 + alea() * 2; } else q->bz = B_NORD - 4;
}

/* ================================================================ cinématiques */
static Engin *b_conv[3]; static void b_convoi_creer(void);
/* 27/12, dev : « on doit avoir des scènes où le M23 massacre à la machette, il coupe le soldat ». Un poste avancé des FARDC, sans cartouches, est submergé.
   Des soldats adultes et anonymes seulement. Les coupures sont celles de coupe.c. b_mx, b_mz : place du poste ; tout est rendu à la fin de la scène. */
static Perso *b_mv[3], *b_ma[7]; static float b_mx, b_mz;
static void b_mass_fin(void) { for (int i = 0; i < 3; i++) { if (b_mv[i]) k12_retirer(b_mv[i]); b_mv[i] = 0; } for (int i = 0; i < 7; i++) { if (b_ma[i]) k12_retirer(b_ma[i]); b_ma[i] = 0; } coupe_reset(); fov = 55; }
static void b_mass_poser(Perso *q, float dx, float dz, float a) { if (!q) return; q->x = q->ox = b_mx + dx; q->z = q->oz = b_mz + dz; q->y = monde_sol(q->x, q->z); q->a = a; }
static void b_mass_creer(float x, float z) {
	static const float V[3][2] = {{-3.3f, 0}, {0.6f, 1.9f}, {3.6f, 0.3f}}; b_mass_fin(); b_mx = x; b_mz = z;
	for (int i = 0; i < 3; i++) { Perso *q = b_mv[i] = k12_fardc(x + V[i][0], z + V[i][1], PI, 0, 0); if (q) { scr_tenir(q, cs_fardc.tir); q->acc = i == 1 ? 0 : 0.8f; q->k_invuln = 1; } }
	for (int i = 0; i < 7; i++) { Perso *q = b_ma[i] = k12_m23(x - 7 + i * 2.3f + b_alea(-0.5f, 0.5f), z - 19 - (i * 5 % 7) * 1.1f, 0, 0); if (!q) continue; a_la_machette(q); q->k_invuln = 1; }
}
static void b_mass_frappe(int i, int v) { Perso *q = b_ma[i], *c = b_mv[v]; if (!q || !c) return; scr_regarder(q, c->x, c->z); scr_tenir(q, cs_m23m.tir); q->t = 0; q->melange = 0; }   /* le coup porte MACH_INSTANT plus tard */
static void b_mass_couper(int v, int quoi, float dx, float dz) {
	Perso *q = b_mv[v]; if (!q || q->etat == E_MORT) return; Perso av = *q; son_jouer(SON_SWISH, 1, 0); son_jouer(SON_IMPACT, 0.9f, 0); secousse = 0.25f;
	if (quoi == C_BRAS) { couper_membre(q, &av, C_BRAS, dx, dz); son_jouer(SON_CRI2, 1, 0); jouer(q, cs_fardc.touche); q->k_sfin = q->k_sclip = cs_fardc.touche; q->acc = 0; return; }
	if (quoi == C_TETE) couper_tete(q, &av, dx, dz); else couper_corps(q, &av, dx, dz);
	q->etat = E_MORT; if (!so_ok) q->acc = 0; q->sang_t = 0; jouer(q, cs_fardc.mort); if (!so_ok) q->t = 0; tacher(q->x, q->z, 0.4f);
}
static void b_mass_courir(float t) {   /* les derniers tirs, puis les armes vides ; ils courent sur eux */
	static const float C[7][2] = {{-4.1f, -1.3f}, {-2.3f, -1.2f}, {0.2f, 0.5f}, {1.7f, 0.8f}, {3.0f, -1.0f}, {4.6f, -0.9f}, {-0.6f, -0.6f}};
	for (int i = 0; i < 9; i++) if (EV(0.2f + i * 0.21f)) { Perso *q = b_mv[i % 3], *c = b_ma[(i * 3) % 7]; if (q && c) { float x, y, z; bouche(q, &x, &y, &z); ajouter_trace(x, y, z, c->x + b_alea(-2, 2), c->y + 1, c->z - 4, 0x7060c0a0); son_jouer(SON_TIR, 0.6f, 0); } }
	if (EV(1.3f) && b_ma[5]) { Perso *q = b_ma[5]; q->k_invuln = 0; impact(q->x, q->y + 1.2f, q->z, 1); q->etat = E_MORT; q->sang_t = 0; jouer(q, cs_m23m.mort); m23_restants--; }
	if (EV(2.3f) || EV(2.6f) || EV(2.8f)) son_jouer(SON_VIDE, 1, 0); if (EV(1.0f) || EV(2.4f)) son_jouer(SON_CRI2, 0.5f, 0);
	if (EV(0.02f)) for (int i = 0; i < 7; i++) if (b_ma[i]) { scr_aller(b_ma[i], b_mx + C[i][0], b_mz + C[i][1], 4.6f + (i % 3) * 0.35f); b_ma[i]->k_sfin = cs_m23m.arme; }
}
static void b_plan_noir0(float t, float T, int d) { static const float a[6] = {-15, 6.5f, 116, 2, 1.5f, 84}; (void)T; (void)d; cine_cam_de(0, a, a); cine_noir = 1; if (EV(0.6f) || EV(2.0f)) son_jouer(SON_BOUM, 0.25f, 0.3f); if (EV(1.3f) || EV(1.5f) || EV(1.62f) || EV(2.6f)) son_jouer(SON_TIR_LOIN, 0.6f, -0.3f); }
static void b_plan_poste(float t, float T, int d) {   /* par-dessus leurs épaules : la vague arrive */
	if (d) b_mass_creer(-9, 41.2f); if (t > T + 0.5f) return; b_mass_courir(t);
	float k = lisse(t / T); cine_cam_sol(b_mx + 5.6f - 1.4f * k, 2.1f - 0.4f * k, b_mz + 6.2f - 1.2f * k, b_mx - 1.5f, 1.0f, b_mz - 6); cine_noir = 1 - lisse(t / 0.7f);
}
static void b_plan_bras(float t, float T, int d) {   /* le premier soldat lève son fusil vide : son bras, puis son corps */
	if (d) { b_mass_poser(b_ma[0], -4.3f, -1.25f, 0.6f); b_mass_poser(b_ma[1], -2.2f, -1.3f, -0.5f); for (int i = 0; i < 2; i++) if (b_ma[i]) { scr_tenir(b_ma[i], cs_m23m.arme); scr_regarder(b_ma[i], b_mx - 3.3f, b_mz); } if (b_mv[0]) { b_mv[0]->acc = 0; scr_tenir(b_mv[0], cs_fardc.arme); } }
	if (t > T + 0.5f) return; if (EV(0.35f)) b_mass_frappe(1, 0); if (EV(0.82f)) b_mass_couper(0, C_BRAS, -0.8f, 0.6f);
	if (EV(1.75f)) b_mass_frappe(0, 0); if (EV(2.22f)) b_mass_couper(0, C_CORPS, 0.8f, 0.6f);
	float k = lisse(t / T); fov = 50; cine_cam_sol(b_mx - 6.0f + 0.5f * k, 1.45f - 0.5f * k, b_mz + 2.0f - 0.6f * k, b_mx - 3.2f, 1.05f - 0.35f * lisse((t - 2.2f) / 0.8f), b_mz - 0.3f); cine_noir = 0;
}
static void b_plan_tete(float t, float T, int d) {   /* le deuxième perd la tête ; le dernier est rattrapé ; la caméra reste au ras de l'herbe */
	if (d) { b_mass_poser(b_ma[2], 0.0f, 0.75f, 0.4f); b_mass_poser(b_ma[3], 1.8f, 0.95f, -0.8f); b_mass_poser(b_ma[4], 3.0f, -1.0f, 0.4f); for (int i = 2; i < 5; i++) if (b_ma[i]) { scr_tenir(b_ma[i], cs_m23m.arme); scr_regarder(b_ma[i], b_mx + (i < 4 ? 0.6f : 3.6f), b_mz + (i < 4 ? 1.9f : 0.3f)); } if (b_mv[1]) { b_mv[1]->acc = 0; scr_tenir(b_mv[1], cs_fardc.touche); } }
	if (t > T + 0.5f) return; if (EV(0.45f)) b_mass_frappe(3, 1); if (EV(0.92f)) b_mass_couper(1, C_TETE, -0.75f, 0.65f);
	if (EV(1.9f)) b_mass_frappe(4, 2); if (EV(2.37f)) b_mass_couper(2, C_CORPS, 0.6f, 0.8f);
	if (EV(3.0f)) for (int i = 0; i < 7; i++) if (b_ma[i] && b_ma[i]->etat != E_MORT) { scr_aller(b_ma[i], b_ma[i]->x + (i - 3) * 1.5f, b_mz + 22, 3.4f); b_ma[i]->k_sfin = cs_m23m.course; }   /* ils passent par-dessus et continuent vers la ligne */
	float k = lisse(t / T); fov = 52; cine_cam_sol(b_mx - 2.4f + 0.5f * k, 1.25f - 0.75f * k, b_mz + 4.6f, b_mx + 1.2f + 0.8f * k, 1.05f - 0.55f * k, b_mz + 0.9f); cine_noir = lisse((t - T + 0.7f) / 0.6f);
}
/* au milieu de la bataille : un deuxième poste, à l'est, tombe de la même façon */
static void b_plan_poste2(float t, float T, int d) { if (d) b_mass_creer(17, 18.4f); if (t > T + 0.5f) return; b_mass_courir(t); float k = lisse(t / T); cine_cam_sol(b_mx - 5.2f + 1.0f * k, 1.9f, b_mz + 5.6f - 1.0f * k, b_mx + 1.5f, 1.0f, b_mz - 6); cine_noir = 0; }
static const Plan M19_M[] = {{R_M19_P4, 3.8f, b_plan_poste2}, {R_M19_P5, 4.2f, b_plan_tete}};
static void b_suivante(void); static void b_m_fin(void) { b_mass_fin(); b_suivante(); }
static void b_plan_convoi(float t, float T, int d) { if (d) b_mass_fin(); static const float a[6] = {-15, 6.5f, 116, 2, 1.5f, 84}, b[6] = {-11, 3.2f, 103, 0, 2.0f, 64}; if (d) { b_convoi_creer(); for (int i = 0; i < 3; i++) if (b_conv[i]) b_conv[i]->v = 6; } cine_cam_de(t / T, a, b); cine_noir = 1 - lisse(t / 1.6f); }
static void b_plan_duo(int de, int vers) { Perso *a = p2_qui(de), *b = p2_qui(vers); if (a && b) { scr_regarder(a, b->x, b->z); scr_regarder(b, a->x, a->z); m4_sur(b, a); } cine_noir = 0; }
static void b_plan_makwala(float t, float T, int d) { (void)t; (void)T; (void)d; b_plan_duo(N_MAKWALA, 0); }
static void b_plan_patrick(float t, float T, int d) { (void)t; (void)T; (void)d; b_plan_duo(0, N_MAKWALA); }
static void b_plan_ennemis(float t, float T, int d) {   /* ils arrivent, dos aux collines */
	static const float a[6] = {5, 1.7f, 40, 13, 1.6f, 13}, b[6] = {4, 1.5f, 43, 11, 1.4f, 21};
	if (d) for (int i = 0; i < 9; i++) { float x = 4 + i * 2.3f + b_alea(-0.8f, 0.8f), z = 21 - (i % 3) * 5 - alea() * 3; Perso *q = k12_m23(x, z, 0, 1); if (!q) continue; q->k_loin = 20 + i * 2; if (i % 3 == 1) a_la_machette(q); scr_aller(q, x, z + 24, 4.2f); }
	if (EV(1.6f)) { obus_tomber(-12, 29); obus_tomber(16, 21); } if (EV(2.6f)) obus_tomber(2, 7); cine_cam_de(t / T, a, b); cine_noir = 0;
}
static void b_plan_places(float t, float T, int d) {
	static const float a[6] = {7, 2.4f, 85, 0, 1.2f, 67}, b[6] = {3, 1.8f, 84, 0, 1.4f, 47};
	if (d) { Perso *m = k12_nomme(N_MAKWALA), *j = k12_nomme(N_JOEL); if (m) scr_aller(m, -2.6f, 73.5f, 4.5f); if (j) scr_aller(j, 3.4f, 73.0f, 4.5f); } if (EV(0.7f)) obus_tomber(-15, 51); if (EV(1.7f)) obus_tomber(18, 45); cine_cam_de(t / T, a, b); cine_noir = lisse((t - T + 0.5f) / 0.5f);
}
static const Plan M19_A[] = {{R_M19_P0, 3.6f, b_plan_noir0}, {R_M19_P1, 4.4f, b_plan_poste}, {R_M19_P2, 3.6f, b_plan_bras}, {R_M19_P3, 4.4f, b_plan_tete}, {R_M19_A1, 5.4f, b_plan_convoi}, {R_M19_A2, 3.8f, b_plan_makwala}, {R_M19_A3, 2.2f, b_plan_patrick}, {R_M19_A4, 3.8f, b_plan_ennemis}, {R_M19_A5, 3.0f, b_plan_places}};
static void b_debut_combat(void) {
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat == E_SCRIPT && !q->k_mont && !b_role_fixe(q)) { q->etat = E_ALERTE; q->abri = 0; q->minuterie = 2; } if (q->type == T_FARDC && q->etat == E_SCRIPT && !q->k_mont) q->etat = E_ALERTE; }
	Perso *m = k12_nomme(N_MAKWALA), *j = k12_nomme(N_JOEL); if (m) m->k_suit = 1; if (j) j->k_suit = 2; patrick->x = -5.5f; patrick->z = 72.5f; patrick->a = PI; patrick->y = monde_sol(-5.5f, 72.5f); fil_reset(); fil_maj();
	p2_ph(1); p2_obj(R_M19_OBJ1, 0, 71, 34); k12_dire_ensuite(R_M19_V1);
}
/* le tournant : l'hélicoptère passe, le char avance, le M23 se sauve */
static void b_plan_renfort(float t, float T, int d) {
	static float x0, z0; if (d) { x0 = b_route(b_front + 34); z0 = b_front + 34; b_fuite = 1; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && !q->k_mont) b_fuir(q); } }
	if (b_hel) { float k = t / T; b_hel->x = x0 + 5 - 8 * k; b_hel->z = z0 + 26 - 80 * k; b_hel->a = PI + 0.05f; b_hel->y = monde_sol(x0, z0) + 9 - 1.5f * k; b_hel->roul = 0.05f; }
	if (b_emi24) { float k = t / T; b_emi24->x = x0 - 13 + 3 * k; b_emi24->z = z0 + 44 - 118 * k; b_emi24->a = PI - 0.03f; b_emi24->y = monde_sol(x0, z0) + 12 - 2 * k; b_emi24->roul = -0.06f; }
	if (EV(1.2f)) obus_tomber(x0 - 14, b_front - 40); if (EV(1.9f)) obus_tomber(x0 + 9, b_front - 46); if (EV(2.6f)) obus_tomber(x0 - 2, b_front - 52);
	cine_cam_sol(x0 - 4, 1.6f, z0 + 6, x0, 7.0f, z0 - 20 - 30 * t / T); cine_noir = 0;
}
static void b_plan_fuite(float t, float T, int d) { static float x0, z0; if (d) { x0 = b_route(b_front - 4); z0 = b_front - 2; if (b_hel) b_hel->y = -200; if (b_emi24) b_emi24->y = -200; int k = 0; for (int i = 0; i < nb_persos && k < 9; i++) { Perso *q = &persos[i]; if (b_vivant(q) && !q->k_mont) { q->x = x0 - 10 + (k * 7 % 21); q->z = z0 - 5 - (k * 5 % 11); q->y = monde_sol(q->x, q->z); b_fuir(q); q->a = PI; k++; } } } cine_cam_sol(x0 + 7, 2.4f, z0 + 4 - 3 * t / T, x0 - 1, 1.2f, z0 - 24); cine_noir = 0; }
static void b_plan_avant(float t, float T, int d) { static float x0, z0; if (d) { x0 = patrick->x; z0 = patrick->z; Perso *m = k12_nomme(N_MAKWALA), *j = k12_nomme(N_JOEL); p2_poser(m, x0 - 2.2f, z0 - 2.6f, x0, z0); p2_poser(j, x0 + 2.6f, z0 - 1.2f, x0, z0 - 20); int k = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_FARDC && !q->k_nom && q->etat != E_MORT && q->x < 4000 && !q->k_mont) { q->x = x0 - 9 + (k % 5) * 4.4f; q->z = z0 + 3 + (k / 5) * 3; q->y = monde_sol(q->x, q->z); scr_aller(q, q->x, q->z - 30, 4.4f); k++; } } } if (EV(0.5f)) { Perso *m = k12_nomme(N_MAKWALA); if (m) scr_aller(m, x0 - 2, z0 - 26, 4.2f); } cine_cam_sol(x0 + 4.5f, 1.7f, z0 - 9 - t, x0 - 1.5f, 1.3f, z0); (void)T; cine_noir = 0; }
static const Plan M19_B[] = {{R_M19_B1, 4.2f, b_plan_renfort}, {R_M19_B2, 3.6f, b_plan_fuite}, {R_M19_B3, 3.4f, b_plan_avant}};
static void b_helico_attend(void) { if (!b_hel) return; b_hel->x = B_LZ_X; b_hel->z = B_LZ_Z; b_hel->y = monde_sol(B_LZ_X, B_LZ_Z); b_hel->a = -1.5708f; b_hel->roul = 0; }
static void b_poursuite(void) {   /* étape 6 */
	b_fuite = 1; b_helico_attend(); for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_FARDC && q->etat == E_SCRIPT && !q->k_mont) q->etat = E_ALERTE; }
	Perso *m = k12_nomme(N_MAKWALA), *j = k12_nomme(N_JOEL); if (m) m->k_suit = 1; if (j) j->k_suit = 2; fil_reset(); fil_maj(); k12_minuteur = -1; k12_compte_max = 0; if (reserve < 150) reserve = 150; p2_ph(0); p2_obj(R_M19_OBJ7, B_LZ_X, B_LZ_Z + 4, 5);
}
static void b_b_fin(void) { patrick->a = PI; k12_point(6); b_poursuite(); }
static void b_plan_monter(float t, float T, int d) { if (d) { p2_poser(patrick, B_LZ_X - 0.4f, B_LZ_Z + 6.4f, B_LZ_X, B_LZ_Z); scr_aller(patrick, B_LZ_X, B_LZ_Z + 2.6f, 2.2f); Perso *m = k12_nomme(N_MAKWALA); p2_poser(m, B_LZ_X + 2.6f, B_LZ_Z + 7.4f, B_LZ_X, B_LZ_Z); } cine_cam_sol(B_LZ_X - 7.5f + t * 0.6f, 1.7f, B_LZ_Z + 11, B_LZ_X, 1.7f, B_LZ_Z + 1); (void)T; cine_noir = 0; }
static void b_plan_salut(float t, float T, int d) { if (d) { Perso *m = k12_nomme(N_MAKWALA); if (m) scr_regarder(m, patrick->x, patrick->z); } cine_cam_sol(B_LZ_X - 0.2f, 1.75f, B_LZ_Z + 4.0f, B_LZ_X + 2.6f, 1.45f, B_LZ_Z + 7.4f); cine_noir = lisse((t - T + 0.6f) / 0.6f); }
static const Plan M19_C[] = {{R_M19_C1, 3.4f, b_plan_monter}, {R_M19_C2, 3.0f, b_plan_salut}};
static void b_c_fin(void) { k12_point(7); b_embarquer(); }
/* la fin : l'hélicoptère s'en va vers le soleil */
static void b_porte(void) { b_rail(); patrick->a = b_hel->a + 1.35f; patrick->y = b_hel->y + 0.80f; patrick->acc = 0.9f; jouer(patrick, cs_patrick.arme); }   /* Patrick, un genou à terre dans la porte, vu du dehors */
static void b_plan_vol(float t, float T, int d) { static float t0; if (d) t0 = b_vol_t; b_vol_t = t0 + t; b_helico_place(b_vol_t < 9 ? 9 + t : b_vol_t); if (b_hel) { float k = t / T; b_hel->x = 22 - 30 * k; b_hel->z = 4 - 8 * k; b_hel->a = -1.83f; b_hel->roul = 0.04f; float cx, cz; engin_local(b_hel, 11 - 2 * k, 4 - 3 * k, &cx, &cz); cine_cam(cx, b_hel->y + 1.2f, cz, b_hel->x, b_hel->y + 1.7f, b_hel->z); b_porte(); } cine_noir = 0; }
static void b_plan_patrick2(float t, float T, int d) { b_plan_vol(t, T, d); if (b_hel) { float cx, cz; engin_local(b_hel, 3.9f, 1.9f - t * 0.12f, &cx, &cz); cine_cam(cx, b_hel->y + 2.15f, cz, patrick->x, b_hel->y + 1.85f, patrick->z); } }
static void b_plan_sol(float t, float T, int d) { Perso *m = k12_nomme(N_MAKWALA); if (d) { b_fuite = 1; p2_poser(m, 2, -22, 20, -42); int k = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_FARDC && q != m && q->etat != E_MORT && q->x < 4000 && !q->k_mont) { p2_poser(q, 5.5f - (k % 3) * 3.4f, -18 + (k / 3) * 2.4f + (k % 2), -30, -62); k++; } } } if (m) { cine_cam_sol(4.6f - t * 0.15f, 1.6f, -25.6f, 1.6f, 1.45f, -21); } (void)T; cine_noir = 0; }
static void b_plan_plaine(float t, float T, int d) { static const float a[6] = {34, 9, 26, -14, 5, -10}, b[6] = {28, 13, 18, -26, 9, -18}; if (b_hel) { float k = t / T; b_hel->x = 6 - 66 * k; b_hel->z = 2 - 22 * k; b_hel->a = -1.89f; b_hel->y = monde_sol(0, -18) + 15 + 6 * k; b_hel->roul = 0; } (void)d; cine_cam_de(t / T, a, b); cine_noir = 0; }
static void b_plan_noir(float t, float T, int d) { static const float a[6] = {28, 13, 18, -26, 9, -18}; (void)T; (void)d; cine_cam_de(0, a, a); cine_noir = lisse(t / 1.6f); }
static const Plan M19_F[] = {{R_M19_F1, 3.6f, b_plan_vol}, {R_M19_F2, 2.2f, b_plan_patrick2}, {R_M19_F3, 4.0f, b_plan_sol}, {R_M19_F4, 5.0f, b_plan_plaine}, {R_M19_F5, 4.0f, b_plan_patrick2}, {R_M19_F6, 4.0f, b_plan_noir}};
static void m19_fin(void) { k12_helico = 0; k12_rail = 0; fov = 55; k12_noir_fin = 1; k12_enchainer = 1; k12_terminer(); }
#define B_CINE(nom, fin) p2_cine(nom, sizeof nom / sizeof *nom, 0, fin)

/* ================================================================ les six tâches */
static const float B_PISTE_A[][2] = {{96, 8}, {72, 6}, {52, 0}, {34, -3}, {27, 3}}, B_PISTE_B[][2] = {{4, -64}, {6, -46}, {10, -28}, {9, -12}, {-5, -3}};
static void b_barrage_creer(int detruit) {   /* le camion du M23 en travers de la route */
	b_barrage = k12_engin(EN_CAMION, 1, 25, 1.42f); if (!b_barrage) return; b_barrage->role = 2; b_barrage->pv = 950; if (detruit) { b_barrage->detruit = 1; b_barrage->pv = 0; b_barrage->pt = 1; b_barrage->ph = 1; } else monde_boite_ajouter(1, 25, 1.3f, 3.6f, 1.42f, 2.6f);
}
static void b_tache(int e) {   /* met en place la tâche de l'étape e */
	p2_ph(1); k12_minuteur = -1; k12_compte = k12_compte_max = 0; b_nenn = 0; memset(b_enn, 0, sizeof b_enn);
	if (e == 1) { b_snipers_creer(); k12_compte_max = 4; p2_obj(R_M19_OBJ2, 0, 57, 50); k12_dire_ensuite(R_M19_V2); k12_dire_ensuite(R_M19_V3); }
	else if (e == 2) { p2_obj(R_M19_OBJ3, 0, 33, 13); if (bombes < 2) bombes = 2; k12_dire_ensuite(R_M19_V4); k12_dire_ensuite(R_M19_V5); }
	else if (e == 3) { k12_compte_max = 2; b_pickup_ennemi(0, 5, B_PISTE_A, 0, 9); b_pickup_ennemi(1, 5, B_PISTE_B, 0, 8); p2_obj(R_M19_OBJ4, 0, 27, 40); k12_dire_ensuite(R_M19_V7); }
	else if (e == 4) { k12_compte_max = 3; b_mortier_creer(); p2_obj(R_M19_OBJ5, 0, 0, 0); k12_dire_ensuite(R_M19_V8); k12_dire_ensuite(R_M19_V9); }
	else if (e == 5) { k12_minuteur = B_COMBAT_MIN - b_combat; if (k12_minuteur < 60) k12_minuteur = 60;
#ifdef TEST_COURT
		k12_minuteur = TEST_COURT;
#endif
		p2_obj(R_M19_OBJ6, 0, 23, 36); k12_dire_ensuite(R_M19_V10); }
}
static void b_suivante(void) { int e = k12_etape + 1; if (reserve < 120) reserve = 120; k12_point(e); b_tache(e); }
static void m19_peupler(int e) {
	static const float DEP[8][3] = {{-1.6f, 81, 0}, {-5, 64, 0}, {-5, 53, 0}, {-2, 36, 0}, {-2, 32, 0}, {-2, 29, 0}, {-5, 12, 0}, {0, -12, 0}};
	if (e > 7) e = 7; armer(30, 240, 4); armes_donner(0); armes_remplir(); arme = arme_voulue = A_AK;   /* 27/12, dev : « enlève l'arme laser » */ k12_enchainer = 0; p2_nc = 0; p2_ph(0); k12_helico = 0; b_fuite = e >= 6; b_front = B_FRONT[e]; b_force = 0.42f; b_combat = e * 45.0f; if (e == 0) b_tues = 0; b_vol_t = 0; b_nenn = 0;
	b_cd_m23 = 0; b_cd_all = 0; b_cd_obus = 2; memset(b_snip, 0, sizeof b_snip); memset(b_serv, 0, sizeof b_serv); memset(b_enn, 0, sizeof b_enn); memset(b_tombe, 0, sizeof b_tombe); memset(b_off, 0, sizeof b_off); memset(b_conv, 0, sizeof b_conv);
	patrick->x = DEP[e][0]; patrick->z = DEP[e][1]; patrick->a = PI; patrick->y = monde_sol(patrick->x, patrick->z);
	oe[0] = patrick->x; oe[2] = patrick->z; oe[1] = patrick->y + 1.6f; ov[0] = oe[0]; ov[1] = oe[1]; ov[2] = oe[2] - 1;
	p2_soldat(N_MAKWALA, patrick->x - 1.8f, patrick->z + 1.6f, 1); p2_soldat(N_JOEL, patrick->x + 1.9f, patrick->z + 1.9f, 2);
	{ static const int N[3] = {N_LEMBA, N_LUBUAKU, N_ZOBALAZO}; for (int i = 0; i < 3; i++) { Perso *q = k12_fardc(patrick->x - 8 + i * 8, patrick->z + 5, PI, N[i], 1); if (q) { q->etat = E_ALERTE; q->bx = PI; } } }
	for (int i = 0; i < 7; i++) { float x = -27 + i * 9 + b_alea(-1.5f, 1.5f), o = b_alea(2, 16); if (e == 7) o += 6; b_soldat(x, b_front + o + (e == 0 ? 10 : 0), x, o); }
	b_tech[0] = b_voiture(b_route(b_front + 6) + 2.4f, b_front + 6, N_CHAFU); b_tech[1] = e == 0 ? b_voiture(-9.5f, b_front + 5, 0) : b_voiture(b_route(b_front + 17) - 2.2f, b_front + 17, 0);   /* au début, à l'écart : elle bouchait la vue de Patrick */
	for (int i = 0; i < 2; i++) if (b_tech[i] && e < 3 && b_tech[i]->z < 45 + i * 7) b_tech[i]->z = 45 + i * 7;
	{ float z = b_front + 20 > 71 ? 71 : b_front + 20; b_char = k12_engin(EN_CHAR, b_couloir(1, z), z, PI); } if (b_char) { b_char->role = 1; b_char->tir_cd = 6; }
	b_hel = k12_engin(EN_HELICO, 0, 0, 0); if (b_hel) { b_hel->role = 1; if (e >= 6) b_helico_attend(); else b_hel->y = -200; }
	b_barrage_creer(e > 2);
	{ float z = b_front + 13 < 47 && e < 3 ? 47 : b_front + 13; b_eblinde = b_blinde_ok ? k12_engin(EN_CAMION, b_couloir(0, z), z, PI) : 0; } if (b_eblinde) { b_eblinde->role = 1; b_eblinde->tir_cd = 3; }
	b_emi24 = b_mi24_ok ? k12_engin(EN_HELICO, 0, 0, 0) : 0; if (b_emi24) { b_emi24->role = 1; b_emi24->y = -200; }
	for (int i = 0; i < FIG_MAX; i++) { b_figs[i].actif = 0; b_figs[i].eq = i % 5 < 2; b_fig_naitre(&b_figs[i], 1); }
	if (e >= 1) for (int i = 0; i < 5; i++) { float x = b_alea(-30, 30), z = b_front - 34 - alea() * 12; if (sol_libre(x, z, 0.6f)) { Perso *q = k12_m23(x, z, 0, 1); if (q) { if (e >= 6) b_fuir(q); else q->k_loin = 30; } } }
	if (e >= 1 && e <= 5) b_tache(e); else if (e == 6) b_poursuite(); else if (e == 7) b_embarquer();
#ifdef TEST_VOL_T   /* essais : reprendre le vol plus loin */
	if (e == 7) b_vol_t = TEST_VOL_T;
#endif
}
static void b_convoi_creer(void) {   /* ouverture : trois camions des FARDC montent au front, drapeaux sur les flancs */
	static const float P[][2] = {{1, 150}, {3, 118}, {3, 103}, {2, 92}}; chemin_def(2, 4, P); for (int i = 0; i < 3; i++) { Engin *e = k12_engin(EN_CAMION, 0, 0, PI); if (!e) return; e->role = 1; e->chemin = 2; e->s = 32 - i * 15; e->v = 6; e->choc = i * 9.5f; e->lat = -4.4f; chemin_pos(2, e->s, &e->x, &e->z, &e->a); e->x += cosf(e->a) * e->lat; e->y = monde_sol(e->x, e->z); b_conv[i] = e; }
}
static void m19_auto(float dt) {   /* essais : pilote automatique des tâches */
#ifdef TEST_AUTO
	static float t; if (cine_actif || k12_fini) { t = 0; return; } t += dt; if (t < (k12_helico ? 0.35f : 6)) return; t = 0;
	if (k12_helico) { Perso *m = 0; Engin *v = 0; float bd = 120; for (int i = 0; i < MAX_ENGINS; i++) if (engin_ennemi(&engins[i])) v = &engins[i]; for (int i = 0; i < nb_persos; i++) if (b_vivant(&persos[i]) && dist_p(&persos[i]) < bd && fabsf(ecart_angle(b_hel->a + 1.5708f, angle_vers(persos[i].x - patrick->x, persos[i].z - patrick->z))) < 1) { bd = dist_p(&persos[i]); m = &persos[i]; }
		float x = v ? v->x : m ? m->x : 0, z = v ? v->z : m ? m->z : 4, y = monde_sol(x, z) + 1; patrick->a = angle_vers(x - patrick->x, z - patrick->z); b_rail(); tangage = atan2f(y - patrick->y - oeil_h, sqrtf((x - patrick->x) * (x - patrick->x) + (z - patrick->z) * (z - patrick->z))); for (int k = 0; k < 4; k++) tir_patrick(0); patrick->rafale = 6; son_jouer(SON_TIR_MITR, 0.6f, 0); return; }
	for (int i = 0; i < 4; i++) if (b_vivant(b_snip[i])) { blesser(b_snip[i], 999, patrick->x, patrick->z); return; }
	if (k12_etape == 2 && b_barrage) b_barrage->pv -= 320; for (int i = 0; i < 3; i++) if (k12_etape == 4 && b_vivant(b_serv[i])) { blesser(b_serv[i], 999, patrick->x, patrick->z); return; }
	for (int i = 0; i < b_nenn; i++) if (b_enn[i] && !b_enn[i]->detruit) b_enn[i]->pv -= 120;
#else
	(void)dt;
#endif
}
static int b_ennemis_detruits(void) { int n = 0; for (int i = 0; i < b_nenn; i++) if (b_enn[i] && b_enn[i]->detruit) n++; return n; }
static void b_bord(void) {   /* Patrick reste sur le plateau : près du bord, la pente le ramène doucement */
	for (int k = 0; k < 4 && pr_bord(patrick->x, patrick->z) > -2.5f; k++) {
		float gx = pr_bord(patrick->x + 1, patrick->z) - pr_bord(patrick->x - 1, patrick->z), gz = pr_bord(patrick->x, patrick->z + 1) - pr_bord(patrick->x, patrick->z - 1), l = sqrtf(gx * gx + gz * gz) + 1e-3f, d = pr_bord(patrick->x, patrick->z) + 2.5f; if (d > 0.4f) d = 0.4f;
		patrick->x -= gx / l * d; patrick->z -= gz / l * d;
	}
}
static void m19_maj(float dt) {
	{ u32 t0 = sceKernelGetSystemTimeLow(); b_monde(dt); b_us += (sceKernelGetSystemTimeLow() - t0 - b_us) * 0.1f; } if (b_hel) { float dx = b_hel->x - oe[0], dy = b_hel->y - oe[1], dz = b_hel->z - oe[2], d = sqrtf(dx * dx + dy * dy + dz * dz); son_moteur(SON_HELICO, b_hel->y < -100 ? 0 : k12_helico && !cine_actif ? 0.42f : d > 90 ? 0 : 0.75f * (1 - d / 90), 0); }
	if (cine_actif) return;
	p2_tph += dt; if (k12_etape < 6) b_combat += dt; if (!k12_rail) { poste_caisse(dt); if (pr_active) b_bord(); }
	if (k12_helico) { arme = arme_voulue = A_MITR; balles[A_MITR] = 30; static float r; if ((r += dt * 7) >= 1) { r -= 1; if (patrick->pv < 100) patrick->pv++; } }   /* à la porte, il ne peut pas se cacher : il se remet même sous le feu */
	if (k12_etape < 6) { static int dit; if (p2_phase == 0) dit = 0; if (!dit && b_combat > 150 && k12_nfile == 0 && k12_ligne < 0) { dit = 1; k12_dire_ensuite(R_M19_V12); } }
	switch (k12_etape) {
	case 0:
		if (p2_phase == 0) { p2_poser(patrick, -1.6f, 81, -3.4f, 79.4f); p2_poser(k12_nomme(N_MAKWALA), -3.6f, 79.2f, -1.6f, 81); p2_poser(k12_nomme(N_JOEL), 1.6f, 78.8f, 0, 57); B_CINE(M19_A, b_debut_combat); return; }
		k12_minuteur = B_LIGNE - p2_tph; if (k12_minuteur <= 0) b_suivante(); break;
	case 1: b_snipers_maj(dt); k12_compte = 4 - b_snipers_reste(); if (k12_compte >= 4 && p2_tph > 2) b_suivante(); break;
	case 2: if (b_barrage && b_barrage->detruit) { if (p2_phase == 1) { p2_ph(2); k12_dire(R_M19_V6); k12_but_r = 0; } if (p2_tph > 4) b_suivante(); } break;
	case 3: k12_compte = b_ennemis_detruits(); if (k12_compte >= 2 || p2_tph > 150) { if (p2_phase == 1) p2_ph(2); if (p2_tph > 2) { if (mod_m23m.nb_parties) B_CINE(M19_M, b_m_fin); else b_suivante(); } } break;
	case 4: b_mortier_maj(dt); k12_compte = 3 - b_servants(); if (k12_compte >= 3 && p2_tph > 2) b_suivante(); break;
	case 5:
		k12_minuteur -= dt; if (p2_phase == 1 && k12_minuteur < 32) { p2_ph(2); k12_dire_ensuite(R_M19_V11); static const float P[2][5][2] = {{{96, 8}, {72, 6}, {52, 0}, {36, -3}, {24, -13}}, {{4, -64}, {6, -46}, {10, -28}, {9, -12}, {-4, -5}}}; b_pickup_ennemi(0, 5, P[0], 0, 9); b_pickup_ennemi(1, 5, P[1], 0, 8); }
		if (k12_minuteur < 0.05f) { k12_minuteur = -1; if (b_hel) b_hel->y = 0; for (int i = 0; i < b_nenn; i++) if (b_enn[i] && !b_enn[i]->detruit) b_enn[i]->pv = 0; B_CINE(M19_B, b_b_fin); } break;
	case 6: b_front = patrick->z - 6 > B_FRONT[6] ? b_front : patrick->z - 6; if (zone(B_LZ_X, B_LZ_Z + 4, 6)) { m23_partis(26); B_CINE(M19_C, b_c_fin); } break;
	case 7: {
		b_vol_t += dt; b_helico_place(b_vol_t); b_mi24_place(b_vol_t); b_mi24_tirer(dt); b_vol_fuyards(dt); k12_compte = b_ennemis_detruits();
		static const float FA[][2] = {{96, 8}, {72, 6}, {52, 0}, {32, -3}, {15, -12}, {10, -28}, {6, -46}, {4, -64}}, FB[][2] = {{-96, 30}, {-72, 34}, {-42, 37}, {-14, 32}, {3, 27}, {9, -8}, {10, -28}, {4, -64}};
		static const float Q[4] = {9, 24, 40, 56}; if (b_nenn < 4 && b_vol_t > Q[b_nenn]) { int i = b_nenn; if (i == 1) k12_dire_ensuite(R_M19_H2); if (i == 3) k12_dire_ensuite(R_M19_H3);
			if (i == 2) { chemin_def(2, 8, FB); Engin *e = k12_engin(EN_CAMION, 0, 0, 0); if (e) { e->role = 2; e->pv = 700; e->chemin = 2; e->v = 6.5f; chemin_pos(2, 0, &e->x, &e->z, &e->a); b_enn[b_nenn++] = e; } else b_nenn++; }
			else if (!b_pickup_ennemi(i == 3 ? 3 : i, 8, i & 1 ? FB : FA, 0, i == 3 ? 8.5f : 7.5f)) b_nenn++; }
		if (b_vol_t > B_VOL || (k12_compte >= 4 && b_vol_t > 66)) { m23_partis(-1); k12_compte_max = 0; B_CINE(M19_F, m19_fin); } } break;
	}
}

/* ================================================================ dessin et affichage */
static u32 b_drapeau_c(float u, float v) {   /* drapeau de la RDC : bleu ciel, bande rouge bordée de jaune, étoile */
	float d = fabsf(v - u), a = (u - 0.17f) * 1.5f, b = v - 0.80f; if (a * a + b * b < 0.021f) return 0xff20c8e8; return d < 0.115f ? 0xff2418c0 : d < 0.185f ? 0xff20c8e8 : 0xffd88418;
}
static void b_drapeau(float x, float y, float z, float a, float l, float h) {   /* flotte au vent, sur une hampe */
	enum { NU = 15, NV = 10 }; SommetC *v = sceGuGetMemory(NU * NV * 6 * sizeof(SommetC)); int n = 0; float s = sinf(a), c = cosf(a), t = fmodf(temps_scene * 5, 6.2831853f), O[NU + 1];   /* fmodf : au-delà de 200 radians, sinf devient très lente sur PSP */
	for (int i = 0; i <= NU; i++) O[i] = sinf(t - i * 6.0f / NU) * 0.10f * i / NU * l;
	for (int i = 0; i < NU; i++) for (int j = 0; j < NV; j++) { SommetC q[4]; u32 k = b_drapeau_c((i + 0.5f) / NU, (j + 0.5f) / NV); for (int m = 0; m < 4; m++) { float u = (float)(i + (m == 1 || m == 2)) / NU, w = (float)(j + (m >= 2)) / NV, o = O[i + (m == 1 || m == 2)]; q[m] = (SommetC){k, x + s * u * l + c * o, y + w * h - u * u * 0.12f * h, z + c * u * l - s * o}; } v[n++] = q[0]; v[n++] = q[1]; v[n++] = q[2]; v[n++] = q[0]; v[n++] = q[2]; v[n++] = q[3]; }
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, n, 0, v);
}
static void b_eclat(float x, float y, float z, float r, u32 c, float dx, float dz) {   /* reflet d'une lunette */
	SommetC *v = sceGuGetMemory(12 * sizeof(SommetC)); float ux = -dz, uz = dx; for (int k = 0; k < 4; k++) { float a = k * 1.5708f, p = a + 1.5708f, l = k & 1 ? r : r * 1.7f; v[k * 3] = (SommetC){c, x + ux * cosf(p) * r * 0.16f, y + sinf(p) * r * 0.16f, z + uz * cosf(p) * r * 0.16f}; v[k * 3 + 1] = (SommetC){c, x - ux * cosf(p) * r * 0.16f, y - sinf(p) * r * 0.16f, z - uz * cosf(p) * r * 0.16f}; v[k * 3 + 2] = (SommetC){c & 0xffffff, x + ux * cosf(a) * l, y + sinf(a) * l, z + uz * cosf(a) * l}; }
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 12, 0, v);
}
static void b_dessiner(float ex, float ez, float dx, float dz) {
	sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	if (b_char && b_char->actif) { float x, z; Engin *e = b_char; engin_local(e, 1.2f, -2.4f, &x, &z); float qx = x - ex, qz = z - ez; if (qx * qx + qz * qz < 90 * 90) { boite3d(x, e->y, z, e->a, 0, 2.6f, 0, 0.025f, 1.3f, 0.025f, 0xff404848); b_drapeau(x, e->y + 3.0f, z, 0.9f, 1.35f, 0.9f); } }
	if (k12_etape <= 5) {   /* le mortier dans son trou */
		float y = monde_sol(B_MORT_X, B_MORT_Z), qx = B_MORT_X - ex, qz = B_MORT_Z - ez; if (qx * qx + qz * qz < 120 * 120) { for (int i = 0; i < 5; i++) boite3d(B_MORT_X, y, B_MORT_Z, 0.9f, 0, 0.18f + i * 0.24f, i * 0.12f, 0.09f, 0.14f, 0.09f, 0xff343c40); boite3d(B_MORT_X, y, B_MORT_Z, 0.9f, 0, 0.05f, 0, 0.34f, 0.05f, 0.34f, 0xff2c3438); boite3d(B_MORT_X, y, B_MORT_Z, 0.9f, 0.2f, 0.4f, 0.55f, 0.03f, 0.4f, 0.03f, 0xff2c3438); boite3d(B_MORT_X, y, B_MORT_Z, 0.9f, -0.2f, 0.4f, 0.55f, 0.03f, 0.4f, 0.03f, 0xff2c3438); }
	}
	if (!cine_actif) { sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff); sceGuDisable(GU_FOG);
		for (int i = 0; i < 4; i++) if (b_vivant(b_snip[i])) { float t = b_snip_t[i], k = t < 1.3f ? 1 : 0.35f + 0.25f * sinf(temps_scene * 3 + i * 2); Perso *q = b_snip[i]; b_eclat(q->x + sinf(q->a) * 0.6f, q->y + 1.52f, q->z + cosf(q->a) * 0.6f, 0.5f + 1.1f * k, (u32)(120 + 130 * k) << 24 | (t < 1.3f ? 0x90c0ff : 0xe0f0ff), dx, dz); }
		sceGuEnable(GU_FOG); sceGuDisable(GU_BLEND); }
	sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_LIGHTING);
}
static void b_faisceau(float ex, float ez, float dx, float dz) {   /* le trait rouge du fusil laser, du canon jusqu'à ce qu'il touche */
	float bx, by, bz; bouche(patrick, &bx, &by, &bz); by -= 0.03f; float c = cosf(tangage), fx = sinf(patrick->a) * c, fy = sinf(tangage), fz = cosf(patrick->a) * c, ox = patrick->x + pench_x, oy = patrick->y + oeil_h, oz = patrick->z + pench_z, L = 90, px, py, pz;
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q == patrick || q->etat == E_MORT || q->x > 4000) continue; float qx = q->x - ox, qz = q->z - oz, u = qx * fx + qz * fz, lat = fabsf(qx * fz - qz * fx); if (u > 1 && u < L && lat < 0.34f && fabsf(oy + fy * u - q->y - 0.9f) < 1.0f) L = u; }
	float a = 0.5f, b = L; if (!monde_vue_libre(ox, oy, oz, ox + fx * L, oy + fy * L, oz + fz * L) || oy + fy * L < monde_sol(ox + fx * L, oz + fz * L)) { for (int i = 0; i < 7; i++) { float m = (a + b) * 0.5f, x = ox + fx * m, y = oy + fy * m, z = oz + fz * m; if (y > monde_sol(x, z) && monde_vue_libre(ox, oy, oz, x, y, z)) a = m; else b = m; } L = a; }
	px = ox + fx * L; py = oy + fy * L; pz = oz + fz * L; (void)ex; (void)ez;
	ruban(bx, by, bz, px, py, pz, 0.006f, 0.004f + L * 0.0022f, 0x902020ff, dx, dz); float r = 0.035f + L * 0.0035f; sceGuDisable(GU_FOG); b_eclat(px - fx * 0.1f, py, pz - fz * 0.1f, r * 1.6f, 0xe03040ff, dx, dz); ruban(px - fx * 0.12f, py - r * 0.5f, pz - fz * 0.12f, px - fx * 0.12f, py + r * 0.5f, pz - fz * 0.12f, r * 0.5f, r * 0.5f, 0xffa0a0ff, dx, dz); sceGuEnable(GU_FOG);
}
static void b_marque(float x, float y, float z, const char *t) {   /* cible de la tâche : chevron rouge et distance */
	int sx, sy; if (!projeter(x, y, z, &sx, &sy) || sx < 10 || sx > 470 || sy < 62 || sy > 200) return; float dx = x - patrick->x, dz = z - patrick->z; char b[24];
	for (int k = 0; k < 6; k++) hud_rect(sx - 5 + k, sy - 8 + k, 11 - 2 * k, 1, 0xf03838f0); if (!t || visee_lunette()) return; sprintf(b, "%s%d m", t, (int)sqrtf(dx * dx + dz * dz)); hud_texte(sx, sy - 22, b, 1, 0xf0ffffff, 1);
}
static void b_hud(void) {
	if (cine_actif) return;
	for (int i = 0; i < 4; i++) if (b_vivant(b_snip[i])) b_marque(b_snip[i]->x, b_snip[i]->y + 2.5f, b_snip[i]->z, (i & 1) && b_vivant(b_snip[i - 1]) ? 0 : "");
	if (k12_etape == 2 && b_barrage && !b_barrage->detruit) { b_marque(b_barrage->x, b_barrage->y + 3.6f, b_barrage->z, ""); int sx, sy; if (dist_p(patrick) < 1 && projeter(b_barrage->x, b_barrage->y + 3.6f, b_barrage->z, &sx, &sy) && sy > 62 && sx > 40 && sx < 440) { hud_rect(sx - 26, sy + 1, 52, 4, 0x90000000); hud_rect(sx - 25, sy + 2, (int)(50 * (b_barrage->pv > 0 ? b_barrage->pv : 0) / 950.0f), 2, 0xff3838f0); } }
	for (int i = 0; i < b_nenn; i++) if (b_enn[i] && !b_enn[i]->detruit) b_marque(b_enn[i]->x, b_enn[i]->y + 3.4f, b_enn[i]->z, "");
	for (int i = 0, k = 0; i < 3; i++) if (b_vivant(b_serv[i])) b_marque(b_serv[i]->x, b_serv[i]->y + 2.5f, b_serv[i]->z, k++ ? 0 : "");   /* une seule distance : ils sont côte à côte */
	hud_degrade(350, 34, 122, 14, HUD_PANNEAU_H, HUD_PANNEAU_B); int w = (int)(62 * b_force); hud_texte(354, 34, "RDC", 1, 0xffe0a040, 0); hud_texte(469, 34, "M23", 1, 0xff5050f0, 2); hud_rect(380, 39, 62, 4, 0xff3838d0); hud_rect(380, 39, w, 4, 0xffe09030); hud_rect(380 + w, 37, 1, 8, 0xffffffff);   /* rapport de forces */
}
