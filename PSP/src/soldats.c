/* soldats.c : les personnages de la prairie dans les missions (27/12, demande de dev : « tu prends tous ces personnages de la prairie, ils vont être insérés dans mon jeu PSP,
   ils vont remplacer les autres M23 ; les terroristes aussi, ils feront équipe avec les M23 » ; « les FARDC de la prairie remplacent ceux du jeu »). Inclus par main.c.
   Un seul fichier, data/soldats.bin (outils/soldats_prairie/) : neuf allures, quatre distances, l'AK ou la machette bien en main, gestes communs aux deux camps.
   Revenir en arrière : enlever data/soldats.bin, les soldats d'avant reviennent (leurs fichiers restent dans data/). */
#define NB_ALLURES 9
#define SO_M23 3   /* allures 0 à 2 : FARDC (béret noir, béret bleu, casquette) ; 3 à 8 : M23 (béret rouge, béret vert, keffieh rouge, cagoule, keffieh, lunettes), un seul camp */
#define SO_GESTES 32
static Modele so[NB_ALLURES][3][4];                    /* allure, arme (0 fusil, 1 machette, 2 mains nues : mitrailleuse du pick-up), distance (près, moyen, loin, silhouette) */
static int so_ok; static u8 *so_bloc; static s8 so_bas[SO_GESTES]; static float so_vit[SO_GESTES];   /* so_vit : vitesse naturelle du geste (m/s), 0 s'il reste sur place */
static int so_coup[3], so_calme;                       /* trois coups de machette différents, au même rythme ; machette au repos */
static int so_moto, so_moto_c, so_mitr[2][2];          /* assis sur la Honda, jeté à terre avec elle ; derrière la mitrailleuse : [tournée sur le côté][elle tire] */
#define SO_MORT_GENOU 1.72f                            /* moment de la chute où il est à genoux : un soldat touché un genou à terre tombe à partir de là */

