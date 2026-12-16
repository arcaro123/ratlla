import test from 'node:test';
import assert from 'node:assert/strict';
import {Game} from '../.test-build/engine.js';
import {validCode,validSpectator,replayRoom,publicStratego,strategoWire,formationWire} from '../.test-build/online.js';
test('valid room and spectator codes',()=>{assert.ok(validCode('ABC123'));assert.ok(!validCode('ABCDEFG'));assert.ok(validSpectator('ABC123DEF456'));assert.ok(!validSpectator('ABC123'))});
test('replay is authoritative and rejects invalid revisions or illegal moves',()=>{
 const g=new Game('c4','online');for(const m of [3,2,3,2,3])assert.ok(g.play(m));
 const s={kind:'c4',moves:g.record.moves,revision:5,turn:1,winner:null,draw:false};
 assert.deepEqual(replayRoom(s),g.position);
 assert.throws(()=>replayRoom({...s,revision:6}));assert.throws(()=>replayRoom({...s,moves:[3,2,3,2,9]}));
});
test('Stratego converts only visible ranks, rotating the second player correctly',()=>{
 const board=Array(100).fill(null);board[0]=[1,0];board[30]=[1,2];board[60]=[0,-1];board[99]=[0,11];
 const s={kind:'stratego',board,side:1,turn:1,winner:null,draw:false,revision:4};
 const p=publicStratego(s);assert.equal(p.b[99],1);assert.equal(p.b[69],3);assert.equal(p.b[39],-13);assert.ok(!p.revealed.includes(39));assert.equal(p.b[0],-12);assert.equal(p.side,0);
 assert.deepEqual(strategoWire([69,59],1),[[3,0],[4,0]]);
});
test('formation contains exactly forty own tokens in correct canonical rows',()=>{
 const p=new Game('stratego','bot').position;for(const side of [0,1]){const items=formationWire(p,side);assert.equal(items.length,40);assert.ok(items.every(([r,c,v])=>(side===0?r>=6:r<=3)&&c>=0&&c<10&&v>=0&&v<=11));assert.equal(new Set(items.map(([r,c])=>r*10+c)).size,40)}
});
test('spectator keeps both factions unknown when no rank is public',()=>{
 const board=Array(100).fill(null);board[0]=[1,-1];board[99]=[0,-1];const p=publicStratego({kind:'stratego',board,turn:0,winner:null,draw:false,revision:0});
 assert.equal(p.b[0],-13);assert.equal(p.b[99],13);assert.deepEqual(p.revealed,[])
});
