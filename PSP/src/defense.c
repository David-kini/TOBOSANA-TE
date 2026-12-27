/* defense.c (inclus dans en_ligne.c) : défendre Goma à plusieurs contre le M23.
   La salle (salle.c) décide des vagues, des quartiers, de la santé et de la fin. Ici : le jeu du créateur fait marcher et tirer les M23 (def_hote) ;
   les autres téléphones les montrent tels qu'ils arrivent (def_suivre) ; et, pour tous, notre personnage, l'écran et les sons. */
#define DEFENSE (en_ligne && lv.d.mode == MODE_DEFENSE)
#define VOIES 160              /* cases de 2 m ; case i = x / 2 + 80 */
static const char *const DEF_NOM[DEF_QUARTIERS] = {"CENTRE", "NORD", "EST", "SUD", "OUEST"};
static Perso *li_m23; static u8 def_gen[DEF_PLACES], def_vus[DEF_PLACES], *def_voies, *def_dist[DEF_QUARTIERS];   /* def_dist : nombre de cases à marcher jusqu'au drapeau (255 : on n'y arrive pas) */
static int def_phase, def_vague, def_pris, def_etat, def_pv; static float def_boite_t;
typedef struct { int cible, vie; float vu, voir, coince, court; u8 tirs; } Tete;   /* ce qu'un M23 a en tête : joueur visé (-1 : aucun), temps avant de l'oublier, avant de regarder de nouveau, temps passé bloqué */
static Tete def_tete[DEF_PLACES]; static float def_groupe[DEF_QUARTIERS][3];   /* d'où arrive le groupe de la vague : x, z, numéro de vague */

static Perso *def_joueur(int k) { return k == lv.moi ? patrick : &li_autres[k]; }
static int def_debout_la(int k) { return lv.j[k].la && (k == lv.moi || lv.j[k].visible) && lv.f.etat[k] == J_DEBOUT && lv.f.pv[k] > 0; }

/* ---- chemins : calculés une fois à l'entrée, sur le téléphone du créateur */
static int def_ouvert(int c, int sens) { return (def_voies[c >> 1] >> ((c & 1) * 4 + sens)) & 1; }
static const int DEF_PAS[4] = {1, -1, VOIES, -VOIES};
static int def_case(float x, float z) { int i = (int)floorf(x * 0.5f + 0.5f) + 80, j = (int)floorf(z * 0.5f + 0.5f) + 80; i = i < 1 ? 1 : i > VOIES - 2 ? VOIES - 2 : i; j = j < 1 ? 1 : j > VOIES - 2 ? VOIES - 2 : j; return j * VOIES + i; }
static void def_fermer(void) { free(def_voies); def_voies = 0; for (int q = 0; q < DEF_QUARTIERS; q++) def_dist[q] = 0; }
static int def_chemins(void) {
	const int N = VOIES * VOIES; def_fermer(); def_voies = malloc(N / 2 + N * DEF_QUARTIERS); u16 *file = malloc(N * 2); FILE *f = fopen(contenu_data("data/goma_voies.bin"), "rb");
	int ok = def_voies && file && f && fread(def_voies, 1, N / 2, f) == (size_t)(N / 2); if (f) fclose(f);
	if (ok) for (int q = 0; q < DEF_QUARTIERS; q++) {
		u8 *d = def_dist[q] = def_voies + N / 2 + N * q; memset(d, 255, N); int a = 0, b = 0, c = def_case(DEF_LIEU[q][0], DEF_LIEU[q][1]); d[c] = 0; file[b++] = c;
		while (a < b) { c = file[a++]; if (d[c] >= 253) continue; for (int s = 0; s < 4; s++) if (def_ouvert(c, s)) { int v = c + DEF_PAS[s]; if (d[v] == 255) { d[v] = d[c] + 1; file[b++] = v; } } }
	}
	free(file); if (!ok) def_fermer();
	return ok;
}
static void def_abris(void) {   /* le même poste à chaque quartier, chez tous : sacs, caisses, muret et une boîte de munitions */
	static const int type[3] = {AB_SACS, AB_CAISSES, AB_MURET};
	for (int q = 0; q < DEF_QUARTIERS; q++) {
		for (int k = 0; k < 3; k++) { float a = q * 0.7f + k * 2.094f; monde_abri_poser(type[k], DEF_LIEU[q][0] + sinf(a) * 5.5f, DEF_LIEU[q][1] + cosf(a) * 5.5f, a); }
		monde_abri_poser(AB_MUNITIONS, DEF_LIEU[q][0], DEF_LIEU[q][1], q * 0.5f);
	}
}

