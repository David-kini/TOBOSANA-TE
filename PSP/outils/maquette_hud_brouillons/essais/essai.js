const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const D='/home/user/canvas_hud/';const urls=JSON.parse(fs.readFileSync('/home/user/essai_hud/urls.json','utf8'));
async function ouvrir(w,h,opt={}){const b=await chromium.launch();const c=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:opt.dsf||1,hasTouch:!!opt.touch,isMobile:!!opt.touch,reducedMotion:opt.lent?'reduce':'no-preference'});const p=await c.newPage();
 p.on('pageerror',e=>console.log('ERREUR',e.message));p.on('console',m=>{if(m.type()==='error')console.log('console',m.text());});
 await p.route('**/*',r=>{const u=new URL(r.request().url());if(u.pathname.startsWith('/_blob/'))return r.fulfill({path:D+'a/'+urls[u.pathname]+'.webp',contentType:'image/webp'});if(u.pathname.endsWith('support.js'))return r.fulfill({path:'/home/user/essai_hud/faux.js',contentType:'text/javascript'});
  if(u.host==='fonts.googleapis.com')return r.fulfill({contentType:'text/css',body:"@font-face{font-family:Oswald;src:url(http://t.local/f/Oswald-Variable.ttf);font-weight:200 700}@font-face{font-family:Barlow;src:url(http://t.local/f/Barlow-Medium.ttf);font-weight:500}@font-face{font-family:Barlow;src:url(http://t.local/f/Barlow-SemiBold.ttf);font-weight:600 700}"});
  if(u.pathname.startsWith('/f/'))return r.fulfill({path:'/tmp/w/actuel/'+path.basename(u.pathname),contentType:'font/ttf'});
  if(u.pathname.endsWith('.dc.html'))return r.fulfill({path:D+'project/'+path.basename(u.pathname),contentType:'text/html; charset=utf-8'});return r.abort();});
 await p.goto('http://t.local/'+(opt.page||'Main')+'.dc.html');await p.evaluate(()=>document.fonts.ready);await p.waitForLoadState('networkidle');await p.waitForTimeout(150);return{b,p};}
module.exports={ouvrir};