static int so_geste(const char *nom) { const Modele *m = &so[0][0][0]; for (int i = 0; i < m->nb_clips; i++) if (!strncmp(m->clips[i].nom, nom, 15)) return i; return -1; }
static u8 *so_lire_formes(u8 *q, TexPerso *t, int nt, PartiePeau *p, int np) {   /* textures puis morceaux, lus sur place */
	for (int i = 0; i < nt; i++) {
		const u16 *e = (const u16 *)q; t[i].w = e[0]; t[i].niv = e[2] > 5 ? 5 : e[2]; t[i].clut = (u32 *)(q + 16); q += 16 + 1024;
		for (int l = 0; l < e[2]; l++) { if (l < 5) t[i].px[l] = q; q += (e[0] >> l) * (e[0] >> l); }
	}
	for (int i = 0; i < np; i++) {
		const u16 *e = (const u16 *)(q + 8); memcpy(p[i].os, q, 8); p[i].nb_os = e[0]; p[i].poids = e[1]; p[i].nb_sommets = e[2]; p[i].nb_index = e[3]; p[i].tri = e[4]; p[i].tex = (s16)e[5]; q += 20;
		p[i].s = q; q += ((e[1] + 14) * e[2] + 3) & ~3; p[i].index = (u16 *)q; q += (2 * e[3] + 3) & ~3;
	}
	return q;
}
static u8 *so_lire_gestes(u8 *q, Clip *c, int ng, int no, float *vit) {
	for (int i = 0; i < ng; i++) { const u16 *e = (const u16 *)(q + 16); memcpy(c[i].nom, q, 16); c[i].nb = e[0]; c[i].ips = e[1]; c[i].boucle = e[2]; if (vit) vit[i] = e[3] * 0.001f; q += 24; c[i].m = (float *)q; q += 48 * no * c[i].nb; }
	return q;
}
static int soldats_charger(void) {
	FILE *f = fopen(contenu_chemin("data/soldats.bin"), "rb"); if (!f) return 0;
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET); so_bloc = memalign(16, n);
	if (!so_bloc || n < 96 || fread(so_bloc, 1, n, f) != (size_t)n || memcmp(so_bloc, "SOL1", 4)) { free(so_bloc); so_bloc = 0; fclose(f); return 0; }
	fclose(f); const u32 *h = (const u32 *)(so_bloc + 4); const int nt = h[0], np = h[1], na = h[2], ng = h[3], no = h[4]; float ech; memcpy(&ech, h + 5, 4);
	if (na != NB_ALLURES || ng > SO_GESTES) { free(so_bloc); so_bloc = 0; return 0; }
	const u8 *rang = so_bloc + 28; u8 *q = so_bloc + 96;
	TexPerso *t = calloc(nt, sizeof *t); PartiePeau *p = calloc(np, sizeof *p); Clip *c = calloc(ng, sizeof *c);
	q = so_lire_formes(q, t, nt, p, np);
	for (int a = 0; a < na; a++) {
		q += 20;
		for (int d = 0; d < 4; d++) {
			const int nb = *(const u32 *)q; q += 4; PartiePeau *l = calloc(nb, sizeof *l);
			for (int k = 0; k < nb; k++, q += 4) { const u16 *e = (const u16 *)q; l[k] = p[e[0]]; l[k].arme = e[1]; }
			PartiePeau *l2 = malloc(nb * sizeof *l2 + 1); memcpy(l2, l, nb * sizeof *l2);   /* mains nues : les mains du fusil sans le fusil */
			for (int k = 0; k < nb; k++) if (l2[k].arme && l2[k].nb_os == 1 && l2[k].os[0] == 1) l2[k].arme = 9;
			for (int w = 0; w < 3; w++) so[a][w][d] = (Modele){.nb_parties = nb, .nb_os = 54, .nb_clips = ng, .p = w == 2 ? l2 : l, .clips = c, .nb_tex = nt, .m3 = 1, .tex = t, .arme = w == 1 ? 2 : 1, .rang = rang, .os_clip = no, .ech = ech, .bas = so_bas};
		}
		for (int w = 0; w < 3; w++) { Modele *m = so[a][w]; m[0].proche = &m[0]; m[0].moyen = &m[1]; m[1].loin = &m[2]; m[2].loin = &m[3]; }
	}
	so_lire_gestes(q, c, ng, no, so_vit); free(p);
	static const char *const B[][2] = {{"arme", "bas_arme"}, {"marche", "bas_marche"}, {"tir", "bas_tir"}, {"recul", "bas_recul"}, {"touche", "bas_touche"}, {"m_arme", "m_bas_arme"}, {"m_calme", "m_bas_arme"}};
	memset(so_bas, -1, sizeof so_bas); for (unsigned i = 0; i < sizeof B / sizeof *B; i++) { int a = so_geste(B[i][0]), b = so_geste(B[i][1]); if (a >= 0) so_bas[a] = b; }
	const int r = so_geste("recul"); for (int a = 0; a < na; a++) for (int w = 0; w < 3; w++) for (int d = 0; d < 4; d++) so[a][w][d].recul = w ? -1 : r;
	mod_m23 = so[SO_M23][0][0]; mod_m23m = so[SO_M23][1][0]; mod_fardc = so[0][0][0]; fardc_ok = so_ok = 1; return 1;
}
static void soldats_gestes(void) {   /* mêmes gestes pour les deux camps */
	const ClipsSoldat f = {so_geste("arme"), so_geste("marche"), so_geste("course"), so_geste("tir"), so_geste("changer"), so_geste("touche"), so_geste("mort")};
	const ClipsSoldat m = {so_geste("m_arme"), so_geste("m_marche"), so_geste("m_course"), so_geste("m_coup"), so_geste("m_arme"), so_geste("m_touche"), so_geste("m_mort")};
	cs_m23 = cs_fardc = f; cs_m23m = m; so_coup[0] = m.tir; so_coup[1] = so_geste("m_coup2"); so_coup[2] = so_geste("m_coup3"); so_calme = so_geste("m_calme");
	so_moto = so_geste("moto"); so_moto_c = so_geste("moto_chute"); so_mitr[0][0] = so_geste("mitr"); so_mitr[0][1] = so_geste("mitr_tir"); so_mitr[1][0] = so_geste("mitr_p"); so_mitr[1][1] = so_geste("mitr_tir_p");
}
/* six allures du M23, distribuées comme un paquet de cartes : six combattants de suite sont tous différents */
static int so_carte(int *paquet, int *reste, int n) {
	if (*reste <= 0) { for (int i = 0; i < n; i++) paquet[i] = i; for (int i = n - 1; i > 0; i--) { int j = rand() % (i + 1), v = paquet[i]; paquet[i] = paquet[j]; paquet[j] = v; } *reste = n; }
	return paquet[--*reste];
}
static int so_allure_m23(void) { static int p[NB_ALLURES - SO_M23], r; return so_carte(p, &r, NB_ALLURES - SO_M23); }
static int so_allure_fardc(void) { static int p[SO_M23], r; return so_carte(p, &r, SO_M23); }

