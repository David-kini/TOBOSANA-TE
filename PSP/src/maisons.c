/* maisons.c (inclus à la fin de monde.c) : 24/12, maisons où l'on entre (demande de dev : « certaines maisons accessibles, d'autres vides »).
   Au chargement, quelques maisons pleines de la carte sont remplacées, à la même place et de la même couleur, par une maison creuse :
   murs, porte ouverte, deux fenêtres, toit, sol. Les unes sont meublées (habitées), les autres vides et abandonnées. Les autres maisons ne changent pas.
   La carte .mkw n'est pas modifiée : rien à reconstruire, et le retour en arrière est monde_maisons_ouvrir(0, ...) .
   Les murs sont des boîtes de collision fines ; l'appui de fenêtre (1 m) sert de couvert et laisse tirer dehors. */
#define MA_T 0.22f        /* épaisseur des murs */
#define MA_H 2.7f         /* hauteur des murs */
#define MA_PORTE 0.72f    /* demi-largeur de la porte */
#define MA_FEN 0.5f       /* demi-largeur d'une fenêtre */
#define MA_APPUI 1.0f
#define MA_SOL 0.11f      /* le sol de la maison dépasse le terrain (et ses ombres) */
#define MA_BOITES 12      /* boîtes de collision par maison, au plus */
#define MAX_MAISONS 24
static Maison maisons[MAX_MAISONS]; static int nb_maisons;
int monde_nb_maisons(void) { return nb_maisons; }
const Maison *monde_maison(int i) { return &maisons[i]; }

/* ---- construction : listes de triangles par matériau */
typedef struct { SommetT *v; int n, cap; } MaBuf;
static MaBuf ma_buf[2][MAX_TEX + 1];   /* 0 : toujours visible ; 1 : meubles et intérieur, de près seulement */
static int ma_pres; static const Maison *ma_m;
static void ma_pos(const Maison *m, float lx, float lz, float *x, float *z) { *x = m->cx + lx * m->c + lz * m->s; *z = m->cz - lx * m->s + lz * m->c; }
static u32 ma_teinte(u32 c, float k) {
	int r = (c & 255) * k, g = (c >> 8 & 255) * k, b = (c >> 16 & 255) * k; if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255;
	return 0xff000000 | b << 16 | g << 8 | r;
}
/* lumière d'un point : dehors, soleil et ciel comme la carte ; dedans, sombre, avec la clarté qui entre par la porte et les fenêtres */
static float ma_lumiere(const float *p, const float *nl) {
	const Maison *m = ma_m; float qx = p[0] + nl[0] * 0.06f, qz = p[2] + nl[2] * 0.06f;
	if (fabsf(qx) < m->hx - 0.02f && fabsf(qz) < m->hz - 0.02f && p[1] - m->y0 < 9 && !(p[1] - m->y0 > MA_H && nl[1] > 0.3f)) {
		float d = sqrtf((qx - m->xd) * (qx - m->xd) + (qz - m->hz) * (qz - m->hz) + (p[1] - m->y0 - 0.9f) * (p[1] - m->y0 - 0.9f) * 0.6f), k = 0.46f + 0.56f * (d < 4.2f ? 1 - d / 4.2f : 0);
		for (int i = 0; i < 2; i++) { float fx = i ? m->xf2 : m->xf, fz = i ? -m->hz : m->hz; d = sqrtf((qx - fx) * (qx - fx) + (qz - fz) * (qz - fz)); if (d < 2.6f) k += 0.26f * (1 - d / 2.6f); }
		return k > 1 ? 1 : k;
	}
	float nx = nl[0] * m->c + nl[2] * m->s, nz = -nl[0] * m->s + nl[2] * m->c, s = climat && climat->dir[1] > 0 ? nx * climat->dir[0] + nl[1] * climat->dir[1] + nz * climat->dir[2] : nx * 0.45f + nl[1] * 0.8f + nz * 0.4f, ciel = 0.5f + 0.5f * nl[1];
	return 0.60f + 0.10f * ciel + 0.36f * (s > 0 ? s : 0);
}
static void ma_sommet(MaBuf *b, const float *p, float u, float v, u32 col) {
	if (b->n == b->cap) { b->cap = b->cap ? b->cap * 2 : 384; b->v = realloc(b->v, b->cap * sizeof(SommetT)); }
	float x, z; ma_pos(ma_m, p[0], p[2], &x, &z); b->v[b->n++] = (SommetT){u, v, col, x, p[1], z};
}
/* parallélogramme o, u, v (repère de la maison), vu du côté u x v, découpé en carreaux d'au plus « pas » m (la PSP écarte les grands triangles proches de la caméra) */
static void ma_rect(int mat, const float *o, const float *u, const float *v, u32 col, float tex, float pas) {
	float lu = sqrtf(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]), lv = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); if (lu < 0.01f || lv < 0.01f) return;
	int nu = (int)ceilf(lu / pas), nv = (int)ceilf(lv / pas); if (nu < 1) nu = 1; if (nv < 1) nv = 1;
	float nl[3] = {u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]}, l = sqrtf(nl[0] * nl[0] + nl[1] * nl[1] + nl[2] * nl[2]) + 1e-6f;
	for (int k = 0; k < 3; k++) nl[k] /= l;
	MaBuf *b = &ma_buf[ma_pres][mat];
	for (int j = 0; j < nv; j++) for (int i = 0; i < nu; i++) {
		static const int Q[6][2] = {{0, 0}, {1, 0}, {1, 1}, {0, 0}, {1, 1}, {0, 1}};
		for (int k = 0; k < 6; k++) {
			float a = (i + Q[k][0]) / (float)nu, c = (j + Q[k][1]) / (float)nv, p[3]; for (int q = 0; q < 3; q++) p[q] = o[q] + u[q] * a + v[q] * c;
			ma_sommet(b, p, a * lu / tex, -c * lv / tex, ma_teinte(col, ma_lumiere(p, nl)));
		}
	}
}
/* pavé ; faces : bits 0 -x, 1 +x, 2 dessous, 3 dessus, 4 -z, 5 +z */
static void ma_pave(int mat, float x0_, float y0_, float z0_, float x1, float y1, float z1, u32 col, float tex, int faces) {
	float X = x1 - x0_, Y = y1 - y0_, Z = z1 - z0_, pas = 1.25f; if (X <= 0.005f || Y <= 0.005f || Z <= 0.005f) return;
#define R(ox, oy, oz, ux, uy, uz, vx, vy, vz) { float o[3] = {ox, oy, oz}, u[3] = {ux, uy, uz}, v[3] = {vx, vy, vz}; ma_rect(mat, o, u, v, col, tex, pas); }
	if (faces & 1) R(x0_, y0_, z0_, 0, 0, Z, 0, Y, 0)
	if (faces & 2) R(x1, y0_, z1, 0, 0, -Z, 0, Y, 0)
	if (faces & 4) R(x0_, y0_, z0_, X, 0, 0, 0, 0, Z)
	if (faces & 8) R(x0_, y1, z1, X, 0, 0, 0, 0, -Z)
	if (faces & 16) R(x1, y0_, z0_, -X, 0, 0, 0, Y, 0)
	if (faces & 32) R(x0_, y0_, z1, X, 0, 0, 0, Y, 0)
}
static void ma_boite(const Maison *m, float x0_, float z0_, float x1, float z1, float h) {
	if (x1 - x0_ < 0.05f || z1 - z0_ < 0.05f) return;
	float x, z; ma_pos(m, (x0_ + x1) / 2, (z0_ + z1) / 2, &x, &z); boites[nb_boites++] = (Boite){x, z, (x1 - x0_) / 2, (z1 - z0_) / 2, m->c, m->s, h};
}
static float ma_alea(int *g) { *g = *g * 1103515245 + 12345; return ((*g >> 8) & 0xffff) / 65535.0f; }

