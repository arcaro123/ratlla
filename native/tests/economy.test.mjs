import test from 'node:test';
import assert from 'node:assert/strict';
import {economy,reward,assist,unlocked,buy,buyExtra} from '../.test-build/economy.js';
import {CATALOG,DEFAULTS} from '../.test-build/catalog.js';
const record=(over={})=>({kind:'c4',mode:'bot',difficulty:'hard',finished:true,...over});
test('classic reward rates, practice isolation and clean wins',()=>{
 const p=economy();assert.equal(reward(p,record(),{winner:0,draw:false}),100);assert.equal(p.cleanWins,1);
 assert.equal(reward(p,record({hinted:true,assisted:true}),{winner:0,draw:false}),1);
 assert.equal(reward(p,record({assisted:true}),{winner:null,draw:true}),10);
 assert.equal(reward(p,record({mode:'practice'}),{winner:0,draw:false}),0);
 assert.equal(reward(p,record({mode:'online'}),{winner:0,draw:false}),0);
 assert.equal(p.points,111);assert.ok(p.achievements.includes('win:hard'));
});
test('stock takes priority and insufficient balance is not charged',()=>{
 const p=economy({points:20,items:{hints:1,undos:0,double:1}}),r=record();
 assert.ok(assist(p,r,'hints'));assert.equal(p.points,20);assert.equal(p.items.hints,0);
 assert.ok(!assist(p,r,'hints'));assert.ok(assist(p,r,'undos'));assert.equal(p.points,5);
 assert.equal(reward(p,r,{winner:0,draw:false}),2);assert.equal(p.items.double,0);
});
test('impossible unlock and purchases are deterministic',()=>{
 const p=economy({points:2000});assert.ok(unlocked(p,'impossible'));
 const c=CATALOG.find(x=>x.tab==='boards'&&x.id==='forest');assert.equal(buy(p,c),'');assert.equal(p.points,1750);assert.equal(p.equipped.boards,'forest');assert.ok(!unlocked(p,'impossible'));assert.equal(buy(p,c),'');assert.equal(p.points,1750);
 assert.equal(buyExtra(p,'undos'),'');assert.equal(p.items.undos,5);assert.equal(p.points,1710);
});
test('catalog unique identities and valid defaults',()=>{assert.equal(new Set(CATALOG.map(c=>c.tab+':'+c.id)).size,CATALOG.length);for(const [tab,id] of Object.entries(DEFAULTS))assert.ok(CATALOG.some(c=>c.tab===tab&&c.id===id&&c.price===0))});
