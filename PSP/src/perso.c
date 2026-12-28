#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspgu.h>
#include "perso.h"
#include "contenu.h"
#include "gu_base.h"
#include <pspkernel.h>
int perso_stat_tris, perso_stat_appels;
static const TexPerso *tex_chargee;   /* évite de recharger la même texture entre deux morceaux */
void perso_tex_oublier(void) { tex_chargee = 0; }

int modele_charger(Modele *m, const char *chemin) {
	FILE *f = fopen(contenu_chemin(chemin), "rb");   /* pack de remplacement installé et activé, sinon le fichier du jeu */
	if (!f) return -1;
	char tag[4]; u32 h[4];
	fread(tag, 1, 4, f); fread(h, 4, 4, f);
	int m3 = !memcmp(tag, "MKM3", 4);
	if (memcmp(tag, "MKM2", 4) && !m3) { fclose(f); return -2; }
	m->nb_parties = h[0]; m->nb_os = h[1]; m->nb_clips = h[2]; m->nb_tex = m3 ? h[3] : 0; m->m3 = m3;
	m->tex = calloc(m->nb_tex + 1, sizeof(TexPerso));
	for (int i = 0; i < m->nb_tex; i++) {
		TexPerso *t = &m->tex[i]; u16 h4[4]; fread(h4, 2, 4, f); t->w = h4[0]; t->niv = h4[2];
		t->clut = memalign(16, 1024); fread(t->clut, 4, 256, f);
		int niv_ok = t->niv;   /* le swizzle demande des lignes d'au moins 16 octets : niveaux plus petits ignorés */
		while (niv_ok > 1 && (t->w >> (niv_ok - 1)) < 16) niv_ok--;
		for (int l = 0; l < t->niv; l++) {   /* swizzlée au chargement (lecture plus rapide par la GU) */
			if (l >= niv_ok) { fseek(f, (t->w >> l) * (t->w >> l), SEEK_CUR); continue; }
			int w = t->w >> l, sz = w * w; u8 *tmp = malloc(sz);
			t->px[l] = memalign(16, sz); fread(tmp, 1, sz, f); gu_swizzle8(t->px[l], tmp, w, w); free(tmp);
		}
		t->niv = niv_ok;
	}
	m->p = calloc(m->nb_parties, sizeof(PartiePeau));
	for (int i = 0; i < m->nb_parties; i++) {
		PartiePeau *p = &m->p[i];
		fread(p->os, 1, 8, f); fread(&p->nb_os, 2, 4, f); p->arme = p->nb_os >> 8; p->nb_os &= 255;
		if (!m3) p->tex = -1;
		int tv = m3 ? sizeof(SommetPeauT) : sizeof(SommetPeau);
		p->s = memalign(16, tv * p->nb_sommets);
		fread(p->s, tv, p->nb_sommets, f);
		p->index = memalign(16, 2 * p->nb_index + 2);
		fread(p->index, 2, p->nb_index, f);
		if (p->nb_index & 1) fseek(f, 2, SEEK_CUR);
	}
	m->clips = calloc(m->nb_clips, sizeof(Clip));
	for (int i = 0; i < m->nb_clips; i++) {
		Clip *c = &m->clips[i];
		fread(c->nom, 1, 16, f); fread(&c->nb, 2, 4, f);
		c->m = malloc(sizeof(float) * 12 * m->nb_os * c->nb);
		fread(c->m, sizeof(float) * 12 * m->nb_os, c->nb, f);
	}
	fclose(f);
	sceKernelDcacheWritebackAll();
	return 0;
}

int modele_charger_loin(Modele *base, const char *chemin) {
	Modele *l = calloc(1, sizeof(Modele));
	if (modele_charger(l, chemin) || l->nb_os != base->nb_os || l->nb_clips != base->nb_clips || l->nb_tex != base->nb_tex) { free(l); return -1; }
	for (int i = 0; i < l->nb_clips; i++) free(l->clips[i].m);
	free(l->clips); l->clips = base->clips;
	for (int i = 0; i < l->nb_tex; i++) { free(l->tex[i].clut); for (int k = 0; k < l->tex[i].niv; k++) free(l->tex[i].px[k]); }
	free(l->tex); l->tex = base->tex;
	base->loin = l;
	return 0;
}

