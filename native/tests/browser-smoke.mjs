import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {createServer} from 'node:http';
import {readFile,stat,mkdir,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve,extname,sep} from 'node:path';
const original=process.env.RATLLA_TEST_SERVER?createRequire(import.meta.url)(resolve(process.env.RATLLA_TEST_SERVER)):null;
const root=resolve('dist'),prefix='/ratlla/native/';
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.wav':'audio/wav'};
const server=createServer(async(req,res)=>{
 if(original&&req.url.startsWith('/ratlla/')&&!req.url.startsWith(prefix)){original.handle(req,res,new URL(req.url,'http://localhost').pathname);return}
 try{const path=decodeURIComponent(new URL(req.url,'http://localhost').pathname);if(!path.startsWith(prefix)){res.writeHead(404).end();return}
 let file=resolve(root,path.slice(prefix.length)||'index.html');if(!file.startsWith(root+sep)){res.writeHead(403).end();return}
 if((await stat(file)).isDirectory())file=resolve(file,'index.html');
 res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream'});res.end(await readFile(file))
 }catch{res.writeHead(404).end()}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url='http://127.0.0.1:'+server.address().port+prefix;
const reportDir=resolve('browser-report');await mkdir(reportDir,{recursive:true});const metrics={};
let browser;const failures=[];
try{
 browser=await chromium.launch({headless:true,executablePath:process.env.RATLLA_TEST_CHROMIUM||undefined});
 const page=await browser.newPage({viewport:{width:1366,height:900}});
 page.on('pageerror',e=>failures.push(e.message));page.on('response',r=>{if(r.url().startsWith(url)&&r.status()>=400)failures.push(r.status()+' '+r.url())});
 const nav=name=>page.locator('nav').getByRole('button',{name,exact:true}).click();
 const button=name=>page.locator('main').getByRole('button',{name,exact:true});
 const started=performance.now();await page.goto(url);await page.locator('.game-card').first().waitFor();metrics.libraryReadyMs=Math.round(performance.now()-started);
 assert.equal(await page.locator('.game-card').count(),13);
 assert.equal(await page.locator('.game-card[href*="CORONA-CEGA"],.game-card[href*="illa-prohibida"],.game-card[href*="selva-prohibida"]').count(),0);
 assert.equal(await page.locator('.game-card[href$="/ratlla/classic/"]').count(),1);
 assert.equal(await page.locator('.board-library .game-card').count(),7);
 assert.deepEqual(await page.locator('.library-grid').evaluateAll(grids=>grids.map(g=>getComputedStyle(g).gridTemplateColumns.split(' ').length)),[4,4,4,4]);
 assert.ok(await page.locator('.game-card').evaluateAll(cards=>cards.every(c=>getComputedStyle(c).borderTopWidth==='1px'&&getComputedStyle(c).borderTopColor==='rgb(0, 0, 0)')));
 for(const image of await page.locator('.game-cover').all()){await image.scrollIntoViewIfNeeded();await image.evaluate(im=>im.decode())}
 await page.evaluate(()=>scrollTo(0,0));
 await page.locator('.brand img').evaluate(img=>img.decode());
 await page.locator('.game-cover').first().evaluate(img=>img.decode());await page.screenshot({path:resolve(reportDir,'library-desktop.png'),fullPage:true});
 metrics.initialNavigation=await page.evaluate(()=>{const n=performance.getEntriesByType('navigation')[0];return {domContentLoadedMs:Math.round(n.domContentLoadedEventEnd),loadMs:Math.round(n.loadEventEnd),transferBytes:performance.getEntriesByType('resource').reduce((s,r)=>s+r.transferSize,0)}});
 for(const [i,n] of [24,42,64,81,81,100].entries()){
  await nav('Biblioteca');await page.locator('.game-card').nth(i).click();
  if(i<5)await button('Dos jugadors').click();
  await button('Començar partida').click();
  if(i===5)await button('Començar').click();
  await page.locator('.board').waitFor();
  assert.equal(await page.locator('.board .cell').count(),n,'board '+i);
  if(i===0)await page.locator('.board .cell').nth(0).click();
  if(i===1){await page.locator('.board .cell').nth(3).click();assert.equal(await page.locator('.board .cell.occupied').count(),1);assert.equal(await page.locator('.board .cell.last').count(),1);await button('Desar partida').click();await page.locator('main').getByRole('button',{name:'Desar partida actual',exact:true}).first().click();await page.locator('main').getByRole('button',{name:'Continuar',exact:true}).first().click();assert.equal(await page.locator('.board .cell.occupied').count(),1)}
  if(i===2){await page.locator('.board .cell').nth(52).click();await page.locator('.board .cell').nth(36).click();assert.equal(await page.locator('.board .cell.last').count(),1)}
  if(i===3){await page.locator('.board .cell').nth(40).click();assert.equal(await page.locator('.board .cell.occupied').count(),1)}
  await page.screenshot({path:resolve(reportDir,'board-'+i+'.png'),fullPage:true});console.log('Board '+i+' OK');
 }
 await nav('Biblioteca');await button('Quoridor').click();assert.equal(await page.locator('.q-cell').count(),81);await button('Dos jugadors').click();await page.locator('.q-cell').nth(67).click();assert.ok((await page.locator('.q-cell').nth(67).getAttribute('class')).includes('white'));await button('Mur horitzontal').click();await page.locator('.q-wall-target').first().click();assert.equal(await page.locator('.q-wall').count(),1);
 // Test the same Quoridor entry point used by the installed launchers.
 for(const viewport of [{width:1366,height:900},{width:390,height:844}]){
  await page.setViewportSize(viewport);await nav('Biblioteca');await button('Quoridor').click();
  await button('Difícil').click();
  await page.locator('.q-cell').nth(67).click();
  await page.getByText(/^Torn: Blanques/).waitFor();
  assert.ok(await page.locator('.q-cell.white').getAttribute('aria-label').then(label=>label.includes('8, 5')));
  assert.ok((await page.locator('.q-wall').count())>0||!(await page.locator('.q-cell.black').getAttribute('aria-label')).includes('1, 5'),'the bot moved or placed a wall');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'Quoridor horizontal overflow');
  await button('Nova partida').click();
  assert.ok((await page.locator('.q-cell.black').getAttribute('aria-label')).includes('1, 5'));
 }
 await page.setViewportSize({width:1366,height:900});console.log('Quoridor hard worker, restart and mobile board OK');
 // Controlled rival routes exercise the actual reward and result UI.
 const endPage=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
 endPage.on('pageerror',e=>failures.push(e.message));
 let routeMode='wait';
 await endPage.route(/quoridor\.worker-[\w-]+\.js(?:\?.*)?$/,async route=>{
  const code=routeMode==='wait'
   ?'self.onmessage=e=>self.postMessage({action:{cell:e.data.state.pawns[1]===4?3:4}})'
   :'self.onmessage=e=>{const p=e.data.state.pawns[1];self.postMessage({action:{cell:p===67?77:p+9}})}';
  await route.fulfill({contentType:'text/javascript',body:code});
 });
 const endButton=name=>endPage.locator('main').getByRole('button',{name,exact:true});
 const endCell=index=>endPage.locator('.q-cell').nth(index);
 const waitWhite=()=>endPage.getByText(/^Torn: Blanques/).waitFor();
 const readProfile=()=>endPage.evaluate(()=>JSON.parse(localStorage.getItem('ratlla_native_v1')));
 await endPage.goto(url);
 await endButton('Quoridor').click();await endButton('Difícil').click();
 for(const index of [75,66,57,48,39,30,21,12,3]){
  await endCell(index).click();
  if(index!==3)await waitWhite();
 }
 const finish=endPage.locator('.q-result');
 await endPage.getByRole('heading',{name:'Victòria!',exact:true}).waitFor();
 assert.ok(!(await endPage.locator('.quoridor-board').isVisible()),'result hides the finished board until requested');
 assert.equal(await finish.evaluate(e=>document.activeElement?.id),'q-result-title');
 assert.match(await finish.innerText(),/Punts guanyats\s+\+100/);
 assert.match(await finish.innerText(),/Torns\s+17/);
 assert.ok(await endPage.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'Quoridor victory mobile horizontal overflow');
 const won=(await readProfile()).results['quoridor:hard'];
 assert.deepEqual(won,[1,0,0]);
 await endButton('Veure el tauler').click();assert.ok(await endPage.locator('.quoridor-board').isVisible());
 await endButton('Veure el resultat').click();
 assert.deepEqual((await readProfile()).results['quoridor:hard'],won);
 await endButton('Juga una altra partida').click();assert.ok(await endPage.locator('.quoridor-board').isVisible());
 await endPage.setViewportSize({width:1366,height:900});
 routeMode='race';
 for(const [i,index] of [75,76,75,76,75,76,75,76].entries()){
  await endCell(index).click();
  if(i<7)await waitWhite();
 }
 await endPage.getByRole('heading',{name:'Has perdut',exact:true}).waitFor();
 assert.deepEqual((await readProfile()).results['quoridor:hard'],[1,1,0]);
 await endButton('Juga una altra partida').click();await endButton('Dos jugadors').click();
 for(const index of [75,3,66,4,57,3,48,4,39,3,30,4,21,3,12,4,3]){
  await endCell(index).click();
 }
 await endPage.getByRole('heading',{name:'Guanyen les blanques!',exact:true}).waitFor();
 assert.ok(!(await finish.innerText()).includes('Punts guanyats'));
 assert.deepEqual((await readProfile()).results['quoridor:hard'],[1,1,0]);
 await endPage.close();console.log('Quoridor victory, defeat, local result, reward once and rematch OK');

 await nav('Biblioteca');await button('Buscamines · Rescat').click();
 const first=page.locator('.mine-cell').first();await first.evaluate(e=>{e.dataset.smoke='original'});await first.click();assert.equal(await first.getAttribute('data-smoke'),'original');assert.ok(await page.locator('.mine-cell.opened').count()>0);
 await nav('Biblioteca');await button('Dino Run · Expedició').click();await page.locator('canvas').waitFor();await button('Salta').click();metrics.dino=await page.evaluate(()=>new Promise(resolve=>{let start=0,last=0,frames=0;const dt=[];function frame(now){if(!start){start=now;last=now} else{dt.push(now-last);last=now;frames++}if(now-start>=900){const sorted=dt.slice().sort((a,b)=>a-b);resolve({sampleMs:Math.round(now-start),rafFps:Math.round(frames*1000/(now-start)*10)/10,p95FrameMs:Math.round(sorted[Math.floor((sorted.length-1)*.95)]*10)/10})}else requestAnimationFrame(frame)}requestAnimationFrame(frame)}));await button('Pausa').click();assert.ok(await button('Reprendre').isVisible());await page.screenshot({path:resolve(reportDir,'dino.png'),fullPage:true});console.log('Arcade OK');
 await nav('Cartes');assert.equal(await page.locator('.card-library .game-card').count(),3);
 await button('Pòquer').click();await button('Repartir cartes').click();
 const poker=page.locator('button.cc-card');await poker.nth(0).click();await poker.nth(1).click();await poker.nth(2).click();
 assert.ok(await poker.nth(3).isDisabled());await button('Canviar 3 cartes').click();
 assert.equal(await page.locator('.cc-down').count(),0);assert.ok(await button('Repartir una altra mà').isVisible());
 const stat=await page.locator('.cc-record').textContent();
 await button('← Tornar a Cartes').click();await button('Blackjack').click();
 await button('Repartir cartes').click();if(await button('Plantar-se').isVisible())await button('Plantar-se').click();
 assert.equal(await page.locator('.cc-down').count(),0);assert.ok(await button('Repartir una altra mà').isVisible());
 await button('← Tornar a Cartes').click();await button('Siset').click();await page.getByLabel('Participants').selectOption('2');
 await button('Començar partida').click();assert.equal(await page.locator('.cc-slot').count(),48);
 for(let turn=0;turn<60&&!(await button('Nova partida').isVisible());turn++){
  const firstLegal=page.locator('.cc-siset-hand button:not(:disabled)').first();
  if(await firstLegal.count())await firstLegal.click();else await button('Passar torn').click();
 }
 assert.ok(await button('Nova partida').isVisible(),'Siset reaches an actual result');
 const stored=await page.evaluate(()=>JSON.parse(localStorage.getItem('ratlla.cards.v1')));
 for(const id of ['poker','blackjack','siset']) assert.equal(Object.values(stored[id]).reduce((a,b)=>a+b,0),1);
 await page.reload();await nav('Cartes');await button('Pòquer').click();assert.equal(await page.locator('.cc-record').textContent(),stat);
 await page.setViewportSize({width:320,height:680});await nav('Cartes');await button('Siset').click();await button('Començar partida').click();
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile card table horizontal overflow');
 await page.screenshot({path:resolve(reportDir,'cards-mobile.png'),fullPage:true});
 await page.setViewportSize({width:1366,height:900});console.log('Pòquer, Blackjack, Siset and local statistics OK');
 await nav('Acadèmia');await button('4 en ratlla').click();await button('Atac').click();await page.locator('.board.c4').waitFor({timeout:15000});assert.ok(await button('Resoldre').isVisible());await button('Resoldre').click();
 // The review uses a finished game and an unrelated in-progress save in
 // their own browser context, never the main smoke test profile.
 const reviewPage=await browser.newPage({viewport:{width:1366,height:900}});
 reviewPage.on('pageerror',e=>failures.push(e.message));
 await reviewPage.goto(url);
 const originalProfile=await reviewPage.evaluate(()=>{
  const key='ratlla_native_v1';
  const initial={kind:'c4',side:0,winner:null,draw:false,count:0,history:{},b:Array(42).fill(0)};
  const match={id:'review-fixture',kind:'c4',mode:'bot',difficulty:'medium',date:'2026-12-30T12:00:00Z',initial,moves:[6,0,6,1,5,2,5,3],humanSide:0,finished:true};
  const profile=JSON.stringify({records:[match],points:487,saved:{...match,id:'unfinished-review-fixture',finished:false,moves:[0,6]}});
  localStorage.setItem(key,profile);return profile;
 });
 await reviewPage.reload();
 const reviewNav=name=>reviewPage.locator('nav').getByRole('button',{name,exact:true}).click();
 const reviewButton=name=>reviewPage.locator('main').getByRole('button',{name,exact:true});
 await reviewNav('Historial');await reviewButton('Practica un moment decisiu').click();
 await reviewPage.getByRole('heading',{name:'Moment decisiu',exact:true}).waitFor();
 const boardCell=i=>reviewPage.locator('.board.c4 .cell').nth(i);
 assert.equal(await reviewPage.locator('.board .occupied').count(),6);
 await boardCell(3).click();
 assert.match(await reviewPage.getByRole('status').textContent(),/ja no té cap jugada/);
 await reviewButton('Jugada original').click();
 assert.match(await reviewPage.getByRole('status').textContent(),/columna 4/);
 await reviewButton('Mostra la resposta del rival').click();
 assert.equal(await reviewPage.locator('.board .occupied').count(),8);
 await reviewButton('La teva prova').click();
 assert.equal(await reviewPage.locator('.board .occupied').count(),7);
 await reviewPage.screenshot({path:resolve(reportDir,'moment-decisiu-escriptori.png'),fullPage:true});
 await reviewButton('Torna-ho a provar').click();
 assert.equal(await reviewPage.locator('.board .occupied').count(),6);
 await boardCell(5).click();
 await reviewButton('Alternativa').click();
 assert.match(await reviewPage.getByRole('status').textContent(),/ja no té cap jugada/);
 await reviewButton('Torna a l’historial').click();
 assert.ok(await reviewButton('Veure repetició').isVisible());
 await reviewPage.setViewportSize({width:390,height:844});await reviewNav('Acadèmia');
 await reviewButton('Practica un moment decisiu').click();
 await reviewPage.getByRole('heading',{name:'Moment decisiu',exact:true}).waitFor();
 await boardCell(3).click();
 assert.ok(await reviewPage.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'turning point mobile horizontal overflow');
 await reviewPage.screenshot({path:resolve(reportDir,'moment-decisiu-mobil.png'),fullPage:true});
 assert.equal(await reviewPage.evaluate(()=>localStorage.getItem('ratlla_native_v1')),originalProfile);
 assert.equal(await reviewPage.evaluate(()=>localStorage.getItem('ratlla_native_coach_v1')),null);
 await reviewPage.close();console.log('Turning point: history, academy, comparison, retry, mobile and untouched saves OK');
 await nav('Editor');await button('Exportar codi').click();assert.match(await page.getByLabel('Codi de posició').inputValue(),/^RN1-/);
 await nav('Botiga');await button('Col·leccions').click();assert.ok(await page.getByRole('heading',{name:'Imperial',exact:true}).isVisible());
 await nav('Assoliments');await nav('Estadístiques');await nav('Configuració');await nav('Desaments');assert.ok(await page.locator('main').getByRole('button',{name:'Continuar',exact:true}).first().isVisible());
 await page.reload();await nav('Desaments');assert.ok(await page.locator('main').getByRole('button',{name:'Continuar',exact:true}).first().isVisible());
 await page.setViewportSize({width:390,height:844});await nav('Biblioteca');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile horizontal overflow');
 await page.locator('.game-card').nth(1).click();await button('Dos jugadors').click();await button('Començar partida').click();assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile board horizontal overflow');
 await page.screenshot({path:resolve(reportDir,'board-mobile.png'),fullPage:true});
 await writeFile(resolve(reportDir,'metrics.json'),JSON.stringify(metrics,null,2));console.log('Browser metrics (local CI, rAF cadence, not physical-device FPS): '+JSON.stringify(metrics));
 console.log('Academy, editor, shop, saves and mobile layout OK');
 if(original){
  const clients=[];
  async function client(){const context=await browser.newContext();clients.push(context);
   await context.route('https://corona-cega.onrender.com/ratlla/**',async route=>{
    const action=new URL(route.request().url()).pathname;
    const response=await route.fetch({url:'http://127.0.0.1:'+server.address().port+action});
    await route.fulfill({response});
   });const p=await context.newPage();p.on('pageerror',e=>failures.push(e.message));await p.goto(url);await p.locator('nav').getByRole('button',{name:'Multijugador',exact:true}).click();await p.getByText('Servidor connectat',{exact:true}).waitFor();return p
  }
  const action=(p,name)=>p.locator('main').getByRole('button',{name,exact:true});
  async function occupied(p,n){await p.waitForFunction(count=>document.querySelectorAll('.board .cell.occupied').length===count,n)}
  try{
   const a=await client(),b=await client();
   await a.getByLabel('Àlies de jugador').fill('Prova A');await action(a,'Crear sala').click();
   await a.getByRole('heading',{name:/Sala [A-F0-9]{6}/}).waitFor();
   const heading=await a.getByRole('heading',{name:/Sala [A-F0-9]{6}/}).textContent(),code=heading.match(/[A-F0-9]{6}$/)[0];
   await b.getByLabel('Àlies de jugador').fill('Prova B');await b.getByLabel('Codi de sala').fill(code);await action(b,'Entrar amb codi').click();
   await action(a,'Estic preparat').click();await action(b,'Estic preparat').click();await action(a,'Començar').click();
   await a.locator('.board.c4').waitFor();await b.locator('.board.c4').waitFor();
   await a.locator('.board .cell').nth(3).click();await occupied(b,1);
   await b.locator('.board .cell').nth(2).click();await occupied(a,2);
   await b.reload();await b.locator('nav').getByRole('button',{name:'Multijugador',exact:true}).click();await occupied(b,2);
   await action(a,'Permetre espectadors').click();await action(b,'Permetre espectadors').click();
   const spec=a.getByText(/Codi espectador: [A-F0-9]{12}/);await spec.waitFor();const spectatorCode=(await spec.textContent()).match(/[A-F0-9]{12}$/)[0];
   const c=await client();await c.getByLabel('Codi espectador').fill(spectatorCode);await action(c,'Veure partida').click();await occupied(c,2);assert.equal(await c.locator('.board .cell:not(:disabled)').count(),0);
   await a.locator('.board .cell').nth(3).click();await occupied(c,3);
   await action(a,'Retirar consentiment espectador').click();await c.getByRole('heading',{name:'Sales privades',exact:true}).waitFor({timeout:15000});
   console.log('Original isolated server: room, turns, reconnect, spectator consent OK');
  }finally{for(const context of clients)await context.close()}
 }
 assert.deepEqual(failures,[]);
 await page.close();
}finally{await browser?.close();await new Promise(r=>server.close(r))}
