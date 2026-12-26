#ifndef CONTENU_H
#define CONTENU_H
#include <psptypes.h>
/* Contenus téléchargeables : catalogue en ligne, manifestes, téléchargement avec reprise, installation tout ou rien, versions.
   Logique pure, sans affichage (menu_contenu.c) ni règle de mission (mission_dl.c). Formats : PSP/contenus/LISEZMOI.md.
   Rien de ce qui est téléchargé n'est exécuté ; data/ et les sauvegardes ne sont jamais modifiés ici. */
#define JEU_VERSION 1009              /* 1.9 : version du jeu comparée à « jeu_min » (majeure * 1000 + mineure) */
#define CT_MAX 48                     /* contenus dans le catalogue */
#define CT_DEP 4
#define CT_FICH 24                    /* fichiers par contenu */
#define CT_REMP 12
enum { CT_MISSION, CT_CARTE, CT_PERSONNAGE, CT_VEHICULE, CT_ARME, CT_RESSOURCE, CT_NB_TYPES };
enum { CT_GRATUIT, CT_PROGRESSION, CT_SUPPLEMENT };
typedef struct { char id[32]; int min; } Dependance;
typedef struct { char url[128], sha[65]; u32 taille; } FichierWeb;
typedef struct {
	char id[32]; int type, ordre;
	char nom[2][64], desc[2][240];      /* 0 français, 1 lingala */
	int version, jeu_min; u32 taille, place;   /* octets à recevoir (compressés), octets une fois installé */
	FichierWeb manifeste, image;
	int nb_dep; Dependance dep[CT_DEP];
	int acces, cond_missions; char cond_fin[32];   /* débloqué après les missions 1 à cond_missions, et après la mission téléchargée cond_fin */
	int actif; char raison[2][96];      /* 0 : retiré temporairement par le serveur */
	int en_ligne;                       /* présent dans le dernier catalogue */
	int installe, precedent, active, en_attente; u32 recu;   /* état local : versions (0 = aucune), remplacement appliqué, téléchargement commencé (2 : tout reçu), octets déjà reçus */
	int dans_jeu;                       /* ville livrée avec le jeu (data/) : 1 la même, 2 une autre version */
	int livre;                          /* fourni avec le jeu (data/livre/) : ni supprimé ni téléchargé */
	int image_la;                       /* vignette déjà sur la carte */
	int abime;                          /* un fichier manque ou est faux (contenu_verifier) */
} Contenu;
typedef struct { char nom[48]; FichierWeb f; u32 zt; char zsha[65]; } FichierPack;   /* f : fichier installé ; zt > 0 : il voyage compressé (zlib), zt octets d'empreinte zsha */
typedef struct {
	char id[32]; int type, version, jeu_min; char nom[2][64], desc[2][240], entree[48]; int ordre;
	int nb_dep; Dependance dep[CT_DEP]; int nf; FichierPack f[CT_FICH]; int nr; struct { char base[48]; int fichier; } r[CT_REMP];
} Manifeste;

enum { ST_DISPONIBLE, ST_EN_COURS, ST_INTERROMPU, ST_TELECHARGE, ST_INSTALLATION, ST_INSTALLE, ST_MISE_A_JOUR, ST_INCOMPATIBLE, ST_VERROUILLE, ST_RETIRE, ST_ABIME };
enum { PH_REPOS, PH_CONNEXION, PH_CATALOGUE, PH_ANALYSE, PH_TELECHARGE, PH_VERIFIE, PH_DEBALLE, PH_INSTALLE, PH_FINI, PH_ECHEC, PH_ANNULE };
/* erreurs propres aux contenus, à la suite de celles de reseau.h */
enum { CTE_CATALOGUE = 50, CTE_MANIFESTE, CTE_ESPACE, CTE_ECRITURE, CTE_EMPREINTE, CTE_INCOMPATIBLE, CTE_DEPENDANCE, CTE_RETIRE, CTE_CONFIG, CTE_VERROUILLE, CTE_UTILISE };

