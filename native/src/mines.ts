export const MINE_LEVELS={mine_easy:['Fàcil',8,10,20],mine_normal:['Normal',10,18,45],mine_hard:['Difícil',12,28,85],mine_classic:['Clàssic',10,18,55],mine_quick:['Ràpid',6,6,10],mine_treasure:['Tresors',10,16,60]} as const;
export type MineLevel=keyof typeof MINE_LEVELS;
export class MinesRun{
 readonly n:number;readonly total:number;readonly reward:number;
 mines=new Set<number>();opened=new Set<number>();flags=new Set<number>();robots=new Set<number>();rescued=new Set<number>();
 treasures=new Set<number>();collected=new Set<number>();radarOrigin:number|null=null;
 counts:number[]=[];started=false;seconds=0;moveCount=0;winner:'win'|'loss'|null=null;shield=false;shieldUsed=false;hit:number|null=null;
 notice='Tria qualsevol casella per començar';
 constructor(readonly level:MineLevel='mine_normal',private rng:()=>number=Math.random){[,this.n,this.total,this.reward]=MINE_LEVELS[level]}
 neighbors(i:number){const r=Math.floor(i/this.n),c=i%this.n,out:number[]=[];for(let rr=Math.max(0,r-1);rr<=Math.min(this.n-1,r+1);rr++)for(let cc=Math.max(0,c-1);cc<=Math.min(this.n-1,c+1);cc++)if(rr!==r||cc!==c)out.push(rr*this.n+cc);return out}
 private sample(a:number[],n:number){const b=[...a];for(let i=0;i<n;i++){const j=i+Math.floor(this.rng()*(b.length-i));[b[i],b[j]]=[b[j],b[i]]}return new Set(b.slice(0,n))}
 private generate(i:number){const safe=new Set([i,...this.neighbors(i)]),all=Array.from({length:this.n*this.n},(_,j)=>j);this.mines=this.sample(all.filter(j=>!safe.has(j)),this.total);
 this.counts=all.map(j=>this.neighbors(j).filter(k=>this.mines.has(k)).length);
 if(!['mine_classic','mine_treasure'].includes(this.level))this.robots=this.sample(all.filter(j=>!this.mines.has(j)&&j!==i),3);
 if(this.level==='mine_treasure')this.treasures=this.sample(all.filter(j=>!this.mines.has(j)&&!safe.has(j)),5);
 this.started=true;this.notice='Explora el tauler';}
 radar(){if(this.radarOrigin===null)return null;const p=this.radarOrigin,remaining=[...this.treasures].filter(j=>!this.collected.has(j));return remaining.length?Math.min(...remaining.map(j=>Math.abs(Math.floor(j/this.n)-Math.floor(p/this.n))+Math.abs(j%this.n-p%this.n))):null}
 valid(i:number){return Number.isInteger(i)&&i>=0&&i<this.n*this.n&&!this.winner}
 flag(i:number){if(!this.valid(i)||this.opened.has(i))return false;if(this.flags.has(i))this.flags.delete(i);else if(this.flags.size<this.total)this.flags.add(i);else{this.notice='Ja has col·locat totes les banderes';return false}this.moveCount++;return true}
 reveal(i:number):boolean{
 if(!this.valid(i)||this.flags.has(i))return false;if(!this.started)this.generate(i);
 if(this.opened.has(i)){if(this.level==='mine_treasure'){this.radarOrigin=i;return true}const ns=this.neighbors(i);if(this.counts[i]&&ns.filter(j=>this.flags.has(j)).length===this.counts[i])for(const j of ns){if(!this.opened.has(j)&&!this.flags.has(j))this.reveal(j);if(this.winner)break}return true}
 this.moveCount++;
 if(this.mines.has(i)){if(this.shield){this.shield=false;this.shieldUsed=true;if(this.flags.size>=this.total){const wrong=[...this.flags].find(j=>!this.mines.has(j));if(wrong!==undefined)this.flags.delete(wrong)}this.flags.add(i);this.notice='Escut utilitzat! Mina marcada.'}else{this.hit=i;this.winner='loss';this.notice='Partida finalitzada'}return true}
 if(this.level==='mine_treasure')this.radarOrigin=i;
 const todo=[i];while(todo.length){const j=todo.pop()!;if(this.opened.has(j)||this.flags.has(j)||this.mines.has(j))continue;this.opened.add(j);
 if(this.treasures.has(j)){this.collected.add(j);this.notice='Gemma trobada! '+this.collected.size+'/5'}
 if(this.robots.has(j)){this.rescued.add(j);this.notice='Robot rescatat! '+this.rescued.size+'/3';if(this.rescued.size===3&&!this.shieldUsed){this.shield=true;this.notice='Tres robots rescatats! Escut activat.'}}
 if(this.counts[j]===0)todo.push(...this.neighbors(j).filter(k=>!this.opened.has(k)&&!this.flags.has(k)))}
 if(this.level==='mine_treasure'?this.collected.size===5:this.opened.size===this.n*this.n-this.total){this.winner='win';if(this.level!=='mine_treasure')this.flags=new Set(this.mines);this.notice='Victòria!'}
 return true;
 }
 update(dt:number){if(this.started&&!this.winner)this.seconds+=Math.max(0,Math.min(.2,dt))}
}
