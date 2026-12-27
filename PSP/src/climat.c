/* Pack 04 : ciel et climat (voir climat.h et RAPPORT_PACK04.md) */
#include <pspgu.h>
#include <pspgum.h>
#include <pspkernel.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "climat.h"
#include "monde.h"
#include "lointain.h"

#define SEC   {1.00f, 1.03f, 1.05f}, {1.03f, 1.07f, 1.10f}
#define FRAIS {0.96f, 0.96f, 0.97f}, {0.98f, 0.98f, 0.98f}
#define HUMIDE {0.80f, 0.78f, 0.78f}, {0.74f, 0.72f, 0.72f}
#define NEUTRE {1.00f, 1.00f, 1.00f}
#define NUIT {0.30f, 0.36f, 0.50f}, {0.36f, 0.42f, 0.56f}
#define NUIT_H {0.27f, 0.31f, 0.40f}, {0.28f, 0.32f, 0.42f}
#define NUIT_V {0.26f, 0.34f, 0.44f}, {0.34f, 0.40f, 0.54f}
#define DIFFUS {0.93f, 0.95f, 0.97f}
enum { C_KIVUNDA, C_KIVUNDA_COUVERT, C_MABILA, C_PINGA_COUVERT, C_CAMPS, C_MABILA_RUINES, C_CAMPS_PLUIE, C_GOMA, C_PINGA, C_LAC, C_NUIT, C_NUIT_PLUIE, C_GROTTE, C_AUBE_PLUIE, C_SOIR, C_COUCHANT, C_VOILE, C_VOILE_FORET, C_APREM, C_DORE, C_GOMA_CLAIR, C_CREPUSCULE, C_KIVUNDA_CLAIR, C_KIVUNDA_VOILE };
static const Climat CLIMATS[] = {
	[C_KIVUNDA] = {"journée normale", 0x4f7fb2, 0x86adcf, 0xc2d1da, 0xf6f6f2, 0xa2abb8, 0.62f, 0.30f, 0.88f, 0x9c9480, 0x2c3a4c, 0x503626, 0xa0a2a6, 0x64796f, 58, 126, SEC, NEUTRE, NEUTRE, 1.0f, 0},
	[C_KIVUNDA_COUVERT] = {"journée couverte", 0x7590a8, 0xa0b2c0, 0xc0cacf, 0xdfe3e5, 0xacb5be, 0.08f, 0.74f, 0.88f, 0x7c7c76, 0x363e48, 0x443026, 0xa6a8aa, 0x68786f, 52, 126, FRAIS, DIFFUS, DIFFUS, 0.70f, 0},
	[C_MABILA] = {"journée couverte", 0x7f93a4, 0xa6b2ba, 0xc2c6c4, 0xdcddda, 0xaab0b5, 0.10f, 0.74f, 0.86f, 0x7e7c74, 0x363c44, 0x443026, 0xa4a4a4, 0x667470, 50, 135, FRAIS, DIFFUS, DIFFUS, 0.70f, 0},
	[C_PINGA_COUVERT] = {"journée couverte, forêt d'altitude", 0x7a97ac, 0xa4b9c2, 0xc0ced0, 0xe0e6e5, 0xacb8bc, 0.12f, 0.74f, 0.88f, 0x7a7e76, 0x34404a, 0x3c3426, 0xa4a8a8, 0x587670, 50, 135, FRAIS, DIFFUS, DIFFUS, 0.70f, 0},
	[C_CAMPS] = {"journée normale, plaine claire", 0x5886b4, 0x94b4cc, 0xcad2d0, 0xf4f2ea, 0xaaaeb2, 0.70f, 0.28f, 0.80f, 0x9c9480, 0x2e3a48, 0x54402c, 0xa0a0a2, 0x748480, 60, 140, SEC, NEUTRE, NEUTRE, 1.0f, 0},
	[C_MABILA_RUINES] = {"journée légèrement couverte", 0x6a8cac, 0x9ab0c0, 0xc2cacc, 0xe6e7e4, 0xa6aeb5, 0.30f, 0.55f, 0.86f, 0x88857a, 0x323c48, 0x483426, 0xa2a2a4, 0x647672, 55, 140, FRAIS, NEUTRE, NEUTRE, 0.85f, 0},
	[C_CAMPS_PLUIE] = {"après la pluie", 0x6088ae, 0x98b2c4, 0xc2cdd0, 0xf0f1ee, 0x8c98a4, 0.42f, 0.36f, 0.92f, 0x8c887c, 0x323e4c, 0x44342a, 0xa0a2a4, 0x607a78, 60, 140, HUMIDE, {0.90f, 0.96f, 0.92f}, {0.94f, 0.94f, 0.95f}, 0.85f, 1},
	[C_GOMA] = {"journée couverte, ville volcanique", 0x7890a8, 0xa2b0bc, 0xbec6cb, 0xdde1e3, 0xaab3bc, 0.12f, 0.74f, 0.88f, 0x7e7e7a, 0x363e4a, 0x34322e, 0xa6a8aa, 0x66747c, 55, 140, FRAIS, DIFFUS, DIFFUS, 0.75f, 0},
	[C_PINGA] = {"journée normale, collines", 0x4a7eb0, 0x84aeca, 0xbfd2d6, 0xf6f7f3, 0xa0adb6, 0.58f, 0.32f, 0.88f, 0x9a947e, 0x2c3c4a, 0x443a26, 0xa0a4a4, 0x4e7a6c, 60, 140, SEC, NEUTRE, NEUTRE, 1.0f, 0},
	/* 26/12, dev : « ils doivent se battre pendant la nuit, pendant la pluie » : nuit bleue où l'on voit encore à 60 m, orage, grotte, aube, soir au camp */
	[C_NUIT] = {"nuit claire", 0x0b1524, 0x15243a, 0x26384e, 0x4a5a70, 0x1c2838, 0.55f, 0.35f, 0.70f, 0x4c5a74, 0x1c2a40, 0x141820, 0x48546a, 0x0e1826, 30, 96, NUIT, NUIT_V, 0.35f, 0},
	[C_NUIT_PLUIE] = {"nuit, orage", 0x0c121b, 0x141c27, 0x222c38, 0x343e4a, 0x121820, 0.02f, 0.75f, 0.92f, 0x445064, 0x1a2434, 0x12161c, 0x444e60, 0x0c141d, 16, 74, NUIT_H, NUIT_V, 0.20f, 2},
	[C_GROTTE] = {"grotte", 0x030405, 0x040506, 0x07090b, 0x0a0c0e, 0x050607, 0.0f, 0.5f, 1.0f, 0x6a5a44, 0x20242a, 0x1c1610, 0x4c463e, 0x050608, 7, 42, {0.62f, 0.56f, 0.50f}, {0.62f, 0.56f, 0.50f}, {0.40f, 0.40f, 0.40f}, {0.66f, 0.60f, 0.54f}, 0.10f, 0},
	[C_AUBE_PLUIE] = {"aube, pluie", 0x46566a, 0x68798a, 0x98a2a6, 0xb0b8bc, 0x5a6673, 0.03f, 0.72f, 0.90f, 0x7a7c80, 0x2e3844, 0x30281f, 0x86898e, 0x44545c, 34, 118, {0.62f, 0.62f, 0.66f}, {0.56f, 0.56f, 0.60f}, {0.62f, 0.68f, 0.70f}, {0.66f, 0.70f, 0.75f}, 0.40f, 2},
	[C_SOIR] = {"soir au camp", 0x38405e, 0x86685e, 0xd09062, 0xe0a57c, 0x5c4a56, 0.45f, 0.40f, 0.82f, 0xa87448, 0x343650, 0x3a2820, 0x9a8478, 0x40404e, 46, 130, {0.86f, 0.74f, 0.68f}, {0.88f, 0.76f, 0.70f}, {0.76f, 0.70f, 0.64f}, {0.86f, 0.75f, 0.70f}, 0.85f, 0},
	/* 27/12 : couchant repris d'après l'image de référence de dev : brume dorée pêche, bleu pâle en haut, au lieu d'un orange saturé partout */
	[C_COUCHANT] = {"soleil bas sur la plaine", 0x7fa3b4, 0xd6cda6, 0xf3cc92, 0xfbe6bc, 0xb99a86, 0.50f, 0.40f, 0.74f, 0xf0bc78, 0x5c6470, 0x5a4026, 0xa8947c, 0xb08a68, 58, 160, {1.10f, 0.97f, 0.78f}, {1.12f, 0.98f, 0.80f}, {1.16f, 1.02f, 0.70f}, {1.08f, 0.97f, 0.82f}, 1.0f, 0, {-0.55f, 0.30f, -0.78f}},
	/* 27/12, dev : « climat naturel, plus de nuages sombres partout » : ciel voilé où le bleu reste visible, fin d'après-midi, soir doré */
	[C_VOILE] = {"journée légèrement couverte", 0x5c8cb8, 0x92b4cc, 0xc6d2d6, 0xf2f3f0, 0xb2bac2, 0.40f, 0.44f, 0.80f, 0x928c7c, 0x303c4a, 0x4a3628, 0xa4a6a8, 0x66786f, 58, 130, {0.99f, 1.00f, 1.01f}, {1.01f, 1.03f, 1.04f}, {0.98f, 0.99f, 0.98f}, {0.98f, 0.99f, 1.00f}, 0.88f, 0},
	[C_VOILE_FORET] = {"éclaircies, forêt d'altitude", 0x5488b0, 0x8eb4c6, 0xc4d4d4, 0xf0f3f0, 0xaab6bc, 0.42f, 0.42f, 0.80f, 0x908c7a, 0x2e3c4a, 0x40382a, 0xa2a6a6, 0x54766c, 56, 138, {0.98f, 1.00f, 1.00f}, {1.00f, 1.02f, 1.03f}, {0.98f, 1.00f, 0.96f}, {0.98f, 1.00f, 1.00f}, 0.88f, 0},
	[C_APREM] = {"fin d'après-midi", 0x5c8cb4, 0xa4bcc4, 0xe2d2b0, 0xfcf0d8, 0xb4a8a4, 0.62f, 0.32f, 0.82f, 0xbc9c6c, 0x2e3a4c, 0x543c26, 0xa89e92, 0x7c7c68, 58, 140, {1.08f, 1.02f, 0.92f}, {1.12f, 1.05f, 0.94f}, {1.08f, 1.02f, 0.84f}, {1.06f, 1.00f, 0.90f}, 1.0f, 0},
	[C_DORE] = {"soir doré", 0x5a7ca4, 0xb8b4ae, 0xf0c896, 0xfadcb4, 0x9c8a90, 0.56f, 0.34f, 0.80f, 0xc8965c, 0x343c50, 0x4c3424, 0xa4968a, 0x7a7068, 56, 136, {1.04f, 0.94f, 0.84f}, {1.08f, 0.97f, 0.85f}, {1.04f, 0.95f, 0.78f}, {1.03f, 0.93f, 0.82f}, 1.0f, 0},
	[C_GOMA_CLAIR] = {"grand beau temps, Goma", 0x2f6fc0, 0x6ea6dc, 0xb4d0e4, 0xffffff, 0xb4c2d4, 0.66f, 0.26f, 0.92f, 0xa49c8a, 0x34465c, 0x4c443a, 0xacacac, 0x5a7c98, 120, 1000, NEUTRE, NEUTRE, NEUTRE, NEUTRE, 1.0f, 0},   /* 27/12, images de dev : ciel bleu, air clair, le volcan au bout de l'avenue */
	/* 27/12, image de dev « Kivunda-Nord » : air clair, colline habitée au fond ; soleil haut dans le dos quand on regarde l'église, comme dans outils/decor_village2.py */
	[C_KIVUNDA_CLAIR] = {"grand beau temps, Kivunda", 0x3a78c4, 0x7cb0e0, 0xbcd6e6, 0xffffff, 0xb6c4d4, 0.70f, 0.24f, 0.90f, 0xaca088, 0x34465a, 0x5a3c28, 0xa8a6a4, 0x6c8c98, 120, 950, NEUTRE, NEUTRE, NEUTRE, NEUTRE, 1.0f, 0, {0.500f, 0.740f, -0.450f}},
	[C_KIVUNDA_VOILE] = {"ciel voilé, Kivunda", 0x5c8cb8, 0x94b4cc, 0xc4d0d4, 0xf0f1ee, 0xaab2ba, 0.40f, 0.44f, 0.84f, 0x908a7c, 0x323e4c, 0x4e3828, 0xa2a4a6, 0x748a90, 90, 700, {0.95f, 0.95f, 0.97f}, {0.95f, 0.96f, 0.98f}, {0.94f, 0.95f, 0.96f}, {0.93f, 0.95f, 0.97f}, 0.85f, 0, {0.500f, 0.740f, -0.450f}},
	/* 27/12, dev : la bataille d'ouverture sur la prairie au crépuscule. Ciel, brume et sol viennent de pr_*.c ; ici, la lumière des soldats, des véhicules et de l'arme (celle des personnages de la prairie) */
	[C_CREPUSCULE] = {"crépuscule sur la prairie", 0x8d8b9e, 0xcfa698, 0xe9b89a, 0xf3d2b4, 0x9a8388, 0.50f, 0.40f, 0.0f, 0xffc890, 0x5c5e6c, 0x2c2620, 0x74707a, 0x9a8088, 14, 190, NEUTRE, NEUTRE, NEUTRE, NEUTRE, 1.0f, 0, {-0.9674f, 0.1478f, -0.2056f}},
	[C_LAC] = {"journée normale, rive du lac", 0x4a80b8, 0x84b0d2, 0xc4d6de, 0xf8f8f4, 0xa6b0bc, 0.68f, 0.28f, 0.86f, 0x9c9684, 0x2e3e50, 0x504430, 0xa2a4a8, 0x5e8086, 65, 140, SEC, NEUTRE, NEUTRE, 1.0f, 0},
};
/* le temps suit l'histoire : beau temps, puis couvert à l'arrivée du char (03 et 04) ; averse passée avant la mission 10 */
/* 27/12 : une journée continue pour Kivunda et la fuite (matin bleu, voile à l'arrivée du char, fin d'après-midi sur la route, soir doré à la rivière), puis la nuit des barques */
static const signed char CLIMAT_MISSION[CLIMAT_DL] = {-1, C_KIVUNDA_CLAIR, C_KIVUNDA_CLAIR, C_KIVUNDA_VOILE, C_KIVUNDA_VOILE, C_APREM, C_APREM, C_DORE, C_CAMPS, C_MABILA_RUINES, C_CAMPS_PLUIE, C_GOMA_CLAIR, C_PINGA, C_LAC, C_NUIT, C_NUIT_PLUIE, C_NUIT_PLUIE, C_CAMPS, C_VOILE, C_CREPUSCULE};
const Climat *climat; u32 climat_lointain;

