import type {GameRecord} from './types.js';
const KEY='ratlla_native_v1';
export interface Profile {points:number;records:GameRecord[];saved:GameRecord|null;sound:boolean;motion:boolean;legacyPoints:number|null}
function read(key:string):unknown{try{return JSON.parse(localStorage.getItem(key)??'null')}catch{return null}}
export function load():Profile{
 const old=read('jocs_de_taula_save_v1') as {points?:unknown}|null;
 const data=read(KEY) as Partial<Profile>|null;
 const legacyPoints=typeof old?.points==='number'&&Number.isFinite(old.points)?Math.max(0,Math.floor(old.points)):null;
 return {points:typeof data?.points==='number'&&Number.isFinite(data.points)?Math.max(0,Math.floor(data.points)):0,
 records:Array.isArray(data?.records)?data.records.slice(-100):[],saved:data?.saved??null,sound:data?.sound!==false,motion:data?.motion!==false,legacyPoints};
}
export function save(p:Profile):boolean{try{localStorage.setItem(KEY,JSON.stringify(p));return true}catch{return false}}
