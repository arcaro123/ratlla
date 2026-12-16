const N=9, SIZE=81, ANCHORS=64;
const directions=[[-1,0],[1,0],[0,-1],[0,1]];
const row=i=>Math.floor(i/N),col=i=>i%N;
const inside=(r,c)=>r>=0&&r<N&&c>=0&&c<N;
const at=(i,dr,dc)=>inside(row(i)+dr,col(i)+dc)?i+dr*N+dc:-1;
export function quoridorInitial(){
 const b=Array(SIZE).fill(0);b[76]=1;b[4]=2;
 return {kind:'quoridor',side:0,b,winner:null,draw:false,count:0,history:{},walls:[[],[]],unplaced:[10,10]};
}
function edge(a,b){return Math.min(a,b)*SIZE+Math.max(a,b)}
function edges(walls){
 const set=new Set();
 for(let o=0;o<2;o++)for(const a of walls[o]){
  const r=Math.floor(a/8),c=a%8,i=r*N+c;
  if(o===0){set.add(edge(i,i+N));set.add(edge(i+1,i+1+N))}
  else{set.add(edge(i,i+1));set.add(edge(i+N,i+N+1))}
 }return set
}
function neighbors(i,e){return directions.map(([r,c])=>at(i,r,c)).filter(j=>j>=0&&!e.has(edge(i,j)))}
function path(p,s,e=edges(p.walls)){
 const start=p.b.indexOf(s+1),goal=s===0?0:8;if(start<0)return Infinity;
 const seen=new Int16Array(SIZE).fill(-1),q=[start];seen[start]=0;
 for(let k=0;k<q.length;k++){const i=q[k];if(row(i)===goal)return seen[i];for(const j of neighbors(i,e))if(seen[j]===-1){seen[j]=seen[i]+1;q.push(j)}}
 return Infinity
}
export function quoridorDistance(p,s){return path(p,s)}
export function quoridorPawn(p,s=p.side,e=edges(p.walls)){
 const i=p.b.indexOf(s+1),opp=p.b.indexOf(2-s),out=new Set();
 if(i<0||opp<0)return [];
 for(const [dr,dc] of directions){const j=at(i,dr,dc);if(j<0||e.has(edge(i,j)))continue;
  if(j!==opp){out.add(j);continue}
  const jump=at(j,dr,dc);if(jump>=0&&!e.has(edge(j,jump))){out.add(jump);continue}
  for(const [rr,cc] of directions){if(rr===dr&&cc===dc||rr===-dr&&cc===-dc)continue;const d=at(j,rr,cc);if(d>=0&&!e.has(edge(j,d)))out.add(d)}
 }return [...out]
}
function geometry(w,o,a){
 if(!Number.isInteger(a)||a<0||a>=ANCHORS||!Number.isInteger(o)||o<0||o>1)return false;
 if(w[1-o].includes(a)||w[o].includes(a))return false;
 const r=Math.floor(a/8),c=a%8;
 return o===0?!(c>0&&w[o].includes(a-1)||c<7&&w[o].includes(a+1)):!(r>0&&w[o].includes(a-8)||r<7&&w[o].includes(a+8))
}
export function quoridorWall(p,o,a){
 if(!(p.unplaced?.[p.side]>0)||!geometry(p.walls,o,a))return false;
 const w=p.walls.map(x=>x.slice());w[o].push(a);const e=edges(w);
 return Number.isFinite(path(p,0,e))&&Number.isFinite(path(p,1,e))
}
export function quoridorLegal(p){
 if(p.winner!==null||p.draw)return [];
 const ms=quoridorPawn(p);
 if(p.unplaced[p.side]>0)for(let o=0;o<2;o++)for(let a=0;a<ANCHORS;a++)if(quoridorWall(p,o,a))ms.push([-1-o,a]);
 return ms
}
export function quoridorMove(p,m){
 if(p.winner!==null||p.draw)return false;
 if(typeof m==='number'){
  if(!quoridorPawn(p).includes(m))return false;
  p.b[p.b.indexOf(p.side+1)]=0;p.b[m]=p.side+1;
  if(row(m)===(p.side===0?0:8))p.winner=p.side
 }else{
  if(!Array.isArray(m)||m.length!==2||![-1,-2].includes(m[0]))return false;
  const o=-1-m[0],a=m[1];if(!quoridorWall(p,o,a))return false;
  p.walls[o].push(a);p.unplaced[p.side]--
 }
 p.count++;p.side=1-p.side;if(p.count>=1000&&p.winner===null)p.draw=true;return true
}
export function quoridorValid(p){
 if(!Array.isArray(p.b)||p.b.length!==SIZE||p.b.some(x=>![0,1,2].includes(x))||p.b.filter(x=>x===1).length!==1||p.b.filter(x=>x===2).length!==1)return false;
 if(!Array.isArray(p.walls)||p.walls.length!==2||!p.walls.every(Array.isArray)||!Array.isArray(p.unplaced)||p.unplaced.length!==2||p.unplaced.some(x=>!Number.isInteger(x)||x<0||x>10))return false;
 if(p.walls[0].length+p.walls[1].length!==20-p.unplaced[0]-p.unplaced[1])return false;
 const w=[[],[]];for(let o=0;o<2;o++)for(const a of p.walls[o]){if(!geometry(w,o,a))return false;w[o].push(a)}
 return Number.isFinite(path(p,0))&&Number.isFinite(path(p,1))
}
export function quoridorChoose(p,difficulty,random=Math.random){
 const legal=quoridorLegal(p);if(!legal.length)return undefined;
 const side=p.side,other=1-side;
 const evaluate=g=>g.winner!==null?(g.winner===side?10000:-10000):(path(g,other)-path(g,side))*10+(g.unplaced[side]-g.unplaced[other])*1.8;
 const apply=(g,m)=>{const h=structuredClone(g);return quoridorMove(h,m)?h:null};
 const pawn=legal.filter(m=>typeof m==='number'),win=pawn.find(m=>row(m)===(side===0?0:8));if(win!==undefined)return win;
 if(difficulty==='easy'&&random()<.7)return pawn[Math.floor(random()*pawn.length)]??legal[0];
 const ranked=legal.map(m=>{const h=apply(p,m);return {m,h,v:h?evaluate(h)+(typeof m==='number'?1:0):-Infinity}}).sort((a,b)=>b.v-a.v);
 if(difficulty==='easy'||difficulty==='medium')return ranked[0].m;
 const deadline=performance.now()+(difficulty==='impossible'?320:140);let best=ranked[0].m,bestScore=-Infinity;
 for(const {m,h,v} of ranked.slice(0,difficulty==='impossible'?12:5)){
  if(performance.now()>deadline)break;
  let worst=Infinity,complete=true;
  const replies=quoridorLegal(h);
  for(const reply of replies){if(performance.now()>deadline){complete=false;break}const r=apply(h,reply);if(r)worst=Math.min(worst,evaluate(r));if(worst<=bestScore)break}
  if(complete){const score=worst===Infinity?v:worst+v*.08;if(score>bestScore){bestScore=score;best=m}}
 }return best
}
