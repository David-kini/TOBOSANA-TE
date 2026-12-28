#include <pspgu.h>
#include <pspgum.h>
#include <pspkernel.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "monde.h"
#include "feu.h"
#include "graphismes.h"
#include "climat.h"

#define MAX_FEUX 64
#define MAX_FP 250          /* particules simultanées au total (budget fixe, aucune allocation en jeu) */
#define PORTEE_FUMEE 150.0f
#define PORTEE_EMIT 70.0f   /* au-delà, un feu n'émet plus (les particules déjà nées finissent leur vie) */
enum { P_FLAMME, P_BRAISE, P_BOULE, P_ECLAIR, P_SOL, P_FUMEE, P_POUSS };   /* 27/12 : boule de feu, éclair doux et lueur au sol des explosions ; tout ce qui précède P_FUMEE est additif */
typedef struct { float x, y, z, r, h, phase, force, ext, ext0; } Feu;
typedef struct { float x, y, z, vx, vy, vz, vie, vie0, taille, ph; unsigned char type, feu; unsigned int c; } Pf;
static Feu feux[MAX_FEUX]; static int nb_feux, nb_feux_carte;   /* v1.5 : au-delà de nb_feux_carte, feux allumés par une mission */
static Pf pf[MAX_FP]; static int nb_pf;
static float temps, reste_f[MAX_FEUX], reste_b[MAX_FEUX], reste_s[MAX_FEUX];
static unsigned int graine = 12345;
static float alea(void) { graine = graine * 1664525u + 1013904223u; return (graine >> 8) * (1.0f / 16777216.0f); }
static float alea2(float a, float b) { return a + (b - a) * alea(); }

/* ---- atlas 256 x 32 en 4444 : 4 images de flamme, lueur, fumée, braise, 1 libre (généré au premier appel, 16 Ko) ---- */
#define TW 256
#define TH 32
static unsigned short *atlas;
static float bruit(float x, float y, float s) { return 0.5f + 0.5f * sinf(x * 12.9898f + y * 78.233f + s * 3.1f) * cosf(y * 4.37f - x * 7.1f + s); }
static void faire_atlas(void) {
	if (atlas) return;
	atlas = memalign(16, TW * TH * 2); if (!atlas) return;
	for (int t = 0; t < 8; t++) for (int j = 0; j < 32; j++) for (int i = 0; i < 32; i++) {
		float u = (i + 0.5f) / 32.0f * 2 - 1, v = 1.0f - (j + 0.5f) / 32.0f;   /* u -1..1, v 0 (bas) .. 1 (haut) */
		float R = 0, G = 0, B = 0, A = 0;
		if (t < 4) {   /* flamme : largeur qui diminue vers la pointe, axe qui ondule différemment à chaque image, cœur clair */
			float ax = sinf(v * 5.5f + t * 1.7f) * 0.22f * v + sinf(v * 11.0f + t * 2.9f) * 0.07f * v;
			float w = (0.78f * (1.0f - powf(v, 1.35f)) + 0.04f) * (0.85f + 0.3f * bruit(v * 3, t, 1));
			float d = fabsf(u - ax) / (w + 0.001f);
			float k = 1.0f - d * d; if (k < 0) k = 0;
			k *= 1.0f - 0.35f * v * v;
			float c = (1.0f - fabsf(u - ax) / (w * 0.45f + 0.001f)); if (c < 0) c = 0; c *= (1.0f - v * 1.1f); if (c < 0) c = 0;
			A = k; R = 1.0f; G = 0.35f + 0.5f * (1.0f - v) + 0.3f * c; B = 0.05f + 0.55f * c;
			if (G > 1) G = 1; if (B > 1) B = 1;
			if (v < 0.04f) A *= v / 0.04f;
		}
		else if (t == 4) { float d2 = u * u + (v * 2 - 1) * (v * 2 - 1); float k = 1.0f - d2; if (k < 0) k = 0; A = k * k; R = 1; G = 0.55f; B = 0.2f; }
		else if (t == 5) { float d2 = u * u + (v * 2 - 1) * (v * 2 - 1); float k = 1.0f - d2 * (0.85f + 0.4f * bruit(u, v, 7)); if (k < 0) k = 0; A = k * k * 0.9f; R = G = B = 0.75f + 0.25f * bruit(u * 2, v * 2, 3); }
		else if (t == 6) { float d2 = u * u + (v * 2 - 1) * (v * 2 - 1); float k = 1.0f - d2 * 1.6f; if (k < 0) k = 0; A = k; R = 1; G = 0.75f; B = 0.3f; }
		int r = (int)(R * 15 + 0.5f), g = (int)(G * 15 + 0.5f), b = (int)(B * 15 + 0.5f), a = (int)(A * 15 + 0.5f);
		atlas[j * TW + t * 32 + i] = (unsigned short)(r | (g << 4) | (b << 8) | (a << 12));
	}
	sceKernelDcacheWritebackRange(atlas, TW * TH * 2);
}

