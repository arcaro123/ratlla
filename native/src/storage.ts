import {quoridorValid} from './quoridor.js';
import {economy,type Economy} from './economy.js';
import {parseLegacy,mergeLegacy,type LegacySummary} from './legacy.js';
import {KINDS,type GameRecord} from './types.js';
import {Game} from './engine.js';
import {convertClassicSlot} from './legacy-games.js';
const KEY='ratlla_native_v1',OLD='jocs_de_taula_save_v1';
export interface Profile extends Economy {records:GameRecord[];saved:GameRecord|null;sound:boolean;motion:boolean;volume:number;legacyPoints:number|null;coachUnlocked:boolean;legacyImported:boolean;legacySlots:unknown[];legacyLocalGames:number;slots:(GameRecord|null)[];settled:string[]}
function read(key:string):unknown{try{return JSON.parse(localStorage.getItem(key)??'null')}catch{return null}}
export function legacyProfile(){return parseLegacy(read(OLD))}
const id=(r:GameRecord)=>r.id??r.kind+':'+r.date+':'+JSON.stringify(r.initial.b);
export function validRecord(raw:unknown,finished?:boolean):GameRecord|null{
 try{const r=raw as GameRecord;if(!r||!KINDS.includes(r.kind)||!['local','bot'].includes(r.mode)||!['easy','medium','hard','impossible'].includes(r.difficulty)||typeof r.date!=='string'||!Number.isFinite(Date.parse(r.date))||!r.initial||!Array.isArray(r.initial.b)||!Array.isArray(r.moves)||r.moves.length>1000)return null;
 const sizes={morris:24,c4:42,chess:64,go:81,shogi:81,stratego:100,quoridor:81},limits={morris:2,c4:2,chess:6,go:2,shogi:14,stratego:12,quoridor:2};
 if(r.initial.b.length!==sizes[r.kind]||r.initial.b.some(v=>!Number.isInteger(v)||Math.abs(v)>limits[r.kind])||r.initial.side!==0&&r.initial.side!==1)return null;
 if(r.kind==='quoridor'&&!quoridorValid(r.initial))return null;
 const g=Game.restore(r);if(finished!==undefined&&g.record.finished!==finished)return null;return g.record
 }catch{return null}
}
export function normalizeProfile(raw:unknown,old:LegacySummary|null=null):Profile{
 const data=raw&&typeof raw==='object'?raw as Partial<Profile>:null;
 const records=(Array.isArray(data?.records)?data.records.slice(-100):[]).map(r=>validRecord(r,true)).filter((r):r is GameRecord=>!!r);
 return {...economy(data),records,saved:validRecord(data?.saved,false),sound:data?.sound!==false,motion:data?.motion!==false,volume:typeof data?.volume==='number'&&Number.isFinite(data.volume)?Math.max(0,Math.min(100,data.volume)):60,legacyPoints:old?.economy.points??null,coachUnlocked:data?.coachUnlocked===true,legacyImported:data?.legacyImported===true,legacySlots:Array.isArray(data?.legacySlots)?data.legacySlots.slice(0,10):[],legacyLocalGames:typeof data?.legacyLocalGames==='number'&&Number.isSafeInteger(data.legacyLocalGames)?Math.max(0,data.legacyLocalGames):0,slots:Array.from({length:10},(_,i)=>validRecord(data?.slots?.[i],false)),settled:[...new Set([...(Array.isArray(data?.settled)?data.settled.filter(x=>typeof x==='string'):[]),...records.map(id)])]}
}
export function load():Profile{return normalizeProfile(read(KEY),legacyProfile())}
export function save(p:Profile):boolean{try{localStorage.setItem(KEY,JSON.stringify(p));return true}catch{return false}}
export function importClassic(p:Profile,old:LegacySummary):boolean{
 if(p.legacyImported)return false;mergeLegacy(p,old.economy);p.legacyImported=true;p.legacySlots=structuredClone(old.slots);p.legacyLocalGames=old.localGames;p.sound=old.sound;p.motion=old.motion;p.volume=old.volume;return true
}
export function recoverClassicSlot(p:Profile,index:number):boolean{if(!Number.isInteger(index)||index<0||index>=10||!p.legacySlots[index])return false;const record=convertClassicSlot(p.legacySlots[index],index);if(!record||p.settled.includes(id(record))||p.slots.some(s=>s&&id(s)===id(record)))return false;const target=p.slots[index]===null?index:p.slots.findIndex(s=>s===null);if(target<0||!storeSlot(p,target,record))return false;p.legacySlots[index]=null;return true}
export function storeSlot(p:Profile,index:number,r:GameRecord):boolean{if(!Number.isInteger(index)||index<0||index>=10)return false;const valid=validRecord(r,false);if(!valid||p.settled.includes(id(valid)))return false;p.slots[index]=structuredClone(valid);return true}
export function settle(p:Profile,r:GameRecord):boolean{
 const key=id(r);if(p.settled.includes(key))return false;p.settled.push(key);
 p.slots=p.slots.map(s=>s&&id(s)===key?null:s);if(p.saved&&id(p.saved)===key)p.saved=null;return true
}
export function clearSlot(p:Profile,index:number){if(Number.isInteger(index)&&index>=0&&index<10)p.slots[index]=null}
