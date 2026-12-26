/* convoi.c (inclus par mission6.c) : 24/12, demande de dev : « 3 camions qui avancent, nous sommes dans le dernier », « ils ont leurs camions », « l'objectif est de nous empêcher d'aller vers l'objectif de la fuite ».
   Rôles des camions (Engin.role) : 1 les nôtres devant, 2 un camion du M23 qui poursuit, 3 un camion du M23 en travers de la route (barrage). */
static Engin *cv[2]; static int cm_lances, cm_dits; static float cm_pause;
static void convoi_modele(void) {   /* camion du M23 : le même, peint sable et rouille (palette copiée) */
#ifdef PS2
	if (cm23_ok || !camion_ok) return; modele_reveiller(&mod_camion); if (!mod_camion.nb_tex) return; mod_camion_m23 = mod_camion; static u32 clut[8][256] __attribute__((aligned(64))); TexPerso *t = malloc(mod_camion.nb_tex * sizeof *t); const TexPerso **q = malloc(mod_camion.nb_tex * sizeof *q); if (!t || !q) return;
	for (int i = 0; i < mod_camion.nb_tex; i++) { u32 *c = clut[i & 7]; if (!mod_camion.tx[i]) return; t[i] = *mod_camion.tx[i]; q[i] = &t[i];
		for (int k = 0; k < 256; k++) { u32 o = mod_camion.tx[i]->clut[k]; int r = o & 255, v = o >> 8 & 255, b = o >> 16 & 255, g = (r * 3 + v * 5 + b * 2) / 10; if (v >= r - 6 && v > b) { r = g * 150 / 100 + 26; v = g * 122 / 100 + 16; b = g * 78 / 100 + 8; if (r > 255) r = 255; if (v > 255) v = 255; } c[k] = (o & 0xff000000) | b << 16 | v << 8 | r; }
		sceKernelDcacheWritebackRange(c, 1024); t[i].clut = c; }
	mod_camion_m23.tx = q; cm23_ok = 1;
#else
	if (cm23_ok || !camion_ok || !mod_camion.nb_tex) return; mod_camion_m23 = mod_camion; TexPerso *t = malloc(mod_camion.nb_tex * sizeof *t); if (!t) return; memcpy(t, mod_camion.tex, mod_camion.nb_tex * sizeof *t);
	for (int i = 0; i < mod_camion.nb_tex; i++) { u32 *c = memalign(16, 1024); if (!c) return;
		for (int k = 0; k < 256; k++) { u32 o = mod_camion.tex[i].clut[k]; int r = o & 255, v = o >> 8 & 255, b = o >> 16 & 255, g = (r * 3 + v * 5 + b * 2) / 10; if (v >= r - 6 && v > b) { r = g * 150 / 100 + 26; v = g * 122 / 100 + 16; b = g * 78 / 100 + 8; if (r > 255) r = 255; if (v > 255) v = 255; } c[k] = (o & 0xff000000) | b << 16 | v << 8 | r; }
		sceKernelDcacheWritebackRange(c, 1024); t[i].clut = c; }
	mod_camion_m23.tex = t; cm23_ok = 1;
#endif
}
static float epave_voie(float s, float lat, float avant) {   /* voie libre : s'écarter de l'épave qui arrive */
	for (int i = 0; i < VO_EPAVES; i++) if (EPAVES[i][0] > s - 6 && EPAVES[i][0] < s + avant) return EPAVES[i][1] > 0 ? -2.0f : 2.0f; return lat;
}
static void convoi_rouler(Engin *e, float lat, float dt) {   /* pose le camion sur la route, à sa voie */
	float a, l0 = e->lat, d = lat - l0, m = 2.4f * dt; e->lat += d > m ? m : d < -m ? -m : d; e->s += e->v * dt; e->roue += e->v * dt / 3.45f;
	route_pos(e->s, e->lat, &e->x, &e->z, &a); float w = dt > 0 && e->v > 1 ? (e->lat - l0) / dt / e->v : 0; if (w > 0.35f) w = 0.35f; if (w < -0.35f) w = -0.35f;
	e->a += ecart_angle(e->a, a + w) * (dt * 5 > 1 ? 1 : dt * 5); e->y = monde_sol(e->x, e->z) + (e->v > 0.5f ? sinf(e->t * 11 + e->s) * 0.03f : 0); e->roul += (-w * 0.12f - e->roul) * (dt * 5 > 1 ? 1 : dt * 5);
}
static void convoi_vider(Engin *e) { int n = engin_num(e) + 1; for (int i = 0; i < nb_persos; i++) if (persos[i].k_mont == n && &persos[i] != patrick) { persos[i].k_mont = 0; k12_retirer(&persos[i]); } }
static void convoi_oter(Engin *e) { if (!e) return; convoi_vider(e); memset(e, 0, sizeof *e); }
static void convoi_creer(float s) {   /* deux camions devant nous : des enfants, des adultes, un soldat à l'arrière */
	static const struct { int mod; float x, z, h, l; int tenue; } P[2][5] = {
		{{2, -0.7f, -1.0f, 1.10f, 0.95f, -1}, {4, 0.1f, -0.8f, 0.82f, 0.92f, 5}, {2, 0.75f, -1.2f, 0.94f, 1.12f, 4}, {4, -0.2f, -1.8f, 1.02f, 0.94f, -1}, {1, 0.7f, -2.2f, 1, 1, -1}},
		{{4, -0.7f, -0.9f, 1.12f, 1.02f, 6}, {2, 0.1f, -0.9f, 0.80f, 0.90f, -1}, {4, 0.75f, -1.3f, 0.92f, 1.08f, -1}, {2, -0.3f, -1.9f, 1.06f, 0.90f, 3}, {0, -0.75f, -2.4f, 1, 1, -1}}};
	for (int k = 0; k < 2; k++) {
		Engin *e = cv[k] = k12_engin(EN_CAMION, 0, 0, 0); if (!e) continue; e->role = 1; e->s = s + 18 + k * 18; e->v = conv->v; route_pos(e->s, 0, &e->x, &e->z, &e->a); e->y = monde_sol(e->x, e->z);
		for (int i = 0; i < 5; i++) { Perso *p = k12_civil(P[k][i].mod, e->x, e->z, 0, 0); if (!p) continue; p->k_invuln = 1; monter(p, e, P[k][i].x, P[k][i].z); p->k_sfin = c_peur(p); p->k_h = p->k_l = 0; p->m = &mod_civ[(int)p->vit]; if (i < 4) enfant_habiller(p, P[k][i].tenue, P[k][i].h, P[k][i].l); }
		Perso *f = k12_fardc(e->x, e->z, 0, 0, 0); if (f) { f->k_invuln = 1; monter(f, e, 0.1f, -3.1f); f->k_sfin = cs_fardc.tir; }
	}
}
static void convoi_retirer(void) { for (int k = 0; k < 2; k++) { convoi_oter(cv[k]); cv[k] = 0; } }
static int cm_vivants(void) { int n = 0; for (int i = 0; i < MAX_ENGINS; i++) n += engins[i].actif && engins[i].role == 2 && !engins[i].detruit; return n; }
static void cm_retirer(void) { for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].role == 2) convoi_oter(&engins[i]); }
static void cm_creer(float s) {   /* un camion du M23 et ses tireurs */
	if (s < 2) s = 2; Engin *e = k12_engin(EN_CAMION, 0, 0, 0); if (!e) return; e->role = 2; e->pv = difficulte == 0 ? 420 : difficulte == 1 ? 560 : 700; e->s = s; e->v = conv->v; e->tir_cd = 3; e->chemin = -1; route_pos(s, 0, &e->x, &e->z, &e->a); e->y = monde_sol(e->x, e->z); cm_lances++;
	static const float P[3][2] = {{-0.7f, -1.1f}, {0.7f, -1.3f}, {0, -2.4f}}; for (int i = 0; i < 3; i++) { Perso *q = k12_m23(e->x, e->z, e->a, 0); if (q) { monter(q, e, P[i][0], P[i][1]); q->k_ma = 0; q->k_sfin = cs_m23.tir; } }
}
static void cm_detruire(Engin *e) {
	e->detruit = 1; e->v = 0; e->roul = 0.22f * (e->lat > 0 ? -1 : 1); convoi_vider(e); ennemi_explose = 1; exploser(e->x, e->y + 0.8f, e->z); ennemi_explose = 0; feu_ajouter(e->x, e->y + 1.0f, e->z, 1.3f, 2.6f); annoncer("Camion du M23 détruit", 2); cm_pause = 5; if (k12_volant && vo_pv > 0) { vo_pv += 6; if (vo_pv > 100) vo_pv = 100; }
}
static void cm_tirer(Engin *e, float dt) {
	if (cine_actif || (e->tir_cd -= dt) > 0) return; int n = engin_num(e) + 1; Perso *q = 0; int d0 = rand() % nb_persos;
	for (int i = 0; i < nb_persos && !q; i++) { Perso *p = &persos[(i + d0) % nb_persos]; if (p->k_mont == n && p->type == T_M23 && p->etat != E_MORT) q = p; } if (!q) { e->tir_cd = 2; return; }
	if (e->rafale <= 0) e->rafale = 3 + rand() % 3; e->rafale--; e->tir_cd = e->rafale > 0 ? 0.13f : (1.5f + alea() * 1.6f) * DIF->attente;
	float dx = patrick->x - e->x, dz = patrick->z - e->z, d = sqrtf(dx * dx + dz * dz), bx, by, bz, ex, ey, ez; if (d > 60) return; q->k_ma = angle_vers(dx, dz) - e->a; bouche(q, &bx, &by, &bz);
	if (alea() < 0.11f * DIF->precision) { blesser(patrick, 6 + rand() % 4, e->x, e->z); dernier_coup = 0; flash_rouge = 0.35f; ex = patrick->x; ey = patrick->y + 1.1f; ez = patrick->z; son_jouer(SON_TOUCHE, 0.7f, 0); }
	else { ex = patrick->x + (alea() - 0.5f) * 3.5f; ez = patrick->z + (alea() - 0.5f) * 3.5f; ey = patrick->y + alea() * 1.6f; if (alea() < 0.3f) impact(ex, monde_sol(ex, ez) + 0.05f, ez, 0); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); k12_trace_son(e->x, e->z, 1);
}
/* camion du M23 : il suit, remonte à notre hauteur, donne des coups de portière pour nous sortir de la route, puis se laisse distancer.
   ph : 0 suit, 1 remonte, 2 cogne ; un seul attaque à la fois */
