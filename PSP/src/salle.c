/* Salle de jeu en ligne : voir salle.h. Tout ce qui arrive du réseau est contrôlé avant d'être utilisé. */
#include <math.h>
#include <string.h>
#include "salle.h"

enum { M_QUESTION = 1, M_ANNONCE, M_ENTRER, M_ACCEPTE, M_REFUS, M_ETAT, M_MONDE, M_NOMS, M_PARTIR, M_M23 };
#define DEUX_PI 6.2831853f
#define LIMITE 160.0f          /* demi-côté des cartes, en mètres */
#define ETAT_OCTETS 9

/* ---- écriture et lecture des messages (petit-boutien, 4 octets d'en-tête : M K version type) */
typedef struct { uint8_t *b; int n; } Ecr;
typedef struct { const uint8_t *b; int n, i, faux; } Lec;
static void e8(Ecr *w, uint32_t v) { if (w->n < SALLE_PAQUET) w->b[w->n++] = v & 255; }
static void e16(Ecr *w, uint32_t v) { e8(w, v); e8(w, v >> 8); }
static void e32(Ecr *w, uint32_t v) { e16(w, v); e16(w, v >> 16); }
static uint32_t l8(Lec *r) { if (r->i >= r->n) { r->faux = 1; return 0; } return r->b[r->i++]; }
static uint32_t l16(Lec *r) { uint32_t a = l8(r); return a | l8(r) << 8; }
static uint32_t l32(Lec *r) { uint32_t a = l16(r); return a | l16(r) << 16; }
static Ecr debut(uint8_t *b, int type) { Ecr w = {b, 0}; e8(&w, 'M'); e8(&w, 'K'); e8(&w, SALLE_VERSION); e8(&w, type); return w; }
static int entete(Lec *r, const uint8_t *b, int n, int *version) {   /* renvoie le type, 0 si ce n'est pas un message du jeu */
	*r = (Lec){b, n, 0, 0}; if (n < 4 || n > SALLE_PAQUET || b[0] != 'M' || b[1] != 'K') return 0;
	*version = b[2]; r->i = 4; return b[3];
}
static void e_nom(Ecr *w, const char *s) { int fini = 0; for (int i = 0; i < SALLE_NOM - 1; i++) { if (!s[i]) fini = 1; e8(w, fini ? 0 : (uint8_t)s[i]); } }
static void l_texte(Lec *r, char *s) {   /* seulement des caractères affichables */
	int k = 0; for (int i = 0; i < SALLE_NOM - 1; i++) { int c = l8(r); if (c >= 32 && c < 127) s[k++] = c; }
	while (k > 0 && s[k - 1] == ' ') k--;
	s[k] = 0;
}
static void l_nom(Lec *r, char *s) { l_texte(r, s); if (!s[0]) strcpy(s, "Joueur"); }
static float borne(float v, float a, float b) { return v >= a && v <= b ? v : v > b ? b : a; }   /* NaN donne a */
static void e_etat(Ecr *w, const Etat *e) {
	float a = fmodf(e->a, DEUX_PI); if (!(a >= 0)) a += DEUX_PI;
	if (!(a >= 0 && a <= DEUX_PI)) a = 0;
	e16(w, (uint16_t)(int16_t)(borne(e->x, -LIMITE, LIMITE) * 200)); e16(w, (uint16_t)(int16_t)(borne(e->z, -LIMITE, LIMITE) * 200));
	e16(w, (uint32_t)(a / DEUX_PI * 65535)); e8(w, (uint8_t)(int8_t)(borne(e->regard, -1.2f, 1.2f) * 100)); e8(w, (uint32_t)(borne(e->vit, 0, 12) * 20));
	e8(w, (e->anim & 3) | (e->accroupi ? 4 : 0) | (e->pret ? 8 : 0) | (e->recharge ? 16 : 0)); e8(w, e->tirs);
}
static void l_etat(Lec *r, Etat *e) {
	e->x = borne((int16_t)l16(r) / 200.0f, -LIMITE, LIMITE); e->z = borne((int16_t)l16(r) / 200.0f, -LIMITE, LIMITE);
	e->a = l16(r) * DEUX_PI / 65535; e->regard = (int8_t)l8(r) / 100.0f; e->vit = l8(r) / 20.0f;
	uint32_t d = l8(r); e->anim = (d & 3) > ANIM_COURSE ? ANIM_ARRET : d & 3; e->accroupi = d >> 2 & 1; e->pret = d >> 3 & 1; e->recharge = d >> 4 & 1; e->tirs = l8(r);
}
static int meme(Adr a, Adr b) { return a.ip == b.ip && a.port == b.port; }

