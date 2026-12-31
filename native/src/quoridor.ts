export type Player=0|1;
export type Wall={r:number;c:number;dir:'h'|'v'};
export type Action={cell:number}|{wall:Wall};
export type QState={pawns:[number,number];remaining:[number,number];walls:Wall[];turn:Player;winner:Player|null};
export const initial=():QState=>({pawns:[76,4],remaining:[10,10],walls:[],turn:0,winner:null});
const directions=[[1,0],[-1,0],[0,1],[0,-1]];
const valid=(r:number,c:number)=>r>=0&&r<9&&c>=0&&c<9;
const other=(p:Player):Player=>p===0?1:0;
const goal=(p:Player,i:number)=>Math.floor(i/9)===(p===0?0:8);
function neighbor(i:number,dr:number,dc:number){const r=Math.floor(i/9)+dr,c=i%9+dc;return valid(r,c)?r*9+c:-1}
// The four uncovered exits of a square fit in one byte.
const edgesFrom=Array.from({length:81},(_,i)=>directions.map(([dr,dc])=>neighbor(i,dr,dc)));
const openBoard=Uint8Array.from(edgesFrom,ns=>ns.reduce((mask,b,d)=>b<0?mask:mask|(1<<d),0));
function addWall(edges:Uint8Array,w:Wall){
 const a=w.r*9+w.c;
 if(w.dir==='h'){edges[a]&=14;edges[a+1]&=14;edges[a+9]&=13;edges[a+10]&=13}
 else{edges[a]&=11;edges[a+9]&=11;edges[a+1]&=7;edges[a+10]&=7}
}
function boardEdges(walls:Wall[]){const e=openBoard.slice();for(const w of walls)addWall(e,w);return e}
export function blocked(s:QState,a:number,b:number){
 if(!edgesFrom[a])return true;
 const dir=edgesFrom[a].indexOf(b);
 return b<0||dir<0||!(boardEdges(s.walls)[a]&(1<<dir));
}
function pathDistance(edges:Uint8Array,p:Player,from:number){
 if(goal(p,from))return 0;
 const queue=new Uint8Array(81),depth=new Int8Array(81).fill(-1);
 let write=1;queue[0]=from;depth[from]=0;
 const low=p===0?0:72,high=low+9;
 for(let read=0;read<write;read++){
  const a=queue[read],ns=edgesFrom[a],next=depth[a]+1,mask=edges[a];
  for(let d=0;d<4;d++)if(mask&(1<<d)){
   const n=ns[d];if(depth[n]>=0)continue;
   if(n>=low&&n<high)return next;
   depth[n]=next;queue[write++]=n;
  }
 }
 return Infinity;
}
export function distance(s:QState,p:Player,from=s.pawns[p]){return pathDistance(boardEdges(s.walls),p,from)}
function pawnMoves(s:QState,p:Player,edges:Uint8Array){
 if(s.winner!==null)return [];
 const result=new Set<number>(),a=s.pawns[p],opp=s.pawns[other(p)],mask=edges[a];
 for(let d=0;d<4;d++)if(mask&(1<<d)){
  const b=edgesFrom[a][d];
  if(b!==opp){result.add(b);continue}
  const jumpMask=edges[b];
  if(jumpMask&(1<<d)){result.add(edgesFrom[b][d]);continue}
  for(let i=d<2?2:0;i<(d<2?4:2);i++)if(jumpMask&(1<<i))result.add(edgesFrom[b][i]);
 }
 return [...result];
}
export function moves(s:QState,p=s.turn){return pawnMoves(s,p,boardEdges(s.walls))}
function wallFits(s:QState,w:Wall){
 return s.winner===null&&s.remaining[s.turn]>0&&Number.isInteger(w.r)&&Number.isInteger(w.c)&&w.r>=0&&w.r<8&&w.c>=0&&w.c<8&&(w.dir==='h'||w.dir==='v')&&!s.walls.some(v=>v.dir===w.dir?(w.dir==='h'?v.r===w.r&&Math.abs(v.c-w.c)<=1:v.c===w.c&&Math.abs(v.r-w.r)<=1):v.r===w.r&&v.c===w.c);
}
export function canWall(s:QState,w:Wall){
 if(!wallFits(s,w))return false;
 const edges=boardEdges(s.walls);addWall(edges,w);
 return Number.isFinite(pathDistance(edges,0,s.pawns[0]))&&Number.isFinite(pathDistance(edges,1,s.pawns[1]));
}
export function play(s:QState,a:Action):QState|null{if(s.winner!==null)return null;const p=s.turn,n:QState={...s,pawns:[...s.pawns],remaining:[...s.remaining],walls:[...s.walls]};if('cell'in a){if(!moves(s).includes(a.cell))return null;n.pawns[p]=a.cell;if(goal(p,a.cell))n.winner=p}else{if(!canWall(s,a.wall))return null;n.walls.push({...a.wall});n.remaining[p]--}n.turn=other(p);return n}
export type QDifficulty='easy'|'medium'|'hard';
const wallOptions:Wall[]=Array.from({length:128},(_,i)=>({r:Math.floor(i/16),c:Math.floor(i/2)%8,dir:i%2?'v':'h'}));
const WIN=10000;
type Candidate={action:Action;next:QState;score:number};
function afterPawn(s:QState,cell:number):QState{
 const p=s.turn,pawns:[number,number]=[...s.pawns];pawns[p]=cell;
 return {...s,pawns,turn:other(p),winner:goal(p,cell)?p:null};
}
function afterWall(s:QState,w:Wall):QState{
 const remaining:[number,number]=[...s.remaining];remaining[s.turn]--;
 return {...s,remaining,walls:[...s.walls,{...w}],turn:other(s.turn)};
}
function evaluate(s:QState,p:Player,edges:Uint8Array,d0:number,d1:number){
 const o=other(p),dist=[d0,d1];
 if(s.winner!==null)return s.winner===p?WIN:-WIN;
 // A winning jump counts even when the ordinary path is two squares long.
 if(pawnMoves(s,s.turn,edges).some(cell=>goal(s.turn,cell)))return s.turn===p?WIN-1:1-WIN;
 const advantage=dist[o]-dist[p],stock=s.remaining[p]-s.remaining[o];
 const wallValue=dist[p]<=2&&dist[o]<=2?.24:.72;
 return advantage+wallValue*stock+(s.turn===p?.18:-.18)
     +.018*(Math.abs(s.pawns[o]%9-4)-Math.abs(s.pawns[p]%9-4));
}
function candidates(s:QState,p:Player,wallCount:number):Candidate[]{
 const edges=boardEdges(s.walls),options=pawnMoves(s,s.turn,edges);
 const won=options.find(cell=>goal(s.turn,cell));
 if(won!==undefined)return [{action:{cell:won},next:afterPawn(s,won),score:s.turn===p?WIN:-WIN}];
 const d0=pathDistance(edges,0,s.pawns[0]),d1=pathDistance(edges,1,s.pawns[1]);
 const result=options.map(cell=>{
  const next=afterPawn(s,cell);
  return {action:{cell},next,score:evaluate(next,p,edges,s.turn===0?pathDistance(edges,0,cell):d0,s.turn===1?pathDistance(edges,1,cell):d1)};
 });
 const walls:Candidate[]=[];
 if(s.remaining[s.turn]>0)for(const wall of wallOptions){
  if(!wallFits(s,wall))continue;
  const e=edges.slice();addWall(e,wall);
  const a=pathDistance(e,0,s.pawns[0]),b=pathDistance(e,1,s.pawns[1]);
  if(!Number.isFinite(a)||!Number.isFinite(b))continue;
  const next=afterWall(s,wall);
  walls.push({action:{wall:{...wall}},next,score:evaluate(next,p,e,a,b)});
 }
 const priority=(a:Candidate,b:Candidate)=>(a.score-b.score)*(s.turn===p?-1:1);
 walls.sort(priority);
 return [...result,...walls.slice(0,wallCount)].sort(priority);
}
function lookAhead(s:QState,p:Player,depth:number,ply:number,alpha:number,beta:number):number{
 if(s.winner!==null)return s.winner===p?WIN-ply:ply-WIN;
 const choices=candidates(s,p,depth>1?5:3),max=s.turn===p;
 if(depth===1)return choices.length?choices[0].score:0;
 let best=max?-Infinity:Infinity;
 for(const {next} of choices){
  const value=lookAhead(next,p,depth-1,ply+1,alpha,beta);
  if(max){best=Math.max(best,value);alpha=Math.max(alpha,best)}
  else{best=Math.min(best,value);beta=Math.min(beta,best)}
  if(beta<=alpha)break;
 }
 return Number.isFinite(best)?best:0;
}
export function bot(s:QState,level:QDifficulty,random=Math.random):Action|null{
 const p=s.turn,options=moves(s);if(s.winner!==null)return null;
 const winning=options.find(i=>goal(p,i));if(winning!==undefined)return {cell:winning};
 if(level==='easy'){
  if(!options.length){const wall=wallOptions.find(w=>canWall(s,w));return wall?{wall:{...wall}}:null}
  const edges=boardEdges(s.walls);
  return {cell:random()<.25?options[Math.floor(random()*options.length)]:options.map(cell=>({cell,d:pathDistance(edges,p,cell)})).sort((a,b)=>a.d-b.d)[0].cell};
 }
 const choices=candidates(s,p,9);
 if(!choices.length)return null;
 if(level==='medium'){
  // Keep the normal rival direct: pick a wall only if its immediate benefit
  // is clearly better than advancing. Hard compares the follow-up turns.
  const advance=choices.find(c=>'cell' in c.action);
  return advance&&choices[0].score-advance.score<=.75?advance.action:choices[0].action;
 }
 let best=choices[0].action,value=-Infinity;
 for(const option of choices){
  const score=lookAhead(option.next,p,2,1,value,Infinity);
  if(score>value){best=option.action;value=score}
 }
 return best;
}
