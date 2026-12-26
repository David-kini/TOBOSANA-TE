/* v1.2 : sauvegarde de campagne.
   Format DATA.BIN (octets, petit-boutiste, 52 octets) : 'MKSV', version u16, taille u16, id u32, etat, mission, etat_mission, terminees (poids faible), cp, arme, grenades, terminees (poids fort ; 0 en version 1) (u8 chacun),
   x, z, cap en s32 (centimètres, centimètres, millièmes de radian), pv, munitions, reserve s16, morts, civils, objectifs u16, somme CRC-32 de tout ce qui précède.
   Écriture sûre : DATA.NEW est écrit puis relu et vérifié ; ensuite DATA.BIN devient DATA.OLD, DATA.NEW devient DATA.BIN, DATA.OLD est supprimé.
   Au chargement, DATA.BIN est essayé d'abord, puis DATA.OLD (coupure entre les deux renommages). Une sauvegarde n'est donc jamais détruite avant qu'une nouvelle soit valide.
   Limite : ce sont des fichiers simples dans le dossier SAVEDATA ; il n'y a pas de PARAM.SFO signé, le menu de la PSP n'affiche donc pas cette sauvegarde. */
#include <pspkernel.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include "campagne.h"
#define DOSSIER "ms0:/PSP/SAVEDATA/MAKILA00000"
static char f_bin[64] = DOSSIER "/DATA.BIN", f_new[64] = DOSSIER "/DATA.NEW", f_old[64] = DOSSIER "/DATA.OLD"; static int telechargee;   /* telechargee : fichier d'une mission téléchargée */
#define VERSION_SAUV 3   /* 26/12 : 18 missions ; poids forts (u16) de « terminees » et « objectifs » ajoutés avant la somme ; les versions 1 et 2 (48 octets) sont encore lues */
/* version 2 : 13 missions ; octet 19 (ancien octet de bourrage) = poids fort de « terminees » (était 0) ; la version 1 est encore lue et convertie */
#define TAILLE 52
#define TAILLE_V2 48
#define MISSION_DL (CAMP_NB_MISSIONS + 1)

static u32 crc32(const u8 *b, int n) {
	u32 c = 0xffffffffu;
	for (int i = 0; i < n; i++) { c ^= b[i]; for (int k = 0; k < 8; k++) c = (c >> 1) ^ (0xedb88320u & (0u - (c & 1))); }
	return ~c;
}
static void p16(u8 *b, int *o, u32 v) { b[(*o)++] = v; b[(*o)++] = v >> 8; }
static void p32(u8 *b, int *o, u32 v) { p16(b, o, v & 0xffff); p16(b, o, v >> 16); }
static u32 g16(const u8 *b, int *o) { u32 v = b[*o] | (b[*o + 1] << 8); *o += 2; return v; }
static u32 g32(const u8 *b, int *o) { u32 v = g16(b, o); return v | (g16(b, o) << 16); }

static int vers_octets(const Campagne *c, u8 *b) {
	int o = 0;
	memcpy(b, "MKSV", 4); o = 4; p16(b, &o, VERSION_SAUV); p16(b, &o, TAILLE); p32(b, &o, c->id);
	b[o++] = c->etat; b[o++] = c->mission; b[o++] = c->etat_mission; b[o++] = c->terminees & 0xff; b[o++] = c->cp; b[o++] = c->arme; b[o++] = c->grenades; b[o++] = c->terminees >> 8 & 0xff;
	p32(b, &o, (u32)(s32)lroundf(c->x * 100)); p32(b, &o, (u32)(s32)lroundf(c->z * 100)); p32(b, &o, (u32)(s32)lroundf(c->a * 1000));
	p16(b, &o, (u16)c->pv); p16(b, &o, (u16)c->munitions); p16(b, &o, (u16)c->reserve); p16(b, &o, c->morts); p16(b, &o, c->civils); p16(b, &o, c->objectifs & 0xffff);
	p16(b, &o, c->terminees >> 16); p16(b, &o, c->objectifs >> 16);
	p32(b, &o, crc32(b, o));
	return o;
}
static int depuis_octets(Campagne *c, const u8 *b, int n) {
	if (n < 8 || memcmp(b, "MKSV", 4)) return n < TAILLE_V2 ? SAUV_INCOMPLETE : SAUV_VERSION;
	int o = 4; int ver = g16(b, &o), taille = g16(b, &o);
	if (ver < 1 || ver > VERSION_SAUV) return SAUV_VERSION;
	int voulue = ver == 3 ? TAILLE : TAILLE_V2; if (taille != voulue || n != voulue) return SAUV_INCOMPLETE;
	int fin = voulue - 4; o = fin; if (g32(b, &o) != crc32(b, fin)) return SAUV_SOMME;
	Campagne t; memset(&t, 0, sizeof t); o = 8;
	t.id = g32(b, &o); t.etat = b[o++]; t.mission = b[o++]; t.etat_mission = b[o++]; t.terminees = b[o++]; t.cp = b[o++]; t.arme = b[o++]; t.grenades = b[o++]; t.terminees |= b[o++] << 8;
	t.x = (s32)g32(b, &o) / 100.0f; t.z = (s32)g32(b, &o) / 100.0f; t.a = (s32)g32(b, &o) / 1000.0f;
	t.pv = (s16)g16(b, &o); t.munitions = (s16)g16(b, &o); t.reserve = (s16)g16(b, &o); t.morts = g16(b, &o); t.civils = g16(b, &o); t.objectifs = g16(b, &o);
	if (ver == 3) { t.terminees |= g16(b, &o) << 16; t.objectifs |= g16(b, &o) << 16; }
	if (ver == 3 && telechargee && t.mission == 19) { t.mission = MISSION_DL; if (t.terminees & 1 << 18) t.terminees = 1u << (MISSION_DL - 1); t.objectifs = t.terminees; }   /* 26/12, soir : la mission téléchargée portait le numéro 19 avant la bataille d'ouverture */
	else if (ver < 3 && telechargee && t.mission == 14) {   /* la mission téléchargée portait le numéro 14 jusqu'à la version 2 */
		t.mission = MISSION_DL; if (t.terminees & 1 << 13) t.terminees = 1u << (MISSION_DL - 1); t.objectifs = t.terminees;
	}
	if (ver == 1) {   /* v1.2-v1.3 : 6 missions ; les anciennes missions 2 à 6 sont devenues 9 à 13 (Kivunda 2012 = 1 à 8) */
		u16 m = t.terminees & 1; for (int i = 1; i < 6; i++) if (t.terminees & (1 << i)) m |= 1 << (i + 7);
		t.terminees = m; if (t.mission >= 2 && t.mission <= 6) t.mission += 7;
		t.objectifs = t.terminees;
		if (t.mission == 1) { t.cp = 0; t.morts = 0; }   /* l'ancienne mission 1 n'existe plus sous cette forme : reprise au début */
	}
	/* valeurs plausibles : un fichier dont la somme est juste mais le contenu absurde est refusé aussi */
	if (t.etat > CAMP_MISSION_TERMINEE || (telechargee ? t.mission != MISSION_DL : t.mission < 1 || t.mission > CAMP_NB_MISSIONS) || t.etat_mission > MISSION_TERMINEE || t.cp >= NB_CHECKPOINTS || t.arme > 10 || t.grenades > 9 ||
	    t.pv < 1 || t.pv > 100 || t.munitions < 0 || t.munitions > 30 || t.reserve < 0 || t.reserve > 999 || !(fabsf(t.x) < 5000) || !(fabsf(t.z) < 5000)) return SAUV_SOMME;
	*c = t; return SAUV_OK;
}
static int lire_fichier(const char *nom, u8 *b, int max, int *n) {
	SceUID f = sceIoOpen(nom, PSP_O_RDONLY, 0);
	if (f < 0) return SAUV_ABSENTE;
	int r = sceIoRead(f, b, max); sceIoClose(f);
	if (r < 0) return SAUV_ERREUR_LECTURE;
	*n = r; return SAUV_OK;
}
static int essayer(const char *nom, Campagne *c) {
	u8 b[TAILLE + 16]; int n = 0, r = lire_fichier(nom, b, sizeof b, &n);
	return r != SAUV_OK ? r : depuis_octets(c, b, n);
}

