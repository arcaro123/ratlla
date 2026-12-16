import test from 'node:test';
import assert from 'node:assert/strict';
import {Game,initial,legalMoves} from '../.test-build/engine.js';
import {choose} from '../.test-build/ai.js';
import {emptySkill} from '../.test-build/coach.js';
import {unlockCoach,trainingDifficulty,reviewDecision,observe} from '../.test-build/training.js';
test('coach costs exactly 5000 points once',()=>{
 const p={points:4999,coachUnlocked:false};assert.equal(unlockCoach(p),false);assert.equal(p.points,4999);p.points=5000;
 assert.ok(unlockCoach(p));assert.equal(p.points,0);assert.ok(p.coachUnlocked);assert.ok(unlockCoach(p));assert.equal(p.points,0)
});
test('adaptive stage increases with observed success',()=>{
 assert.equal(trainingDifficulty(emptySkill()),'easy');assert.equal(trainingDifficulty({...emptySkill(),moves:24,best:12}),'medium');
 assert.equal(trainingDifficulty({...emptySkill(),moves:40,best:30}),'hard');assert.equal(trainingDifficulty({...emptySkill(),moves:80,best:70}),'impossible')
});
test('coach detects a missed immediate victory and provides verified alternative',()=>{
 const g=new Game('c4','practice');for(const m of [0,6,1,6,2,5])assert.ok(g.play(m));const before=structuredClone(g.position);
 const review=reviewDecision(g.position,4);assert.ok(review);assert.equal(review.proof,'tactical');assert.equal(review.attack,true);assert.equal(review.good,false);assert.equal(review.suggestion,3);
 assert.deepEqual(g.position,before);const p=observe(emptySkill(),review);assert.equal(p.attacks,1);assert.equal(p.attackGood,0);assert.equal(p.moves,1)
});
test('coach recognizes successful immediate defense',()=>{
 const g=new Game('c4','practice');for(const m of [6,0,6,1,5,2])assert.ok(g.play(m));
 const r=reviewDecision(g.position,3);assert.ok(r);assert.equal(r.proof,'tactical');assert.equal(r.defense,true);assert.equal(r.defenseGood,true)
});
for(const k of ['morris','chess','shogi','go'])test(k+' stronger AI returns legal moves without changing state',()=>{
 const p=initial(k),before=structuredClone(p);for(const d of ['hard','impossible']){const m=choose(p,d,()=>.5);assert.ok(legalMoves(p).some(x=>JSON.stringify(x)===JSON.stringify(m)));assert.deepEqual(p,before)}
});
test('Go pass remains a valid AI result',()=>{
 const p=initial('go');p.b.fill(1);p.side=1;assert.equal(choose(p,'medium',()=>.5),null)
});