/* ---- M23 : ce qui est commun à tous les téléphones */
static void def_naitre(Perso *p, const M23 *m) {   /* même tenue partout : elle dépend du numéro du combattant */
	int i = p - li_m23; memset(p, 0, sizeof *p); p->type = T_M23; int r = (m->gen * 37 + i * 61) % 100, t = 0; if (so_ok) p->k_tenue = (m->gen * 5 + i) % (NB_ALLURES - SO_M23); else if (nb_tenues) { while (t < nb_tenues - 1 && r >= TENUE_PART[t]) r -= TENUE_PART[t++]; p->k_tenue = t; }
	p->k_mach = m->mach && mod_m23m.nb_parties; p->m = m23_modele(p, p->k_mach); p->clip = p->clip_ant = cs_ennemi(p)->arme; p->pv = DEF_PV; p->etat = E_ALERTE; p->k_ci = -1; p->k_loin = 12 + (m->gen * 7 + i * 5) % 14; p->t = (i % 7) * 0.3f; def_gen[i] = m->gen;
}
static void def_tomber(Perso *p) { if (p->etat == E_MORT) return; p->etat = E_MORT; p->sang_t = 0; p->k_coup = 0; jouer(p, cs_ennemi(p)->mort); p->melange = 0.3f; }
static void def_balle(Perso *p, Perso *c, int touche) {   /* trait et bruit d'une balle du M23 p vers c (0 : tout droit) */
	float bx, by, bz, ex, ey, ez; bouche(p, &bx, &by, &bz); if (!p->m->rang) by -= 0.5f * p->acc;
	if (!c) { ex = p->x + sinf(p->a) * 50; ez = p->z + cosf(p->a) * 50; ey = p->y + 1; }
	else if (touche) { ex = c->x; ey = c->y + 1.2f - 0.4f * c->acc; ez = c->z; }
	else { ex = c->x + (alea() - 0.5f) * 4; ez = c->z + (alea() - 0.5f) * 4; ey = monde_sol(ex, ez) + 0.05f; if (alea() < 0.5f) impact(ex, ey, ez, 0); if (c == patrick && alea() < 0.3f) son_jouer(SON_IMPACT, 0.5f, 0); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff);
	float dx = p->x - patrick->x, dz = p->z - patrick->z, d = sqrtf(dx * dx + dz * dz), vol = 1.0f - d / 110.0f;
	if (vol > 0) son_jouer(d < 25 ? SON_TIR : SON_TIR_LOIN, vol * (d < 25 ? 0.55f : 0.9f), -(dx * -cosf(patrick->a) + dz * sinf(patrick->a)) / (d + 0.1f));
}
static int def_numero(const Perso *c) { return c == patrick ? lv.moi : (int)(c - li_autres); }
static void def_tir(Perso *p, Perso *c) {   /* une balle, décidée chez le créateur : mêmes chances pour tous les joueurs (réglage DIFFICILE de la campagne) */
	int k = def_numero(c); if (k < 0 || k >= SALLE_MAX) return;
	float dx = c->x - p->x, dz = c->z - p->z, chance = 0.36f * (1.0f - sqrtf(dx * dx + dz * dz) / 60.0f) * DIF->precision;
	if (k == lv.moi ? accroupi : c->acc > 0.5f) chance *= 0.62f;
	if (c->vit > 4.0f) chance *= 0.5f; else if (c->vit > 0.5f) chance *= 0.8f;
	if (chance < 0.04f) chance = 0.04f;
	int touche = alea() < chance; if (touche) lan_blesser(k, (int)((7 + rand() % 6) * DIF->degats + 0.5f));
	def_tete[p - li_m23].tirs++; def_balle(p, c, touche);
}
static void def_frapper(Perso *p, Perso *c) { (void)p; int k = def_numero(c); if (k >= 0 && k < SALLE_MAX) lan_blesser(k, (int)(MACH_DEGATS * DIF->degats)); }

