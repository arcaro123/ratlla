import test from 'node:test';
import assert from 'node:assert/strict';
import {initial,move,GO_MAX_MOVES,GO_KOMI,goSummary} from '../.test-build/rules.js';

test('Go reports consecutive passes and the same komi used to pick the winner',()=>{
 const game=initial('go');
 assert.equal(move(game,null),true);assert.equal(goSummary(game).reason,null);
 assert.equal(move(game,null),true);
 assert.deepEqual(goSummary(game),{black:0,white:0,komi:7.5,whiteTotal:7.5,reason:'passes'});
 assert.equal(game.winner,1);
});
test('Go reports the established turn limit without altering scoring',()=>{
 const game=initial('go');
 game.count=GO_MAX_MOVES-1;
 assert.equal(move(game,40),true);
 const score=goSummary(game);
 assert.equal(game.count,160);assert.equal(score.reason,'limit');
 assert.equal(score.whiteTotal,score.white+GO_KOMI);
 assert.equal(game.winner,score.black>score.whiteTotal?0:1);
 assert.equal(move(game,41),false);
});
