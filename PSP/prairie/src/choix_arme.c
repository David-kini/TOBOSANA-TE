/* Le menu des armes : les quinze armes sur une planche, la fiche de celle que l'on regarde à côté. La prairie continue de vivre derrière. */
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <pspctrl.h>
#include "prairie.h"
#include "hud.h"
#include "son.h"

int menu_armes; static int ici; static float entree;
void menu_armes_ouvrir(int i) { menu_armes = 1; ici = i; entree = 0; }
int menu_armes_maj(float dt, u32 n) {
	entree += dt; int c = ici % 3, l = ici / 3, av = ici; if (n & PSP_CTRL_RIGHT) c = (c + 1) % 3; if (n & PSP_CTRL_LEFT) c = (c + 2) % 3; if (n & PSP_CTRL_DOWN) l = (l + 1) % 5; if (n & PSP_CTRL_UP) l = (l + 4) % 5; ici = l * 3 + c; if (ici != av) son_jouer(SONP_CULASSE, .10f, 0);
	if (n & PSP_CTRL_CROSS) { menu_armes = 0; return ici; } if (n & (PSP_CTRL_CIRCLE | PSP_CTRL_START)) { menu_armes = 0; return -2; } return -1;
}
void menu_armes_ecran(void) {
	static const char *RANGS[5] = {"Machettes", "Couteaux", "Fusils d’assaut", "Longue portée", "Courte portée"}, *TIRS[3] = {"Coup par coup", "Tir automatique", "À pompe"}; float a = borner(entree * 6, 0, 1); u32 o = (u32)(255 * a) << 24, o2 = (u32)(170 * a) << 24; const Arme *r = &armes[ici];
	hud_rect(0, 0, 480, 272, (u32)(150 * a) << 24 | 0x0a0608); hud_texte(16, 10, "Choisir l’arme", 2, o | 0xd6e2ee, 0);
	for (int i = 0; i < NB_ARMES; i++) { int x = 88 + i % 3 * 82, y = 40 + i / 3 * 42, s = i == ici; hud_rect(x, y, 78, 38, s ? (u32)(130 * a) << 24 | 0x5a86b0 : (u32)(70 * a) << 24 | 0x2a2226); if (s) hud_rect(x, y + 36, 78, 2, o | 0x7ab8f0); }
	for (int l = 0; l < 5; l++) hud_texte(82, 52 + l * 42, RANGS[l], 1, (l == ici / 3 ? o : o2) | (l == ici / 3 ? 0xe6eef6 : 0xa0aab4), 2);
	/* la fiche */
	char t[64]; hud_texte(344, 40, r->nom, 1, o | 0xffffff, 0); hud_texte(344, 100, r->calibre, 1, o | 0xc8d6e6, 0);
	if (r->famille <= F_COURT) { hud_texte(344, 118, TIRS[r->tir], 1, o | 0xc8d6e6, 0); snprintf(t, sizeof t, "Chargeur : %d", r->chargeur); hud_texte(344, 136, t, 1, o | 0xc8d6e6, 0); if (r->tir == 1) { snprintf(t, sizeof t, "%d coups par minute", (int)(r->cadence * 60 / 50 + .5f) * 50); hud_texte(344, 154, t, 1, o | 0xc8d6e6, 0); } if (ici == A_SVD || ici == A_VSS) hud_texte(344, r->tir == 1 ? 172 : 154, "Lunette", 1, o | 0xc8d6e6, 0); }
	else { hud_texte(344, 118, "Trois coups enchaînés", 1, o | 0xc8d6e6, 0); if (r->famille == F_MACHETTE) hud_texte(344, 136, "Elle coupe l’herbe", 1, o | 0xc8d6e6, 0); }
	hud_texte(16, 254, "Croix directionnelle : changer     Croix : la prendre     Rond : fermer", 1, o | 0xd6dee8, 0);
	for (int i = 0; i < NB_ARMES; i++) arme_icone(i, 90 + i % 3 * 82, 41 + i / 3 * 42, 74, i == ici ? o | 0xffffff : (u32)(215 * a) << 24 | 0xc4ccd4);
	arme_icone(ici, 344, 54, 92, o | 0xffffff); hud_debut();
}