int feu_nb(void) { return nb_feux; }
int feu_nb_particules(void) { int n = 0; for (int i = 0; i < MAX_FP; i++) if (pf[i].vie > 0) n++; return n; }
void feu_vider_extra(void) { if (nb_feux > nb_feux_carte) nb_feux = nb_feux_carte; }   /* mission rejouée ou scène suivante */
void feu_liberer(void) { nb_feux = nb_feux_carte = 0; memset(pf, 0, sizeof pf); }
int feu_ajouter(float x, float y, float z, float rayon, float haut) {
	if (nb_feux >= MAX_FEUX) return -1;
	Feu *f = &feux[nb_feux]; f->x = x; f->y = y; f->z = z; f->r = rayon; f->h = haut; f->phase = alea() * 6.28f; f->force = 1; f->ext = f->ext0 = 0;
	return nb_feux++;
}
int feu_charger(const char *chemin) {
	feu_liberer();
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	unsigned int tag = 0, n = 0; fread(&tag, 4, 1, f); fread(&n, 4, 1, f);
	if (tag != 0x31554546u) { fclose(f); return -2; }   /* "FEU1" */
	for (unsigned int i = 0; i < n && i < MAX_FEUX; i++) { float v[5]; if (fread(v, 4, 5, f) != 5) break; feu_ajouter(v[0], v[1], v[2], v[3], v[4]); }
	fclose(f); nb_feux_carte = nb_feux; return 0;
}
void feu_eteindre(int i, float secondes) { if (i >= 0 && i < nb_feux && secondes > 0) { feux[i].ext = feux[i].ext0 = secondes; } }

static unsigned int c_pouss = 0x6080a0;
static void naitre(int type, int fi, float x, float y, float z, float vx, float vy, float vz, float vie, float taille) {
	for (int i = 0; i < MAX_FP; i++) if (pf[i].vie <= 0) {
		Pf *p = &pf[i]; p->type = type; p->feu = fi; p->x = x; p->y = y; p->z = z; p->vx = vx; p->vy = vy; p->vz = vz; p->vie = p->vie0 = vie; p->taille = taille; p->ph = alea() * 4; p->c = c_pouss; return;
	}
}

void feu_poussiere(float x, float y, float z, float vx, float vz, unsigned int bgr) { c_pouss = bgr; naitre(P_POUSS, 0, x + alea2(-0.25f, 0.25f), y + 0.2f, z + alea2(-0.25f, 0.25f), vx, alea2(0.7f, 1.3f), vz, alea2(2.4f, 3.8f), alea2(0.35f, 0.6f)); }

/* 27/12 : petit nuage (impact d'une balle, poussière d'une roue, fumée d'un moteur touché) ; rien au-delà de 45 m (90 m pour les gros) */
static float vue_x, vue_z;
void feu_nuage(float x, float y, float z, float vx, float vy, float vz, float taille, float vie, unsigned int bgr) {
	float dx = x - vue_x, dz = z - vue_z; float dm = taille > 0.25f ? 90 : 45; if (dx * dx + dz * dz > dm * dm) return;
	for (int i = 0; i < MAX_FP; i++) if (pf[i].vie <= 0) { Pf *p = &pf[i]; *p = (Pf){x, y, z, vx, vy, vz, vie, vie, taille, alea() * 4, P_POUSS, 0, bgr}; return; }
}
/* 27/12 : explosion en textures douces, qui se développe : éclair bref, boule de feu qui roule, terre soulevée, puis fumée. g : 1 = grenade, 1,9 = obus.
   Loin, moins de particules : la boule et la fumée suffisent. */