/* ------------------------------------------------------------------ la salle */
void salle_creer(Salle *s, uint32_t id, int max, int mode, int ville, uint32_t carte) {
	memset(s, 0, sizeof *s); s->id = id; s->ville = ville; s->carte = carte; s->f.hasard = id | 1; for (int k = 0; k < SALLE_MAX; k++) s->f.pv[k] = 100;
	for (int q = 0; q < DEF_QUARTIERS; q++) s->f.tenue[q] = 100;
	s->d.mode = mode; s->d.gagnant = DUEL_PERSONNE;
	int plus = mode == MODE_DUEL ? SALLE_MAX : SALLE_GROUPE; s->max = max < 2 ? 2 : max > plus ? plus : max; s->d.but = DUEL_MANCHES;
	if (mode == MODE_DUEL) {
		int n = s->max == 2 ? 0 : s->max < 2 * EQUIPE_MAX ? 2 : s->max / EQUIPE_MAX; s->d.par = n ? EQUIPE_MAX : 1; if (n) s->max = n * EQUIPE_MAX;
		for (int e = 0; e < n; e++) { s->d.eq[e].la = 1; s->d.eq[e].chef = SANS_EQUIPE; }
	}
	for (int k = 0; k < SALLE_MAX; k++) s->d.equipe[k] = SANS_EQUIPE;
}
int salle_nombre(const Salle *s) { int n = 0; for (int i = 0; i < SALLE_MAX; i++) n += s->j[i].actif; return n; }
int salle_question(uint8_t *b) { Ecr w = debut(b, M_QUESTION); return w.n; }
int salle_annonce(const Salle *s, uint8_t *b) {
	Ecr w = debut(b, M_ANNONCE); e32(&w, s->id); e8(&w, salle_nombre(s)); e8(&w, s->max); e_nom(&w, s->j[0].nom); e8(&w, s->d.mode); e8(&w, s->ville); e32(&w, s->carte); return w.n;
}
int annonce_lire(const uint8_t *b, int n, Annonce *a) {
	Lec r; int v, t = entete(&r, b, n, &v); if (t != M_ANNONCE) return 0;
	a->version = v; a->id = l32(&r); a->nb = l8(&r); a->max = l8(&r); l_nom(&r, a->nom); a->mode = a->ville = 0; a->carte = 0; if (v == SALLE_VERSION) { a->mode = l8(&r); a->ville = l8(&r); a->carte = l32(&r); if (a->mode >= NB_MODES) return 0; } return !r.faux;
}
static void envoyer_noms(const Salle *s, Adr a, Envoi f, void *ctx) {
	uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_NOMS); e32(&w, s->id); e8(&w, salle_nombre(s));
	for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) { e8(&w, i); e_nom(&w, s->j[i].nom); }
	int n = 0; for (int e = 0; e < NB_EQUIPES; e++) n += s->d.eq[e].la;
	e8(&w, n); for (int e = 0; e < NB_EQUIPES; e++) if (s->d.eq[e].la) { e8(&w, e); e8(&w, s->d.eq[e].chef); e_nom(&w, s->d.eq[e].nom); }
	f(ctx, a, b, w.n);
}
static void noms_a_tous(const Salle *s, Envoi f, void *ctx) { for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) envoyer_noms(s, s->j[i].adr, f, ctx); }
static void refuser(const Salle *s, Adr a, int raison, Envoi f, void *ctx) { uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_REFUS); e32(&w, s->id); e8(&w, raison); f(ctx, a, b, w.n); }
static void nom_unique(Salle *s, int k) {   /* deux joueurs du même nom : « Nom 2 » */
	char base[SALLE_NOM]; strcpy(base, s->j[k].nom); if (strlen(base) > SALLE_NOM - 4) base[SALLE_NOM - 4] = 0;
	for (int essai = 2; essai <= SALLE_MAX; essai++) {
		int pris = 0; for (int i = 0; i < SALLE_MAX; i++) if (i != k && s->j[i].actif && !strcmp(s->j[i].nom, s->j[k].nom)) pris = 1;
		if (!pris) return;
		char *q = s->j[k].nom; int n = strlen(base); memcpy(q, base, n); q += n; *q++ = ' '; if (essai > 9) *q++ = '0' + essai / 10;
		*q++ = '0' + essai % 10; *q = 0;
	}
}
/* ---- duel */
static uint32_t age(uint32_t ms, uint32_t t);
static void duel_phase(Duel *d, int phase, uint32_t ms, uint32_t duree) { d->phase = phase; d->fin = ms + duree; }
static int joueur_pret(const Salle *s, int k) { return s->j[k].actif && s->j[k].etat_ms && s->j[k].e.pret; }
static int equipe_nombre(const Salle *s, int e, int prets) { int n = 0; for (int k = 0; k < SALLE_MAX; k++) n += s->d.equipe[k] == e && (prets ? joueur_pret(s, k) : s->j[k].actif); return n; }
static int equipe_debout(const Salle *s, int e, int *pv) { int n = 0; *pv = 0; for (int k = 0; k < SALLE_MAX; k++) if (s->d.equipe[k] == e && joueur_pret(s, k) && s->d.pv[k] > 0) { n++; *pv += s->d.pv[k]; } return n; }
static void duel_zero(Duel *d) { memset(d->score, 0, sizeof d->score); memset(d->elim, 0, sizeof d->elim); }
static void duel_manche(Salle *s, uint32_t ms) {   /* les joueurs prêts jouent la manche ; les autres attendent la suivante, santé à 0 */
	Duel *d = &s->d; d->manche = d->manche % 250 + 1; d->gagnant = DUEL_PERSONNE; for (int k = 0; k < SALLE_MAX; k++) d->pv[k] = joueur_pret(s, k) && d->equipe[k] < NB_EQUIPES ? 100 : 0; duel_phase(d, D_PREPARATION, ms, 3500);
}
static void duel_gagner(Duel *d, int e, uint32_t ms) {
	d->gagnant = e; if (e < NB_EQUIPES) d->score[e]++;
	if (e < NB_EQUIPES && d->score[e] >= d->but) duel_phase(d, D_FIN_MATCH, ms, 9000); else duel_phase(d, D_FIN_MANCHE, ms, 3500);
}
/* ---- équipes : leur nombre est fixé par le créateur ; le premier entré est le chef */
static void equipe_quitter(Salle *s, int k) {   /* le chef qui part laisse sa place au suivant ; une équipe vide attend un nouveau chef, sans nom ni score */
	Duel *d = &s->d; int e = d->equipe[k]; d->equipe[k] = SANS_EQUIPE; if (e >= NB_EQUIPES || d->par < 2) return;
	int suivant = -1; for (int i = SALLE_MAX - 1; i >= 0; i--) if (s->j[i].actif && d->equipe[i] == e) suivant = i;
	if (suivant < 0) { d->eq[e].chef = SANS_EQUIPE; d->eq[e].nom[0] = 0; d->score[e] = 0; } else if (d->eq[e].chef == k) d->eq[e].chef = suivant;
}
static void equipe_entrer(Salle *s, int k, int e) { Duel *d = &s->d; equipe_quitter(s, k); d->equipe[k] = e; if (d->eq[e].chef == SANS_EQUIPE) d->eq[e].chef = k;
	d->pv[k] = d->phase == D_ATTENTE ? 100 : 0; d->elim[k] = 0; }
