/* coupe.c : la machette de Patrick coupe (23/12, demande de dev). Inclus par main.c.
   Premier coup : la main qui tient l'arme est coupée ; il est désarmé, il recule en saignant et tombe au bout de COUPE_AGONIE secondes.
   Deuxième coup (ou combattant déjà blessé) : le corps est coupé à la taille, le buste tombe à part.
   Seulement les combattants du M23, tous adultes : ni habitants, ni enfants, ni soldats alliés.
   Aucun modèle nouveau : les 54 os sont les mêmes pour tous les M23 ; les os « absents » sont ramenés au point de coupe (perso.c, modele_couper).
   Pour tout retirer : COUPE_ACTIVE à 0. */
#define COUPE_ACTIVE 1
#define COUPE_AGONIE 5.0f
#define OS_ENTRE(a, b) (((1ULL << ((b) - (a) + 1)) - 1) << (a))
#define OS_BRAS (OS_ENTRE(37, 53) | 1ULL << 1)
#define OS_MAIN (OS_ENTRE(38, 53) | 1ULL << 1)   /* main droite, doigts et arme */
#define OS_BAS OS_ENTRE(2, 10)                   /* bassin et jambes */
#define OS_HAUT (OS_ENTRE(11, 63) | 1ULL << 1)
#define OS_TOUS (~0ULL)   /* 54 à 58 : os du visage (visages.bin ; mâchoire et larmes de mwamba_fin.mkm) */
/* ce qu'on cache, l'os qui reste au bord de la coupe, le point de coupe et la direction du moignon (pose de repos, en m) */
typedef struct { Coupe c; float ax[3], r1, r2; } Bord;
static const Bord B_SANS_MAIN = {{OS_MAIN, 37, {-0.552f, 1.115f, 0.042f}}, {-0.74f, -0.57f, 0.35f}, 0.036f, 0.036f};
static const Bord B_MAIN = {{OS_TOUS & ~OS_MAIN, 38, {-0.552f, 1.115f, 0.042f}}, {0.74f, 0.57f, -0.35f}, 0.034f, 0.034f};
static const Bord B_SANS_BRAS = {{OS_BRAS, 36, {-0.365f, 1.26f, -0.045f}}, {-0.82f, -0.57f, 0.04f}, 0.045f, 0.045f};
static const Bord B_BRAS = {{OS_TOUS & ~OS_BRAS, 37, {-0.365f, 1.26f, -0.045f}}, {0.82f, 0.57f, -0.04f}, 0.045f, 0.045f};
static const Bord B_JAMBES = {{OS_HAUT, 2, {0, 1.03f, -0.015f}}, {0, 1, 0}, 0.16f, 0.115f};
static const Bord B_BUSTE = {{OS_BAS, 11, {0, 1.03f, -0.015f}}, {0, -1, 0}, 0.16f, 0.115f};

#define OS_TETE (1ULL << 34 | OS_ENTRE(54, 63))   /* tête et os du visage ; le cou (33) reste au corps */
static const Bord B_SANS_TETE = {{OS_TETE, 33, {0, 1.545f, -0.012f}}, {0, 1, 0}, 0.058f, 0.058f};
/* 26/12 : les habitants (hommes, 53 os) : la tête est l'os 33, le cou l'os 32 ; les modèles de femmes ont 85 os, jamais coupés */
static const Bord B_SANS_TETE_C = {{1ULL << 33, 32, {0, 1.565f, -0.005f}}, {0, 1, 0}, 0.055f, 0.055f};
static const Bord B_TETE_C = {{OS_TOUS & ~(1ULL << 33), 33, {0, 1.565f, -0.005f}}, {0, -1, 0}, 0.055f, 0.055f};
static const Bord B_TETE = {{OS_TOUS & ~OS_TETE, 34, {0, 1.545f, -0.012f}}, {0, -1, 0}, 0.058f, 0.058f};

typedef struct { int actif, buste, sans; const Bord *b; const Modele *m; int clip; float ct, acc, x, y, z, a, inc, vx, vy, vz, vinc, but, t; } Bout;   /* x, y, z : point de coupe dans le monde */
#define MAX_BOUTS 8
static Bout bouts[MAX_BOUTS]; static int bout_i;
typedef struct { float x, y, z, r; } Tache;
#define MAX_TACHES 64
static Tache taches[MAX_TACHES]; static int tache_i, nb_taches;

