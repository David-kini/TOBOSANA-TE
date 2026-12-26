/* enfants.c (inclus par main.c) : 24/12, demande de dev : « les enfants qu'on a sauvés, c'est trop peu », « changer un peu leur tenue », « les morphologies d'enfants doivent varier ».
   Les tenues sont des copies des modèles garçon et fillette dont seules les couleurs de tissu changent (les fichiers d'origine ne bougent pas) ; tissus blancs et bleus des originaux = uniforme d'école.
   Corps : k_h (hauteur) et k_l (largeur) à la place d'une taille unique. */
#define NB_TENUES_ENFANT 7
typedef struct { int fille; u8 haut[3], bas[3]; int raye; } TenueEnfant;
static const TenueEnfant TENUE_ENFANT[NB_TENUES_ENFANT] = {
	{1, {226, 168, 40}, {168, 84, 30}, 0},     /* Merveille : robe ocre */
	{0, {176, 48, 38}, {92, 74, 50}, 1},       /* Junior : maillot rouge rayé, short brun */
	{1, {70, 138, 88}, {120, 40, 92}, 0},      /* Grâce : haut vert, jupe prune */
	{0, {84, 146, 188}, {52, 58, 44}, 0}, {0, {206, 190, 120}, {40, 62, 96}, 1}, {1, {200, 96, 120}, {60, 70, 120}, 0}, {1, {222, 214, 190}, {46, 116, 116}, 1}};
static Modele tenue_enfant[NB_TENUES_ENFANT]; static int tenue_enfant_ok[NB_TENUES_ENFANT];
/* copie d'un modèle : seuls les sommets des tissus sont dupliqués, le reste est partagé */
#ifdef PS2
static u32 enfant_couleur(u32 q, float y, const void *u) { const TenueEnfant *t = u;
	int r = q & 255, v = q >> 8 & 255, b = q >> 16 & 255; const u8 *c = 0; float f = 1;
	if (r > 190 && v > 190 && b > 190) { if (y > 0.30f) c = t->haut; if (t->raye && ((int)(y * 22) & 1)) f = 0.72f; } else if (b > r + 25 && b > v + 25) c = t->bas;
	return c ? 0xff000000 | (u32)(c[2] * f) << 16 | (u32)(c[1] * f) << 8 | (u32)(c[0] * f) : q; }
static int enfant_teindre(Modele *d, const Modele *o, const TenueEnfant *t) { return modele_teindre(d, o, enfant_couleur, t); }
#else
static int enfant_teindre(Modele *d, const Modele *o, const TenueEnfant *t) {
	*d = *o; if (!o->nb_parties) return 1; if (!o->m3) return 0;
	PartiePeau *p = malloc(o->nb_parties * sizeof *p); if (!p) return 0; memcpy(p, o->p, o->nb_parties * sizeof *p); d->p = p;
	for (int i = 0; i < o->nb_parties; i++) {
		if (p[i].tex >= 0) continue; int n = p[i].nb_sommets; SommetPeauT *s = memalign(16, n * sizeof *s); if (!s) return 0; memcpy(s, p[i].s, n * sizeof *s);
		for (int k = 0; k < n; k++) {
			int r = s[k].c & 255, v = s[k].c >> 8 & 255, b = s[k].c >> 16 & 255; const u8 *c = 0; float f = 1;
			if (r > 190 && v > 190 && b > 190) { if (s[k].y > 0.30f) c = t->haut; if (t->raye && ((int)(s[k].y * 22) & 1)) f = 0.72f; }   /* chemise ; les chaussettes restent blanches */
			else if (b > r + 25 && b > v + 25) c = t->bas;
			if (c) s[k].c = 0xff000000 | (u32)(c[2] * f) << 16 | (u32)(c[1] * f) << 8 | (u32)(c[0] * f);
		}
		sceKernelDcacheWritebackRange(s, n * sizeof *s); p[i].s = s;
	}
	return 1;
}
#endif
static void enfants_charger(void) {
	for (int i = 0; i < NB_TENUES_ENFANT; i++) {
		const Modele *b = &mod_civ[TENUE_ENFANT[i].fille && nb_mod_civ > 4 ? 4 : 2]; if (nb_mod_civ < 3) return;
		Modele *d = &tenue_enfant[i]; if (!enfant_teindre(d, b, &TENUE_ENFANT[i])) continue; tenue_enfant_ok[i] = 1;
		if (b->loin) { Modele *l = malloc(sizeof *l); if (l && enfant_teindre(l, b->loin, &TENUE_ENFANT[i])) d->loin = l; }
		if (b->proche) {
			Modele *q = malloc(sizeof *q); if (!q || !enfant_teindre(q, b->proche, &TENUE_ENFANT[i])) continue; d->proche = q;
			if (q->moyen) { Modele *m = malloc(sizeof *m); if (m && enfant_teindre(m, q->moyen, &TENUE_ENFANT[i])) { q->moyen = m; if (m->loin) { Modele *l = malloc(sizeof *l); if (l && enfant_teindre(l, m->loin, &TENUE_ENFANT[i])) m->loin = l; } } }
		}
	}
}
/* tenue 0 à 6, ou -1 : uniforme d'école ; h, l : hauteur et largeur du corps (1 = le modèle) */
static void enfant_habiller(Perso *p, int tenue, float h, float l) { if (!p) return; if (tenue >= 0 && tenue_enfant_ok[tenue]) p->m = &tenue_enfant[tenue]; p->k_h = h; p->k_l = l; }
static const float CORPS_ENFANT[6][2] = {{1.12f, 0.96f}, {0.80f, 0.90f}, {0.95f, 1.14f}, {1.04f, 0.90f}, {0.88f, 1.05f}, {1.16f, 1.08f}};   /* grand mince, petit, rond, mince, petit rond, grand costaud */
static void enfant_varier(Perso *p, int modele) {   /* un enfant sans nom : un corps et une tenue au hasard, un sur deux garde l'uniforme */
	if (modele != 2 && modele != 4) return; int k = rand() % 6, t = -1; if (rand() & 1) t = modele == 4 && nb_mod_civ > 4 ? 5 + (rand() & 1) : 3 + (rand() & 1);
	enfant_habiller(p, t, CORPS_ENFANT[k][0], CORPS_ENFANT[k][1]);
}
