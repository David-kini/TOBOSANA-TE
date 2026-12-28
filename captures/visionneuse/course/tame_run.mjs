// Ajoute debout_course_naturelle à la bibliothèque d'animations (l'ancienne reste).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder});
const [,, src, dst, optsJ] = process.argv; const O = JSON.parse(optsJ||'{}');
const K = Object.assign({hipsUp:0, leg:0.72, lowleg:0.72, foot:0.55, lean:{Chest:0,UpperChest:0,Neck:0,Head:0}, axis:'x', bob:1}, O);
const d = await io.read(src); const r = d.getRoot();
const src_a = r.listAnimations().find(x=>x.getName()==='debout_course');
const old = r.listAnimations().find(x=>x.getName()==='debout_course_naturelle'); if (old) { for (const c of old.listChannels()) c.dispose(); old.dispose(); }
const a = d.createAnimation('debout_course_naturelle');
const norm=q=>{const l=Math.hypot(...q);return q.map(x=>x/l)};
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3];
const slerp=(a,b,t)=>{let c=dot(a,b);if(c<0){b=b.map(x=>-x);c=-c;} if(c>0.9995) return norm(a.map((x,i)=>x+(b[i]-x)*t)); const th=Math.acos(c), s=Math.sin(th); const w1=Math.sin((1-t)*th)/s, w2=Math.sin(t*th)/s; return norm(a.map((x,i)=>x*w1+b[i]*w2));};
const mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1], a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0], a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3], a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const qa=(ax,deg)=>{const h=deg*Math.PI/360, s=Math.sin(h); return [ax==='x'?s:0, ax==='y'?s:0, ax==='z'?s:0, Math.cos(h)];};
const factor = (n)=> /UpperLeg$/.test(n)?K.leg : /LowerLeg$/.test(n)?K.lowleg : /Foot$/.test(n)?K.foot : null;
for (const c of src_a.listChannels()) {
  const s=c.getSampler(), n=c.getTargetNode().getName(), p=c.getTargetPath();
  const inp=s.getInput().clone(), out=s.getOutput().clone();
  const ns=d.createAnimationSampler().setInput(inp).setOutput(out).setInterpolation(s.getInterpolation());
  if (p==='rotation') {
    const v=out.getArray(), N=out.getCount();
    const f=factor(n), lean=K.lean[n];
    if (f!==null && /LowerLeg$/.test(n)) { for(let i=0;i<N;i++){const q=slerp([0,0,0,1],[v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]],f); for(let j=0;j<4;j++)v[i*4+j]=q[j];} }
    else if (f!==null) { let m=[0,0,0,0]; let ref=[v[0],v[1],v[2],v[3]];
      for(let i=0;i<N;i++){let q=[v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]]; if(dot(q,ref)<0)q=q.map(x=>-x); m=m.map((x,j)=>x+q[j]);}
      m=norm(m);
      for(let i=0;i<N;i++){const q=slerp(m,[v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]],f); for(let j=0;j<4;j++)v[i*4+j]=q[j];} }
    if (lean) for(let i=0;i<N;i++){const q=mul(qa(K.axis,lean),[v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]]); for(let j=0;j<4;j++)v[i*4+j]=q[j];}
    out.setArray(v);
  } else if (n==='Hips' && p==='translation') {
    const v=out.getArray(), N=out.getCount(); let m=0; for(let i=0;i<N;i++) m+=v[i*3+2]; m/=N;
    for(let i=0;i<N;i++) v[i*3+2]=m+(v[i*3+2]-m)*K.bob+K.hipsUp; out.setArray(v);
  }
  a.addSampler(ns); a.addChannel(d.createAnimationChannel().setTargetNode(c.getTargetNode()).setTargetPath(p).setSampler(ns));
}
await io.write(dst, d); console.log('ok', dst);
