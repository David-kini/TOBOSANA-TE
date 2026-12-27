/* Les autres personnages vivent dans la prairie : chacun a son poste et sa petite routine (garde, patrouille, course, visée debout ou un genou à terre).
   Personne ne se bat. Ils suivent du regard celui que l'on fait marcher quand il s'approche. */
#include <string.h>
#include <math.h>
#include "prairie.h"
#include "son.h"

enum { FIN, GARDE, VISE, GENOU, MARCHE, COURSE };
typedef struct { int quoi; float a, b; } Etape;        /* garde et visées : cap en degrés (nord 180, ouest 270), secondes ; marche et course : x, z du but */
#define NB_ETAPES 12
static const Etape ROUTINES[10][NB_ETAPES] = {
	/* Patrick, avec les FARDC */ {{GARDE, 205, 9}, {VISE, 190, 5}, {GARDE, 170, 8}, {MARCHE, -6.5f, 11}, {GARDE, 225, 9}, {MARCHE, -5.2f, 14.5f}},
	/* FARDC béret noir */ {{GARDE, 190, 11}, {VISE, 175, 7}, {GARDE, 215, 8}},
	/* FARDC béret bleu */ {{GENOU, 160, 12}, {GARDE, 150, 7}, {GENOU, 185, 9}, {GARDE, 170, 6}},
	/* FARDC casquette */ {{MARCHE, 9, 4}, {GARDE, 160, 4}, {MARCHE, -3, -1}, {GARDE, 200, 5}, {MARCHE, -10, 5}, {GARDE, 250, 4}, {MARCHE, -1, 9}, {MARCHE, 9.5f, 9}},
	/* M23 béret rouge */ {{GARDE, 240, 9}, {VISE, 255, 7}, {GARDE, 200, 8}, {VISE, 215, 6}},
	/* M23 béret vert */ {{COURSE, -31, -9}, {GENOU, 235, 7}, {GARDE, 220, 4}, {COURSE, -19, -12}, {GENOU, 195, 7}, {MARCHE, -18, -2}, {GARDE, 130, 6}},
	/* M23 keffieh rouge */ {{GENOU, 265, 10}, {GARDE, 250, 7}, {MARCHE, -28, 4}, {GARDE, 280, 5}, {MARCHE, -26, -.5f}},
	/* cagoule */ {{VISE, 165, 9}, {GARDE, 140, 8}, {VISE, 120, 7}, {GARDE, 160, 7}},
	/* keffieh noir */ {{MARCHE, 30, -7}, {GARDE, 150, 5}, {MARCHE, 19, -8}, {GARDE, 190, 5}, {MARCHE, 18, 1}, {GARDE, 230, 4}, {MARCHE, 27, 3.5f}},
	/* lunettes noires */ {{GARDE, 110, 9}, {GENOU, 95, 9}, {GARDE, 135, 7}},
};
static const V3 POSTES[10] = {{-5.2f, 0, 14.5f}, {3.4f, 0, 13.5f}, {6.6f, 0, 11.4f}, {9.5f, 0, 9}, {-21.5f, 0, 1.5f}, {-18, 0, -2}, {-26, 0, -.5f}, {22, 0, 4.5f}, {27, 0, 3.5f}, {25.2f, 0, .6f}};
static struct { int pas; float temps, cote, bloque, regard, vers, haut; } suivi[MAX_ACTEURS];
int groupe_present = 1;
/* l'arme de chacun au départ ; on peut la changer, il la garde */
int groupe_arme[MAX_ACTEURS] = {A_AK, A_M4, A_SVD, A_G3, A_PISTOLET, A_AK, A_MACHETTE, A_PKP, A_PANGA, A_SCORPION};

static void rejoindre(int i) {
	Acteur *a = &acteurs[i]; memset(a, 0, sizeof *a); a->perso = i; a->sol = -1; a->pos = POSTES[i]; a->pos.y = terrain_y(a->pos.x, a->pos.z);
	memset(&suivi[i], 0, sizeof suivi[i]); const Etape *e = &ROUTINES[i][0]; a->cap = (e->quoi >= MARCHE ? atan2f(e->a - a->pos.x, e->b - a->pos.z) : e->a * PI / 180); a->geste = e->quoi == VISE ? G_VISE : e->quoi == GENOU ? G_GENOU : G_SURVEILLE; a->temps = alea() * geste_duree(a->geste); a->ampleur = 1; suivi[i].temps = alea() * 4;
	a->coup = -1; a->famille = armes[groupe_arme[i]].famille; a->arme = -1; acteur_prendre(a, groupe_arme[i], 1);
}
void groupe_placer(void) { for (int i = 0; i < nb_persos && i < 10; i++) rejoindre(i); }
void groupe_echanger(int quitte, int pris) { (void)pris; rejoindre(quitte); }
void groupe_armer(void) { for (int i = 0; i < nb_persos && i < 10; i++) if (acteurs[i].arme != groupe_arme[i]) acteur_prendre(&acteurs[i], groupe_arme[i], 1); }

/* écarte un point des personnages (le joueur contourne les autres) */
void groupe_pousser(float *x, float *z) {
	if (!groupe_present) return;
	for (int i = 0; i < nb_persos; i++) if (i != moi) { float dx = *x - acteurs[i].pos.x, dz = *z - acteurs[i].pos.z, d = sqrtf(dx * dx + dz * dz) + 1e-4f; if (d < .62f) { *x += dx / d * (.62f - d); *z += dz / d * (.62f - d); } }
}
static float ecart_angle(float a) { a = fmodf(a, 2 * PI); return a > PI ? a - 2 * PI : a < -PI ? a + 2 * PI : a; }

