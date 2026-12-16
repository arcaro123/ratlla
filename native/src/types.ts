export type BoardKind='morris'|'c4'|'chess'|'go'|'shogi'|'stratego'|'quoridor';
export type Move=number|null|Array<number|null>;
export type Side=0|1;
export type Difficulty='easy'|'medium'|'hard'|'impossible';
export interface Position {
 kind:BoardKind; side:Side; b:number[]; winner:Side|null; draw:boolean; count:number;
 history:Record<string,number>; unplaced?:number[]; passes?:number; castle?:number;
 ep?:number; half?:number; hands?:number[][]; revealed?:number[]; moved?:number[]; captured?:number[][]; walls?:number[][];
}
export interface GameRecord {kind:BoardKind; initial:Position; moves:Move[]; mode:'local'|'bot'|'practice'|'online'; difficulty:Difficulty; date:string; finished:boolean;id?:string;humanSide?:Side;assisted?:boolean;hinted?:boolean}
export const LABELS:Record<BoardKind,string>={morris:'Tres en ratlla',c4:'4 en ratlla',chess:'Escacs',go:'Go',shogi:'Shogi',stratego:'Stratego',quoridor:'Quoridor'};
export const KINDS:BoardKind[]=['morris','c4','chess','go','shogi','stratego','quoridor'];
// Online and existing editor still use the original server-supported games.
export const ONLINE_KINDS:BoardKind[]=KINDS.filter(k=>k!=='quoridor');
export const sameMove=(a:Move,b:Move)=>JSON.stringify(a)===JSON.stringify(b);
