import {economy,LEVELS,refreshAchievements,type Economy} from './economy.js';
import {KINDS,type GameRecord} from './types.js';
export interface LegacySummary {economy:Economy;sound:boolean;motion:boolean;volume:number;slots:unknown[];localGames:number}
const obj=(x:unknown):Record<string,unknown>=>x!==null&&typeof x==='object'&&!Array.isArray(x)?x as Record<string,unknown>:{};
const n=(x:unknown)=>typeof x==='number'&&Number.isFinite(x)?Math.max(0,Math.floor(x)):0;
export function parseLegacy(raw:unknown):LegacySummary|null{
 const r=obj(raw);if(typeof r.points!=='number'||!Number.isFinite(r.points))return null;
 const records=obj(r.records),results:Economy['results']={};let localGames=0;
 for(const k of KINDS){const row=obj(records[k]);for(const d of LEVELS){const a=row[d];if(Array.isArray(a)&&a.length===3)results[k+':'+d]=[n(a[0]),n(a[1]),n(a[2])]}const l=row.local;if(Array.isArray(l))localGames+=l.reduce((s,v)=>s+n(v),0)}
 const a=obj(r.dino_profile),m=obj(r.mine_profile),prefs=obj(r.preferences_v7);
 const e=economy({points:n(r.points),owned:obj(r.owned) as Economy['owned'],equipped:{...obj(r.equipped),backgrounds:obj(r.backgrounds).menu} as Economy['equipped'],items:obj(r.items) as Economy['items'],results,streaks:obj(r.streaks) as Economy['streaks'],bestStreaks:obj(r.best_streaks) as Economy['bestStreaks'],cleanWins:n(r.clean_wins),achievements:Array.isArray(r.achievements)?r.achievements.filter(x=>typeof x==='string'):[],arcade:{runs:n(a.runs),coins:n(a.coins),time:n(a.time),sprint:n(a.sprint),expedition:n(a.expedition),best:n(r.dino_best),mines:obj(m.wins) as Record<string,number>}});
 return {economy:e,sound:prefs.sound!==false,motion:prefs.motion!==false,volume:typeof prefs.volume==='number'?Math.min(100,n(prefs.volume)):60,slots:Array.isArray(r.slots)?r.slots.slice(0,10):[],localGames}
}
export function mergeLegacy(p:Economy,old:Economy){
 p.points+=old.points;
 for(const key of Object.keys(p.owned) as (keyof Economy['owned'])[]){p.owned[key]=[...new Set([...p.owned[key],...old.owned[key]])];if(old.equipped[key]!==undefined)p.equipped[key]=old.equipped[key]}
 for(const key of ['hints','undos','double'] as const)p.items[key]=Math.min(99,p.items[key]+old.items[key]);
 for(const key of Object.keys(p.results)){const a=p.results[key],b=old.results[key]??[0,0,0];p.results[key]=[a[0]+b[0],a[1]+b[1],a[2]+b[2]];p.bestStreaks[key]=Math.max(p.bestStreaks[key]??0,old.bestStreaks[key]??0);if(!a.some(Boolean))p.streaks[key]=old.streaks[key]??0}
 p.cleanWins+=old.cleanWins;p.achievements=[...new Set([...p.achievements,...old.achievements])];
 for(const key of ['runs','coins','sprint','expedition'] as const)p.arcade[key]+=old.arcade[key];
 for(const key of ['time','best'] as const)p.arcade[key]=Math.max(p.arcade[key],old.arcade[key]);
 for(const key of Object.keys(old.arcade.mines))p.arcade.mines[key]=(p.arcade.mines[key]??0)+old.arcade.mines[key];
 refreshAchievements(p)
}
