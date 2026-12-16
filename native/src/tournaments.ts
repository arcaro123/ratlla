import {ONLINE_KINDS,type BoardKind} from './types.js';
import {validCode,type Session} from './online.js';
export type Format='league'|'knockout';
export interface TournamentConfig {format:Format;count:number;games:BoardKind[];clockMinutes:number;botCount:number}
export interface TournamentSession {tournament:string;tournamentToken:string}
export interface Participant {name:string;ready:boolean;bot:boolean}
export interface Match {id:number;a:number;b:number;kind:BoardKind;round:number;result:null|{winner:number|null;draw:boolean;reason:string};attempt:number;active:boolean}
export interface Ranking {id:number;name:string;played:number;wins:number;draws:number;losses:number;points:number}
export interface Tournament {code:string;format:Format;count:number;games:BoardKind[];clockMinutes:number;status:'lobby'|'playing'|'finished';round:number;seat:number;players:Participant[];matches:Match[];ranking:Ranking[];champion:number|number[]|null}
export const validTournamentCode=(s:string)=>/^[0-9A-F]{8}$/.test(s);
export function validateConfig(c:TournamentConfig):string|null{
 if(c.format!=='league'&&c.format!=='knockout')return 'Format incorrecte.';
 if(!Number.isInteger(c.count)||c.count<2||c.count>8||c.format==='knockout'&&![2,4,8].includes(c.count))return 'Nombre de participants incorrecte.';
 if(!Array.isArray(c.games)||!c.games.length||c.games.length>6||new Set(c.games).size!==c.games.length||c.games.some(k=>!ONLINE_KINDS.includes(k)))return 'Tria almenys un joc sense duplicats.';
 if(![0,5,10,20].includes(c.clockMinutes))return 'Rellotge incorrecte.';
 if(!Number.isInteger(c.botCount)||c.botCount<0||c.botCount>=c.count)return 'Nombre de bots incorrecte.';
 return null
}
const KEY='ratlla_native_tournament_v1';
export function readTournament():TournamentSession|null{try{const p=JSON.parse(sessionStorage.getItem(KEY)??'null');return p&&validTournamentCode(p.tournament)&&/^[a-f0-9]{48}$/.test(p.tournamentToken)?p:null}catch{return null}}
export function saveTournament(p:TournamentSession|null){try{if(p)sessionStorage.setItem(KEY,JSON.stringify(p));else sessionStorage.removeItem(KEY)}catch{}}
export function eligible(t:Tournament,m:Match){return t.status==='playing'&&!m.result&&(m.a===t.seat||m.b===t.seat)&&!t.matches.some(x=>x.id!==m.id&&x.active&&!x.result&&[x.a,x.b].some(i=>i===m.a||i===m.b))}
export function champions(t:Tournament){const ids=Array.isArray(t.champion)?t.champion:t.champion===null?[]:[t.champion];return ids.map(i=>t.players[i]?.name??'Jugador')}
export function matchSession(raw:unknown):Session{
 const m=raw as Partial<Session>|null;if(!m||typeof m.code!=='string'||!validCode(m.code)||typeof m.token!=='string'||! /^[a-f0-9]{48}$/.test(m.token)||!m.kind||!ONLINE_KINDS.includes(m.kind))throw Error('Sessió de partida incorrecta.');
 return {code:m.code,token:m.token,kind:m.kind}
}
