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
