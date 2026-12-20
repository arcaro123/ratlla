export const DINO_MODES={endless:['Infinit',0],sprint:['Sprint',60],expedition:['Expedició',120]} as const;
export type DinoMode=keyof typeof DINO_MODES;
export const SKINS=[['Verd clàssic',0,'#487e5c'],['Ambre',200,'#c07638'],['Glacial',500,'#4a93b8'],['Obsidiana',1000,'#5a5175'],['Maragda',1800,'#23a47b'],['Daurat',3000,'#cda43e']] as const;
export const BIOMES=['Sabana','Canyó','Nit estrellada','Selva','Glacera','Volcà','Desert','Vall'];
export const GROUND=550,X=125,W=700,STEP=1/60;
export const canDuckUnder=(kind:string)=>kind==='bird'||kind==='drone';
const HAZARDS={cactus:[26,57],double_cactus:[56,64],rock:[43,28],barrel:[34,34],bird:[56,25],jeep:[96,49],orb:[25,25],log:[68,26],highbird:[55,25],tumble:[38,38],arch:[82,36],crystal:[35,47],drone:[47,24]} as const;
type HazardKind=keyof typeof HAZARDS;
export interface Hazard {kind:HazardKind;x:number;y:number;w:number;h:number;vx:number;warn:number;passed:boolean;lane:boolean}
export interface Pickup {kind:'coin'|'shield'|'magnet'|'double';x:number;y:number}
export interface Platform{x:number;y:number;w:number;springUsed:boolean;visited:boolean}
export interface Cave{x:number;w:number}
type Rect={x:number;y:number;w:number;h:number};
const overlaps=(a:Rect,b:Rect)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
export class DinoRun{
 y=GROUND;vy=0;airborne=false;duck=false;duckTimer=0;started=false;paused=false;finished=false;complete=false;
 frames=0;seconds=0;distance=0;speed=5.8;score=0;coins=0;bonus=0;combo=0;comboTimer=0;maxCombo=0;cleared=0;waves=0;
 shield=false;invuln=0;magnet=0;double=0;spawnCD=65;accum=0;upperEntries=0;caveRuns=0;
 hazards:Hazard[]=[];pickups:Pickup[]=[];platforms:Platform[]=[];caves:Cave[]=[];tasks:string[]=[];
 notice='Prem salt per començar';hit='';lastKind='';
 constructor(readonly mode:DinoMode='endless',private rng:()=>number=Math.random){}
 get biome(){return BIOMES[Math.floor(this.seconds/15)%BIOMES.length]}
 get crouching(){return (this.duck||this.duckTimer>0)&&this.y>=GROUND-.5}
 get reward(){return Math.floor(this.seconds/5)+Math.floor(this.coins/3)+this.tasks.length*3+(this.complete?10:0)}
 rect():Rect{const h=this.crouching?29:57;return {x:X,y:this.y-h,w:54,h}}
 private spring(){return this.platforms.find(p=>!p.springUsed&&p.x-160<=X+27&&X+27<=p.x-50)}
 private launch(p:Platform){p.springUsed=true;this.vy=-24;this.airborne=true;this.notice='Trampolí!'}
 jump(){if(this.finished||this.paused)return;this.started=true;this.duck=false;this.duckTimer=0;if(!this.airborne&&this.vy===0){const p=this.spring();if(p&&this.y>=GROUND-.5)this.launch(p);else{this.vy=-15.6;this.airborne=true}}}
 crouch(touch=false){if(this.finished||this.paused)return;this.started=true;if(touch)this.duckTimer=55;else this.duck=true;if(this.y<GROUND-1)this.vy=Math.max(this.vy,10)}
 pause(){if(!this.finished){this.paused=!this.paused;this.duck=false;this.duckTimer=0;this.accum=0}}
 private hazard(kind:HazardKind,x:number,floor=GROUND,lane=false){
 const [w,h]=HAZARDS[kind];let y=floor-h;if(canDuckUnder(kind))y=floor-56;if(kind==='highbird')y=floor-150;
 this.hazards.push({kind,x,y,w,h,vx:kind==='orb'?7.5:-this.speed,warn:kind==='orb'?55:0,passed:false,lane})
 }
 private coinsAt(x:number,y:number,n=3){for(let i=0;i<n;i++)this.pickups.push({kind:'coin',x:x+i*32,y:y-(i%3===1?10:0)})}
 spawn(){
 this.waves++;
 if(this.seconds>=18&&(this.waves+1)%9===0){const x=W+120,w=this.seconds>=45?2000:1450;this.caves.push({x,w});this.caveRuns++;
 for(const [kind,off] of [['rock',420],['barrel',790],['cactus',1170],...(w>1600?[['log',1540]]:[])] as [HazardKind,number][])this.hazard(kind,x+off,GROUND,true);
 for(const off of [250,640,1030,...(w>1600?[1410]:[])])this.coinsAt(x+off,GROUND-108);this.notice='Entres a la cova';return}
 if(this.seconds>=8&&this.waves%5===0){const x=W+185,y=GROUND-215,w=this.seconds>=24&&this.rng()<.55?2450:1550;
 this.platforms.push({x,y,w,springUsed:false,visited:false});this.hazard('cactus',x+380,GROUND,true);this.hazard('cactus',x+1000,y,true);
 if(w>1600){this.hazard('rock',x+1350,GROUND,true);this.hazard('rock',x+1880,y,true)}
 const n=w>1600?16:10;for(let i=0;i<n;i++){const off=85+i*(w-170)/(n-1);if(Math.abs(off-1000)>75&&Math.abs(off-1880)>75)this.pickups.push({kind:'coin',x:x+off,y:y-29})}
 this.pickups.push({kind:this.waves%10===5?'shield':'magnet',x:x-45,y:GROUND-30});if(this.waves%6===0)this.pickups.push({kind:'double',x:x-85,y:GROUND-30});
 this.notice='Tria el carril superior o el terra';return}
 let choices:HazardKind[]=['cactus','rock','barrel','log'];if(this.seconds>=8)choices.push('double_cactus','bird','highbird');if(this.seconds>=16)choices.push('jeep','orb');if(this.seconds>=10)choices.push('tumble','crystal');if(this.seconds>=20)choices.push('arch','drone');
 choices=choices.filter(k=>k!==this.lastKind);const kind=choices[Math.floor(this.rng()*choices.length)];this.lastKind=kind;
 this.hazard(kind,kind==='orb'?-HAZARDS.orb[0]-16:W+12);
 if(kind!=='orb')this.coinsAt(W-12,GROUND-(kind==='highbird'?17:112));
 if(this.waves%5===0)this.pickups.push({kind:this.waves%10===5?'shield':'magnet',x:W+155,y:GROUND-30});
 if(this.waves%6===0)this.pickups.push({kind:'double',x:W+180,y:GROUND-30});
 }
 step(){
 if(this.finished||this.paused||!this.started)return;
 this.frames++;this.seconds=this.frames/60;this.speed=5.8+Math.min(8.4,this.distance/18*.018+this.seconds*.06);this.distance+=this.speed;
 for(const key of ['duckTimer','invuln','magnet','double','comboTimer'] as const)this[key]=Math.max(0,this[key]-1);
 if(!this.comboTimer)this.combo=0;
 if(!this.platforms.length&&!this.caves.length&&!this.hazards.some(h=>!h.passed)&&--this.spawnCD<=0){this.spawn();this.spawnCD=Math.max(18,49-Math.floor(this.seconds*.35))}
 for(const p of this.platforms)p.x-=this.speed;for(const c of this.caves)c.x-=this.speed;
 this.platforms=this.platforms.filter(p=>p.x+p.w>X-20);this.caves=this.caves.filter(c=>c.x+c.w>-60);
 const oldY=this.y;this.vy+=.83;this.y+=this.vy;let floor=GROUND;
 if(this.vy>=0)for(const p of this.platforms)if(p.x<=X+27&&X+27<p.x+p.w&&oldY<=p.y+.1&&this.y>=p.y)floor=Math.min(floor,p.y);
 if(this.y>=floor){this.y=floor;this.vy=0;this.airborne=false;if(floor<GROUND){const p=this.platforms.find(p=>p.y===floor&&p.x<=X+27&&X+27<p.x+p.w);if(p&&!p.visited){p.visited=true;this.upperEntries++;this.bonus+=50;this.notice='Carril superior!'}}else if(oldY<GROUND-.5){const p=this.spring();if(p)this.launch(p)}}else if(this.vy!==0)this.airborne=true;
 const pr=this.rect(),hitbox={x:pr.x+6,y:pr.y+4,w:pr.w-12,h:pr.h-8};
 for(const h of this.hazards){if(h.warn>0){h.warn--;continue}if(h.kind!=='orb')h.vx=-this.speed;h.x+=h.vx;
 if(h.kind==='orb')h.y=GROUND-h.h-Math.abs(Math.sin(this.frames*.12))*7;
 if(!h.passed&&!this.invuln&&overlaps(hitbox,{x:h.x+2.5,y:h.y+2.5,w:h.w-5,h:h.h-5})){
 if(this.shield){this.shield=false;this.invuln=75;this.combo=0;h.passed=true;h.x=-1000;h.vx=-this.speed;this.notice='Escut utilitzat!';continue}
 this.finished=true;this.hit=h.kind;this.notice='Cursa finalitzada';break}
 if(!h.passed&&(h.vx<0?h.x+h.w<X-16:h.x>X+72)){h.passed=true;this.cleared++}}
 this.hazards=this.hazards.filter(h=>h.vx<0?h.x+h.w>-35:h.x<W+35);
 this.pickups=this.pickups.filter(p=>{p.x-=this.speed;if(this.magnet&&p.kind==='coin'&&Math.abs(p.x-(pr.x+pr.w/2))<115){p.x+=(pr.x+pr.w/2-p.x)*.15;p.y+=(pr.y+pr.h/2-p.y)*.18}
 if(!this.finished&&overlaps({x:hitbox.x-7,y:hitbox.y-7,w:hitbox.w+14,h:hitbox.h+14},{x:p.x-11,y:p.y-11,w:22,h:22})){
 if(p.kind==='coin'){this.coins++;this.combo++;this.comboTimer=420;this.maxCombo=Math.max(this.combo,this.maxCombo);if(this.double)this.bonus+=20;if(this.combo%5===0)this.bonus+=50}
 else if(p.kind==='shield'){this.shield=true;this.notice='Escut activat'}
 else if(p.kind==='magnet'){this.magnet=480;this.notice='Imant · 8 s'}else{this.double=480;this.notice='Monedes x2 · 8 s'}return false}
 return p.x>-30});
 if(!this.finished){for(const [key,value,target] of [['temps',this.seconds,30],['coins',this.coins,12],['cleared',this.cleared,8]] as const)if(value>=target&&!this.tasks.includes(key)){this.tasks.push(key);this.bonus+=100;this.notice='Repte completat! +100'}
 const limit=DINO_MODES[this.mode][1];if(limit&&this.seconds>=limit){this.complete=true;this.finished=true;this.bonus+=250;this.notice='Objectiu completat'}}
 this.score=Math.floor(this.frames/6)+this.coins*20+this.bonus;
 }
 update(dt:number){if(!this.started||this.paused||this.finished)return;this.accum+=Math.max(0,Math.min(.15,dt));while(this.accum+1e-9>=STEP&&!this.finished){this.accum-=STEP;this.step()}}
}