/* pack 04, éclairage : part du relief dans la couleur du lointain (0,30 avant : les derniers arbres étaient plus pâles que les collines derrière eux) */
#define LOINTAIN_K 0.60f
unsigned int climat_ambiante(float d2, int plus) {   /* personnages et véhicules : ambiance du climat, un peu relevée avec la distance, sans palier (avant : sauts à 18 et 30 m) */
	u32 a = climat ? climat->ambiance : 0x9a9a9a, r = 0xff000000; float t = (sqrtf(d2) - 12) / 28; t = t < 0 ? 0 : t > 1 ? 1 : t; t = t * t * (3 - 2 * t);
	int m = plus + (int)(((climat && climat->vue > 180 && climat->debut < 20 ? 84 : 42) - plus) * t);   /* prairie au crépuscule : les soldats lointains prennent plus de lumière du ciel, on les distingue de l'herbe */
	for (int s = 0; s < 24; s += 8) { int v = (int)(a >> s & 255) + m; r |= (u32)(v > 255 ? 255 : v) << (16 - s); }
	return r;
}
unsigned int climat_abgr(u32 c) { return 0xff000000 | (c & 0xff) << 16 | (c & 0xff00) | (c >> 16 & 0xff); }
static u32 mel(u32 a, u32 b, float k) {   /* deux couleurs de même ordre d'octets */
	u32 r = 0; if (k < 0) k = 0; if (k > 1) k = 1;
	for (int s = 0; s < 32; s += 8) { float x = a >> s & 255, y = b >> s & 255; r |= (u32)(x + (y - x) * k + 0.5f) << s; }
	return r;
}