/* ---- créateur : apparition, marche et combat */
static int def_vu(float x, float y, float z, float proche) {   /* un joueur debout est-il près de ce point, ou le voit-il ? */
	for (int k = 0; k < SALLE_MAX; k++) if (def_debout_la(k)) { Perso *c = def_joueur(k); float dx = c->x - x, dz = c->z - z, d2 = dx * dx + dz * dz; if (d2 < proche * proche || (d2 < 90 * 90 && monde_vue_libre(c->x, c->y + 1.6f, c->z, x, y + 1.4f, z))) return 1; }
	return 0;
}
static int def_placer(Perso *p, int q) {   /* à 50-75 m de marche du quartier, hors de la vue des joueurs ; trois sur quatre avec leur groupe */
	const u8 *d = def_dist[q]; float *g = def_groupe[q]; int groupe = g[2] == lv.f.vague && alea() < 0.75f;
	for (int e = 0; e < 25; e++) {
		int c = groupe && e < 15 ? def_case(g[0] + (alea() - 0.5f) * 14, g[1] + (alea() - 0.5f) * 14) : (1 + rand() % (VOIES - 2)) * VOIES + 1 + rand() % (VOIES - 2);
		if (d[c] < (groupe ? 20 : 25) || d[c] > 38) continue;
		float x = (c % VOIES - 80) * 2, z = (c / VOIES - 80) * 2; if (!sol_libre(x, z, 0.5f) || def_vu(x, monde_sol(x, z), z, e < 20 ? 28 : 18)) continue;
		p->x = p->ox = x; p->z = p->oz = z; p->y = monde_sol(x, z); p->a = angle_vers(DEF_LIEU[q][0] - x, DEF_LIEU[q][1] - z); if (g[2] != lv.f.vague) { g[0] = x; g[1] = z; g[2] = lv.f.vague; }
		return 1;
	}
	return 0;
}
static void def_marcher(Perso *p, int i, int q, float dt) {   /* vers le quartier, par les rues */
	Tete *t = &def_tete[i]; float fx = DEF_LIEU[q][0] - p->x, fz = DEF_LIEU[q][1] - p->z, df = sqrtf(fx * fx + fz * fz); const ClipsSoldat *cs = cs_ennemi(p);
	p->abri = 0; p->k_couv = 0;
	if (df < 5 + i % 5 * 1.4f) { m23_posture(p, p->k_mach ? 0 : 0.8f, dt); tourner_vers(p, angle_vers(-fx, -fz) + sinf(temps_scene * 0.5f + i), 1.5f, dt); jouer(p, cs->arme); t->coince = 0; return; }   /* il occupe la place et surveille */
	const u8 *d = def_dist[q]; int c = def_case(p->x, p->z), pas = t->court > 0 ? 1 : 3; if (t->court > 0) t->court -= dt;
	if (d[c] == 255) { int m = -1; for (int b = -2; b <= 2; b++) for (int a = -2; a <= 2; a++) { int v = c + b * VOIES + a; if (v > 0 && v < VOIES * VOIES && d[v] < 255 && (m < 0 || d[v] < d[m])) m = v; } if (m >= 0) c = m; }   /* collé à un mur : la case voisine */
	else for (int k = 0; k < pas && d[c]; k++) { int m = c; for (int s = 0; s < 4; s++) { int v = def_ouvert(c, (s + i) & 3) ? c + DEF_PAS[(s + i) & 3] : c; if (d[v] < d[m]) m = v; } c = m; }
	float tx = (c % VOIES - 80) * 2 - p->x, tz = (c / VOIES - 80) * 2 - p->z, ox = p->x, oz = p->z, v = p->k_mach ? 4.2f : df > 18 ? M23_COURSE : M23_MARCHE;
	m23_posture(p, 0, dt); tourner_vers(p, angle_vers(tx, tz), 6, dt); m23_pas(p, sinf(p->a) * v, cosf(p->a) * v, dt); jouer(p, v > 3 ? cs->course : cs->marche);
	float mx = p->x - ox, mz = p->z - oz; if (mx * mx + mz * mz < v * v * dt * dt * 0.12f) { t->coince += dt; if (t->court <= 0) t->court = 1.2f; } else if (t->coince > 0) t->coince -= dt * 0.5f;
	if (t->coince > 5 && !def_vu(p->x, p->y, p->z, 15) && def_placer(p, q)) t->coince = 0;   /* vraiment bloqué et personne ne le voit : il repart d'ailleurs */
}
static void def_penser(Perso *p, int i, const M23 *m, float dt) {
	Tete *t = &def_tete[i];
	if (m->pv < t->vie) {   /* touché : il réagit et se tourne vers le joueur le plus proche */
		t->vie = m->pv; int k2 = -1; float dm = 75 * 75; for (int k = 0; k < SALLE_MAX; k++) if (def_debout_la(k)) { Perso *c = def_joueur(k); float d2 = (c->x - p->x) * (c->x - p->x) + (c->z - p->z) * (c->z - p->z); if (d2 < dm) { dm = d2; k2 = k; } }
		if (p->k_ferme <= 0) { p->touche = p->k_mach ? 0.3f : 0.45f; p->k_coup = 0; p->k_ferme = 1.3f; } p->k_avance = 0; if (p->k_couv && p->k_cache <= 0) p->k_cache = 1.3f; if (k2 >= 0) { t->cible = k2; t->vu = 4; }
	}
	t->voir -= dt; if (t->vu > 0) t->vu -= dt;
	if (t->voir <= 0) {
		t->voir = 0.45f + alea() * 0.2f; int k2 = -1; float dm = 48 * 48;
		for (int k = 0; k < SALLE_MAX; k++) if (def_debout_la(k)) { Perso *c = def_joueur(k); float d2 = (c->x - p->x) * (c->x - p->x) + (c->z - p->z) * (c->z - p->z) - (k == t->cible ? 60 : 0); if (d2 < dm && (d2 < 36 || monde_vue_libre(p->x, p->y + 1.5f, p->z, c->x, c->y + 1.5f - 0.55f * (k == lv.moi ? accroupi : c->acc), c->z))) { dm = d2; k2 = k; } }
		if (k2 >= 0) { t->cible = k2; t->vu = 3.5f; }
	}
	if (t->cible >= 0 && (t->vu <= 0 || !def_debout_la(t->cible))) { t->cible = -1; p->abri = 0; p->k_couv = 0; p->k_coup = 0; }
	if (t->cible >= 0) { p->k_ct = 1; p->k_ci = t->cible == lv.moi ? -1 : (int)(&li_autres[t->cible] - persos); maj_m23(p, dt); }   /* même combat que dans la campagne : abris, rafales, machette */
	else {
		p->t += dt; if (p->k_ferme > 0) p->k_ferme -= dt;
		if (p->touche > 0) { p->touche -= dt; jouer(p, cs_ennemi(p)->touche); } else def_marcher(p, i, m->cible < DEF_QUARTIERS ? m->cible : 0, dt);
	}
	for (int k = 0; k < DEF_PLACES; k++) {   /* ils ne se marchent pas dessus */
		Perso *q = &li_m23[k]; if (q == p || q->x > 4000 || q->etat == E_MORT) continue;
		float dx = p->x - q->x, dz = p->z - q->z, d2 = dx * dx + dz * dz; if (d2 < 1.2f && d2 > 0.0001f) { float d = sqrtf(d2), r = (1.1f - d) * 3 * dt / d; p->x += dx * r; p->z += dz * r; monde_pousser(&p->x, &p->z, 0.4f); }
	}
}
static void def_hote(float dt) {
	M23 m[DEF_PLACES]; lan_m23_lire(m, DEF_PLACES); int place = 0;
	for (int i = 0; i < DEF_PLACES; i++) {
		Perso *p = &li_m23[i];
		if (m[i].etat == M23_LIBRE) { p->x = 5000; continue; }
		if (m[i].etat == M23_A_PLACER) {
			if (def_gen[i] != m[i].gen || p->x > 4000) { p->x = 5000; if (place) continue; place = 1; Perso n; def_naitre(p, &m[i]); n = *p; if (!def_placer(&n, m[i].cible < DEF_QUARTIERS ? m[i].cible : 0)) { p->x = 5000; continue; } *p = n; def_tete[i] = (Tete){-1, DEF_PV, 0, alea() * 0.5f, 0, 0, 0}; }
			m[i].etat = M23_VIVANT;
		} else if (m[i].etat == M23_MORT) { def_tomber(p); p->t += dt; if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; } continue; }
		if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
		def_penser(p, i, &m[i], dt); const ClipsSoldat *cs = cs_ennemi(p);
		m[i].x = p->x; m[i].z = p->z; m[i].a = p->a; m[i].acc = p->acc > 0.5f; m[i].tirs = def_tete[i].tirs;
		m[i].anim = p->clip == cs->marche ? 1 : p->clip == cs->course ? 2 : p->clip == cs->tir ? 3 : p->clip == cs->touche ? 4 : 0;
	}
	lan_m23_poser(m, DEF_PLACES);
}
static void def_suivre(float dt) {   /* les autres téléphones */
	for (int i = 0; i < DEF_PLACES; i++) {
		Perso *p = &li_m23[i]; const M23 *m = &lv.m[i]; if (m->etat == M23_LIBRE) { p->x = 5000; continue; }
		int neuf = p->x > 4000 || def_gen[i] != m->gen; if (neuf) { def_naitre(p, m); def_vus[i] = m->tirs; }
		p->x = m->x; p->z = m->z; p->a = m->a; float h = monde_sol(p->x, p->z), r = dt * 12 > 1 ? 1 : dt * 12; p->y = neuf ? h : p->y + (h - p->y) * r; p->t += dt; if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
		if (m->etat == M23_MORT) { def_tomber(p); if (neuf) { p->t = 9; p->melange = 0; } continue; }
		m23_posture(p, m->acc ? 0.9f : 0, dt); const ClipsSoldat *cs = cs_ennemi(p); jouer(p, m->anim == 1 ? cs->marche : m->anim == 2 ? cs->course : m->anim == 3 ? cs->tir : m->anim == 4 ? cs->touche : cs->arme);
		if (p->tir_cd > 0) p->tir_cd -= dt;
		u8 n = m->tirs - def_vus[i]; if (n > 6) { def_vus[i] = m->tirs; n = 0; }
		if (n && p->tir_cd <= 0) {   /* vers le joueur qu'il a devant lui */
			def_vus[i]++; p->tir_cd = 0.1f; Perso *c = 0; float mieux = 0.9f; for (int k = 0; k < SALLE_MAX; k++) if (def_debout_la(k)) { Perso *q = def_joueur(k); float dx = q->x - p->x, dz = q->z - p->z, d = sqrtf(dx * dx + dz * dz) + 0.01f, u = (dx * sinf(p->a) + dz * cosf(p->a)) / d; if (d < 65 && u > mieux) { mieux = u; c = q; } }
			def_balle(p, c, 0);
		}
	}
}

