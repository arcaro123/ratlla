import {choose} from './ai.js';
import {legalMoves,move} from './rules.js';
import {captureMoves,stage,type Skill} from './coach.js';
import {sameMove,type Position,type Move,type Difficulty,type BoardKind} from './types.js';
export const COACH_PRICE=5000;
export interface Review {kind:BoardKind;before:Position;played:Move;suggestion:Move;good:boolean;attack:boolean;attackGood:boolean;defense:boolean;defenseGood:boolean;message:string;proof:'tactical'|'estimate'}
export const trainingDifficulty=(p:Skill):Difficulty=>(['easy','medium','medium','hard','impossible'] as Difficulty[])[stage(p)-1];
export function unlockCoach(p:{points:number;coachUnlocked:boolean}){if(p.coachUnlocked)return true;if(p.points<COACH_PRICE)return false;p.points-=COACH_PRICE;p.coachUnlocked=true;return true}
export function reviewDecision(before:Position,played:Move):Review|null{
 const legal=legalMoves(before);if(!legal.some(m=>sameMove(m,played))||before.kind==='stratego')return null;
 const h=structuredClone(before);if(!move(h,played))return null;
 const suggestion=choose(before,'hard',()=>.5);if(suggestion===undefined||!legal.some(m=>sameMove(m,suggestion)))return null;
 const r:Review={kind:before.kind,before:structuredClone(before),played:structuredClone(played),suggestion:structuredClone(suggestion),good:sameMove(played,suggestion),attack:false,attackGood:false,defense:false,defenseGood:false,message:'',proof:'estimate'};
 const won=(p:Position)=>p.winner===before.side;
 if(before.kind==='c4'||before.kind==='morris'){
  const wins=(p:Position)=>legalMoves(p).filter(m=>{const g=structuredClone(p);return move(g,m)&&g.winner===p.side});
  const attacks=wins(before);if(attacks.length){r.attack=true;r.attackGood=won(h);r.good=r.attackGood;r.suggestion=attacks[0];r.proof='tactical';r.message=r.good?'Has aprofitat una victòria immediata.':'Has deixat escapar una victòria immediata.';return r}
  const rival=structuredClone(before);rival.side=before.side===0?1:0;
  if(wins(rival).length){
   const safe=legal.filter(m=>{const g=structuredClone(before);return move(g,m)&&(g.draw||won(g)||!wins(g).length)});
   if(safe.length){r.defense=true;r.defenseGood=safe.some(m=>sameMove(m,played));r.good=r.defenseGood;r.suggestion=safe[0];r.proof='tactical';r.message=r.good?'Has bloquejat l’amenaça immediata.':'Has deixat una victòria immediata al rival.';return r}
  }
 }
 if(before.kind==='go'){const captures=captureMoves(before);if(captures.length){r.attack=true;r.attackGood=captures.some(m=>sameMove(m,played));r.good=r.attackGood;r.suggestion=captures[0];r.proof='tactical';r.message=r.good?'Has capturat un grup.':'Hi havia una captura disponible; revisa-la com a alternativa.';return r}}
 if(won(h)){r.good=true;r.suggestion=played;r.attack=true;r.attackGood=true;r.proof='tactical';r.message='Has finalitzat la partida amb una victòria.';return r}
 r.message=r.good?'La jugada coincideix amb el suggeriment del motor.':'El motor proposa una alternativa; no és una prova que la teva jugada sigui incorrecta.';return r
}
export function observe(p:Skill,r:Review):Skill{return {...p,moves:p.moves+1,best:p.best+Number(r.good),attacks:p.attacks+Number(r.attack),attackGood:p.attackGood+Number(r.attack&&r.attackGood),defenses:p.defenses+Number(r.defense),defenseGood:p.defenseGood+Number(r.defense&&r.defenseGood)}}
export function loadReviews():Review[]{try{const r=JSON.parse(localStorage.getItem('ratlla_native_reviews_v1')??'[]');return Array.isArray(r)?r.filter(x=>x&&x.before&&x.kind===x.before.kind&&Array.isArray(x.before.b)&&typeof x.message==='string').slice(-30):[]}catch{return []}}
export function saveReviews(r:Review[]){try{localStorage.setItem('ratlla_native_reviews_v1',JSON.stringify(r.slice(-30)))}catch{}}
