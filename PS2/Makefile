# Version PS2 de MAKILA. PS2DEV et PS2SDK pointent sur le kit ps2dev. DEFS="-DTEST_MISSION=3 ..." pour un essai ; O = dossier de construction.
CC = mips64r5900el-ps2-elf-gcc
O ?= /tmp/ps2build
DONNEES ?= /tmp/ps2data
JEU = main feu campagne climat hud
MOTEUR = gu_ps2 monde perso pak son systeme_ps2 contenu_ps2
IRX = audsrv freesd iomanX fileXio usbd bdm bdmfs_fatfs usbmass_bd sio2man padman mcman mcserv
INC = -Icompat -Isrc -I../PSP/src -I$(PS2SDK)/ee/include -I$(PS2SDK)/common/include -I$(PS2SDK)/ports/include
CFLAGS = -D_EE -DPS2 -G0 -O2 -fno-strict-aliasing -fsingle-precision-constant -Wall -Wno-misleading-indentation -Wno-unused-function -Wno-stringop-truncation $(DEFS) $(INC)
OBJS = $(JEU:%=$(O)/j_%.o) $(MOTEUR:%=$(O)/%.o) $(O)/vu1.o $(IRX:%=$(O)/%_irx.o) $(O)/icone.o
LIBS = -L$(PS2SDK)/ee/lib -L$(PS2SDK)/ports/lib -lpatches -lfileXio -laudsrv -lpad -lmc -lcdvd -lgraph -ldma -lz -lm -lkernel
$(O)/MAKILA.ELF: $(OBJS)
	$(CC) -T$(PS2SDK)/ee/startup/linkfile -O2 $(OBJS) -o $(O)/makila.sym.elf -Wl,-zmax-page-size=128 $(LIBS)
	mips64r5900el-ps2-elf-strip -s -o $@ $(O)/makila.sym.elf
$(O)/j_%.o: ../PSP/src/%.c $(wildcard ../PSP/src/*.c ../PSP/src/*.h src/*.h compat/*.h) | $(O)
	$(CC) $(CFLAGS) -DJEU_PSP -include compat/fichiers.h -c $< -o $@
$(O)/%.o: src/%.c $(wildcard src/*.h compat/*.h ../PSP/src/*.h) | $(O)
	$(CC) $(CFLAGS) -c $< -o $@
$(O)/vu1.o: src/vu1.vsm | $(O)
	dvp-as $< -o $@
$(O)/%_irx.o: | $(O)
	$(PS2SDK)/bin/bin2c $(PS2SDK)/iop/irx/$*.irx $(O)/$*_irx.c $*_irx && $(CC) -G0 -c $(O)/$*_irx.c -o $@
$(O)/icone.o: $(DONNEES)/icone.icn | $(O)
	$(PS2SDK)/bin/bin2c $< $(O)/icone.c icone_icn && $(CC) -G0 -c $(O)/icone.c -o $@
$(O):
	mkdir -p $@
