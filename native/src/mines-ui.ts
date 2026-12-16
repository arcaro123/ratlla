import {MinesRun,MINE_LEVELS,type MineLevel} from './mines.js';
import {el,button} from './dom.js';
let game=new MinesRun(),flagMode=false,credited=false,timer:number|undefined;
export function stopMines(){if(timer!==undefined)window.clearInterval(timer);timer=undefined}
export function renderMines(parent:HTMLElement,back:()=>void,onWin:(points:number,level:MineLevel)=>void){
 stopMines();
 const panel=el('section','panel'),row=el('div','row'),hud=el('p','muted'),message=el('p','notice'),grid=el('div','mine-grid'),controls=el('div','row');
 message.setAttribute('aria-live','polite');grid.setAttribute('role','group');grid.setAttribute('aria-label','Tauler de Buscamines');

 function refresh(){
  grid.style.setProperty('--mine-n',String(game.n));grid.replaceChildren();
  for(let i=0;i<game.n*game.n;i++){
   const open=game.opened.has(i),flag=game.flags.has(i),showMine=game.winner==='loss'&&game.mines.has(i);
   const text=showMine?'✹':flag?'⚑':open?(game.treasures.has(i)?'◆':game.robots.has(i)?'♟':game.counts[i]?String(game.counts[i]):''):'';
   const c=button(text,()=>action(i,flagMode),'mine-cell'+(open?' opened':'')+(showMine?' mine':'')+(flag?' flagged':'')+(game.hit===i?' hit':''),Boolean(game.winner));
   c.setAttribute('aria-label','Casella '+(i+1)+(open?', oberta, '+(game.counts[i]??0)+' mines veïnes':flag?', marcada':showMine?', mina':', tancada'));
   c.addEventListener('contextmenu',e=>{e.preventDefault();action(i,true)});
   grid.append(c)
  }
  hud.textContent='Banderes: '+game.flags.size+'/'+game.total+' · '+Math.floor(game.seconds)+' s · '+game.moveCount+' moviments';
  message.textContent=game.notice+(game.level==='mine_treasure'?' · Gemmes: '+game.collected.size+'/5'+(game.radar()===null?'':' · Radar: '+game.radar()):game.level==='mine_classic'?'':' · Robots: '+game.rescued.size+'/3'+(game.shield?' · Escut actiu':''));
  if(game.winner==='win'&&!credited){credited=true;onWin(game.reward,game.level)}
 }
 function action(i:number,flag:boolean){if(flag)game.flag(i);else game.reveal(i);refresh();(grid.children[i] as HTMLElement|undefined)?.focus()}
 function reset(level:MineLevel){game=new MinesRun(level);credited=false;flagMode=false;refreshModes();refresh()}
 function refreshModes(){toggle.textContent=flagMode?'Mode: banderes':'Mode: obrir';toggle.classList.toggle('active',flagMode);row.replaceChildren();for(const k of Object.keys(MINE_LEVELS) as MineLevel[])row.append(button(MINE_LEVELS[k][0],()=>reset(k),game.level===k?'active':''))}
 const toggle=button('Mode: obrir',()=>{flagMode=!flagMode;toggle.textContent=flagMode?'Mode: banderes':'Mode: obrir';toggle.classList.toggle('active',flagMode)});
 controls.append(toggle,button('Reiniciar',()=>{reset(game.level);toggle.textContent='Mode: obrir';toggle.classList.remove('active')}),button('Biblioteca',back));
 refreshModes();panel.append(row,hud,grid,message,controls);parent.append(panel);refresh();
 let last=performance.now();timer=window.setInterval(()=>{const now=performance.now();if(!document.hidden)game.update((now-last)/1000);last=now;hud.textContent='Banderes: '+game.flags.size+'/'+game.total+' · '+Math.floor(game.seconds)+' s · '+game.moveCount+' moviments'},100)
}
