/* abris.c (inclus à la fin de monde.c) : 24/12, demande de dev : « positionner des trucs qui facilitent de se cacher », comme la voiture de la mission 01.
   Petits abris posés par une mission là où l'on se bat, des deux côtés : sacs de sable, muret de briques cassé, tronc couché, caisses.
   Hauteur de collision 1,25 m : Patrick s'y accroupit et se relève pour tirer (monde_couvert), les M23 s'y cachent (monde_abri, 1,2 m et plus) et tirent par-dessus.
   Une forme par type, construite une fois ; ensuite seulement une matrice par abri. Effacés avec les autres obstacles par monde_boites_reset(). */
#define MAX_ABRIS 26
#define AB_H 1.25f
typedef struct { int type; float x, y, z, a, pente; } AbriPose;
typedef struct { short mat; int n; SommetT *v; } AbGroupe;
typedef struct { AbGroupe g[3]; int ng; } AbForme;
static AbriPose abris[MAX_ABRIS];
static AbForme ab_formes[NB_ABRIS][2];   /* 0 : de près, 1 : de loin (au-delà de 32 m) */
static SommetT *ab_v; static int ab_n;
static const float AB_DEMI[NB_ABRIS][2] = {{1.75f, 0.36f}, {1.75f, 0.24f}, {2.3f, 0.55f}, {1.6f, 0.62f}, {0.42f, 0.26f}};   /* demi-longueur, demi-épaisseur */

