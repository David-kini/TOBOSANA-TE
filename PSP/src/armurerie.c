/* armurerie.c (inclus par main.c) : 24/12, demande de dev : croix directionnelle gauche / droite = caractéristiques de chaque arme.
   Le jeu est suspendu ; l'arme choisie est montrée dans les mains de Patrick. Tous les chiffres sont ceux du jeu (tir_patrick, frapper, exploser). */
static int fiche_arme;
static int arme_possedee(int a) { return a == 0 ? !k12_sans_ak : a == 1 ? bras_m_ok : bras_g_ok && grenades > 0; }
static void fiche_ouvrir(int sens) { (void)sens; fiche_arme = arme; scene = S_ARMES; visee_couper(); son_jouer(SON_VIDE, 0.4f, 0); }
static int fiche_maj(u32 ap) {   /* renvoie 1 quand on la ferme */
	int d = (ap & PSP_CTRL_RIGHT) ? 1 : (ap & PSP_CTRL_LEFT) ? 2 : 0; if (d) { fiche_arme = (fiche_arme + d) % 3; son_jouer(SON_VIDE, 0.4f, 0); }
	if (ap & (PSP_CTRL_CROSS | PSP_CTRL_UP)) {
		if (!arme_possedee(fiche_arme)) { son_jouer(SON_IMPACT, 0.4f, 0); return 0; }
		if (fiche_arme != arme) { arme = arme_voulue = fiche_arme; chg_t = 0; recharge_t = 0; son_jouer(SON_RECHARGE, 0.5f, 0); } return 1;
	}
	return (ap & (PSP_CTRL_CIRCLE | PSP_CTRL_DOWN | PSP_CTRL_START)) != 0;
}
static void fiche_dessiner(void) {
	typedef struct { const char *nom, *genre, *l[3]; float v[4]; const char *t[4]; } Fiche;
	static const Fiche F[3] = {
		{"AK-47", "Fusil d'assaut", {"Vise (L) pour doubler ta précision.", "Accroupi, tu tires encore plus juste.", "Le bruit alerte les ennemis à 65 m."}, {0.34f, 1.0f, 1.0f, 0.88f}, {"34 par balle", "9 balles par seconde", "70 m", "88 % en visant, 60 % sans"}},
		{"MACHETTE", "Arme blanche", {"Silencieuse, jamais à court.", "Deux coups suffisent.", "Il faut être tout près."}, {0.70f, 0.17f, 0.05f, 1.0f}, {"70 par coup", "1,5 coup par seconde", "2,3 m", "Touche tout ce qui est devant"}},
		{"GRENADE", "Explosif", {"Explose 2,4 s après le lancer.", "Dangereuse aussi pour toi à 6 m.", "Jamais près des habitants."}, {1.0f, 0.12f, 0.35f, 0.5f}, {"160 au centre", "1 par seconde", "Lancer 20 m, souffle 7 m", "Zone"}}};
	static const char *C[4] = {"Dégâts", "Cadence", "Portée", "Précision"}; const Fiche *f = &F[fiche_arme]; int ok = arme_possedee(fiche_arme); char b[64];
	hud_debut(); hud_degrade(0, 0, 480, 30, 0xb0000000, 0x20000000); hud_rect(12, 14, 236, 244, 0xc4100c0a); hud_rect(12, 14, 236, 2, 0xff6894b0);
	hud_texte(24, 22, f->nom, 2, 0xffffffff, 0); sprintf(b, "%d / 3", fiche_arme + 1); hud_texte(238, 24, b, 1, 0xffb0b0b0, 2);
	hud_texte(24, 51, f->genre, 1, 0xff6894b0, 0);
	for (int i = 0; i < 4; i++) {
		int y = 70 + i * 25; hud_texte(24, y, C[i], 1, 0xffd8d8d8, 0); hud_texte(238, y, f->t[i], 1, 0xffb8b8b8, 2);
		hud_rect(24, y + 15, 214, 4, 0x50ffffff); hud_rect(24, y + 15, (int)(214 * f->v[i]), 4, 0xff4cc8e8);
	}
	if (fiche_arme == 0) sprintf(b, "Munitions : %d dans le chargeur, %d en réserve", munitions, reserve); else if (fiche_arme == 1) strcpy(b, "Pas de munitions"); else sprintf(b, "Il t'en reste %d", grenades);
	if (!ok) strcpy(b, fiche_arme == 0 ? "Tu n'as pas encore de fusil" : "Tu n'en as plus");
	hud_texte(24, 174, b, 1, ok ? 0xffffffff : 0xff6070ff, 0);
	for (int i = 0; i < 3; i++) hud_texte(24, 192 + i * 13, f->l[i], 1, 0xffb0b0b0, 0);
	hud_texte(24, 239, !ok ? "Rond : fermer" : fiche_arme == arme ? "En main   Rond : fermer" : "X : prendre   Rond : fermer", 1, 0xffffffff, 0);
	hud_rect(290, 238, 172, 18, 0x90000000); hud_texte(376, 241, "Gauche / Droite : autre arme", 1, 0xffffffff, 1);
}
