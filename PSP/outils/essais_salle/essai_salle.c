/* Essai des règles d'une salle sur un PC, sans PSP ni réseau : gcc -O1 -Wall -fsanitize=address,undefined -I../../src essai_salle.c ../../src/salle.c -lm && ./a.out
   Un faux réseau garde les messages, les retarde, en perd et en double. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "salle.h"
#define NC 10
typedef struct { uint32_t t; Adr de, a; int n; uint8_t b[SALLE_PAQUET]; } Pli;
static Pli plis[4000]; static int np; static uint32_t maint; static int retard, gigue, perte;
static Salle s; static Client c[NC]; static Adr ac[NC]; static const Adr AS = {99, 1};
static Adr origine;
static void poster(void *x, Adr a, const uint8_t *b, int n) {
	(void)x; if (rand() % 100 < perte) return;
	for (int d = 0; d < (perte && rand() % 20 == 0 ? 2 : 1); d++) { assert(np < 4000); Pli *p = &plis[np++]; p->t = maint + retard + (gigue ? rand() % gigue : 0); p->de = origine; p->a = a; p->n = n; memcpy(p->b, b, n); }
}
static void distribuer(void) {
	for (int i = 0; i < np; i++) if ((int32_t)(maint - plis[i].t) >= 0) {
		Pli p = plis[i]; plis[i--] = plis[--np];
		if (p.a.ip == AS.ip) { origine = AS; salle_paquet(&s, p.de, p.b, p.n, maint, poster, 0); }
		else for (int k = 0; k < NC; k++) if (ac[k].ip == p.a.ip) client_paquet(&c[k], p.de, p.b, p.n, maint + 5000 * k);   /* chaque téléphone a sa propre horloge */
	}
}
static int parle[NC];
static void avancer(int ms_) { for (int i = 0; i < ms_; i++) { maint++; distribuer(); for (int k = 0; k < NC; k++) if (parle[k]) { origine = ac[k]; client_tic(&c[k], maint + 5000 * k, poster, 0); } origine = AS; salle_tic(&s, maint, poster, 0); } }
static void entrer(int k, const char *nom) { client_entrer(&c[k], AS, s.id, 1000 + k, nom, maint + 5000 * k); parle[k] = 1; }
static void neuf(uint32_t depart) { maint = depart; np = 0; memset(c, 0, sizeof c); memset(parle, 0, sizeof parle); for (int k = 0; k < NC; k++) ac[k] = (Adr){10 + k, 27312}; salle_creer(&s, 777, 5, MODE_PROMENADE, 3, 0xCAFE); }
/* défense : le « jeu du créateur » est simulé ici ; il pose chaque M23 sur le drapeau de son quartier */
static int jeu(void) { int n = 0; for (int i = 0; i < DEF_PLACES; i++) { M23 m = s.f.m[i]; if (m.etat != M23_A_PLACER && m.etat != M23_VIVANT) continue; m.x = DEF_LIEU[m.cible][0] + 3; m.z = DEF_LIEU[m.cible][1]; m.anim = 1; salle_m23_poser(&s, i, &m); n++; } return n; }
static void bataille(int ms_) { for (int i = 0; i < ms_; i += 50) { assert(jeu() <= DEF_VIVANTS); avancer(50); } }
static void place(int k, float x, float z) { c[k].e = (Etat){x, z, 0, 0, 0, 0, 0, 0, 1, 0}; }
static void debut_defense(int cas) {
	retard = cas ? 40 : 5; gigue = cas ? 60 : 0; perte = cas ? 15 : 0; neuf(0xffffffffu - 9000); salle_creer(&s, 777, 4, MODE_DEFENSE, 0, 0); s.f.hasard = 11 + cas;
	ac[1] = (Adr){0, 0}; client_entrer(&c[1], AS, 777, 1001, "Amisi", maint + 5000); parle[1] = 1; avancer(1000); place(1, DEF_LIEU[0][0], DEF_LIEU[0][1]); avancer(3000);
	assert(s.f.phase == F_ATTENTE);   /* seul : la bataille ne commence pas */
	entrer(2, "Bahati"); avancer(1500); place(2, DEF_LIEU[0][0], DEF_LIEU[0][1] + 5); avancer(1000); assert(s.f.phase == F_PREPARATION);
	avancer(DEF_PREPARATION); assert(s.f.phase == F_COMBAT && s.f.vague == 1 && s.f.total == 2 * DEF_PAR_JOUEUR);
}
static void defense(int cas) {
	/* 1. victoire : deux joueurs parfaits tuent tout, chacun en suivant les M23 */
	debut_defense(cas); int vagues = 1, tours = 0, max = 0;
	while (s.f.phase == F_COMBAT && tours++ < 20000) {
		int n = jeu(); if (n > max) max = n;
		for (int k = 1; k < 3; k++) for (int i = k - 1; i < DEF_PLACES; i += 2) if (s.f.m[i].etat == M23_VIVANT) { M23 *m = &s.f.m[i]; place(k, m->x, m->z - 6); avancer(120); jeu(); if (c[k].m[i].gen == m->gen && c[k].m[i].etat == M23_VIVANT) client_touche(&c[k], i, m->gen, 0); break; }
		if (s.f.vague > vagues) { printf("vague %d à %u s, restants %d\n", s.f.vague, (maint + 9000) / 1000, s.f.restants); vagues = s.f.vague; } avancer(50);
	}
	printf("défense, réseau %d : phase %d, %d vagues, %d M23 créés, %d + %d éliminés, %d ensemble au plus, paquets au plus %d\n", cas, s.f.phase, vagues, s.f.crees, s.f.elim[0], s.f.elim[1], max, SALLE_PAQUET);
	assert(s.f.phase == F_VICTOIRE && vagues == DEF_VAGUES && s.f.crees == 2 * DEF_PAR_JOUEUR && s.f.elim[0] + s.f.elim[1] == s.f.crees && !s.f.restants);
	avancer(1000); assert(c[2].f.phase == F_VICTOIRE && c[2].f.elim[0] == s.f.elim[0]); avancer(15000); assert(s.f.phase == F_PREPARATION && s.f.tenue[0] == 100);
	/* 2. quartiers sans joueur : ils tombent l'un après l'autre, les M23 changent de cible, puis tout est perdu */
	debut_defense(cas); place(1, 0, -150); place(2, 5, -150); int tombes = 0;
	for (int i = 0; i < 9000 && s.f.phase == F_COMBAT; i++) { bataille(50); int t = 0; for (int q = 0; q < DEF_QUARTIERS; q++) t += s.f.tenue[q] <= 0; if (t > tombes) { tombes = t; printf("  %d quartiers tombés à %u s\n", t, (maint + 9000) / 1000); for (int k = 0; k < DEF_PLACES; k++) if (s.f.m[k].etat == M23_VIVANT && t < 5) assert(s.f.tenue[s.f.m[k].cible] > 0); } }
	assert(s.f.phase == F_DEFAITE && tombes == 5);
	/* 3. à terre, relevé par l'ami ; puis seul à terre trop longtemps ; retour à la vague suivante ; tous à terre : défaite */
	debut_defense(cas); place(2, 60, -150); avancer(500); salle_blesser(&s, 1, 60, maint); assert(s.f.pv[1] == 40); avancer(5500); assert(s.f.pv[1] == 40); avancer(3000); assert(s.f.pv[1] > 55);
	salle_blesser(&s, 1, 200, maint); assert(s.f.etat[1] == J_TERRE); avancer(400); assert(c[1].f.etat[1] == J_TERRE && c[1].f.delai[1] > 26); avancer(2000); assert(s.f.etat[1] == J_TERRE);
	place(1, 60, -148.5f); avancer(3600); assert(s.f.etat[1] == J_DEBOUT && s.f.pv[1] == 50);
	place(1, 0, 0); salle_blesser(&s, 1, 200, maint); avancer(DEF_AGONIE + 200); assert(s.f.etat[1] == J_ATTEND && s.f.phase == F_COMBAT); int v = s.f.vague; for (int i = 0; i < 4000 && s.f.vague == v; i++) avancer(50); assert(s.f.etat[1] == J_DEBOUT && s.f.pv[1] == 100);
	/* un troisième arrive en pleine bataille : 20 M23 de plus ; il repart : les M23 pas encore arrivés repartent avec lui */
	int total = s.f.total; entrer(3, "Chance"); avancer(1500); place(3, 0, -140); avancer(500); assert(s.f.total == total + DEF_PAR_JOUEUR && c[3].f.phase == F_COMBAT); origine = ac[3]; perte = 0; client_partir(&c[3], poster, 0); avancer(300); assert(s.f.total <= total + DEF_PAR_JOUEUR && s.f.restants == s.f.total);
	salle_blesser(&s, 0, 200, maint); salle_blesser(&s, 1, 200, maint); avancer(100); assert(s.f.phase == F_DEFAITE);
	/* 4. triche et erreurs : mauvais numéro, trop loin, dos tourné */
	debut_defense(0); perte = 0; for (int i = 0; i < 40; i++) { jeu(); avancer(50); } int i0 = 0; while (s.f.m[i0].etat != M23_VIVANT) i0++; M23 *m = &s.f.m[i0]; place(1, m->x, m->z - 6); avancer(200);
	client_touche(&c[1], i0, m->gen + 1, 0); client_touche(&c[1], 200, m->gen, 1); avancer(300); assert(m->pv == DEF_PV); c[1].e.a = 3.1f; avancer(300); client_touche(&c[1], i0, m->gen, 0); avancer(300); assert(m->pv == DEF_PV);
	c[1].e.a = 0; avancer(300); client_touche(&c[1], i0, m->gen, 0); avancer(300); assert(m->pv == DEF_PV - DEF_CORPS);
}
/* duel en équipe, 2 contre 2 puis 4 contre 4 : choix du camp, pas de tir ami, manche gagnée quand toute l'équipe est à terre, départs et arrivées */
static void face(int k, int moi) { int e = s.d.equipe[moi]; c[k].e = (Etat){moi * 2.0f, e ? 20 : 0, e ? 3.14159f : 0, 0, 0, 0, 0, 0, 1, 0}; }
static void tuer(int k, int cible) { for (int i = 0; i < 12 && s.d.pv[cible] > 0; i++) { client_touche(&c[k], cible, 0, 1); avancer(200); } avancer(300); }
static void equipes(int cas, int par) {
	retard = cas ? 40 : 5; gigue = cas ? 60 : 0; perte = cas ? 15 : 0; neuf(0xffffffffu - 9000); salle_creer(&s, 777, 2 * par, MODE_DUEL, 2, 0); assert(s.d.par == par && s.max == 2 * par);
	ac[1] = (Adr){0, 0}; client_entrer(&c[1], AS, 777, 1001, "Amisi", maint + 5000); parle[1] = 1; avancer(1000); face(1, 0);
	for (int k = 2; k <= 2 * par; k++) { entrer(k, "J"); avancer(2500); assert(c[k].phase == CL_DEDANS && c[k].d.par == par && c[k].moi == k - 1); face(k, k - 1); avancer(500); if (k < 2 * par) assert(s.d.phase == D_ATTENTE); }
	assert(s.d.equipe[0] == 0 && s.d.equipe[1] == 1 && s.d.equipe[2] == 0 && s.d.equipe[3] == 1);
	client_equipe(&c[1], 1); avancer(1000); assert(s.d.equipe[0] == 0);   /* l'autre équipe est pleine */
	client_equipe(&c[2], 0); avancer(1000); assert(s.d.equipe[0] == 1 && s.d.equipe[1] == 0 && c[3].d.equipe[0] == 1);   /* échange */
	client_equipe(&c[1], 0); client_equipe(&c[2], 1); avancer(1000); assert(s.d.equipe[0] == 0 && s.d.equipe[1] == 1 && s.d.phase == D_ATTENTE);
	avancer(DUEL_CHOIX); assert(s.d.phase == D_PREPARATION); avancer(4500); assert(s.d.phase == D_COMBAT);
	client_touche(&c[1], 2, 0, 1); avancer(800); assert(s.d.pv[2] == 100);   /* ami */
	tuer(1, 1); assert(s.d.pv[1] == 0 && s.d.phase == D_COMBAT && s.d.elim[0] == 1 && c[1].d.elim[0] == 1); client_touche(&c[2], 0, 0, 1); avancer(500); assert(s.d.pv[0] == 100);   /* un mort ne tire pas */
	for (int i = 3; i < 2 * par; i += 2) tuer(1, i);
	assert(s.d.score[0] == 1 && s.d.gagnant == 0); avancer(8500); assert(s.d.phase == D_COMBAT && s.d.pv[1] == 100 && c[2].d.manche == 2);
	perte = 0; origine = ac[4]; client_partir(&c[4], poster, 0); parle[4] = 0; avancer(300); assert(s.d.phase == D_COMBAT);   /* un joueur part : la partie continue */
	entrer(5 + (par > 2) * 4, "Retard"); int r = 5 + (par > 2) * 4; avancer(2500); face(r, 3); avancer(500); assert(c[r].moi == 3 && s.d.equipe[3] == 1 && s.d.pv[3] == 0 && s.d.phase == D_COMBAT);
	for (int i = 1; i < 2 * par; i += 2) if (s.d.pv[i] > 0) tuer(1, i);
	assert(s.d.score[0] == 2); avancer(8500); assert(s.d.pv[3] == 100);   /* l'arrivant joue la manche suivante */
	s.d.pv[0] = 10; avancer(DUEL_DUREE); assert(s.d.score[1] == 1);   /* temps écoulé, autant de joueurs debout : l'équipe la moins blessée */
	for (int k = 1; k < NC; k++) if (parle[k] && s.d.equipe[c[k].moi] == 1) { origine = ac[k]; client_partir(&c[k], poster, 0); parle[k] = 0; }
	avancer(400); assert(s.d.phase == D_ATTENTE && s.d.score[0] == 0);
	int n = 2; while (parle[n]) n++;
	entrer(n, "Seul"); avancer(1500); face(n, c[n].moi); avancer(500); assert(s.d.phase == D_ATTENTE); salle_lancer(&s); avancer(200); assert(s.d.phase == D_PREPARATION);   /* le créateur n'attend pas */
	printf("duel %d contre %d, réseau %d : bon\n", par, par, cas);
}
int main(void) {
	setbuf(stdout, 0);
	uint32_t departs[3] = {1000, 0xffffffffu - 3000, 0};   /* l'horloge peut repasser par zéro pendant une partie */
	for (int d = 0; d < 3; d++) for (int cas = 0; cas < 3; cas++) {
		srand(5); retard = cas ? 40 : 2; gigue = cas == 2 ? 60 : 0; perte = cas == 2 ? 15 : 0; neuf(departs[d]);
		entrer(1, "Mwamba"); entrer(2, "Mwamba"); avancer(3000);
		assert(c[1].phase == CL_DEDANS && c[2].phase == CL_DEDANS && salle_nombre(&s) == 2 && c[1].moi != c[2].moi);
		assert(strcmp(c[1].j[c[1].moi].nom, c[1].j[c[2].moi].nom));   /* deux noms différents */
		/* le joueur 1 marche en ligne droite à 3 m/s : le joueur 2 doit le voir avancer sans à-coups */
		float x = -20, avant = 0, pire = 0, ecart = 0; int vus = 0;
		for (int i = 0; i < 6000; i += 16) {
			x += 0.048f; c[1].e = (Etat){x, 5, 1.57f, 0, 3, ANIM_MARCHE, 0, 0, 1, 0}; avancer(16); Etat e;
			if (client_lire(&c[2], c[1].moi, maint + 10000, &e)) { if (vus++ > 60) { float p = e.x - avant; if (fabsf(p - 0.048f) > pire) pire = fabsf(p - 0.048f); if (x - e.x > ecart) ecart = x - e.x; } avant = e.x; }
		}
		printf("horloge %u, retard %d ms, gigue %d, pertes %d %% : pas le plus irrégulier %.3f m, retard à l'écran %.2f m (%.0f ms), délai mesuré %.0f ms, pertes vues %u/%u\n", departs[d], retard, gigue, perte, pire, ecart, ecart / 3 * 1000, c[2].ping, c[2].perdus, c[2].recus + c[2].perdus);
		/* le mauvais réseau (15 % de pertes, 60 ms de gigue) est bien pire qu'un Wi-Fi : petits sauts tolérés ; par Internet il faudra un SALLE_RETARD réglé en continu */
		assert(vus > 200 && pire < (cas == 2 ? 0.5f : 0.03f) && fabsf(c[2].ping - 2 * retard - gigue) < 45);
	}
	/* duel : deux joueurs face à face, avec un bon puis un mauvais réseau ; toutes les touches possibles comptent une fois, les autres jamais */
	for (int cas = 0; cas < 2; cas++) {
		retard = cas ? 40 : 5; gigue = cas ? 60 : 0; perte = cas ? 15 : 0; neuf(0xffffffffu - 9000); salle_creer(&s, 777, 2, MODE_DUEL, 2, 0);
		ac[1] = (Adr){0, 0};   /* le créateur : place 0, sans réseau */
		client_entrer(&c[1], AS, 777, 1001, "Amisi", maint + 5000);
		parle[1] = 1; entrer(2, "Bahati"); avancer(2500);
		assert(c[1].phase == CL_DEDANS && c[2].phase == CL_DEDANS && c[1].moi == 0 && c[2].moi == 1 && c[2].d.mode == MODE_DUEL && c[2].ville == 2 && s.d.phase == D_ATTENTE);
		entrer(3, "Trop"); avancer(1500); assert(c[3].phase == CL_FINI && c[3].fin == FIN_PLEINE);
		c[1].e = (Etat){0, 0, 0, 0, 0, 0, 0, 0, 1, 0}; c[2].e = (Etat){0, 20, 3.14f, 0, 0, 0, 0, 0, 1, 0}; avancer(1000);
		assert(s.d.phase == D_PREPARATION && s.d.manche == 1); client_touche(&c[1], 1, 0, 0); avancer(500); assert(s.d.pv[1] == 100);   /* pas de tir avant le départ */
		avancer(4000); assert(s.d.phase == D_COMBAT && c[2].d.phase == D_COMBAT);
		client_touche(&c[1], 1, 0, 0); avancer(600); assert(s.d.pv[1] == 100 - DUEL_CORPS && c[2].d.pv[1] == 100 - DUEL_CORPS && c[1].nt == 0);   /* comptée une seule fois, même répétée ou doublée */
		for (int i = 0; i < 6; i++) client_touche(&c[2], 0, 0, 1);
		avancer(600); assert(s.d.pv[0] == 0 && s.d.phase == D_FIN_MANCHE && s.d.score[1] == 1 && s.d.gagnant == 1);
		avancer(3500 + 3800); assert(s.d.phase == D_COMBAT && s.d.manche == 2 && s.d.pv[0] == 100);
		c[2].e.a = 0; avancer(300); client_touche(&c[2], 0, 0, 0); avancer(500); assert(s.d.pv[0] == 100); c[2].e.a = 3.14f;   /* dos tourné : refusé */
		c[2].e.z = 120; avancer(300); client_touche(&c[2], 0, 0, 0); avancer(500); assert(s.d.pv[0] == 100); c[2].e.z = 20;    /* trop loin : refusé */
		client_touche(&c[1], 0, 0, 1); avancer(500); assert(s.d.pv[0] == 100);   /* pas sur soi-même */
		avancer(300); s.d.pv[0] = 1000; for (int i = 0; i < 20; i++) for (int k = 0; k < 5; k++) { client_touche(&c[2], 0, 0, 0); avancer(10); }   /* triche : 100 balles par seconde pendant une seconde */
		avancer(600); assert((1000 - s.d.pv[0]) / DUEL_CORPS <= 21); s.d.pv[0] = 100;
		while (s.d.score[0] < DUEL_MANCHES) { if (s.d.phase == D_COMBAT && c[1].d.phase == D_COMBAT) client_touche(&c[1], 1, 0, 1); avancer(200); }
		assert(s.d.phase == D_FIN_MATCH && s.d.score[1] == 1); avancer(9500); assert(s.d.phase == D_PREPARATION && s.d.score[0] == 0);
		avancer(4000); s.d.pv[1] = 60; avancer(DUEL_DUREE); assert(s.d.score[0] == 1);   /* temps écoulé : le moins blessé gagne */
		origine = ac[2]; perte = 0; client_partir(&c[2], poster, 0); avancer(300); assert(s.d.phase == D_ATTENTE && c[1].d.phase == D_ATTENTE);
	}
	for (int cas = 0; cas < 2; cas++) { equipes(cas, 2); equipes(cas, 4); }
	for (int cas = 0; cas < 2; cas++) defense(cas);
	retard = 5; gigue = perte = 0;
	neuf(100); entrer(1, "A"); avancer(500); salle_tic(&s, s.j[c[1].moi].vu - 1, poster, 0); assert(salle_nombre(&s) == 1);   /* message noté 1 ms après l'heure de l'appelant : personne n'est mis dehors (vu dans l'émulateur le 24/12) */
	neuf(100); for (int k = 1; k < 5; k++) entrer(k, "J"); avancer(1000);   /* 3 places hors créateur : le 4e est refusé */
	int dedans = 0, refuses = 0; for (int k = 1; k < 5; k++) { dedans += c[k].phase == CL_DEDANS; refuses += c[k].phase == CL_FINI && c[k].fin == FIN_PLEINE; } assert(dedans == SALLE_GROUPE - 1 && refuses == 1);
	parle[1] = 0; avancer(SALLE_SILENCE + 500); assert(salle_nombre(&s) == SALLE_GROUPE - 2);   /* téléphone éteint */
	origine = ac[2]; client_partir(&c[2], poster, 0); avancer(100); assert(salle_nombre(&s) == SALLE_GROUPE - 3);
	origine = AS; salle_fermer(&s, poster, 0); np = np; distribuer(); avancer(50); int fermes = 0; for (int k = 3; k < 5; k++) fermes += c[k].fin == FIN_FERMEE; assert(fermes >= 1);
	neuf(100); entrer(1, "A"); avancer(500); c[1].e.x = NAN; c[1].e.a = INFINITY; c[1].e.z = 1e30f; avancer(200); assert(s.j[c[1].moi].e.x >= -160 && s.j[c[1].moi].e.z <= 160);
	uint8_t o[SALLE_PAQUET]; Annonce an; int n = salle_annonce(&s, o); assert(annonce_lire(o, n, &an) && an.id == 777 && an.nb == 1); o[2] = 9; assert(annonce_lire(o, n, &an) && an.version == 9);
	Adr intrus = {55, 5}; int avant = salle_nombre(&s);   /* messages abîmés ou forgés : rien ne casse, personne n'entre sans demander */
	for (int i = 0; i < 400000; i++) {
		uint8_t b[300]; int l = rand() % 300; for (int k = 0; k < l; k++) b[k] = rand(); if (l > 8 && rand() % 4) { b[0] = 'M'; b[1] = 'K'; b[2] = 1; b[3] = rand() % 12; uint32_t id = 777; memcpy(b + 4, &id, 4); }
		origine = AS; np = 0; if (l > 3 && b[3] == 3) continue; salle_paquet(&s, intrus, b, l, maint, poster, 0); np = 0; client_paquet(&c[1], AS, b, l, maint + 5000); if (c[1].phase != CL_DEDANS) c[1].phase = CL_DEDANS; annonce_lire(b, l, &an);
		Etat e; for (int k = 0; k < SALLE_MAX; k++) if (client_lire(&c[1], k, maint + 5000, &e)) assert(e.x == e.x && fabsf(e.x) < 200);
	}
	assert(salle_nombre(&s) == avant);
	puts("tout est bon"); return 0;
}