/* dôme : 32 secteurs, 9 anneaux ; le même maillage sert au dégradé puis aux nuages (1 088 triangles en tout, contre 3 360 pour l'ancien ciel) */
#define SECT 32
#define ANN 9
#define NIDX (SECT * (ANN - 1) * 6)
#define NL 512
#define NH 256
#define ELEV_MAX 72.0f   /* haut de la texture de nuages (outils/nuages.py) */
typedef struct { float u, v; u32 c; float x, y, z; } S;
static const float EL[ANN] = {-3, 1.5f, 6, 12, 20, 31, 45, 62, 90};   /* 90 : le dôme est fermé (à 80, un rond gris apparaissait quand on regarde droit en l'air) */
static S fond[ANN * (SECT + 1)] __attribute__((aligned(16))), nues[ANN * (SECT + 1)] __attribute__((aligned(16)));
static u16 idx[NIDX] __attribute__((aligned(16)));
static u32 palette[256] __attribute__((aligned(16)));
static u8 *nuages; static int essaye;

static void preparer(void) {
	const Climat *c = climat; u32 ze = climat_abgr(c->zenith), mi = climat_abgr(c->milieu), ho = climat_abgr(c->horizon);
	if (!essaye) {   /* une seule lecture, gardée pour toutes les cartes */
		essaye = 1; FILE *f = fopen("data/nuages.bin", "rb");
		if (f) {
			u8 *brut = memalign(16, NL * NH); nuages = memalign(16, NL * NH);
			if (!brut || !nuages || fread(brut, 1, NL * NH, f) != NL * NH) { free(nuages); nuages = 0; }
			else {   /* swizzle : blocs de 16 octets x 8 lignes */
				u8 *d = nuages;
				for (int by = 0; by < NH; by += 8) for (int bx = 0; bx < NL; bx += 16) for (int j = 0; j < 8; j++) for (int i = 0; i < 16; i++) *d++ = brut[(by + j) * NL + bx + i];
				sceKernelDcacheWritebackRange(nuages, NL * NH);
			}
			free(brut); fclose(f);
		}
	}
	for (int j = 0; j < ANN; j++) for (int i = 0; i <= SECT; i++) {
		float a = i * 6.2831853f / SECT, e = EL[j] * 0.01745329f, x = cosf(a) * cosf(e), y = sinf(e), z = sinf(a) * cosf(e);
		float t = EL[j] <= 0 ? 0 : EL[j] / 80.0f; u32 col = t < 0.28f ? mel(ho, mi, t / 0.28f) : mel(mi, ze, (t - 0.28f) / 0.72f);
		if (SOLEIL_BAS(c)) { float q = x * c->dir[0] + y * c->dir[1] + z * c->dir[2]; if (q > 0) col = mel(col, 0xffa0e4ff, q * q * q * 0.80f); }   /* le ciel s'éclaire autour du soleil bas */
		float s = c->dir[1] > 0 ? x * c->dir[0] + y * c->dir[1] + z * c->dir[2] : x * 0.45f + y * 0.80f + z * 0.40f; if (s > 0.6f && c->g_ombre > 0.8f && !SOLEIL_BAS(c)) col = mel(col, 0xfff0f6f8, (s - 0.6f) * 0.55f);   /* ciel un peu plus clair du côté du soleil */
		S *o = &fond[j * (SECT + 1) + i], *n = &nues[j * (SECT + 1) + i];
		*o = (S){0, 0, col, x * 440, y * 440, z * 440}; *n = *o; n->u = (float)i * 2 / SECT; n->v = 1 - EL[j] / ELEV_MAX;
		float al = EL[j] < 2 ? 0 : EL[j] < 7 ? 0.45f : EL[j] < 13 ? 0.85f : EL[j] < 50 ? 1 : EL[j] < 65 ? 0.7f : 0;   /* les nuages s'effacent dans le lointain et au zénith */
		n->c = (u32)(al * 255) << 24 | 0xffffff;
	}
	int k = 0;
	for (int j = 0; j < ANN - 1; j++) for (int i = 0; i < SECT; i++) { u16 a = j * (SECT + 1) + i, b = a + 1, d = a + SECT + 1, e = d + 1; idx[k++] = a; idx[k++] = d; idx[k++] = e; idx[k++] = a; idx[k++] = e; idx[k++] = b; }
	for (int i = 0; i < 256; i++) {
		float q = ((i >> 3) / 31.0f - c->seuil) / c->bord; q = q < 0 ? 0 : q > 1 ? 1 : q; q = q * q * (3 - 2 * q) * c->opacite;
		palette[i] = (mel(climat_abgr(c->nuage_sombre), climat_abgr(c->nuage_clair), (i & 7) / 7.0f) & 0xffffff) | (u32)(q * 255) << 24;
	}
	sceKernelDcacheWritebackRange(fond, sizeof fond); sceKernelDcacheWritebackRange(nues, sizeof nues); sceKernelDcacheWritebackRange(idx, sizeof idx); sceKernelDcacheWritebackRange(palette, sizeof palette);
}

