import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { resample, simplify, weld, prune, dedup } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
const [inp, out, ratio, err, lock] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inp);
const tri = () => doc.getRoot().listMeshes().map(m => m.getName()+':'+m.listPrimitives().map(p => p.getIndices().getCount()/3).join('+')).join(' ');
console.log('avant', tri());
await MeshoptSimplifier.ready;
await doc.transform(
  resample({ tolerance: 1e-3 }),
  dedup(),
  simplify({ simplifier: MeshoptSimplifier, ratio: parseFloat(ratio), error: parseFloat(err || '0.002'), lockBorder: (lock || 'oui') === 'oui' }),
  prune({ keepLeaves: true, keepAttributes: true }),
);
console.log('apres', tri());
await io.write(out, doc);