/* les mêmes mains, sans arme (oui) ou avec le fusil (non) */
static const Modele *so_mains(const Modele *m, int oui) { const int i = (int)(m - so[0][0]); return !so_ok || i < 0 || i >= NB_ALLURES * 12 ? m : &so[i / 12][oui ? 2 : 0][0]; }
static int so_mains_nues(const Modele *m) { const int i = (int)(m - so[0][0]); return i >= 0 && i < NB_ALLURES * 12 && i / 4 % 3 == 2; }

static Modele so_vis[SO_M23]; static int vis_ok;   /* les trois FARDC vus de tout près (visages.bin, plus bas) */
static int so_de_pres(const Modele *m) { return m >= so_vis && m < so_vis + SO_M23; }

/* pas accordés à la vitesse réelle (les pieds ne glissent plus), jambes tournées vers le sens de la marche, recul du tir qui s'amortit. Une fois par image, après les déplacements. */
static void soldat_rythme(Perso *p, float dt) {
	if (!p->m || !p->m->rang || p->x > 4000 || dt <= 0) return;
	if (so_de_pres(p->m)) { p->k_ax = p->x; p->k_az = p->z; p->k_tp = p->t; p->k_v = p->k_han = p->k_recul = 0; return; }   /* vu de tout près dans une scène : ses gestes sont réglés par la scène */
	if (!p->k_mont && p->etat != E_MORT && so_mains_nues(p->m)) p->m = so_mains(p->m, 0);   /* descendu du pick-up : il reprend son fusil */
	float dx = p->x - p->k_ax, dz = p->z - p->k_az, v = sqrtf(dx * dx + dz * dz) / dt, but = 0; p->k_ax = p->x; p->k_az = p->z;
	if (p->k_recul > 0) { p->k_recul -= 7.5f * dt; if (p->k_recul < 0) p->k_recul = 0; }
	if (v < 9) p->k_v += (v - p->k_v) * (dt * 9 > 1 ? 1 : dt * 9);
	const float vn = so_vit[p->clip]; float av = p->t - p->k_tp;
	if (vn > 0 && !p->k_mont && p->etat != E_MORT) {
		float cad = p->k_v / vn; cad = cad < 0.5f ? 0.5f : cad > 1.7f ? 1.7f : cad;
		if (v > 0.4f && v < 9) {
			but = ecart_angle(p->a, atan2f(dx, dz)); if (fabsf(but) > 1.85f) { cad = -cad; but -= but > 0 ? PI : -PI; }   /* il recule : les pas aussi */
			but = but > 1.15f ? 1.15f : but < -1.15f ? -1.15f : but;
		}
		if (av > 0 && av < 0.3f) { p->t = p->k_tp + av * cad; if (p->t < 0) p->t += clip_duree(p->m, p->clip); }
	}
	p->k_han += (but - p->k_han) * (dt * 9 > 1 ? 1 : dt * 9); if (fabsf(p->k_han) < 0.01f) p->k_han = 0;
	p->k_tp = p->t;
}

