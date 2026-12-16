#ifndef GU_BASE_H
#define GU_BASE_H
#define BUF_WIDTH 512
#define SCR_WIDTH 480
#define SCR_HEIGHT 272
void gu_demarrer(void);
void gu_debut_image(unsigned int ciel);
void gu_fin_image(void);
extern unsigned int __attribute__((aligned(16))) gu_liste[262144];
#endif