int climat_dl = -1;   /* climat de la mission téléchargée */
int climat_nomme(const char *nom) {   /* noms utilisables dans mission.dat, dans l'ordre de l'énumération */
	static const char *const noms[] = {"beau", "couvert", "mabila", "foret", "plaine", "ruines", "apres_pluie", "goma", "collines", "lac", "nuit", "orage", "grotte", "aube", "soir", "couchant", "voile", "eclaircies", "apres_midi", "soir_dore", "beau_goma", "crepuscule", "beau_kivunda", "voile_kivunda"};
	for (int i = 0; i < (int)(sizeof noms / sizeof *noms); i++) if (!strcmp(noms[i], nom)) return i;
	return -1;
}
static int climat_mission; static void climat_poser(int k);
void climat_choisir(int mission) { climat_mission = mission; climat_poser(mission >= 1 && mission < CLIMAT_DL ? CLIMAT_MISSION[mission] : mission == CLIMAT_DL ? climat_dl : -1); }
void climat_forcer(const char *nom) { if (nom) climat_poser(climat_nomme(nom)); else climat_choisir(climat_mission); }
static void climat_poser(int k) {
#ifdef TEST_CLIMAT   /* test : forcer un climat (rang dans CLIMATS) */
	if (k >= 0) k = TEST_CLIMAT;
#endif
	climat = k < 0 ? 0 : &CLIMATS[k];
	/* 27/12 : une carte entourée de vraies collines (data/*_loin.bin) se voit loin, sauf la nuit, sous l'orage ou au petit matin pluvieux */
	static Climat ouvert; if (climat && lointain_present() && climat->vue > 119 && climat->vue < 400) { ouvert = *climat; ouvert.debut = 130; ouvert.vue = 1100; climat = &ouvert; }
	if (climat) lointain_teinter(climat->g_mur);
	if (climat) { climat_lointain = mel(climat_abgr(climat->horizon), climat_abgr(climat->relief), LOINTAIN_K); preparer(); }
	monde_climat(climat);
}

