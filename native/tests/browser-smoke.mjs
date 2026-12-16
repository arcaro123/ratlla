import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {createServer} from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
const root=resolve('dist'),prefix='/ratlla/native/';
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.wav':'audio/wav'};
const server=createServer(async(req,res)=>{
 try{const path=decodeURIComponent(new URL(req.url,'http://localhost').pathname);if(!path.startsWith(prefix)){res.writeHead(404).end();return}
 let file=resolve(root,path.slice(prefix.length)||'index.html');if(!file.startsWith(root+sep)){res.writeHead(403).end();return}
 if((await stat(file)).isDirectory())file=resolve(file,'index.html');
 res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream'});res.end(await readFile(file))
 }catch{res.writeHead(404).end()}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url='http://127.0.0.1:'+server.address().port+prefix;
let browser;const failures=[];
try{
 browser=await chromium.launch({headless:true});
 const page=await browser.newPage({viewport:{width:1366,height:900}});
 page.on('pageerror',e=>failures.push(e.message));page.on('response',r=>{if(r.url().startsWith(url)&&r.status()>=400)failures.push(r.status()+' '+r.url())});
 const nav=name=>page.locator('nav').getByRole('button',{name,exact:true}).click();
 const button=name=>page.locator('main').getByRole('button',{name,exact:true});
 await page.goto(url);await page.locator('.game-card').first().waitFor();
 assert.equal(await page.locator('.game-card').count(),6);
 await page.locator('.brand img').evaluate(img=>img.decode());
 await page.locator('.game-cover').first().evaluate(img=>img.decode());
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
  console.log('Board '+i+' OK');
 }
 await nav('Biblioteca');await button('Buscamines · Rescat').click();
 const first=page.locator('.mine-cell').first();await first.evaluate(e=>{e.dataset.smoke='original'});await first.click();assert.equal(await first.getAttribute('data-smoke'),'original');assert.ok(await page.locator('.mine-cell.opened').count()>0);
 await nav('Biblioteca');await button('Dino Run · Expedició').click();await page.locator('canvas').waitFor();await button('Salta').click();await page.waitForTimeout(300);await button('Pausa').click();assert.ok(await button('Reprendre').isVisible());console.log('Arcade OK');
 await nav('Acadèmia');await button('4 en ratlla').click();await button('Atac').click();await page.locator('.board.c4').waitFor({timeout:15000});assert.ok(await button('Resoldre').isVisible());await button('Resoldre').click();
 await nav('Editor');await button('Exportar codi').click();assert.match(await page.getByLabel('Codi de posició').inputValue(),/^RN1-/);
 await nav('Botiga');await button('Col·leccions').click();assert.ok(await page.getByRole('heading',{name:'Imperial',exact:true}).isVisible());
 await nav('Assoliments');await nav('Estadístiques');await nav('Configuració');await nav('Desaments');assert.ok(await page.locator('main').getByRole('button',{name:'Continuar',exact:true}).first().isVisible());
 await page.reload();await nav('Desaments');assert.ok(await page.locator('main').getByRole('button',{name:'Continuar',exact:true}).first().isVisible());
 await page.setViewportSize({width:390,height:844});await nav('Biblioteca');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile horizontal overflow');
 await page.locator('.game-card').nth(1).click();await button('Dos jugadors').click();await button('Començar partida').click();assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile board horizontal overflow');
 console.log('Academy, editor, shop, saves and mobile layout OK');
 assert.deepEqual(failures,[]);
 await page.close();
}finally{await browser?.close();await new Promise(r=>server.close(r))}
