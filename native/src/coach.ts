import {Game,initial,legalMoves,move} from './engine.js';
import {sameMove,type BoardKind,type Position,type Move,type GameRecord} from './types.js';
export interface Exercise {kind:BoardKind;position:Position;solutions:Move[];goal:'win'|'defend'|'win2'|'capture'|'capture2';title:string;source:string;turningPoint?:{played:Move}}
export interface Skill {moves:number;best:number;attacks:number;attackGood:number;defenses:number;defenseGood:number}
export type CoachProfile=Partial<Record<BoardKind,Skill>>;
export const emptySkill=():Skill=>({moves:0,best:0,attacks:0,attackGood:0,defenses:0,defenseGood:0});
export function stage(p:Skill):number{
 const q=p.best/Math.max(1,p.moves);
 return p.moves<12?1:p.moves>=80&&q>=.75?5:p.moves>=40&&q>=.60?4:p.moves>=24&&q>=.45?3:2;
}
export function focus(p:Skill):'attack'|'defense'|'balanced'{
 const a=p.attacks>=2?p.attackGood/p.attacks:1,d=p.defenses>=2?p.defenseGood/p.defenses:1;
 return Math.min(a,d)>=.85?'balanced':d<=a?'defense':'attack';
}
export function grade(p:Skill,goal:Exercise['goal'],correct:boolean):Skill{
 return {...p,moves:p.moves+1,best:p.best+Number(correct),attacks:p.attacks+Number(goal!=='defend'),attackGood:p.attackGood+Number(goal!=='defend'&&correct),defenses:p.defenses+Number(goal==='defend'),defenseGood:p.defenseGood+Number(goal==='defend'&&correct)};
}
// Immediate wins are certified by applying every legal move; Go and hidden-rank Stratego require separate goals.
export function winningMoves(p:Position):Move[]{
 if(!['c4','morris','chess','shogi'].includes(p.kind))return [];
 return legalMoves(p).filter(m=>{const h=structuredClone(p);return move(h,m)&&h.winner===p.side});
}
export function defenseMoves(p:Position):Move[]{
 if(p.kind!=='c4'&&p.kind!=='morris'||winningMoves(p).length)return [];
 const rival=structuredClone(p);rival.side=p.side===0?1:0;
 if(!winningMoves(rival).length)return [];
 return legalMoves(p).filter(m=>{const h=structuredClone(p);return move(h,m)&&(h.draw||h.winner===p.side||!winningMoves(h).length)});
}
function captureCandidates(p:Position):number[]{
 const rival=p.side===0?2:1,seen=new Set<number>(),out=new Set<number>();
 for(let i=0;i<81;i++)if(p.b[i]===rival&&!seen.has(i)){
  const todo=[i],libs=new Set<number>();seen.add(i);
  while(todo.length){const j=todo.pop()!;const ns=[...(j%9>0?[j-1]:[]),...(j%9<8?[j+1]:[]),...(j>=9?[j-9]:[]),...(j<72?[j+9]:[])];
   for(const n of ns){if(!p.b[n])libs.add(n);else if(p.b[n]===rival&&!seen.has(n)){seen.add(n);todo.push(n)}}}
  if(libs.size===1)out.add([...libs][0])
 }return [...out]
}
export function captureMoves(p:Position):Move[]{
 if(p.kind!=='go'||p.winner!==null||p.draw)return [];
 const rival=p.side===0?2:1,before=p.b.filter(v=>v===rival).length;
 return captureCandidates(p).filter(m=>{const h=structuredClone(p);return move(h,m)&&h.b.filter(v=>v===rival).length<before})
}
export function forcedMoves(p:Position,goal:'win2'|'capture2',budget=40000):Move[]{
 if(goal==='win2'&&!['c4','morris','chess','shogi'].includes(p.kind)||goal==='capture2'&&p.kind!=='go')return [];
 let remaining=budget;
 function next(g:Position,m:Move){if(--remaining<0)throw Error('Anàlisi massa complexa');const h=structuredClone(g);return move(h,m)?h:null}
 function success(g:Position){const rival=g.side===0?2:1,before=g.b.filter(v=>v===rival).length;
  return (goal==='capture2'?captureCandidates(g):legalMoves(g)).some(m=>{const h=next(g,m);return !!h&&(goal==='win2'?h.winner===g.side:m!==null&&h.b.filter(v=>v===rival).length<before)})
 }
 const rival=p.side===0?2:1,before=p.b.filter(v=>v===rival).length;
 try{return legalMoves(p).filter(m=>{const h=next(p,m);if(!h)return false;
  if(goal==='win2'?h.winner===p.side:h.b.filter(v=>v===rival).length<before)return false;
  if(h.winner!==null||h.draw)return false;
  const replies=legalMoves(h);if(goal==='capture2')replies.sort((a,b)=>a===null?-1:b===null?1:0);return replies.length>0&&replies.every(reply=>{const g=next(h,reply);return !!g&&!g.draw&&g.winner===null&&success(g)})
 })}catch{return []}
}
export function exercise(p:Position,goal:Exercise['goal'],source:string):Exercise|null{
 const solutions=goal==='win'?winningMoves(p):goal==='defend'?defenseMoves(p):goal==='capture'?captureMoves(p):forcedMoves(p,goal);
 if(!solutions.length)return null;
 return {kind:p.kind,position:structuredClone(p),solutions,goal,title:({win:'Guanya en una jugada',defend:'Atura la victòria immediata',win2:'Força una victòria en dues jugades',capture:'Captura un grup',capture2:'Força una captura en dues jugades'})[goal],source};
}
export function lesson(kind:BoardKind,goal:Exercise['goal']):Exercise|null{
 if(goal==='win2'||goal==='capture'||goal==='capture2'){
  const p=initial(kind);p.b.fill(0);p.history={};
  if(kind==='c4'&&goal==='win2'){p.b[35]=p.b[41]=2;p.b[37]=p.b[38]=1}
  else if(kind==='morris'&&goal==='win2'){p.b[0]=p.b[4]=1;p.b[8]=p.b[12]=2;p.unplaced=[5,5]}
  else if(kind==='go'&&goal==='capture'){p.b[40]=2;for(const i of [31,39,49])p.b[i]=1}
  else if(kind==='go'&&goal==='capture2'){p.b[39]=p.b[41]=2;for(const i of [30,32,48,50])p.b[i]=1}
  else return null;
  if(kind==='go')p.history[p.b.join(',')]=1;
  return exercise(p,goal,'Acadèmia · exemple verificat')
 }
 if(kind==='chess'||kind==='shogi'){
  if(goal!=='win')return null;
  const p=initial(kind);p.b.fill(0);p.history={};
  if(kind==='chess'){p.b[7]=-6;p.b[21]=6;p.b[22]=5;p.castle=0;p.ep=-1}
  else{p.b[4]=-8;p.b[76]=8;p.b[23]=5;p.hands![0][5]=1}
  return exercise(p,'win','Acadèmia · mat en una jugada');
 }
 if(kind!=='c4'&&kind!=='morris')return null;
 const g=new Game(kind);
 const ms:Move[]=kind==='c4'?(goal==='win'?[0,6,1,6,2,5]:[6,0,6,1,5,2]):goal==='win'?[[null,0],[null,8],[null,1],[null,9]]:[[null,8],[null,0],[null,16],[null,1]];
 for(const m of ms)if(!g.play(m))return null;
 return exercise(g.position,goal,'Acadèmia · exemple verificat');
}
export function missed(records:GameRecord[],kind:BoardKind,goal:Exercise['goal']):Exercise|null{
 if(kind!=='c4'&&kind!=='morris')return null;
 for(const r of records.filter(r=>r.kind===kind&&r.mode==='bot'&&r.finished).slice(-3).reverse()){
  try{const g=new Game(kind,r.mode,r.difficulty,r.initial);
   for(let i=0;i<Math.min(r.moves.length,100);i++){
    const m=r.moves[i];
    if(g.position.side===0){const e=exercise(g.position,goal,'Partida anterior · jugada '+(i+1));if(e&&!e.solutions.some(s=>sameMove(s,m)))return e}
    if(!g.play(m))break;
   }
  }catch{/* Ignore incompatible history. */}
 }return null;
}
// A turning point is certified from the original position, not an engine score.
export const canReview=(kind:BoardKind)=>kind!=='stratego';
export function turningPoint(p:Position,played:Move,source:string):Exercise|null{
 if(!canReview(p.kind)||!legalMoves(p).some(m=>sameMove(m,played)))return null;
 const after=structuredClone(p);if(!move(after,played))return null;
 const goal=p.kind==='go'?'capture':'win';
 const attack=exercise(p,goal,source);
 if(attack){
  return attack.solutions.some(m=>sameMove(m,played))?null:{...attack,turningPoint:{played:structuredClone(played)}};
 }
 if((p.kind!=='c4'&&p.kind!=='morris')||!winningMoves(after).length)return null;
 // Unlike a static threat scan, this also catches moves that GIVE the
 // opponent a win (e.g. creating a landing square in Connect Four).
 const solutions=legalMoves(p).filter(m=>{
  if(sameMove(m,played))return false;
  const next=structuredClone(p);
  return move(next,m)&&(next.draw||next.winner===p.side||!winningMoves(next).length);
 });
 return solutions.length?{kind:p.kind,position:structuredClone(p),solutions,goal:'defend',title:'Evita una victòria immediata del rival',source,turningPoint:{played:structuredClone(played)}}:null;
}
export function findTurningPoint(records:GameRecord[],kind:BoardKind):Exercise|null{
 if(!canReview(kind))return null;
 const start=performance.now();
 for(const r of records.filter(r=>r.kind===kind&&r.mode==='bot'&&r.finished).slice(-5).reverse()){
  if(performance.now()-start>4500)break;
  try{
   const g=Game.restore(r);
   if(!g.record.finished)continue;
   for(let i=r.moves.length-1;i>=Math.max(0,r.moves.length-100);i--){
    if(performance.now()-start>4500)return null;
    if(!g.undo())break;
    if(g.position.side!==(r.humanSide===1?1:0))continue;
    const source='Partida del '+r.date.slice(0,10)+' · jugada '+(i+1);
    const e=turningPoint(g.position,r.moves[i],source);
    if(e)return e;
   }
  }catch{/* Skip a history entry that the current rules cannot replay. */}
 }
 return null;
}
export function explainTurningMove(e:Exercise,played:Move):{correct:boolean;text:string;reply?:Move}{
 const after=structuredClone(e.position);
 if(!legalMoves(after).some(m=>sameMove(m,played))||!move(after,played))return {correct:false,text:'La jugada no és vàlida.'};
 const correct=e.solutions.some(m=>sameMove(m,played));
 if(e.goal==='capture'){
  const rival=e.position.side===0?2:1;
  const size=e.position.b.filter(v=>v===rival).length-after.b.filter(v=>v===rival).length;
  return {correct,text:correct?(size===1?'Has capturat una pedra rival.':'Has capturat '+size+' pedres rivals.'):'Aquesta jugada no captura cap grup. Busca un grup rival que només tingui una llibertat i ocupa-la.'};
 }
 if(e.goal==='win'&&correct)return {correct,text:e.kind==='chess'?'Aquesta jugada fa mat: el rival no té cap resposta legal.':e.kind==='shogi'?'Aquesta jugada guanya: el rival no té cap resposta legal.':e.kind==='c4'?'Aquesta jugada alinea quatre fitxes i guanya a l’instant.':'Aquesta jugada tanca una línia de tres fitxes i guanya a l’instant.'};
 if(after.draw)return {correct,text:correct?'Amb aquesta jugada forces taules i evites la derrota.':'Acaba en taules, però podies guanyar directament.'};
 const reply=winningMoves(after)[0];
 if(reply!==undefined){
  const where=e.kind==='c4'&&typeof reply==='number'?' per la columna '+(reply+1):'';
  return {correct,text:'Amb aquesta jugada, el rival pot guanyar al torn següent'+where+'.',reply};
 }
 if(correct)return {correct,text:'Has evitat l’amenaça: el rival ja no té cap jugada que guanyi al torn següent.'};
 return {correct,text:e.kind==='chess'?'Aquesta jugada no fa mat. N’hi ha una que deixa el rival en escac sense cap defensa.':e.kind==='shogi'?'El rival encara pot respondre. Busca una jugada que no li deixi cap resposta legal.':'Aquesta jugada no guanya ara. Hi ha una jugada que completa la línia en aquest mateix torn.'};
}
export function loadCoach():CoachProfile{
 try{const raw=JSON.parse(localStorage.getItem('ratlla_native_coach_v1')??'{}');const result:CoachProfile={};
 for(const k of ['morris','c4','chess','go','shogi','stratego'] as BoardKind[]){
  const p=raw?.[k];if(!p)continue;const s=emptySkill();
  for(const field of Object.keys(s) as (keyof Skill)[])if(Number.isSafeInteger(p[field])&&p[field]>=0)s[field]=p[field];
  s.best=Math.min(s.best,s.moves);s.attackGood=Math.min(s.attackGood,s.attacks);s.defenseGood=Math.min(s.defenseGood,s.defenses);result[k]=s;
 }return result;
 }catch{return {}}
}
export function saveCoach(p:CoachProfile):boolean{try{localStorage.setItem('ratlla_native_coach_v1',JSON.stringify(p));return true}catch{return false}}
