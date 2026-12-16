import test from 'node:test';
import assert from 'node:assert/strict';
import {draft,normalize,encode,decode,place} from '../.test-build/editor.js';
import {Game} from '../.test-build/engine.js';
for(const k of ['morris','c4','chess','go','shogi','stratego'])test(k+' position round trip and isolated practice',()=>{
 const p=draft(k),before=structuredClone(p);const d=decode(encode(p));assert.deepEqual(d.b,p.b);assert.equal(d.kind,k);assert.equal(d.side,p.side);
 const g=new Game(k,'practice','medium',d);assert.ok(g.play(g.legal()[0]));assert.deepEqual(p,before);assert.deepEqual(Game.restore(g.record).position,g.position);
});
test('reject unsupported or oversized codes',()=>{assert.throws(()=>decode('R1-abc'));assert.throws(()=>decode('RN1-'+ 'a'.repeat(4097)))});
test('reject floating and already-winning Connect Four positions',()=>{
 const p=draft('c4',true);p.b[0]=1;assert.throws(()=>normalize(p),/floten/);p.b.fill(0);p.b.fill(1,35,39);assert.throws(()=>normalize(p),/guanyadora/);
});
test('reject missing kings and impossible go groups',()=>{
 assert.throws(()=>normalize(draft('chess',true)),/rei/);assert.throws(()=>normalize(draft('shogi',true)),/rei/);
 const p=draft('go',true);p.b[0]=1;p.b[1]=2;p.b[9]=2;assert.throws(()=>normalize(p),/llibertats/);
});
test('reject excess reserves and stratego lake occupation',()=>{
 const p=draft('morris',true);p.b[0]=1;assert.throws(()=>normalize(p),/set fitxes/);
 place(p,0,1);assert.equal(p.unplaced[0],6);assert.doesNotThrow(()=>normalize(p));
 const s=draft('stratego');s.b[42]=2;assert.throws(()=>normalize(s),/llacs/);
});

test('legacy R1 Connect Four row ordering is correctly converted',()=>{
 const board=Array(42).fill(0);board[0]=1;board[6]=2;board[7]=1;
 const code='R1-'+Buffer.from(JSON.stringify({v:1,kind:'c4',board,turn:2})).toString('base64url');
 const p=decode(code);assert.equal(p.b[35],1);assert.equal(p.b[41],2);assert.equal(p.b[28],1);assert.equal(p.side,1);
});
test('legacy R1 Shogi hands gain the unused zero slot',()=>{
 const p=draft('shogi');p.b[54]=0;
 const code='R1-'+Buffer.from(JSON.stringify({v:1,kind:'shogi',board:p.b,turn:1,hands:[[1,0,0,0,0,0,0],[0,0,0,0,0,0,0]]})).toString('base64url');
 const d=decode(code);assert.equal(d.hands[0][0],0);assert.equal(d.hands[0][1],1)
});