/* 24/12 : modèle d'origine dont la version récente est complète (proche, moyenne, éloignée) : il n'est jamais dessiné.
   Sa copie en mémoire est rendue et il utilise les animations de la version dessinée ; son fichier reste dans data/. */
void modele_gestes_seuls(Modele *m) {   /* 28/12 : le corps et ses textures quittent la mémoire, les clips restent */
	for (int i = 0; i < m->nb_parties; i++) { free(m->p[i].s); free(m->p[i].index); }
	free(m->p); m->p = 0; m->nb_parties = 0;
	for (int i = 0; i < m->nb_tex; i++) { free(m->tex[i].clut); for (int k = 0; k < m->tex[i].niv; k++) free(m->tex[i].px[k]); }
	free(m->tex); m->tex = 0; m->nb_tex = 0;
}
void modele_alleger(Modele *m) {
	const Modele *q = m->proche; if (!q || !q->moyen || !q->moyen->loin || q->nb_os != m->nb_os || q->nb_clips != m->nb_clips) return;
	for (int i = 0; i < m->nb_clips; i++) if (strncmp(m->clips[i].nom, q->clips[i].nom, 16)) return;
	for (int i = 0; i < m->nb_clips; i++) free(m->clips[i].m);
	free(m->clips); m->clips = q->clips; modele_gestes_seuls(m);
}

static int tex_identique(const TexPerso *a, const TexPerso *b) {
	if (a->w != b->w || a->niv != b->niv || memcmp(a->clut, b->clut, 1024)) return 0;
	for (int l = 0; l < a->niv; l++) if (memcmp(a->px[l], b->px[l], (a->w >> l) * (a->w >> l))) return 0;
	return 1;
}

Modele *modele_charger_lod(const Modele *ref, const char *chemin) {
	Modele *l = calloc(1, sizeof(Modele));
	if (modele_charger(l, chemin) || l->nb_os != ref->nb_os || l->nb_clips != ref->nb_clips) { free(l); return 0; }
	for (int i = 0; i < l->nb_clips; i++) free(l->clips[i].m);
	free(l->clips); l->clips = ref->clips;
	for (int i = 0; i < l->nb_tex; i++)
		for (int j = 0; j < ref->nb_tex; j++)
			if (tex_identique(&l->tex[i], &ref->tex[j])) {
				free(l->tex[i].clut); for (int k = 0; k < l->tex[i].niv; k++) free(l->tex[i].px[k]);
				l->tex[i] = ref->tex[j]; break;
			}
	return l;
}

int modele_charger_tenue(Modele *m, const char *chemin, const Modele *clips, const Modele *const *autres, int n) {
	if (modele_charger(m, chemin)) { memset(m, 0, sizeof *m); return -1; }
	for (int i = 0; i < m->nb_clips; i++) free(m->clips[i].m);
	free(m->clips); int os = m->nb_os; m->clips = clips->clips; m->nb_clips = clips->nb_clips;
	if (os != clips->nb_os) { m->nb_parties = 0; return -2; }
	for (int i = 0; i < m->nb_tex; i++) for (int k = 0; k < n; k++) { int j = 0;
		for (; j < autres[k]->nb_tex; j++) if (tex_identique(&m->tex[i], &autres[k]->tex[j])) {
			free(m->tex[i].clut); for (int l = 0; l < m->tex[i].niv; l++) free(m->tex[i].px[l]);
			m->tex[i] = autres[k]->tex[j]; break; }
		if (j < autres[k]->nb_tex) break; }
	return 0;
}

int modele_clip(const Modele *m, const char *nom) {
	for (int i = 0; i < m->nb_clips; i++) if (!strncmp(m->clips[i].nom, nom, 15)) return i;
	return 0;
}

float clip_duree(const Modele *m, int clip) { return (float)m->clips[clip].nb / m->clips[clip].ips; }

