import type { BoardKind, Move, Position } from './types.js';
export function initial(kind: BoardKind): Position;
export function move(position: Position, move: Move): boolean;
export function legalMoves(position: Position): Move[];
export function tournamentBot(position: Position, random?:()=>number): Move | undefined;

export function validateDraft(g:Position):string|null;