static void cm_maj(Engin *e, int rang, int attaque, float dt) {
	int vol = k12_volant && !cine_actif; float moi = vol ? vo_s : conv->s, vm = vol ? vo_v : conv->v, ds = e->s - moi, but = -26 - rang * 11, voie = 0.7f * sinf(e->t * 0.6f + rang * 2), vmax = 17; e->pt += dt; if (e->choc > 0) e->choc -= dt;
	if (e->pv <= 0) { cm_detruire(e); return; }
	if (k12_volant && !cine_actif) {
		int obstacle = 0; for (int i = 0; i < VO_EPAVES; i++) if (EPAVES[i][0] > moi - 4 && EPAVES[i][0] < moi + 42) obstacle = 1; if (chemin_long(0) - moi < ACC_AVANT + 45) obstacle = 1;
		if (e->ph && obstacle && ds < 6) { e->ph = 0; e->pt = 1; }   /* il se range derrière nous avant une épave */
		if (e->ph == 0 && !attaque && !obstacle && e->pt > 5 && moi > m6_s0 + 60) { e->ph = 1; e->pt = 0; e->cote = vo_lat > 0 ? -1 : 1; if (!cm_dits) { cm_dits = 1; k12_dire_ensuite(R_F6_9); } }
		if (e->ph == 1) { but = -0.5f; voie = e->cote * 3.3f; if (fabsf(ds) < 3) { e->ph = 2; e->pt = 0; e->coups = 0; } else if (e->pt > 9) { e->ph = 0; e->pt = 0; } }
		if (e->ph == 2) { but = -0.3f; float u = fmodf(e->pt, 2.5f); voie = u < 1.5f ? vo_lat + e->cote * 3.2f : vo_lat; if (e->coups >= 4 || e->pt > 14) { e->ph = 0; e->pt = -3; } }
	}
	if (voie > 4.6f) voie = 4.6f; if (voie < -4.6f) voie = -4.6f; if (e->ph == 0) voie = epave_voie(e->s, voie, 24);
	float v = vm + (but - ds) * 0.55f; if (v < 0) v = 0; if (v > vmax) v = vmax; e->v += (v - e->v) * (dt * 2.2f > 1 ? 1 : dt * 2.2f); if (!k12_volant && ds > -12 && e->v > vm) e->v = vm;
	convoi_rouler(e, voie, dt); cm_tirer(e, dt); if (!k12_volant || cine_actif) return;
	ds = e->s - vo_s; float dl = e->lat - vo_lat;
	if (fabsf(ds) < 6.4f && fabsf(dl) < 2.45f) {
		if (fabsf(ds) > 5.2f && e->ph != 2) { if (ds < 0) { e->s = vo_s - 6.4f; if (e->v > vo_v) e->v = vo_v * 0.9f; } else { vo_s = e->s - 6.4f; vo_v *= 0.9f; } }   /* l'un derrière l'autre */
		else {
			float c = dl > 0 ? 1 : -1; if (e->choc <= 0) {
				float mienne = vo_rel * c * vo_v; e->choc = 0.9f; e->coups++; volant_degats((mienne > 0.8f ? 2.0f : 4.5f) * DIF->degats); e->pv -= mienne > 0.8f ? 190 : 70;   /* braquer vers lui : c'est lui qui prend */
				vo_rel -= c * 0.09f; e->lat += c * (mienne > 0.8f ? 1.1f : 0.5f); secousse = 0.6f; son_jouer(SON_BOUM, 0.45f, c * -0.5f); impact(vo_lat > e->lat ? conv->x : e->x, conv->y + 1.1f, conv->z, 0);
			}
			dl = e->lat - vo_lat; if (fabsf(dl) < 2.45f) { float r = (2.45f - fabsf(dl)) * 0.5f; vo_lat -= c * r; e->lat += c * r; }
		}
	}
	if (fabsf(e->lat) > 5.1f) { e->lat = e->lat > 0 ? 5.1f : -5.1f; e->pv -= 160; e->v *= 0.7f; secousse = 0.3f; son_jouer(SON_IMPACT, 0.7f, 0); }   /* dans le talus */
	for (int i = 0; i < VO_EPAVES; i++) if (fabsf(EPAVES[i][0] - e->s) < 4 && fabsf(EPAVES[i][1] - e->lat) < 1.9f && e->v > 4 && e->ph) e->pv = 0;
}
static void convoi_maj(float dt) {
	int vol = k12_volant && !cine_actif; float s = vol ? vo_s : conv->s, v0 = vol ? vo_v : conv->v; int att = 0, r = 0;
	if (conv->s >= 0) for (int k = 0; k < 2; k++) {   /* les nôtres : ils mènent ; si nous traînons, ils ralentissent sans s'arrêter avant 55 m */
		Engin *e = cv[k]; if (!e) continue; float ec = e->s - s, but = 20 + k * 18, v = v0 + (but - ec) * 0.45f, mini = k12_etape == 1 && camp.mission == 6 ? 0 : ec > 55 + k * 18 ? 0 : 5; if (cine_actif && v0 < 0.5f) { v = 0; mini = 0; } if (v < mini) v = mini; if (v > 15) v = 15;
		e->v += (v - e->v) * (dt * 1.8f > 1 ? 1 : dt * 1.8f); if (e->v < 0.05f) e->v = 0; if (k == 0 && cv[1] && cv[1]->s - e->s < 11 && e->v > cv[1]->v) e->v = cv[1]->v; convoi_rouler(e, epave_voie(e->s, 0.35f * sinf(e->t * 0.5f + k * 2), 26), dt);
	}
	for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].role == 2 && !engins[i].detruit && engins[i].ph) att = 1;
	for (int i = 0; i < MAX_ENGINS; i++) { Engin *e = &engins[i]; if (!e->actif || e->role != 2) continue;
		if (e->detruit) { if (e->s < s - 60) memset(e, 0, sizeof *e); continue; }
		cm_maj(e, r++, att, dt); if (e->ph) att = 1; }
	if (cm_pause > 0) cm_pause -= dt;
}