/* 24/12 : de loin, pas d'interpolation entre deux images (le processeur est la limite quand il y a foule) */
static int pose_simple;
void modele_simple(int oui) { pose_simple = oui; }
/* matrice de l'os j interpolée entre deux images du clip */
static void pose_os(const Modele *m, int clip, float t, int j, float *out) {
	const Clip *c = &m->clips[clip]; int larg = m->nb_os; if (m->rang) { j = m->rang[j]; larg = m->os_clip; }
	float pos = t * c->ips;
	int f0, f1; float u;
	if (!c->boucle && pos >= c->nb - 1) { f0 = f1 = c->nb - 1; u = 0; }
	else {
		if (pos < 0) pos = 0;
		f0 = (int)pos; u = pos - f0;
		f0 %= c->nb; f1 = (f0 + 1) % c->nb;
		if (!c->boucle && f1 < f0) f1 = f0;
	}
	if (pose_simple) { memcpy(out, c->m + ((u < 0.5f ? f0 : f1) * larg + j) * 12, 48); return; }
	const float *a = c->m + (f0 * larg + j) * 12, *b = c->m + (f1 * larg + j) * 12;
	for (int k = 0; k < 12; k++) out[k] = a[k] + (b[k] - a[k]) * u;
}

static void charger_os(int i, const float *M) {
	ScePspFMatrix4 b;
	b.x.x = M[0]; b.x.y = M[4]; b.x.z = M[8];  b.x.w = 0;
	b.y.x = M[1]; b.y.y = M[5]; b.y.z = M[9];  b.y.w = 0;
	b.z.x = M[2]; b.z.y = M[6]; b.z.z = M[10]; b.z.w = 0;
	b.w.x = M[3]; b.w.y = M[7]; b.w.z = M[11]; b.w.w = 1;
	sceGuBoneMatrix(i, &b);
}

static void charger_os_ech(int i, const float *M, float e) {   /* sommets compacts : l'échelle des positions est dans la matrice (la puce graphique remet les normales à 1) */
	ScePspFMatrix4 b;
	b.x.x = M[0] * e; b.x.y = M[4] * e; b.x.z = M[8] * e;  b.x.w = 0;
	b.y.x = M[1] * e; b.y.y = M[5] * e; b.y.z = M[9] * e;  b.y.w = 0;
	b.z.x = M[2] * e; b.z.y = M[6] * e; b.z.z = M[10] * e; b.z.w = 0;
	b.w.x = M[3]; b.w.y = M[7]; b.w.z = M[11]; b.w.w = 1;
	sceGuBoneMatrix(i, &b);
}

static const Coupe *coupes; static int nb_coupes;
void modele_couper(const Coupe *c, int n) { coupes = c; nb_coupes = n; }
static void os_melange(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *A) {
	pose_os(m, ca, ta, os, A);
	if (k > 0.001f) { float B[12]; pose_os(m, cb, tb, os, B); for (int q = 0; q < 12; q++) A[q] += (B[q] - A[q]) * k; }
}
/* même transition que le dessin des personnages : ca = animation en cours, cb = précédente, k = p->melange (1 -> 0) */
static void os_neuf(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *M);
void modele_os(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *M) {
	if (k > 1) k = 1; if (k < 0) k = 0; k = k * k * (3 - 2 * k);
	if (m->rang) os_neuf(m, ca, ta, cb, tb, k, os, M); else os_melange(m, ca, ta, cb, tb, k, os, M);
}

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

/* ---- 27/12, soldats de la prairie : un genou à terre (vraie posture, pas un calcul), recul du tir, jambes dans le sens de la marche.
   La pose est un mélange d'au plus six gestes : en cours, précédent, leurs versions basses, recul debout et bas. */