static int equipe_demande(Salle *s, int k, int type, int e, const char *nom) {
	Duel *d = &s->d; int moi = d->equipe[k]; if (d->mode != MODE_DUEL || d->par < 2) return REP_PARTIE;
	if (type == EQ_NOMMER) { if (moi >= NB_EQUIPES || d->eq[moi].chef != k) return REP_CHEF; strcpy(d->eq[moi].nom, nom); return REP_FAIT; }
	if (d->phase != D_ATTENTE && moi < NB_EQUIPES) return REP_PARTIE;
	if (type != EQ_REJOINDRE || e >= NB_EQUIPES || !d->eq[e].la) return REP_ABSENTE;
	if (e != moi && equipe_nombre(s, e, 0) >= d->par) return REP_PLEINE;
	if (e != moi) equipe_entrer(s, k, e);
	return REP_FAIT;
}
static int equipes_pretes(const Salle *s, int *joueurs) { int n = 0; *joueurs = 0; for (int e = 0; e < NB_EQUIPES; e++) { int q = equipe_nombre(s, e, 1); n += q > 0; *joueurs += q; } return n; }
static int equipes_debout(const Salle *s, int *mieux) {   /* nombre d'équipes encore en jeu ; mieux : celle qui a le plus de joueurs debout, puis le plus de santé (DUEL_PERSONNE à égalité) */
	int n = 0, vm = 0, pm = 0; *mieux = DUEL_PERSONNE;
	for (int e = 0; e < NB_EQUIPES; e++) { int p, v = equipe_debout(s, e, &p); if (!v) continue; n++; if (v > vm || (v == vm && p > pm)) { vm = v; pm = p; *mieux = e; } else if (v == vm && p == pm) *mieux = DUEL_PERSONNE; }
	return n;
}
static void duel_attendre(Duel *d) { d->phase = D_ATTENTE; d->fin = 0; d->lance = 0; d->gagnant = DUEL_PERSONNE; duel_zero(d); for (int k = 0; k < SALLE_MAX; k++) d->pv[k] = 100; }
static void duel_tic(Salle *s, uint32_t ms) {
	Duel *d = &s->d; int joueurs, prets = equipes_pretes(s, &joueurs), mieux;
	if (d->phase == D_ATTENTE) {
		int pleine = prets > 1 && joueurs >= s->max; duel_zero(d); d->gagnant = DUEL_PERSONNE; for (int k = 0; k < SALLE_MAX; k++) d->pv[k] = 100;
		if (pleine && !d->fin) d->fin = ms + DUEL_CHOIX ? ms + DUEL_CHOIX : 1;   /* en équipes, le temps de changer encore */
		if (!pleine) d->fin = 0;
		if (prets > 1 && (d->lance || (pleine && (d->par < 2 || (int32_t)(ms - d->fin) >= 0)))) { d->lance = 0; duel_manche(s, ms); }
		else if (prets < 2) d->lance = 0;
		return;
	}
	if (prets < 2) { duel_attendre(d); return; }   /* il ne reste qu'une équipe dans la salle */
	int debout = equipes_debout(s, &mieux);
	if (d->phase == D_COMBAT && debout < 2) { duel_gagner(d, debout ? mieux : DUEL_PERSONNE, ms); return; }   /* les derniers adversaires debout ont quitté la salle */
	if ((int32_t)(ms - d->fin) < 0) return;
	switch (d->phase) {
	case D_PREPARATION: duel_phase(d, D_COMBAT, ms, DUEL_DUREE); break;
	case D_COMBAT: duel_gagner(d, mieux, ms); break;
	case D_FIN_MATCH: if (d->par > 1) duel_attendre(d); else { duel_zero(d); duel_manche(s, ms); } break;   /* 1 contre 1 : revanche ; en équipes : on peut en changer, puis le créateur relance */
	default: duel_manche(s, ms);
	}
}
void salle_lancer(Salle *s) { int n; if (s->d.mode == MODE_DUEL && s->d.phase == D_ATTENTE && equipes_pretes(s, &n) > 1) s->d.lance = 1; }
/* une balle du joueur k vers (x, z) : distance, direction et cadence possibles ? */
static int balle_possible(Salle *s, int k, float x, float z, uint32_t ms) {
	Joueur *a = &s->j[k]; float dx = x - a->e.x, dz = z - a->e.z, l = sqrtf(dx * dx + dz * dz);
	if (l > DUEL_PORTEE || (l > 4 && (dx * sinf(a->e.a) + dz * cosf(a->e.a)) / l < 0.6f)) return 0;
	if (age(ms, a->tir_dispo) > 1000) a->tir_dispo = ms - 1000;   /* une seconde de balles au plus peut arriver d'un coup, après un trou du Wi-Fi */
	if ((int32_t)(a->tir_dispo + DUEL_CADENCE - ms) > 0) return 0;
	a->tir_dispo += DUEL_CADENCE; return 1;
}
static void duel_touche(Salle *s, int k, int cible, int tete, uint32_t ms) {   /* la balle de k dit avoir touché : possible ? */
	Duel *d = &s->d; if (d->phase != D_COMBAT || cible < 0 || cible >= SALLE_MAX || !joueur_pret(s, cible) || d->equipe[cible] == d->equipe[k] || d->pv[k] <= 0 || d->pv[cible] <= 0) return;   /* pas de tir ami */
	if (!balle_possible(s, k, s->j[cible].e.x, s->j[cible].e.z, ms)) return;
	d->pv[cible] -= tete ? DUEL_TETE : DUEL_CORPS; if (d->pv[cible] > 0) return;
	d->pv[cible] = 0; if (d->elim[k] < 127) d->elim[k]++;
	int mieux; if (equipes_debout(s, &mieux) < 2) duel_gagner(d, d->equipe[k], ms);
}
/* ---- défense d'une ville */
const float DEF_LIEU[DEF_QUARTIERS][2] = {{0, 10}, {40, -66}, {118, 10}, {40, 90}, {-80, 12}};   /* Goma : centre, nord, est, sud, ouest (au milieu de rues ou de carrefours) */
static uint32_t tirage(Defense *f, uint32_t n) { f->hasard = f->hasard * 1664525u + 1013904223u; return (f->hasard >> 12) % n; }
static float ecart2(float ax, float az, float bx, float bz) { return (ax - bx) * (ax - bx) + (az - bz) * (az - bz); }
static int m23_debout(const Defense *f) { int n = 0; for (int i = 0; i < DEF_PLACES; i++) n += f->m[i].etat == M23_VIVANT || f->m[i].etat == M23_A_PLACER; return n; }
static int quartiers_tenus(const Defense *f) { int n = 0; for (int q = 0; q < DEF_QUARTIERS; q++) n += f->tenue[q] > 0; return n; }
static void def_debout(Defense *f, int k, int pv) { f->etat[k] = J_DEBOUT; f->pv[k] = pv; f->soin[k] = f->regain[k] = 0; }
static void def_preparer(Defense *f, uint32_t ms) {
	uint32_t h = f->hasard; memset(f, 0, sizeof *f); f->hasard = h; for (int q = 0; q < DEF_QUARTIERS; q++) f->tenue[q] = 100;
	for (int k = 0; k < SALLE_MAX; k++) f->pv[k] = 100;
	f->phase = F_PREPARATION; f->fin = ms + DEF_PREPARATION;
}
static void def_fin(Defense *f, int phase, uint32_t ms) { f->phase = phase; f->fin = ms + 15000; f->a_venir = 0; f->pris = 0; }
static void def_vague(Defense *f, int joueurs, uint32_t ms) {
	f->vague++; f->vague_ms = ms; f->fin = 0; int reste = f->total - f->crees; f->a_venir = f->vague >= DEF_VAGUES ? reste : reste / (DEF_VAGUES - f->vague + 1);
	for (int k = 0; k < SALLE_MAX; k++) if (f->etat[k] == J_ATTEND) def_debout(f, k, 100);
	int veut = joueurs + (f->vague > 2), debout = quartiers_tenus(f); if (veut > debout) veut = debout;   /* à partir de la vague 3, un quartier de plus que de joueurs : ils ne peuvent pas tout tenir */
	f->attaque = 0; for (int n = 0, garde = 0; n < veut && garde < 200; garde++) { int q = tirage(f, DEF_QUARTIERS); if (f->tenue[q] > 0 && !(f->attaque >> q & 1)) { f->attaque |= 1 << q; n++; } }
}
static int def_cible(Defense *f, float x, float z, int proche) {   /* quartier à attaquer : tiré au sort parmi ceux de la vague, ou le plus proche encore debout */
	int q = -1; float dm = 1e9f;
	if (!proche) for (int e = 0; e < 40; e++) { int k = tirage(f, DEF_QUARTIERS); if (f->tenue[k] > 0 && (f->attaque >> k & 1)) return k; }
	for (int k = 0; k < DEF_QUARTIERS; k++) if (f->tenue[k] > 0) { float d = ecart2(x, z, DEF_LIEU[k][0], DEF_LIEU[k][1]); if (d < dm) { dm = d; q = k; } }
	return q < 0 ? 0 : q;
}
static void def_tic(Salle *s, uint32_t ms) {   /* toutes les 50 ms */
	Defense *f = &s->f; const float dt = SALLE_PERIODE / 1000.0f; int n = 0, debout = 0; for (int k = 0; k < SALLE_MAX; k++) n += joueur_pret(s, k);
	if (f->phase == F_ATTENTE) { if (n >= DEF_MIN) def_preparer(f, ms); return; }
	if (f->phase == F_PREPARATION) {
		if (n < DEF_MIN) { f->phase = F_ATTENTE; return; }
		if ((int32_t)(ms - f->fin) < 0) return;
		f->phase = F_COMBAT; for (int k = 0; k < SALLE_MAX; k++) { f->comptes[k] = joueur_pret(s, k); f->total += f->comptes[k] * DEF_PAR_JOUEUR; } f->restants = f->total; def_vague(f, n, ms); return;
	}
	if (f->phase != F_COMBAT) { if ((int32_t)(ms - f->fin) >= 0) { def_preparer(f, ms); if (n < DEF_MIN) f->phase = F_ATTENTE; } return; }
	/* joueurs : arrivée ou départ en cours de bataille, secours, retour de la santé */
	for (int k = 0; k < SALLE_MAX; k++) {
		int la = joueur_pret(s, k);
		if (la && !f->comptes[k]) { f->comptes[k] = 1; f->total += DEF_PAR_JOUEUR; f->restants += DEF_PAR_JOUEUR; def_debout(f, k, 100); f->elim[k] = 0; }
		if (!s->j[k].actif && f->comptes[k]) { f->comptes[k] = 0; int libres = f->total - f->crees - f->a_venir, r = libres < DEF_PAR_JOUEUR ? libres : DEF_PAR_JOUEUR; if (r > 0) { f->total -= r; f->restants -= r; } }
		if (!la) continue;
		if (f->etat[k] == J_DEBOUT) {
			debout++; if (age(ms, f->coup[k]) > 6000 && f->pv[k] < 100) { f->regain[k] += 10 * dt; int g = (int)f->regain[k]; f->regain[k] -= g; f->pv[k] += g; if (f->pv[k] > 100) f->pv[k] = 100; }
		} else if (f->etat[k] == J_TERRE) {
			int aide = 0; for (int i = 0; i < SALLE_MAX; i++) if (i != k && joueur_pret(s, i) && f->etat[i] == J_DEBOUT && ecart2(s->j[i].e.x, s->j[i].e.z, s->j[k].e.x, s->j[k].e.z) < 2.6f * 2.6f) aide = 1;
			if (aide) { f->soin[k] += dt / DEF_SOIN; f->t[k] += SALLE_PERIODE; if (f->soin[k] >= 1) { def_debout(f, k, 50); f->coup[k] = ms; } }   /* pendant les soins, son temps ne coule plus */
			else { f->soin[k] -= dt / 6; if (f->soin[k] < 0) f->soin[k] = 0; if (age(ms, f->t[k]) > DEF_AGONIE) f->etat[k] = J_ATTEND; }
		}
	}
	if (!debout) { def_fin(f, F_DEFAITE, ms); return; }
	/* quartiers */
	f->pris = 0;
	for (int q = 0; q < DEF_QUARTIERS; q++) if (f->tenue[q] > 0) {
		int e = 0, a = 0; float qx = DEF_LIEU[q][0], qz = DEF_LIEU[q][1];
		for (int i = 0; i < DEF_PLACES; i++) if (f->m[i].etat == M23_VIVANT && ecart2(f->m[i].x, f->m[i].z, qx, qz) < DEF_ZONE * DEF_ZONE) e++;
		for (int k = 0; k < SALLE_MAX; k++) if (joueur_pret(s, k) && f->etat[k] == J_DEBOUT && ecart2(s->j[k].e.x, s->j[k].e.z, qx, qz) < DEF_ZONE * DEF_ZONE) a++;
		if (e && !a) {   /* un M23 seul : 40 s ; trois ou plus : 20 s */ f->pris |= 1 << q; f->tenue[q] -= (1.2f + 1.2f * (e > 3 ? 3 : e)) * dt; }
		else if (a && !e && f->tenue[q] < 100) { f->tenue[q] += 4 * dt; if (f->tenue[q] > 100) f->tenue[q] = 100; }
		if (f->tenue[q] <= 0) { f->tenue[q] = 0; f->pris &= ~(1 << q); f->attaque &= ~(1 << q); for (int i = 0; i < DEF_PLACES; i++) if (f->m[i].etat && f->m[i].cible == q) f->m[i].cible = def_cible(f, f->m[i].x, f->m[i].z, 1); }
	}
	if (!quartiers_tenus(f)) { def_fin(f, F_DEFAITE, ms); return; }
	/* M23 : arrivée l'un après l'autre, puis vague suivante */
	int vivants = m23_debout(f);
	if (f->a_venir > 0 && vivants < DEF_VIVANTS && age(ms, f->cree_ms) >= 300) {
		int p = -1; uint32_t vieux = 6000;
		for (int i = 0; i < DEF_PLACES; i++) { if (f->m[i].etat == M23_LIBRE) { p = i; break; } if (f->m[i].etat == M23_MORT && age(ms, f->m[i].mort) > vieux) { vieux = age(ms, f->m[i].mort); p = i; } }
		if (p >= 0) { M23 *m = &f->m[p]; uint8_t g = m->gen + 1; memset(m, 0, sizeof *m); m->gen = g ? g : 1; m->etat = M23_A_PLACER; m->pv = DEF_PV; m->mach = tirage(f, 4) == 0; m->cible = def_cible(f, 0, 0, 0); f->a_venir--; f->crees++; f->cree_ms = ms; vivants++; }
	}
	if (!f->a_venir) {
		if (f->crees >= f->total) { if (!vivants) def_fin(f, F_VICTOIRE, ms); }
		else if (!f->fin && (vivants <= 2 || age(ms, f->vague_ms) > DEF_LONGUE)) f->fin = ms + DEF_PAUSE ? ms + DEF_PAUSE : 1;
		else if (f->fin && (int32_t)(ms - f->fin) >= 0) def_vague(f, n, ms);
	}
}
static void def_touche(Salle *s, int k, int i, int gen, int tete, uint32_t ms) {   /* la balle de k dit avoir touché le M23 de la place i */
	Defense *f = &s->f; if (f->phase != F_COMBAT || f->etat[k] != J_DEBOUT || i >= DEF_PLACES) return;
	M23 *m = &f->m[i]; if (m->etat != M23_VIVANT || m->gen != gen || !balle_possible(s, k, m->x, m->z, ms)) return;
	m->pv -= tete ? DEF_PV : DEF_CORPS; if (m->pv <= 0) { m->pv = 0; m->etat = M23_MORT; m->mort = ms; if (f->elim[k] < 255) f->elim[k]++; f->restants--; }
}
void salle_m23_poser(Salle *s, int i, const M23 *m) {
	if (i < 0 || i >= DEF_PLACES) return;
	M23 *q = &s->f.m[i]; if (q->gen != m->gen || (q->etat != M23_A_PLACER && q->etat != M23_VIVANT)) return;
	q->etat = M23_VIVANT; q->x = m->x; q->z = m->z; q->a = m->a; q->anim = m->anim; q->acc = m->acc; q->tirs = m->tirs;
}
void salle_blesser(Salle *s, int k, int degats, uint32_t ms) {
	Defense *f = &s->f; if (k < 0 || k >= SALLE_MAX || f->phase != F_COMBAT || !joueur_pret(s, k) || f->etat[k] != J_DEBOUT || degats <= 0) return;
	f->pv[k] -= degats; f->coup[k] = ms; if (f->pv[k] <= 0) { f->pv[k] = 0; f->etat[k] = J_TERRE; f->t[k] = ms; f->soin[k] = 0; }
}
static void def_ecrire(const Salle *s, Ecr *w, uint32_t ms) {
	const Defense *f = &s->f; int32_t reste = f->fin ? (int32_t)(f->fin - ms) : 0;
	e8(w, f->phase); e8(w, f->vague); e16(w, f->restants); e8(w, f->pris); e16(w, reste < 0 || f->phase == F_ATTENTE ? 0 : reste / 10);
	for (int q = 0; q < DEF_QUARTIERS; q++) e8(w, (uint32_t)ceilf(f->tenue[q]));
	for (int i = 0; i < SALLE_GROUPE; i++) { uint32_t a = age(ms, f->t[i]); e8(w, f->pv[i]); e8(w, f->etat[i]); e8(w, (uint32_t)(f->soin[i] * 100)); e8(w, f->elim[i]); e8(w, f->etat[i] == J_TERRE && a < DEF_AGONIE ? (DEF_AGONIE - a) / 1000 : 0); }
}
static int def_ecrire_m23(const Salle *s, uint8_t *b, uint32_t ms) {   /* tous les M23 : 10 octets chacun */
	Ecr w = debut(b, M_M23); e32(&w, s->id); e32(&w, ms); e16(&w, s->seq); int pn = w.n, n = 0; e8(&w, 0);
	for (int i = 0; i < DEF_PLACES; i++) {
		const M23 *m = &s->f.m[i]; if (m->etat < M23_VIVANT) continue;
		float a = fmodf(m->a, DEUX_PI); if (!(a >= 0)) a += DEUX_PI;
		if (!(a >= 0 && a <= DEUX_PI)) a = 0;
		e8(&w, i); e8(&w, m->gen); e16(&w, (uint16_t)(int16_t)(borne(m->x, -LIMITE, LIMITE) * 200)); e16(&w, (uint16_t)(int16_t)(borne(m->z, -LIMITE, LIMITE) * 200)); e8(&w, (uint32_t)(a / DEUX_PI * 255));
		e8(&w, (m->anim & 7) | (m->acc ? 8 : 0) | (m->mach ? 16 : 0) | (m->etat == M23_MORT ? 32 : 0)); e8(&w, m->tirs); e8(&w, m->cible); n++;
	}
	b[pn] = n; return w.n;
}
void salle_paquet(Salle *s, Adr de, const uint8_t *b, int n, uint32_t ms, Envoi f, void *ctx) {
	Lec r; int v, t = entete(&r, b, n, &v); if (!t) return;
	if (t == M_QUESTION) { uint8_t o[SALLE_PAQUET]; f(ctx, de, o, salle_annonce(s, o)); return; }
	uint32_t id = l32(&r), cle = l32(&r); if (r.faux || id != s->id) return;
	int k = -1; for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif && s->j[i].cle == cle && meme(s->j[i].adr, de)) k = i;
	if (t == M_ENTRER) {
		char nom[SALLE_NOM]; if (v != SALLE_VERSION) { refuser(s, de, FIN_VERSION, f, ctx); return; }
		l_nom(&r, nom); if (r.faux) return;
		if (k < 0) {
			for (int i = 0; i < s->max && k < 0; i++) if (!s->j[i].actif && (i > 0) == (de.ip != 0)) k = i;   /* la place 0 est celle du créateur */
			if (k < 0) { refuser(s, de, FIN_PLEINE, f, ctx); return; }
			Joueur *j = &s->j[k]; memset(j, 0, sizeof *j); j->actif = 1; j->adr = de; j->cle = cle; strcpy(j->nom, nom); nom_unique(s, k);
			s->d.equipe[k] = s->d.mode == MODE_DUEL && s->d.par == 1 ? k : SANS_EQUIPE; s->d.pv[k] = s->d.phase == D_ATTENTE ? 100 : 0; s->d.elim[k] = 0;
			if (!k && s->d.mode == MODE_DUEL && s->d.par > 1) equipe_entrer(s, k, 0);   /* le créateur : chef de l'équipe A */
		}
		s->j[k].vu = ms;
		uint8_t o[SALLE_PAQUET]; Ecr w = debut(o, M_ACCEPTE); e32(&w, s->id); e32(&w, cle); e8(&w, k); e8(&w, s->d.mode); e8(&w, s->ville); e8(&w, s->d.par); f(ctx, de, o, w.n);
		noms_a_tous(s, f, ctx); return;
	}
	if (k < 0 || v != SALLE_VERSION) return;
	Joueur *j = &s->j[k];
	if (t == M_PARTIR) { j->actif = 0; equipe_quitter(s, k); noms_a_tous(s, f, ctx); }
	else if (t == M_ETAT) {
		uint16_t seq = l16(&r), h = l16(&r); Etat e; l_etat(&r, &e);
		Demande q = {0}; q.type = l8(&r); if (q.type) { q.seq = l8(&r); q.eq = l8(&r); l_texte(&r, q.nom); }
		int manche = l8(&r), nt = l8(&r); Touche tt[TOUCHES_MAX]; if (nt > TOUCHES_MAX) return;
		for (int i = 0; i < nt; i++) { tt[i].seq = l16(&r); tt[i].cible = l8(&r); tt[i].gen = l8(&r); tt[i].tete = l8(&r); }
		if (r.faux) return;
		j->vu = ms; if (j->etat_ms && (int16_t)(seq - j->seq) <= 0) return;   /* arrivé en retard ou en double */
		j->seq = seq; j->t = h; j->e = e; j->etat_ms = ms ? ms : 1;
		if (q.type && q.seq != j->dem_vue) { j->dem_vue = q.seq; j->dem_rep = equipe_demande(s, k, q.type, q.eq, q.nom); if (j->dem_rep == REP_FAIT) noms_a_tous(s, f, ctx); }
		for (int i = 0; i < nt; i++) if ((int16_t)(tt[i].seq - j->touche_vue) > 0) { j->touche_vue = tt[i].seq; if (s->d.mode == MODE_DEFENSE) def_touche(s, k, tt[i].cible, tt[i].gen, tt[i].tete, ms); else if (s->d.mode == MODE_DUEL && manche == s->d.manche) duel_touche(s, k, tt[i].cible, tt[i].tete, ms); }
	}
}
/* âge d'une heure notée ; un message peut avoir été noté une milliseconde APRÈS le « maintenant » de l'appelant : âge 0, surtout pas 49 jours */
static uint32_t age(uint32_t ms, uint32_t t) { return (int32_t)(ms - t) < 0 ? 0 : ms - t; }
void salle_tic(Salle *s, uint32_t ms, Envoi f, void *ctx) {
	const uint32_t pas = salle_nombre(s) > SALLE_FOULE ? 2 * SALLE_PERIODE : SALLE_PERIODE; if (s->tic && ms - s->tic < pas) return;
	s->tic = s->tic && ms - s->tic < 2 * pas ? s->tic + pas : ms ? ms : 1; s->seq++;
	int parti = 0;
	for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif && age(ms, s->j[i].vu) > SALLE_SILENCE) { s->j[i].actif = 0; equipe_quitter(s, i); parti = 1; }
	if (s->d.mode == MODE_DUEL) duel_tic(s, ms);
	uint8_t bm[SALLE_PAQUET]; int nm = 0; if (s->d.mode == MODE_DEFENSE) { def_tic(s, ms); nm = def_ecrire_m23(s, bm, ms); }
	/* la partie commune à tous est écrite une seule fois : positions, puis duel ou défense */
	uint8_t bc[SALLE_PAQUET]; Ecr c = {bc, 0}; int n = 0; e8(&c, 0);
	for (int i = 0; i < SALLE_MAX; i++) { Joueur *j = &s->j[i]; if (!j->actif || !j->etat_ms) continue; e8(&c, i); e8(&c, age(ms, j->etat_ms) > 255 ? 255 : age(ms, j->etat_ms)); e_etat(&c, &j->e); n++; }
	bc[0] = n;
	if (s->d.mode == MODE_DUEL) {
		const Duel *u = &s->d; int32_t reste = (int32_t)(u->fin - ms); int na = 0, pa;
		e8(&c, u->phase); e8(&c, u->manche); e8(&c, u->gagnant); e16(&c, (u->phase == D_ATTENTE && !u->fin) || reste < 0 ? 0 : reste > 90000 ? 9000 : reste / 10); for (int e = 0; e < NB_EQUIPES; e++) e8(&c, u->score[e]);
		pa = c.n; e8(&c, 0); for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) { e8(&c, i); e8(&c, u->pv[i]); e8(&c, u->equipe[i]); e8(&c, u->elim[i]); na++; }
		bc[pa] = na;
	} else if (nm) def_ecrire(s, &c, ms);
	for (int d = 0; d < SALLE_MAX; d++) {
		Joueur *q = &s->j[d]; if (!q->actif) continue;
		uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_MONDE); int garde = age(ms, q->etat_ms) > 255 ? 255 : (int)age(ms, q->etat_ms);
		e32(&w, s->id); e32(&w, ms); e16(&w, s->seq); e8(&w, q->etat_ms != 0); e16(&w, q->t); e8(&w, garde); e16(&w, q->touche_vue); e8(&w, q->dem_vue); e8(&w, q->dem_rep);
		if (w.n + c.n <= SALLE_PAQUET) { memcpy(b + w.n, bc, c.n); w.n += c.n; }
		f(ctx, q->adr, b, w.n); if (nm) f(ctx, q->adr, bm, nm);
		if (parti || s->seq % 20 == d % 20) envoyer_noms(s, q->adr, f, ctx);   /* répété chaque seconde : un message perdu se rattrape */
	}
}
void salle_fermer(Salle *s, Envoi f, void *ctx) {
	uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_REFUS); e32(&w, s->id); e8(&w, FIN_FERMEE);
	for (int e = 0; e < 3; e++) for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) f(ctx, s->j[i].adr, b, w.n);   /* trois fois : le Wi-Fi peut en perdre */
}