static int ab_g; static u32 ab_alea(void) { ab_g = ab_g * 1103515245 + 12345; return (ab_g >> 8) & 0xffff; }
static float ab_f(void) { return ab_alea() / 65535.0f; }
static void ab_pt(const float *p, const float *n, u32 col, float tex, int plan) {
	float s = n[0] * 0.25f + n[1] * 0.80f + n[2] * 0.30f, k = 0.62f + 0.14f * (0.5f + 0.5f * n[1]) + 0.42f * (s > 0 ? s : 0), bas = p[1] < 0.35f ? 0.78f + 0.22f * (p[1] < 0 ? 0 : p[1] / 0.35f) : 1; k *= bas;
	int r = (col & 255) * k, g = (col >> 8 & 255) * k, b = (col >> 16 & 255) * k; if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255;
	float u = plan == 0 ? p[2] : p[0], v = plan == 1 ? p[2] : -p[1];
	ab_v[ab_n++] = (SommetT){u / tex, v / tex, 0xff000000 | b << 16 | g << 8 | r, p[0], p[1], p[2]};
}
/* quadrilatère a b c d vu du côté où il tourne en sens direct ; na, nc : normales des bords a-b et c-d (arrondi) */
static void ab_quad(const float *a, const float *b, const float *c, const float *d, const float *nab, const float *ncd, u32 col, float tex, int plan) {
	ab_pt(a, nab, col, tex, plan); ab_pt(b, nab, col, tex, plan); ab_pt(c, ncd, col, tex, plan);
	ab_pt(a, nab, col, tex, plan); ab_pt(c, ncd, col, tex, plan); ab_pt(d, ncd, col, tex, plan);
}
static void ab_pave(float x0_, float y0_, float z0_, float x1, float y1, float z1, u32 col, float tex) {
	float P[8][3]; for (int i = 0; i < 8; i++) { P[i][0] = i & 1 ? x1 : x0_; P[i][1] = i & 2 ? y1 : y0_; P[i][2] = i & 4 ? z1 : z0_; }
	static const int F[5][4] = {{4, 5, 7, 6}, {1, 0, 2, 3}, {5, 1, 3, 7}, {0, 4, 6, 2}, {6, 7, 3, 2}}; static const float N[5][3] = {{0, 0, 1}, {0, 0, -1}, {1, 0, 0}, {-1, 0, 0}, {0, 1, 0}}; static const int PL[5] = {2, 2, 0, 0, 1};
	for (int f = 0; f < 5; f++) ab_quad(P[F[f][0]], P[F[f][1]], P[F[f][2]], P[F[f][3]], N[f], N[f], col, tex, PL[f]);
}
/* sac de sable : un boudin aplati, plus fin aux deux bouts */
static void ab_sac(float cx, float cy, float cz, float dl, float h, float dp, float tourne, u32 col, int loin) {
	static const float S[6][2] = {{0.80f, 0.0f}, {1.0f, 0.42f}, {0.72f, 1.0f}, {-0.72f, 1.0f}, {-1.0f, 0.42f}, {-0.80f, 0.0f}};   /* profil : z, y */
	static const float NS_[6][3] = {{0, -0.4f, 0.9f}, {0, 0.2f, 1}, {0, 0.9f, 0.45f}, {0, 0.9f, -0.45f}, {0, 0.2f, -1}, {0, -0.4f, -0.9f}};
	float ct = cosf(tourne), st = sinf(tourne); int na = loin ? 2 : 4; static const float XA[4] = {-1, -0.72f, 0.72f, 1}, KA[4] = {0.62f, 1, 1, 0.62f};
	float R[4][6][3];
	for (int i = 0; i < na; i++) { float x = loin ? (i ? 1 : -1) : XA[i], k = loin ? 1 : KA[i]; for (int j = 0; j < 6; j++) { float lx = x * dl, lz = S[j][0] * dp * (0.45f + 0.55f * k), ly = (S[j][1] - 0.45f) * h * k + 0.45f * h; R[i][j][0] = cx + lx * ct + lz * st; R[i][j][1] = cy + ly; R[i][j][2] = cz - lx * st + lz * ct; } }
	for (int i = 0; i + 1 < na; i++) for (int j = 0; j < 5; j++) ab_quad(R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1], NS_[j], NS_[j + 1], col, 1.1f, j == 2 ? 1 : 2);
	for (int b = 0; b < 2; b++) { int i = b ? na - 1 : 0; float n[3] = {b ? ct : -ct, 0, b ? -st : st}; const float (*q)[3] = (const float (*)[3])R[i]; if (b) { ab_quad(q[0], q[5], q[4], q[1], n, n, col, 1.1f, 0); ab_quad(q[1], q[4], q[3], q[2], n, n, col, 1.1f, 0); } else { ab_quad(q[5], q[0], q[1], q[4], n, n, col, 1.1f, 0); ab_quad(q[4], q[1], q[2], q[3], n, n, col, 1.1f, 0); } }
}
static void ab_debut(void) { ab_v = malloc(sizeof(SommetT) * 4200); ab_n = 0; }
static void ab_fin(AbForme *f, int mat) {
	if (!ab_v) return; AbGroupe *g = &f->g[f->ng]; g->v = memalign(16, sizeof(SommetT) * ab_n); if (g->v) { memcpy(g->v, ab_v, sizeof(SommetT) * ab_n); sceKernelDcacheWritebackRange(g->v, sizeof(SommetT) * ab_n); g->mat = mat; g->n = ab_n; f->ng++; } free(ab_v); ab_v = 0;
}
static const u32 AB_SABLE[5] = {0xff84aac0, 0xff7ca2b8, 0xff8cb2c6, 0xff7498ae, 0xff80a0b0};
static void ab_batir(int type, int loin) {
	AbForme *f = &ab_formes[type][loin]; if (f->ng) return; ab_g = 77 + type * 131;
	if (type == AB_SACS) {
		ab_debut(); if (!ab_v) return;
		for (int r = 0; r < 4; r++) {
			float y = r * 0.31f, x0_ = -1.75f + (r & 1 ? 0.17f : 0) + r * 0.05f, x1 = 1.75f - (r & 1 ? 0.17f : 0) - r * 0.05f; int n = loin ? 1 : 5;
			for (int i = 0; i < n; i++) { float l = (x1 - x0_) / n; ab_sac(x0_ + l * (i + 0.5f), y - (r ? 0.02f : 0.12f), (ab_f() - 0.5f) * 0.07f, l * 0.52f, (r ? 0.36f : 0.45f), 0.36f - r * 0.02f, loin ? 0 : (ab_f() - 0.5f) * 0.12f, AB_SABLE[ab_alea() % 5], loin); }
		}
		if (!loin) { ab_sac(1.5f, -0.05f, 0.62f, 0.34f, 0.32f, 0.22f, 0.5f, AB_SABLE[1], 0); ab_sac(-1.75f, -0.05f, -0.5f, 0.34f, 0.32f, 0.22f, -0.4f, AB_SABLE[3], 0); }
		ab_fin(f, 3);
	} else if (type == AB_MURET) {
		static const float H[8] = {1.02f, 1.38f, 1.38f, 1.26f, 1.52f, 1.52f, 1.30f, 1.12f}; ab_debut(); if (!ab_v) return;
		for (int i = 0; i < 8; i++) { float l = 3.5f / 8, x = -1.75f + i * l; ab_pave(x, -0.5f, -0.17f, x + l, H[i], 0.17f, 0xfff0f0f0, 2.2f); }
		if (!loin) for (int k = 0; k < 9; k++) { float x = -1.9f + ab_f() * 3.8f, z = (k & 1 ? 1 : -1) * (0.3f + ab_f() * 0.45f), r = 0.07f + ab_f() * 0.10f; ab_pave(x - r * 1.3f, -0.06f, z - r, x + r * 1.3f, r * 1.1f, z + r, 0xffd8dce0, 2.2f); }
		ab_fin(f, 2);
	} else if (type == AB_TRONC) {
		int n = loin ? 6 : 10, m = loin ? 1 : 4; ab_debut(); if (!ab_v) return;
		for (int i = 0; i < m; i++) for (int j = 0; j < n; j++) {
			float P[4][3], N[2][3];
			for (int q = 0; q < 4; q++) { int a = i + (q == 1 || q == 2), b = j + (q >= 2); float t = a / (float)m, w = b * 6.2832f / n, r = 0.66f - 0.12f * t + 0.03f * sinf(b % n * 2.1f + a * 1.3f); P[q][0] = -2.3f + 4.6f * t; P[q][1] = 0.60f - 0.06f * t - cosf(w) * r; P[q][2] = sinf(w) * r + 0.10f * sinf(t * 3.0f); if (q == 0 || q == 3) { N[q == 3][0] = 0; N[q == 3][1] = -cosf(w); N[q == 3][2] = sinf(w); } }
			ab_quad(P[0], P[1], P[2], P[3], N[0], N[1], 0xff88a4bc, 1.0f, 2);
		}
		if (!loin) for (int k = 0; k < 3; k++) { float x = -1.1f + k * 1.15f, z = k == 1 ? -0.42f : 0.34f; ab_pave(x - 0.10f, 0.7f, z - 0.10f, x + 0.10f, 1.35f + 0.14f * k, z + 0.10f, 0xff7c98b0, 1.0f); }
		ab_fin(f, 9);
		ab_debut(); if (!ab_v) return;
		for (int e = 0; e < 2; e++) for (int j = 0; j < n; j++) {   /* bouts coupés : bois clair */
			float x = e ? 2.29f : -2.29f, r = e ? 0.52f : 0.64f, cy = e ? 0.54f : 0.60f, cz = e ? 0.10f * sinf(3.0f) : 0, w0 = j * 6.2832f / n, w1 = (j + 1) * 6.2832f / n, nn[3] = {e ? 1 : -1, 0, 0};
			float c[3] = {x, cy, cz}, a[3] = {x, cy - cosf(w0) * r, cz + sinf(w0) * r}, b[3] = {x, cy - cosf(w1) * r, cz + sinf(w1) * r};
			if (e) { ab_pt(c, nn, 0xffa8d0e8, 1, 0); ab_pt(b, nn, 0xff80a8c0, 1, 0); ab_pt(a, nn, 0xff80a8c0, 1, 0); } else { ab_pt(c, nn, 0xffa8d0e8, 1, 0); ab_pt(a, nn, 0xff80a8c0, 1, 0); ab_pt(b, nn, 0xff80a8c0, 1, 0); }
		}
		ab_fin(f, 4);
	} else if (type == AB_CAISSES) {
		ab_debut(); if (!ab_v) return;
		static const float C[3][5] = {{-1.6f, -0.60f, -0.42f, 0.62f, 1.28f}, {-0.38f, -0.50f, 0.80f, 0.55f, 0.92f}, {0.86f, -0.58f, 1.6f, 0.50f, 1.34f}};
		for (int k = 0; k < 3; k++) {
			const float *c = C[k]; ab_pave(c[0] + 0.03f, -0.1f, c[1] + 0.03f, c[2] - 0.03f, c[4] - 0.03f, c[3] - 0.03f, 0xffc8d4dc, 1.3f);
			if (loin) continue;
			for (int e = 0; e < 2; e++) { float x = e ? c[2] - 0.12f : c[0]; ab_pave(x, 0, c[1], x + 0.12f, c[4], c[3], 0xff98a8b4, 1.3f); }
			ab_pave(c[0], c[4] - 0.14f, c[1] - 0.01f, c[2], c[4] + 0.01f, c[3] + 0.01f, 0xffa8b8c4, 1.3f); ab_pave(c[0], 0, c[1] - 0.01f, c[2], 0.13f, c[3] + 0.01f, 0xff90a0ac, 1.3f);
		}
		ab_fin(f, 4);
		ab_debut(); if (!ab_v) return; for (int i = 0; i < 2; i++) ab_sac(0.2f, 0.90f + i * 0.21f, 0.02f, 0.50f - i * 0.05f, 0.24f, 0.34f, 0.1f * i, AB_SABLE[i], loin); ab_fin(f, 3);
	} else if (type == AB_MUNITIONS) {
		ab_debut(); if (!ab_v) return; ab_pave(-0.42f, 0, -0.24f, 0.42f, 0.34f, 0.24f, 0xff4c7060, 1.2f); ab_pave(-0.44f, 0.34f, -0.26f, 0.44f, 0.42f, 0.26f, 0xff587e6c, 1.2f);
		for (int e = -1; e <= 1; e += 2) ab_pave(e * 0.26f - 0.03f, 0, -0.265f, e * 0.26f + 0.03f, 0.425f, 0.265f, 0xff30483e, 1.2f);
		ab_fin(f, 4);
		ab_debut(); if (!ab_v) return; for (int i = 0; i < 5; i++) { float x = -0.30f + i * 0.12f; ab_pave(x, 0.42f, -0.05f, x + 0.05f, 0.62f, 0.12f, 0xff283038, 1); } ab_pave(-0.18f, 0.42f, 0.14f, 0.20f, 0.50f, 0.22f, 0xff48a0d0, 1); ab_fin(f, 0);   /* chargeurs debout, bande de cartouches */
	}
}
void monde_abri_poser(int type, float x, float z, float a) {
	if (nb_abris >= MAX_ABRIS || type < 0 || type >= NB_ABRIS) return;
	ab_batir(type, 0); ab_batir(type, 1);
	float l = AB_DEMI[type][0], c = cosf(a), s = sinf(a), g = monde_sol(x - c * l, z + s * l), d = monde_sol(x + c * l, z - s * l), m = monde_sol(x, z), y = (g + d) * 0.5f; if (m < y) y = m;
	abris[nb_abris++] = (AbriPose){type, x, y, z, a, atan2f(d - g, 2 * l)};
	monde_boite_ajouter(x, z, l, AB_DEMI[type][1], a, type == AB_MUNITIONS ? 0.45f : AB_H);
}
int monde_abri_pose(int i, float *x, float *z) { if (i < 0 || i >= nb_abris) return -1; *x = abris[i].x; *z = abris[i].z; return abris[i].type; }
void monde_abris_dessiner(float px, float pz, float dx, float dz) {
	if (!nb_abris) return;
	static const u8 MATS[5] = {3, 2, 9, 4, 0}; int pose = 0; float kk = monde_tan_h * 1.08f + 0.05f;
	for (int q = 0; q < 5; q++) for (int i = 0; i < nb_abris; i++) {
		AbriPose *p = &abris[i]; float ex = p->x - px, ez = p->z - pz, d2 = ex * ex + ez * ez, av = ex * dx + ez * dz; if (d2 > 110 * 110 || av < -3 || fabsf(ex * dz - ez * dx) > av * kk + 4) continue;
		AbForme *f = &ab_formes[p->type][d2 > 32 * 32];
		for (int g = 0; g < f->ng; g++) {
			if (f->g[g].mat != MATS[q]) continue;
			choisir_tex(MATS[q] <= nb_tex ? MATS[q] : 0);
			sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 t = {p->x, p->y, p->z}; sceGumTranslate(&t); sceGumRotateY(p->a); if (p->pente != 0) sceGumRotateZ(p->pente); sceGumUpdateMatrix(); pose = 1;
			sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, f->g[g].n, 0, f->g[g].v); monde_stat_tris += f->g[g].n / 3; monde_stat_appels++;
		}
	}
	if (pose) { sceGumLoadIdentity(); sceGumUpdateMatrix(); }
	choisir_tex(0); sceGuDisable(GU_TEXTURE_2D); tex_actuelle = -1;
}
void monde_abris_ombres(float px, float pz) {   /* ombre au pied (dans la passe des ombres) */
	for (int i = 0; i < nb_abris; i++) { AbriPose *p = &abris[i]; float ex = p->x - px, ez = p->z - pz, d2 = ex * ex + ez * ez; if (d2 < 45 * 45) monde_ombre_engin(p->x, p->z, p->a + 1.5708f, AB_DEMI[p->type][0], AB_DEMI[p->type][1] + 0.1f, p->type == AB_MUNITIONS ? 0.4f : 1.2f, monde_fondu(d2, 33, 45)); }
}
