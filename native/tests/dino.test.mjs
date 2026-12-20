import test from 'node:test';
import assert from 'node:assert/strict';
import {DinoRun,GROUND,X,STEP} from '../.test-build/dino.js';
test('fixed steps and pause are independent of frame rate',()=>{
 const a=new DinoRun(),b=new DinoRun();a.jump();b.jump();
 for(let i=0;i<60;i++)a.update(STEP);
 for(let i=0;i<30;i++)b.update(2*STEP);
 assert.equal(a.frames,60);assert.equal(b.frames,60);assert.equal(a.y,b.y);assert.equal(a.distance,b.distance);
 a.pause();a.update(.15);assert.equal(a.frames,60);
});
test('jump returns to ground and cannot double jump in the air',()=>{
 const g=new DinoRun();g.jump();g.step();const v=g.vy;g.jump();assert.equal(g.vy,v);assert.ok(g.y<GROUND);
 for(let i=0;i<50;i++)g.step();assert.equal(g.y,GROUND);assert.equal(g.airborne,false);
});
test('shield absorbs one obstacle and unprotected collision ends run',()=>{
 const g=new DinoRun();g.started=true;g.shield=true;g.hazards=[{kind:'rock',x:X+6,y:GROUND-28,w:43,h:28,vx:-1,warn:0,passed:false,lane:false}];
 g.step();assert.equal(g.shield,false);assert.equal(g.finished,false);assert.ok(g.invuln>0);
 g.invuln=0;g.hazards=[{kind:'rock',x:X+6,y:GROUND-28,w:43,h:28,vx:-1,warn:0,passed:false,lane:false}];g.step();assert.equal(g.finished,true);
});
test('upper route and cave contain their own hazards',()=>{
 const g=new DinoRun('endless',()=>.1);g.seconds=10;g.waves=4;g.spawn();assert.equal(g.platforms.length,1);assert.ok(g.hazards.some(h=>h.y<GROUND-150));
 g.seconds=20;g.waves=7;g.spawn();assert.equal(g.caves.length,1);assert.equal(g.caveRuns,1);
});
test('pickup multipliers and rewards',()=>{
 const g=new DinoRun();g.started=true;g.double=100;g.pickups=[{kind:'coin',x:X+27+g.speed,y:GROUND-25}];g.step();assert.equal(g.coins,1);assert.equal(g.bonus,20);
});
test('timed modes finish at their exact target',()=>{
 for(const [mode,limit] of [['sprint',60],['expedition',120]]){const g=new DinoRun(mode);g.started=true;g.frames=limit*60-1;g.step();assert.equal(g.complete,true);assert.equal(g.finished,true);assert.ok(g.reward>=10)}
});

test('low flying bird and drone hit standing runners but permit crouching and jumping',()=>{
 for(const kind of ['bird','drone']){
  for(const action of ['stand','duck','touch','jump']){
   const g=new DinoRun('endless',()=>.5);g.started=true;g.spawnCD=1000;
   // Use real obstacle placement so this also tests its height.
   g.hazard(kind,X+112);
   if(action==='duck')g.crouch();
   if(action==='touch')g.crouch(true);
   if(action==='jump')g.jump();
   for(let frame=0;frame<50&&!g.finished;frame++)g.step();
   assert.equal(g.finished,action==='stand',kind+' '+action);
   if(action==='stand')assert.equal(g.hit,kind);else assert.equal(g.cleared,1,kind+' '+action);
  }
 }
});
