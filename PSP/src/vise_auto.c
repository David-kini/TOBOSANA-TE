/* vise_auto.c : visée automatique au doigt (inclus dans main.c, version portable seulement ; demande de dev, 26/12 : « comme Free Fire »).
   Un petit cercle rouge se pose sur l'ennemi proche vers lequel on regarde et le quitte dès qu'on regarde ailleurs ; le bouton de tir tourne Patrick vers lui, puis tire.
   Clavier, souris, manette et PSP : rien ne change. Les adversaires humains du duel ne sont jamais visés. */
#define VA_PORTEE 45.0f
#define VA_TOUR 8.0f     /* rad/s vers la cible quand on tire */
static int va_engin = -1;                       /* moto ou pick-up visé quand aucun combattant ne l'est */
static float va_main, va_du, va_test, va_ecart; /* le doigt tourne la vue ; un appui bref attend encore sa balle ; prochain choix ; angle restant */
static int va_actif(void) { return port_appareil() == APP_TACTILE; }

static float va_note(float x, float z, int garde) {   /* le plus petit gagne ; négatif : hors de portée ou pas devant */
	float dx = x - patrick->x, dz = z - patrick->z, d = sqrtf(dx * dx + dz * dz); if (d > VA_PORTEE + (garde ? 4 : 0) || d < 0.4f) return -1;
	float a = fabsf(ecart_angle(patrick->a, angle_vers(dx, dz))), cone = d < 8 ? 0.62f : 0.40f; if (a > cone * (garde ? 1.15f : 1)) return -1;
	return 1 + a * 1.6f + d / VA_PORTEE * 0.5f - (garde ? 0.12f : 0);
}
static void va_choisir(float dt) {
	if (cible >= 0 && (persos[cible].etat == E_MORT || persos[cible].type != T_M23)) cible = -1;
	if (va_engin >= 0 && !engin_ennemi(&engins[va_engin])) va_engin = -1;
	if ((va_test -= dt) > 0) return;
	va_test = 0.07f;
	float ox = patrick->x + pench_x, oy = patrick->y + oeil_h, oz = patrick->z + pench_z, mieux = 1e9f; int m = -1;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue;
		float n = va_note(q->x, q->z, i == cible); if (n < 0 || n >= mieux) continue;
		if (monde_vue_libre(ox, oy, oz, q->x, q->y + 1.4f - 0.6f * q->acc, q->z)) { mieux = n; m = i; }
	}
	cible = m;
	int e = -1; if (m < 0) for (int i = 0; i < MAX_ENGINS; i++) {
		Engin *g = &engins[i]; if (!engin_ennemi(g) || g->type == EN_CHAR) continue;   /* le fusil ne peut rien contre le char */
		float n = va_note(g->x, g->z, i == va_engin); if (n < 0 || n >= mieux) continue;
		if (monde_vue_libre(ox, oy, oz, g->x, g->y + 1.1f, g->z)) { mieux = n; e = i; }
	}
	va_engin = e;
}
static int va_point(float *x, float *y, float *z) {   /* la poitrine de l'ennemi visé */
	if (cible >= 0) { Perso *q = &persos[cible]; *x = q->x; *y = q->y + 1.2f - 0.45f * q->acc; *z = q->z; return 1; }
	if (va_engin >= 0) { Engin *g = &engins[va_engin]; *x = g->x; *y = g->y + 0.9f; *z = g->z; return 1; }
	return 0;
}
/* à chaque image, avant l'arme. rx, ry : ce que le doigt vient de tourner */
static void va_viser(SceCtrlData *pad, u32 appuye, float rx, float ry, float dt) {
	float x, y, z; int tire = (pad->Buttons & PSP_CTRL_RTRIGGER) != 0;
	if (fabsf(rx) + fabsf(ry) > 0.9f * dt) va_main = 0.15f; else if (va_main > 0) va_main -= dt;
	if (est_feu(arme) && (appuye & PSP_CTRL_RTRIGGER)) va_du = 0.35f; else if (va_du > 0) va_du -= dt;
	va_ecart = 0; if (arme == A_GRENADE || arme == A_BOMBE || !(tire || va_du > 0 || coup_t > 0) || !va_point(&x, &y, &z)) { if (!tire) va_du = 0; return; }
	if (va_du > 0) pad->Buttons |= PSP_CTRL_RTRIGGER;
	float dx = x - patrick->x, dz = z - patrick->z, d = sqrtf(dx * dx + dz * dz); if (arme == A_MACHETTE && d > 4.5f) return;
	if (va_main > 0) return;   /* le joueur tourne lui-même : il change d'ennemi */
	tourner_vers(patrick, angle_vers(dx, dz), VA_TOUR, dt); va_ecart = fabsf(ecart_angle(patrick->a, angle_vers(dx, dz)));
	float t = atan2f(y - (patrick->y + oeil_h), d), k = dt * 16 > 1 ? 1 : dt * 16; tangage += (t - tangage) * k;
}
static int va_prete(void) { return va_ecart < 0.05f; }   /* la balle attend que l'arme soit tournée vers la cible */
static void va_cercle(void) {
	float x, y, z; int sx, sy; if (!va_actif() || visee_on || !va_point(&x, &y, &z) || !projeter(x, y, z, &sx, &sy)) return;
	float dx = x - patrick->x, dz = z - patrick->z, r = 100.0f / (sqrtf(dx * dx + dz * dz) + 0.5f) + 5; if (r > 20) r = 20;
	typedef struct { u32 c; float x, y, z; } V; enum { N = 24 }; V *v = sceGuGetMemory(2 * (N + 1) * sizeof(V));
	for (int i = 0; i <= N; i++) { float a = i * 2 * PI / N, c = cosf(a), s = sinf(a); v[2 * i] = (V){0xb83838f0, sx + c * r, sy + s * r, 0}; v[2 * i + 1] = (V){0xb83838f0, sx + c * (r + 1.3f), sy + s * (r + 1.3f), 0}; }
	sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2 * (N + 1), 0, v);
}