/* ---- notre personnage */
static void def_depart(int q, int tout) {   /* debout près du drapeau du quartier q */
	Perso *p = patrick; float a = lv.moi * 1.57f + 0.8f; p->x = DEF_LIEU[q][0] + sinf(a) * 2.5f; p->z = DEF_LIEU[q][1] + cosf(a) * 2.5f; monde_pousser(&p->x, &p->z, 0.5f); p->y = monde_sol(p->x, p->z); p->a = a; p->vit = 0;
	ligne_relever(); if (tout) { munitions = 30; reserve = 150; } else if (reserve < 90) reserve = 90;
	cam_x = p->x; cam_z = p->z; cam_y = p->y + 1.6f;
}
static int def_quartier_sur(void) { int q = 0; for (int k = 0; k < DEF_QUARTIERS; k++) if (lv.f.tenue[k] > lv.f.tenue[q]) q = k; return q; }
static void defense_maj(float dt) {
	const DefVue *f = &lv.f; int moi = lv.moi;
	if (f->phase != def_phase) {
		if (f->phase == F_PREPARATION) { def_depart(0, 1); def_pris = 0; for (int q = 0; q < DEF_QUARTIERS; q++) def_groupe[q][2] = 0; }
		if (f->phase == F_VICTOIRE) son_jouer(SON_RECHARGE, 0.8f, 0);
		def_phase = f->phase; def_vague = 0;
	}
	if (f->phase == F_COMBAT && f->vague != def_vague) { if (def_vague) { reserve += 60; if (reserve > 999) reserve = 999; } def_vague = f->vague; }
	if (f->pv[moi] < def_pv && f->etat[moi] != J_ATTEND) { flash_rouge = 0.35f; son_jouer(SON_TOUCHE, 0.8f, 0); }
	def_pv = f->pv[moi]; patrick->pv = f->pv[moi]; dernier_coup = 0; if (f->etat[moi] == J_DEBOUT) patrick->sang_t = 0;
	if (f->etat[moi] != J_DEBOUT && patrick->etat != E_MORT) ligne_tomber();
	if (f->etat[moi] == J_DEBOUT && patrick->etat == E_MORT) { if (def_etat == J_ATTEND) def_depart(def_quartier_sur(), 0); else ligne_relever(); }
	def_etat = f->etat[moi]; if (patrick->etat == E_MORT) patrick->t += dt * 0.4f;
	for (int q = 0; q < DEF_QUARTIERS; q++) { static char t[64]; int b = 1 << q; if ((f->pris & b) && !(def_pris & b)) { snprintf(t, sizeof t, "Le M23 prend le quartier %s !", DEF_NOM[q]); annoncer(t, 3); } }
	{ static int tenus[DEF_QUARTIERS]; for (int q = 0; q < DEF_QUARTIERS; q++) { if (tenus[q] > 0 && !f->tenue[q] && f->phase == F_COMBAT) { static char t[64]; snprintf(t, sizeof t, "Le quartier %s est tombé.", DEF_NOM[q]); annoncer(t, 4); son_jouer(SON_TIR_LOIN, 0.9f, 0); } tenus[q] = f->tenue[q]; } }
	def_pris = f->pris;
	if (def_boite_t > 0) def_boite_t -= dt;
	if (reserve < 120 && def_boite_t <= 0 && patrick->etat != E_MORT) for (int q = 0; q < DEF_QUARTIERS; q++) if (f->tenue[q] > 0) { float dx = patrick->x - DEF_LIEU[q][0], dz = patrick->z - DEF_LIEU[q][1]; if (dx * dx + dz * dz < 1.9f * 1.9f) { reserve = 150; def_boite_t = 20; son_jouer(SON_RECHARGE, 0.8f, 0); annoncer("Munitions reprises dans la boîte", 2); } }
	nb_joueurs = lv.nb; if (lv.hote) def_hote(dt); else def_suivre(dt);
}

