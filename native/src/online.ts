import {Game,initial} from './engine.js';
import {ONLINE_KINDS,type BoardKind,type Position,type Side,type Move} from './types.js';
export const SERVER='https://corona-cega.onrender.com/ratlla/';
export interface Session {kind:BoardKind;code:string;token:string}
export interface RoomState {
 kind:BoardKind;code?:string;side?:Side;joined:boolean;turn:Side;revision:number;epoch:number;ready:boolean[];winner:Side|null;draw:boolean;closed:boolean;
 names:string[];lobby:boolean;started:boolean;consent:boolean[];proposal:BoardKind|null;online:boolean[];rematch?:boolean[];spectatorConsent?:boolean[];spectatorCode?:string|null;competition?:boolean;
 moves?:Move[];board?:(null|[Side,number])[];captured?:number[][];clock?:{phase:string;remaining:number[];active:Side|null;waitingMs:number|null};finishReason?:string|null;
}
export interface Reply {tournament?:import('./tournaments.js').Tournament;match?:unknown;left?:boolean;ok?:boolean;protocol?:number;features?:string[];state?:RoomState;token?:string;error?:string}
export class NetError extends Error{constructor(message:string,readonly status=0){super(message)}}
export const validCode=(v:string)=>/^[0-9A-F]{6}$/.test(v);
export const validSpectator=(v:string)=>/^[0-9A-F]{12}$/.test(v);
export const requestId=()=>Array.from(crypto.getRandomValues(new Uint8Array(24)),v=>v.toString(16).padStart(2,'0')).join('');
export async function call(action:string,data:Record<string,unknown>={},signal?:AbortSignal):Promise<Reply>{
 const ctl=new AbortController(),abort=()=>ctl.abort();if(signal?.aborted)ctl.abort();else signal?.addEventListener('abort',abort,{once:true});
 const timeout=setTimeout(abort,18000);
 try{
  const res=await fetch(SERVER+action,action==='health'?{signal:ctl.signal,cache:'no-store'}:{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(data),signal:ctl.signal,cache:'no-store'});
  let result:Reply;try{result=await res.json()}catch{throw new NetError('El servidor no ha retornat JSON. Torna a provar la connexió.',res.status)}
  if(!res.ok||result.error)throw new NetError(result.error??'Error del servidor',res.status);return result;
 }catch(e){if(e instanceof NetError)throw e;throw new NetError('No hi ha connexió amb el servidor. Pots recuperar la sala.',0)}
 finally{clearTimeout(timeout);signal?.removeEventListener('abort',abort)}
}
const KEY='ratlla_native_room_v1';
export function readSession():Session|null{try{const p=JSON.parse(sessionStorage.getItem(KEY)??'null');return p&&ONLINE_KINDS.includes(p.kind)&&validCode(p.code)&&/^[a-f0-9]{48}$/.test(p.token)?p:null}catch{return null}}
export function saveSession(s:Session|null){try{if(s)sessionStorage.setItem(KEY,JSON.stringify(s));else sessionStorage.removeItem(KEY)}catch{}}
export function replayRoom(s:RoomState):Position{
 if(s.kind==='stratego')throw Error('Stratego usa només la vista pública.');
 if(!Array.isArray(s.moves)||s.moves.length!==s.revision||s.revision>1000)throw Error('Historial de sala incorrecte.');
 const g=new Game(s.kind,'online');for(const m of s.moves)if(!g.play(m))throw Error('Jugada incompatible amb el motor natiu.');
 if(g.position.side!==s.turn)throw Error('Torn inconsistent.');
 g.position.winner=s.winner;g.position.draw=s.draw;return g.position
}
// Unknown opponent ranks are represented by 13, never inferred or substituted by real ranks.
export const rotate=(i:number,side:Side)=>side===0?i:99-i;
export function publicStratego(s:RoomState):Position{
 if(s.kind!=='stratego'||!Array.isArray(s.board)||s.board.length!==100)throw Error('Tauler de sala incorrecte.');
 const side=s.side??0,p=initial('stratego');p.b.fill(0);p.revealed=[];p.moved=[];p.history={};
 for(let i=0;i<100;i++){const a=s.board[i];if(!a)continue;const [owner,rank]=a;if((owner!==0&&owner!==1)||!Number.isInteger(rank)||rank< -1||rank>11)throw Error('Rang incorrecte.');
 const j=rotate(i,side);p.b[j]=(owner===side?1:-1)*(rank<0?13:rank+1);if(rank>=0)p.revealed.push(j)}
 p.side=s.turn===side?0:1;p.winner=s.winner===null?null:s.winner===side?0:1;p.draw=s.draw;p.count=s.revision;
 p.captured=s.captured?[s.captured[side].slice(),s.captured[1-side].slice()]:[Array(12).fill(0),Array(12).fill(0)];return p
}
export function strategoWire(m:Move,side:Side){if(!Array.isArray(m)||m.length!==2||m.some(v=>!Number.isInteger(v)||Number(v)<0||Number(v)>=100))throw Error('Moviment incorrecte.');return m.map(v=>{const i=rotate(Number(v),side);return [Math.floor(i/10),i%10]})}
export function formationWire(p:Position,side:Side){return p.b.flatMap((v,i)=>{if(v<=0)return [];const j=rotate(i,side);return [[Math.floor(j/10),j%10,v-1]]})}