static float rec_k, han_a; void modele_recul(float k) { rec_k = k; } void modele_hanches(float a) { han_a = a; }
typedef struct { int clip; float t, k; } Vue; static Vue vues[6]; static int nb_vues_pose; static float han_c, han_s, han_x, han_z;
static void vue_ajouter(int clip, float t, float k) { if (k > 0.004f) vues[nb_vues_pose++] = (Vue){clip, t, k}; }
static void vue_geste(const Modele *m, int c, float t, float k, float bas) {
	int q = bas > 0 ? m->bas[c] : -1; if (q < 0) { vue_ajouter(c, t, k); return; }
	const Clip *a = &m->clips[c], *b = &m->clips[q]; float u = t; if (a->boucle) { float r = (float)b->nb * a->ips / ((float)a->nb * b->ips); if (r > 0.6f && r < 1.7f) u *= r; }   /* les deux marches restent en phase */
	vue_ajouter(c, t, k * (1 - bas)); vue_ajouter(q, u, k * bas);
}
static void vue_os(const Modele *m, int os, float *A) {
	pose_os(m, vues[0].clip, vues[0].t, os, A);
	if (nb_vues_pose > 1) {
		float s = vues[0].k; for (int q = 0; q < 12; q++) A[q] *= s;
		for (int i = 1; i < nb_vues_pose; i++) { float B[12], k = vues[i].k; s += k; pose_os(m, vues[i].clip, vues[i].t, os, B); for (int q = 0; q < 12; q++) A[q] += B[q] * k; }
		if (s < 0.9995f) { s = 1 / s; for (int q = 0; q < 12; q++) A[q] *= s; }
	}
}
static void vue_hanches(int os, float *A) {   /* rotation autour de la verticale du bassin : entière pour les jambes, partagée le long du dos */
	if (os < 2 || os > 12) return; float c = han_c, s = han_s; if (os > 10) { float a = han_a * (os == 11 ? 0.55f : 0.18f); c = cosf(a); s = sinf(a); }
	for (int j = 0; j < 4; j++) { float x = A[j] - (j == 3 ? han_x : 0), z = A[8 + j] - (j == 3 ? han_z : 0); A[j] = x * c + z * s + (j == 3 ? han_x : 0); A[8 + j] = z * c - x * s + (j == 3 ? han_z : 0); }
}
static void vues_preparer(const Modele *m, int ca, float ta, int cb, float tb, float k) {
	float b = acc_k / 0.85f; b = b > 1 ? 1 : b < 0 ? 0 : b; b = b * b * (3 - 2 * b); nb_vues_pose = 0; float r = m->recul >= 0 && rec_k > 0.02f ? rec_k : 0; if (r > 1) r = 1;
	vue_geste(m, ca, ta, (1 - k) * (1 - r), b); if (k > 0.001f) vue_geste(m, cb, tb, k * (1 - r), b); if (r > 0) vue_geste(m, m->recul, 0, r, b);
	if (fabsf(han_a) > 0.02f) { float A[12]; vue_os(m, 2, A); han_c = cosf(han_a); han_s = sinf(han_a); static const float o[3] = {0, 0.95f, 0}; float p[3]; os_point(A, o, p); han_x = p[0]; han_z = p[2]; }
}

static void os_neuf(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *M) { vues_preparer(m, ca, ta, cb, tb, k); vue_os(m, os, M); if (fabsf(han_a) > 0.02f) vue_hanches(os, M); }

