import {CATALOG,DEFAULTS,EXTRAS,type CosmeticTab,type Cosmetic,type Pack} from './catalog.js';
import {KINDS,type BoardKind,type Difficulty,type GameRecord,type Position} from './types.js';
export const LEVELS:Difficulty[]=['easy','medium','hard','impossible'];
export const POINTS={easy:10,medium:30,hard:100,impossible:300};
export const HINT_COST={easy:5,medium:15,hard:50,impossible:150,local:5};
export const UNDO_COST={easy:2,medium:5,hard:15,impossible:40,local:2};
export const UNLOCK_POINTS=2000;
export type Stock='hints'|'undos'|'double';
export type Result=[number,number,number];
export interface Economy{points:number;owned:Record<CosmeticTab,string[]>;equipped:Record<CosmeticTab,string>;items:Record<Stock,number>;results:Record<string,Result>;streaks:Record<string,number>;bestStreaks:Record<string,number>;cleanWins:number;achievements:string[];arcade:{runs:number;coins:number;time:number;sprint:number;expedition:number;best:number;mines:Record<string,number>};}
const num=(v:unknown,cap=Number.MAX_SAFE_INTEGER)=>typeof v==='number'&&Number.isFinite(v)?Math.max(0,Math.min(cap,Math.floor(v))):0;
export function economy(raw:Partial<Economy>|null=null):Economy{
 const owned={} as Economy['owned'],equipped={} as Economy['equipped'];
 for(const tab of Object.keys(DEFAULTS) as CosmeticTab[]){const ids=CATALOG.filter(c=>c.tab===tab).map(c=>c.id);const list=raw?.owned?.[tab];owned[tab]=[...new Set([DEFAULTS[tab],...(Array.isArray(list)?list.filter(x=>ids.includes(x)):[])])];const eq=raw?.equipped?.[tab];equipped[tab]=eq&&owned[tab].includes(eq)?eq:DEFAULTS[tab]}
 const results:Economy['results']={},streaks:Economy['streaks']={},bestStreaks:Economy['bestStreaks']={};
 for(const k of [...KINDS,'quoridor'])for(const d of LEVELS){const key=k+':'+d,r=raw?.results?.[key];results[key]=[num(r?.[0]),num(r?.[1]),num(r?.[2])];streaks[key]=num(raw?.streaks?.[key]);bestStreaks[key]=Math.max(streaks[key],num(raw?.bestStreaks?.[key]))}
 const a=raw?.arcade;
 return {points:num(raw?.points),owned,equipped,items:{hints:num(raw?.items?.hints,99),undos:num(raw?.items?.undos,99),double:num(raw?.items?.double,99)},results,streaks,bestStreaks,cleanWins:num(raw?.cleanWins),achievements:Array.isArray(raw?.achievements)?[...new Set(raw.achievements.filter(x=>typeof x==='string'))]:[],arcade:{runs:num(a?.runs),coins:num(a?.coins),time:num(a?.time),sprint:num(a?.sprint),expedition:num(a?.expedition),best:num(a?.best),mines:Object.fromEntries(['mine_easy','mine_normal','mine_hard','mine_classic','mine_quick','mine_treasure'].map(k=>[k,num(a?.mines?.[k])]))}}
}
export const totalWins=(p:Economy)=>Object.values(p.results).reduce((s,r)=>s+r[0],0);
export const unlocked=(p:Economy,d:Difficulty)=>d!=='impossible'||p.points>=UNLOCK_POINTS;
export function cost(r:GameRecord,stock:'hints'|'undos'){return r.mode==='practice'?0:(stock==='hints'?HINT_COST:UNDO_COST)[r.mode==='local'?'local':r.difficulty]}
export function canAssist(p:Economy,r:GameRecord,stock:'hints'|'undos'){return r.mode==='practice'||r.mode!=='online'&&(p.items[stock]>0||p.points>=cost(r,stock))}
export function assist(p:Economy,r:GameRecord,stock:'hints'|'undos'){if(!canAssist(p,r,stock))return false;if(r.mode==='practice')return true;if(p.items[stock]>0)p.items[stock]--;else p.points-=cost(r,stock);r.assisted=true;if(stock==='hints')r.hinted=true;return true}
export function reward(p:Economy,r:GameRecord,pos:Position){
 if(r.mode!=='bot'||!r.finished||(!pos.draw&&pos.winner===null))return 0;
 const key=r.kind+':'+r.difficulty,rec=p.results[key]??(p.results[key]=[0,0,0]),win=pos.winner===(r.humanSide??0),draw=pos.draw;
 rec[win?0:draw?2:1]++;
 let earned=win?POINTS[r.difficulty]:draw?Math.max(1,Math.floor(POINTS[r.difficulty]/5)):0;
 if(earned){if(r.hinted)earned=1;else if(r.assisted)earned=Math.max(1,Math.floor(earned/2))}
 if(win){if(p.items.double>0){p.items.double--;earned*=2}if(!r.assisted&&!r.hinted)p.cleanWins++;p.streaks[key]=(p.streaks[key]??0)+1;p.bestStreaks[key]=Math.max(p.bestStreaks[key]??0,p.streaks[key])}else p.streaks[key]=0;
 p.points+=earned;refreshAchievements(p);return earned;
}
export function requirement(p:Economy,item:Cosmetic){const r=item.requirement;if(!r)return '';if('wins'in r)return totalWins(p)>=r.wins?'':'Cal guanyar '+r.wins+' partides contra bots.';return KINDS.some(k=>LEVELS.slice(LEVELS.indexOf(r.level)).some(d=>(p.results[k+':'+d]?.[0]??0)>0))?'':'Cal guanyar al nivell '+r.level+' o superior.'}
export function buy(p:Economy,item:Cosmetic,day=localDay()){if(!p.owned[item.tab].includes(item.id)){const why=requirement(p,item);if(why)return why;const price=itemPrice(p,item,day);if(p.points<price)return 'Punts insuficients.';p.points-=price;p.owned[item.tab].push(item.id)}p.equipped[item.tab]=item.id;refreshAchievements(p);return ''}
export function buyExtra(p:Economy,id:string){const item=EXTRAS.find(x=>x.id===id);if(!item)return 'Article desconegut.';if(p.points<item.price)return 'Punts insuficients.';if(p.items[item.field]+item.amount>99)return 'Estoc màxim: 99.';p.points-=item.price;p.items[item.field]+=item.amount;return ''}
export interface Achievement{id:string;name:string;value:number;target:number;secret?:boolean}
export function achievements(p:Economy):Achievement[]{
 const a:Achievement[]=[];const add=(id:string,name:string,value:number,target=1,secret=false)=>a.push({id,name,value,target,secret});
 for(const d of LEVELS){add('win:'+d,'Vencedor '+d,Math.max(...KINDS.map(k=>p.results[k+':'+d]?.[0]??0)));for(const n of [3,5,10])add('streak:'+d+':'+n,'Ratxa '+d+' · '+n,Math.max(...KINDS.map(k=>p.bestStreaks[k+':'+d]??0)),n)}
 for(const k of KINDS)add('game:'+k,'Mestre de '+k,LEVELS.reduce((n,d)=>n+(p.results[k+':'+d]?.[0]??0),0));
 add('wins25','Veterà',totalWins(p),25);add('clean10','Sense ajuda',p.cleanWins,10);
 add('secret1','Cinc camins',KINDS.filter(k=>k!=='stratego'&&(p.results[k+':impossible']?.[0]??0)>0).length,5,true);
 add('secret2','Ment de ferro',Math.max(...KINDS.map(k=>p.bestStreaks[k+':impossible']??0)),7,true);
 add('secret3','La col·lecció',Number(CATALOG.filter(c=>['boards','pieces','marks','fx'].includes(c.tab)).every(c=>p.owned[c.tab].includes(c.id))),1,true);
 const v=p.arcade;add('dino:first','Primeres petjades',v.runs);add('dino:time','Explorador',v.time,45);add('dino:sprint','Contra el rellotge',v.sprint);add('dino:expedition','Gran expedició',v.expedition);add('dino:coins','Col·leccionista',v.coins,100);add('dino:gold','Llegenda prehistòrica',v.best,3000);add('mines:first','Primer rescat',Object.values(v.mines).reduce((a,b)=>a+b,0));add('mines:hard','Ment precisa',v.mines.mine_hard??0);add('mines:treasure','Caçador de tresors',v.mines.mine_treasure??0);return a;
}
export function refreshAchievements(p:Economy){for(const a of achievements(p))if(a.value>=a.target&&!p.achievements.includes(a.id))p.achievements.push(a.id)}