/* mur percé d'une ouverture : dessin et collisions ; z0_ à z1 = épaisseur ; porte : ouverture jusqu'au sol, sans boîte */
static void ma_ouverture(const Maison *m, float xc, float demi, float z0_, float z1, float bas, float haut, int mat, u32 col) {
	float y = m->y0;
	if (bas > 0) { ma_pave(mat, xc - demi, y - 0.6f, z0_, xc + demi, y + bas, z1, col, 2.2f, 8 | 16 | 32); ma_boite(m, xc - demi, z0_, xc + demi, z1, bas); }
	ma_pave(mat, xc - demi, y + haut, z0_, xc + demi, y + MA_H, z1, col, 2.2f, 4 | 16 | 32);
	/* encadrement de bois, légèrement en relief */
	u32 bois = 0xff5a7088; float e = 0.07f;
	ma_pave(4, xc - demi - e, y + (bas > 0 ? bas : -0.4f), z0_ - 0.03f, xc - demi + 0.02f, y + haut + e, z1 + 0.03f, bois, 1.2f, 1 | 2 | 16 | 32);
	ma_pave(4, xc + demi - 0.02f, y + (bas > 0 ? bas : -0.4f), z0_ - 0.03f, xc + demi + e, y + haut + e, z1 + 0.03f, bois, 1.2f, 1 | 2 | 16 | 32);
	ma_pave(4, xc - demi - e, y + haut - 0.02f, z0_ - 0.03f, xc + demi + e, y + haut + e, z1 + 0.03f, bois, 1.2f, 4 | 8 | 16 | 32);
	if (bas > 0) ma_pave(4, xc - demi - e, y + bas - 0.05f, z0_ - 0.05f, xc + demi + e, y + bas + 0.02f, z1 + 0.05f, bois, 1.2f, 4 | 8 | 16 | 32);
}
static void ma_mur(const Maison *m, float a, float b, float z0_, float z1, int mat, u32 col, int faces) { ma_pave(mat, a, m->y0 - 0.6f, z0_, b, m->y0 + MA_H, z1, col, 2.2f, faces); ma_boite(m, a, z0_, b, z1, MA_H + 0.5f); }

