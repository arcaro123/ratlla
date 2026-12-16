import test from 'node:test';
import assert from 'node:assert/strict';
import {Game} from '../.test-build/engine.js';
import {convertClassicSlot} from '../.test-build/legacy-games.js';
import {normalizeProfile,recoverClassicSlot} from '../.test-build/storage.js';
const encode=v=>Array.isArray(v)?v.map(encode):v&&typeof v==='object'?{'@dict':Object.entries(v).map(([k,x])=>[k,encode(x)])}:v;
const points=[[0,0],[0,1],[0,2],[1,2],[2,2],[2,1],[2,0],[1,0]];
function snap(p){
 const d={move_count:p.count,winner:null,draw:false};
 if(p.kind==='c4')return {...d,turn:p.side+1,grid:Array.from({length:7},(_,c)=>Array.from({length:6},(_,r)=>p.b[(5-r)*7+c]))};
 if(p.kind==='morris'){const board={};for(let i=0;i<24;i++)board[JSON.stringify([Math.floor(i/8),...points[i%8]])]=[null,'W','B'][p.b[i]];return {...d,board,turn:p.side?'B':'W',unplaced:{W:p.unplaced[0],B:p.unplaced[1]}}}
 if(p.kind==='go')return {...d,board:p.b.slice(),cur:p.side+1,passes:p.passes};
 if(p.kind==='chess')return {...d,board:p.b.slice(),side:p.side?-1:1,castle:p.castle,ep:p.ep,half:p.half};
 return {...d,board:p.b.slice(),side:p.side?-1:1,hands:Object.fromEntries([0,1].map(s=>[s?-1:1,Object.fromEntries(p.hands[s].slice(1).map((v,i)=>[i+1,v]))]))}
}
function fixture(k){
 const g=new Game(k,'local'),stack=[];
 for(let i=0;i<6;i++){stack.push(snap(g.position));const moves=g.legal();const m=k==='morris'?[null,[0,8,2,10,4,12][i]]:k==='go'&&i===1?null:moves.filter(x=>x!==null)[Math.floor(moves.filter(x=>x!==null).length/2)];assert.ok(g.play(m));assert.ok(!g.record.finished)}
 const state={...snap(g.position),stack,rules:{pieces:7,fly:true,diag:false}};
 return {g,slot:{kind:k,mode:'local',difficulty:'medium',human_first:true,date:'16/12/2026 12:00',game:encode(state)}}
}
for(const k of ['morris','c4','chess','go','shogi'])test('classic '+k+' exact replay',()=>{
 const {g,slot}=fixture(k),r=convertClassicSlot(slot,0);assert.ok(r);assert.deepEqual(Game.restore(r).position,g.position);assert.equal(r.moves.length,6)
});
test('migration fills a free slot, preserves existing data and rejects repeats',()=>{
 const {slot}=fixture('c4');const p=normalizeProfile({legacySlots:[slot]});p.slots[0]=new Game('chess').record;
 assert.ok(recoverClassicSlot(p,0));assert.equal(p.slots[0].kind,'chess');assert.equal(p.slots[1].kind,'c4');assert.equal(p.legacySlots[0],null);assert.ok(!recoverClassicSlot(p,0))
});
test('second-player saves retain the correct color; unsupported arcade saves remain untouched',()=>{
 const {slot}=fixture('c4');assert.equal(convertClassicSlot({...slot,mode:'bot',human_first:false},0).humanSide,1);for(const bad of [{...slot,mode:'bot',human_first:null},{...slot,kind:'dino'},{...slot,game:{'@dict':[]}}])assert.equal(convertClassicSlot(bad,0),null)
});
