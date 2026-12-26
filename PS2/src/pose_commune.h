/* repris de PSP/src/perso.c : coupe, mélange de deux poses, corps accroupi */
static const Coupe *coupes; static int nb_coupes;
void modele_couper(const Coupe *c, int n) { coupes = c; nb_coupes = n; }
static void os_melange(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *A) {
	pose_os(m, ca, ta, os, A);
	if (k > 0.001f) { float B[12]; pose_os(m, cb, tb, os, B); for (int q = 0; q < 12; q++) A[q] += (B[q] - A[q]) * k; }
}
/* même transition que le dessin des personnages : ca = animation en cours, cb = précédente, k = p->melange (1 -> 0) */
void modele_os(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *M) { if (k > 1) k = 1; if (k < 0) k = 0; os_melange(m, ca, ta, cb, tb, k * k * (3 - 2 * k), os, M); }

/* ---- accroupi : bassin abaissé, jambes repliées par le calcul (deux segments, genou vers l'avant) */
static float acc_k; static float acc_h; static float acc_m[4][12];   /* corrections : cuisse et tibia gauches, puis droits */
void modele_accroupir(float k) { acc_k = k; }
static void os_point(const float *M, const float *r, float *p) { for (int i = 0; i < 3; i++) p[i] = M[i * 4] * r[0] + M[i * 4 + 1] * r[1] + M[i * 4 + 2] * r[2] + M[i * 4 + 3]; }
/* transformation qui amène le segment (a, b) sur (c, d) : rotation la plus courte, puis translation */
static void os_segment(const float *a, const float *b, const float *c, const float *d, float *M) {
	float u[3], v[3], lu = 0, lv = 0; for (int i = 0; i < 3; i++) { u[i] = b[i] - a[i]; v[i] = d[i] - c[i]; lu += u[i] * u[i]; lv += v[i] * v[i]; }
	lu = sqrtf(lu) + 1e-6f; lv = sqrtf(lv) + 1e-6f; for (int i = 0; i < 3; i++) { u[i] /= lu; v[i] /= lv; }
	float w[3] = {u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]}, co = u[0] * v[0] + u[1] * v[1] + u[2] * v[2], q = 1 / (1 + co + 1e-4f);
	float R[9] = {co + w[0] * w[0] * q, w[0] * w[1] * q - w[2], w[0] * w[2] * q + w[1], w[0] * w[1] * q + w[2], co + w[1] * w[1] * q, w[1] * w[2] * q - w[0], w[0] * w[2] * q - w[1], w[1] * w[2] * q + w[0], co + w[2] * w[2] * q};
	for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) M[i * 4 + j] = R[i * 3 + j]; M[i * 4 + 3] = c[i] - (R[i * 3] * a[0] + R[i * 3 + 1] * a[1] + R[i * 3 + 2] * a[2]); }
}
static void acc_preparer(const Modele *m, int ca, float ta, int cb, float tb, float k) {
	acc_h = 0.42f * acc_k;
	for (int c = 0; c < 2; c++) {
		float s = c ? -1 : 1, rh[3] = {0.09f * s, 0.90f, -0.01f}, rg[3] = {0.135f * s, 0.49f, -0.02f}, rc[3] = {0.198f * s, 0.085f, -0.032f}, A[12], H[3], G[3], C[3], Hn[3], Gn[3];
		int o = c ? 7 : 3; os_melange(m, ca, ta, cb, tb, k, o, A); os_point(A, rh, H); os_point(A, rg, G); os_melange(m, ca, ta, cb, tb, k, o + 1, A); os_point(A, rc, C);
		Hn[0] = H[0]; Hn[1] = H[1] - acc_h; Hn[2] = H[2] - 0.10f * acc_k;
		float L1 = 0.4128f, L2 = 0.4100f, d[3], D = 0; for (int i = 0; i < 3; i++) { d[i] = C[i] - Hn[i]; D += d[i] * d[i]; } D = sqrtf(D) + 1e-5f; for (int i = 0; i < 3; i++) d[i] /= D;
		float Dl = D > L1 + L2 - 0.002f ? L1 + L2 - 0.002f : D, x = (L1 * L1 - L2 * L2 + Dl * Dl) / (2 * Dl), h2 = L1 * L1 - x * x, h = h2 > 0 ? sqrtf(h2) : 0;
		float p[3] = {0.35f * s, 0, 1}, e = p[0] * d[0] + p[1] * d[1] + p[2] * d[2], l = 0; for (int i = 0; i < 3; i++) { p[i] -= d[i] * e; l += p[i] * p[i]; } l = sqrtf(l) + 1e-5f;
		for (int i = 0; i < 3; i++) Gn[i] = Hn[i] + d[i] * x + p[i] / l * h;
		os_segment(H, G, Hn, Gn, acc_m[c * 2]); os_segment(G, C, Gn, C, acc_m[c * 2 + 1]);
	}
}
static void acc_os(int os, float *A) {
	if (os == 5 || os == 6 || os == 9 || os == 10) return;   /* pieds au sol */
	if (os != 3 && os != 4 && os != 7 && os != 8) { A[7] -= acc_h; A[11] -= 0.10f * acc_k; return; }
	const float *C = acc_m[os == 3 ? 0 : os == 4 ? 1 : os == 7 ? 2 : 3]; float B[12];
	for (int i = 0; i < 3; i++) for (int j = 0; j < 4; j++) B[i * 4 + j] = C[i * 4] * A[j] + C[i * 4 + 1] * A[4 + j] + C[i * 4 + 2] * A[8 + j] + (j == 3 ? C[i * 4 + 3] : 0);
	memcpy(A, B, sizeof B);
}

