import test from 'node:test';
import assert from 'node:assert/strict';
import {parseLegacy} from '../.test-build/legacy.js';
import {normalizeProfile,importClassic,storeSlot,settle,validRecord,clearSlot} from '../.test-build/storage.js';
import {Game} from '../.test-build/engine.js';
const classic={points:2500,records:{c4:{hard:[5,2,1],local:[1,0,0]}},owned:{boards:['classic','forest','unknown']},equipped:{boards:'forest'},items:{hints:3},best_streaks:{'c4:hard':3},dino_profile:{coins:100},slots:[{kind:'c4',game:{'@dict':[]}}],preferences_v7:{sound:false,volume:42}};
test('classic import preserves existing progress and cannot be repeated',()=>{
 const old=parseLegacy(classic);assert.ok(old);const p=normalizeProfile({points:40},old);
 assert.ok(importClassic(p,old));assert.equal(p.points,2540);assert.equal(p.results['c4:hard'][0],5);
 assert.equal(p.equipped.boards,'forest');assert.ok(!p.owned.boards.includes('unknown'));
 assert.equal(p.items.hints,3);assert.equal(p.legacyLocalGames,1);assert.equal(p.volume,42);assert.equal(p.sound,false);
 assert.deepEqual(p.legacySlots,classic.slots);assert.ok(!importClassic(p,old));assert.equal(p.points,2540);
 const restored=normalizeProfile(JSON.parse(JSON.stringify(p)),old);assert.ok(!importClassic(restored,old));
});
test('ten independent slots validate playable histories and preserve identity',()=>{
 const p=normalizeProfile(null),g=new Game('c4','bot');assert.ok(g.play(3));assert.ok(g.play(2));
 assert.equal(p.slots.length,10);assert.ok(storeSlot(p,0,g.record));assert.ok(storeSlot(p,9,g.record));assert.ok(!storeSlot(p,10,g.record));
 assert.notEqual(p.slots[0],g.record);assert.equal(p.slots[0].id,g.record.id);
 assert.deepEqual(Game.restore(p.slots[0]).position,g.position);
 assert.ok(!storeSlot(p,1,{...g.record,moves:[99]}));clearSlot(p,0);assert.equal(p.slots[0],null);
});
test('settling a game removes every saved copy and prevents duplicate points',()=>{
 const p=normalizeProfile(null),g=new Game('c4','bot');
 for(const m of [0,6,1,6,2,5])assert.ok(g.play(m));assert.ok(storeSlot(p,0,g.record));assert.ok(storeSlot(p,1,g.record));
 const snapshot=structuredClone(g.record);assert.ok(g.play(3));assert.ok(settle(p,g.record));
 assert.equal(p.slots[0],null);assert.equal(p.slots[1],null);assert.ok(!settle(p,g.record));assert.ok(!storeSlot(p,2,snapshot));
 const restored=normalizeProfile(JSON.parse(JSON.stringify(p)));assert.ok(!settle(restored,g.record));
});
test('reject invalid and practice records',()=>{assert.equal(validRecord(null),null);assert.equal(validRecord(new Game('c4','practice').record),null);assert.equal(parseLegacy({points:'bad'}),null)});
