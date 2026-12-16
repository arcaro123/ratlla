import {quoridorInitial,quoridorLegal,quoridorMove,quoridorChoose,quoridorValid} from './quoridor.js';
import {strategoInitial,strategoMove,strategoLegal,strategoChoose} from './stratego.js';
// Authoritative RATLLA rules. Independent of Corona Cega engine and storage.
"use strict";
const orth=[[1,0],[-1,0],[0,1],[0,-1]],diag=[[1,1],[1,-1],[-1,1],[-1,-1]],around=[...orth,...diag];
const knight=[[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]];
const range=n=>Array.from({length:n},(_,i)=>i);
const row=(i,n)=>Math.floor(i/n),col=(i,n)=>i%n;
const inside=(r,c,n)=>r>=0&&r<n&&c>=0&&c<n;
function dest(i,dr,dc,n){const r=row(i,n)+dr,c=col(i,n)+dc;return inside(r,c,n)?r*n+c:-1}
const neigh=(i,n)=>orth.map(([dr,dc])=>dest(i,dr,dc,n)).filter(i=>i>=0);
const key=b=>b.join(",");
const eq=(a,b)=>Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>x===b[i]);
const morrisLines=[];
for(let q=0;q<24;q+=8)for(let t=0;t<8;t+=2)morrisLines.push([q+t,q+(t+1)%8,q+(t+2)%8]);
for(let t=1;t<8;t+=2)morrisLines.push([t,t+8,t+16]);
const shProm={1:9,2:10,3:11,4:12,6:13,7:14};
const shBase={9:1,10:2,11:3,12:4,13:6,14:7};
function initial(kind){
 if(kind==='quoridor')return quoridorInitial();
 if(kind==='stratego')return strategoInitial();
 const g={kind,side:0,winner:null,draw:false,count:0,history:{}};
 if(kind==="c4")g.b=Array(42).fill(0);
 if(kind==="morris"){g.b=Array(24).fill(0);g.unplaced=[7,7]}
 if(kind==="go"){g.b=Array(81).fill(0);g.passes=0;g.history[key(g.b)]=1}
 if(kind==="chess"){g.b=[-4,-2,-3,-5,-6,-3,-2,-4,...Array(8).fill(-1),...Array(32).fill(0),...Array(8).fill(1),4,2,3,5,6,3,2,4];g.castle=15;g.ep=-1;g.half=0}
 if(kind==="shogi"){g.b=[-2,-3,-4,-5,-8,-5,-4,-3,-2,0,-7,0,0,0,0,0,-6,0,...Array(9).fill(-1),...Array(27).fill(0),...Array(9).fill(1),0,6,0,0,0,0,0,7,0,2,3,4,5,8,5,4,3,2];g.hands=[Array(8).fill(0),Array(8).fill(0)]}
 if(kind!=="go")g.history[positionKey(g)]=1;
 return g;
}
function positionKey(g){return JSON.stringify([g.b,g.side,g.unplaced,g.castle,g.ep,g.hands])}
function repetition(g,max){const k=positionKey(g);g.history[k]=(g.history[k]||0)+1;if(g.history[k]>=max)g.draw=true}
function c4(g,m){
 if(!Number.isInteger(m)||m<0||m>6)return false;
 const b=g.b,side=g.side+1;let r=5;
 while(r>=0&&b[r*7+m])r--;
 if(r<0)return false;b[r*7+m]=side;
 for(const [dr,dc] of [[1,0],[0,1],[1,1],[1,-1]]){
  let n=1;
  for(const sign of [-1,1])for(let t=1;t<4;t++){
   const rr=r+dr*sign*t,cc=m+dc*sign*t;
   if(rr<0||rr>=6||cc<0||cc>=7||b[rr*7+cc]!==side)break;n++;
  }
  if(n>=4)g.winner=g.side;
 }
 if(g.winner===null&&b.every(Boolean))g.draw=true;
 return true;
}
function morris(g,m){
 if(!Array.isArray(m)||m.length!==2)return false;
 const [f,t]=m,b=g.b,s=g.side+1;
 if(!Number.isInteger(t)||t<0||t>=24||b[t])return false;
 if(g.unplaced[g.side]){if(f!==null)return false;g.unplaced[g.side]--}
 else{if(!Number.isInteger(f)||f<0||f>=24||b[f]!==s)return false;b[f]=0}
 b[t]=s;
 if(morrisLines.some(l=>l.every(i=>b[i]===s)))g.winner=g.side;
 if(g.winner===null&&!b.includes(0))g.winner=g.side;
 return true;
}
function group(b,i){
 const seen=new Set([i]),libs=new Set(),stack=[i];
 for(let k=0;k<stack.length;k++)for(const n of neigh(stack[k],9)){
  if(!b[n])libs.add(n);else if(b[n]===b[i]&&!seen.has(n)){seen.add(n);stack.push(n)}
 }
 return [seen,libs];
}
function area(b){
 const seen=new Set(),out=[0,0];
 for(let i=0;i<81;i++)if(b[i])out[b[i]-1]++;
 else if(!seen.has(i)){
  const stack=[i],border=new Set();seen.add(i);
  for(let k=0;k<stack.length;k++)for(const j of neigh(stack[k],9)){
   if(b[j])border.add(b[j]);else if(!seen.has(j)){seen.add(j);stack.push(j)}
  }
  if(border.size===1)out[[...border][0]-1]+=stack.length;
 }
 return out;
}
function go(g,m){
 const s=g.side+1,b=g.b.slice();
 if(m===null)g.passes++;
 else{
  if(!Number.isInteger(m)||m<0||m>=81||b[m])return false;
  b[m]=s;
  for(const j of neigh(m,9))if(b[j]===3-s){const [grp,libs]=group(b,j);if(!libs.size)for(const p of grp)b[p]=0}
  if(!group(b,m)[1].size||g.history[key(b)])return false;
  g.b=b;g.history[key(b)]=1;g.passes=0;
 }
 if(g.passes>=2||g.count+1>=160){const [black,white]=area(g.b);g.winner=black>white+7.5?0:1}
 return true;
}
function slides(b,f,s,n,dirs){
 const out=[];
 for(const [dr,dc] of dirs)for(let t=1;;t++){
  const i=dest(f,dr*t,dc*t,n);if(i<0||b[i]*s>0)break;
  out.push(i);if(b[i])break;
 }
 return out;
}
function steps(b,f,s,n,dirs){
 return dirs.map(([dr,dc])=>dest(f,dr,dc,n)).filter(i=>i>=0&&b[i]*s<=0);
}
function chessAttack(b,i,s){
 if(i<0)return true;
 for(const f of range(64))if(b[f]*s>0){
  const a=Math.abs(b[f]),dr=row(i,8)-row(f,8),dc=col(i,8)-col(f,8);
  if(a===1&&dr===-s&&Math.abs(dc)===1)return true;
  if(a===2&&Math.abs(dr)*Math.abs(dc)===2)return true;
  if(a===6&&Math.max(Math.abs(dr),Math.abs(dc))===1)return true;
  if(a>=3&&a<=5){
   const straight=(!dr||!dc)&&!!(dr||dc),diagonal=Math.abs(dr)===Math.abs(dc)&&!!dr;
   if((a!==3&&straight)||(a!==4&&diagonal)){
    let blocked=false;
    for(let t=1;t<Math.max(Math.abs(dr),Math.abs(dc));t++)if(b[dest(f,Math.sign(dr)*t,Math.sign(dc)*t,8)]){blocked=true;break}
    if(!blocked)return true;
   }
  }
 }
 return false;
}
function chessPseudo(g){
 const b=g.b,s=g.side===0?1:-1,out=[];
 const add=(f,t,pr=0,fl=0)=>{if(t>=0&&Math.abs(b[t])!==6)out.push([f,t,pr,fl])};
 for(const f of range(64))if(b[f]*s>0){
  const a=Math.abs(b[f]);
  if(a===1){
   const promote=t=>{if(row(t,8)===(s===1?0:7))for(const p of [5,4,3,2])add(f,t,p);else add(f,t)};
   const t=dest(f,-s,0,8);
   if(t>=0&&!b[t]){promote(t);const z=dest(f,-2*s,0,8);if(row(f,8)===(s===1?6:1)&&!b[z])add(f,z,0,4)}
   for(const dc of [-1,1]){const z=dest(f,-s,dc,8);if(z>=0&&b[z]*s<0)promote(z);else if(z>=0&&z===g.ep)add(f,z,0,1)}
  }else if(a===2||a===6){
   for(const t of steps(b,f,s,8,a===2?knight:around))add(f,t);
   if(a===6&&f===(s===1?60:4)&&!chessAttack(b,f,-s)){
    const mask=s===1?1:4;
    if((g.castle&mask)&&!b[f+1]&&!b[f+2]&&b[f+3]===4*s&&!chessAttack(b,f+1,-s)&&!chessAttack(b,f+2,-s))add(f,f+2,0,2);
    if((g.castle&(mask*2))&&!b[f-1]&&!b[f-2]&&!b[f-3]&&b[f-4]===4*s&&!chessAttack(b,f-1,-s)&&!chessAttack(b,f-2,-s))add(f,f-2,0,3);
   }
  }else for(const t of slides(b,f,s,8,a===3?diag:a===4?orth:around))add(f,t);
 }
 return out;
}
const cmask={60:12,56:13,63:14,4:3,0:7,7:11};
function chessApply(g,m){
 const [f,t,pr,fl]=m,b=g.b.slice(),s=g.side===0?1:-1,p=b[f],cap=b[t]||fl===1;
 b[f]=0;b[t]=pr?pr*s:p;
 if(fl===1)b[t+8*s]=0;
 if(fl===2){b[f+1]=b[f+3];b[f+3]=0}
 if(fl===3){b[f-1]=b[f-4];b[f-4]=0}
 return {...g,b,side:1-g.side,castle:g.castle&(cmask[f]??15)&(cmask[t]??15),ep:fl===4?(f+t)>>1:-1,half:Math.abs(p)===1||cap?0:g.half+1};
}
function chessLegal(g){
 const s=g.side===0?1:-1;
 return chessPseudo(g).filter(m=>{const h=chessApply(g,m);return !chessAttack(h.b,h.b.indexOf(6*s),-s)});
}
function chess(g,m){
 if(!chessLegal(g).some(x=>eq(x,m)))return false;
 const h=chessApply(g,m);Object.assign(g,h);const s=g.side===0?1:-1;
 if(!chessLegal(g).length){if(chessAttack(g.b,g.b.indexOf(6*s),-s))g.winner=1-g.side;else g.draw=true}
 else{
  const pcs=g.b.map((p,i)=>[Math.abs(p),i]).filter(([p])=>p&&p!==6);
  if(g.half>=100||!pcs.length||(pcs.length===1&&[2,3].includes(pcs[0][0]))||(pcs.every(([p])=>p===3)&&new Set(pcs.map(([,i])=>(row(i,8)+col(i,8))%2)).size===1))g.draw=true;
  repetition(g,3);
 }
 return true;
}
const gold=[[-1,-1],[-1,0],[-1,1],[0,-1],[0,1],[1,0]];
function shTargets(b,f){
 const s=Math.sign(b[f]),a=Math.abs(b[f]);
 const move={1:[[-1,0]],2:[],3:[[-2,-1],[-2,1]],4:[...diag,[-1,0]],5:gold,6:[],7:[],8:around,9:gold,10:gold,11:gold,12:gold,13:orth,14:diag};
 const rays={2:[[-1,0]],6:diag,7:orth,13:diag,14:orth};
 const orient=d=>d.map(([r,c])=>[r*s,c]);
 return [...steps(b,f,s,9,orient(move[a]||[])),...slides(b,f,s,9,orient(rays[a]||[]))];
}
function shChecked(b,s){const king=b.indexOf(s*8);return king<0||b.some((p,f)=>p*s<0&&shTargets(b,f).includes(king))}
function shPseudo(g){
 const b=g.b,s=g.side===0?1:-1,out=[],rank=i=>s===1?row(i,9):8-row(i,9);
 for(const f of range(81))if(b[f]*s>0){
  const a=Math.abs(b[f]);
  for(const t of shTargets(b,f)){
   if(Math.abs(b[t])===8)continue;
   if(shProm[a]&&(rank(f)<3||rank(t)<3)){
    if(!([1,2].includes(a)&&rank(t)===0||a===3&&rank(t)<2))out.push([f,t,0]);
    out.push([f,t,shProm[a]]);
   }else out.push([f,t,0]);
  }
 }
 for(let a=1;a<8;a++)if(g.hands[g.side][a])for(const t of range(81)){
  if(b[t]||([1,2].includes(a)&&rank(t)===0)||a===3&&rank(t)<2)continue;
  if(a===1&&range(9).some(r=>b[r*9+col(t,9)]===s))continue;
  out.push([-a,t,0]);
 }
 return out;
}
function shApply(g,m){
 const [f,t,pr]=m,b=g.b.slice(),hands=g.hands.map(h=>h.slice()),s=g.side===0?1:-1,cap=b[t],p=f<0?-f*s:b[f];
 if(f<0)hands[g.side][-f]--;else b[f]=0;
 if(cap)hands[g.side][shBase[Math.abs(cap)]||Math.abs(cap)]++;
 b[t]=pr?pr*s:p;
 return {...g,b,hands,side:1-g.side};
}
function shLegal(g,checkDrop=true){
 const s=g.side===0?1:-1;
 return shPseudo(g).filter(m=>{const h=shApply(g,m);if(shChecked(h.b,s))return false;
  if(checkDrop&&m[0]===-1&&shTargets(h.b,m[1]).includes(h.b.indexOf(-s*8))&&!shLegal(h,false).length)return false;
  return true;
 });
}
function shogi(g,m){
 if(!shLegal(g).some(x=>eq(x,m)))return false;
 Object.assign(g,shApply(g,m));if(!shLegal(g).length)g.winner=1-g.side;else repetition(g,4);
 return true;
}
function move(g,m){
 if(g?.kind==='quoridor')return quoridorMove(g,m);
 if(!g||g.winner!==null||g.draw)return false;
 if(g.kind==='stratego')return strategoMove(g,m);
 const f={c4,morris,go,chess,shogi}[g.kind];if(!f||!f(g,m))return false;
 g.count++;
 if(g.kind!=="chess"&&g.kind!=="shogi")g.side=1-g.side;
 if(g.kind==="morris"&&g.winner===null){repetition(g,3);if(g.count>=120)g.draw=true}
 return true;
}
// Bounded tournament AI, based only on the current public game state.
function tournamentBot(g,random=Math.random){
 if(g?.kind==='quoridor')return quoridorChoose(g,'medium',random);
 if(!g||g.winner!==null||g.draw)return undefined;
 if(g.kind==='stratego')return strategoChoose(g,'medium',random);
 const side=g.side,s=side===0?1:-1;
 const pick=rows=>{
  if(!rows.length)return undefined;
  const best=Math.max(...rows.map(x=>x[1]));
  const ties=rows.filter(x=>x[1]===best);
  return ties[Math.min(ties.length-1,Math.floor(random()*ties.length))][0];
 };
 if(g.kind==="morris"){
  const empty=range(24).filter(i=>!g.b[i]),own=side+1,opp=2-side;
  const sources=g.unplaced[side]?[null]:range(24).filter(i=>g.b[i]===own);
  const rows=[];
  for(const f of sources)for(const t of empty){
   const b=g.b.slice();if(f!==null)b[f]=0;b[t]=own;
   const win=morrisLines.some(l=>l.every(i=>b[i]===own));
   const danger=morrisLines.filter(l=>l.filter(i=>b[i]===opp).length===2&&l.some(i=>!b[i])).length;
   const threats=morrisLines.filter(l=>l.filter(i=>b[i]===own).length===2&&l.some(i=>!b[i])).length;
   rows.push([[f,t],win?10000:-100*danger+8*threats+morrisLines.filter(l=>l.includes(t)).length]);
  }
  return pick(rows);
 }
 if(g.kind==="go"){
  const own=side+1,opp=2-side,enemyBefore=g.b.filter(x=>x===opp).length,rows=[];
  for(const i of range(81)){
   if(g.b[i])continue;
   const h={...g,history:{...g.history}};
   if(!go(h,i))continue;
   const [grp,libs]=group(h.b,i);
   const captured=enemyBefore-h.b.filter(x=>x===opp).length;
   const adjacent=neigh(i,9).filter(x=>g.b[x]===own).length;
   const score=12*captured+Math.min(5,libs.size)*2+Math.min(2,adjacent)*2+(libs.size===1?-15:0)+Math.min(row(i,9),col(i,9),8-row(i,9),8-col(i,9))*.3;
   rows.push([i,score]);
  }
  if(!rows.length)return null;
  if(g.passes&&g.count>50){const a=area(g.b);if(side===0?a[0]>a[1]+7.5:a[0]<=a[1]+7.5)return null}
  return pick(rows);
 }
 if(g.kind==="chess"||g.kind==="shogi"){
  const chessKind=g.kind==="chess",n=chessKind?8:9;
  const legal=chessKind?chessLegal:shLegal,apply=chessKind?chessApply:shApply;
  const values=chessKind?[0,100,320,330,500,900,0]:[0,100,300,320,450,550,800,1000,0,550,550,550,550,1100,1250];
  const value=p=>values[Math.abs(p)]||0;
  const material=h=>h.b.reduce((sum,p)=>sum+Math.sign(p)*s*value(p),0)+(chessKind?0:h.hands.reduce((sum,hand,i)=>sum+(i===side?1:-1)*hand.reduce((a,v,j)=>a+v*value(j),0),0));
  const centre=i=>n-1-Math.abs(row(i,n)-(n-1)/2)-Math.abs(col(i,n)-(n-1)/2);
  const choices=legal(g).map(m=>{
   const h=apply(g,m),f=m[0],t=m[1];
   const check=chessKind?chessAttack(h.b,h.b.indexOf(-s*6),s):shChecked(h.b,-s);
   return {m,h,check,score:material(h)+3*(centre(t)-(f<0?0:centre(f)))+(check?25:0)+(chessKind&&[2,3].includes(m[3])?35:0)};
  }).sort((a,b)=>b.score-a.score);
  // Examine a small shortlist; all candidate moves were legal before scoring.
  // Limit wall time on complex Shogi positions; no incomplete search is a proof.
  const started=performance.now(),rows=[];
  for(const c of choices.slice(0,6)){
   if(rows.length&&performance.now()-started>25)break;
   const replies=legal(c.h);
   if(!replies.length){if(c.check||!chessKind)return c.m;rows.push([c.m,0]);continue}
   let risk=0;
   for(const reply of replies){
    const target=c.h.b[reply[1]];
    const loss=value(target)+(chessKind&&reply[3]===1?100:0);
    risk=Math.max(risk,loss);
   }
   rows.push([c.m,c.score-risk*.85]);
  }
  return pick(rows);
 }
 return undefined;
}
// Browser adapter: enumerate using the very same authoritative rules.
function legalMoves(g){
 if(g.kind==='quoridor')return quoridorLegal(g);
 if(g.winner!==null||g.draw)return [];
 if(g.kind==="stratego")return strategoLegal(g);
 if(g.kind==="chess")return chessLegal(g);
 if(g.kind==="shogi")return shLegal(g);
 if(g.kind==="c4")return range(7).filter(c=>!g.b[c]);
 if(g.kind==="go")return [null,...range(81).filter(i=>!g.b[i]&&go({...g,history:{...g.history}},i))];
 if(g.kind==="morris"){
  const empty=range(24).filter(i=>!g.b[i]);
  return (g.unplaced[g.side]?[null]:range(24).filter(i=>g.b[i]===g.side+1)).flatMap(f=>empty.map(t=>[f,t]));
 }
 return [];
}
export {initial,move,legalMoves,tournamentBot};

export function validateDraft(g){
 if(g.kind==='quoridor'&&!quoridorValid(g))return 'Posició de Quoridor incorrecta.';
 if(g.kind==='go'&&g.b.some((v,i)=>v&&!group(g.b,i)[1].size))return 'Hi ha grups sense llibertats.';
 if(g.kind==='chess'&&chessAttack(g.b,g.b.indexOf(g.side===0?-6:6),g.side===0?1:-1))return 'El rei del color que no juga està en escac.';
 if(g.kind==='shogi'&&shChecked(g.b,g.side===0?-1:1))return 'El rei del color que no juga està en escac.';
 return null;
}
