/* machette.c : combattants du M23 à la machette (23/12, demande de dev). Inclus par main.c.
   Ils ne tirent pas : ils courent droit sur leur cible, lèvent le bras (0,4 s, on a le temps de reculer ou de tirer) et frappent à bout portant.
   Cible : Patrick, un soldat, ou un habitant ADULTE resté en arrière. Jamais un enfant, jamais un personnage dont l'histoire a besoin.
   Pas de sang projeté ni de gros plan. Revenir en arrière : enlever data/m23_machette*.mkm, tous les M23 reprennent leur fusil. */
#define MACH_COURSE 4.4f      /* m/s (Patrick court à 6, marche à 3,6) ; 24/12 : 5,2 -> 4,4 */
#define MACH_PORTEE 2.1f      /* distance où il commence son coup */
#define MACH_TOUCHE 2.5f      /* distance où le coup touche encore */
#define MACH_INSTANT 0.47f    /* moment du coup dans l'animation mach_coup (outils/clips_machette.py) */
#define MACH_DUREE 1.0f
#define MACH_DEGATS 20        /* sur Patrick et les soldats ; un habitant (40) tombe au premier coup */
#define MACH_HABITANT 26.0f   /* un habitant isolé est pris pour cible jusqu'à cette distance ; un habitant protégé : 8 m */

