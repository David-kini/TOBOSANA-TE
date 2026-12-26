/* Joueurs fictifs pour charger une vraie salle : chacun a sa prise UDP et le client de salle.c, comme un vrai téléphone.
   gcc -O1 -Wall -I../../src joueurs_fictifs.c ../../src/salle.c -lm -o jf ; ip netns exec mk2 ./jf 192.168.77.1 15 60 [0]
   (adresse du créateur, nombre de joueurs, secondes, 1 = ils se battent loin du créateur). Le joueur k va dans l'équipe k % 4 : créée si elle manque, rejointe sinon.
   Ils restent devant le créateur de la salle et tirent : tous les personnages sont à l'écran, le pire cas pour lui. */
#include <arpa/inet.h>
#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
#include "salle.h"
static int prise[SALLE_MAX]; static long octets, paquets;
static uint32_t ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000u + t.tv_nsec / 1000000; }
static void envoyer(void *x, Adr a, const uint8_t *b, int n) { struct sockaddr_in s = {.sin_family = AF_INET, .sin_port = htons(a.port), .sin_addr.s_addr = a.ip}; sendto(*(int *)x, b, n, 0, (struct sockaddr *)&s, sizeof s); }
int main(int na, char **v) {
	if (na < 4) return 1;
	int n = atoi(v[2]), duree = atoi(v[3]) * 1000, loin = na > 4 && atoi(v[4]), vus = 0; static Client c[SALLE_MAX]; Adr hote = {inet_addr(v[1]), SALLE_PORT}; Annonce an = {.id = 0}; uint32_t t0 = ms(), dem[SALLE_MAX] = {0}, tir[SALLE_MAX] = {0}, bilan = t0; int phase = -1; if (n > SALLE_MAX) return 1;
	for (int k = 0; k < n; k++) { prise[k] = socket(AF_INET, SOCK_DGRAM, 0); fcntl(prise[k], F_SETFL, O_NONBLOCK); struct sockaddr_in s = {.sin_family = AF_INET, .sin_port = htons(30000 + k)}; if (bind(prise[k], (struct sockaddr *)&s, sizeof s)) return 1; }
	for (uint32_t t; (t = ms()) - t0 < (uint32_t)duree; usleep(3000)) {
		uint8_t b[1500]; struct sockaddr_in s; socklen_t l = sizeof s; int r;
		if (!an.id) {
			static uint32_t q; if (t - q > 300) { q = t; envoyer(&prise[0], hote, b, salle_question(b)); }
			while ((r = recvfrom(prise[0], b, sizeof b, 0, (struct sockaddr *)&s, &l)) > 0) if (annonce_lire(b, r, &an)) { printf("salle de %s, %d places\n", an.nom, an.max); for (int k = 0; k < n; k++) { char nom[SALLE_NOM]; sprintf(nom, "Joueur%d", k + 2); client_entrer(&c[k], hote, an.id, 5000 + k, nom, t); } break; }
			continue;
		}
		for (int k = 0; k < n; k++) {
			Client *p = &c[k]; while ((r = recvfrom(prise[k], b, sizeof b, 0, (struct sockaddr *)&s, &l)) > 0) { client_paquet(p, hote, b, r, t); octets += r; paquets++; }
			if (p->phase == CL_DEDANS) {
				int e = (k + 1) % NB_EQUIPES, moi = p->d.equipe[p->moi]; char nom[SALLE_NOM]; sprintf(nom, "Lions %d", e + 1);
				if (moi == SANS_EQUIPE && t - dem[k] > 700 && t - t0 > 2000u + 150 * k) { dem[k] = t; int la = 0; for (int i = 0; i < NB_EQUIPES; i++) la += p->d.eq[i].la; if (p->d.eq[e].la) client_equipe(p, EQ_REJOINDRE, e, 0); else if (k < 3 && la == e) client_equipe(p, EQ_CREER, 0, nom); }
				Etat h; int ok = client_lire(p, 0, t, &h); float u = (k - n / 2.0f) * 0.09f, d = 7 + (k % 4) * 3.5f, w = t / 1000.0f + k; if (!ok) h = p->e; else vus++;
				if (loin) h.a += 3.14159f;
				p->e = (Etat){h.x + sinf(h.a + u) * d + sinf(w) * 0.8f, h.z + cosf(h.a + u) * d + cosf(w) * 0.8f, h.a + 3.14159f, 0, 1.5f, ANIM_MARCHE, 0, 0, 1, p->e.tirs};
				if (p->d.phase == D_COMBAT && p->d.pv[p->moi] > 0 && t - tir[k] > 250) {
					tir[k] = t; p->e.tirs++; int i = rand() % SALLE_MAX; Etat q;
					if (i != p->moi && p->d.equipe[i] != moi && p->d.pv[i] > 0 && client_lire(p, i, t, &q)) { p->e.a = atan2f(q.x - p->e.x, q.z - p->e.z); if (i || rand() % 6 == 0) client_touche(p, i, 0, 0); }
				}
			}
			client_tic(p, t, envoyer, &prise[k]);
		}
		if (c[0].d.phase != phase) { phase = c[0].d.phase; printf("%5.1f s phase %d manche %d score %d %d %d %d\n", (t - t0) / 1000.0, phase, c[0].d.manche, c[0].d.score[0], c[0].d.score[1], c[0].d.score[2], c[0].d.score[3]); fflush(stdout); }
		if (t - bilan >= 5000) {
			int la = 0; float ping = 0, pire = 0; uint32_t pe = 0, re = 0; for (int k = 0; k < n; k++) if (c[k].phase == CL_DEDANS) { la++; ping += c[k].ping; if (c[k].ping > pire) pire = c[k].ping; pe += c[k].perdus; re += c[k].recus; }
			printf("%5.1f s dedans %d/%d, délai %.0f ms (pire %.0f), pertes %.1f %%, reçu %.0f ko/s, %.0f paquets/s\n", (t - t0) / 1000.0, la, n, la ? ping / la : 0, pire, 100.0 * pe / (pe + re + 1), octets / 1000.0 / ((t - bilan) / 1000.0), paquets / ((t - bilan) / 1000.0)); fflush(stdout); octets = paquets = 0; bilan = t;
		}
	}
	for (int k = 0; k < n; k++) client_partir(&c[k], envoyer, &prise[k]);
	return 0;
}