static void ma_toit(const Maison *m, int mat, u32 col, int matm, u32 colm) {   /* deux pans, faîte dans la longueur ; pignons */
	int lx = m->hx >= m->hz; float hl = lx ? m->hx : m->hz, hb = lx ? m->hz : m->hx, dep = 0.45f, H = m->y0 + MA_H, R_ = m->y0 + (m->h < MA_H + 0.9f ? MA_H + 0.9f : m->h > MA_H + 1.7f ? MA_H + 1.7f : m->h), pente = (R_ - H) / hb;
	float ye = H - pente * dep, L = 2 * (hl + dep), hy = R_ - ye, hbz = hb + dep;
	for (int sgn = -1; sgn <= 1; sgn += 2) for (int dessous = 0; dessous < 2; dessous++) {
		float o[3], u[3], v[3], a0 = (dessous ? sgn : -sgn) * (hl + dep), du = (dessous ? -sgn : sgn) * L, y = ye - (dessous ? 0.03f : 0);
		if (lx) { o[0] = a0; o[1] = y; o[2] = sgn * hbz; u[0] = du; u[1] = u[2] = 0; v[0] = 0; v[1] = hy; v[2] = -sgn * hbz; }
		else { o[0] = sgn * hbz; o[1] = y; o[2] = -a0; u[0] = u[1] = 0; u[2] = -du; v[0] = -sgn * hbz; v[1] = hy; v[2] = 0; }
		ma_rect(mat, o, u, v, col, 2.0f, 1.4f);
	}
	for (int sgn = -1; sgn <= 1; sgn += 2) for (int face = -1; face <= 1; face += 2) for (int i = 0; i < 6; i++) {   /* pignons, vus des deux côtés */
		float b0 = -hb + hb * i / 3, b1 = -hb + hb * (i + 1) / 3, y0_ = R_ - pente * fabsf(b0), y1 = R_ - pente * fabsf(b1), l = sgn * (hl - (face == sgn ? 0 : MA_T * 0.5f)), nl[3] = {lx ? face : 0, 0, lx ? 0 : face};
		float P[4][3]; for (int k = 0; k < 4; k++) { float b = (k == 0 || k == 3) ? b0 : b1, y = k < 2 ? H : k == 2 ? y1 : y0_; P[k][0] = lx ? l : b; P[k][1] = y; P[k][2] = lx ? b : l; }
		int inv = (lx ? face > 0 : face < 0); static const int A[2][6] = {{0, 1, 2, 0, 2, 3}, {0, 2, 1, 0, 3, 2}};
		for (int k = 0; k < 6; k++) { float *p = P[A[inv][k]]; ma_sommet(&ma_buf[0][matm], p, (lx ? p[2] : p[0]) / 2.2f, -(p[1] - H) / 2.2f, ma_teinte(colm, ma_lumiere(p, nl))); }
	}
}
static void ma_meubles(const Maison *m, int graine) {
	float y = m->y0 + MA_SOL, ix = m->hx - MA_T, iz = m->hz - MA_T; int g = graine;
	static const u32 TISSUS[6] = {0xff3a50b4, 0xffa06030, 0xff3c8c5a, 0xff40a8d8, 0xff7a3c8c, 0xff8c9a34}; u32 t1 = TISSUS[(int)(ma_alea(&g) * 5.99f)], t2 = TISSUS[(int)(ma_alea(&g) * 5.99f)];
	float cote = m->xd < 0 ? 1 : -1;   /* le lit et la table sont du côté opposé à la porte */
#define PX(a, b, y0_, y1, z0_, z1, mat, col, f) { float a_ = cote > 0 ? (a) : -(b), b_ = cote > 0 ? (b) : -(a); ma_pave(mat, a_, y + (y0_), z0_, b_, y + (y1), z1, col, 0.9f, f); }
#define BX(a, b, z0_, z1, h) { float a_ = cote > 0 ? (a) : -(b), b_ = cote > 0 ? (b) : -(a); ma_boite(m, a_, z0_, b_, z1, h); }
	if (m->habitee) {
		/* lit au fond : cadre, matelas, couverture, oreiller */
		PX(ix - 1.0f, ix - 0.05f, 0.18f, 0.34f, -iz + 0.05f, -iz + 2.0f, 4, 0xff6a8098, 63) PX(ix - 0.97f, ix - 0.08f, 0.34f, 0.47f, -iz + 0.08f, -iz + 1.97f, 3, 0xffc4d4dc, 8 | 1 | 2 | 32)
		PX(ix - 0.99f, ix - 0.06f, 0.36f, 0.50f, -iz + 0.62f, -iz + 1.99f, 3, t1, 8 | 1 | 2 | 32 | 16) PX(ix - 0.85f, ix - 0.2f, 0.47f, 0.57f, -iz + 0.13f, -iz + 0.48f, 3, 0xffe8eef0, 59) BX(ix - 1.0f, ix, -iz, -iz + 2.0f, 0.6f)
		/* table contre le mur du côté du lit, tabourets, vaisselle */
		float tz = iz - 1.5f; PX(ix - 0.75f, ix - 0.08f, 0.70f, 0.75f, tz, tz + 1.05f, 4, 0xff7890a8, 63)
		for (int k = 0; k < 4; k++) PX(ix - (k & 1 ? 0.14f : 0.72f), ix - (k & 1 ? 0.09f : 0.67f), 0, 0.70f, tz + (k & 2 ? 0.95f : 0.05f), tz + (k & 2 ? 1.0f : 0.10f), 4, 0xff607488, 1 | 2 | 16 | 32)
		BX(ix - 0.75f, ix, tz, tz + 1.05f, 0.8f)
		PX(ix - 1.25f, ix - 0.93f, 0.40f, 0.45f, tz + 0.35f, tz + 0.67f, 4, 0xff7088a0, 63) PX(ix - 1.21f, ix - 0.97f, 0, 0.40f, tz + 0.39f, tz + 0.63f, 4, 0xff506070, 51)
		PX(ix - 0.5f, ix - 0.3f, 0.75f, 0.90f, tz + 0.25f, tz + 0.45f, 0, 0xffa8a8a0, 59) PX(ix - 0.42f, ix - 0.32f, 0.75f, 0.84f, tz + 0.62f, tz + 0.72f, 0, 0xff3058c0, 59)
		/* natte, bidons d'eau jaunes, étagère et pagne au mur */
		PX(-1.0f, 0.7f, 0.0f, 0.025f, -iz + 0.5f, -iz + 1.7f, 7, 0xff80b0c8, 8 | 51)
		PX(-ix + 0.12f, -ix + 0.38f, 0, 0.42f, -iz + 0.15f, -iz + 0.35f, 0, 0xff38a8d8, 59) PX(-ix + 0.20f, -ix + 0.30f, 0.42f, 0.48f, -iz + 0.20f, -iz + 0.28f, 0, 0xff3040a0, 59) PX(-ix + 0.45f, -ix + 0.71f, 0, 0.36f, -iz + 0.12f, -iz + 0.32f, 0, 0xff3090c0, 59)
		PX(-ix + 0.02f, -ix + 0.26f, 1.45f, 1.49f, -iz + 0.9f, -iz + 2.1f, 4, 0xff6a8098, 63) PX(-ix + 0.06f, -ix + 0.2f, 1.49f, 1.68f, -iz + 1.0f, -iz + 1.16f, 0, 0xff405a90, 59) PX(-ix + 0.06f, -ix + 0.22f, 1.49f, 1.62f, -iz + 1.4f, -iz + 1.6f, 0, 0xff909890, 59) PX(-ix + 0.06f, -ix + 0.18f, 1.49f, 1.74f, -iz + 1.8f, -iz + 1.92f, 0, 0xff4a8a50, 59)
		for (int k = 0; k < 6; k++) PX(ix - 0.03f, ix, 1.2f + k * 0.16f, 1.36f + k * 0.16f, -0.45f, 0.65f, 3, k == 0 || k == 5 ? 0xff383030 : k & 1 ? t2 : t1, 1)   /* pagne à bandes tendu au mur */
	} else {
		/* maison abandonnée : planches, tabouret renversé, gravats */
		for (int k = 0; k < 4; k++) { float a = -ix + 0.6f + ma_alea(&g) * (2 * ix - 1.6f), b = -iz + 0.3f + ma_alea(&g) * (iz - 0.4f); PX(a, a + 0.9f + ma_alea(&g) * 0.5f, 0, 0.04f + k * 0.012f, b, b + 0.16f, 4, 0xff50606e, 59) }
		for (int k = 0; k < 7; k++) { float a = ix - 0.2f - ma_alea(&g) * 1.3f, b = -iz + 0.1f + ma_alea(&g) * 1.2f, r = 0.10f + ma_alea(&g) * 0.16f; PX(a - r, a, 0, r * 0.8f, b, b + r * 1.2f, 8, 0xff8898a8, 59) }
		PX(-0.4f, 0.0f, 0.0f, 0.34f, -0.3f, -0.26f, 4, 0xff607488, 59) PX(-0.38f, -0.34f, 0.02f, 0.06f, -0.26f, 0.15f, 4, 0xff506070, 59) PX(-0.06f, -0.02f, 0.02f, 0.06f, -0.26f, 0.15f, 4, 0xff506070, 59)
	}
#undef PX
#undef BX
}

