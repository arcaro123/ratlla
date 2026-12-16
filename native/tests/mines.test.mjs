import test from 'node:test';
import assert from 'node:assert/strict';
import {MinesRun,MINE_LEVELS} from '../.test-build/mines.js';
for(const level of Object.keys(MINE_LEVELS))test(level+' first click and neighboring squares are safe',()=>{
 const g=new MinesRun(level,()=>.42);const i=Math.floor(g.n*g.n/2);assert.ok(g.reveal(i));assert.equal(g.mines.size,g.total);for(const j of [i,...g.neighbors(i)])assert.ok(!g.mines.has(j));assert.ok(g.opened.has(i));assert.equal(g.counts[i],0);
});
test('flagging blocks reveal and can be reversed',()=>{const g=new MinesRun();assert.ok(g.flag(0));assert.equal(g.reveal(0),false);assert.equal(g.started,false);assert.ok(g.flag(0));assert.ok(g.reveal(0))});
test('three rescued robots grant one shield, then safe marking of a mine',()=>{const g=new MinesRun('mine_normal',()=>.42);g.reveal(0);for(const i of g.robots)g.reveal(i);assert.equal(g.rescued.size,3);assert.equal(g.shield,true);const m=[...g.mines][0];g.reveal(m);assert.equal(g.shield,false);assert.equal(g.shieldUsed,true);assert.ok(g.flags.has(m));assert.equal(g.winner,null);g.reveal([...g.mines][1]);assert.equal(g.winner,'loss')});
test('treasure mode completes after finding all five gems',()=>{const g=new MinesRun('mine_treasure',()=>.42);g.reveal(0);assert.equal(g.treasures.size,5);assert.ok(g.radar()>=0);for(const i of g.treasures)g.reveal(i);assert.equal(g.winner,'win');assert.equal(g.radar(),null)});
test('classic wins only after all safe cells are opened',()=>{const g=new MinesRun('mine_classic',()=>.42);g.reveal(0);for(let i=0;i<g.n*g.n;i++)if(!g.mines.has(i))g.reveal(i);assert.equal(g.winner,'win');assert.equal(g.opened.size,g.n*g.n-g.total);assert.equal(g.flags.size,g.total)});
