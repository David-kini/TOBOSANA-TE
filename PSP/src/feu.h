#ifndef FEU_H
#define FEU_H
/* v1.3 : flammes animées à l'exécution (sprites à 4 images, braises, fumée, lueur vacillante, vent, extinction), indépendantes du jeu */
int  feu_charger(const char *chemin);          /* fichier data/<carte>_feux.bin (FEU1) ; 0 = ok */
void feu_liberer(void);
int  feu_ajouter(float x, float y, float z, float rayon, float haut);   /* feu supplémentaire (tests) ; renvoie son numéro ou -1 */
void feu_vider_extra(void);                    /* retire les feux ajoutés depuis le chargement de la carte */
void feu_eteindre(int i, float secondes);      /* extinction progressive */
void feu_maj(float dt, float cx, float cz);    /* caméra en (cx, cz) : seuls les feux proches émettent */
void feu_dessiner(float ex, float ey, float ez, float dx, float dz);   /* dx, dz : direction horizontale de la vue ; à appeler avec la matrice monde = identité */
void feu_poussiere(float x, float y, float z, float vx, float vz, unsigned int bgr);   /* v1.6 : bouffée de poussière derrière une roue */
void feu_nuage(float x, float y, float z, float vx, float vy, float vz, float taille, float vie, unsigned int bgr);   /* 27/12 : petit nuage (impact, roue, moteur touché) */
void feu_explosion(float x, float y, float z, float g);   /* 27/12 : g = 1 grenade, 1,9 obus */
int  feu_nb(void); int feu_nb_particules(void);
#endif
