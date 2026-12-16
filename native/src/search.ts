import {legalMoves,move,tournamentBot} from './rules.js';
import {sameMove,type Position,type Move,type Difficulty,type Side} from './types.js';
const lines:number[][]=[];for(let q=0;q<24;q+=8)for(let t=0;t<8;t+=2)lines.push([q+t,q+(t+1)%8,q+(t+2)%8]);for(let t=1;t<8;t+=2)lines.push([t,t+8,t+16]);
const weights={chess:[0,100,320,330,500,900,0],shogi:[0,100,300,320,450,550,800,1000,0,550,550,550,550,1100,1250]};
export function evaluate(p:Position,side:Side):number{
 if(p.winner!==null)return p.winner===side?100000:-100000;if(p.draw)return 0;
 const own=side+1,opp=2-side,s=side===0?1:-1;
 if(p.kind==='morris'){let score=0;for(const l of lines){const a=l.filter(i=>p.b[i]===own).length,b=l.filter(i=>p.b[i]===opp).length;if(!b)score+=[0,3,32,100000][a];if(!a)score-=[0,3,35,100000][b]}return score}
 if(p.kind==='go'){
  let score=side===0?-7.5:7.5;const seen=new Set<number>();
  const adj=(i:number)=>[...(i%9?[i-1]:[]),...(i%9<8?[i+1]:[]),...(i>=9?[i-9]:[]),...(i<72?[i+9]:[])];
  for(let i=0;i<81;i++){const v=p.b[i];if(seen.has(i))continue;const stack=[i],lib=new Set<number>(),border=new Set<number>();seen.add(i);let count=0;while(stack.length){const j=stack.pop()!;count++;for(const k of adj(j)){if(p.b[k]===v&&!seen.has(k)){seen.add(k);stack.push(k)}else if(p.b[k]!==v){if(p.b[k])border.add(p.b[k]);else lib.add(k)}}}
   if(v)score+=(v===own?1:-1)*(count*2+Math.min(lib.size,6)*.35-(lib.size===1?count*1.6:0));else if(border.size===1)score+=([...border][0]===own?1:-1)*count*.7;
  }return score;
 }
 if(p.kind==='chess'||p.kind==='shogi'){const vals=weights[p.kind],n=p.kind==='chess'?8:9;let score=0;for(let i=0;i<p.b.length;i++){const v=p.b[i];if(!v)continue;const rank=Math.abs(v),center=n-1-Math.abs(i%n-(n-1)/2)-Math.abs(Math.floor(i/n)-(n-1)/2);score+=Math.sign(v)*s*((vals[rank]??0)+center*(rank===6&&p.kind==='chess'||rank===8?0:3))}
  if(p.kind==='shogi')for(let i=0;i<2;i++)for(let r=1;r<8;r++)score+=(i===side?1:-1)*(p.hands?.[i]?.[r]??0)*vals[r];return score;
 }return 0;
}
export function searchPosition(p:Position,difficulty:Difficulty,random=Math.random):Move|undefined{
 const legal=legalMoves(p);if(!legal.length)return undefined;
 const fallback=tournamentBot(p,random);if(difficulty==='easy'||difficulty==='medium')return fallback===undefined?legal[0]:fallback;
 const side=p.side,budget=difficulty==='impossible'?320:135,deadline=performance.now()+budget,width=difficulty==='impossible'?14:7,depthLimit=p.kind==='go'?2:difficulty==='impossible'?4:2;
 let expired=false;
 function children(g:Position,ms:Move[],cap:number){const out:{m:Move;h:Position;v:number}[]=[];for(const m of ms){if(performance.now()>deadline){expired=true;break}const h=structuredClone(g);if(!move(h,m))continue;out.push({m,h,v:evaluate(h,side)})}out.sort((a,b)=>g.side===side?b.v-a.v:a.v-b.v);return out.slice(0,cap)}
 function visit(g:Position,depth:number,alpha:number,beta:number):number{
  if(performance.now()>deadline){expired=true;return 0}if(depth===0||g.winner!==null||g.draw)return evaluate(g,side);
  const cs=children(g,legalMoves(g),width);if(expired)return 0;if(!cs.length)return evaluate(g,side);const max=g.side===side;let best=max?-Infinity:Infinity;
  for(const c of cs){const v=visit(c.h,depth-1,alpha,beta);if(expired)return 0;best=max?Math.max(best,v):Math.min(best,v);if(max)alpha=Math.max(alpha,best);else beta=Math.min(beta,best);if(alpha>=beta)break}return best
 }
 const ordered=fallback===undefined?legal:[fallback,...legal.filter(m=>!sameMove(m,fallback))];
 const root=children(p,ordered,width*2);if(!root.length)return fallback===undefined?legal[0]:fallback;if(root[0].v>=100000)return root[0].m;
 if(expired)return fallback===undefined?root[0].m:fallback;
 let best=root[0].m;
 for(let depth=2;depth<=depthLimit;depth++){let value=-Infinity,candidate=best;for(const c of root){const v=visit(c.h,depth-1,value,Infinity);if(expired)break;if(v>value){value=v;candidate=c.m}}if(expired)break;best=candidate;if(value>=100000)break}
 return best;
}
