import {Game,initial,move} from './engine.js';
import {type BoardKind,type Position,type GameRecord,type Move} from './types.js';
type Dict=Record<string,unknown>;
function object(v:unknown):Dict{if(!v||typeof v!=='object'||Array.isArray(v))throw Error('Diccionari incorrecte');return v as Dict}
export function decode(v:unknown,depth=0):unknown{
 if(depth>32)throw Error('Desament massa profund');
 if(Array.isArray(v))return v.map(x=>decode(x,depth+1));
 if(v&&typeof v==='object'){
 const r=object(v);
 if('@tuple'in r||'@set'in r){const a=r['@tuple']??r['@set'];if(!Array.isArray(a))throw Error('Seqüència incorrecta');return a.map(x=>decode(x,depth+1))}
 if('@rules'in r)return decode(r['@rules'],depth+1);
 if('@dict'in r){const a=r['@dict'];if(!Array.isArray(a))throw Error('Diccionari incorrecte');const o:Dict=Object.create(null);for(const pair of a){if(!Array.isArray(pair)||pair.length!==2)throw Error('Entrada incorrecta');const k=decode(pair[0],depth+1);o[Array.isArray(k)?JSON.stringify(k):String(k)]=decode(pair[1],depth+1)}return o}
 const o:Dict=Object.create(null);for(const [k,x] of Object.entries(r))o[k]=decode(x,depth+1);return o
 }return v
}
const points=[[0,0],[0,1],[0,2],[1,2],[2,2],[2,1],[2,0],[1,0]];
function snapshot(k:BoardKind,d:Dict):Position{
 const p=initial(k);
 if(k==='c4'){const grid=d.grid;if(!Array.isArray(grid)||grid.length!==7||grid.some(c=>!Array.isArray(c)||c.length!==6))throw Error('Tauler incorrecte');p.b=Array.from({length:42},(_,i)=>grid[i%7][5-Math.floor(i/7)]);p.side=d.turn===1?0:d.turn===2?1:bad()}
 else if(k==='morris'){const board=object(d.board),res=object(d.unplaced);p.b=Array.from({length:24},(_,i)=>{const v=board[JSON.stringify([Math.floor(i/8),...points[i%8]])];return v==='W'?1:v==='B'?2:v===null?0:bad()});p.side=d.turn==='W'?0:d.turn==='B'?1:bad();p.unplaced=[Number(res.W),Number(res.B)]}
 else{if(!Array.isArray(d.board))throw Error('Tauler incorrecte');p.b=d.board.slice();if(k==='go'){p.side=d.cur===1?0:d.cur===2?1:bad();p.passes=Number(d.passes)}else{p.side=d.side===1?0:d.side===-1?1:bad();if(k==='chess'){p.castle=Number(d.castle);p.ep=Number(d.ep);p.half=Number(d.half)}else if(k==='shogi'){const hands=object(d.hands);p.hands=['1','-1'].map(s=>[0,...Array.from({length:7},(_,i)=>Number(object(hands[s])[String(i+1)]))])}}}
 p.count=Number(d.move_count);return p
}
function bad():never{throw Error('Estat clàssic incompatible')}
function signature(p:Position){return JSON.stringify([p.b,p.side,p.unplaced,p.passes,p.castle,p.ep,p.half,p.hands,p.count])}
export function convertClassicSlot(raw:unknown,index:number):GameRecord|null{
 try{
 const slot=object(raw),k=slot.kind as BoardKind;if(!['morris','c4','chess','go','shogi'].includes(k)||!['local','bot'].includes(String(slot.mode))||!['easy','medium','hard','impossible'].includes(String(slot.difficulty)))return null;
 // The current native opponent always controls side 1. Preserve unsupported side selections in the original save.
 if(slot.mode==='bot'&&typeof slot.human_first!=='boolean')return null;
 const state=object(decode(slot.game));if(state.winner||state.draw)return null;
 if(k==='morris'){const rules=object(state.rules);if(rules.pieces!==7||rules.fly!==true||rules.diag!==false)return null}
 const stack=state.stack;if(!Array.isArray(stack)||stack.length>160||state.move_count!==stack.length)return null;
 const g=new Game(k,slot.mode as GameRecord['mode'],slot.difficulty as GameRecord['difficulty']);
 if(stack.length&&signature(g.position)!==signature(snapshot(k,object(stack[0]))))return null;
 for(let i=0;i<stack.length;i++){
  const target=snapshot(k,object(i+1<stack.length?stack[i+1]:state)),key=signature(target);
  const candidates=g.legal().filter(m=>{
   if(k==='c4')return typeof m==='number'&&target.b.some((v,j)=>j%7===m&&v!==g.position.b[j]);
   if(k==='go')return m===null?target.passes!==0:typeof m==='number'&&g.position.b[m]===0&&target.b[m]===g.position.side+1;
   if(!Array.isArray(m))return false;return target.b[Number(m[1])]!==g.position.b[Number(m[1])]
  });
  let found:Move|undefined;for(const m of candidates){const h=structuredClone(g.position);if(move(h,m)&&signature(h)===key){found=m;break}}
  if(found===undefined||!g.play(found)||g.record.finished)return null
 }
 if(signature(g.position)!==signature(snapshot(k,state)))return null;
 const date=String(slot.date??'').match(/^(\d{2})\/(\d{2})\/(\d{4}) (\d{2}):(\d{2})$/);
 g.record.date=date?date[3]+'-'+date[2]+'-'+date[1]+'T'+date[4]+':'+date[5]+':00.000Z':'2000-01-01T00:00:00.000Z';
 g.record.id='classic:'+index+':'+g.record.date+':'+k;if(slot.mode==='bot')g.record.humanSide=slot.human_first===false?1:0;g.record.assisted=slot.assisted===true;g.record.hinted=slot.hinted===true;return g.record
 }catch{return null}
}