/* ------------------------------------------------------------------ un joueur dans la salle */
void client_entrer(Client *c, Adr serveur, uint32_t salle, uint32_t cle, const char *nom, uint32_t ms) {
	memset(c, 0, sizeof *c); c->phase = CL_DEMANDE; c->serveur = serveur; c->salle = salle; c->cle = cle; c->vu = ms; c->prochain = ms; c->ping = -1;
	strncpy(c->nom, nom, SALLE_NOM - 1);
}
static void touches_vues(Client *c, uint16_t vue) { int g = 0; for (int i = 0; i < c->nt; i++) if ((int16_t)(c->t[i].seq - vue) > 0) c->t[g++] = c->t[i]; c->nt = g; }   /* la salle les a reçues : plus la peine de les répéter */
static void finir(Client *c, int raison) { c->phase = CL_FINI; c->fin = raison; }
void client_paquet(Client *c, Adr de, const uint8_t *b, int n, uint32_t ms) {
	if ((c->phase != CL_DEMANDE && c->phase != CL_DEDANS) || !meme(de, c->serveur)) return;
	Lec r; int v, t = entete(&r, b, n, &v); if (!t || l32(&r) != c->salle || r.faux) return;
	if (t == M_REFUS) { int q = l8(&r); if (!r.faux) finir(c, q >= FIN_PLEINE && q <= FIN_FERMEE ? q : FIN_FERMEE); return; }
	if (v != SALLE_VERSION) return;
	if (t == M_ACCEPTE) {
		uint32_t cle = l32(&r); int k = l8(&r), mode = l8(&r), ville = l8(&r), par = l8(&r); if (r.faux || cle != c->cle || k >= SALLE_MAX || mode >= NB_MODES || par > EQUIPE_MAX) return;
		c->moi = k; if (c->phase == CL_DEMANDE) { c->d.mode = mode; c->d.par = par; c->ville = ville; for (int i = 0; i < SALLE_MAX; i++) c->f.pv[i] = 100; for (int q = 0; q < DEF_QUARTIERS; q++) c->f.tenue[q] = 100; c->d.gagnant = DUEL_PERSONNE; for (int i = 0; i < SALLE_MAX; i++) { c->d.pv[i] = 100; c->d.equipe[i] = par == 1 && i < 2 ? i : SANS_EQUIPE; } } c->vu = ms; if (c->phase == CL_DEMANDE) { c->phase = CL_DEDANS; c->prochain = ms; }
		return;
	}
	if (c->phase != CL_DEDANS) return;
	if (t == M_NOMS) {
		int nb = l8(&r); char nom[SALLE_MAX][SALLE_NOM]; int la[SALLE_MAX] = {0};
		for (int i = 0; i < nb; i++) { uint32_t k = l8(&r); if (k >= SALLE_MAX) return; l_nom(&r, nom[k]); la[k] = 1; }
		Equipe eq[NB_EQUIPES]; memset(eq, 0, sizeof eq); int ne = l8(&r); for (int i = 0; i < ne; i++) { uint32_t e = l8(&r); if (e >= NB_EQUIPES) return; eq[e].la = 1; eq[e].chef = l8(&r); l_texte(&r, eq[e].nom); if (eq[e].chef >= SALLE_MAX && eq[e].chef != SANS_EQUIPE) return; }
		if (r.faux) return;
		memcpy(c->d.eq, eq, sizeof eq);
		c->vu = ms;
		for (int k = 0; k < SALLE_MAX; k++) { Autre *o = &c->j[k]; if (la[k]) { if (!o->actif) o->n = 0; strcpy(o->nom, nom[k]); } o->actif = la[k]; }
	} else if (t == M_MONDE) {
		uint32_t heure = l32(&r); uint16_t seq = l16(&r); int echo = l8(&r); uint16_t h = l16(&r); int garde = l8(&r); uint16_t vue = l16(&r); int dv = l8(&r), rep = l8(&r), nb = l8(&r); if (r.faux) return;
		c->vu = ms;
		if (c->a_seq) { int16_t d = seq - c->seq_recu; if (d <= 0) return; c->perdus += d - 1; }
		c->a_seq = 1; c->seq_recu = seq; c->recus++;
		if (c->recus + c->perdus >= 400) { c->recus /= 2; c->perdus /= 2; }   /* les 10 à 20 dernières secondes */
		if (echo && garde < 255) { float p = (float)(uint16_t)((uint16_t)ms - h) - garde; if (p >= 0 && p < 20000) c->ping = c->ping < 0 ? p : c->ping + (p - c->ping) * 0.1f; }
		uint32_t dec = heure - ms; int32_t plus = (int32_t)(dec - c->decalage);   /* le message arrivé le plus vite donne la meilleure heure ; on se laisse corriger lentement (1 ms par message) */
		if (!c->decale || plus > 0 || plus < -1000) { c->decalage = dec; c->decale = 1; } else if (plus < 0) c->decalage--;
		for (int i = 0; i < nb; i++) {
			uint32_t k = l8(&r), vieux = l8(&r); Etat e; l_etat(&r, &e); if (r.faux || k >= SALLE_MAX) return;
			Autre *o = &c->j[k]; uint32_t q = heure - vieux; if (vieux == 255 || !o->actif) continue;
			if (o->n && (int32_t)(q - o->h[o->n - 1].t) <= 0) continue;   /* déjà connu */
			if (o->n == SALLE_HISTO) { memmove(o->h, o->h + 1, sizeof(Instant) * (SALLE_HISTO - 1)); o->n--; }
			o->h[o->n++] = (Instant){q, e};
		}
		if (c->d.mode == MODE_DUEL) {
			Duel u = {.mode = MODE_DUEL, .par = c->d.par}; memcpy(u.eq, c->d.eq, sizeof u.eq); u.phase = l8(&r); u.manche = l8(&r); u.gagnant = l8(&r); u.fin = ms + l16(&r) * 10;
			for (int e = 0; e < NB_EQUIPES; e++) u.score[e] = l8(&r);
			for (int i = 0; i < SALLE_MAX; i++) u.equipe[i] = SANS_EQUIPE;
			for (int n = l8(&r); n > 0; n--) { uint32_t i = l8(&r); if (i >= SALLE_MAX) return; u.pv[i] = l8(&r); u.equipe[i] = l8(&r); u.elim[i] = l8(&r); if (u.pv[i] > 100 || (u.equipe[i] >= NB_EQUIPES && u.equipe[i] != SANS_EQUIPE)) return; }
			if (r.faux || u.phase > D_FIN_MATCH) return;
			if (u.manche != c->d.manche) c->nt = 0;
			c->d = u; touches_vues(c, vue); if (c->dem.type && dv == c->dem.seq) { c->dem.type = EQ_RIEN; c->dem_rep = rep; c->dem_n++; }
		} else if (c->d.mode == MODE_DEFENSE) {
			DefVue u; memset(&u, 0, sizeof u); u.phase = l8(&r); u.vague = l8(&r); u.restants = l16(&r); u.pris = l8(&r); { uint32_t t10 = l16(&r); u.fin = t10 ? ms + t10 * 10 : 0; }
			for (int q = 0; q < DEF_QUARTIERS; q++) { u.tenue[q] = l8(&r); if (u.tenue[q] > 100) return; }
			for (int i = 0; i < SALLE_GROUPE; i++) { u.pv[i] = l8(&r); u.etat[i] = l8(&r); u.soin[i] = l8(&r); u.elim[i] = l8(&r); u.delai[i] = l8(&r); if (u.pv[i] > 100 || u.etat[i] > J_ATTEND) return; }
			if (r.faux || u.phase > F_DEFAITE) return;
			c->f = u; touches_vues(c, vue);
		}
	} else if (t == M_M23 && c->d.mode == MODE_DEFENSE) {
		uint32_t heure = l32(&r); uint16_t seq = l16(&r); int nb = l8(&r); if (r.faux || (c->a_m && (int16_t)(seq - c->m_seq) <= 0)) return;
		M23 l[DEF_PLACES]; memset(l, 0, sizeof l);
		for (int j = 0; j < nb; j++) {
			uint32_t i = l8(&r); if (i >= DEF_PLACES) return;
			M23 *m = &l[i]; m->gen = l8(&r); m->x = borne((int16_t)l16(&r) / 200.0f, -LIMITE, LIMITE); m->z = borne((int16_t)l16(&r) / 200.0f, -LIMITE, LIMITE); m->a = l8(&r) * DEUX_PI / 255;
			uint32_t d = l8(&r); m->anim = d & 7; m->acc = d >> 3 & 1; m->mach = d >> 4 & 1; m->etat = d >> 5 & 1 ? M23_MORT : M23_VIVANT; m->tirs = l8(&r); m->cible = l8(&r);
		}
		if (r.faux) return;
		c->a_m = 1; c->m_seq = seq; c->vu = ms;
		for (int i = 0; i < DEF_PLACES; i++) {
			Piste *p = &c->mp[i]; if (!l[i].etat || l[i].gen != c->m[i].gen) p->n = 0;
			c->m[i] = l[i]; if (!l[i].etat) continue;
			if (p->n == M23_HISTO) { memmove(p->h, p->h + 1, sizeof(Instant) * (M23_HISTO - 1)); p->n--; }
			Etat q = {.x = l[i].x, .z = l[i].z, .a = l[i].a, .anim = l[i].anim, .accroupi = l[i].acc, .tirs = l[i].tirs, .pret = 1}; p->h[p->n++] = (Instant){heure, q};
		}
	}
}
static int client_foule(const Client *c) { int n = 0; for (int i = 0; i < SALLE_MAX; i++) n += c->j[i].actif != 0; return n > SALLE_FOULE; }
void client_tic(Client *c, uint32_t ms, Envoi f, void *ctx) {
	if (c->phase != CL_DEMANDE && c->phase != CL_DEDANS) return;
	if (ms - c->vu > SALLE_SILENCE && (int32_t)(ms - c->vu) > 0) { finir(c, c->phase == CL_DEMANDE ? FIN_SANS_REPONSE : FIN_PERDUE); return; }
	if ((int32_t)(ms - c->prochain) < 0) return;
	uint8_t b[SALLE_PAQUET]; Ecr w;
	if (c->phase == CL_DEMANDE) { w = debut(b, M_ENTRER); e32(&w, c->salle); e32(&w, c->cle); e_nom(&w, c->nom); c->prochain = ms + 400; }
	else {
		w = debut(b, M_ETAT); e32(&w, c->salle); e32(&w, c->cle); e16(&w, ++c->seq); e16(&w, ms); e_etat(&w, &c->e);
		e8(&w, c->dem.type); if (c->dem.type) { e8(&w, c->dem.seq); e8(&w, c->dem.eq); e_nom(&w, c->dem.nom); }
		e8(&w, c->d.manche); e8(&w, c->nt); for (int i = 0; i < c->nt; i++) { e16(&w, c->t[i].seq); e8(&w, c->t[i].cible); e8(&w, c->t[i].gen); e8(&w, c->t[i].tete); }
		const int pas = client_foule(c) ? 2 * SALLE_PERIODE : SALLE_PERIODE; c->prochain = (int32_t)(ms - c->prochain) > pas ? ms + pas : c->prochain + pas;
	}
	f(ctx, c->serveur, b, w.n);
}
void client_equipe(Client *c, int type, int equipe, const char *nom) {
	if (c->phase != CL_DEDANS || c->dem.type) return;   /* une demande à la fois */
	uint8_t s = c->dem.seq + 1; memset(&c->dem, 0, sizeof c->dem); c->dem.seq = s ? s : 1; c->dem.type = type; c->dem.eq = equipe; if (nom) strncpy(c->dem.nom, nom, SALLE_NOM - 1);
}
void client_partir(Client *c, Envoi f, void *ctx) {
	if (c->phase == CL_DEDANS || c->phase == CL_DEMANDE) { uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_PARTIR); e32(&w, c->salle); e32(&w, c->cle); for (int i = 0; i < 3; i++) f(ctx, c->serveur, b, w.n); }
	c->phase = CL_REPOS;
}
static float vers(float a, float b, float k) { float d = fmodf(b - a + 3 * DEUX_PI / 2, DEUX_PI) - DEUX_PI / 2; return a + d * k; }
static void piste_lire(const Instant *h, int n, uint32_t t, Etat *e) {   /* position à l'heure t, entre deux messages reçus */
	if (n == 1 || (int32_t)(t - h[0].t) <= 0) { *e = h[0].e; return; }
	int i = 0; while (i < n - 2 && (int32_t)(t - h[i + 1].t) > 0) i++;
	uint32_t ecart = h[i + 1].t - h[i].t; float u = ecart ? (float)(int32_t)(t - h[i].t) / ecart : 1;
	const Etat *a = &h[i].e, *b = &h[i + 1].e;
	float max = 1 + (ecart ? 150.0f / ecart : 0); if (u > max) u = max;   /* message en retard : il continue tout droit 0,15 s au plus, puis s'arrête */
	*e = *b; float dx = b->x - a->x, dz = b->z - a->z; if (dx * dx + dz * dz > 25) return;   /* apparu ailleurs : pas de glissade */
	e->x = a->x + dx * u; e->z = a->z + dz * u; float ur = u > 1 ? 1 : u; e->a = vers(a->a, b->a, ur); e->regard = a->regard + (b->regard - a->regard) * ur;
}
int client_lire(const Client *c, int k, uint32_t ms, Etat *e) {
	const Autre *o = &c->j[k]; if (c->phase != CL_DEDANS || k == c->moi || !o->actif || !o->n) return 0;
	piste_lire(o->h, o->n, ms + c->decalage - (client_foule(c) ? SALLE_RETARD_FOULE : SALLE_RETARD), e); return e->pret;
}
int client_lire_m23(const Client *c, int i, uint32_t ms, M23 *m) {
	*m = c->m[i]; if (!m->etat || !c->mp[i].n) return 0;
	Etat e; piste_lire(c->mp[i].h, c->mp[i].n, ms + c->decalage - SALLE_RETARD, &e); m->x = e.x; m->z = e.z; m->a = e.a; m->anim = e.anim; m->acc = e.accroupi; m->tirs = e.tirs; return 1;
}
void client_touche(Client *c, int cible, int gen, int tete) {
	if (c->phase != CL_DEDANS || (c->d.mode == MODE_DEFENSE ? c->f.phase != F_COMBAT : c->d.phase != D_COMBAT)) return;
	if (c->nt == TOUCHES_MAX) { memmove(c->t, c->t + 1, sizeof(Touche) * (TOUCHES_MAX - 1)); c->nt--; }
	c->t[c->nt++] = (Touche){++c->touche_seq, cible, gen, tete != 0};
}