extern Contenu *contenus; extern int nb_contenus;
extern char contenu_date[16];          /* date du dernier catalogue reçu */
extern int contenu_securite;           /* 1 : le démarrage précédent n'a pas abouti, les packs de remplacement ont été coupés */
/* suivi, lu par le menu à chaque image */
extern volatile int ct_phase, ct_erreur, ct_statut, ct_hors;   /* ct_hors : raison pour laquelle le dernier catalogue n'a pas pu être lu, 0 sinon */
 extern volatile u32 ct_fait, ct_total, ct_vitesse; extern volatile u32 ct_manque;   /* ct_manque : octets libres qui manquent (CTE_ESPACE) */
extern char ct_nom_dep[64];            /* CTE_DEPENDANCE, CTE_UTILISE : contenu concerné */

void contenu_init(void);               /* au lancement, avant de charger les modèles */
void contenu_demarrage_ok(void);       /* modèles chargés sans problème */
const char *contenu_chemin(const char *base);   /* fichier de data/ ou son remplaçant installé et activé */
const char *contenu_fichier(int k, const char *nom);   /* fichier d'une mission installée, cherché chez elle puis dans ses dépendances ; 0 si absent */
const char *contenu_objet(const char *sha);            /* chemin d'un fichier installé d'après son empreinte */
/* villes : une ville installée (type « carte ») remplace ou complète les fichiers de data/ qui portent le même nom */
void contenu_villes(void);             /* relit la liste des villes installées ; fil du jeu seulement */
const char *contenu_data(const char *base);     /* où lire data/goma.mkw : la ville installée, sinon data/ */
int  contenu_present(const char *base);         /* 1 si ce fichier est lisible, téléchargé ou livré avec le jeu */
int  contenu_ville(const char *mkw);            /* contenu qui apporte cette carte : data/goma.mkw -> ville_goma ; -1 si inconnu */
u32  contenu_empreinte(const char *base);       /* empreinte rapide d'une carte : deux joueurs doivent avoir la même */
int  contenu_manifeste(int k, Manifeste *m);    /* manifeste de la version installée */

void contenu_ouvrir(void);             /* le menu s'ouvre : démarre le fil de téléchargement */
void contenu_fermer(void);             /* coupe le réseau et rend la mémoire ; le jeu continue sans */
void contenu_maj(void);                /* une fois par image : prend le nouveau catalogue s'il est arrivé */
int  contenu_occupe(void);
void contenu_actualiser(void);         /* demande le catalogue */
void contenu_telecharger(int k);       /* installe, met à jour, répare ou reprend */
void contenu_arreter(int effacer);     /* effacer = 0 : pause, reprise possible ; 1 : annule et supprime les fichiers temporaires de ce contenu */
void contenu_oublier(int k);           /* supprime un téléchargement interrompu */

int  contenu_trouver(const char *id);
int  contenu_statut(int k, int terminees, int (*finie)(const char *id));
u32  contenu_reste(int k);             /* octets annoncés à télécharger, dépendances manquantes comprises */
int  contenu_desinstaller(int k);      /* 0, ou CTE_UTILISE */
int  contenu_retour(int k);            /* revient à la version précédente conservée */
int  contenu_activer(int k, int oui);  /* remplacement de modèles : appliqué au prochain lancement */
int  contenu_verifier(int k);          /* relit tous les fichiers ; 0 si intacts */
int  contenu_remplace(int k);          /* 1 si ce contenu remplace des modèles du jeu */
extern volatile u32 ct_libre;          /* place libre en Ko, 0xffffffff tant qu'elle n'est pas connue ; calculée par le fil de téléchargement (lent dans PPSSPP) */
void contenu_libre_revoir(void);
extern volatile int ct_muet;           /* 1 : une première connexion peut figer PPSSPP un instant, la musique se tait avant */
extern int contenu_modifie;            /* une installation a changé : revoir les villes présentes */
const char *contenu_image(int k);      /* vignette en cache, 0 si pas encore là */
#endif