void groupe_maj(float dt, float t) {
	if (!groupe_present) return;
	for (int i = 0; i < nb_persos; i++) {
		if (i == moi) continue;
		Acteur *a = &acteurs[i]; const Etape *e = &ROUTINES[i][suivi[i].pas]; suivi[i].temps += dt; float cap = a->cap, v = 0; int fini = 0;
		float jx = joueur_pos.x - a->pos.x, jz = joueur_pos.z - a->pos.z, dj = sqrtf(jx * jx + jz * jz);
		if (e->quoi >= MARCHE) {
			float dx = e->a - a->pos.x, dz = e->b - a->pos.z, d = sqrtf(dx * dx + dz * dz); fini = d < .45f; cap = atan2f(dx, dz);
			/* quelqu'un sur le chemin : il s'arrête un instant, puis le contourne */
			float cote = 0; int gene = 0, libre = e->quoi == COURSE ? 3 : 1;
			for (int k = 0; k < nb_persos; k++) if (k != i) { float ox = acteurs[k].pos.x - a->pos.x, oz = acteurs[k].pos.z - a->pos.z, od = sqrtf(ox * ox + oz * oz); if (od < libre + .7f && od < d) { float an = ecart_angle(atan2f(ox, oz) - cap); if (fabsf(an) < 1.0f) { gene = 1; cote = an > 0 ? -1.05f : 1.05f; } } }
			suivi[i].bloque = gene ? suivi[i].bloque + dt : fmaxf(suivi[i].bloque - dt * 2, 0); suivi[i].cote += ((gene ? cote : 0) - suivi[i].cote) * borner(dt * 3, 0, 1); cap += suivi[i].cote;
			v = gene && suivi[i].bloque < 1.1f && dj < 2.2f ? 0 : (e->quoi == COURSE ? 4.3f : 1.22f) * borner(1.25f - fabsf(ecart_angle(cap - a->cap)), .10f, 1) * borner(d / 1.1f, .35f, 1);
		} else {
			cap = e->a * PI / 180; if (e->quoi == VISE) cap += .16f * sinf(fmodf(t * .55f + i, 2 * PI)); fini = suivi[i].temps > e->b && dj > 2.4f;
			if (e->quoi == GARDE && dj < 3.2f && fabsf(ecart_angle(atan2f(jx, jz) - a->cap)) > .9f) cap = atan2f(jx, jz);      /* on s'approche dans son dos : il se retourne */
		}
		if (fini) { suivi[i].temps = 0; if (ROUTINES[i][++suivi[i].pas].quoi == FIN || suivi[i].pas == NB_ETAPES - 1) suivi[i].pas = 0; }
		float ec = ecart_angle(cap - a->cap), tour = borner(fabsf(ec) * 3.2f, .12f, v > 2 ? 3.6f : 2.4f); a->cap = vers_angle(a->cap, cap, dt * tour);
		a->vitesse += (v - a->vitesse) * borner(dt * (v > a->vitesse ? 3.2f : 6), 0, 1); if (v == 0 && a->vitesse < .05f) a->vitesse = 0;
		a->pos.x += sinf(a->cap) * a->vitesse * dt; a->pos.z += cosf(a->cap) * a->vitesse * dt; a->pos.y += (terrain_y(a->pos.x, a->pos.z) - a->pos.y) * borner(dt * 18, 0, 1);
		int tourne = a->vitesse < .3f && fabsf(ec) > .38f && e->quoi != GENOU;      /* il piétine pour se tourner */
		acteur_geste(a, a->vitesse > 2.5f ? G_COURSE : a->vitesse > .3f || tourne ? G_MARCHE : e->quoi == VISE ? G_VISE : e->quoi == GENOU && suivi[i].temps > .25f ? G_GENOU : dj < 7.5f || e->quoi >= MARCHE ? G_CALME : G_SURVEILLE);
		/* regard : vers celui qui s'approche, sinon il balaie la prairie des yeux */
		int vise = a->geste == G_VISE || a->geste == G_GENOU || a->geste == G_SURVEILLE; suivi[i].regard -= dt; if (suivi[i].regard < 0) { suivi[i].regard = 1.6f + 4 * alea(); suivi[i].vers = (alea() * 2 - 1) * .95f; suivi[i].haut = (alea() - .6f) * 1.2f; }
		V3 p = {a->pos.x + sinf(a->cap + suivi[i].vers) * 8, a->pos.y + 1.6f + suivi[i].haut, a->pos.z + cosf(a->cap + suivi[i].vers) * 8}; if (dj < 7.5f) p = (V3){joueur_pos.x, joueur_pos.y + 1.6f, joueur_pos.z};
		acteur_regarder(a, dt, !vise && a->vitesse < 3, p); float cd = sqrtf((a->pos.x - cam.pos.x) * (a->pos.x - cam.pos.x) + (a->pos.z - cam.pos.z) * (a->pos.z - cam.pos.z));
		acteur_armes_maj(a, dt); if (acteur_animer(a, dt) && a->vitesse > .3f && cd < 13) { float pan = ((a->pos.x - cam.pos.x) * cam.dr.x + (a->pos.z - cam.pos.z) * cam.dr.z) / (cd + .5f); son_jouer(SON_PAS0 + (int)(alea() * 3.99f), (a->geste == G_COURSE ? .46f : .24f) * (1 - cd / 13), borner(pan, -.8f, .8f)); }
	}
}
int groupe_liste(Acteur **l) { int n = 0; l[n++] = &acteurs[moi]; if (groupe_present) for (int i = 0; i < nb_persos; i++) if (i != moi) l[n++] = &acteurs[i]; return n; }
