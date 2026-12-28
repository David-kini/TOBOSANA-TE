const {ouvrir}=require('./essai.js');(async()=>{const{b,p}=await ouvrir(1280,580);let n=0;
const im=async(nom)=>{const f='s_'+String(n++).padStart(2,'0')+'_'+nom+'.png';await p.screenshot({path:f});console.log(f,'|',await p.evaluate(()=>C.g.mot));};
const B=t=>p.locator('button',{hasText:t}).last();const w=ms=>p.waitForTimeout(ms);
await B('objectif').click();await w(140);await im('avis_entre');await w(700);await im('avis');await w(2500);await im('avis_apres');await B('objectif').click();await w(900);await im('avis3');await w(2600);
await B('Être').click();await w(5400);await im('vie_remonte');
await p.evaluate(()=>{C.g.m23=1;C.g.mun[3].bal=30;});await B('Tirer').hover();await p.mouse.down();await w(420);await p.mouse.up();await w(500);await im('vague3');await w(2600);
await B('Fin du combat').click();await w(250);await im('calme1');await w(2500);await im('calme2');await B('Reprendre').click();await w(400);await im('reprend');await w(500);
await p.evaluate(()=>{C.g.mun[3].bal=0;C.g.mun[3].res=0});await B('Tirer').click();await w(80);await im('plus_rien');
await B('Recommencer').click();await w(80);await im('zero');console.log(await p.evaluate(()=>[...MANQUE]));await b.close();
for(const [nom,W,H] of [['portrait',412,860],['paysage',892,412],['petit',360,640],['tablette',820,1180]]){const o=await ouvrir(W,H,{touch:1,dsf:1.5});await o.p.screenshot({path:'t_'+nom+'.png'});const d=await o.p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth,document.documentElement.scrollHeight,innerHeight]);console.log(nom,d);await o.b.close();}
})();
