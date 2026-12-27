/* La prairie au crépuscule : petite zone jouable à part. On choisit qui marche : Patrick ou l'un des neuf soldats de l'image. Même moteur PSP que MAKILA. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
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
static const float QUALITES[4] = {1, .62f, 1, 1.5f}, VUE_TANG[4] = {-.10f, -.20f, -.235f, -.05f};
#define NB_LIGNES 11
/* fichier d'essai facultatif (captures automatiques) : point de vue fixe, heure de l'animation */
static struct { int actif, cam; float x, y, z, cap, tang, fov; int pos; float px, pz, pcap; int stats, sans, journal, perso, choix, seul, arme, posture, menu; float studio, coup; } essai;
static void lire_essai(void) {
	essai.choix = essai.arme = -1; essai.coup = -1; FILE *f = fopen("essai.cfg", "r"); if (!f) return; char l[128]; essai.actif = 1;
	while (fgets(l, sizeof l, f)) {
		if (sscanf(l, "cam %f %f %f %f %f %f", &essai.x, &essai.y, &essai.z, &essai.cap, &essai.tang, &essai.fov) == 6) essai.cam = 1;
		if (sscanf(l, "suivre %f %f %f %f %f %f", &essai.cap, &essai.x, &essai.y, &essai.z, &essai.tang, &essai.fov) == 6) essai.cam = 2;      /* caméra qui accompagne : cap, distance, hauteur, écart, tangage, champ */
		if (sscanf(l, "pos %f %f %f", &essai.px, &essai.pz, &essai.pcap) == 3) essai.pos = 1;
		sscanf(l, "stats %d", &essai.stats); sscanf(l, "journal %d", &essai.journal); sscanf(l, "sans %d", &essai.sans); sscanf(l, "vue %d", &joueur_vue); sscanf(l, "qualite %f", &herbe_qualite); sscanf(l, "geste %d", &joueur_geste);
		sscanf(l, "perso %d", &essai.perso); sscanf(l, "choix %d", &essai.choix); sscanf(l, "seul %d", &essai.seul); sscanf(l, "finesse %d", &persos_finesse); sscanf(l, "vise %d", &joueur_arme); sscanf(l, "arme %d", &essai.arme); sscanf(l, "posture %d", &essai.posture); sscanf(l, "menu %d", &essai.menu); sscanf(l, "studio %f", &essai.studio);
	}
	fclose(f);
}
/* en bas à droite : l'arme, son calibre, ce qui reste dans le chargeur ; au milieu, le réticule quand on vise */
static void hud_arme(int complet) {
	const Acteur *a = &acteurs[moi]; const Arme *r = &armes[a->arme]; float v = joueur_arme_vue > 0 || !complet ? 1 : .80f; u32 o = (u32)(235 * v) << 24, o2 = (u32)(175 * v) << 24; int feu = r->famille <= F_COURT; char t[32];
	if (complet) {
		ombre_douce(480, 290, 238, 62, 150 * v); hud_debut(); hud_texte(468, 238, armes[a->suivante].nom, 1, o | 0xe6eef6, 2); hud_texte(468, 252, armes[a->suivante].calibre, 1, o2 | 0xc8d6e6, 2);
		if (feu && a->suivante == a->arme) { snprintf(t, sizeof t, a->recharge_t > 0 && r->tir != 2 ? "..." : "%d", balles[a->arme]); int bas = balles[a->arme] * 5 <= r->chargeur; hud_texte(392, 212, t, 2, o | (bas ? 0x6a78f0 : 0xffffff), 2); snprintf(t, sizeof t, "/ %d", r->chargeur); hud_texte(396, 218, t, 1, o2 | 0xc8d6e6, 0); }
	}
	if (joueur_vise()) {
		static float e; float but = 5 + r->ecart * 160 + tirs_secousse * 30 + fminf(joueur_vitesse, 2) * 2; e += (but - e) * .25f; int d = (int)e; u32 c = 0xc8f0f4f8, n = 0x70000000; static const s8 q[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
		for (int i = 0; i < 4; i++) { int x = 240 + q[i][0] * d, y = 136 + q[i][1] * d, l = q[i][0] ? 5 : 1, h = q[i][0] ? 1 : 5; if (q[i][0] < 0) x -= 4; if (q[i][1] < 0) y -= 4; hud_rect(x - 1, y - 1, l + 2, h + 2, n); hud_rect(x, y, l, h, c); } hud_rect(240, 136, 1, 1, c);
	}
	if (complet) arme_icone(a->suivante, 424, 208, 46, o | 0xffffff);
	hud_debut();
}
/* temps passé dans chaque partie d'une image, en millièmes de seconde (relevé des essais) */
enum { T_JEU, T_HERBE, T_POSES, T_FOND, T_OMBRES, T_PERSOS, T_TOUFFES, T_EFFETS, T_ATTENTE, NB_T }; static float temps_[NB_T]; static u32 chrono;
static void tic(int k) { u32 m = sceKernelGetSystemTimeLow(); if (k >= 0) temps_[k] += ((m - chrono) / 1000.0f - temps_[k]) * .1f; chrono = m; }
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
	if ((r = persos_charger("data/persos.bin"))) arret("data/persos.bin", r);
	if ((r = armes_charger("data/armes.bin", "data/icones.bin"))) arret("data/armes.bin", r);
	tirs_charger("data/tirs.bin"); effets_charger("data/effets.bin"); choix_charger("data/emblemes.bin"); son_init("data/sons.bin");
	groupe_placer(); joueur_poser(-2.2f, 20.5f, PI); if (essai.perso) joueur_changer(essai.perso); if (essai.pos) joueur_poser(essai.px, essai.pz, essai.pcap * PI / 180); if (essai.seul) groupe_present = 0; if (essai.arme >= 0) { groupe_arme[moi] = essai.arme; groupe_armer(); } joueur_posture = essai.posture;
	int choisir = !essai.actif || essai.choix >= 0, debut = 1; if (essai.choix > 0) joueur_changer(essai.choix); if (choisir) choix_ouvrir(1);      /* choisir : l'écran « Qui marche dans la prairie ? » */
	float voile = 1, nom = 0;                              /* fondu au noir ; affichage du nom après un changement */

	u64 avant; sceRtcGetCurrentTick(&avant); u32 av = 0; float t = 0, dt = 1 / 60.0f, intro = essai.actif ? 99 : 0, ips = 60; int pause = 0, choix = 0, aide_page = 0; float aide = 0; if (essai.menu) menu_armes_ouvrir(groupe_arme[moi]);
	while (running()) {
		u64 m; sceRtcGetCurrentTick(&m); float d = (m - avant) / 1000000.0f; avant = m; ips += (1 / (d + 1e-5f) - ips) * .05f; dt += (borner(d, 1 / 90.0f, 1 / 12.0f) - dt) * .35f;
		SceCtrlData c; sceCtrlPeekBufferPositive(&c, 1); u32 n = c.Buttons & ~av; av = c.Buttons;
		float ax = (c.Lx - 127.5f) / 127.5f, ay = (c.Ly - 127.5f) / 127.5f, l = sqrtf(ax * ax + ay * ay); if (l < .24f) ax = ay = 0; else { float k = (l - .24f) / .76f / l; ax *= k; ay *= k; }
		static int quitter_choix = -1; voile += ((quitter_choix >= 0 ? 1.15f : -.05f) - voile) * borner(dt * (quitter_choix >= 0 ? 9 : 4), 0, 1); voile = borner(voile, 0, 1);
		tic(-1);
		if (choisir) {
			t += dt; int q = quitter_choix < 0 ? choix_maj(dt, t, c.Buttons, n, ax) : -1; effets_maj(dt, t);
			if (q >= 0) { groupe_armer(); joueur_changer(q); quitter_choix = debut ? 1 : 0; } else if (q == -2) { groupe_armer(); quitter_choix = 0; }
			if (quitter_choix >= 0 && voile > .97f) { choisir = 0; if (quitter_choix && !essai.actif) intro = 0; debut = 0; quitter_choix = -1; pause = 0; nom = intro < 8 ? 0 : 3; }
		} else {
		if ((n & PSP_CTRL_START) && !menu_armes && !aide_page) { if (intro < 8) intro = 8; else { pause = !pause; choix = 0; } }
		}
		if (choisir) ; else if (pause) {
			if (aide_page) { if (n & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE | PSP_CTRL_START)) aide_page = 0; }
			else {
			if (n & PSP_CTRL_DOWN) choix = (choix + 1) % NB_LIGNES; if (n & PSP_CTRL_UP) choix = (choix + NB_LIGNES - 1) % NB_LIGNES;
			int plus = (n & (PSP_CTRL_CROSS | PSP_CTRL_RIGHT)) ? 1 : (n & PSP_CTRL_LEFT) ? -1 : 0, ok = (n & PSP_CTRL_CROSS) != 0;
			if (n & PSP_CTRL_CIRCLE) pause = 0;
			if (plus) switch (choix) {
				case 0: if (ok) pause = 0; break;
				case 1: if (ok) { choisir = 1; choix_ouvrir(0); voile = 1; } break;
				case 2: if (ok) { pause = 0; menu_armes_ouvrir(acteurs[moi].suivante); } break;
				case 3: joueur_vue = (joueur_vue + (plus > 0 ? 1 : 3)) % 4; vue_tang = VUE_TANG[joueur_vue]; break;
				case 4: groupe_present = !groupe_present; break;
				case 5: herbe_mode = (herbe_mode + (plus > 0 ? 1 : 3)) % 4; herbe_qualite = QUALITES[herbe_mode]; break;
				case 6: effets = !effets; break;
				case 7: hud = !hud; break;
				case 8: compteur = !compteur; break;
				case 9: if (ok) aide_page = 1; break;
				case 10: if (ok) sceKernelExitGame(); break;
			}
			}
		} else {
			t += dt; aide += dt; if (intro < 8) { intro += dt; if (n & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) intro = 8; }
			u32 bt = intro < 7 ? 0 : c.Buttons, nv = intro < 7 ? 0 : n; float sx = intro < 7 ? 0 : ax, sy = intro < 7 ? 0 : ay;
			if (menu_armes) { int q = menu_armes_maj(dt, n); if (q >= 0) joueur_prendre(q); bt = nv = 0; sx = sy = 0; }      /* menu ouvert : les boutons sont pour lui */
			else if (intro >= 7 && (n & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT))) { joueur_changer((moi + ((n & PSP_CTRL_RIGHT) ? 1 : nb_persos - 1)) % nb_persos); nom = 3; } nom -= dt;      /* changer de personnage sans s'arrêter */
			joueur_maj(dt, bt, nv, sx, sy); groupe_maj(dt, t); effets_maj(dt, t);
			if (!herbe_mode && !essai.actif && t > 3) { if (ips < 50) herbe_qualite = fmaxf(herbe_qualite - .10f * dt, .45f); else if (ips > 57 && herbe_qualite < 1) herbe_qualite = fminf(herbe_qualite + .02f * dt, 1); }
		}
		V3 p; float cap, tang, fov; if (choisir) choix_camera(&p, &cap, &tang, &fov); else joueur_camera(dt, &p, &cap, &tang, &fov);
		if (intro < 8 && !choisir) {   /* ouverture : le point de vue de l'image, puis la caméra descend derrière le personnage */
			float k = adoucir((intro - 3.6f) / 4.2f); V3 q = {0, terrain_y(0, 35) + 5.6f, 35 - intro * .12f};
			p.x = q.x + (p.x - q.x) * k; p.y = q.y + (p.y - q.y) * k; p.z = q.z + (p.z - q.z) * k; cap = PI + (cap - PI) * k; tang = -.192f + (tang + .192f) * k; fov = 36 + (fov - 36) * k;
		}
		if (essai.cam == 2) { cap = essai.cap * PI / 180; p = (V3){joueur_pos.x - sinf(cap) * essai.x - cosf(cap) * essai.z, 0, joueur_pos.z - cosf(cap) * essai.x + sinf(cap) * essai.z}; p.y = fmaxf(joueur_pos.y, terrain_y(p.x, p.z) - .3f) + essai.y; tang = essai.tang * PI / 180; fov = essai.fov; }
		else if (essai.cam) { p = (V3){essai.x, essai.y + terrain_y(essai.x, essai.z), essai.z}; cap = essai.cap * PI / 180; tang = essai.tang * PI / 180; fov = essai.fov; }
		cam_regler(p, cap, tang, fov);
		tic(T_JEU); Acteur *l_[MAX_ACTEURS]; int nl = choisir ? choix_liste(l_) : groupe_liste(l_);
		if (!pause || choisir) tirs_maj(dt, t);
		if (!pause) {   /* l'herbe s'écarte autour de ceux que l'on peut voir */
			Foulee fo[10]; int m = 0;
			for (int i = 0; i < nl && m < 10; i++) { Acteur *a = l_[i]; float dx = a->pos.x - p.x, dz = a->pos.z - p.z; if (i && (dx * dx + dz * dz > 42 * 42)) continue; fo[m++] = (Foulee){a->pos, {sinf(a->cap), 0, cosf(a->cap)}, a->vitesse, choisir || dx * dx + dz * dz > 24 * 24 ? 0 : 1, !i && !choisir, a->perso, a->couche}; }
			herbe_maj(dt, fo, m);
		}
		tic(T_HERBE); if (essai.studio > 0) for (int i = 0; i < nl; i++) l_[i]->studio = essai.studio;
		acteurs_preparer(l_, nl); tic(T_POSES);

		stat_tris = stat_appels = 0;
		image_debut(decor_brume(cam.av.x, cam.av.z)); cam_matrices();
		decor_fond(t); terrain_dessiner(); terrain_voile(); tic(T_FOND); if (!choisir) acteurs_ombres(0); tic(T_OMBRES);
		decor_vallee(t); decor_arbres(0); effets_vallee(t); decor_arbres(1); tic(T_FOND); acteurs_dessiner(); tic(T_PERSOS); if (!(essai.sans & 1)) herbe_dessiner(t); tic(T_TOUFFES);
		if (choisir) acteurs_ombres(1); tirs_dessiner(); effets_dessiner(t); if (!(essai.sans & 2)) effets_image(effets); tic(T_EFFETS);
		hud_debut();
		if (choisir) { if (hud) choix_ecran(t); }
		else if (intro < 8 && hud) {
			float a = borner(intro / 1.2f, 0, 1) * borner((5.5f - intro) / 1.2f, 0, 1); int o = (int)(255 * a);
			if (o > 4) { hud_texte(24, 208, "MAKILA", 1, (u32)o << 24 | 0x8aa6c4, 0); hud_texte(24, 222, "Prairie au crépuscule", 2, (u32)o << 24 | 0xc8d6e6, 0); }
		} else if (hud && !pause && !menu_armes) {
			if (aide < 26 && !essai.actif) {
				float a = borner((26 - aide) / 2, 0, 1); int o = (int)(200 * a); u32 co = (u32)o << 24 | 0xd6dee8;
				hud_texte(12, 222, "Stick : marcher, courir     Carré, Rond : tourner     Triangle, Croix : regarder haut, bas", 1, co, 0);
				hud_texte(12, 237, "L : viser     R : tirer, frapper     Select : recharger     Bas : accroupi, couché, debout", 1, co, 0);
				hud_texte(12, 252, "Haut : changer d’arme (maintenu : toutes les armes)     Gauche, droite : autre personnage", 1, co, 0);
			}
			if (intro >= 8 || essai.actif) hud_arme(essai.actif || aide >= 24);
		}
		if (nom > 0 && hud && !pause && !choisir && !(essai.sans & 4)) { int o = (int)(255 * borner(nom / .8f, 0, 1) * borner((3 - nom) * 5, 0, 1)); if (o > 4) { hud_texte(240, 26, perso_groupe(moi), 1, (u32)o << 24 | 0x8aa6c4, 1); hud_texte(240, 40, perso_nom(moi), 2, (u32)o << 24 | 0xe6eef6, 1); } }
		if (pause && !choisir) {
			static const char *herbes[4] = {"automatique", "légère", "normale", "maximale"}, *vues[4] = {"à l’épaule", "en recul", "large", "tout près"}; char tx[NB_LIGNES][64];
			snprintf(tx[0], 64, "Reprendre"); snprintf(tx[1], 64, "Choisir le personnage (%s)", perso_nom(moi)); snprintf(tx[2], 64, "Choisir l’arme (%s)", armes[acteurs[moi].suivante].nom); snprintf(tx[3], 64, "Vue : %s", vues[joueur_vue]); snprintf(tx[4], 64, "Les autres personnages : %s", groupe_present ? "présents" : "absents"); snprintf(tx[5], 64, "Herbe : %s", herbes[herbe_mode]); snprintf(tx[6], 64, "Lueur du soir : %s", effets ? "oui" : "non");
			snprintf(tx[7], 64, "Textes et arme à l’écran : %s", hud ? "oui" : "non"); snprintf(tx[8], 64, "Images par seconde : %s", compteur ? "affichées" : "cachées"); snprintf(tx[9], 64, "Les boutons"); snprintf(tx[10], 64, "Quitter");
			hud_rect(0, 0, 480, 272, 0x90080606); hud_texte(240, 18, aide_page ? "Les boutons" : "Pause", 2, 0xffd6e2ee, 1);
			if (aide_page) {
				static const char *b[10][2] = {{"Stick", "marcher ; à fond : courir"}, {"Carré, Rond", "tourner la vue"}, {"Triangle, Croix", "regarder vers le haut, vers le bas"}, {"L", "viser (appui bref : garder la visée)"}, {"R", "tirer, ou frapper avec une lame"}, {"SELECT", "recharger"}, {"Bas", "s’accroupir, se coucher, se relever"}, {"Haut", "arme suivante ; maintenu : la liste des armes"}, {"Gauche, droite", "autre personnage"}, {"START", "pause"}};
				for (int i = 0; i < 10; i++) { hud_texte(176, 54 + i * 18, b[i][0], 1, 0xff7ab8f0, 2); hud_texte(190, 54 + i * 18, b[i][1], 1, 0xffd6dee8, 0); }
			} else for (int i = 0; i < NB_LIGNES; i++) hud_texte(240, 50 + i * 18, tx[i], 1, i == choix ? 0xff7ab8f0 : 0xffb0b8c0, 1);
		}
		if (menu_armes && !choisir && !pause) menu_armes_ecran();
		if (voile > .01f) hud_rect(0, 0, 480, 272, (u32)(255 * voile) << 24);
		if (compteur || essai.stats) { char s[96]; snprintf(s, sizeof s, "%.0f i/s  %d tri  %d appels  %d touffes  %d tris  VRAM %u Ko", ips, stat_tris, stat_appels, herbe_cartes, herbe_tris_refaits, gu_vram_libre() / 1024); hud_texte(6, 4, s, 1, 0xff60ffff, 0); }
		if (essai.journal) {   /* relevé des essais : place, charge de la puce graphique, mémoire */
			static FILE *j; static int im; if (!j) j = fopen("journal.txt", "w");
			if (j && im++ % 30 == 0) { fprintf(j, "%.1f ips %.0f tri %d appels %d touffes %d tris %d x %.1f z %.1f bord %.1f y %.2f cap %.0f libre %d\n", t, ips, stat_tris, stat_appels, herbe_cartes, herbe_tris_refaits, joueur_pos.x, joueur_pos.z, terrain_bord(joueur_pos.x, joueur_pos.z), joueur_pos.y, vue_cap * 180 / PI, (int)sceKernelTotalFreeMemSize() / 1024); fprintf(j, "  ms : jeu %.2f herbe %.2f poses %.2f fond %.2f ombres %.2f persos %.2f touffes %.2f effets %.2f attente %.2f  tas %d Ko  suivies %d reprises %d\n", temps_[0], temps_[1], temps_[2], temps_[3], temps_[4], temps_[5], temps_[6], temps_[7], temps_[8], (int)mallinfo().uordblks / 1024, herbe_suivies, herbe_reprises); if (essai.journal > 1) for (int i = 0; i < nb_persos; i++) fprintf(j, "  %d %.1f %.1f cap %.0f v %.2f geste %d\n", i, acteurs[i].pos.x, acteurs[i].pos.z, acteurs[i].cap * 180 / PI, acteurs[i].vitesse, acteurs[i].geste); fflush(j); }
		}
		tic(T_EFFETS); image_fin(); tic(T_ATTENTE);
	}
	sceKernelExitGame(); return 0;
}
