import {quoridorChoose} from './quoridor.js';
import {searchPosition} from './search.js';
import {strategoChoose} from './stratego.js';
import {legalMoves,move,tournamentBot} from './rules.js';
import type {Position,Move,Difficulty} from './types.js';
export function choose(p:Position,difficulty:Difficulty,random=Math.random):Move|undefined{
  if(p.kind==='quoridor')return quoridorChoose(p,difficulty,random);
  const legal=legalMoves(p);if(!legal.length)return undefined;
  const sample=<T>(a:T[]):T=>a[Math.min(a.length-1,Math.floor(random()*a.length))];
  if(difficulty==='easy'&&random()<.45)return sample(legal);
  if(p.kind==='stratego')return strategoChoose(p,difficulty,random);
  if(p.kind!=='c4')return searchPosition(p,difficulty,random);
  const started=performance.now(),budget=difficulty==='impossible'?350:difficulty==='hard'?150:55;
  const side=p.side,order=[3,2,4,1,5,0,6];
  let expired=false;
  const evalBoard=(g:Position)=> {
    let v=0;
    for(let i=0;i<42;i++)if(g.b[i])v+=(g.b[i]===side+1?1:-1)*(4-Math.abs(i%7-3));
    for(let r=0;r<6;r++)for(let c=0;c<7;c++)for(const [dr,dc] of [[0,1],[1,0],[1,1],[1,-1]]){
      const rr=r+3*dr,cc=c+3*dc;if(rr>=6||cc<0||cc>=7)continue;
      let own=0,opp=0;
      for(let j=0;j<4;j++){const a=g.b[(r+dr*j)*7+c+dc*j];if(a===side+1)own++;else if(a)opp++}
      if(!opp)v+=[0,1,8,50,10000][own];if(!own)v-=[0,1,8,60,10000][opp];
    }
    return v;
  };
  function search(g:Position,depth:number,alpha:number,beta:number):number{
    if(g.winner!==null)return g.winner===side?100000+depth:-100000-depth;
    if(g.draw)return 0;
    if(performance.now()-started>budget){expired=true;return 0}
    if(!depth)return evalBoard(g);
    const max=g.side===side;let best=max?-Infinity:Infinity;
    for(const c of order){if(g.b[c])continue;const h=structuredClone(g);if(!move(h,c))continue;
      const v=search(h,depth-1,alpha,beta);if(expired)return 0;
      best=max?Math.max(best,v):Math.min(best,v);
      if(max)alpha=Math.max(alpha,best);else beta=Math.min(beta,best);
      if(alpha>=beta)break;
    }return best;
  }
  let best=legal[0];const maxDepth=difficulty==='impossible'?12:difficulty==='hard'?7:4;
  for(let depth=1;depth<=maxDepth;depth++){
    let score=-Infinity,candidate=best;
    for(const c of order){if(p.b[c])continue;const h=structuredClone(p);if(!move(h,c))continue;
      const v=search(h,depth-1,score,Infinity);
      if(expired)break;
      if(v>score){score=v;candidate=c}
    }
    if(expired)break;best=candidate;if(score>90000)break;
  }return best;
}