/* 24/12 : chaque os est calculé une seule fois par personnage dessiné (un même os sert à plusieurs morceaux du corps) */
#define OS_MAX 96
static float os_fait[OS_MAX][12]; static u8 os_ok[OS_MAX];
void modele_dessiner_melange(const Modele *m, int ca, float ta, int cb, float tb, float k) {
	int garder = m->nb_os <= OS_MAX; if (garder) memset(os_ok, 0, m->nb_os);
	float A[12], P[2][3]; const int neuf = m->rang != 0, han = neuf && fabsf(han_a) > 0.02f; int acc = !neuf && acc_k > 0.01f && m->nb_os >= 54; if (acc) acc_preparer(m, ca, ta, cb, tb, k); if (neuf) { vues_preparer(m, ca, ta, cb, tb, k); sceGuColor(0xffffffff); }
	for (int c = 0; c < nb_coupes; c++) {   /* point de coupe dans la pose en cours */
		if (neuf) { vue_os(m, coupes[c].os, A); if (han) vue_hanches(coupes[c].os, A); } else os_melange(m, ca, ta, cb, tb, k, coupes[c].os, A);
		const float *r = coupes[c].p;
		for (int i = 0; i < 3; i++) P[c][i] = A[i * 4] * r[0] + A[i * 4 + 1] * r[1] + A[i * 4 + 2] * r[2] + A[i * 4 + 3];
	}
	for (int i = 0; i < m->nb_parties; i++) {
		const PartiePeau *p = &m->p[i];
		if (p->arme && p->arme != m->arme && p->arme != m->arme_aussi) continue;
		if (nb_coupes) { int vu = 0; for (int j = 0; j < p->nb_os; j++) { int c = 0; while (c < nb_coupes && !(coupes[c].caches >> p->os[j] & 1)) c++; if (c == nb_coupes) vu = 1; } if (!vu) continue; }   /* morceau entièrement caché */
		perso_stat_tris += p->poids ? p->tri : p->nb_index / 3; perso_stat_appels++;
		for (int j = 0; j < p->nb_os; j++) {   /* 24/12 : les places sans os gardent leur matrice (poids nul) */
			{
				int c = 0; while (c < nb_coupes && !(coupes[c].caches >> p->os[j] & 1)) c++;
				if (c < nb_coupes) { memset(A, 0, sizeof A); A[3] = P[c][0]; A[7] = P[c][1]; A[11] = P[c][2]; }
				else {
					int o = p->os[j];
					if (garder && os_ok[o]) { if (p->poids) charger_os_ech(j, os_fait[o], m->ech); else charger_os(j, os_fait[o]); continue; }
					if (neuf) { vue_os(m, o, A); if (han) vue_hanches(o, A); } else { os_melange(m, ca, ta, cb, tb, k, o, A); if (acc) acc_os(o, A); }
					if (garder) { memcpy(os_fait[o], A, sizeof A); os_ok[o] = 1; }
				}
			}
			if (p->poids) charger_os_ech(j, A, m->ech); else charger_os(j, A);
		}
		if (p->tex >= 0 && p->tex < m->nb_tex) {
			TexPerso *t = &m->tex[p->tex];
			sceGuEnable(GU_TEXTURE_2D);
			if (!tex_chargee || t->px[0] != tex_chargee->px[0]) {
				tex_chargee = t;
				sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, t->clut);
				sceGuTexMode(GU_PSM_T8, t->niv - 1, 0, 1);
				for (int l = 0; l < t->niv; l++) sceGuTexImage(l, t->w >> l, t->w >> l, t->w >> l, t->px[l]);
				sceGuTexFlush();
				sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGB); sceGuTexFilter(GU_LINEAR_MIPMAP_LINEAR, GU_LINEAR);
				sceGuTexLevelMode(GU_TEXTURE_AUTO, 0.0f); sceGuTexWrap(GU_REPEAT, GU_REPEAT);
				sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, 0);
			}
			if (p->poids) sceGuDrawArray(GU_TRIANGLE_STRIP, GU_WEIGHTS(p->poids) | GU_WEIGHT_8BIT | GU_TEXTURE_16BIT | GU_NORMAL_8BIT | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D, p->nb_index, p->index, p->s);
			else sceGuDrawArray(GU_TRIANGLES, GU_WEIGHTS(8) | GU_WEIGHT_8BIT | GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_NORMAL_32BITF |
				GU_VERTEX_32BITF | GU_INDEX_16BIT | GU_TRANSFORM_3D, p->nb_index, p->index, p->s);
			sceGuDisable(GU_TEXTURE_2D);
		} else if (m->m3)
			sceGuDrawArray(GU_TRIANGLES, GU_WEIGHTS(8) | GU_WEIGHT_8BIT | GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_NORMAL_32BITF |
				GU_VERTEX_32BITF | GU_INDEX_16BIT | GU_TRANSFORM_3D, p->nb_index, p->index, p->s);
		else
			sceGuDrawArray(GU_TRIANGLES, GU_WEIGHTS(8) | GU_WEIGHT_8BIT | GU_COLOR_8888 | GU_NORMAL_32BITF |
				GU_VERTEX_32BITF | GU_INDEX_16BIT | GU_TRANSFORM_3D, p->nb_index, p->index, p->s);
	}
}

void modele_dessiner(const Modele *m, int clip, float t) { modele_dessiner_melange(m, clip, t, clip, t, 0); }
