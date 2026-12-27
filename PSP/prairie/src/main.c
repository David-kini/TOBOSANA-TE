/* La prairie au crépuscule : petite zone jouable à part, avec Patrick seul. Même moteur PSP que MAKILA. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pspkernel.h>
#include <pspdisplay.h>
#include <pspctrl.h>
#include <psppower.h>
#include <psprtc.h>
#include "prairie.h"
#include "hud.h"
#include "son.h"
#include "callbacks.h"

PSP_MODULE_INFO("MAKILA prairie", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(-2048);

static int effets = 1, compteur, hud = 1;
static int herbe_mode;                                 /* 0 automatique (s'allège si la console peine), 1 légère, 2 normale, 3 maximale */
static const float QUALITES[4] = {1, .62f, 1, 1.5f};
/* fichier d'essai facultatif (captures automatiques) : point de vue fixe, heure de l'animation */
static struct { int actif, cam; float x, y, z, cap, tang, fov; int pos; float px, pz, pcap; int stats, sans, journal; char geste[20]; } essai;
static void lire_essai(void) {
	FILE *f = fopen("essai.cfg", "r"); if (!f) return; char l[128]; essai.actif = 1;
	while (fgets(l, sizeof l, f)) {
		if (sscanf(l, "cam %f %f %f %f %f %f", &essai.x, &essai.y, &essai.z, &essai.cap, &essai.tang, &essai.fov) == 6) essai.cam = 1;
		if (sscanf(l, "pos %f %f %f", &essai.px, &essai.pz, &essai.pcap) == 3) essai.pos = 1;
		sscanf(l, "stats %d", &essai.stats); sscanf(l, "journal %d", &essai.journal); sscanf(l, "sans %d", &essai.sans); sscanf(l, "vue %d", &joueur_vue); sscanf(l, "qualite %f", &herbe_qualite); sscanf(l, "geste %19s", essai.geste);
	}
	fclose(f);
}
static void message(const char *a, const char *b) {
	image_debut(0xff000000); hud_debut(); hud_texte(240, 122, a, 2, 0xffc8d2dc, 1); if (b) hud_texte(240, 150, b, 1, 0xff8a94a0, 1); image_fin();
}
static void arret(const char *quoi, int code) {
	char t[96]; snprintf(t, sizeof t, "%s (%d)", quoi, code);
	while (running()) if (code == -4) message("Mémoire insuffisante", "Il faut une PSP-2000 ou plus récente, ou PPSSPP réglé sur ce modèle"); else message("Fichier manquant ou abîmé", t);
	sceKernelExitGame();
}

