import test from 'node:test';
import assert from 'node:assert/strict';
import {initial,moves,canWall,play,distance,bot} from '../.test-build/quoridor.js';
import {rankFor,rankXP} from '../.test-build/ranks.js';
import {economy} from '../.test-build/economy.js';
test('Quoridor movement, walls, overlap and crossing',()=>{let s=initial();assert.deepEqual(moves(s).sort((a,b)=>a-b),[67,75,77]);s=play(s,{wall:{r:4,c:4,dir:'h'}});assert.equal(s.remaining[0],9);assert.equal(canWall(s,{r:4,c:5,dir:'h'}),false);assert.equal(canWall(s,{r:4,c:4,dir:'v'}),false);assert.equal(canWall(s,{r:4,c:6,dir:'h'}),true);assert.ok(distance(s,0)<Infinity)});
test('jump and diagonal when blocked',()=>{const s={...initial(),pawns:[40,31]};assert.ok(moves(s).includes(22));s.walls=[{r:2,c:3,dir:'h'}];assert.ok(moves(s).includes(30));assert.ok(moves(s).includes(32));assert.ok(!moves(s).includes(22))});
test('walls cannot close a path',()=>{const s={...initial(),pawns:[40,4],walls:[{r:3,c:3,dir:'h'},{r:4,c:4,dir:'h'},{r:4,c:3,dir:'v'}]};assert.equal(canWall(s,{r:3,c:4,dir:'v'}),false)});
test('winning turn and legal bot',()=>{const s={...initial(),pawns:[13,76]};assert.equal(play(s,{cell:4}).winner,0);for(const d of ['easy','medium','hard'])assert.ok(play(initial(),bot(initial(),d)))});
test('ranks are independent and retained',()=>{const p=economy();p.results['quoridor:hard']=[10,0,0];assert.equal(rankXP(p,'quoridor'),450);assert.equal(rankFor(450).rank.name,'Or');assert.equal(rankXP(p,'chess'),0);assert.equal(economy(p).results['quoridor:hard'][0],10)});

test('external ranks read independent local results',()=>{globalThis.localStorage={getItem:k=>JSON.stringify(k==='cc.stats.v15'?{win:10,loss:5}:k.endsWith(':catan')?{xp:75}:{xp:0})};try{const p=economy();assert.equal(rankXP(p,'catan'),75);assert.equal(rankXP(p,'kronos'),180);assert.equal(rankXP(p,'illa'),0)}finally{delete globalThis.localStorage}});

test('hard blocks an immediate loss instead of taking a step that looks good',()=>{
 const s={...initial(),pawns:[13,58],turn:1};
 const copy=structuredClone(s),action=bot(s,'hard');
 assert.ok('wall' in action);
 const next=play(s,action);
 assert.ok(next);
 assert.ok(!moves(next).some(c=>c<9));
 assert.deepEqual(s,copy);
});
test('all levels recognize winning jumps; hard does not give one away',()=>{
 const canWin={...initial(),pawns:[63,54],turn:1};
 const jump={...initial(),pawns:[10,19],turn:1};
 for(const level of ['easy','medium','hard']){
  assert.equal(play(canWin,bot(canWin,level))?.winner,1);
 }
 const hard=bot(jump,'hard'),next=play(jump,hard);
 assert.ok(next);
 assert.ok(moves(next).every(i=>i>=9));

});
test('wall-less bot wins a playable race rather than losing a tempo',()=>{
 const s={...initial(),pawns:[22,40],remaining:[0,0],turn:0};
 assert.deepEqual(bot(s,'hard'),{cell:13});
});