void camp_emplacement(const char *nom) {
	telechargee = nom != 0; if (!nom) nom = "DATA";
	sprintf(f_bin, DOSSIER "/%.12s.BIN", nom); sprintf(f_new, DOSSIER "/%.12s.NEW", nom); sprintf(f_old, DOSSIER "/%.12s.OLD", nom);
}
u32 camp_somme(const char *t, int n) { return crc32((const u8 *)t, n); }
void camp_nouvelle(Campagne *c, u32 id, u32 terminees) {
	memset(c, 0, sizeof *c); c->id = id; c->etat = CAMP_NOUVELLE; c->mission = 1; c->etat_mission = MISSION_NON_COMMENCEE; c->terminees = terminees;
	c->pv = 100; c->munitions = 30; c->reserve = 150; c->grenades = 4;
}
int camp_sauver(const Campagne *c) {
	u8 b[TAILLE + 16]; int n = vers_octets(c, b);
	sceIoMkdir("ms0:/PSP", 0777); sceIoMkdir("ms0:/PSP/SAVEDATA", 0777); sceIoMkdir(DOSSIER, 0777);
	sceIoRemove(f_new);
	SceUID f = sceIoOpen(f_new, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (f < 0) return SAUV_ERREUR_ECRITURE;
	int w = sceIoWrite(f, b, n); sceIoClose(f);
	if (w != n) { sceIoRemove(f_new); return SAUV_ERREUR_ECRITURE; }
	Campagne verif; if (essayer(f_new, &verif) != SAUV_OK) { sceIoRemove(f_new); return SAUV_ERREUR_ECRITURE; }   /* relecture complète + somme */
	SceUID t = sceIoOpen(f_bin, PSP_O_RDONLY, 0);
	if (t >= 0) { sceIoClose(t); sceIoRemove(f_old); if (sceIoRename(f_bin, f_old) < 0) { sceIoRemove(f_new); return SAUV_ERREUR_ECRITURE; } }
	if (sceIoRename(f_new, f_bin) < 0) { sceIoRename(f_old, f_bin); return SAUV_ERREUR_ECRITURE; }
	sceIoRemove(f_old);
	return SAUV_OK;
}
int camp_charger(Campagne *c) {
	int r = essayer(f_bin, c);
	if (r == SAUV_OK) return r;
	int r2 = essayer(f_old, c);      /* coupure possible entre les deux renommages : l'ancienne sauvegarde est encore là */
	if (r2 == SAUV_OK) return r2;
	return r == SAUV_ABSENTE ? r2 : r;
}
const char *camp_message(int code) {
	switch (code) {
	case SAUV_OK: return "Sauvegarde valide.";
	case SAUV_ABSENTE: return "Aucune sauvegarde.";
	case SAUV_INCOMPLETE: return "Sauvegarde incomplète : le fichier est tronqué.";
	case SAUV_VERSION: return "Sauvegarde d'une autre version du jeu.";
	case SAUV_SOMME: return "Sauvegarde endommagée (somme de contrôle fausse).";
	case SAUV_ERREUR_LECTURE: return "Lecture de la sauvegarde impossible.";
	default: return "Écriture de la sauvegarde impossible.";
	}
}