void feu_explosion(float x, float y, float z, float g) {
	float dx = x - vue_x, dz = z - vue_z, d2 = dx * dx + dz * dz; if (d2 > 170 * 170) return;
	int q = d2 < 40 * 40 ? 2 : d2 < 85 * 85 ? 1 : 0;
	naitre(P_ECLAIR, 0, x, y + 0.7f * g, z, 0, 0, 0, q ? 0.13f : 0.09f, (q ? 2.1f : 1.5f) * g); if (q) naitre(P_SOL, 0, x, y + 0.08f, z, 0, 0, 0, 0.32f, 4.2f * g);
	for (int i = 0; i < 4 + 3 * q; i++) { float a = alea() * 6.28f, v = alea2(0.6f, 2.6f) * g; naitre(P_BOULE, 0, x + cosf(a) * 0.3f * g, y + alea2(0.3f, 0.9f) * g, z + sinf(a) * 0.3f * g, cosf(a) * v, alea2(1.2f, 4.2f) * g, sinf(a) * v, alea2(0.30f, 0.62f), alea2(0.55f, 1.0f) * g); }
	for (int i = 0; i < 3 + 2 * q; i++) { float a = alea() * 6.28f, v = alea2(0.3f, 1.4f); naitre(P_FUMEE, 0, x + cosf(a) * 0.6f * g, y + alea2(0.5f, 1.6f) * g, z + sinf(a) * 0.6f * g, cosf(a) * v, alea2(1.4f, 3.2f) * g, sinf(a) * v, alea2(2.2f, 4.2f), alea2(0.7f, 1.1f) * g); }
	for (int i = 0; i < 3 * q; i++) { float a = alea() * 6.28f, v = alea2(1.5f, 4.5f); feu_poussiere(x + cosf(a) * 0.5f, y, z + sinf(a) * 0.5f, cosf(a) * v, sinf(a) * v, 0x486480); }
	for (int i = 0; i < 5 * q; i++) { float a = alea() * 6.28f, v = alea2(2.5f, 7.0f); naitre(P_BRAISE, 0, x, y + 0.5f, z, cosf(a) * v, alea2(3, 8), sinf(a) * v, alea2(0.35f, 0.8f), 0.055f); }
}

/* vent : direction qui tourne lentement, force qui varie (0,3 à 1,0 m/s) */
static void vent(float *wx, float *wz) { float a = 0.7f + sinf(temps * 0.13f) * 0.9f + sinf(temps * 0.41f) * 0.3f, f = 0.65f + 0.35f * sinf(temps * 0.27f + 1); *wx = cosf(a) * f; *wz = sinf(a) * f; }

