const {ouvrir}=require('./essai.js');(async()=>{const{b,p}=await ouvrir(1280,580);await p.screenshot({path:'e1_depart.png'});console.log('manque',await p.evaluate(()=>[...MANQUE]));
const j=(n)=>p.evaluate(n);const clic=async t=>{await p.getByRole('button',{name:t,exact:false}).last().click();};
await p.locator('button',{hasText:'Tirer'}).last().hover();await p.mouse.down();await p.waitForTimeout(60);await p.screenshot({path:'e2_tir.png'});await p.waitForTimeout(330);await p.screenshot({path:'e3_mort.png'});await p.waitForTimeout(500);await p.mouse.up();await p.waitForTimeout(100);await p.screenshot({path:'e4.png'});
console.log(await p.evaluate(()=>[C.g.m23,C.g.mun[3].bal,C.g.ph,C.g.mot]));await b.close();})();