static void soleil_dessiner(const float *dl) { const float d[3] = {dl[0] * 1.03f, dl[1] * 0.52f, dl[2] * 1.03f};   /* dessiné plus bas que la lumière : il touche presque les collines */
   /* disque du soleil et ses deux halos, face à l'œil */
	typedef struct { u32 c; float x, y, z; } V; enum { N = 20 };
	static const struct { float r; u32 c, b; } K[3] = {{130, 0x6060b0f0, 0x0060b0f0}, {52, 0xb090d8ff, 0x0090d8ff}, {19, 0xffe8fcff, 0xe0c0f4ff}};
	float l = sqrtf(d[0] * d[0] + d[2] * d[2]), ux = -d[2] / l, uz = d[0] / l, vx = -d[0] / l * d[1], vy = l, vz = -d[2] / l * d[1], X = d[0] * 425, Y = d[1] * 425, Z = d[2] * 425;
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff);
	for (int k = 0; k < 3; k++) {
		V *v = sceGuGetMemory((N + 2) * sizeof(V)); v[0] = (V){K[k].c, X, Y, Z};
		for (int i = 0; i <= N; i++) { float a = i * 6.2831853f / N, c = cosf(a) * K[k].r, s = sinf(a) * K[k].r; v[i + 1] = (V){K[k].b, X + ux * c + vx * s, Y + vy * s, Z + uz * c + vz * s}; }
		sceGuDrawArray(GU_TRIANGLE_FAN, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, N + 2, 0, v);
	}
	sceGuDisable(GU_BLEND);
}
void climat_ciel(float ex, float ey, float ez) {
	const int F = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 t = {ex, ey, ez}; sceGumTranslate(&t); sceGumUpdateMatrix();
	sceGuDisable(GU_FOG); sceGuDepthMask(GU_TRUE); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_BLEND);
	sceGuDrawArray(GU_TRIANGLES, F, NIDX, idx, fond);
	if (nuages) {
		sceGuEnable(GU_TEXTURE_2D); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
		sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, palette); sceGuTexMode(GU_PSM_T8, 0, 0, 1); sceGuTexImage(0, NL, NH, NL, nuages); sceGuTexFlush();
		sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_REPEAT, GU_CLAMP);
		sceGuTexScale(1, 1); sceGuTexOffset((sceKernelGetSystemTimeLow() >> 10 & 0x3fffff) * (1.0f / 0x400000) * 2.0f, 0);   /* dérive lente : un tour en 72 minutes */
		sceGuDrawArray(GU_TRIANGLES, F, NIDX, idx, nues);
		sceGuTexOffset(0, 0); sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_BLEND);
		monde_tex_oublier();
	}
	if (SOLEIL_BAS(climat)) soleil_dessiner(climat->dir);
	sceGuDepthMask(GU_FALSE); sceGuEnable(GU_FOG); sceGuEnable(GU_CULL_FACE);
}