int main(void) {
	scePowerSetClockFrequency(333, 333, 166); setupCallbacks(); gu_demarrer(); hud_init();
	sceCtrlSetSamplingCycle(0); sceCtrlSetSamplingMode(PSP_CTRL_MODE_ANALOG);
	message("Prairie au crépuscule", "Chargement"); lire_essai();
	int r; if ((r = herbe_charger("data/herbe.bin"))) arret("data/herbe.bin", r);
	if ((r = terrain_charger("data/terrain.bin"))) arret("data/terrain.bin", r);
	if ((r = decor_charger("data/decor.bin"))) arret("data/decor.bin", r);
	if ((r = joueur_charger())) arret("data/patrick.mkm", r);
	effets_charger("data/effets.bin"); son_init("data/sons.bin");
	joueur_poser(-2.2f, 20.5f, PI); if (essai.pos) joueur_poser(essai.px, essai.pz, essai.pcap * PI / 180);
	if (essai.geste[0]) joueur_geste_essai(essai.geste);

	u64 avant; sceRtcGetCurrentTick(&avant); u32 av = 0; float t = 0, dt = 1 / 60.0f, intro = essai.actif ? 99 : 0, ips = 60; int pause = 0, choix = 0; float aide = 0;
	while (running()) {
		u64 m; sceRtcGetCurrentTick(&m); float d = (m - avant) / 1000000.0f; avant = m; ips += (1 / (d + 1e-5f) - ips) * .05f; dt += (borner(d, 1 / 90.0f, 1 / 12.0f) - dt) * .35f;
		SceCtrlData c; sceCtrlPeekBufferPositive(&c, 1); u32 n = c.Buttons & ~av; av = c.Buttons;
		float ax = (c.Lx - 127.5f) / 127.5f, ay = (c.Ly - 127.5f) / 127.5f, l = sqrtf(ax * ax + ay * ay); if (l < .24f) ax = ay = 0; else { float k = (l - .24f) / .76f / l; ax *= k; ay *= k; }
		if (n & PSP_CTRL_START) { if (intro < 8) intro = 8; else { pause = !pause; choix = 0; } }
		if (n & PSP_CTRL_SELECT) hud = !hud;
		if (pause) {
			if (n & PSP_CTRL_DOWN) choix = (choix + 1) % 5; if (n & PSP_CTRL_UP) choix = (choix + 4) % 5;
			int plus = (n & (PSP_CTRL_CROSS | PSP_CTRL_RIGHT)) ? 1 : (n & PSP_CTRL_LEFT) ? -1 : 0;
			if (n & PSP_CTRL_CIRCLE) pause = 0;
			if (plus) switch (choix) {
				case 0: if (n & PSP_CTRL_CROSS) pause = 0; break;
				case 1: herbe_mode = (herbe_mode + (plus > 0 ? 1 : 3)) % 4; herbe_qualite = QUALITES[herbe_mode]; break;
				case 2: effets = !effets; break;
				case 3: compteur = !compteur; break;
				case 4: if (n & PSP_CTRL_CROSS) sceKernelExitGame(); break;
			}
		} else {
			t += dt; aide += dt; if (intro < 8) { intro += dt; if (n & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) intro = 8; }
			joueur_maj(dt, intro < 7 ? 0 : c.Buttons, intro < 7 ? 0 : n, intro < 7 ? 0 : ax, intro < 7 ? 0 : ay);
			effets_maj(dt, t);
			if (!herbe_mode && !essai.actif && t > 3) { if (ips < 50) herbe_qualite = fmaxf(herbe_qualite - .10f * dt, .45f); else if (ips > 57 && herbe_qualite < 1) herbe_qualite = fminf(herbe_qualite + .02f * dt, 1); }
		}
		V3 p; float cap, tang, fov; joueur_camera(dt, &p, &cap, &tang, &fov);
		if (intro < 8) {   /* ouverture : le point de vue de l'image, puis la caméra descend derrière Patrick */
			float k = adoucir((intro - 3.6f) / 4.2f); V3 q = {0, terrain_y(0, 35) + 5.6f, 35 - intro * .12f};
			p.x = q.x + (p.x - q.x) * k; p.y = q.y + (p.y - q.y) * k; p.z = q.z + (p.z - q.z) * k; cap = PI + (cap - PI) * k; tang = -.192f + (tang + .192f) * k; fov = 36 + (fov - 36) * k;
		}
		if (essai.cam) { p = (V3){essai.x, essai.y + terrain_y(essai.x, essai.z), essai.z}; cap = essai.cap * PI / 180; tang = essai.tang * PI / 180; fov = essai.fov; }
		cam_regler(p, cap, tang, fov);
		V3 av3 = {sinf(joueur_cap), 0, cosf(joueur_cap)}; if (!pause) herbe_maj(dt, t, joueur_pos, av3, joueur_vitesse);

		stat_tris = stat_appels = 0;
		image_debut(decor_brume(cam.av.x, cam.av.z)); cam_matrices();
		decor_fond(t); terrain_dessiner(); terrain_voile(); decor_vallee(t); decor_arbres(0); effets_vallee(t); decor_arbres(1); joueur_dessiner(); if (!(essai.sans & 1)) herbe_dessiner(t); effets_dessiner(t); if (!(essai.sans & 2)) effets_image(effets);
		hud_debut();
		if (intro < 8 && hud) {
			float a = borner(intro / 1.2f, 0, 1) * borner((5.5f - intro) / 1.2f, 0, 1); int o = (int)(255 * a);
			if (o > 4) { hud_texte(24, 208, "MAKILA", 1, (u32)o << 24 | 0x8aa6c4, 0); hud_texte(24, 222, "Prairie au crépuscule", 2, (u32)o << 24 | 0xc8d6e6, 0); }
		} else if (hud && !pause && aide < 22 && !essai.actif) {
			float a = borner((22 - aide) / 2, 0, 1); int o = (int)(200 * a); u32 co = (u32)o << 24 | 0xd6dee8;
			hud_texte(12, 238, "Stick : marcher     Croix : courir     Rond : s’accroupir     Carré : lever l’arme", 1, co, 0);
			hud_texte(12, 253, "L et R : tourner la vue     Triangle : changer de vue     Start : pause", 1, co, 0);
		}
		if (pause) {
			static const char *herbes[4] = {"automatique", "légère", "normale", "maximale"}; char tx[5][64];
			snprintf(tx[0], 64, "Reprendre"); snprintf(tx[1], 64, "Herbe : %s", herbes[herbe_mode]); snprintf(tx[2], 64, "Lueur du soir : %s", effets ? "oui" : "non"); snprintf(tx[3], 64, "Images par seconde : %s", compteur ? "affichées" : "cachées"); snprintf(tx[4], 64, "Quitter");
			hud_rect(0, 0, 480, 272, 0x90080606); hud_texte(240, 60, "Pause", 2, 0xffd6e2ee, 1);
			for (int i = 0; i < 5; i++) hud_texte(240, 100 + i * 20, tx[i], 1, i == choix ? 0xff7ab8f0 : 0xffb0b8c0, 1);
		}
		if (compteur || essai.stats) { char s[96]; snprintf(s, sizeof s, "%.0f i/s  %d tri  %d appels  %d touffes  %d tris  VRAM %u Ko", ips, stat_tris, stat_appels, herbe_cartes, herbe_tris_refaits, gu_vram_libre() / 1024); hud_texte(6, 4, s, 1, 0xff60ffff, 0); }
		if (essai.journal) {   /* relevé des essais : place, charge de la puce graphique, mémoire */
			static FILE *j; static int im; if (!j) j = fopen("journal.txt", "w");
			if (j && im++ % 30 == 0) { fprintf(j, "%.1f ips %.0f tri %d appels %d touffes %d tris %d x %.1f z %.1f bord %.1f y %.2f cap %.0f libre %d\n", t, ips, stat_tris, stat_appels, herbe_cartes, herbe_tris_refaits, joueur_pos.x, joueur_pos.z, terrain_bord(joueur_pos.x, joueur_pos.z), joueur_pos.y, vue_cap * 180 / PI, (int)sceKernelTotalFreeMemSize() / 1024); fflush(j); }
		}
		image_fin();
	}
	sceKernelExitGame(); return 0;
}
