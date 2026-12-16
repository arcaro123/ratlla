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
