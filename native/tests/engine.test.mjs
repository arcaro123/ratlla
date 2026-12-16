import test from 'node:test';
import assert from 'node:assert/strict';
import {Game,initial,legalMoves,move} from '../.test-build/engine.js';
import {choose} from '../.test-build/ai.js';
for(const kind of ['morris','c4','chess','go','shogi']){
 test(kind+' legal moves, AI, undo and exact replay',()=>{
  const game=new Game(kind,'bot','medium');
  for(let i=0;i<12&&!game.record.finished;i++){
   const snapshot=structuredClone(game.position);
   const m=choose(game.position,'medium',()=>.5);
   assert.deepEqual(game.position,snapshot);
   assert.ok(game.legal().some(x=>JSON.stringify(x)===JSON.stringify(m)));
   assert.equal(game.play(m),true);
   const after=structuredClone(game.position);
   assert.equal(game.undo(),true);assert.deepEqual(game.position,snapshot);
   assert.equal(game.play(m),true);assert.deepEqual(game.position,after);
  }
  assert.deepEqual(Game.restore(game.record).position,game.position);
 });
}
test('four in a row: win, reject illegal, finish',()=>{
 const game=new Game('c4');for(const m of [0,6,1,6,2,5])assert.ok(game.play(m));
 assert.equal(choose(game.position,'hard'),3);
 assert.ok(game.play(3));assert.equal(game.position.winner,0);
 assert.equal(game.play(4),false);
});
test('Go accepts passes and ends after two',()=>{
 const game=new Game('go');assert.ok(game.play(null));assert.ok(game.play(null));assert.ok(game.record.finished);
});
test('chess standard opening has twenty moves',()=>assert.equal(legalMoves(initial('chess')).length,20));

test('morris: winning alignment and replay',()=>{
 const g=new Game('morris');for(const m of [[null,0],[null,8],[null,1],[null,9],[null,2]])assert.ok(g.play(m));
 assert.equal(g.position.winner,0);assert.deepEqual(Game.restore(g.record).position,g.position);
});
test('chess: four promotion choices are represented separately',()=>{
 const p=initial('chess');p.b=Array(64).fill(0);p.b[60]=6;p.b[4]=-6;p.b[8]=1;p.castle=0;p.history={};
 const g=new Game('chess','local','medium',p);
 const options=g.legal().filter(m=>Array.isArray(m)&&m[0]===8&&m[1]===0);
 assert.deepEqual(options.map(m=>m[2]).sort(),[2,3,4,5]);
 assert.ok(g.play(options.find(m=>m[2]===2)));assert.equal(g.position.b[0],2);
});
test('Go: pass is replayable and does not change board',()=>{
 const g=new Game('go');const before=g.position.b.slice();assert.ok(g.play(null));assert.deepEqual(g.position.b,before);assert.ok(g.undo());assert.equal(g.position.side,0);
});
test('Practice starts independently from a normal game',()=>{
 const normal=new Game('c4');assert.ok(normal.play(3));const before=structuredClone(normal.record);
 const practice=new Game('c4','practice','hard',normal.position);
 assert.ok(practice.play(2));assert.deepEqual(normal.record,before);assert.equal(normal.position.b[37],0);
});
test('Replay rejects an invalid move',()=>{
 const g=new Game('c4');assert.throws(()=>Game.restore({...g.record,moves:[99]}),/Historial no vàlid/);
});