void feu_maj(float dt, float cx, float cz) {
	if (dt > 0.1f) dt = 0.1f;
	temps += dt; vue_x = cx; vue_z = cz;
	float wx, wz; vent(&wx, &wz);
	/* budget : nombre de feux proches -> qualité réduite quand il y en a plusieurs */
	int proches = 0;
	for (int i = 0; i < nb_feux; i++) { float dx = feux[i].x - cx, dz = feux[i].z - cz; if (dx * dx + dz * dz < PORTEE_EMIT * PORTEE_EMIT && feux[i].force > 0.02f) proches++; }
	float q = proches > 0 ? (float)(MAX_FP - 20) / (proches * 22.0f) : 1; if (q > 1) q = 1; q *= gfx->particules;
	for (int i = 0; i < nb_feux; i++) {
		Feu *f = &feux[i];
		if (f->ext0 > 0) { f->ext -= dt; f->force = f->ext > 0 ? f->ext / f->ext0 : 0; f->force *= f->force * (3 - 2 * f->force); if (f->ext < 0) f->ext = 0; }
		if (f->force <= 0.02f && f->ext0 > 0) continue;
		float dx = f->x - cx, dz = f->z - cz, d2 = dx * dx + dz * dz;
		if (d2 > PORTEE_FUMEE * PORTEE_FUMEE) continue;
		/* distance : proche (< 22 m) flammes + braises + fumée ; moyenne (< 45 m) flammes réduites, peu de braises ; lointaine (< 70 m) flammes rares ; très lointaine (< 150 m) fumée seule, grosse et rare */
		float kf = d2 < 22 * 22 ? 1.0f : d2 < 45 * 45 ? 0.5f : d2 < PORTEE_EMIT * PORTEE_EMIT ? 0.25f : 0.0f;
		float kb = d2 < 22 * 22 ? 1.0f : d2 < 45 * 45 ? 0.3f : 0.0f;
		float ks = d2 < 45 * 45 ? 1.0f : d2 < PORTEE_EMIT * PORTEE_EMIT ? 0.6f : 0.35f;
		float k = q * f->force;
		reste_f[i] += dt * 12.0f * k * kf; reste_b[i] += dt * 3.0f * k * kb; reste_s[i] += dt * 1.1f * k * ks;
		while (reste_f[i] >= 1) { reste_f[i] -= 1; float a = alea() * 6.28f, d = sqrtf(alea()) * f->r * 0.8f;
			naitre(P_FLAMME, i, f->x + cosf(a) * d, f->y, f->z + sinf(a) * d, wx * 0.25f, f->h * alea2(0.6f, 1.0f), wz * 0.25f, alea2(0.5f, 0.85f), f->r * alea2(0.9f, 1.4f) * (0.5f + 0.5f * f->force)); }
		while (reste_b[i] >= 1) { reste_b[i] -= 1; float a = alea() * 6.28f, d = alea() * f->r;
			naitre(P_BRAISE, i, f->x + cosf(a) * d, f->y + f->h * 0.4f, f->z + sinf(a) * d, alea2(-0.5f, 0.5f) + wx, alea2(1.0f, 2.4f), alea2(-0.5f, 0.5f) + wz, alea2(1.0f, 2.2f), 0.07f); }
		while (reste_s[i] >= 1) { reste_s[i] -= 1;
			naitre(P_FUMEE, i, f->x + alea2(-0.4f, 0.4f) * f->r, f->y + f->h * 0.8f, f->z + alea2(-0.4f, 0.4f) * f->r, wx * 0.8f + alea2(-0.35f, 0.35f), alea2(2.6f, 4.2f), wz * 0.8f + alea2(-0.35f, 0.35f), alea2(4.5f, 6.5f), f->r * alea2(0.5f, 0.8f) + 0.3f); }
	}
	for (int i = 0; i < MAX_FP; i++) {
		Pf *p = &pf[i]; if (p->vie <= 0) continue;
		p->vie -= dt;
		if (p->type == P_FLAMME) { float h = feux[p->feu].h; p->vx += (wx * 0.9f - p->vx) * dt * 2; p->vz += (wz * 0.9f - p->vz) * dt * 2; (void)h; }   /* la flamme penche dans le sens du vent, de plus en plus en montant */
		else if (p->type == P_FUMEE) { p->vx += (wx * 1.4f - p->vx) * dt * 0.7f + sinf(temps * 0.9f + p->ph * 3) * 0.25f * dt; p->vz += (wz * 1.4f - p->vz) * dt * 0.7f + cosf(temps * 0.8f + p->ph * 2) * 0.25f * dt; p->vy -= p->vy * 0.22f * dt;   /* dérive : le panache monte, ralentit, s'étale et ondule */ }
		else if (p->type == P_POUSS) { p->vx -= p->vx * 1.8f * dt; p->vz -= p->vz * 1.8f * dt; p->vx += wx * 0.4f * dt; p->vz += wz * 0.4f * dt; p->vy -= p->vy * 0.9f * dt; }
		else if (p->type == P_BOULE) { float k = 1 - 3.2f * dt; if (k < 0) k = 0; p->vx *= k; p->vz *= k; p->vy *= 1 - 2.0f * dt; }
		else if (p->type != P_BRAISE) continue;   /* éclair, lueur au sol : ne bougent pas */
		else { p->vx += (wx - p->vx) * dt; p->vz += (wz - p->vz) * dt; p->vy -= 0.4f * dt; }
		p->x += p->vx * dt; p->y += p->vy * dt; p->z += p->vz * dt;
	}
}