static void coupe_reset(void) { memset(bouts, 0, sizeof bouts); bout_i = tache_i = nb_taches = 0; }
static int est_sang(const Part *p) { return (p->c & 0xffff) < 0x4000 && (p->c & 0xff) >= 0x80; }
static void gicler(float x, float y, float z, float dx, float dz, int n, float v) {   /* jet de sang dans une direction */
	for (int i = 0, k = 0; i < MAX_PARTS && k < n; i++) if (parts[i].vie <= 0) {
		Part *p = &parts[i]; k++; float f = v * (0.4f + alea() * 0.7f);
		p->x = x; p->y = y; p->z = z; p->vx = dx * f + (alea() - 0.5f) * 0.9f; p->vz = dz * f + (alea() - 0.5f) * 0.9f; p->vy = 0.6f + alea() * 1.9f;
		p->vie = 0.7f + alea() * 0.5f; p->c = 0xff08089c;   /* 9c : reconnu au dessin (goutte fine) */
	}
}
static void tacher(float x, float z, float r) {
	Tache *t = &taches[tache_i]; tache_i = (tache_i + 1) % MAX_TACHES; if (nb_taches < MAX_TACHES) nb_taches++;
	t->x = x; t->z = z; t->y = monde_sol(x, z) + 0.05f + (tache_i & 7) * 0.002f; t->r = r;
}
static const Modele *coupe_modele(const Modele *m) { const Modele *q = m->proche ? m->proche : m; return q->moyen ? q->moyen : q; }
static void coupe_os(const Perso *p, int o, float *M) { modele_accroupir(p->k_mont ? 0 : p->acc); modele_hanches(p->k_han); modele_os(p->m, p->clip, p->t, p->clip_ant, p->t_ant, p->melange, o, M); modele_accroupir(0); modele_hanches(0); }
/* point de l'os o (pose de repos) -> monde */
static void coupe_point(const Perso *p, int o, const float *r, float *w) {
	float M[12], l[3]; coupe_os(p, o, M);
	for (int i = 0; i < 3; i++) l[i] = M[i * 4] * r[0] + M[i * 4 + 1] * r[1] + M[i * 4 + 2] * r[2] + M[i * 4 + 3];
	float s = sinf(p->a), c = cosf(p->a); w[0] = p->x + l[0] * c + l[2] * s; w[1] = p->y + l[1]; w[2] = p->z - l[0] * s + l[2] * c;
}
static const Bord *sans_tete(const Perso *p) { return p->type == T_CIVIL ? &B_SANS_TETE_C : &B_SANS_TETE; }
static const Bord *bord_bras(int coupe) { return coupe & C_BRAS ? &B_SANS_BRAS : coupe & C_MAIN ? &B_SANS_MAIN : 0; }
static Bout *detacher(const Perso *p, int quoi) {   /* p : le personnage juste avant le coup */
	Bout *q = &bouts[bout_i]; bout_i = (bout_i + 1) % MAX_BOUTS; memset(q, 0, sizeof *q);
	const Bord *b = quoi == C_CORPS ? &B_BUSTE : quoi == C_BRAS ? &B_BRAS : quoi == C_TETE ? (p->type == T_CIVIL ? &B_TETE_C : &B_TETE) : &B_MAIN; float w[3]; coupe_point(p, b->c.os, b->c.p, w);
	q->actif = 1; q->b = b; q->buste = quoi == C_CORPS; q->sans = p->k_coupe & (C_MAIN | C_BRAS); q->m = coupe_modele(p->m); q->clip = p->clip; q->ct = p->t; q->acc = p->k_mont ? 0 : p->acc; q->x = w[0]; q->y = w[1]; q->z = w[2]; q->a = p->a;
	return q;
}
static void couper_membre(Perso *q, const Perso *av, int quoi, float dx, float dz) {   /* dx, dz : direction du coup */
	Bout *m = detacher(av, quoi); q->k_coupe |= quoi; q->k_saigne = 0;
	m->vx = dx * 1.1f + dz * 0.9f; m->vz = dz * 1.1f - dx * 0.9f; m->vy = 2.2f; m->vinc = 5.0f;
	float M[12]; const int n = av->m && av->m->rang; const float ly = n ? av->k_mach ? 0.958f : 0 : av->k_mach ? 0.37f : 0.07f, lz = n ? av->k_mach ? 0.287f : 1 : av->k_mach ? 0.93f : 1.0f;   /* direction de l'arme dans son os (1) : elle finit à plat, pas plantée debout */
	modele_accroupir(m->acc);
	modele_os(m->m, m->clip, m->ct, m->clip, m->ct, 0, 1, M); modele_accroupir(0); m->but = atan2f(M[5] * ly + M[6] * lz, M[9] * ly + M[10] * lz); while (m->but < 0) m->but += PI;
	gicler(m->x, m->y, m->z, dx, dz, 40, 2.2f);
}
static void couper_main(Perso *q, const Perso *av, float dx, float dz) { couper_membre(q, av, C_MAIN, dx, dz); son_jouer(SON_CRI2, 0.9f, 0); }
static void couper_corps(Perso *q, const Perso *av, float dx, float dz) {
	Bout *m = detacher(av, C_CORPS); q->k_coupe |= C_CORPS; q->k_saigne = 0;
	int recule = dx * sinf(av->a) + dz * cosf(av->a) < 0;   /* frappé de face : le buste part en arrière */
	m->vx = dx * 1.0f; m->vz = dz * 1.0f; m->vy = 0.8f; m->but = recule ? -PI / 2 : PI / 2; m->vinc = recule ? -1.2f : 1.2f;
	gicler(m->x, m->y, m->z, dx, dz, 60, 2.0f); gicler(m->x, m->y, m->z, -dz, dx, 22, 1.6f); gicler(m->x, m->y, m->z, dz, -dx, 22, 1.6f);
}
static const float *couper_tete(Perso *q, const Perso *av, float dx, float dz) {   /* seulement dans la mort de Bahati (mission 7) */
	Bout *m = detacher(av, C_TETE); q->k_coupe |= C_TETE; q->k_saigne = 0;
	m->vx = dx * 0.9f + sinf(av->a) * 1.0f; m->vz = dz * 0.9f + cosf(av->a) * 1.0f; m->vy = 1.7f; m->vinc = 6.0f; m->but = 2 * PI - 0.3f;   /* elle finit le visage vers la caméra */
	gicler(m->x, m->y, m->z, dx, dz, 50, 2.0f); gicler(m->x, m->y, m->z, 0, 0, 40, 1.0f); son_jouer(SON_SWISH, 1, 0); son_jouer(SON_IMPACT, 1, 0); return &m->x;   /* x, y, z : la caméra la suit */
}
/* un M23 sans main : il ne se bat plus ; rend 1 tant qu'il est dans cet état */
static int coupe_agonie(Perso *p, float dt) {
	if (!(p->k_coupe & C_MAIN) || p->etat == E_MORT || p->etat == E_SCRIPT) return 0;
	p->k_saigne += dt;
	if (p->touche > 0 || p->k_saigne < 1.0f) { p->touche -= dt; jouer(p, cs_ennemi(p)->touche); return 1; }
	tourner_vers(p, angle_vers(p->x - patrick->x, p->z - patrick->z) + sinf(p->k_saigne * 2.2f) * 0.5f, 2.5f, dt);
	p->x += sinf(p->a) * 1.1f * dt; p->z += cosf(p->a) * 1.1f * dt; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z);
	jouer(p, cs_ennemi(p)->marche);
	if (p->k_saigne > COUPE_AGONIE) blesser(p, 999, p->x + sinf(p->a), p->z + cosf(p->a));
	return 1;
}
static void maj_coupe(float dt) {
	for (int i = 0; i < nb_persos; i++) {   /* le sang coule par saccades, de moins en moins fort */
		Perso *p = &persos[i]; if (!p->k_coupe || p->x > 4000) continue;
		if (p->etat == E_MORT || (p->k_coupe & C_CORPS)) p->k_saigne += dt;
		float av = p->k_saigne - dt; if (p->k_saigne > 7 || (int)(p->k_saigne * 3.2f) == (int)(av * 3.2f)) continue;
		const Bord *b = p->k_coupe & C_CORPS ? &B_JAMBES : p->k_coupe & C_TETE ? sans_tete(p) : bord_bras(p->k_coupe); float w[3]; coupe_point(p, b->c.os, b->c.p, w);
		float f = 1 - p->k_saigne / 7; gicler(w[0], w[1], w[2], sinf(p->a), cosf(p->a), (int)(5 + 10 * f), 0.4f + 0.9f * f);
	}
	for (int i = 0; i < MAX_BOUTS; i++) {
		Bout *q = &bouts[i]; if (!q->actif) continue;
		q->t += dt; float sol = monde_sol(q->x, q->z) + (q->buste ? 0.13f : q->b == &B_TETE || q->b == &B_TETE_C ? 0.07f : 0.05f);   /* tête : le menton descend plus bas que la coupe, et le sang est dessiné 5 cm au-dessus du sol */
		if (q->y > sol || q->vy > 0) {
			q->vy -= 9.0f * dt; q->x += q->vx * dt; q->y += q->vy * dt; q->z += q->vz * dt; q->inc += q->vinc * dt;
			if (q->y <= sol) { q->y = sol; if (q->vy < -2.5f) son_jouer(SON_PAS1, q->buste ? 0.9f : 0.4f, 0); q->vy = q->vy < -2.5f && !q->buste ? -q->vy * 0.25f : 0; q->vx *= 0.3f; q->vz *= 0.3f; tacher(q->x, q->z, q->buste ? 0.3f : 0.12f); }
		} else q->y = sol;
		if (q->buste || q->y <= sol + 0.01f) { float e = q->but - q->inc, k = (q->buste ? 5.0f : 9.0f) * dt; q->inc += e * (k > 1 ? 1 : k); }
		if (q->buste && q->t < 5 && (int)(q->t * 3) != (int)((q->t - dt) * 3)) gicler(q->x, q->y + 0.03f, q->z, -sinf(q->a) * q->but, -cosf(q->a) * q->but, 6, 0.8f * (1 - q->t / 5));
	}
	for (int i = 0; i < MAX_PARTS; i++) {   /* une goutte qui touche le sol y reste */
		Part *q = &parts[i]; if (q->vie <= 0 || q->vy > 0 || !est_sang(q)) continue;
		if (q->y < monde_sol(q->x, q->z) + 0.03f) { if ((rand() & 3) == 0) tacher(q->x, q->z, 0.03f + alea() * 0.08f); q->vie = 0; }
	}
}

