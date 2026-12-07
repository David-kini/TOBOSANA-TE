#!/usr/bin/env python3
"""Convertit un GLB utilisant KHR_mesh_quantization en GLB à flottants (lisible par Godot 4.3 à 4.4).
Usage : python3 -I TOOLS/dequantize_glb.py entree.glb sortie.glb
Le fichier d'entrée n'est jamais modifié. Seuls les attributs des maillages sont convertis."""
import sys, json, struct, math

COMP = {5120: ('b', 1, 127.0), 5121: ('B', 1, 255.0), 5122: ('h', 2, 32767.0), 5123: ('H', 2, 65535.0), 5125: ('I', 4, 1.0), 5126: ('f', 4, 1.0)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def main(src: str, dst: str) -> None:
    b = open(src, 'rb').read()
    magic, ver, _ = struct.unpack('<4sII', b[:12])
    assert magic == b'glTF' and ver == 2
    jlen, _ = struct.unpack('<I4s', b[12:20])
    j = json.loads(b[20:20 + jlen])
    off = 20 + jlen
    blen, btype = struct.unpack('<I4s', b[off:off + 8])
    assert btype == b'BIN\x00'
    binb = bytearray(b[off + 8:off + 8 + blen])
    accs, views = j['accessors'], j['bufferViews']
    done = {}
    for mesh in j['meshes']:
        for prim in mesh['primitives']:
            for name, ai in prim['attributes'].items():
                if ai in done:
                    continue
                a = accs[ai]
                if a['componentType'] == 5126:
                    done[ai] = True
                    continue
                fmt, size, div = COMP[a['componentType']]
                nc = NCOMP[a['type']]
                bv = views[a['bufferView']]
                stride = bv.get('byteStride') or size * nc
                base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
                out = []
                for i in range(a['count']):
                    vals = list(struct.unpack_from('<' + fmt * nc, binb, base + i * stride))
                    if a.get('normalized'):
                        vals = [max(v / div, -1.0) for v in vals]
                    if name == 'NORMAL':
                        n = math.sqrt(sum(v * v for v in vals)) or 1.0
                        vals = [v / n for v in vals]
                    out.append(vals)
                while len(binb) % 4:
                    binb.append(0)
                start = len(binb)
                for vals in out:
                    binb += struct.pack('<' + 'f' * nc, *vals)
                views.append({'buffer': 0, 'byteOffset': start, 'byteLength': len(out) * nc * 4, 'target': 34962})
                a['bufferView'] = len(views) - 1
                a['byteOffset'] = 0
                a['componentType'] = 5126
                a.pop('normalized', None)
                a['min'] = [min(v[k] for v in out) for k in range(nc)]
                a['max'] = [max(v[k] for v in out) for k in range(nc)]
                done[ai] = True
    for key in ('extensionsRequired', 'extensionsUsed'):
        if key in j:
            j[key] = [e for e in j[key] if e != 'KHR_mesh_quantization']
            if not j[key]:
                del j[key]
    while len(binb) % 4:
        binb.append(0)
    j['buffers'][0]['byteLength'] = len(binb)
    jb = json.dumps(j, separators=(',', ':')).encode()
    while len(jb) % 4:
        jb += b' '
    total = 12 + 8 + len(jb) + 8 + len(binb)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<I4s', len(jb), b'JSON') + jb)
        f.write(struct.pack('<I4s', len(binb), b'BIN\x00') + bytes(binb))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
