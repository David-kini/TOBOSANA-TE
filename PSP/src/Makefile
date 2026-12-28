TARGET = makila
OBJS = main.o graphismes.o contenu.o reseau.o lan.o salle.o feu.o campagne.o perso.o monde.o pr_base.o pr_decor.o pr_terrain.o pr_herbe.o pr_effets.o he_persos.o he_armes.o he_tirs.o climat.o realisme.o lointain.o hud.o images_villes.o son.o gu_base.o callbacks.o
CFLAGS = -O2 -G0 -Wall -Wno-misleading-indentation $(DEFS)
LIBS = -lcjson -lz -lmbedtls -lmbedx509 -lmbedcrypto -lpspnet_apctl -lpspnet_resolver -lpspnet_inet -lpspnet -lpspwlan -lpsputility -lpspgum -lpspgu -lpsprtc -lpspaudiolib -lpspaudio -lm
EXTRA_TARGETS = EBOOT.PBP
# 52 Mo au lieu de 24 sur PSP-2000/3000/Go et dans PPSSPP (la PSP-1000 garde ses 24 Mo)
PSP_LARGE_MEMORY = 1
PSP_EBOOT_TITLE = MAKILA - L’Est n’oublie pas
PSP_EBOOT_ICON = ICON0.PNG
PSP_EBOOT_PIC1 = PIC1.PNG
PSPSDK=$(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

# tout recompiler quand une structure change
$(OBJS): graphismes.h contenu.h reseau.h lan.h salle.h feu.h campagne.h perso.h monde.h realisme.h climat.h lointain.h hud.h images_villes.h son.h gu_base.h prairie.h pr_moteur.h heros.h he_moteur.h
reseau.o: racines_ca.h
monde.o: maisons.c abris.c
main.o: hud_formes.c hud_atlas.h heros.c en_ligne.c defense.c villes_en_ligne.h menu_contenu.c mission_dl.c ville.c armes.c visee.c machette.c kivunda2012.c mission6.c postes.c convoi.c enfants.c route_fuite.h route_passage.h partie2.c partie_camp.c bataille.c memoire.c soldats.c tenues.c coupe.c scenario_textes.h scenario_textes_ln.h
