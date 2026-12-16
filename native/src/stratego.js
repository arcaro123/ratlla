// Stratego board rules ported from ratlla_stratego.py. Signed rank+1 encoding.
export const lakes=new Set([42,43,46,47,52,53,56,57]);
const counts=[1,1,8,5,4,4,4,3,2,1,1,6],dirs=[[1,0],[-1,0],[0,1],[0,-1]];
const rank=p=>Math.abs(p)-1;
const sign=s=>s===0?1:-1;
const dist=(a,b)=>Math.abs(Math.floor(a/10)-Math.floor(b/10))+Math.abs(a%10-b%10);
const key=g=>JSON.stringify([g.side,g.b]);
function shuffle(a,rng){for(let i=a.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
export function deploy(g,side,rng=Math.random){
 const s=sign(side),cells=Array.from({length:40},(_,i)=>i+(side===0?60:0)),back=side===0?90:0;
 const columns=[0,1,3,6,8,9],flag=back+columns[Math.floor(rng()*columns.length)];
 for(const i of cells)g.b[i]=0;
 g.b[flag]=s;
 const near=shuffle(cells.filter(i=>dist(i,flag)===1),rng).slice(0,2);
 for(const i of near)g.b[i]=12*s;
 const remaining=counts.flatMap((n,r)=>Array(n-(r===0?1:r===11?near.length:0)).fill(r+1));
 shuffle(remaining,rng);for(const i of cells)if(!g.b[i])g.b[i]=s*remaining.pop();
}
export function strategoInitial(rng=Math.random){
 const g={kind:'stratego',side:0,b:Array(100).fill(0),winner:null,draw:false,count:0,history:{},revealed:[],moved:[],captured:[Array(12).fill(0),Array(12).fill(0)]};
 deploy(g,0,rng);deploy(g,1,rng);g.history[key(g)]=1;return g;
}
export function strategoLegal(g){
 if(g.winner!==null||g.draw)return [];
 const s=sign(g.side),out=[];
 for(let f=0;f<100;f++){const p=g.b[f];if(p*s<=0||[0,11].includes(rank(p)))continue;
 for(const [dr,dc] of dirs)for(let k=1;k<=(rank(p)===2?9:1);k++){
 const r=Math.floor(f/10)+dr*k,c=f%10+dc*k;if(r<0||r>=10||c<0||c>=10)break;
 const t=r*10+c;if(lakes.has(t)||g.b[t]*s>0)break;out.push([f,t]);if(g.b[t])break;
 }}return out;
}
export function combat(a,b){if(b===0)return 1;if(b===11)return a===3?1:-1;if(a===1&&b===10)return 1;return Math.sign(a-b)}
export function strategoMove(g,m){
 if(!Array.isArray(m)||!strategoLegal(g).some(x=>x[0]===m[0]&&x[1]===m[1]&&m.length===2))return false;
 const [f,t]=m,p=g.b[f],q=g.b[t],s=g.side,known=g.revealed.includes(f),revealed=new Set(g.revealed),moved=new Set(g.moved);
 g.b[f]=0;revealed.delete(f);moved.delete(f);
 if(q){const result=combat(rank(p),rank(q));
 if(result>=0){g.captured[1-s][rank(q)]++;g.b[t]=0;revealed.delete(t);moved.delete(t)}
 if(result<=0)g.captured[s][rank(p)]++;
 if(result>0){g.b[t]=p;revealed.add(t);moved.add(t);if(rank(q)===0)g.winner=s}
 if(result<0)revealed.add(t);
 }else{g.b[t]=p;moved.add(t);if(known||dist(f,t)>1)revealed.add(t)}
 g.revealed=[...revealed];g.moved=[...moved];g.side=1-s;g.count++;
 if(g.winner===null&&!strategoLegal(g).length)g.winner=s;
 const k=key(g);g.history[k]=(g.history[k]||0)+1;
 if(g.winner===null&&(g.history[k]>=3||g.count>=600))g.draw=true;
 return true;
}
export function strategoChoose(g,level,random=Math.random){
 const legal=strategoLegal(g);if(!legal.length)return undefined;
 const s=sign(g.side),enemies=[],remaining=counts.map((n,r)=>Math.max(0,n-g.captured[1-g.side][r]));
 let flag=-1;
 for(let i=0;i<100;i++){if(g.b[i]*s<0){enemies.push(i);if(g.revealed.includes(i))remaining[rank(g.b[i])]=Math.max(0,remaining[rank(g.b[i])]-1)}else if(g.b[i]===s)flag=i}
 const value=r=>r===0?12:r===11?4:1+r*.6;
 const outcome=(a,b)=>combat(a,b)>0?(b===0?15:value(b)+2):combat(a,b)===0?value(b)-value(a):-value(a)-2;
 const estimate=(a,t)=>{if(g.revealed.includes(t))return rank(g.b[t])===0?1000:outcome(a,rank(g.b[t]));
 let sum=0,total=0;for(let r=0;r<12;r++){if(g.moved.includes(t)&&(r===0||r===11))continue;sum+=remaining[r]*outcome(a,r);total+=remaining[r]}return sum/(total||1)};
 let best=legal[0],bestScore=-Infinity;
 for(const [f,t] of legal){const a=rank(g.b[f]);let score=s*(Math.floor(f/10)-Math.floor(t/10))*.25+.06*(4.5-Math.abs(t%10-4.5));
 if(enemies.length)score+=.45*(Math.min(...enemies.map(e=>dist(f,e)))-Math.min(...enemies.map(e=>dist(t,e))));
 if(g.b[t]*s<0)score+=estimate(a,t)*(level==='easy'?.85:1.3);
 if(level==='hard'||level==='impossible'){for(const e of enemies)if(e!==t&&dist(e,t)===1){if(g.revealed.includes(e)){const r=rank(g.b[e]);if(r!==0&&r!==11&&combat(r,a)>=0)score-=value(a)*.75}else score-=value(a)*.15}
 if(flag>=0&&enemies.some(e=>dist(e,flag)<=3))score+=.35*(dist(f,flag)-dist(t,flag))}
 score+=random()*({easy:1.3,medium:.55,hard:.18,impossible:.02}[level]??.55);
 if(score>bestScore){bestScore=score;best=[f,t]}
 }return best;
}