/* ---- 28/12 : les trois FARDC vus de tout près dans les scènes des missions 6 et 7 (data/visages.bin, outils/soldats_prairie/visage_cri.py). Le corps et sa tenue viennent de
   soldats.bin ; le fichier apporte une tête plus fine (la bouche s'ouvre, les paupières et les sourcils bougent, trois longueurs de larmes), des mains ouvertes et les deux gestes de la scène.
   Sans lui, l'ancien mwamba_fin.mkm sert comme avant. */
static u8 *vis_bloc;
static int visages_charger(void) {
	if (!so_ok || vis_ok) return vis_ok;
	FILE *f = fopen(contenu_chemin("data/visages.bin"), "rb"); if (!f) return 0;
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET); u8 *b = memalign(16, n);
	if (!b || n < 96 || fread(b, 1, n, f) != (size_t)n || memcmp(b, "VIS1", 4)) { free(b); fclose(f); return 0; }
	fclose(f); const u32 *h = (const u32 *)(b + 4); const int nt = h[0], np = h[1], nh = h[2], ng = h[3], no = h[4]; float ech; memcpy(&ech, h + 5, 4); if (nh != SO_M23) { free(b); return 0; }
	const Modele *s = &so[0][0][0]; TexPerso *t = calloc(s->nb_tex + nt, sizeof *t); PartiePeau *p = calloc(np, sizeof *p); Clip *c = calloc(ng, sizeof *c); static const s8 aucun[2] = {-1, -1};
	memcpy(t, s->tex, s->nb_tex * sizeof *t); u8 *q = so_lire_formes(b + 96, t + s->nb_tex, nt, p, np); int veste = 0; for (int k = 0; k < s->nb_parties; k++) if (s->p[k].arme == 1 && s->p[k].nb_os > 1) veste = s->p[k].tex;   /* la texture des mains */
	for (int i = 0; i < np; i++) p[i].tex = p[i].tex < 0 ? veste : p[i].tex + s->nb_tex;
	for (int a = 0; a < nh; a++) {
		const Modele *m = &so[a][0][0]; const int nb = *(const u32 *)(q + 16), tete = m->p[m->nb_parties - 1].tex; q += 20; PartiePeau *l = calloc(m->nb_parties + nb, sizeof *l); int k = 0;
		for (int i = 0; i < m->nb_parties; i++) if (!m->p[i].arme && m->p[i].tex != tete) l[k++] = m->p[i];   /* le corps du même soldat, sans sa tête, ses mains ni son arme */
		for (int i = 0; i < nb; i++, q += 4) { const u16 *e = (const u16 *)q; l[k] = p[e[0]]; l[k++].arme = e[1]; }
		so_vis[a] = (Modele){.nb_parties = k, .nb_os = 59, .nb_clips = ng, .p = l, .clips = c, .nb_tex = s->nb_tex + nt, .m3 = 1, .tex = t, .rang = b + 28, .os_clip = no, .ech = ech, .bas = aucun, .recul = -1};
	}
	so_lire_gestes(q, c, ng, no, 0); free(p); vis_bloc = b; sceKernelDcacheWritebackAll(); return vis_ok = 1;
}
static void visages_liberer(void) {   /* les autres missions n'en ont pas besoin */
	if (!vis_ok) return; vis_ok = 0; for (int a = 0; a < SO_M23; a++) free(so_vis[a].p); free(so_vis[0].tex); free(so_vis[0].clips); free(vis_bloc); vis_bloc = 0; memset(so_vis, 0, sizeof so_vis); perso_tex_oublier(); cl_cri = cl_sol = -1;
}
/* les larmes coulent : rien, puis de plus en plus bas */
static void visage_larmes(const Modele *m, float k) { if (vis_ok && so_de_pres(m)) so_vis[m - so_vis].arme = k < 0.1f ? 0 : k < 0.4f ? 5 : k < 0.75f ? 6 : 7; }