export function localDay(date=new Date()){return [date.getFullYear(),String(date.getMonth()+1).padStart(2,'0'),String(date.getDate()).padStart(2,'0')].join('-')}
export function dailyDeal(day=localDay()){const pool=CATALOG.filter(c=>c.tab!=='backgrounds'&&c.price>0);let hash=2166136261;for(const c of day){hash=Math.imul(hash^c.charCodeAt(0),16777619)>>>0}return pool[hash%pool.length]}
export function itemPrice(p:Economy,item:Cosmetic,day=localDay()){if(p.owned[item.tab].includes(item.id))return 0;const deal=dailyDeal(day);return deal?.tab===item.tab&&deal.id===item.id?Math.max(5,Math.round(item.price*.7/5)*5):item.price}
export function packItems(pack:Pack){return pack.items.map(([tab,id])=>{const c=CATALOG.find(x=>x.tab===tab&&x.id===id);if(!c)throw Error('Article de pack desconegut');return c})}
export function packPrice(p:Economy,pack:Pack){return Math.round(packItems(pack).filter(c=>!p.owned[c.tab].includes(c.id)).reduce((n,c)=>n+c.price,0)*(1-pack.discount)/5)*5}
export function packRequirement(p:Economy,pack:Pack){return packItems(pack).filter(c=>!p.owned[c.tab].includes(c.id)).map(c=>requirement(p,c)).find(Boolean)??''}
export function buyPack(p:Economy,pack:Pack){const why=packRequirement(p,pack);if(why)return why;const price=packPrice(p,pack);if(p.points<price)return 'Punts insuficients.';p.points-=price;for(const c of packItems(pack)){if(!p.owned[c.tab].includes(c.id))p.owned[c.tab].push(c.id);p.equipped[c.tab]=c.id}refreshAchievements(p);return ''}
