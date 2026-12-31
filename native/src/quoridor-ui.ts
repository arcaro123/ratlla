import {el,button} from './dom.js';
import {initial,moves,play,bot,canWall,type QState,type Wall,type Action,type QDifficulty} from './quoridor.js';
const levelNames:Record<QDifficulty,string>={easy:'Fàcil',medium:'Normal',hard:'Difícil'};
let activeWorker:Worker|null=null;
export function stopQuoridor(){activeWorker?.terminate();activeWorker=null}
export function renderQuoridor(parent:HTMLElement,back:()=>void,onResult:(win:boolean,d:QDifficulty)=>number){
 let state=initial(),mode:'local'|'bot'='bot',level:QDifficulty='medium',tool:'move'|'h'|'v'='move',notice='',started=false,busy=false,plies=0,earned=0,showResult=false;
 const panel=el('section','panel q-game'),board=el('div','quoridor-board'),hud=el('p','muted'),message=el('p','notice'),levelInfo=el('p','muted'),settings=el('div','row'),controls=el('div','row'),result=el('section','q-result');
 result.setAttribute('aria-labelledby','q-result-title');
 board.setAttribute('role','group');board.setAttribute('aria-label','Tauler Quoridor');message.setAttribute('aria-live','polite');
 function focusResult(){result.querySelector('h2')?.focus()}
 function finishTurn(){
  busy=false;
  if(state.winner!==null){
   if(mode==='bot')earned=onResult(state.winner===0,level);
   showResult=true;
  }
  refresh();
  if(showResult)focusResult();
 }
 function renderResult(){
  const winner=state.winner;
  if(winner===null)return;
  const lost=mode==='bot'&&winner===1;
  result.classList.toggle('q-result-loss',lost);
  const title=el('h2','',mode==='local'?(winner===0?'Guanyen les blanques!':'Guanyen les negres!'):lost?'Has perdut':'Victòria!');
  title.id='q-result-title';title.tabIndex=-1;
  const emblem=el('div','q-result-emblem',winner===0?'♙':'♟');emblem.setAttribute('aria-hidden','true');
  const label=el('p','eyebrow','Quoridor · '+(mode==='local'?'Dos jugadors':levelNames[level]));
  const detail=el('p','q-result-detail',
   mode==='local'?'El peó '+(winner===0?'blanc':'negre')+' ha arribat a la fila oposada.':lost?'La IA ha arribat a la fila oposada abans que tu.':'Has arribat a la fila oposada abans que la IA.');
  const stats=el('dl','q-result-stats');
  const summaries=[['Torns',String(plies)],['Murs col·locats',String(state.walls.length)]];
  if(mode==='bot') summaries.push(['Punts guanyats','+'+earned]);
  for(const [name,value] of summaries){const box=el('div');box.append(el('dt','',name),el('dd','',value));stats.append(box)}
  const actions=el('div','q-result-actions');
  actions.append(button('Juga una altra partida',()=>{reset();settings.querySelector<HTMLButtonElement>('button.active')?.focus()},'primary'),
   button('Veure el tauler',()=>{showResult=false;refresh();controls.querySelector<HTMLButtonElement>('.q-show-result')?.focus()}),
   button('Torna a la biblioteca',back));
  result.replaceChildren(emblem,label,title,detail,stats,actions);
 }
 function requestBot(){
  const current=state;
  busy=true;notice='';refresh();
  const finish=(action:Action|null)=>{
   if(state!==current||!busy)return;
   stopQuoridor();
   const next=action&&play(current,action);
   if(next){state=next;plies++}else notice='La IA no ha pogut jugar. Pots reintentar el torn.';
   finishTurn();
  };
  try{
   const w=new Worker(new URL('./quoridor.worker.ts',import.meta.url),{type:'module'});activeWorker=w;
   const fallback=()=>{if(activeWorker===w)finish(bot(current,level==='hard'?'medium':level))};
   w.onmessage=(event:MessageEvent<{action?:Action|null;error?:boolean}>)=>{
    if(activeWorker!==w)return;
    if(event.data.error)fallback();else finish(event.data.action??null);
   };
   w.onerror=fallback;w.postMessage({state:current,level});
  }catch{finish(bot(current,level==='hard'?'medium':level))}
 }
 function take(action:Action){
  if(busy||state.winner!==null||mode==='bot'&&state.turn===1)return;
  const next=play(state,action);
  if(!next){notice='Mur no vàlid: no pots superposar, creuar ni tancar tots els camins.';refresh();return}
  state=next;plies++;started=true;notice='';tool='move';
  if(mode==='bot'&&state.winner===null&&state.turn===1)requestBot();else finishTurn();
 }
 function reset(){stopQuoridor();state=initial();started=false;busy=false;plies=0;earned=0;showResult=false;tool='move';notice='';refresh()}
 function refresh(){
  panel.hidden=showResult;result.hidden=!showResult;
  if(showResult){renderResult();return}
  settings.replaceChildren();settings.append(button('Contra la IA',()=>{mode='bot';reset()},mode==='bot'?'active':'',started),button('Dos jugadors',()=>{mode='local';reset()},mode==='local'?'active':'',started));if(mode==='bot')for(const [d,n] of [['easy','Fàcil'],['medium','Normal'],['hard','Difícil']] as const)settings.append(button(n,()=>{level=d;reset()},level===d?'active':'',started));
 levelInfo.hidden=mode==='local';
 levelInfo.textContent=level==='easy'?'Fàcil · La IA se centra a avançar el peó.':level==='medium'?'Normal · La IA combina avançar i col·locar murs.':'Difícil · La IA anticipa la teva resposta abans de moure o posar un mur.';
 hud.textContent='Blanc: '+state.remaining[0]+' murs · Negre: '+state.remaining[1]+' murs';message.textContent=busy?'La IA està pensant…':state.winner!==null?(state.winner===0?'Victòria de les blanques!':'Victòria de les negres!'):notice||('Torn: '+(state.turn===0?'Blanques':'Negres')+' · '+(tool==='move'?'Mou el peó':tool==='h'?'Col·loca un mur horitzontal':'Col·loca un mur vertical'));
 controls.replaceChildren();controls.append(button('Moure peó',()=>{tool='move';refresh()},tool==='move'?'active':'',busy),button('Mur horitzontal',()=>{tool='h';refresh()},tool==='h'?'active':'',busy||state.remaining[state.turn]===0),button('Mur vertical',()=>{tool='v';refresh()},tool==='v'?'active':'',busy||state.remaining[state.turn]===0),button('Nova partida',reset),button('Biblioteca',back));
 if(state.winner!==null)controls.prepend(button('Veure el resultat',()=>{showResult=true;refresh();focusResult()},'primary q-show-result'));
 if(mode==='bot'&&state.turn===1&&!busy&&state.winner===null)controls.append(button('Reintenta el torn de la IA',requestBot));
 board.replaceChildren();const locked=busy||mode==='bot'&&state.turn===1;const legal=locked?[]:moves(state);for(let i=0;i<81;i++){const r=Math.floor(i/9),c=i%9,p=state.pawns.indexOf(i);const cell=button(p>=0?'●':tool==='move'&&legal.includes(i)?'·':'',()=>{if(tool==='move')take({cell:i});else if(r<8&&c<8)take({wall:{r,c,dir:tool}})},'q-cell'+(p===0?' white':p===1?' black':'')+(tool==='move'&&legal.includes(i)?' legal':''),locked||state.winner!==null||(tool==='move'?!legal.includes(i):r===8||c===8));cell.style.gridRow=String(r*2+1);cell.style.gridColumn=String(c*2+1);cell.setAttribute('aria-label','Casella '+(r+1)+', '+(c+1)+(p===0?' · Blanc':p===1?' · Negre':''));if(!locked&&tool!=='move'&&r<8&&c<8){const w:Wall={r,c,dir:tool};cell.title=canWall(state,w)?'Col·locar mur':'Mur no permès'}board.append(cell)}
 for(const w of state.walls){const bar=el('div','q-wall '+w.dir);bar.style.gridRow=w.dir==='h'?String(w.r*2+2):String(w.r*2+1)+' / span 3';bar.style.gridColumn=w.dir==='h'?String(w.c*2+1)+' / span 3':String(w.c*2+2);board.append(bar)}
 if(!locked&&tool!=='move'&&state.winner===null){for(let r=0;r<8;r++)for(let c=0;c<8;c++){const w:Wall={r,c,dir:tool};if(!canWall(state,w))continue;const target=button('',()=>take({wall:w}),'q-wall-target '+tool);target.style.gridRow=String(r*2+2);target.style.gridColumn=String(c*2+2);target.setAttribute('aria-label','Mur '+(tool==='h'?'horitzontal':'vertical')+' '+(r+1)+', '+(c+1));board.append(target)}}
 }
 panel.append(settings,levelInfo,hud,board,controls,message,el('p','muted','Arriba a la fila oposada. Cada jugador té 10 murs. Pots saltar el rival i, si el salt recte queda bloquejat, esquivar-lo en diagonal. Sempre ha de quedar un camí per a tots dos.'));parent.append(panel,result);refresh()
}
