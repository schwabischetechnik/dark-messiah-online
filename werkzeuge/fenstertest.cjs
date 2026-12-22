const {chromium}=require('playwright');
const assert=require("node:assert/strict");
const path=require("node:path");
(async()=>{
assert(process.env.OUT, "OUT für die privaten Prüfbilder setzen");
require('node:fs').mkdirSync(process.env.OUT,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.BROWSER_PATH});
try{
const page=await browser.newPage({viewport:{width:1440,height:810}});
page.setDefaultTimeout(4500);
const errors=[];
page.on("pageerror",e=>errors.push(String(e)));
page.on("console",msg=>{if(msg.type()==='error')errors.push(msg.text())});
await page.addInitScript(()=>{
 const cfg={rolle:'host',netz:'lan',adresse:'',spiel:'/Steam/Dark Messiah Might and Magic Single Player'};
 const check={bereit:true,fehler:[],versionen:{advanced_sdk:'R2-03.23',dm_coop:'A2-03.23'}};
 const file={id:'steam/mm-001.sav',zeit:1797220400,karte:'l00',plaetze:[1],duo:false};
 const state={cfg,defaults:{...cfg},original:check,copy:check,files:[file]};
 window.state=state;
 window.calls=[];
 window.webkit={messageHandlers:{duo:{postMessage(msg){
  const [id,act,args]=JSON.parse(msg);window.calls.push(act);
  const net={netz:cfg.netz,route:true,profil:'passende Adressen',handshake_sekunden:24,transport:'IPv6'};
  state.net=net;
  let result;
  switch(act){
   case 'snapshot':result=state;break;
   case 'prefs':case 'network':result=Object.assign(cfg,args);break;
   case 'check':result=net;break;
   case 'backup':case 'restore':{
    result={...state.files.find(s=>s.id===args.id),id:(act==='backup'?'archiv/':'duo/')+'kopie.sav'};
    state.files.push(result);break;
   }
   case 'preview':result={fehler:[],konsole:'map l00'};break;
   case 'launch':result={gestartet:true,konsole:'map l00'};break;
  }
  setTimeout(()=>window.receive(id,structuredClone(result),null),10)
 }}}};
});
await page.goto('file://'+path.resolve('oberflaeche/index.html'));
await page.waitForSelector('.heroButtons');
const click=key=>page.click('[data-act="'+key+'"]');
const nav=key=>page.click('nav [data-value="'+key+'"]');
const snap=async key=>{
 await page.waitForTimeout(140);
 const sizes=await page.evaluate(()=>[document.querySelector('main').scrollWidth-document.querySelector('main').clientWidth,document.querySelector('main').scrollHeight-document.querySelector('main').clientHeight]);
 console.log(key,sizes);
 await page.screenshot({path:process.env.OUT+'/'+key+'.png'})
};
for(const [width,height] of [[1440,810],[1024,640]]){
 await page.setViewportSize({width,height});
 for (const screen of ['start','party','saves','network','setup','prefs']){
  await nav(screen);await page.waitForSelector('main.'+screen);
  await snap(width+'-'+screen);
  if(screen==='network'){
   await page.click('[data-value=relay]');await page.waitForSelector('.relay');await snap(width+'-relay');
   await page.click('[data-value=lan]');await page.waitForSelector('.lan');
  }
 }
}
await page.fill('#address','8.8.8.8');await click('save');await page.waitForSelector('.notice:not(:empty)');
await nav('start');await click('cancel');await page.waitForSelector('main.prefs');
await page.fill('#address','192.168.1.40');await click('save');await page.waitForTimeout(80);
await nav('start');await click('join');assert.equal(await page.inputValue('#address'),'192.168.1.40');
await click('toNet');await click('party');await page.waitForSelector('#address');
await nav('start');await click('new');await click('play');await click('accept');await page.waitForSelector('dialog[open]');await click('cancel');
await page.evaluate(()=>window.state.files.unshift({id:'duo/duo_test.sav',zeit:1797260000,karte:'l01_a',plaetze:[1,2],duo:true}));
await nav('start');await click('continue');assert.equal(await page.inputValue('#stand'),'duo/duo_test.sav');
await nav('saves');await page.click('.tabs [data-value=duo]');await click('backup');await click('restore');await click('accept');await click('resume');
assert.equal(await page.inputValue('#stand'),'duo/kopie.sav');
assert.deepEqual(errors,[]);
console.log("Alle Klickwege erfolgreich")
}finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
