import test from 'node:test';
import assert from 'node:assert/strict';
import {Game,initial,legalMoves,move} from '../.test-build/engine.js';
import {choose} from '../.test-build/ai.js';
for(const kind of ['morris','c4','chess','go','shogi','stratego']){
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

test('Stratego: correct army composition and clear lakes',()=>{
 const g=new Game('stratego');const counts=[1,1,8,5,4,4,4,3,2,1,1,6];
 for(const sign of [1,-1])for(let i=0;i<12;i++)assert.equal(g.position.b.filter(p=>p===sign*(i+1)).length,counts[i]);
 for(const i of [42,43,46,47,52,53,56,57])assert.equal(g.position.b[i],0);
 assert.ok(g.legal().every(([f,t])=>![1,12].includes(g.position.b[f])&&![42,43,46,47,52,53,56,57].includes(t)));
});
test('Stratego: captures, reveals and flag victory',()=>{
 const p=initial('stratego');p.b.fill(0);p.b[60]=4;p.b[50]=-12;p.b[40]=-1;p.b[99]=1;p.b[10]=-3;p.history={};
 const g=new Game('stratego','bot','hard',p);
 assert.ok(g.play([60,50]));assert.equal(g.position.b[50],4);assert.ok(g.position.revealed.includes(50));assert.equal(g.position.captured[1][11],1);
 assert.ok(g.play([10,11]));assert.ok(g.play([50,40]));assert.equal(g.position.winner,0);
 assert.deepEqual(Game.restore(g.record).position,g.position);
});
test('Stratego: hidden enemy rank permutation cannot influence AI',()=>{
 const p=initial('stratego');p.side=1;
 const q=structuredClone(p);const cells=q.b.map((v,i)=>v>0?i:-1).filter(i=>i>=0);
 for(let i=0;i<cells.length/2;i++){const a=cells[i],b=cells[cells.length-1-i];[q.b[a],q.b[b]]=[q.b[b],q.b[a]]}
 for(const level of ['easy','medium','hard','impossible'])assert.deepEqual(choose(p,level,()=>.5),choose(q,level,()=>.5));
});