/* ---- anciennes maisons : effacées, mais leur matériau et leur couleur servent de modèle */
typedef struct { float poids[MAX_TEX + 1], r[MAX_TEX + 1], g[MAX_TEX + 1], b[MAX_TEX + 1]; } MaStat;
static void ma_noter(MaStat *s, int mat, u32 c, float aire) { s->poids[mat] += aire; s->r[mat] += (c & 255) * aire; s->g[mat] += (c >> 8 & 255) * aire; s->b[mat] += (c >> 16 & 255) * aire; }
static int ma_dominant(const MaStat *s, u32 *col, int defaut, u32 cdef, float k) {
	int m = 0; float p = 0; for (int i = 1; i <= nb_tex; i++) if (!tex[i - 1].drapeau && i != 1 && s->poids[i] > p) { p = s->poids[i]; m = i; }
	if (!m) { *col = cdef; return defaut; }
	int r = s->r[m] / p * k, g = s->g[m] / p * k, b = s->b[m] / p * k; if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255; *col = 0xff000000 | b << 16 | g << 8 | r; return m;
}
static void ma_effacer(const Boite *b, float sol, MaStat *murs, MaStat *toit) {
	for (int m = 0; m < nm; m++) {
		Morceau *mo = &morceaux[m]; float dx = mo->cx - b->cx, dz = mo->cz - b->cz; if (dx * dx + dz * dz > (mo->r + 12) * (mo->r + 12)) continue;
		for (int g = 0; g < mo->ng; g++) {
			Groupe *gr = &mo->g[g]; int dr = gr->mat > 0 && gr->mat <= nb_tex ? tex[gr->mat - 1].drapeau : 0; 
			for (int t = 0; t + 2 < gr->n; t += 3) {
				float p[3][3]; u32 col;
				if (gr->v) { for (int j = 0; j < 3; j++) { p[j][0] = gr->v[t + j].x; p[j][1] = gr->v[t + j].y; p[j][2] = gr->v[t + j].z; } col = gr->v[t].c; }
				else { SommetC16 *v = &gr->c[t]; float s = mo->r / 32768.0f; for (int j = 0; j < 3; j++) { p[j][0] = mo->cx + v[j].x * s; p[j][1] = mo->cy + v[j].y * s; p[j][2] = mo->cz + v[j].z * s; } u32 k = v->c; col = (k & 31) << 3 | (k >> 5 & 63) << 10 | (k >> 11 & 31) << 19; }
				float x = (p[0][0] + p[1][0] + p[2][0]) / 3 - b->cx, y = (p[0][1] + p[1][1] + p[2][1]) / 3 - sol, z = (p[0][2] + p[1][2] + p[2][2]) / 3 - b->cz;
				float lx = x * b->c - z * b->s, lz = x * b->s + z * b->c; if (fabsf(lx) > b->hx + 0.9f || fabsf(lz) > b->hz + 0.9f || y < -1.0f) continue;
				if (dr == 2 || dr == 4) {   /* ombres et chemins peints au sol : retirés seulement sous la maison */
					int dedans = 1; for (int j = 0; j < 3 && dedans; j++) { float ax = p[j][0] - b->cx, az = p[j][2] - b->cz; if (fabsf(ax * b->c - az * b->s) > b->hx + 0.5f || fabsf(ax * b->s + az * b->c) > b->hz + 0.5f) dedans = 0; } if (!dedans) continue;
				}
				if (!dr) { int terre = 1; for (int j = 0; j < 3 && terre; j++) if (p[j][1] > sol_terrain(p[j][0], p[j][2]) + 0.10f) terre = 0; if (terre) continue; }   /* le terrain reste */
				if (dr && y > 5.5f) continue;   /* cime d'un arbre voisin */
				float ux = p[1][0] - p[0][0], uy = p[1][1] - p[0][1], uz = p[1][2] - p[0][2], vx = p[2][0] - p[0][0], vy = p[2][1] - p[0][1], vz = p[2][2] - p[0][2];
				float nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, a = sqrtf(nx * nx + ny * ny + nz * nz);
				if (a > 1e-5f) { if (fabsf(ny) / a < 0.3f && y < 2.6f) ma_noter(murs, gr->mat, col, a); else if (ny / a > 0.4f && y > 2.2f) ma_noter(toit, gr->mat, col, a); }
				if (gr->v) gr->v[t + 1] = gr->v[t + 2] = gr->v[t]; else gr->c[t + 1] = gr->c[t + 2] = gr->c[t];
			}
		}
	}
}
static int ma_dans_boite(float x, float z, float marge, int sauf) {
	for (int k = 0; k < nb_boites; k++) { if (k == sauf) continue; const Boite *b = &boites[k]; float ex = x - b->cx, ez = z - b->cz; if (fabsf(ex * b->c - ez * b->s) < b->hx + marge && fabsf(ex * b->s + ez * b->c) < b->hz + marge) return 1; }
	return 0;
}
static int ma_libre(float x, float z) { float a = x, b = z; monde_pousser(&a, &b, 0.55f); return fabsf(a - x) + fabsf(b - z) < 0.02f; }
static float ma_choisir_porte(const Boite *b, int k, Maison *m) {   /* place la porte sur la face k ; renvoie la note du côté choisi (longueur libre devant), 0 = impossible */
	static const float CS[4] = {1, 0, -1, 0}, SN[4] = {0, 1, 0, -1};
	m->c = b->c * CS[k] - b->s * SN[k]; m->s = b->s * CS[k] + b->c * SN[k]; m->hx = k & 1 ? b->hz : b->hx; m->hz = k & 1 ? b->hx : b->hz;
	float note = 0;
	for (int cote = -1; cote <= 1; cote += 2) {
		float xd = cote * (m->hx * 0.42f), l = 0; if (m->hx - fabsf(xd) < MA_PORTE + 0.4f) xd = cote * (m->hx - MA_PORTE - 0.4f);
		for (float d = 0.7f; d < 9; d += 0.6f) { float x, z; ma_pos(m, xd, m->hz + d, &x, &z); if (!ma_libre(x, z) || fabsf(x) > monde_demi - 6 || fabsf(z) > monde_demi - 6) break; l = d; }
		if (l > note) { note = l; m->xd = xd; }
	}
	m->xf = m->xd > 0 ? -m->hx * 0.48f : m->hx * 0.48f; m->xf2 = -m->xf * 0.55f;
	return note < 2.4f ? 0 : note;
}
static void ma_batir(const Boite *b, int k_boite, Maison *m) {
	MaStat *st = calloc(2, sizeof(MaStat)); if (!st) return;
	ma_effacer(b, m->y0, &st[0], &st[1]);
	u32 cm, ct; int mm = ma_dominant(&st[0], &cm, 3, 0xffb8c8d0, 1.45f), mt = ma_dominant(&st[1], &ct, 5, 0xffa0a8b0, 1.05f); free(st);
	ma_m = m; ma_pres = 0;
	/* la boîte pleine disparaît (la dernière prend sa place) */
	boites[k_boite] = boites[--nb_boites];
	float hx = m->hx, hz = m->hz, T_ = MA_T, zi = hz - T_;
	/* façade : porte et fenêtre, dans l'ordre de gauche à droite */
	float a = m->xd < m->xf ? m->xd : m->xf, da = m->xd < m->xf ? MA_PORTE : MA_FEN, c = m->xd < m->xf ? m->xf : m->xd, dc = m->xd < m->xf ? MA_FEN : MA_PORTE;
	ma_mur(m, -hx, a - da, zi, hz, mm, cm, 1 | 2 | 16 | 32); ma_mur(m, a + da, c - dc, zi, hz, mm, cm, 1 | 2 | 16 | 32); ma_mur(m, c + dc, hx, zi, hz, mm, cm, 1 | 2 | 16 | 32);
	ma_ouverture(m, m->xd, MA_PORTE, zi, hz, 0, 2.12f, mm, cm); ma_ouverture(m, m->xf, MA_FEN, zi, hz, MA_APPUI, 1.95f, mm, cm);
	/* mur du fond et sa fenêtre, puis les côtés */
	ma_mur(m, -hx, m->xf2 - MA_FEN, -hz, -zi, mm, cm, 1 | 2 | 16 | 32); ma_mur(m, m->xf2 + MA_FEN, hx, -hz, -zi, mm, cm, 1 | 2 | 16 | 32); ma_ouverture(m, m->xf2, MA_FEN, -hz, -zi, MA_APPUI, 1.95f, mm, cm);
	for (int k = -1; k <= 1; k += 2) { float x0_ = k < 0 ? -hx : hx - T_; ma_pave(mm, x0_, m->y0 - 0.6f, -zi, x0_ + T_, m->y0 + MA_H, zi, cm, 2.2f, 3); ma_boite(m, x0_, -zi, x0_ + T_, zi, MA_H + 0.5f); }
	ma_toit(m, mt, ct, mm, cm);
	/* sol de terre battue : suit le terrain, un peu au-dessus */
	{
		int nx = (int)ceilf(2 * (hx - T_) / 0.6f), nz = (int)ceilf(2 * zi / 0.6f); float nl[3] = {0, 1, 0}; MaBuf *q = &ma_buf[0][3];
		for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) {
			static const int Q[6][2] = {{0, 0}, {0, 1}, {1, 1}, {0, 0}, {1, 1}, {1, 0}};
			for (int k = 0; k < 6; k++) { float lx = -(hx - T_) + 2 * (hx - T_) * (i + Q[k][0]) / nx, lz = -zi + 2 * zi * (j + Q[k][1]) / nz, x, z; ma_pos(m, lx, lz, &x, &z); float p[3] = {lx, sol_terrain(x, z) + MA_SOL, lz}; ma_sommet(q, p, lx / 1.7f, lz / 1.7f, ma_teinte(0xff7898b4, ma_lumiere(p, nl) * 1.05f)); }
		}
	}
	/* porte de planches rabattue contre la façade (absente des maisons vides) */
	if (m->habitee) { float dx = m->xd < 0 ? m->xd - MA_PORTE : m->xd + MA_PORTE, s = m->xd < 0 ? -1 : 1, l = hx - fabsf(dx); if (l > 1.2f) l = 1.2f; ma_pave(4, s < 0 ? dx - l : dx, m->y0 + 0.04f, hz + 0.02f, s < 0 ? dx : dx + l, m->y0 + 2.05f, hz + 0.07f, 0xff607c98, 1.1f, 59); }
	ma_pres = 1; ma_meubles(m, (int)(m->cx * 71 + m->cz * 131) ^ 0x5a5a);
	/* les groupes rejoignent le morceau de carte qui contient la maison : même dessin, mêmes distances, même libération */
	Morceau *mo = 0; float dm = 1e9f; for (int i = 0; i < nm; i++) { float x = morceaux[i].cx - m->cx, z = morceaux[i].cz - m->cz; if (x * x + z * z < dm) { dm = x * x + z * z; mo = &morceaux[i]; } }
	for (int l = 0; l < 2; l++) for (int i = 0; i <= nb_tex; i++) {
		MaBuf *q = &ma_buf[l][i]; if (!q->n) continue;
		mo->g = realloc(mo->g, (mo->ng + 1) * sizeof(Groupe)); Groupe *g = &mo->g[mo->ng++]; memset(g, 0, sizeof *g);
		g->mat = i; g->lod = l ? 3 : 0; g->n = q->n; g->v = memalign(16, q->n * sizeof(SommetT)); memcpy(g->v, q->v, q->n * sizeof(SommetT)); q->n = 0;
	}
}
/* ouvre au plus n maisons de la carte, bien réparties. exclus : points (x, z) dont la maison doit rester pleine (scénario). */
int monde_maisons_ouvrir(int n_max, const float (*exclus)[2], int nb_ex) {
	if (nb_maisons || !morceaux || nb_boites != nb_boites_carte) return nb_maisons;
	if (n_max > MAX_MAISONS) n_max = MAX_MAISONS;
	if (n_max <= 0) return 0;
	boites = realloc(boites, sizeof(Boite) * (nb_boites_carte + BOITES_EXTRA + n_max * MA_BOITES));
	float ecart = 34;   /* d'abord loin les unes des autres, puis de plus en plus près */
	for (int tour = 0; tour < 4 && nb_maisons < n_max; tour++, ecart *= 0.62f)
		for (int k0 = 0, nk = nb_boites_carte; k0 < nk && nb_maisons < n_max; k0++) {
			int k = (k0 * (nk % 37 ? 37 : 41) + 11) % nk;   /* 27/12 : le pas ne doit pas diviser le nombre de boîtes, sinon presque aucune maison n'est essayée (222 = 6 x 37, nouvelle Goma) */
			 Boite b = boites[k];
			if (b.h < 3.4f || b.h > 5.2f || b.hx < 2.35f || b.hz < 2.35f || b.hx > 4.7f || b.hz > 4.7f || fabsf(b.cx) > monde_demi - 14 || fabsf(b.cz) > monde_demi - 14) continue;
			int bon = 1;
			for (int i = 0; i < nb_ex && bon; i++) { float x = exclus[i][0] - b.cx, z = exclus[i][1] - b.cz; if (x * x + z * z < 9 * 9) bon = 0; }
			for (int i = 0; i < nb_maisons && bon; i++) { float x = maisons[i].cx - b.cx, z = maisons[i].cz - b.cz; if (x * x + z * z < ecart * ecart) bon = 0; }
			if (!bon) continue;
			float smin = 1e9f, smax = -1e9f;
			for (int j = -2; j <= 2 && bon; j++) for (int i = -2; i <= 2 && bon; i++) {
				float lx = i * 0.5f * b.hx, lz = j * 0.5f * b.hz, x = b.cx + lx * b.c + lz * b.s, z = b.cz - lx * b.s + lz * b.c, s = monde_sol(x, z); if (s < smin) smin = s; if (s > smax) smax = s;
				if (abs(i) == 2 || abs(j) == 2) { lx *= (b.hx + 0.9f) / b.hx; lz *= (b.hz + 0.9f) / b.hz; if (ma_dans_boite(b.cx + lx * b.c + lz * b.s, b.cz - lx * b.s + lz * b.c, 0, k)) bon = 0; }
			}
			if (!bon || smax - smin > 0.55f) continue;
			Maison m, mieux; float note = 0; memset(&m, 0, sizeof m); m.cx = b.cx; m.cz = b.cz; m.h = b.h;
			for (int c = 0; c < 4; c++) { float q = ma_choisir_porte(&b, c, &m); if (q > note + 0.3f) { note = q; mieux = m; } }
			if (note <= 0) continue;
			mieux.y0 = (smin + smax) / 2; mieux.habitee = nb_maisons % 5 != 1 && nb_maisons % 5 != 3;   /* 3 sur 5 meublées, 2 sur 5 vides */
			maisons[nb_maisons] = mieux; ma_batir(&b, k, &maisons[nb_maisons]); nb_maisons++;
			nk = nb_boites_carte;
		}
	nb_boites_carte = nb_boites;
	for (int l = 0; l < 2; l++) for (int i = 0; i <= MAX_TEX; i++) { free(ma_buf[l][i].v); ma_buf[l][i] = (MaBuf){0, 0, 0}; }
	sceKernelDcacheWritebackAll();
	return nb_maisons;
}
static void maisons_oublier(void) { nb_maisons = 0; }
static float maisons_plancher(float x, float z) {
	for (int i = 0; i < nb_maisons; i++) { const Maison *m = &maisons[i]; float ex = x - m->cx, ez = z - m->cz; if (ex > 5.5f || ex < -5.5f || ez > 5.5f || ez < -5.5f) continue; if (fabsf(ex * m->c - ez * m->s) < m->hx - MA_T && fabsf(ex * m->s + ez * m->c) < m->hz - 0.05f) return MA_SOL; }
	return 0;
}
/* maison qui contient ce point (-1 : aucune) ; marge > 0 : un peu autour */
int monde_maison_ici(float x, float z, float marge) {
	for (int i = 0; i < nb_maisons; i++) { const Maison *m = &maisons[i]; float ex = x - m->cx, ez = z - m->cz; if (fabsf(ex * m->c - ez * m->s) < m->hx + marge && fabsf(ex * m->s + ez * m->c) < m->hz + marge) return i; }
	return -1;
}
void monde_maison_porte(int i, float devant, float *x, float *z) { ma_pos(&maisons[i], maisons[i].xd, maisons[i].hz + devant, x, z); }   /* devant > 0 : dehors ; < 0 : dedans */
void monde_maison_point(int i, float u, float v, float *x, float *z) { ma_pos(&maisons[i], u * (maisons[i].hx - MA_T - 0.55f), v * (maisons[i].hz - MA_T - 0.55f), x, z); }   /* u, v de -1 à 1 */
/* but intermédiaire pour passer par la porte : modifie (tx, tz) quand le départ et le but ne sont pas dans la même maison. 1 si modifié. */
int monde_maison_passage(float x, float z, float *tx, float *tz) {
	if (!nb_maisons) return 0;
	int a = monde_maison_ici(x, z, 0.1f), b = monde_maison_ici(*tx, *tz, 0.0f); if (a == b) return 0;
	int i = a >= 0 ? a : b; const Maison *m = &maisons[i];
	float ex = x - m->cx, ez = z - m->cz, lx = ex * m->c - ez * m->s, lz = ex * m->s + ez * m->c, ec = fabsf(lx - m->xd);
	if (a >= 0) {   /* sortir */
		if (ec < 0.45f && lz > m->hz - 1.3f) monde_maison_porte(i, 1.4f, tx, tz); else monde_maison_porte(i, -0.9f, tx, tz);
	} else {        /* entrer ; en venant de côté ou de derrière, on fait le tour */
		if (ec < 0.45f && lz > 0) monde_maison_porte(i, -1.1f, tx, tz);
		else if (lz > m->hz + 0.4f) monde_maison_porte(i, 0.9f, tx, tz);
		else { float cote = lx > 0 ? 1 : -1; if (fabsf(lx) < m->hx + 0.5f) ma_pos(m, cote * (m->hx + 1.0f), lz, tx, tz); else ma_pos(m, cote * (m->hx + 1.0f), m->hz + 1.1f, tx, tz); }
	}
	return 1;
}
