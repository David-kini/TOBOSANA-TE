#include "graphismes.h"
const Graphismes GRAPHISMES[GFX_NB] = {
	[GFX_FAIBLE] = {"faible", "Pour un téléphone lent : sans reflets ni rayons, 30 images par seconde", 2, 170, 0.45f, 0.45f, 0, 0, 0.55f, 16, 0, 7, 10, 0.35f, 0.35f, 0, 0.5f, 0},
	[GFX_NORMAL] = {"normal", "Reflets de l'eau, rayons du soleil, halo des feux", 1, 1e9f, 0.45f, 1, 130000, 108000, 1, 45, 1, 14, 26, 0.45f, 1, 1, 1, 1},
	[GFX_ELEVE] = {"élevé", "Pour un téléphone puissant : plus de détails, visibles de plus loin", 1, 1e9f, 0.8f, 1.4f, 230000, 200000, 1.7f, 45, 1, 20, 26, 0.7f, 1.25f, 1, 1.25f, 1},
};
int gfx_choix = GFX_NORMAL; const Graphismes *gfx = &GRAPHISMES[GFX_NORMAL];
void gfx_choisir(int n) { if (n < 0 || n >= GFX_NB) n = GFX_NORMAL; gfx_choix = n; gfx = &GRAPHISMES[n]; }
