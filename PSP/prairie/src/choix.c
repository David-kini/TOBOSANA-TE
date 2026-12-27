/* « Qui marche dans la prairie ? » : les dix personnages debout côte à côte dans une clairière, face à la caméra, la vallée derrière eux. */
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <pspctrl.h>
#include <pspkernel.h>
#include "prairie.h"
#include "hud.h"

#define LIGNE_X 0.0f
#define LIGNE_Z 45.5f
#define PAS_X 1.75f
static Acteur rang[MAX_ACTEURS]; static int ici, premier, visage, montre; static float vue, pres, tour, duree, attente, entree;
typedef struct { u32 c; s16 x, y, z, _p; } SommetC;
static Tex ecussons; static int ecussons_ok;
int choix_charger(const char *chemin) { FILE *f = fopen(chemin, "rb"); if (!f) return -1; ecussons_ok = !tex_lire(f, &ecussons, 0); fclose(f); sceKernelDcacheWritebackAll(); return ecussons_ok ? 0 : -2; }
static const int GESTES[5] = {G_CALME, G_VISE, G_GENOU, G_MARCHE, G_COURSE};

#define AVANCE 1.45f          /* celui que l'on regarde fait deux pas en avant du rang */
static float pas_[MAX_ACTEURS];
static V3 place(int i) { float x = LIGNE_X + (i - (nb_persos - 1) * .5f) * PAS_X, z = LIGNE_Z - ((i & 1) ? .30f : 0) + pas_[i]; return (V3){x, terrain_y(x, z), z}; }
void choix_ouvrir(int p) {
	premier = p; ici = moi; vue = ici; pres = visage = montre = 0; tour = duree = attente = entree = 0;
	for (int i = 0; i < nb_persos; i++) { Acteur *a = &rang[i]; memset(a, 0, sizeof *a); pas_[i] = i == ici ? AVANCE : 0; a->perso = i; a->sol = -1; a->ampleur = 1; a->pos = place(i); a->cap = -.10f; a->temps = alea() * geste_duree(G_CALME); a->mini = i != ici; }
}
int choix_maj(float dt, float t, u32 b, u32 n, float ax) {
	(void)t; entree += dt; attente -= dt; int d = ((n & PSP_CTRL_RIGHT) ? 1 : 0) - ((n & PSP_CTRL_LEFT) ? 1 : 0); if (!d && fabsf(ax) > .5f && attente <= 0) d = ax > 0 ? 1 : -1;
	if (d) { ici = (ici + d + nb_persos) % nb_persos; tour = 0; duree = 0; montre = 0; attente = .34f; }
	if (n & (PSP_CTRL_TRIANGLE | PSP_CTRL_UP | PSP_CTRL_DOWN)) visage = (n & PSP_CTRL_TRIANGLE) ? !visage : (n & PSP_CTRL_UP) ? 1 : 0;
	if (n & PSP_CTRL_SQUARE) { montre = (montre + 1) % 5; duree = 0; }
	tour += ((b & PSP_CTRL_RTRIGGER ? 1 : 0) - (b & PSP_CTRL_LTRIGGER ? 1 : 0)) * dt * 2.6f; duree += dt;
	vue += (ici - vue) * borner(dt * 6.5f, 0, 1); pres += (visage - pres) * borner(dt * 5, 0, 1);
	for (int i = 0; i < nb_persos; i++) {
		Acteur *a = &rang[i]; int lui = i == ici; float v = borner(((lui ? AVANCE : 0) - pas_[i]) * 4.5f, -1.5f, 2.1f); if (fabsf(v) < .12f) { v = 0; } pas_[i] += v * dt; a->pos = place(i); a->mini = lui || pas_[i] > .25f ? 0 : 1;      /* il sort du rang, l'autre y retourne à reculons */
		int g = lui ? GESTES[montre] : G_CALME; a->vitesse = g == G_MARCHE ? 1.3f : g == G_COURSE ? 4.5f : 0; if (fabsf(v) > .35f) { g = G_MARCHE; a->vitesse = v; } acteur_geste(a, g);
		float but = -.10f + (lui ? tour + (montre == 1 || montre == 2 ? .55f : montre >= 3 ? .75f : 0) : 0); a->cap = vers_angle(a->cap, but, dt * (lui && fabsf(tour) > .01f ? 6 : 3.2f)); a->studio += ((lui ? .62f : .10f) - a->studio) * borner(dt * 5, 0, 1);
		V3 c = cam.pos; acteur_regarder(a, dt, lui && (montre == 0 || montre >= 3), c); acteur_animer(a, dt);
	}
	if (n & PSP_CTRL_CROSS) return ici; if ((n & (PSP_CTRL_CIRCLE | PSP_CTRL_START)) && !premier) return -2; return -1;
}
/* il est à droite de l'image, son nom à gauche ; de près, le visage */
void choix_camera(V3 *pos, float *cap, float *tang, float *fov) {
	float x = LIGNE_X + (vue - (nb_persos - 1) * .5f) * PAS_X, z = LIGNE_Z + AVANCE - .15f, k = adoucir(pres), d = 4.7f + (1.22f - 4.7f) * k, h = 1.34f + (1.64f - 1.34f) * k, vers = .86f + (1.575f - .86f) * k, cote = .98f + (.215f - .98f) * k;
	static float y; float s = terrain_y(x, z); y = entree < .05f ? s : y + (s - y) * .12f; *fov = 32 - 2 * k; *cap = PI + .015f; *tang = atan2f(vers - h, d); *pos = (V3){x - cote, y + h, z + d};
}
int choix_liste(Acteur **l) { for (int i = 0; i < nb_persos; i++) l[i] = &rang[i]; return nb_persos; }

