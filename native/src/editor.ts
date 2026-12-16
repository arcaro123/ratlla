import {initial,legalMoves} from './engine.js';
import {validateDraft} from './rules.js';
import {KINDS,type BoardKind,type Position,type Side} from './types.js';
const sizes:Record<BoardKind,number>={morris:24,c4:42,chess:64,go:81,shogi:81,stratego:100,quoridor:81};
const limits:Record<BoardKind,number>={morris:2,c4:2,chess:6,go:2,shogi:14,stratego:12,quoridor:2};
const signed=(k:BoardKind)=>['chess','shogi','stratego'].includes(k);
const assert=(ok:unknown,msg:string)=>{if(!ok)throw Error(msg)};
const integer=(n:unknown,min:number,max:number)=>Number.isInteger(n)&&Number(n)>=min&&Number(n)<=max;
const lakes=[42,43,46,47,52,53,56,57],ranks=[1,1,8,5,4,4,4,3,2,1,1,6];
const lines:number[][]=[];for(let q=0;q<24;q+=8)for(let t=0;t<8;t+=2)lines.push([q+t,q+(t+1)%8,q+(t+2)%8]);for(let t=1;t<8;t+=2)lines.push([t,t+8,t+16]);
export function draft(k:BoardKind,empty=false):Position{
 const p=initial(k);if(empty){p.b.fill(0);if(k==='chess')p.castle=0;}return p
}
export function normalize(raw:Position):Position{
 assert(raw&&KINDS.includes(raw.kind)&&raw.kind!=='quoridor','Joc desconegut.');const k=raw.kind;
 assert(raw.side===0||raw.side===1,'Torn incorrecte.');
 assert(Array.isArray(raw.b)&&raw.b.length===sizes[k]&&raw.b.every(x=>integer(x,signed(k)?-limits[k]:0,limits[k])),'Tauler incorrecte.');
 const p=initial(k);p.b=raw.b.slice();p.side=raw.side;p.history={};p.count=0;
 if(k==='c4'){
  for(let c=0;c<7;c++)for(let r=0;r<6;r++){const v=p.b[r*7+c];if(!v)continue;assert(r===5||p.b[(r+1)*7+c],'Hi ha fitxes que floten.');
   for(const [dr,dc] of [[0,1],[1,0],[1,1],[1,-1]])if(r+dr*3<6&&c+dc*3>=0&&c+dc*3<7)assert(![1,2,3].every(t=>p.b[(r+dr*t)*7+c+dc*t]===v),'Ja hi ha una línia guanyadora.');}
 }
 if(k==='morris'){p.unplaced=[1,2].map(v=>Math.max(0,7-p.b.filter(x=>x===v).length));if(raw.unplaced!==undefined){assert(Array.isArray(raw.unplaced)&&raw.unplaced.length===2&&raw.unplaced.every(x=>integer(x,0,7)),'Reserva incorrecta.');p.unplaced=raw.unplaced.slice()}
 for(const v of [1,2]){assert(p.b.filter(x=>x===v).length+p.unplaced[v-1]<=7,'Màxim de set fitxes per equip.');assert(!lines.some(l=>l.every(i=>p.b[i]===v)),'Ja hi ha una línia guanyadora.')}}
 if(k==='chess'){
  assert(p.b.filter(v=>v===6).length===1&&p.b.filter(v=>v===-6).length===1,'Cal un rei de cada color.');
  assert(![...p.b.slice(0,8),...p.b.slice(56)].some(v=>Math.abs(v)===1),'Peó a l’última fila.');
  for(const s of [1,-1])assert(p.b.filter(v=>v*s>0).length<=16&&p.b.filter(v=>v===s).length<=8,'Massa peces o peons.');
  p.castle=raw.castle??0;p.ep=raw.ep??-1;assert(integer(p.castle,0,15)&&integer(p.ep,-1,63),'Enroc o captura al pas incorrectes.');
  for(const [bit,king,rook,s] of [[1,60,63,1],[2,60,56,1],[4,4,7,-1],[8,4,0,-1]])assert(!(p.castle&bit)||(p.b[king]===6*s&&p.b[rook]===4*s),'Enroc incompatible.');
  if(p.ep!==-1){const s=p.side===0?1:-1;assert(Math.floor(p.ep/8)===(s===1?2:5)&&p.b[p.ep]===0&&p.b[p.ep+8*s]===-s&&p.b[p.ep-8*s]===0,'Captura al pas incompatible.')}
 }
 if(k==='shogi'){
  assert(p.b.filter(v=>v===8).length===1&&p.b.filter(v=>v===-8).length===1,'Cal un rei de cada color.');
  const h=raw.hands??[Array(8).fill(0),Array(8).fill(0)];assert(Array.isArray(h)&&h.length===2&&h.every(a=>Array.isArray(a)&&a.length===8&&a[0]===0&&a.every(v=>integer(v,0,18))),'Peces en mà incorrectes.');p.hands=structuredClone(h);
  const base:Record<number,number>={9:1,10:2,11:3,12:4,13:6,14:7};const counts=Array(9).fill(0);for(const v of p.b)if(v)counts[base[Math.abs(v)]??Math.abs(v)]++;for(const a of h)for(let i=1;i<8;i++)counts[i]+=a[i];assert(counts.every((v,i)=>v<=[0,18,4,4,4,4,2,2,2][i]),'Massa peces.');
  for(const s of [1,-1]){for(let c=0;c<9;c++)assert(p.b.filter((v,i)=>i%9===c&&v===s).length<=1,'Dos peons a la mateixa columna.');assert(!p.b.some((v,i)=>{const r=s===1?Math.floor(i/9):8-Math.floor(i/9);return v*s>0&&(([1,2].includes(Math.abs(v))&&r===0)||(Math.abs(v)===3&&r<2))}),'Peça sense moviment a l’última fila.')}
 }
 if(k==='stratego'){assert(lakes.every(i=>!p.b[i]),'No es poden ocupar els llacs.');for(const s of [1,-1])assert(p.b.filter(v=>v===s).length===1&&ranks.every((n,i)=>p.b.filter(v=>v===s*(i+1)).length<=n),'Cal una bandera i el màxim reglamentari de peces.');p.revealed=p.b.map((v,i)=>v?i:-1).filter(i=>i>=0);}
 const error=validateDraft(p);assert(!error,error??'Posició incorrecta.');assert(legalMoves(p).length,'La posició no té jugades.');
 if(k==='go')p.history[p.b.join(',')]=1;else if(k==='stratego')p.history[JSON.stringify([p.side,p.b])]=1;else p.history[JSON.stringify([p.b,p.side,p.unplaced,p.castle,p.ep,p.hands])]=1;
 return p;
}
export function encode(p:Position):string{const g=normalize(p);return 'RN1-'+btoa(JSON.stringify({kind:g.kind,side:g.side,b:g.b,unplaced:g.unplaced,castle:g.castle,ep:g.ep,hands:g.hands})).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
export function decode(code:string):Position{
 const legacy=code.startsWith('R1-'),prefix=legacy?3:4;
 assert((legacy||code.startsWith('RN1-'))&&code.length<=4096&&/^[A-Za-z0-9_-]+$/.test(code.slice(prefix)),'Codi de posició incorrecte.');
 const raw=JSON.parse(atob(code.slice(prefix).replace(/-/g,'+').replace(/_/g,'/')));
 if(!legacy)return normalize(raw);
 assert(raw?.v===1&&KINDS.includes(raw.kind)&&raw.kind!=='quoridor'&&(raw.turn===1||raw.turn===2),'Format clàssic incorrecte.');
 const k=raw.kind as BoardKind;assert(Array.isArray(raw.board)&&raw.board.length===sizes[k],'Tauler incorrecte.');
 const p=initial(k);p.b=k==='c4'?Array.from({length:42},(_,i)=>raw.board[(5-Math.floor(i/7))*7+i%7]):raw.board.slice();p.side=raw.turn-1 as Side;
 if(k==='morris'){assert(Array.isArray(raw.reserves)&&raw.reserves.length===2,'Reserva incorrecta.');p.unplaced=raw.reserves}
 if(k==='chess'){p.castle=raw.castle??0;p.ep=raw.ep??-1}
 if(k==='shogi'){assert(Array.isArray(raw.hands)&&raw.hands.length===2&&raw.hands.every((h:unknown)=>Array.isArray(h)&&h.length===7),'Peces en mà incorrectes.');p.hands=raw.hands.map((h:number[])=>[0,...h])}
 return normalize(p)
}
export function place(p:Position,index:number,piece:number){if(!integer(index,0,p.b.length-1))return;p.b[index]=piece;if(p.kind==='chess'){p.castle=0;p.ep=-1}if(p.kind==='morris')p.unplaced=[1,2].map(v=>Math.max(0,7-p.b.filter(x=>x===v).length));}
