import {Game,initial,legalMoves,move} from './engine.js';
import {sameMove,type BoardKind,type Position,type Move,type GameRecord} from './types.js';
export interface Exercise {kind:BoardKind;position:Position;solutions:Move[];goal:'win'|'defend';title:string;source:string}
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
 return {...p,moves:p.moves+1,best:p.best+Number(correct),attacks:p.attacks+Number(goal==='win'),attackGood:p.attackGood+Number(goal==='win'&&correct),defenses:p.defenses+Number(goal==='defend'),defenseGood:p.defenseGood+Number(goal==='defend'&&correct)};
}
// This first observer only certifies immediate tactics for the two small alignment games.
// Other engines must have separate exhaustive proof routines before generating exercises.
export function winningMoves(p:Position):Move[]{
 if(p.kind!=='c4'&&p.kind!=='morris')return [];
 return legalMoves(p).filter(m=>{const h=structuredClone(p);return move(h,m)&&h.winner===p.side});
}
export function defenseMoves(p:Position):Move[]{
 if(p.kind!=='c4'&&p.kind!=='morris'||winningMoves(p).length)return [];
 const rival=structuredClone(p);rival.side=p.side===0?1:0;
 if(!winningMoves(rival).length)return [];
 return legalMoves(p).filter(m=>{const h=structuredClone(p);return move(h,m)&&(h.draw||h.winner===p.side||!winningMoves(h).length)});
}
export function exercise(p:Position,goal:Exercise['goal'],source:string):Exercise|null{
 const solutions=goal==='win'?winningMoves(p):defenseMoves(p);
 if(!solutions.length)return null;
 return {kind:p.kind,position:structuredClone(p),solutions,goal,title:goal==='win'?'Guanya en una jugada':'Atura la victòria immediata',source};
}
export function lesson(kind:BoardKind,goal:Exercise['goal']):Exercise|null{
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