void choix_ecran(float t) {
	(void)t; static const u32 teinte[4] = {0xc8d6e6, 0xe0a060, 0x5a5ae8, 0x9aa4ae}; int g = ici == 0 ? 0 : 1 + (ici - 1) / 3; float a = borner(entree * 2, 0, 1); u32 o = (u32)(255 * a) << 24, o2 = (u32)(190 * a) << 24;
	hud_degrade(0, 0, 480, 48, (u32)(110 * a) << 24 | 0x0a0608, 0x000a0608); hud_degrade(0, 228, 480, 44, 0x000a0608, (u32)(140 * a) << 24 | 0x0a0608);
	/* fond du nom : une ombre douce qui s'efface vers la droite, le haut et le bas */
	enum { NX = 6, NY = 6 }; SommetC *v = sceGuGetMemory(NY * (NX + 1) * 2 * sizeof(SommetC)), *s = v;
	for (int j = 0; j < NY; j++) for (int i = 0; i <= NX; i++) for (int m = 0; m < 2; m++) { float x = i / (float)NX, y = (j + m) * 2 / (float)NY - 1, k = (1 - adoucir(x)) * adoucir((1 - fabsf(y)) * 1.35f); *s++ = (SommetC){(u32)(158 * a * k) << 24 | 0x0a0608, (s16)(250 * x), (s16)(140 + 92 * y), 0, 0}; }
	sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); for (int j = 0; j < NY; j++) sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, (NX + 1) * 2, 0, v + j * (NX + 1) * 2); sceGuEnable(GU_TEXTURE_2D);
	hud_texte(20, 14, "Qui marche dans la prairie ?", 2, o | 0xd6e2ee, 0);
	/* écusson du groupe, puis le nom */
	const char *gr = perso_groupe(ici); int x = 20;
	if (ecussons_ok) {
		static const u8 cases[4] = {3, 0, 1, 2}; int e = cases[g]; struct { float u, v; u32 c; float x, y, z; } *w = sceGuGetMemory(2 * sizeof *w);
		w[0].u = e * 64 + 7; w[0].v = 2; w[1].u = e * 64 + 57; w[1].v = 62; for (int i = 0; i < 2; i++) { w[i].c = o | 0xffffff; w[i].x = 20 + i * 30; w[i].y = 114 + i * 36; w[i].z = 0; }
		tex_mettre(&ecussons, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuDrawArray(GU_SPRITES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2, 0, w); hud_debut(); x = 58;
	} else hud_rect(20, 118, 3, 38, o | teinte[g]);
	hud_texte(x, 114, gr[0] ? gr : "HÉROS", 1, o | teinte[g], 0); hud_texte(x, 130, perso_nom(ici), 2, o | 0xe6eef6, 0);
	for (int i = 0; i < nb_persos; i++) { int s = i == ici; hud_rect(20 + i * 12, 167, s ? 9 : 6, 3, (s ? o : o2) | (s ? 0x7ab8f0 : 0x8a949e)); }
	hud_texte(20, 236, premier ? "Gauche, droite : changer     Croix : le choisir" : "Gauche, droite : changer     Croix : le choisir     Rond : retour", 1, o | 0xd6dee8, 0);
	hud_texte(20, 251, "L et R : le tourner     Triangle : voir le visage     Carré : ses gestes", 1, o2 | 0xd6dee8, 0);
}
