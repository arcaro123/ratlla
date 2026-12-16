import {initial,move,legalMoves} from './rules.js';
import {sameMove,type BoardKind,type Position,type Move,type GameRecord,type Difficulty} from './types.js';
export class Game {
  position:Position;
  record:GameRecord;
  private snapshots:Position[]=[];
  constructor(kind:BoardKind,mode:GameRecord['mode']='local',difficulty:Difficulty='medium',start?:Position){
    this.position=structuredClone(start??initial(kind));
    this.record={kind,initial:structuredClone(this.position),moves:[],mode,difficulty,date:new Date().toISOString(),finished:false,id:globalThis.crypto?.randomUUID?.()??Math.random().toString(36).slice(2)+'-'+Date.now()};
  }
  legal():Move[]{return legalMoves(this.position)}
  play(m:Move):boolean{
    if(!this.legal().some(x=>sameMove(x,m)))return false;
    const before=structuredClone(this.position);
    if(!move(this.position,m)){this.position=before;return false}
    this.snapshots.push(before);this.record.moves.push(structuredClone(m));
    this.record.finished=this.position.winner!==null||this.position.draw;
    return true;
  }
  undo():boolean{
    const previous=this.snapshots.pop();if(!previous)return false;
    this.position=previous;this.record.moves.pop();this.record.finished=false;return true;
  }
  static restore(r:GameRecord):Game{
    if(!r||!Array.isArray(r.moves)||r.moves.length>1000||r.initial.kind!==r.kind)throw Error('Partida no vàlida');
    const g=new Game(r.kind,r.mode,r.difficulty,r.initial);
    for(const m of r.moves)if(!g.play(m))throw Error('Historial no vàlid');
    g.record.date=r.date;if(r.id)g.record.id=r.id;else delete g.record.id;if(r.humanSide===0||r.humanSide===1)g.record.humanSide=r.humanSide;if(r.assisted)g.record.assisted=true;if(r.hinted)g.record.hinted=true;return g;
  }
}
export {initial,legalMoves,move};
