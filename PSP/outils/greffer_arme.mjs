// Greffe une autre arme (machette, grenade…) à la place du fusil intégré du soldat v9, pour la vue 1re personne PSP
// (même principe que greffer_ak.mjs ; placement identique au jeu Godot : character_animator.gd, GRIP_POINT et _fit_blade()).
// GARDER=1 (24/12) : le fusil reste, l'autre arme est ajoutée à côté dans un nœud « Machette » (glb_vers_psp.py --armes : le jeu montre l'une ou l'autre)
// node greffer_arme.mjs soldat.glb arme.glb sortie.glb machette|direct [ratio]
//   machette : base de Basis.looking_at((0, 0.35, 0.94), RIGHT) + GRIP_POINT (la lame part vers l'avant et un peu vers le haut)
//   machette_fps : idem mais lame orientée vers l'avant (valeurs calculées avec la pose de la main du clip debout_machette)
//   direct   : l'arme est déjà modélisée dans le repère du nœud « Fusil » (grenade) : aucune transformation
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, simplify, mergeDocuments, prune, unpartition } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
const [, , fSoldat, fArme, fSortie, mode = 'machette', r = '1.0'] = process.argv;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const soldat = await io.read(fSoldat), arme = await io.read(fArme);
await MeshoptSimplifier.ready;
if (parseFloat(r) < 1) await arme.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: parseFloat(r), error: 0.002 }));
const GRIP = [0.0, -0.058, 0.178];
let X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1], T = [0, 0, 0];
if (mode === 'machette_fps') {   // vue 1re personne : la lame part vers l'avant et un peu vers le haut, à plat (le clip « debout_machette » la tient à la verticale)
  X = [0.7886, 0.6125, 0.0539]; Y = [0.3068, -0.4676, 0.8291]; Z = [0.5329, -0.6376, -0.5561]; T = GRIP;
} else if (mode === 'machette') {
  const d = [0, 0.35, 0.94], l = Math.hypot(...d); const z = d.map(v => -v / l);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const nz = (v) => { const n = Math.hypot(...v); return v.map(c => c / n); };
  X = nz(cross([1, 0, 0], z)); Z = z; Y = cross(Z, X); T = GRIP;
}
const M = (p) => [X[0] * p[0] + Y[0] * p[1] + Z[0] * p[2] + T[0], X[1] * p[0] + Y[1] * p[1] + Z[1] * p[2] + T[1], X[2] * p[0] + Y[2] * p[1] + Z[2] * p[2] + T[2]];
const R = (n) => [X[0] * n[0] + Y[0] * n[1] + Z[0] * n[2], X[1] * n[0] + Y[1] * n[1] + Z[1] * n[2], X[2] * n[0] + Y[2] * n[1] + Z[2] * n[2]];
for (const prim of arme.getRoot().listMeshes()[0].listPrimitives()) {
  const pos = prim.getAttribute('POSITION'), nrm = prim.getAttribute('NORMAL');
  for (let i = 0; i < pos.getCount(); i++) {
    pos.setElement(i, M(pos.getElement(i, [])));
    if (nrm) nrm.setElement(i, R(nrm.getElement(i, [])));
  }
  for (const k of prim.listSemantics()) if (/^TEXCOORD_[1-9]/.test(k)) prim.setAttribute(k, null);
}
arme.getRoot().listMeshes()[0].setName('ARME_greffee');
mergeDocuments(soldat, arme);
const root = soldat.getRoot();
const fusil = root.listNodes().find(n => n.getName() === 'Fusil' && n.getMesh() && n.getMesh().getName() !== 'ARME_greffee');
const nouveau = root.listMeshes().find(m => m.getName() === 'ARME_greffee');
if (process.env.GARDER) fusil.getParentNode().addChild(soldat.createNode('Machette').setMesh(nouveau).setTranslation(fusil.getTranslation()).setRotation(fusil.getRotation()).setScale(fusil.getScale()));
else fusil.setMesh(nouveau);
const scenes = root.listScenes();
for (const s of scenes.slice(1)) { for (const c of s.listChildren()) c.dispose(); s.dispose(); }
root.setDefaultScene(scenes[0]);
await soldat.transform(prune({ keepLeaves: true }), unpartition());
let t = 0; for (const p of nouveau.listPrimitives()) t += p.getIndices().getCount() / 3;
console.log('arme greffée :', t, 'triangles,', nouveau.listPrimitives().length, 'primitive(s)');
await io.write(fSortie, soldat);
