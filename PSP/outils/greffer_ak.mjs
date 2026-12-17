// Remplace le fusil intégré du soldat v9 (2 400 triangles, couleurs unies bois/métal) par le vrai AK texturé
// (ASSETS/models/armes/fusil/fusil_ak_detaille.glb, Quantek Studio, CC BY 4.0), allégé, pour la vue 1re personne PSP.
// Même placement que le jeu Godot (character_animator.gd) : sous le nœud « Fusil », tourné de 180° autour de Y
// (canon -Z -> +Z) et décalé de GRIP_POINT (0, -0.058, 0.178).
// node greffer_ak.mjs soldat.glb ak.glb sortie.glb [ratio]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, simplify, mergeDocuments, prune, unpartition } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
const [, , fSoldat, fAk, fSortie, r = '0.2'] = process.argv;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const soldat = await io.read(fSoldat);
const ak = await io.read(fAk);
await MeshoptSimplifier.ready;
await ak.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: parseFloat(r), error: 0.002 }));
const GRIP = [0.0, -0.058, 0.178];
for (const prim of ak.getRoot().listMeshes()[0].listPrimitives()) {
  const pos = prim.getAttribute('POSITION'), nrm = prim.getAttribute('NORMAL');
  for (let i = 0; i < pos.getCount(); i++) {
    const p = pos.getElement(i, []); pos.setElement(i, [-p[0] + GRIP[0], p[1] + GRIP[1], -p[2] + GRIP[2]]);
    if (nrm) { const n = nrm.getElement(i, []); nrm.setElement(i, [-n[0], n[1], -n[2]]); }
  }
  for (const k of prim.listSemantics()) if (/^TEXCOORD_[1-9]/.test(k)) prim.setAttribute(k, null);
}
const akNode = ak.getRoot().listNodes().find(n => n.getMesh());
const akMeshName = akNode.getMesh().getName();
akNode.getMesh().setName('AK_greffe');
mergeDocuments(soldat, ak);
const root = soldat.getRoot();
const fusil = root.listNodes().find(n => n.getName() === 'Fusil' && n.getMesh() && n.getMesh().getName() !== 'AK_greffe');
const nouveau = root.listMeshes().find(m => m.getName() === 'AK_greffe');
fusil.setMesh(nouveau);
// retire la scène et les nœuds venus de l'AK
const scenes = root.listScenes();
for (const s of scenes.slice(1)) { for (const c of s.listChildren()) c.dispose(); s.dispose(); }
root.setDefaultScene(scenes[0]);
await soldat.transform(prune({ keepLeaves: true }), unpartition());
let t = 0; for (const p of nouveau.listPrimitives()) t += p.getIndices().getCount() / 3;
console.log('AK greffé :', t, 'triangles,', nouveau.listPrimitives().length, 'primitive(s)');
await io.write(fSortie, soldat);
