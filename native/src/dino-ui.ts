import {DinoRun,DINO_MODES,SKINS,GROUND,X,W,BIOMES,canDuckUnder,type DinoMode} from './dino.js';
import {el,button,asset} from './dom.js';
const images=new Map<string,HTMLImageElement>();
let invalidate:()=>void=()=>{};
function image(path:string){let im=images.get(path);if(!im){im=new Image();im.decoding='async';im.onload=()=>invalidate();im.src=asset(path);images.set(path,im)}return im.complete&&im.naturalWidth?im:null}
function preloadSkin(s:number){for(const pose of ['idle','jump','fall','run'])for(let i=0;i<(pose==='run'?12:1);i++)image('gameplay/v2_runner_'+s+'_'+pose+'_'+i+'.png')}
let game=new DinoRun(),skin=0,best=0,credited=false,cleanup:(()=>void)|null=null;
try{best=Math.max(0,Number(localStorage.getItem('ratlla_native_dino_best'))||0)}catch{}
export function stopDino(){cleanup?.();cleanup=null;if(game.started&&!game.finished&&!game.paused)game.pause()}
const palettes=[['#eec78a','#f7e5bc','#ab7950','#6b7548'],['#c98574','#ffca95','#9d5b53','#785041'],['#243454','#788dab','#455575','#414153'],['#69ac8f','#dce9bc','#517e63','#38523d'],['#8bb7d8','#f2f9f8','#81a5be','#4c7487'],['#604259','#ef9a69','#744c57','#453039'],['#e2af6f','#f3d9a1','#b48955','#80654d'],['#91b49b','#d8e6bf','#6f9171','#526744']];
export function renderDino(parent:HTMLElement,back:()=>void,onFinish:(points:number,run:DinoRun)=>void){
 stopDino();preloadSkin(skin);image('gameplay/dino_'+game.biome+'.jpg');image('gameplay/dino_ground.jpg');image('gameplay/rock.png');image('gameplay/log.png');const panel=el('section','panel'),modes=el('div','row'),skins=el('div','row'),hud=el('p','muted'),message=el('p','notice'),canvas=el('canvas','dino-canvas'),controls=el('div','row');
 canvas.width=W;canvas.height=600;canvas.setAttribute('aria-label','Dino Run, cursa de plataformes');canvas.tabIndex=0;
 const ctx=canvas.getContext('2d');if(!ctx){panel.append(el('p','notice','Canvas no disponible.'));parent.append(panel);return}
 const c=ctx;let animation=0,last=0,lastHUD=0,dirty=true,alive=true;
 function schedule(){if(alive&&!animation&&!document.hidden)animation=requestAnimationFrame(frame)}
 function redraw(){dirty=true;schedule()}
 invalidate=redraw;
 function reset(mode:DinoMode){game=new DinoRun(mode);credited=false;refreshModes();refreshSkins();redraw();updateHUD()}
 function refreshModes(){modes.replaceChildren();for(const k of Object.keys(DINO_MODES) as DinoMode[])modes.append(button(DINO_MODES[k][0],()=>reset(k),game.mode===k?'active':''))}
 function refreshSkins(){skins.replaceChildren();for(let i=0;i<SKINS.length;i++)skins.append(button(SKINS[i][0]+(best<SKINS[i][1]?' · '+SKINS[i][1]:''),()=>{skin=i;preloadSkin(skin);refreshSkins();redraw()},skin===i?'active':'',best<SKINS[i][1]))}
 function rect(x:number,y:number,w:number,h:number,color:string){c.fillStyle=color;c.fillRect(x,y,w,h)}
 function draw(){
  const [sky,horizon,ridge,ground]=palettes[BIOMES.indexOf(game.biome)];const landscape=image('gameplay/dino_'+game.biome+'.jpg');if(landscape){const x=game.distance*.09%2000;c.drawImage(landscape,-x,0,2000,GROUND);c.drawImage(landscape,2000-x,0,2000,GROUND)}else{const gradient=c.createLinearGradient(0,0,0,GROUND);gradient.addColorStop(0,sky);gradient.addColorStop(1,horizon);c.fillStyle=gradient;c.fillRect(0,0,W,600);for(let layer=0;layer<2;layer++){c.fillStyle=layer?ground:ridge;c.beginPath();c.moveTo(0,GROUND);for(let x=0;x<=W;x+=10)c.lineTo(x,390+layer*70+Math.sin((x+game.distance*(layer?.27:.1))/65)*30+Math.sin((x+game.distance*.1)/29)*12);c.lineTo(W,GROUND);c.closePath();c.fill()}}
  rect(0,GROUND,W,50,ground);rect(0,GROUND,W,4,'#e1c98b');for(let x=-game.distance%45;x<W;x+=45)rect(x,GROUND+18,18,3,'#0002');
  const groundImage=image('gameplay/dino_ground.jpg');if(groundImage){const x=game.distance%1400;c.drawImage(groundImage,-x,GROUND,1400,50);c.drawImage(groundImage,1400-x,GROUND,1400,50)}
  for(const cave of game.caves){rect(cave.x,0,cave.w,178,'#35352f');rect(cave.x,165,cave.w,13,'#6e5946')}
  for(const p of game.platforms){rect(p.x,p.y,p.w,13,'#6c634a');rect(p.x,p.y,p.w,4,'#d5bb78');if(!p.springUsed){rect(p.x-160,GROUND-7,110,7,'#b44d42');rect(p.x-160,GROUND-10,110,3,'#e6b07d')}}
  for(const h of game.hazards){if(h.warn>0){c.fillStyle='#9f3c35';c.font='bold 22px system-ui';c.fillText('!',15,GROUND-50);continue}
   const art=['rock','log'].includes(h.kind)?image('gameplay/'+h.kind+'.png'):null;if(art){c.drawImage(art,h.x,h.y,h.w,h.h);continue}
   const green=h.kind.includes('cactus')||h.kind==='tumble';rect(h.x,h.y,h.w,h.h,green?'#507a49':h.kind==='crystal'?'#6f99b3':'#62554c');
   rect(h.x+3,h.y+3,Math.max(1,h.w-6),Math.max(2,h.h*.2),green?'#8aab61':'#b9a489');
   if(canDuckUnder(h.kind)||h.kind==='highbird'){c.fillStyle='#ddd0ac';c.beginPath();c.moveTo(h.x+10,h.y+10);c.lineTo(h.x-7,h.y-9);c.lineTo(h.x+27,h.y+8);c.fill()}
   if(canDuckUnder(h.kind)&&h.x+h.w>X){const mx=h.x+h.w/2,my=h.y-22,close=h.x-(X+54)<=game.speed*42;const dark='#192e32',gold='#ffecac';c.fillStyle=close?gold:dark;c.beginPath();c.arc(mx,my,14,0,Math.PI*2);c.fill();c.strokeStyle=gold;c.lineWidth=2;c.stroke();c.fillStyle=close?dark:gold;c.font='bold 20px system-ui';c.textAlign='center';c.fillText('↓',mx,my+7);c.textAlign='left'}
  }
  for(const p of game.pickups){c.fillStyle=p.kind==='coin'?'#e7bd53':p.kind==='shield'?'#63c5d2':p.kind==='magnet'?'#ce6962':'#9e7ad7';c.beginPath();c.arc(p.x,p.y,10,0,Math.PI*2);c.fill();c.strokeStyle='#fff4c4';c.lineWidth=2;c.stroke();if(p.kind!=='coin'){c.fillStyle='#173238';c.font='bold 10px sans-serif';c.textAlign='center';c.fillText(p.kind==='double'?'x2':p.kind==='shield'?'S':'M',p.x,p.y+4);c.textAlign='left'}}
  const pr=game.rect(),color=SKINS[skin][2],h=pr.h; c.save();if(game.invuln&&Math.floor(game.frames/5)%2)c.globalAlpha=.35;
  const pose=game.airborne?(game.vy<0?'jump':'fall'):game.started&&!game.paused&&!game.finished?'run':'idle';const sprite=image('gameplay/v2_runner_'+skin+'_'+pose+'_'+(pose==='run'?Math.floor(game.frames/4)%12:0)+'.png');
  if(sprite){const width=pr.w*1.65,height=h*1.14;c.drawImage(sprite,X+(pr.w-width)/2,game.y-height,width,height)}else{
  rect(X+8,pr.y+h*.35,36,h*.5,color);rect(X+32,pr.y,24,h*.5,color);rect(X+48,pr.y+h*.28,12,8,color);rect(X+46,pr.y+7,4,4,'#fff1c8');
  c.fillStyle=color;c.beginPath();c.moveTo(X+12,pr.y+h*.45);c.lineTo(X-14,pr.y+h*.12);c.lineTo(X+5,pr.y+h*.75);c.fill();
  const stride=game.airborne?0:Math.sin(game.frames*.35)*7;rect(X+16,pr.y+h*.78,8,h*.22+stride,color);rect(X+32,pr.y+h*.78,8,h*.22-stride,color)}c.restore();
  if(game.shield){c.strokeStyle='#7edce9';c.lineWidth=3;c.beginPath();c.ellipse(X+26,pr.y+h/2,36,h/2+9,0,0,Math.PI*2);c.stroke()}
  if(game.paused||game.finished||!game.started){rect(0,0,W,600,'#10252b66');c.fillStyle='#fff2d6';c.textAlign='center';c.font='bold 30px Georgia';c.fillText(game.finished?(game.complete?'Objectiu completat':'Cursa finalitzada'):game.paused?'Pausa':'DINO RUN',W/2,250);c.font='18px system-ui';c.fillText(game.finished?'Puntuació: '+game.score:game.paused?'Prem reprendre':'Prem Espai o Salta',W/2,285);c.textAlign='left'}
 }
 function updateHUD(){hud.textContent=game.biome+' · '+game.seconds.toFixed(1)+' s · '+game.score+' punts · '+game.coins+' monedes · Rècord: '+best;message.textContent=game.notice+' · Missions '+game.tasks.length+'/3'+(game.shield?' · Escut':'')+(game.magnet?' · Imant':'')+(game.double?' · x2':'');pause.textContent=game.paused?'Reprendre':'Pausa';if(game.finished&&!credited){credited=true;best=Math.max(best,game.score);try{localStorage.setItem('ratlla_native_dino_best',String(best))}catch{}onFinish(game.reward,game);refreshSkins()}}
 function frame(now:number){
 animation=0;if(!alive||document.hidden){last=0;return}
 const running=game.started&&!game.paused&&!game.finished,dt=last?(now-last)/1000:0;last=running?now:0;
 if(running)game.update(dt);
 if(running||dirty){dirty=false;draw()}
 if(now-lastHUD>=100||game.finished&&!credited||!running){lastHUD=now;updateHUD()}
 if(game.started&&!game.paused&&!game.finished)schedule();else last=0;
 }
 const jump=button('Salta',()=>{game.jump();redraw();canvas.focus()},'primary'),duck=button('Ajup-te',()=>{game.crouch(true);redraw()}),pause=button('Pausa',()=>{game.pause();last=0;redraw();updateHUD()}),restart=button('Reiniciar',()=>reset(game.mode));
 controls.append(jump,duck,pause,restart,button('Biblioteca',back));
 const controlsGuide=el('p','muted','Salta els obstacles de terra. Quan un ocell baix o un dron amb ↓ s’acosti, ajup-te just abans que arribi i mantén ↓ fins que passi. Al mòbil, toca «Ajup-te» quan el cercle de la fletxa es torni groc. Si estàs a l’aire, ajupir-te et fa baixar de pressa.');
 function keydown(e:KeyboardEvent){if(e.ctrlKey||e.altKey||e.metaKey||!['Space','ArrowUp','ArrowDown','KeyP'].includes(e.code))return;if(e.target instanceof HTMLButtonElement&&e.code==='Space')return;e.preventDefault();if(e.repeat)return;if(e.code==='Space'||e.code==='ArrowUp')game.jump();else if(e.code==='ArrowDown')game.crouch();else game.pause();last=0;redraw()}
 function keyup(e:KeyboardEvent){if(e.code==='ArrowDown'){game.duck=false;redraw()}}
 function blur(){game.duck=false;if(game.started&&!game.paused&&!game.finished)game.pause();last=0;redraw()}
 function visibility(){if(document.hidden){blur();cancelAnimationFrame(animation);animation=0;last=0}else redraw()}
 document.addEventListener('visibilitychange',visibility);
 window.addEventListener('keydown',keydown);window.addEventListener('keyup',keyup);window.addEventListener('blur',blur);
 canvas.addEventListener('pointerdown',()=>{game.jump();canvas.focus()});
 cleanup=()=>{alive=false;invalidate=()=>{};cancelAnimationFrame(animation);document.removeEventListener('visibilitychange',visibility);window.removeEventListener('keydown',keydown);window.removeEventListener('keyup',keyup);window.removeEventListener('blur',blur)};
 refreshModes();refreshSkins();panel.append(modes,hud,canvas,message,controls,controlsGuide,el('h3','','Aspectes desbloquejables'),skins,el('p','muted','Espai / ↑: saltar · ↓: ajupir-se · P: pausa.'));parent.append(panel);updateHUD();redraw()
}
