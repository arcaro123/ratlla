import test from 'node:test';
import assert from 'node:assert/strict';
import {Game} from '../.test-build/engine.js';
import {lesson,missed,winningMoves,defenseMoves,stage,focus,grade,emptySkill} from '../.test-build/coach.js';
for(const kind of ['morris','c4'])for(const goal of ['win','defend'])test(kind+' '+goal+' lesson proves every solution',()=>{
 const e=lesson(kind,goal);assert.ok(e);assert.ok(e.solutions.length);
 for(const m of e.solutions){
  const g=new Game(kind,'practice','medium',e.position);assert.ok(g.play(m));
  if(goal==='win')assert.equal(g.position.winner,e.position.side);
  else assert.equal(winningMoves(g.position).length,0);
 }
});
test('adaptive stages require sufficient observations and accuracy',()=>{
 for(const [moves,best,want] of [[11,11,1],[12,12,2],[24,11,3],[40,24,4],[80,60,5],[80,20,2]])assert.equal(stage({...emptySkill(),moves,best}),want);
 const p=grade(grade(emptySkill(),'defend',false),'defend',false);assert.equal(focus(p),'defense');assert.equal(p.moves,2);
});
test('personal exercise finds a missed immediate victory without changing the saved record',()=>{
 const g=new Game('c4','bot');
 for(const m of [0,6,1,6,2,5,4,6,3])assert.ok(g.play(m));
 assert.ok(g.record.finished);
 const old=structuredClone(g.record);const e=missed([g.record],'c4','win');
 assert.ok(e);assert.ok(e.solutions.includes(3));assert.deepEqual(g.record,old);
});
test('defensive solutions are only offered against an actual threat',()=>{
 assert.deepEqual(defenseMoves(new Game('c4').position),[]);
});

for(const kind of ['chess','shogi'])test(kind+' mate-in-one is verified by the engine',()=>{
 const e=lesson(kind,'win');assert.ok(e);assert.ok(e.solutions.length);
 for(const m of e.solutions){const g=new Game(kind,'practice','medium',e.position);assert.ok(g.play(m));assert.equal(g.position.winner,e.position.side)}
});

test('two-move Connect Four proof covers every legal reply',()=>{
 const e=lesson('c4','win2');assert.ok(e);assert.ok(e.solutions.length);
 for(const first of e.solutions){
  const g=new Game('c4','practice','medium',e.position);assert.ok(g.play(first));assert.equal(g.position.winner,null);
  for(const reply of g.legal()){
   const h=new Game('c4','practice','medium',g.position);assert.ok(h.play(reply));assert.ok(winningMoves(h.position).length)
  }
 }
});
test('Go capture lesson has a legal capture',()=>{
 const e=lesson('go','capture');assert.ok(e);assert.ok(e.solutions.includes(41));
 const g=new Game('go','practice','medium',e.position);assert.ok(g.play(41));assert.equal(g.position.b[40],0)
});

import {findTurningPoint,turningPoint,explainTurningMove} from '../.test-build/coach.js';
function finishedC4(moves,side=0){
 const g=new Game('c4','bot');
 g.record.humanSide=side;
 for(const m of moves)assert.ok(g.play(m));
 assert.ok(g.record.finished);
 return g.record;
}
test('turning point checks the player’s actual seat and leaves the record intact',()=>{
 const r=finishedC4([6,0,6,1,5,2,5,3]);
 const saved=structuredClone(r),e=findTurningPoint([r],'c4');
 assert.equal(e.goal,'defend');assert.deepEqual(e.solutions,[3]);assert.equal(e.turningPoint.played,5);
 assert.match(e.source,/jugada 7$/);
 assert.deepEqual(explainTurningMove(e,5),{correct:false,text:'Amb aquesta jugada, el rival pot guanyar al torn següent per la columna 4.',reply:3});
 assert.equal(explainTurningMove(e,3).correct,true);
 assert.deepEqual(r,saved);assert.equal(findTurningPoint([{...r,humanSide:1}],'c4'),null);
});
test('review does not assign a fault to a player who used an immediate win',()=>{
 const g=new Game('c4');for(const m of [0,6,1,6,2,5])assert.ok(g.play(m));
 assert.equal(turningPoint(g.position,3,'Prova'),null);
 assert.match(explainTurningMove(turningPoint(g.position,4,'Prova'),3).text,/alinea quatre/);
});
test('Go alternatives explain an actual capture rather than claiming the original move lost',()=>{
 const p=lesson('go','capture').position,e=turningPoint(p,null,'Prova');
 assert.ok(e);assert.match(explainTurningMove(e,41).text,/una pedra rival/);
 assert.equal(explainTurningMove(e,null).correct,false);
});
test('checks alternate mating moves by applying the legal rules',()=>{
 for(const kind of ['chess','shogi']){
  const e=lesson(kind,'win'), g=new Game(kind,'bot','medium',e.position);
  const nonMate=g.legal().find(m=>!e.solutions.some(s=>JSON.stringify(s)===JSON.stringify(m)));
  const review=turningPoint(e.position,nonMate,'Prova');
  assert.ok(review);
  assert.match(explainTurningMove(review,e.solutions[0]).text,/cap resposta legal/);
 }
});
test('review ignores unfinished, local, and incompatible matches',()=>{
 const r=finishedC4([6,0,6,1,5,2,5,3]);
 assert.equal(findTurningPoint([{...r,finished:false},{...r,mode:'local'},{...r,moves:[99]}],'c4'),null);
});
test('detects an error that creates the rival’s winning move on the next turn',()=>{
 const g=new Game('c4','bot');
 for(const m of [3,4,4,6,1,3,6,0,1,1,6,5,6,2,4,6,0,3,3])assert.ok(g.play(m));
 g.record.humanSide=1;
 assert.deepEqual(winningMoves({...g.position,side:0}),[]);
 assert.ok(g.play(5));assert.ok(g.play(5));
 const e=findTurningPoint([g.record],'c4');
 assert.ok(e);assert.equal(e.position.side,1);assert.equal(e.goal,'defend');assert.equal(e.turningPoint.played,5);
 assert.equal(explainTurningMove(e,5).reply,5);
 assert.equal(explainTurningMove(e,4).correct,true);
});