static void clips_machette(const Modele *m, ClipsSoldat *c) {
	c->arme = modele_clip(m, "mach_attente"); c->marche = modele_clip(m, "mach_marche"); c->course = modele_clip(m, "mach_course");
	c->tir = modele_clip(m, "mach_coup"); c->recharge = c->arme; c->touche = modele_clip(m, "HitReaction"); c->mort = modele_clip(m, "Death");
}
static void a_la_machette(Perso *p) {
	if (!p || !mod_m23m.nb_parties || p->k_mont) return;
	p->k_mach = 1; p->m = m23_modele(p, 1); p->clip = p->clip_ant = cs_m23m.arme; p->melange = 0;
}
static void au_fusil(Perso *p) {
	if (!p || !p->k_mach) return;
	p->k_mach = 0; p->m = m23_modele(p, 0); p->clip = p->clip_ant = cs_m23.arme; p->melange = 0;
}
static int mach_peut_viser(const Perso *q) {
	if (q->etat == E_MORT || q->x > 4000 || q->k_invuln || q->k_mont || q->k_terre > 0) return 0;
	if (q->type == T_FARDC) return 1;
	return q->type == T_CIVIL && !q->k_nom && (int)q->vit != 2 && (int)q->vit != 4;   /* 2 et 4 : enfants */
}
static float mach_d2(const Perso *p, const Perso *q) { return (q->x - p->x) * (q->x - p->x) + (q->z - p->z) * (q->z - p->z); }
static Perso *mach_cible(Perso *p, float dt) {
	p->k_ct -= dt;
	Perso *c = p->k_ci >= 0 && p->k_ci < nb_persos && mach_peut_viser(&persos[p->k_ci]) ? &persos[p->k_ci] : 0;
	if (p->k_ct > 0) return c ? c : patrick;
	p->k_ct = 0.5f + alea() * 0.3f; p->k_ci = -1;
	if (p->k_vise && mach_peut_viser(p->k_vise)) { p->k_ci = (int)(p->k_vise - persos); return p->k_vise; }
	float dm = patrick->etat == E_MORT ? 1e9f : mach_d2(p, patrick); c = patrick;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (!mach_peut_viser(q)) continue;
		float d2 = mach_d2(p, q), r = q->type == T_FARDC ? 50.0f : q->k_prot ? 8.0f : MACH_HABITANT;
		if (d2 < r * r && d2 < dm * 0.7f) { dm = d2; c = q; p->k_ci = i; }
	}
	return c;
}
static void mach_avancer(Perso *p, float v, float dt) {
	float ox = p->x, oz = p->z;
	p->x += sinf(p->a) * v * dt; p->z += cosf(p->a) * v * dt;
	for (int i = 0; i < nb_persos; i++) {   /* ils ne se marchent pas dessus */
		Perso *q = &persos[i]; if (q == p || q->type != T_M23 || q->etat == E_MORT) continue;
		float dx = p->x - q->x, dz = p->z - q->z, d2 = dx * dx + dz * dz;
		if (d2 < 2 && d2 > 0.0001f) { float d = sqrtf(d2), k = (1.42f - d) * 4 * dt / d; p->x += dx * k; p->z += dz * k; }
	}
	monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z);
	float mx = p->x - ox, mz = p->z - oz, but = v * dt * 0.35f;
	if (mx * mx + mz * mz < but * but) p->cote_t = 0.7f;   /* bloqué : il longe l'obstacle un instant */
}
static void mach_frapper(Perso *p, Perso *c) {
	float dx = c->x - p->x, dz = c->z - p->z, d = sqrtf(dx * dx + dz * dz) + 0.01f, rx = -cosf(patrick->a), rz = sinf(patrick->a);
	float dp = sqrtf(mach_d2(p, patrick)) + 0.1f, vol = 1 - dp / 40, pan = -((patrick->x - p->x) * rx + (patrick->z - p->z) * rz) / dp;
	if (vol > 0) son_jouer(SON_SWISH, vol * 0.8f, pan);
	if (d > MACH_TOUCHE || (dx * sinf(p->a) + dz * cosf(p->a)) / d < 0.5f || fabsf(c->y - p->y) > 1.6f) return;   /* esquivé */
	if (en_ligne) { def_frapper(p, c); return; }
	if (c == patrick) {
		if (patrick->k_invuln || patrick->etat == E_MORT) return;
		blesser(patrick, MACH_DEGATS, p->x, p->z); dernier_coup = 0; flash_rouge = 0.45f; if (secousse < 0.35f) secousse = 0.35f; son_jouer(SON_TOUCHE, 1, pan);
		return;
	}
	if (c->type == T_FARDC && camp.mission == 19 && !c->k_nom && COUPE_ACTIVE) {   /* 27/12, dev : dans la bataille d'ouverture, le M23 coupe les soldats anonymes */
		Perso av = *c; allie_touche(c, 999); if (c->etat == E_MORT && !c->k_coupe && dp < 45) { float ux = dx / d, uz = dz / d, h = alea(); if (h < 0.4f) couper_membre(c, &av, C_BRAS, ux, uz); else if (h < 0.7f) couper_tete(c, &av, ux, uz); else couper_corps(c, &av, ux, uz); }
	} else if (c->type == T_FARDC) allie_touche(c, MACH_DEGATS + 10); else blesser(c, 40, p->x, p->z);
	if (vol > 0) son_jouer(SON_IMPACT, vol * 0.6f, pan);
	if (c->type == T_CIVIL) {
		alerter(c->x, c->z, 14);   /* ceux qui voient la scène s'enfuient */
		if (c->etat == E_MORT && !c->k_prot && dp < 60 && patrick->etat != E_MORT) annoncer("Ils tuent ceux qui sont restés !", 3);
	}
}
static void maj_machette(Perso *p, float dt) {
	Perso *c = mach_cible(p, dt);
	float dx = c->x - p->x, dz = c->z - p->z, d = sqrtf(dx * dx + dz * dz);
	if (p->k_pause > 0) p->k_pause -= dt;
	if (p->k_coup > 0) {   /* coup en cours : il ne corrige sa direction que pendant qu'il lève le bras */
		float avant = p->k_coup; p->k_coup += dt;
		if (p->k_coup < 0.36f) tourner_vers(p, angle_vers(dx, dz), 5, dt);
		if (p->k_coup < MACH_INSTANT + 0.08f && d > 1.6f) mach_avancer(p, 1.6f, dt);
		if (avant < MACH_INSTANT && p->k_coup >= MACH_INSTANT) mach_frapper(p, c);
		if (p->k_coup >= MACH_DUREE) { p->k_coup = 0; p->k_pause = 0.6f + alea() * 0.7f; jouer(p, cs_m23m.arme); }
		return;
	}
	if (c->etat == E_MORT || cine_actif || (c == patrick && patrick->k_invuln)) { jouer(p, cs_m23m.arme); return; }
	if (c->type == T_CIVIL && d < 9 && (c->etat == E_CALME || c->etat == E_PEUR) && alea() < dt * 1.5f) {   /* l'habitant visé essaie de fuir */
		c->etat = E_PANIQUE; c->minuterie = 2.5f + alea() * 2; c->bx = c->x + dx / (d + 0.01f) * 40; c->bz = c->z + dz / (d + 0.01f) * 40;
	}
	if (d < MACH_PORTEE) {
		tourner_vers(p, angle_vers(dx, dz), 7, dt);
		if (p->k_pause <= 0) { p->k_coup = 0.001f; jouer(p, so_ok && !en_ligne ? so_coup[rand() % 3] : cs_m23m.tir); p->t = 0; } else jouer(p, cs_m23m.arme);
		return;
	}
	if (p->cote_t > 0) { p->cote_t -= dt; if (p->cote == 0) p->cote = alea() < 0.5f ? -1 : 1; p->a += p->cote * 2.6f * dt; if (p->cote_t <= 0 && alea() < 0.3f) p->cote = -p->cote; }
	else tourner_vers(p, angle_vers(dx, dz), 5, dt);
	mach_avancer(p, MACH_COURSE, dt); jouer(p, cs_m23m.course);
	if (c == patrick) {   /* on l'entend arriver : cri, puis pas de course à gauche ou à droite */
		if (d < 28 && !p->rafale) { p->rafale = 1; dire(VOIX_M23_ALERTE, p->x, p->z, 2.0f); }
		p->tir_cd -= dt;
		if (d < 16 && p->tir_cd <= 0) { p->tir_cd = 0.31f; son_jouer(SON_PAS0 + (rand() & 3), 0.9f * (1 - d / 18), -(dx * -cosf(patrick->a) + dz * sinf(patrick->a)) / -d); }
	}
}
