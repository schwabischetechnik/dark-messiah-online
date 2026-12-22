'use strict';
const $ = s=>document.querySelector(s);
const main=$('main'), dialog=$('dialog');
const names=['Start','Partie','Spielstände','Verbindung','Einrichtung','Einstellungen'];
const pages=['start','party','saves','network','setup','prefs'];
const shapes=[
 'M2 11 12 2 22 11 M5 9V21H10V14H14V21H19V9',
 'M4 20 18 6 22 2 21 7 6 21 M3 15 9 21 M2 2 7 3 21 18 18 21 3 6Z M21 15 15 21',
 'M3 3H17L21 7V21H3Z M7 3V10H17V3 M7 21V14H17V21 M14 6V7',
 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M2 12H22 M4 6.5H20 M4 17.5H20 M12 2C5 6 5 18 12 22 19 18 19 6 12 2 M12 2V22',
 'M3 21 16 8 M13 5 17 1 23 7 19 11Z M9 7 21 19 19 21 7 9 M1 8 8 1 12 5 5 12Z',
 'M10 2H14L15 5 18 6 21 5 23 9 20 12 22 15 20 19 17 18 15 20 14 23 10 23 9 20 6 18 3 19 1 15 4 12 1 9 3 5 6 6 9 5Z M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 'M2 6H9L11 8H22V20H2Z M2 11H22'
];
function icon(i){return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+shapes[i]+'"/></svg>'}
const esc = v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const button=(act,label,kind='secondary',more='')=>`<button class="${kind}${kind==='primary'?' gold':''}" data-act="${act}" ${more}>${label}</button>`;
const text=(act,label)=>button(act,label,'text');
const heading=title=>`<div class="heading"><h1>${title}</h1><div class="rule"><b></b></div></div>`;
const option=(v,label,selected)=>`<option value="${esc(v)}" ${selected===v?'selected':''}>${esc(label)}</option>`;
const segments=(act,choices,selected)=>'<div class="segments">'+Object.entries(choices).map(([v,label])=>button(act,label,v===selected?'gold':'','data-value="'+v+'" aria-pressed="'+(v===selected)+'"')).join('')+'</div>';
const roles={host:'Host',gast:'Gast'}, nets={lan:'LAN',relay:'Privates Relay'};
const select=(key,label,options)=>`<label>${label}<select id="${key}">${options}</select></label>`;
const choose=(key,label,options,v)=>select(key,label,Object.entries(options).map(([value,name])=>option(value,name,v)).join(''));
const address=(v,locked=false)=>`<label>LAN-Adresse<input type="text" spellcheck="false" id="address" placeholder="192.168.1.20" value="${esc(v)}" ${locked?'readonly':''}></label>`;
const date=t=>new Date(t*1000).toLocaleString('de-DE',{dateStyle:'short',timeStyle:'short'});
const label=s=>s.id.split('/').pop().replace(/_[0-9]+_[a-f0-9]{64}\.sav$/,'.sav');
const mapName=s=>s.karte?.toUpperCase()||'Unlesbar';
const isCampaign=s=>s.id.startsWith('duo/')&&s.duo;
const isBackup=s=>s.id.startsWith('archiv/');
let seq=0,data,screen='start',busy=false,timer,dirty=false,tab='duo',current,session,mode,stand,auto=false,back=false;
const queue=new Map();
function call(action,args={}){
 return new Promise((resolve,reject)=>{
  const id=++seq;queue.set(id,{resolve,reject});
  window.webkit.messageHandlers.duo.postMessage(JSON.stringify([id,action,args]));
 });
}
window.receive=(id,val,error)=>{
 const p=queue.get(id);queue.delete(id);if(!p)return;
 if(error)p.reject(new Error(error));else p.resolve(val);
};
function notice(message){
 clearTimeout(timer);$('#toast').textContent=message;$('#toast').hidden=false;
 timer=setTimeout(()=>$('#toast').hidden=true,3400);
}
function modal(title,body,yes='Schließen',cancel=false){
 if(dialog.open)dialog.close();
 dialog.innerHTML='<h2 id="modalHeading">'+esc(title)+'</h2>'+body+'<div class="actions">'+(cancel?button('cancel','Abbrechen'):'')+button('accept',yes,'primary')+'</div>';
 dialog.returnValue='';dialog.showModal();
 return new Promise(resolve=>{dialog.onclose=()=>resolve(dialog.returnValue==='yes')});
}
async function run(fn,title='Einen Moment …'){
 if(busy)return;
 busy=true;$('#wait span').textContent=title;
 const timeout=setTimeout(()=>{if(!dialog.open)$('#wait').hidden=false},320);
 try{await fn()}catch(err){
  if(!data)main.innerHTML='<section>'+heading('Start nicht möglich')+'<p>'+esc(err.message)+'</p>'+button('reload','Erneut prüfen')+button('reset','Vorgaben zurücksetzen')+'</section>';
  else await modal('Aktion nicht möglich','<p>'+esc(err.message)+'</p>');
 }finally{busy=false;clearTimeout(timeout);$('#wait').hidden=true}
}
async function refresh(first=false){
 data=await call('snapshot');
 if(first||!session){
  session={rolle:data.cfg.rolle,adresse:data.cfg.adresse};
  tab=data.files.some(s=>s.id.startsWith('duo/'))?'duo':'steam';
  screen=data.copy.bereit?'start':'setup';
 }
 if(!data.files.some(s=>s.id===stand&&isCampaign(s)))stand=data.files.find(isCampaign)?.id;
 if(!stand||!mode)mode=stand?'fortsetzen':'neu';
 if(session.rolle!==data.cfg.rolle||session.adresse!==data.cfg.adresse)data.net=await call('check',session);
 render();
}
function home(){
 const last=data.files.find(isCampaign);
 return `<div class="eyebrow">${last?'Letzte Partie':'Koop-Kampagne'}</div>
 <h1>${last?esc(mapName(last)):'Stonehelm'}</h1>
 <div class="lead">${last?esc(date(last.zeit)):'Kapitel 1'} &nbsp;·&nbsp; 2 Spieler</div>
 <div class="heroButtons">${last?button('continue','Fortsetzen','primary'):''}
 ${button('new','Neue Kampagne',last?'secondary':'primary')}${button('join','Beitreten')}
 ${last?'':button('browse','Spielstände')}</div>`;
}
function party(){
 const host=session.rolle==='host',relay=data.cfg.netz==='relay',load=host&&mode==='fortsetzen';
 const choices=data.files.filter(isCampaign);
 return heading('Partie vorbereiten')+segments('role',roles,session.rolle)+
 (host?select('mode','Spielmodus',option('neu','Neue Kampagne',mode)+(choices.length?option('fortsetzen','Fortsetzen',mode):''))+
 (load?select('stand','Spielstand',choices.map(s=>option(s.id,mapName(s)+' · '+label(s)+' · '+date(s.zeit),stand)).join('')):'<p class="muted">Stonehelm · Zwei Spieler</p>'):
 (relay?'<label>Host im Tunnel<input readonly value="10.77.42.2:27015"></label>':address(session.adresse)))+
 '<div class="muted">'+nets[data.cfg.netz]+text('toNet','Verbindung prüfen')+'</div>'+
 (load?'<p class="muted">Erst laden, wenn der Gast in der Lobby ist.</p>':'<label class="inline"><input id="auto" type="checkbox" '+(auto?'checked':'')+'>Startbefehl übergeben (Test)</label>')+
 '<div class="notice" role="alert"></div>'+button('play','Spiel starten','primary')+
 '<div class="tags">'+(host?'Gast':'Spielhost')+' · Ungeprüft</div>';
}
const img=s=>'<div class="image">'+(s.preview?'<img alt="" src="data:image/png;base64,'+s.preview+'">':'<img alt="" class="castle" src="../entwurf/bilder/03-spielstaende.png">')+'</div>';
function shelf(){
 const entries=data.files.filter(s=>s.id.startsWith(tab+'/'));
 const picked=entries.find(s=>s.id===current)||entries[0];current=picked?.id;
 const tabs={duo:'Kampagne',steam:'Einzelspieler',archiv:'Sicherungen'};
 let html=heading('Spielstände')+'<div class="tabs">'+Object.entries(tabs).map(([k,name])=>button('tab',name,'','data-value="'+k+'" aria-pressed="'+(tab===k)+'"')).join('')+text('reload','Aktualisieren')+'</div>';
 if(!picked)return html+'<div class="panel empty">'+({duo:'Noch keine Kampagne in der Testkopie gespeichert.',archiv:'Noch keine Sicherungen angelegt.',steam:'Keine Spielstände in der Steam-Installation.'}[tab])+'</div>';
 const list=entries.map(s=>button('pick',img(s)+'<span><strong>'+esc(label(s))+'</strong><small>'+esc(date(s.zeit))+'</small><small>'+esc(mapName(s))+'</small></span>','entry card','data-id="'+esc(s.id)+'" aria-pressed="'+(s===picked)+'"')).join('');
 const details=img(picked)+'<h2>'+esc(mapName(picked))+'</h2><div class="filename" title="'+esc(picked.id)+'">'+esc(label(picked))+'</div>'+
 (picked.fehler?'<div class="notice">'+esc(picked.fehler)+'</div>':'<div class="muted">'+picked.plaetze.length+' Spieler · Platz '+picked.plaetze.join(' und ')+'</div><div class="actions">'+
 (isBackup(picked)?(picked.duo?button('restore','Wiederherstellen','primary'):'<small>Einzelstand · Nur archiviert</small>'):button('backup','Sichern',isCampaign(picked)?'secondary':'primary')+(isCampaign(picked)?button('resume','Fortsetzen','primary'):''))+'</div>');
 return html+'<div class="shelf"><div class="list">'+list+'</div><div class="panel details">'+details+'</div></div>';
}
function network(){
 const n=data.net, relay=n.netz==='relay';
 const transport=role=>session.rolle===role&&n.transport?'<small>'+esc(n.transport)+'</small>':'';
 const map='<div class="map '+(relay?'relay':'lan')+'"><div class="part"></div>'+
 '<div class="roles"><span>Host'+transport('host')+'</span>'+(relay?'<span>Relay</span>':'<span>LAN</span>')+'<span>Gast'+transport('gast')+'</span></div></div>';
 const row=(k,v)=>'<dt>'+k+'</dt><dd>'+esc(v)+'</dd>';
 const profile=relay?row('Profil',n.profil)+row('Relay',n.handshake_sekunden==null?'Ungeprüft':'Handshake vor '+n.handshake_sekunden+' s'):'';
 return heading('Verbindung')+segments('net',nets,n.netz)+map+'<div class="panel diagnosis"><dl>'+row('Rolle',roles[session.rolle])+profile+
 row('Route',n.route==null?(relay?'Ungeprüft':session.rolle==='host'?'Lokales Spiel':'Ziel fehlt'):n.route?'Vorhanden':'Fehlt')+
 row('Spielhost','Ungeprüft')+'</dl><div class="controls">'+button('probe','Verbindung prüfen','primary')+
 '<div class="row">'+(relay?text('tunnel',n.route?'Tunnel trennen':'Tunnel verbinden'):'')+text('party',back?'Zurück zur Partie':'Zur Partie')+'</div></div></div>';
}
function setup(){
 const initial=data.original, test=data.copy;
 const check=(name,ok,version='')=>'<div class="check"><i class="'+(ok?'':'bad')+'">'+(ok?'✓':'!')+'</i>'+name+'<small>'+esc(version||(ok?'Bereit':'Prüfen'))+'</small></div>';
 const lines=initial.fehler, fail=lines.length||!test.bereit;
 return heading('Einrichtung')+'<div class="panel">'+button('folder',icon(6)+'<span>Steam · '+esc(data.cfg.spiel.endsWith('/Dark Messiah Might and Magic Single Player')?'Dark Messiah':data.cfg.spiel.split('/').pop())+'</span>','folder row','title="'+esc(data.cfg.spiel)+'"')+
 check('Dark Messiah',!lines.some(s=>/engine|mm\.exe/.test(s)))+
 check('Advanced SDK',!lines.some(s=>/advanced_sdk|Advanced SDK/.test(s)),initial.versionen.advanced_sdk)+
 check('Co-op-Mod',!lines.some(s=>/dm_coop|Co-op/.test(s)),initial.versionen.dm_coop)+
 check('Testkopie',test.bereit)+
 (fail?text('issues','Prüfbericht und Bezugsquellen'):'<p class="muted">Die Testkopie ist startbereit.</p>')+
 '<div class="actions">'+button('reload','Erneut prüfen')+(test.bereit?button('home','Zum Start','primary'):button('prepare',test.fehler.length===1&&test.fehler[0]==='Proton-Profil fehlt'?'Profil erstellen':'Testkopie erstellen','primary'))+'</div></div>';
}
function prefs(){
 return heading('Einstellungen')+choose('role','Startrolle',roles,data.cfg.rolle)+choose('net','Verbindung',nets,data.cfg.netz)+address(data.cfg.adresse)+
 '<div class="notice" role="alert"></div><div class="actions">'+button('defaults','Zurücksetzen')+button('save','Speichern','primary')+'</div>';
}
function render(){
 dirty=false;
 document.querySelectorAll('nav button').forEach((el,i)=>{
  if(pages[i]===screen)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
 });
 main.className=screen;
 main.innerHTML='<div class="art"></div><section>'+({start:home,party,saves:shelf,network,setup,prefs}[screen])()+'</section>';
 main.scrollTop=0;
}
async function leave(){
 return !dirty||await modal('Änderungen verwerfen?','<p>Deine bisherigen Einstellungen bleiben erhalten.</p>','Verwerfen',true);
}
function go(item){
 screen=item;$('#toast').hidden=true;render();main.focus();
}
async function navigate(item){
 if(screen===item||!await leave())return;
 $('#toast').hidden=true;
 back=screen==='party'&&item==='network';
 if(item==='network')data.net=await call('check',session);
 if(['start','saves','setup'].includes(item)){screen=item;await refresh();main.focus()}else go(item);
}
function validAddress(value,required=false){
 if(!value&&!required)return true;
 const fields=value.split('.');
 if(fields.length===4&&fields.every(v=>/^(0|[1-9][0-9]{0,2})$/.test(v)&&Number(v)<256)&&
 (fields[0]==='10'||(fields[0]==='192'&&fields[1]==='168')||(fields[0]==='172'&&+fields[1]>=16&&+fields[1]<=31)))return true;
 $('.notice').textContent='Bitte eine private IPv4-Adresse eingeben, z. B. 192.168.1.20.';
 $('#address').focus();return false;
}
async function play(){
 const guest=session.rolle==='gast';
 if(guest&&data.cfg.netz==='lan'&&!validAddress(session.adresse,true))return;
 const args={...session,mode:guest?'beitreten':mode,id:stand,auto:auto&&(guest||mode!=='fortsetzen')};
 const preview=await call('preview',args);
 if(preview.fehler.length){
  const route=preview.fehler.some(s=>s.includes('Route'));
  if(await modal('Start überprüfen','<p>'+preview.fehler.map(esc).join('<br>')+'</p>',route?'Verbindung':'Einrichtung',true))
   await navigate(route?'network':'setup');
  return;
 }
 const code='<code>'+esc(preview.konsole)+'</code>';
 const intro='<p>'+roles[session.rolle]+' · '+nets[data.cfg.netz]+' · '+({neu:'Neue Kampagne',beitreten:'Beitreten',fortsetzen:'Fortsetzen'})[args.mode]+'</p>';
 const hint=args.mode==='fortsetzen'?'Vor dem Start wird eine Sicherung angelegt. Erst laden, wenn der Gast in der Lobby ist.':args.auto?'Der Startbefehl wird testweise an den Mod-Launcher übergeben.':'Diesen Befehl nach dem Start in der Spielkonsole eingeben.';
 if(!await modal('Partie starten?',intro+'<p>'+hint+'</p>'+code,'Mod-Launcher öffnen',true))return;
 $('#wait span').textContent='Start wird vorbereitet …';$('#wait').hidden=false;
 const done=await call('launch',args);
 $('#wait').hidden=true;
 if(done.gestartet&&await modal('Start angefordert','<p>Im Mod-Launcher Advanced SDK und danach Co-op aktivieren. Der Spielbeitritt ist noch ungeprüft.</p>'+code+'<p>'+hint+'</p>','Befehl kopieren',true)){
  await call('clipboard',{value:done.konsole});notice('Befehl kopiert');
 }
}
async function handle(el){
 const {act,value,id}=el.dataset;
 switch(act){
 case 'nav':return navigate(value);
 case 'home':return navigate('start');
 case 'browse':return navigate('saves');
 case 'party':return navigate('party');
 case 'toNet':return navigate('network');
 case 'reload':await refresh();notice('Prüfung abgeschlossen');break;
 case 'reset':await call('reset');return refresh(true);
 case 'new':case 'join':case 'continue':case 'resume':
  session.rolle=act==='join'?'gast':'host';
  mode=act==='new'?'neu':act==='join'?mode:'fortsetzen';
  if(act==='resume')stand=current;
  if(act==='continue')stand=data.files.find(isCampaign).id;
  go('party');break;
 case 'role':session.rolle=value;render();$('button[data-act="role"][aria-pressed="true"]').focus();break;
 case 'play':return play();
 case 'tab':tab=value;current=null;render();break;
 case 'pick':{
  const scroll=$('.list').scrollTop;current=id;render();$('.list').scrollTop=scroll;
  $('.entry[aria-pressed=true]').focus({preventScroll:true});break;
 }
 case 'backup':case 'restore':{
  const restore=act==='restore';
  if(restore&&!await modal('Sicherung zurückholen?','<p>Die Testkopie erhält eine neue Datei. Vorhandene Stände bleiben unverändert.</p>','Wiederherstellen',true))return;
  const item=await call(act,{id:current});
  current=item.id;tab=restore?'duo':'archiv';await refresh();
  notice(restore?'Neuer Spielstand angelegt':'Sicherung angelegt und geprüft');break;
 }
 case 'net':
  if(value!==data.cfg.netz){
   data.cfg=await call('network',{netz:value});data.net=await call('check',session);render();notice(nets[value]+' als Vorgabe gespeichert');
  }break;
 case 'probe':data.net=await call('check',session);render();notice('Lokale Verbindung geprüft');break;
 case 'tunnel':{
  const op=data.net.route?'trennen':'verbinden';
  if(await modal('Tunnel '+op+'?','<p>Der WireGuard-Dienst für '+roles[session.rolle]+' wird '+(op==='trennen'?'beendet. Eine aktive Partie kann die Verbindung verlieren.':'gestartet. Dafür muss ein Systemprofil eingerichtet sein.')+'</p>','Bestätigen',true)){
   const result=await call('tunnel',{...session,op});data.net=result.verbindung;render();
  }break;
 }
 case 'issues':{
  const report=(title,d)=>'<h3>'+title+'</h3><p class="muted">'+(d.fehler.map(esc).join('<br>')||'Bereit')+'</p>';
  await modal('Prüfbericht',report('Steam',data.original)+report('Testkopie',data.copy)+
   '<div class="row">'+Object.entries({mods:'Mod-Launcher',sdk:'Advanced SDK',coop:'Co-op-Mod'}).map(([id,label])=>button('source',label,'text','data-id="'+id+'"')).join('')+'</div>');
  break;
 }
 case 'folder':{
  const path=await call('folder');
  if(path){await call('path',{path});await refresh()}break;
 }
 case 'prepare':{
  const plan=await call('plan');
  if(!plan.ziele.length){await modal('Ziel bereits vorhanden','<p>Es wird nichts überschrieben. Bitte den Prüfbericht lesen.</p>');return}
  if(await modal('Einrichtung bestätigen','<p>Spiel vorher schließen. Benötigt werden etwa '+(plan.bytes_ca/1e9).toFixed(2)+' GB. Frei sind '+(plan.frei/1e9).toFixed(1)+' GB.</p><p>'+plan.ziele.map(esc).join('<br>')+'</p>','Jetzt erstellen',true)){
   $('#wait').hidden=false;await call('prepare');await refresh();if(data.copy.bereit)go('start');
  }break;
 }
 case 'defaults':
  $('#role').value=data.defaults.rolle;$('#net').value=data.defaults.netz;$('#address').value='';dirty=true;
  $('.notice').textContent='Zum Übernehmen auf Speichern klicken.';break;
 case 'save':{
  const adresse=$('#address').value.trim();if(!validAddress(adresse))return;
  data.cfg=await call('prefs',{rolle:$('#role').value,netz:$('#net').value,adresse});
  session={rolle:data.cfg.rolle,adresse};render();notice('Einstellungen gespeichert');break;
 }
 case 'quit':if(await leave())call('quit');break;
 }
}
window.requestClose=()=>{if(dialog.open)dialog.close();else if(!busy)run(()=>handle({dataset:{act:'quit'}}))};
$('nav').innerHTML=names.map((label,i)=>button('nav',icon(i)+label,'nav','data-value="'+pages[i]+'"')).join('');
document.addEventListener('click',event=>{
 const el=event.target.closest('button[data-act]');if(!el)return;
 const act=el.dataset.act;
 if(act==='cancel'||act==='accept'){dialog.close(act==='accept'?'yes':'no');return}
 if(act==='source'){call('source',{id:el.dataset.id});return}
 if(act==='minimize'||act==='maximize'){call(act);return}
 run(()=>handle(el),act==='prepare'?'Testkopie wird vorbereitet …':'Einen Moment …');
});
main.addEventListener('input',event=>{
 if(screen==='prefs')dirty=true;
 if(screen==='party'&&event.target.id==='address')session.adresse=event.target.value.trim();
});
main.addEventListener('change',event=>{
 const el=event.target;if(screen!=='party')return;
 if(el.id==='mode'){mode=el.value;render();$('#mode').focus()}
 if(el.id==='stand')stand=el.value;
 if(el.id==='auto')auto=el.checked;
});
document.addEventListener('keydown',event=>{
 if(dialog.open||busy)return;
 if(event.key==='Enter'&&event.target.id==='address')$('button[data-act="'+(screen==='prefs'?'save':'play')+'"]').click();
 if(event.key==='Escape'&&screen!=='start')run(()=>navigate('start'));
 if(event.key==='F5'){event.preventDefault();if(!dirty)run(()=>refresh())}
});
const ready=run(()=>refresh(true),'Installation wird geprüft …');
window.selfTest=async()=>{
 await ready;
 const results=[];
 try{
  if(!data)throw Error(main.innerText);
  for(const name of pages){
   go(name);await new Promise(r=>setTimeout(r,140));
   const sec=$('section');
   results.push([name,sec.scrollWidth-sec.clientWidth,main.scrollHeight-main.clientHeight]);
  }
  await call('smoke',{passed:results.every(x=>x[1]===0),results,files:data.files.length,previews:data.files.filter(s=>s.preview).length});
 }catch(e){await call('smoke',{passed:false,error:String(e)})}
};