/* ---- écran */
static void def_carte(void) {   /* carte carrée en bas à gauche : nord en haut */
	const DefVue *f = &lv.f; const float K = 68 / 270.0f; const int X = 8, Y = 196, C = 34;
	hud_rect(X - 1, Y - 1, 70, 70, 0x90d0d0c8); hud_rect(X, Y, 68, 68, 0xd0202418);
	#define CX(x) (X + C + (x) * K)
	#define CZ(z) (Y + C + (z) * K)
	hud_rect(X, (int)CZ(10) - 1, 68, 3, 0x40ffffff); hud_rect(X, (int)CZ(-70), 68, 2, 0x28ffffff); hud_rect(X, (int)CZ(89), 68, 2, 0x28ffffff); hud_rect((int)CX(40), Y, 2, 68, 0x28ffffff); hud_rect((int)CX(-40), Y, 2, 68, 0x28ffffff);   /* grandes rues */
	for (int q = 0; q < DEF_QUARTIERS; q++) { int t = f->tenue[q], p = f->pris >> q & 1; u32 c = !t ? 0xff505050 : p && (int)(temps_scene * 4) % 2 ? 0xffffffff : t < 40 ? 0xff3040ff : t < 80 ? 0xff40b0ff : 0xff70c060; hud_rect((int)CX(DEF_LIEU[q][0]) - 4, (int)CZ(DEF_LIEU[q][1]) - 4, 9, 9, 0xff000000); hud_rect((int)CX(DEF_LIEU[q][0]) - 3, (int)CZ(DEF_LIEU[q][1]) - 3, 7, 7, c); }
	for (int i = 0; i < DEF_PLACES; i++) if (li_m23[i].x < 4000 && li_m23[i].etat != E_MORT) hud_rect((int)CX(li_m23[i].x) - 1, (int)CZ(li_m23[i].z) - 1, 3, 3, 0xff3030ff);
	for (int k = 0; k < SALLE_MAX; k++) if (k != lv.moi && lv.j[k].visible) hud_disque(CX(li_autres[k].x), CZ(li_autres[k].z), 2.6f, f->etat[k] == J_DEBOUT ? 0xff90ffb0 : 0xff40b0ff, f->etat[k] == J_DEBOUT ? 0xff90ffb0 : 0xff40b0ff);
	radar_pointe(CX(patrick->x), CZ(patrick->z), PI - patrick->a, 0, 5, 0xff000000); radar_pointe(CX(patrick->x), CZ(patrick->z), PI - patrick->a, 0, 3.8f, 0xff80e8ff);
	#undef CX
	#undef CZ
}
static int def_rep_n, def_rep[12][2];   /* repères déjà écrits dans cette image : le suivant se décale pour rester lisible */
static int def_rep_libre(int x, int y) { for (int e = 0; e < 5; e++) for (int i = 0; i < def_rep_n; i++) if (abs(def_rep[i][0] - x) < 90 && abs(def_rep[i][1] - y) < 24) y = def_rep[i][1] + 24; if (def_rep_n < 12) { def_rep[def_rep_n][0] = x; def_rep[def_rep_n++][1] = y; } return y; }
static void def_repere(float x, float y, float z, const char *nom, u32 c) {   /* losange, nom et distance ; hors de l'écran : pointe sur le bord */
	int sx, sy; float dx = x - patrick->x, dz = z - patrick->z; char b[48]; sprintf(b, "%s %d m", nom, (int)sqrtf(dx * dx + dz * dz));
	if (projeter(x, y, z, &sx, &sy) && sx > 40 && sx < 440) { sy -= 34; if (sy < 62) sy = 62; if (sy > 180) sy = 180;   /* au-dessus du viseur, pour ne pas cacher les ennemis */ sy = def_rep_libre(sx, sy); radar_pointe(sx, sy, 0, 1, 7, 0xe0000000); radar_pointe(sx, sy, 0, 1, 5, c); hud_texte(sx, sy + 7, b, 1, c, 1); return; }
	float e = ecart_angle(patrick->a, angle_vers(dx, dz)); int g = e > 0, py = def_rep_libre(g ? 14 : 466, 110); radar_pointe(g ? 14 : 466, py, g ? -PI / 2 : PI / 2, 0, 9, 0xe0000000); radar_pointe(g ? 14 : 466, py, g ? -PI / 2 : PI / 2, 0, 7, c); hud_texte(g ? 26 : 454, py - 7, b, 1, c, g ? 0 : 2);
}
static void defense_hud(int visee) {
	const DefVue *f = &lv.f; int moi = lv.moi, s = (int)lv.reste + 1; char b[128]; def_rep_n = 0; hud_sante(); if (patrick->etat != E_MORT) hud_arme(visee);
	def_carte();
	/* haut : vague, M23 restants, quartiers */
	hud_rect(164, 4, 206, 45, 0x98101010); hud_rect(164, 4, 206, 1, ORANGE);
	if (f->phase == F_COMBAT) { sprintf(b, "VAGUE %d / %d", f->vague, DEF_VAGUES); hud_texte(171, 7, b, 1, 0xffffffff, 0); sprintf(b, "M23 : %d", f->restants); hud_texte(363, 7, b, 1, 0xff7080ff, 2); }
	else hud_texte(267, 7, "DÉFENSE DE GOMA", 1, ORANGE, 1);
	for (int q = 0; q < DEF_QUARTIERS; q++) {
		int x = 167 + q * 40, t = f->tenue[q], p = f->pris >> q & 1; u32 c = !t ? 0xff606060 : t < 40 ? 0xff3040ff : t < 80 ? 0xff40b0ff : 0xff70c060;
		if (p && (int)(temps_scene * 4) % 2) hud_rect(x, 22, 40, 25, 0xc02020c0);
		hud_texte(x + 20, 23, DEF_NOM[q], 1, t ? 0xffffffff : 0xff707070, 1); hud_rect(x + 3, 39, 34, 5, 0xff000000); hud_rect(x + 4, 40, 32 * t / 100, 3, c);
	}
	if (f->phase == F_COMBAT) {   /* quartier à secourir : celui qui tombe, sinon celui vers lequel marche le plus de M23 */
		int n[DEF_QUARTIERS] = {0}, m = -1; for (int i = 0; i < DEF_PLACES; i++) if (lv.m[i].etat == M23_VIVANT && lv.m[i].cible < DEF_QUARTIERS) n[lv.m[i].cible]++;
		for (int q = 0; q < DEF_QUARTIERS; q++) if (f->tenue[q] && (f->pris >> q & 1)) { def_repere(DEF_LIEU[q][0], monde_sol(DEF_LIEU[q][0], DEF_LIEU[q][1]) + 3.2f, DEF_LIEU[q][1], DEF_NOM[q], 0xff5060ff); m = -2; }
		if (m != -2) { for (int q = 0; q < DEF_QUARTIERS; q++) if (f->tenue[q] && n[q] && (m < 0 || n[q] > n[m])) m = q; if (m >= 0) def_repere(DEF_LIEU[m][0], monde_sol(DEF_LIEU[m][0], DEF_LIEU[m][1]) + 3.2f, DEF_LIEU[m][1], DEF_NOM[m], 0xff4cb0e8); }
	}
	/* droite : les joueurs et leurs éliminations */
	for (int k = 0, y = 26; k < SALLE_MAX; k++) if (lv.j[k].la) { hud_rect(380, y - 1, 92, 13, 0x80101010); { char c[SALLE_NOM]; strcpy(c, lv.j[k].nom); while (hud_largeur(c, 1) > 62 && c[0]) c[strlen(c) - 1] = 0; hud_texte(384, y - 1, c, 1, f->etat[k] == J_DEBOUT ? (k == moi ? 0xffffffff : 0xff90d8b0) : 0xff5060ff, 0); } sprintf(b, "%d", f->elim[k]); hud_texte(468, y - 1, b, 1, 0xffffffff, 2); y += 14; }
	for (int k = 0; k < SALLE_MAX; k++) if (k != moi && lv.j[k].visible && f->etat[k] == J_TERRE) {   /* ami à terre */
		Perso *p = &li_autres[k]; float dx = p->x - patrick->x, dz = p->z - patrick->z; def_repere(p->x, p->y + 1.0f, p->z, "À RELEVER", 0xff40c0ff);
		if (f->etat[moi] == J_DEBOUT && dx * dx + dz * dz < 2.6f * 2.6f) { hud_rect(160, 196, 160, 26, 0xb0101010); sprintf(b, "Vous relevez %s", lv.j[k].nom); hud_texte(240, 197, b, 1, 0xffffffff, 1); hud_rect(170, 213, 140, 5, 0xff000000); hud_rect(170, 213, 140 * f->soin[k] / 100, 5, 0xff70c060); }
	}
	const char *t = 0, *u = 0; u32 c = 0xffffffff; char bt[48];
	int tenus = 0; for (int q = 0; q < DEF_QUARTIERS; q++) tenus += f->tenue[q] > 0;
	if (f->phase == F_ATTENTE) { t = "EN ATTENTE D'UN AMI"; u = lv.hote ? "Même Wi-Fi, puis : JOUER EN LIGNE, « Défense de ... »" : "Il faut au moins deux joueurs."; }
	else if (f->phase == F_PREPARATION) { sprintf(bt, "LE M23 ARRIVE DANS %d", s); t = bt; u = "Tenez les 5 quartiers. Un quartier tombé est perdu."; }
	else if (f->phase == F_VICTOIRE || f->phase == F_DEFAITE) { int v = f->phase == F_VICTOIRE; t = v ? "GOMA EST DÉFENDUE" : "GOMA EST TOMBÉE"; c = v ? 0xff90d8b0 : 0xff6070ff; sprintf(b, "Quartiers tenus : %d / 5   Vague %d   Nouvelle bataille dans %d", tenus, f->vague, s); u = b; }
	else if (f->etat[moi] == J_TERRE) { t = "À TERRE"; c = 0xff6070ff; if (f->soin[moi]) u = "Un ami vous relève..."; else { sprintf(b, "Un ami peut vous relever : %d s", f->delai[moi]); u = b; } }
	else if (f->etat[moi] == J_ATTEND) { t = "HORS DE COMBAT"; c = 0xff6070ff; u = "Vous revenez à la prochaine vague."; }
	else if (lv.reste > 0) { sprintf(bt, "VAGUE %d DANS %d", f->vague + 1, s); t = bt; }
	if (t && !li_menu) { int y = message_t > 0 ? 80 : 58; hud_rect(80, y, 320, u ? 50 : 30, 0xa0101010); hud_rect(80, y, 320, 1, c); hud_texte(240, y + 4, t, 2, c, 1); if (u) hud_texte(240, y + 32, u, 1, 0xffe0e0e0, 1); }   /* sous le message du moment */
	sprintf(b, lv.ping < 0 || lv.hote ? "%.0f i/s" : "%.0f i/s   %.0f ms   %d %%", ips_lisse, lv.ping, lv.pertes); hud_texte(472, 10, b, 1, 0xc0ffffff, 2);
}
static int defense_entrer(void) {   /* après nouvelle_partie : la place des M23, les postes, les chemins */
	li_m23 = &persos[nb_persos]; for (int i = 0; i < DEF_PLACES; i++) { Perso *p = &persos[nb_persos++]; M23 m = {.gen = 0}; def_naitre(p, &m); p->x = 5000; }
	memset(def_vus, 0, sizeof def_vus); memset(def_groupe, 0, sizeof def_groupe); def_phase = -1; def_vague = def_pris = 0; def_etat = J_DEBOUT; def_pv = 100; def_boite_t = 0; def_abris(); def_depart(0, 1);
	#ifndef TEST_LIGNE
	if (!lv.hote) return 1;
	#endif
	return def_chemins();
}
#ifdef TEST_LIGNE   /* essai (TEST_LIGNE=3) : le pilote court vers le quartier attaqué, relève ses amis et tire sur ce qu'il voit ; journal dans ms0:/ligne.txt */
static void defense_pilote(SceCtrlData *pad, float dt) {
	static float t, bloque, vx, vz, detour, sens; static int s_ant, im, vag, ph = -1; static float pire; t += dt; im++; if (dt > pire) pire = dt; const DefVue *f = &lv.f;
	if ((int)t / 5 != s_ant || f->phase != ph || f->vague != vag) {
		s_ant = (int)t / 5; ph = f->phase; vag = f->vague; FILE *g = fopen("ms0:/ligne.txt", "a"); int n = 0, tir = 0, m23c = 0; for (int i = 0; i < DEF_PLACES; i++) if (li_m23[i].x < 4000 && li_m23[i].etat != E_MORT) { n++; tir += li_m23[i].clip == cs_ennemi(&li_m23[i])->tir; m23c += li_m23[i].acc > 0.5f; }
		if (g) { fprintf(g, "%5.0f s moi=%d ph=%d v=%d reste=%d vifs=%d tirent=%d acc=%d q=%d/%d/%d/%d/%d", t, lv.moi, ph, vag, f->restants, n, tir, m23c, f->tenue[0], f->tenue[1], f->tenue[2], f->tenue[3], f->tenue[4]); for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].la) fprintf(g, " j%d:%d/%d/%d", k, f->pv[k], f->etat[k], f->elim[k]); fprintf(g, " bal=%d+%d ips=%.0f pire=%.0fms ping=%.0f pertes=%d (%.0f %.0f)\n", munitions, reserve, ips_lisse, pire * 1000, lv.ping, lv.pertes, patrick->x, patrick->z); fclose(g); } pire = 0;
	}
	if (lv.hote && f->phase == F_COMBAT) { static int fait; static float tc; tc += dt; if (fait < 2 && tc > (fait ? 40 : 14)) lan_blesser(fait ? 0 : 1, 200), fait++; }   /* chacun tombe une fois : l'autre doit le relever */
	if (f->phase != F_COMBAT || patrick->etat == E_MORT) return;
	Perso *q = 0; float dm = 42 * 42; for (int i = 0; i < DEF_PLACES; i++) { Perso *p = &li_m23[i]; if (p->x > 4000 || p->etat == E_MORT) continue; float dx = p->x - patrick->x, dz = p->z - patrick->z, d2 = dx * dx + dz * dz; if (d2 < dm && monde_vue_libre(patrick->x, patrick->y + oeil_h, patrick->z, p->x, p->y + 1.2f - 0.4f * p->acc, p->z)) { dm = d2; q = p; } }
	int ami = -1; for (int k = 0; k < SALLE_MAX; k++) if (k != lv.moi && lv.j[k].visible && f->etat[k] == J_TERRE) ami = k;
	if (q && !(ami >= 0 && dm > 20 * 20)) {
		float dx = q->x - patrick->x, dz = q->z - patrick->z, but = angle_vers(dx, dz) + 0.015f * sinf(t * 3), h = atan2f(q->y + 1.15f - 0.45f * q->acc - patrick->y - oeil_h, sqrtf(dx * dx + dz * dz));
		pad->Buttons |= PSP_CTRL_LTRIGGER; tourner_vers(patrick, but, 3, dt); tangage += (h - tangage) * 0.2f; if (fabsf(ecart_angle(patrick->a, but)) < 0.06f && fmodf(t, 1.0f) < 0.65f) pad->Buttons |= PSP_CTRL_RTRIGGER; pad->Lx = sinf(t * 1.3f + lv.moi * 2) > 0 ? 190 : 66; return;
	}
	int but_q = -1, n[DEF_QUARTIERS] = {0}; for (int i = 0; i < DEF_PLACES; i++) if (lv.m[i].etat == M23_VIVANT && lv.m[i].cible < DEF_QUARTIERS) n[lv.m[i].cible]++;
	for (int k = 0; k < DEF_QUARTIERS; k++) if (f->tenue[k] && n[k]) if (but_q < 0 || ((lv.moi & 1) ? n[k] > n[but_q] : n[k] >= n[but_q])) but_q = k;
	float but; if (ami >= 0) { Perso *a = &li_autres[ami]; float dx = a->x - patrick->x, dz = a->z - patrick->z; if (dx * dx + dz * dz < 4) return; but = angle_vers(dx, dz); if (dx * dx + dz * dz > 30 * 30) { int m = 0; float dd = 1e9f; for (int k = 0; k < DEF_QUARTIERS; k++) { float u = a->x - DEF_LIEU[k][0], v = a->z - DEF_LIEU[k][1]; if (u * u + v * v < dd) { dd = u * u + v * v; m = k; } } but_q = m; ami = -1; } }
	if (ami < 0) {
		if (but_q < 0 || !def_voies) return;
		const u8 *d = def_dist[but_q]; int c = def_case(patrick->x, patrick->z); if (d[c] < 3) return;
		for (int k = 0; k < 3; k++) { int m = c; for (int s = 0; s < 4; s++) if (def_ouvert(c, s) && d[c + DEF_PAS[s]] < d[m]) m = c + DEF_PAS[s]; c = m; }
		but = angle_vers((c % VOIES - 80) * 2 - patrick->x, (c / VOIES - 80) * 2 - patrick->z);
	}
	float av = sqrtf((patrick->x - vx) * (patrick->x - vx) + (patrick->z - vz) * (patrick->z - vz)); vx = patrick->x; vz = patrick->z; if (av < dt) bloque += dt; else bloque = 0;
	if (bloque > 0.5f) { bloque = 0; detour = 0.9f; sens = alea() < 0.5f ? 1.3f : -1.3f; } if (detour > 0) { detour -= dt; but += sens; }
	tourner_vers(patrick, but, 5, dt); pad->Ly = 0;
}
#endif