typedef struct { float u, v; unsigned int c; float x, y, z; } VT;
static VT *quad(VT *o, float cx, float cy, float cz, float rx, float rz, float hb, float ht, int tile, unsigned int col) {
	/* quadrilatère vertical : de (cy - hb) à (cy + ht), largeur 2 * (rx, rz) ; tuile = rang dans l'atlas */
	float u0 = tile * 0.125f, u1 = u0 + 0.125f;
	o[0] = (VT){u0, 1, col, cx - rx, cy - hb, cz - rz}; o[1] = (VT){u1, 1, col, cx + rx, cy - hb, cz + rz}; o[2] = (VT){u1, 0, col, cx + rx, cy + ht, cz + rz};
	o[3] = (VT){u0, 1, col, cx - rx, cy - hb, cz - rz}; o[4] = (VT){u1, 0, col, cx + rx, cy + ht, cz + rz}; o[5] = (VT){u0, 0, col, cx - rx, cy + ht, cz - rz};
	return o + 6;
}
void feu_dessiner(float ex, float ey, float ez, float dx, float dz) {
	if (nb_feux == 0 && nb_pf == 0) { int n = 0; for (int i = 0; i < MAX_FP; i++) if (pf[i].vie > 0) n++; if (!n) return; }
	faire_atlas(); if (!atlas) return;
	float rx = -dz, rz = dx, l = sqrtf(rx * rx + rz * rz) + 1e-4f; rx /= l; rz /= l;   /* droite horizontale (la vue ne roule pas assez pour compter) */
	int n_lueur = 0;
	/* lueurs : une par feu proche, vacillement (somme de sinus), pas de calcul par pixel */
	const float k_lu = climat ? 0.32f : 1.0f, k_ra = climat ? 0.55f : 1.0f;   /* pack 04 : en plein jour le halo reste près des flammes, il ne teinte plus tout l'écran */
	VT *lu = sceGuGetMemory((nb_feux + 1) * 12 * sizeof(VT)); VT *wl = lu;
	for (int i = 0; i < nb_feux; i++) {
		Feu *f = &feux[i]; float qx = f->x - ex, qz = f->z - ez, d2 = qx * qx + qz * qz; if (d2 > 90 * 90 || f->force < 0.02f) continue;
		float fl = 0.78f + 0.12f * sinf(temps * 9.0f + f->phase) + 0.10f * sinf(temps * 23.0f + f->phase * 2.3f);
		float a = fl * f->force * (d2 > 50 * 50 ? 0.4f : 0.7f) * 90.0f * k_lu; unsigned int c = ((unsigned int)a << 24) | 0x2080ff;   /* orange doux */
		float R = (f->r * 3.2f + f->h * 0.8f) * k_ra, gy = f->y + f->h * 0.35f;
		wl = quad(wl, f->x, gy, f->z, rx * R, rz * R, R * 0.8f, R * 0.8f, 4, c); n_lueur++;
		/* disque posé à plat sous le feu : reflet orangé sur le sol */
		float Rg = f->r * 1.9f, sy = monde_sol(f->x, f->z) + 0.06f; unsigned int cg = ((unsigned int)(a * 0.45f) << 24) | 0x1070ff;
		wl[0] = (VT){0.5f, 1, cg, f->x - Rg, sy, f->z - Rg}; wl[1] = (VT){0.625f, 1, cg, f->x + Rg, sy, f->z - Rg}; wl[2] = (VT){0.625f, 0, cg, f->x + Rg, sy, f->z + Rg};
		wl[3] = (VT){0.5f, 1, cg, f->x - Rg, sy, f->z - Rg}; wl[4] = (VT){0.625f, 0, cg, f->x + Rg, sy, f->z + Rg}; wl[5] = (VT){0.5f, 0, cg, f->x - Rg, sy, f->z + Rg}; wl += 6;
	}
	sceGuEnable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuDepthMask(GU_TRUE); sceGuEnable(GU_BLEND);
	sceGuTexMode(GU_PSM_4444, 0, 0, 0); sceGuTexImage(0, 256, 32, 256, atlas); sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP);
	const int fmt = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D;
	/* 1. fumée : triée de la plus lointaine à la plus proche (tri par insertion, <= 200 éléments), tournée dans le plan, plus sombre à la source, translucide en hauteur */
	{
		unsigned char ord[MAX_FP]; float dis[MAX_FP]; int n = 0;
		for (int i = 0; i < MAX_FP; i++) if (pf[i].vie > 0 && pf[i].type >= P_FUMEE) {
			float qx = pf[i].x - ex, qz = pf[i].z - ez, d = qx * qx + qz * qz; int j = n++;
			while (j > 0 && dis[j - 1] < d) { dis[j] = dis[j - 1]; ord[j] = ord[j - 1]; j--; }
			dis[j] = d; ord[j] = i;
		}
		if (n) {
			VT *v = sceGuGetMemory(n * 6 * sizeof(VT)), *w = v;
			for (int m = 0; m < n; m++) { Pf *p = &pf[ord[m]];
				float k = 1 - p->vie / p->vie0, s = p->taille * (0.7f + 3.2f * k * (0.8f + 0.4f * p->ph * 0.25f));
				float a = (k < 0.18f ? k / 0.18f : (1 - k) / 0.82f) * 100.0f * (1.0f - 0.35f * k); if (a < 0) a = 0;
				float g = 0.17f + 0.38f * k + (p->ph - 2) * 0.01f; unsigned int gg = (unsigned int)(g * 255.0f);
				unsigned int c = ((unsigned int)a << 24) | (gg << 16) | (gg << 8) | gg;
				if (p->type == P_POUSS) { s = p->taille * (0.7f + 3.6f * k); a = (k < 0.08f ? k / 0.08f : (1 - k) / 0.92f) * 125.0f; float qx = p->x - ex, qz = p->z - ez, dd = qx * qx + qz * qz; if (dd < 9) a *= dd / 9; c = ((unsigned int)a << 24) | p->c; }
				float ang = p->ph * 1.57f + k * (p->ph - 2) * 0.8f, ca = cosf(ang), sa = sinf(ang);
				/* coins tournés dans le plan de la vue (droite = (rx, rz), haut = y) */
				float cx[4] = {-1, 1, 1, -1}, cy[4] = {-1, -1, 1, 1}, u[4] = {0.625f, 0.75f, 0.75f, 0.625f}, vv[4] = {1, 1, 0, 0};
				VT q[4];
				for (int c4 = 0; c4 < 4; c4++) { float lx = (cx[c4] * ca - cy[c4] * sa) * s, ly = (cx[c4] * sa + cy[c4] * ca) * s; q[c4] = (VT){u[c4], vv[c4], c, p->x + rx * lx, p->y + ly, p->z + rz * lx}; }
				w[0] = q[0]; w[1] = q[1]; w[2] = q[2]; w[3] = q[0]; w[4] = q[2]; w[5] = q[3]; w += 6; }
			sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
			sceGuDrawArray(GU_TRIANGLES, fmt, n * 6, 0, v);
		}
	}
	/* 2. lueurs, flammes, braises : mélange additif */
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff);
	if (n_lueur) sceGuDrawArray(GU_TRIANGLES, fmt, n_lueur * 12, 0, lu);
	{
		int n = 0; for (int i = 0; i < MAX_FP; i++) if (pf[i].vie > 0 && pf[i].type < P_FUMEE) n++;
		if (n) {
			VT *v = sceGuGetMemory(n * 6 * sizeof(VT)), *w = v;
			for (int i = 0; i < MAX_FP; i++) { Pf *p = &pf[i]; if (p->vie <= 0 || p->type >= P_FUMEE) continue;
				float k = 1 - p->vie / p->vie0; float fs = feux[p->feu].force;
				if (p->type == P_FLAMME) {
					int im = ((int)(temps * (8.0f + p->ph * 1.5f) + p->ph * 7) + (int)(k * 3)) & 3;   /* animation cyclique : 4 images, cadence et décalage propres à chaque particule */
					float s = p->taille * (1.0f - 0.55f * k) * (0.8f + 0.1f * p->ph), hh = feux[p->feu].h * (0.45f + 0.12f * p->ph) * (0.6f + 0.4f * fs); float a = (k < 0.2f ? k / 0.2f : 1 - (k - 0.2f) / 0.8f) * 100.0f * (0.4f + 0.6f * fs);
					/* jaune pâle en bas -> orange -> rouge sombre en fin de vie (ABGR) */
					unsigned int cb = (unsigned int)(150 - 120 * k), cg = (unsigned int)(240 - 150 * k); unsigned int c = ((unsigned int)(a < 0 ? 0 : a) << 24) | (cb << 16) | (cg << 8) | 0xff;
					/* le haut de la flamme penche avec le vent : on décale le sommet en le déplaçant (x, z) par la vitesse horizontale */
					w = quad(w, p->x, p->y, p->z, rx * s * 0.55f, rz * s * 0.55f, 0.0f, hh * (1.0f - 0.4f * k), im, c);
					w[-4].x += p->vx * 0.35f; w[-4].z += p->vz * 0.35f; w[-2].x += p->vx * 0.35f; w[-2].z += p->vz * 0.35f; w[-1].x += p->vx * 0.35f; w[-1].z += p->vz * 0.35f;  /* sommets hauts : 2, 4 et 5 */
				}
				else if (p->type == P_BOULE) {   /* jaune pâle, orange, puis rouge sombre avant de laisser la fumée */
					float s = p->taille * (0.55f + 1.7f * k), a = (k < 0.12f ? k / 0.12f : (1 - k) / 0.88f) * 175.0f; unsigned int cb = (unsigned int)(110 * (1 - k) * (1 - k)), cg = (unsigned int)(215 - 165 * k), cr = (unsigned int)(255 - 90 * k);
					float sg = p->ph > 2 ? -s : s; int im = ((int)p->ph) & 3, fl = i & 1;   /* une sur deux a la forme d'une langue de feu : la boule n'est plus un rond flou */
					w = quad(w, p->x, p->y, p->z, rx * sg * (fl ? 0.9f : 1), rz * sg * (fl ? 0.9f : 1), s, s * (fl ? 1.5f : 1), fl ? im : 5, ((unsigned int)a << 24) | (cb << 16) | (cg << 8) | cr);
				}
				else if (p->type == P_ECLAIR) { float s = p->taille * (0.8f + 0.5f * k); w = quad(w, p->x, p->y, p->z, rx * s, rz * s, s, s, 4, ((unsigned int)((1 - k) * 130) << 24) | 0x90d0ff); }
				else if (p->type == P_SOL) {   /* lumière brève sur le sol */
					float s = p->taille, sy = p->y; unsigned int c = ((unsigned int)((1 - k) * 105) << 24) | 0x4090ff; w[0] = (VT){0.5f, 1, c, p->x - s, sy, p->z - s}; w[1] = (VT){0.625f, 1, c, p->x + s, sy, p->z - s}; w[2] = (VT){0.625f, 0, c, p->x + s, sy, p->z + s}; w[3] = w[0]; w[4] = w[2]; w[5] = (VT){0.5f, 0, c, p->x - s, sy, p->z + s}; w += 6;
				}
				else {
					float a = (1 - k) * 230.0f; float s = p->taille; unsigned int c = ((unsigned int)a << 24) | 0x40a0ff;
					w = quad(w, p->x, p->y, p->z, rx * s, rz * s, s, s, 6, c);
				}
			}
			sceGuDrawArray(GU_TRIANGLES, fmt, (int)(w - v), 0, v);
		}
	}
	sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_FOG); sceGuEnable(GU_CULL_FACE);
	monde_tex_oublier();
	(void)ey; (void)nb_pf;
}
