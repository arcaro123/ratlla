import test from 'node:test';
import assert from 'node:assert/strict';
import {
 deck,shuffled,pokerRank,compareRanks,newPoker,drawPoker,pokerBotDiscard,
 blackjackValue,newBlackjack,blackjackMove,newSiset,sisetMove,sisetLegal,sisetBot
} from '../.test-build/cards.js';
const c=(rank,suit=0)=>({rank,suit});
const deal=(...cards)=>cards.reverse();
const ids=cards=>cards.map(x=>x.rank+':'+x.suit);
const plain=(...ranks)=>ranks.map((r,i)=>c(r,i%4));
const seeded=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);

test('French and Spanish deck identities, sizes and non-mutating shuffle',()=>{
 for(const es of [false,true]){
  const source=deck(es);assert.equal(source.length,es?48:52);assert.equal(new Set(ids(source)).size,source.length);
  const old=ids(source),newDeck=shuffled(source,seeded(901));assert.deepEqual(ids(source),old);
  assert.notDeepEqual(ids(newDeck),old);assert.deepEqual(ids(newDeck).sort(),[...old].sort());
 }
});

test('poker categories, low-ace straights and full lexicographic tiebreaks',()=>{
 assert.deepEqual(pokerRank([14,2,3,4,5].map(r=>c(r))),[8,5]);
 assert.deepEqual(pokerRank([10,11,12,13,14].map(r=>c(r))),[8,14]);
 assert.deepEqual(pokerRank(plain(7,7,7,7,2)),[7,7,2]);
 assert.deepEqual(pokerRank(plain(9,9,9,14,14)),[6,9,14]);
 assert.deepEqual(pokerRank([2,4,5,7,14].map(r=>c(r))),[5,14,7,5,4,2]);
 assert.deepEqual(pokerRank(plain(14,2,3,4,5)),[4,5]);
 assert.deepEqual(pokerRank(plain(4,4,4,14,8)),[3,4,14,8]);
 assert.deepEqual(pokerRank(plain(4,4,8,8,2)),[2,8,4,2]);
 assert.deepEqual(pokerRank(plain(4,4,7,14,8)),[1,4,14,8,7]);
 assert.deepEqual(pokerRank(plain(14,12,6,5,3)),[0,14,12,6,5,3]);
 assert.equal(compareRanks(pokerRank(plain(2,3,4,5,6)),pokerRank(plain(14,2,3,4,5))),1);
 assert.equal(compareRanks(pokerRank(plain(8,8,10,10,2)),pokerRank(plain(8,8,10,10,3))),-1);
 assert.equal(compareRanks(pokerRank(plain(14,14,8,7,3)),pokerRank(plain(14,14,8,7,3).map(x=>({...x,suit:(x.suit+2)%4})))),0);
});

test('poker discards honor the range and do not duplicate or recycle cards',()=>{
 const p=newPoker(shuffled(deck(),seeded(51)));
 assert.equal(drawPoker(p,[0,1,2,3]),null);assert.equal(drawPoker(p,[1,1]),null);assert.equal(drawPoker(p,[-1]),null);
 assert.equal(drawPoker(p,[5]),null);assert.equal(drawPoker(p,[1.5]),null);
 assert.deepEqual(pokerBotDiscard(plain(14,14,7,8,11)),[2,3,4]);
 assert.deepEqual(pokerBotDiscard(plain(3,4,5,6,7)),[]);
 const result=drawPoker(p,[0,2,4]);const all=[...result.player,...result.bot,...result.stock];
 assert.equal(new Set(ids(all)).size,all.length);
 assert.equal(all.length,52-3-result.botChanges);
 assert.equal(p.stock.length,42);
 assert.deepEqual(result.player[1],p.player[1]);assert.deepEqual(result.player[3],p.player[3]);
});

test('blackjack multiple aces, natural precedence, bust, stand on soft 17 and ties',()=>{
 assert.deepEqual(blackjackValue([c(14),c(14,1),c(8)]),{total:20,soft:true,natural:false});
 assert.deepEqual(blackjackValue([c(14),c(14,1),c(8),c(10)]),{total:20,soft:false,natural:false});
 const natural=newBlackjack(deal(c(14),c(9),c(13),c(5)));
 assert.equal(natural.result,'win');assert.equal(blackjackMove(natural,'hit'),natural);
 assert.equal(newBlackjack(deal(c(14),c(14,1),c(10),c(12))).result,'draw');
 const dealerNatural=newBlackjack(deal(c(9),c(14),c(10),c(13)));
 assert.equal(dealerNatural.result,'loss');
 const softDealer=newBlackjack(deal(c(10),c(14),c(7),c(6),c(9)));
 const tie=blackjackMove(softDealer,'stand');assert.equal(tie.result,'draw');assert.equal(tie.dealer.length,2);
 const bust=newBlackjack(deal(c(10),c(6),c(8),c(10,1),c(10,2)));
 assert.equal(blackjackMove(bust,'hit').result,'loss');
 const win=newBlackjack(deal(c(10),c(6),c(10,1),c(9),c(8)));
 assert.equal(blackjackMove(win,'stand').result,'win');
});

test('siset opens only on the six of coins and permits no voluntary pass',()=>{
 const s=newSiset(4,deck(true));const six=c(6);
 assert.equal(s.hands[s.turn].find(x=>x.suit===0&&x.rank===6).rank,6);
 assert.equal(sisetMove(s,null),null);assert.equal(sisetMove(s,c(6,1)),null);
 const n=sisetMove(s,six);assert.deepEqual(n.runs[0],[6,6]);assert.deepEqual(s.runs,[null,null,null,null]);
 const forced={...n,turn:0,hands:[[c(5),c(7),c(4),c(6,1)],[],[],[]]};
 assert.equal(sisetLegal(forced,c(4)),false);assert.equal(sisetLegal(forced,c(7)),true);assert.equal(sisetLegal(forced,c(5)),true);
 assert.equal(sisetLegal(forced,c(6,1)),true);
 const pass={...forced,hands:[[c(4)],[],[],[]]};assert.equal(sisetMove(pass,null).turn,1);
});

for(const count of [2,3,4])test('siset ends without deadlocks or missing cards for '+count+' players',()=>{
 for(let seed=1;seed<=65;seed++){
  let s=newSiset(count,shuffled(deck(true),seeded(seed)));
  let steps=0;
  while(s.winner===null&&steps++<200){const move=sisetBot(s);s=sisetMove(s,move);assert.ok(s);const table=s.runs.reduce((n,r)=>n+(r?r[1]-r[0]+1:0),0);assert.equal(table+s.hands.flat().length,48);}
  assert.notEqual(s.winner,null);assert.equal(s.hands[s.winner].length,0);assert.equal(sisetMove(s,null),null);
 }
});
