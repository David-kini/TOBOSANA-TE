# Remplace une image embarquée d'un GLB (par nom) sans toucher au reste (animations intactes)
import json,struct,sys
src,dst,imgname,newfile,mime=sys.argv[1:6]
d=open(src,'rb').read()
assert d[:4]==b'glTF'
jl=struct.unpack('<I',d[12:16])[0]; js=json.loads(d[20:20+jl]); bo=20+jl
bl=struct.unpack('<I',d[bo:bo+4])[0]; binc=bytearray(d[bo+8:bo+8+bl])
im=[i for i in js['images'] if i.get('name')==imgname][0]
bv=js['bufferViews'][im['bufferView']]
new=open(newfile,'rb').read()
old_off,old_len=bv.get('byteOffset',0),bv['byteLength']
pad=lambda n:(4-n%4)%4
# ajoute la nouvelle image à la fin du buffer
off=len(binc); binc+=new; binc+=b'\0'*pad(len(binc))
bv['byteOffset']=off; bv['byteLength']=len(new); im['mimeType']=mime
js['buffers'][0]['byteLength']=len(binc)
j=json.dumps(js,separators=(',',':')).encode(); j+=b' '*pad(len(j))
out=b'glTF'+struct.pack('<II',2,12+8+len(j)+8+len(binc))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(binc))+b'BIN\0'+bytes(binc)
open(dst,'wb').write(out); print('ok',len(out))