/* ---- dessin */
static int coupe_du_perso(const Perso *p, Coupe *c) {   /* coupes à appliquer au dessin de ce personnage */
	int n = 0; if (p->k_coupe & C_CORPS) c[n++] = B_JAMBES.c; else if (bord_bras(p->k_coupe)) c[n++] = bord_bras(p->k_coupe)->c; if (n < 2 && (p->k_coupe & C_TETE)) c[n++] = sans_tete(p)->c; return n;
}
static void bord_dessiner(const Bord *b, const float *M) {   /* disque rouge un peu bombé qui ferme la coupe ; M : matrice de l'os, dans la matrice modèle en cours */
	float u[3], v[3], l; const float *a = b->ax; float h[3] = {fabsf(a[1]) > 0.9f ? 1 : 0, fabsf(a[1]) > 0.9f ? 0 : 1, 0};
	u[0] = a[1] * h[2] - a[2] * h[1]; u[1] = a[2] * h[0] - a[0] * h[2]; u[2] = a[0] * h[1] - a[1] * h[0]; l = sqrtf(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]); for (int i = 0; i < 3; i++) u[i] /= l;
	v[0] = a[1] * u[2] - a[2] * u[1]; v[1] = a[2] * u[0] - a[0] * u[2]; v[2] = a[0] * u[1] - a[1] * u[0];
	float ru = fabsf(u[0]) > 0.5f ? b->r1 : b->r2, rv = fabsf(u[0]) > 0.5f ? b->r2 : b->r1; SommetC *s = sceGuGetMemory(14 * sizeof(SommetC));
	for (int j = 0; j < 14; j++) {   /* éventail : centre puis 12 points */
		float p[3], w = (j - 1) * PI / 6, cu = j ? cosf(w) * ru : 0, cv = j ? sinf(w) * rv : 0, e = j ? 0.004f : b->r2 * 0.12f, k = j && (j & 1) ? 0.92f : 1;
		for (int i = 0; i < 3; i++) p[i] = b->c.p[i] + a[i] * e + (u[i] * cu + v[i] * cv) * k;
		s[j] = (SommetC){j ? 0xff050530 : 0xff0c0c5c, M[0] * p[0] + M[1] * p[1] + M[2] * p[2] + M[3], M[4] * p[0] + M[5] * p[1] + M[6] * p[2] + M[7], M[8] * p[0] + M[9] * p[1] + M[10] * p[2] + M[11]};
	}
	sceGuDrawArray(GU_TRIANGLE_FAN, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 14, 0, s);
}
static void coupe_dessiner(float ex, float ez) {   /* éclairage actif à l'entrée et à la sortie */
	sceGuDisable(GU_CULL_FACE);
	for (int i = 0; i < MAX_BOUTS; i++) {
		Bout *q = &bouts[i]; if (!q->actif || (q->x - ex) * (q->x - ex) + (q->z - ez) * (q->z - ez) > 45 * 45) continue;
		const Bord *b = q->b, *r = q->buste ? bord_bras(q->sans) : 0; Coupe c[2]; int n = 0; c[n++] = b->c; if (r) c[n++] = r->c;
		float M[12], l[3]; modele_accroupir(q->m->rang ? q->acc : 0); modele_os(q->m, q->clip, q->ct, q->clip, q->ct, 0, b->c.os, M);
		for (int k = 0; k < 3; k++) l[k] = -(M[k * 4] * b->c.p[0] + M[k * 4 + 1] * b->c.p[1] + M[k * 4 + 2] * b->c.p[2] + M[k * 4 + 3]);
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 t = {q->x, q->y, q->z}, o = {l[0], l[1], l[2]};
		sceGumTranslate(&t); sceGumRotateY(q->a); sceGumRotateX(q->inc); sceGumTranslate(&o); sceGumUpdateMatrix();
		modele_couper(c, n); modele_dessiner(q->m, q->clip, q->ct); modele_couper(0, 0);
		sceGuDisable(GU_LIGHTING); bord_dessiner(b, M);
		if (r) { modele_os(q->m, q->clip, q->ct, q->clip, q->ct, 0, r->c.os, M); bord_dessiner(r, M); }
		modele_accroupir(0);
		sceGuEnable(GU_LIGHTING);
	}
	sceGuDisable(GU_LIGHTING);
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i]; if (!p->k_coupe || p->x > 4000 || (p->x - ex) * (p->x - ex) + (p->z - ez) * (p->z - ez) > 45 * 45) continue;
		const Bord *b = p->k_coupe & C_CORPS ? &B_JAMBES : p->k_coupe & C_TETE ? sans_tete(p) : bord_bras(p->k_coupe); float M[12]; coupe_os(p, b->c.os, M);
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 t = {p->x, p->y, p->z}; sceGumTranslate(&t); sceGumRotateY(p->a); sceGumUpdateMatrix(); bord_dessiner(b, M);
	}
	sceGuEnable(GU_LIGHTING); sceGuEnable(GU_CULL_FACE);
}
static void taches_dessiner(float ex, float ez) {   /* gouttes au sol ; même état de dessin que les flaques */
	int n = 0; for (int i = 0; i < nb_taches; i++) if ((taches[i].x - ex) * (taches[i].x - ex) + (taches[i].z - ez) * (taches[i].z - ez) < 30 * 30) n++;
	if (!n) return;
	SommetC *v = sceGuGetMemory(18 * n * sizeof(SommetC)); int k = 0;
	for (int i = 0; i < nb_taches; i++) {
		Tache *t = &taches[i]; if ((t->x - ex) * (t->x - ex) + (t->z - ez) * (t->z - ez) >= 30 * 30) continue;
		float q[6][2]; for (int j = 0; j < 6; j++) { float w = j * PI / 3 + i, r = t->r * (0.75f + 0.5f * ((i * 7 + j * 5) % 6) / 5.0f); q[j][0] = t->x + cosf(w) * r; q[j][1] = t->z + sinf(w) * r; }
		for (int j = 0; j < 6; j++) { int h = (j + 1) % 6; v[k++] = (SommetC){0xd008085a, t->x, t->y, t->z}; v[k++] = (SommetC){0xd008085a, q[h][0], t->y, q[h][1]}; v[k++] = (SommetC){0xd008085a, q[j][0], t->y, q[j][1]}; }
	}
	sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v); sceGuEnable(GU_CULL_FACE);
}
