# partager_deux_zips.py COMPLET LEGER DOSSIER (les deux zips de livrer_leger.sh) : deux zips indépendants (moins de 100 Mio chacun) qui redonnent exactement le jeu complet.
#   1 = le jeu jusqu'à Kivunda ; 2 = toutes les autres cartes et missions. Chacun contient EBOOT.PBP, pour que PPSSPP le reconnaisse comme un jeu.
import zipfile, hashlib, os, sys
C,L,D=sys.argv[1:]; c=zipfile.ZipFile(C); leger={i.filename for i in zipfile.ZipFile(L).infolist()}
noms=[i for i in c.infolist() if not i.is_dir()]; E='MAKILA/EBOOT.PBP'
suite=[f'MAKILA/data/{v}_loin.bin' for v in ('goma','mabila','mabila_ruines','fuite','pinga','camps','sud_kivu')]+[f'MAKILA/data/{v}{e}' for v in ('passage','camp_siege') for e in ('.mkw','_feux.bin','_voies.bin')]
deux=lambda n: n not in leger or n in suite
P=[('MAKILA_JEU_COMPLET_1_sur_2.zip',lambda n:not deux(n)),('MAKILA_JEU_COMPLET_2_sur_2.zip',lambda n:deux(n) or n==E)]
os.makedirs(D,exist_ok=True); t={}
for p,garde in P:
    with zipfile.ZipFile(f'{D}/{p}','w') as z:
        for i in noms:
            if garde(i.filename):
                n=zipfile.ZipInfo(i.filename,i.date_time); n.compress_type=zipfile.ZIP_DEFLATED; n.external_attr=0o644<<16; z.writestr(n,c.read(i),compresslevel=9)
    z=zipfile.ZipFile(f'{D}/{p}')
    for i in z.infolist():
        h=hashlib.sha256(z.read(i)).hexdigest(); assert t.get(i.filename,h)==h; t[i.filename]=h
    s=os.path.getsize(f'{D}/{p}'); print(p,s,len(z.infolist()),'fichiers','OK' if s<104857600 else 'TROP GROS'); print('   ',[i.filename[7:] for i in z.infolist() if '2_sur' in p])
o={i.filename:hashlib.sha256(c.read(i)).hexdigest() for i in noms}; print('identique au jeu complet :',o==t,len(o))
