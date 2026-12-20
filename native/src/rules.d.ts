import type { BoardKind, Move, Position } from './types.js';
export function initial(kind: BoardKind): Position;
export function move(position: Position, move: Move): boolean;
export function legalMoves(position: Position): Move[];
export function tournamentBot(position: Position, random?:()=>number): Move | undefined;

export function validateDraft(g:Position):string|null;

export const GO_MAX_MOVES:160;
export const GO_KOMI:7.5;
export function goSummary(g:Position):{black:number;white:number;komi:number;whiteTotal:number;reason:'passes'|'limit'|null};
