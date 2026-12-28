const {ouvrir}=require('./essai.js');(async()=>{const{b,p}=await ouvrir(1280,580);
const B=t=>p.locator('button',{hasText:t}).last();
await p.evaluate(()=>{const g=C.g;g.arme=0;g.tdi=0;});await p.waitForTimeout(400);
// horloge arrêtée : on avance image par image
await p.evaluate(()=>{clearInterval(C.h);let T=Date.now();Date.now=()=>T;window.AV=ms=>{for(let i=0;i<ms/20;i++){T+=20;C.pas();}};});
await p.screenshot({path:'m_0.png'});await p.evaluate(()=>{C.feu();C.g.feu=false;});
for(const [i,ms] of [[1,60],[2,80],[3,60],[4,60],[5,120],[6,80],[7,100]]){await p.evaluate(ms=>AV(ms),ms);await p.waitForTimeout(80);await p.screenshot({path:'m_'+i+'.png'});}
console.log(await p.evaluate(()=>[C.g.mot,C.g.pris,[...MANQUE]]));await p.evaluate(()=>{AV(400);C.feu();C.g.feu=false;AV(260)});await p.waitForTimeout(80);await p.screenshot({path:'m_8.png'});console.log(await p.evaluate(()=>[C.g.mot,C.g.m23]));await b.close();})();
